/* Motor gráfico da luta (WebGL2), sem bibliotecas nem arquivos externos.
   O index.html diz o que há em cena (lutadores, projéteis, faíscas) e recebe de volta um canvas pronto.
   Nada aqui muda a simulação: só lê posições, e as partículas extras usam um sorteio próprio.

   Onde está cada efeito:
     1 ruído procedural     makeNoise(): textura repetível usada em névoa, poças, rugosidade, nuvens e fumaça
     2 mapa de normais      FS_HEIGHT + FS_MAPS (lutadores) e FS_ARENA (cenário): canais R e G
     3 mapa de rugosidade   os mesmos passos: canal B
     4 oclusão ambiental    os mesmos passos: canal A, mais o contato dos pés em FS_SCENE
     5 céu HDRI             makeEnv(): panorama de 360° em ponto flutuante feito do céu da própria arte da arena
     6 sombras suaves       shadowOf() em FS_SCENE e a sombra de um lutador no outro em FS_FIGHTER
     7 reflexo plano        FS_SCENE: cenário e lutadores espelhados no piso, borrados pela rugosidade
     8 dispersão interna    FS_FIGHTER: luz que atravessa a pele nas partes finas
     9 partículas           burst(), ground(), stepFx(): brasas, estilhaços, gotas e fumaça
    10 luz volumétrica      FS_VOLUME: raios do sol no porto, cones das lâmpadas no pátio
    11 desfoque de movimento FS_FIGHTER e FS_SPRITE: rastro atrás do desenho, que continua nítido
    12 correção de cor      FS_FINAL: exposição, curva, tom de sombras e luzes por arena

   Os lutadores vêm em alta definição: fr.k diz quantos pixels da folha há por medida do desenho (uK nos programas), e a luz
   neles é contínua. O cenário, que é pixel art, segue com a luz em degraus pontilhados.
   s.rs é a definição da tela: as camadas crescem com ela, mas os programas continuam contando em 1152x648. */
(function(){
'use strict';
const W=1152,H=648,NL=6;
const HEAD=`#version 300 es
precision highp float;precision highp int;precision highp sampler2D;
`;
const VS_FULL=HEAD+`uniform vec2 uSize;uniform float uFlip;out vec2 p;
void main(){vec2 q=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);p=q*uSize;gl_Position=vec4(q*2.-1.,0,1);gl_Position.y*=uFlip;}`;
// retângulo em coordenadas do mundo, levado à tela pela câmera (uCam = zoom, dx, dy)
const VS_QUAD=HEAD+`uniform vec4 uRect;uniform vec3 uCam;out vec2 w;
void main(){vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1);w=mix(uRect.xy,uRect.zw,q);vec2 s=w*uCam.x+uCam.yz;gl_Position=vec4(s/vec2(${W}.,${H}.)*2.-1.,0,1);}`;
const VS_RECTS=HEAD+`layout(location=0)in vec2 aP;layout(location=1)in vec4 aC;uniform vec3 uCam;out vec4 c;
void main(){c=aC;vec2 s=aP*uCam.x+uCam.yz;gl_Position=vec4(s/vec2(${W}.,${H}.)*2.-1.,0,1);}`;
const LIB=`
float bayer(vec2 q){ivec2 i=ivec2(floor(q))&3;int k=i.x+i.y*4;int m[16]=int[16](0,8,2,10,12,4,14,6,3,11,1,9,15,7,13,5);return (float(m[k])+.5)/16.;}
float lum(vec3 c){return dot(c,vec3(.299,.587,.114));}
`;
const ENV=`uniform sampler2D uEnv;
vec3 env(vec3 d,float l){return textureLod(uEnv,vec2(atan(d.x,-d.z)/6.2831853+.5,acos(clamp(d.y,-1.,1.))/3.1415927),l).rgb;}
`;
const LIGHTS=`uniform int uNL;uniform vec4 uLP[${NL}];uniform vec3 uLC[${NL}];
`;

/* relevo de um quadro do lutador: volume arredondado a partir do contorno, mais o detalhe do desenho */
const FS_HEIGHT=HEAD+LIB+`in vec2 p;uniform sampler2D uT0;uniform vec2 uSize;uniform float uK;out vec4 o;
float cov(float l,float r){float s=0.;for(int i=0;i<8;i++){float a=float(i)*.7853982;vec2 q=(p+vec2(cos(a),sin(a))*r*uK)/uSize;
  s+=(q.x<0.||q.y<0.||q.x>1.||q.y>1.)?0.:textureLod(uT0,q,l+log2(uK)).a;}return s/8.;}
void main(){vec4 c=textureLod(uT0,p/uSize,0.),d=textureLod(uT0,p/uSize,1.+log2(uK));
  float a=cov(1.,3.)*.22+cov(2.,6.)*.33+cov(3.,13.)*.45;
  float h=clamp(a*a*.8+lum(d.rgb/max(d.a,.01))*.13+lum(c.rgb/max(c.a,.01))*.05,0.,1.)*c.a;
  float v=h*255.;o=vec4(floor(v)/255.,fract(v),0,1);}`;
const FS_MAPS=HEAD+LIB+`in vec2 p;uniform sampler2D uT0,uT1,uNoise;uniform vec2 uSize;uniform float uK;out vec4 o;
float ht(ivec2 i){i=clamp(i,ivec2(0),ivec2(uSize)-1);vec2 v=texelFetch(uT1,i,0).rg;return v.x+v.y/255.;}
void main(){ivec2 i=ivec2(p);vec4 c=texelFetch(uT0,i,0);vec3 b=c.rgb/max(c.a,.01);float h=ht(i);
  int e=int(2.*uK);float dx=0.,dy=0.;for(int k=-1;k<=1;k++){dx+=ht(i+ivec2(e,k*e))-ht(i+ivec2(-e,k*e));dy+=ht(i+ivec2(k*e,e))-ht(i+ivec2(k*e,-e));}
  vec3 n=normalize(vec3(-dx*3.1,-dy*3.1,1.));
  // cavidades: quanto a vizinhança é mais alta que este ponto
  float oc=0.;for(int k=0;k<12;k++){float a=float(k)*2.399,r=2.+float(k)*.9;oc+=max(0.,ht(i+ivec2(vec2(cos(a),sin(a))*r*uK))-h);}
  float ao=clamp(1.-oc*.62,.35,1.);
  float mx=max(b.r,max(b.g,b.b)),mn=min(b.r,min(b.g,b.b)),sat=(mx-mn)/max(mx,.01),l=lum(b);
  float metal=smoothstep(.45,.75,sat)*smoothstep(.5,.75,b.r)*smoothstep(.35,.6,b.g)*smoothstep(.5,.25,b.b);
  float hair=smoothstep(.22,.08,l),r=.74;r=mix(r,.42,hair);r=mix(r,.22,metal);
  r+=(texture(uNoise,p/64./uK).g-.5)*.22;
  o=vec4(n.xy*.5+.5,clamp(r,.05,1.),ao);}`;
/* os mesmos mapas para a arte do cenário, com o piso tratado à parte */
const FS_ARENA=HEAD+LIB+`in vec2 p;uniform sampler2D uT0,uNoise;uniform vec2 uSize;uniform vec4 uFloor;out vec4 o;
float L(vec2 q,float l){return lum(textureLod(uT0,q/uSize,l).rgb);}
void main(){float fl=step(uFloor.x,p.y)*step(p.y,uFloor.y);
  vec2 g=vec2(L(p+vec2(2,0),1.)-L(p-vec2(2,0),1.),L(p+vec2(0,2),1.)-L(p-vec2(0,2),1.));
  vec2 nz=texture(uNoise,p/vec2(170.,60.)).rg-.5;
  vec3 n=normalize(vec3(-g*1.6-nz*.25*fl,1.));
  float c=L(p,1.),ao=clamp(1.-max(0.,L(p,4.)-c)*1.1,.5,1.);
  float pud=smoothstep(.47,.6,texture(uNoise,vec2(p.x/900.,p.y/260.)).r)*uFloor.w;
  float r=mix(.85,.5+.35*texture(uNoise,p/140.).g-.18*c,fl);r=mix(r,.06,pud*fl);
  o=vec4(n.xy*.5+.5,clamp(r,.04,1.),ao);}`;

/* lutador iluminado; uSil.a>0 desenha só a silhueta (rastros) */
const FS_FIGHTER=HEAD+LIB+ENV+LIGHTS+`in vec2 w;uniform sampler2D uT0,uT1,uOther;uniform vec2 uSize;
uniform vec4 uPos,uAnc,uSil,uSun,uOPos,uOAnc;uniform vec3 uKey,uRim;uniform sampler2D uT2;uniform vec2 uVel,uOSize;uniform float u3d;uniform float uAlpha,uFlash,uSwing,uDim;uniform float uK,uLean;uniform int uTaps;out vec4 o;
vec4 at(vec2 t){if(t.x<0.||t.y<0.||t.x>uSize.x||t.y>uSize.y)return vec4(0);return textureLod(uT0,t/uSize,0.);}
void main(){vec2 t=(vec2(w.x-uLean*max(0.,uPos.y-w.y)*min(1.2,max(0.,uPos.y-w.y)/250.),w.y)-uPos.xy)*vec2(uPos.z,1.)/uPos.w+uAnc.xy;vec4 c=at(t); // uLean: peso do corpo
  if(uSil.a>0.){o=vec4(uSil.rgb,1.)*c.a*uSil.a;return;}
  // desfoque de movimento: o corpo pela velocidade, o braço ou a perna pelo arco do golpe
  vec4 sm=vec4(0);float vl=length(uVel);
  if(vl>5.||uSwing>0.){vec2 cc=uAnc.xy-vec2(0,uSize.y*.52),r=t-cc;float far=smoothstep(.2,.46,length(r)/uSize.y)*smoothstep(.35,.8,r.x/max(length(r),1.));
    for(int k=1;k<=uTaps;k++){float f=float(k)/float(uTaps);vec2 q=t+uVel*vec2(uPos.z,1.)/uPos.w*f*1.5*step(5.,vl);
      float a=-uSwing*f*far,ca=cos(a),sa=sin(a);q=cc+mat2(ca,sa,-sa,ca)*(q-cc);sm+=at(q)*(1.-f*.7);}
    sm*=2./float(uTaps);sm/=max(1.,sm.a);}
  if(c.a<.01&&sm.a<.01)discard;
  vec3 col=vec3(0);
  if(c.a>.01){vec2 tc=t,uv=t/uSize;vec4 m=textureLod(uT1,uv,0.);
    vec2 wp=uPos.xy+(tc-uAnc.xy)*uPos.w*vec2(uPos.z,1.);
    vec3 n=vec3(m.xy*2.-1.,0.);n.z=sqrt(max(.02,1.-dot(n.xy,n.xy)));n.x*=uPos.z;float rough=m.z,ao=m.w;
    vec3 b=c.rgb/c.a;
    vec3 L=normalize(vec3(clamp((uSun.xy-wp)/420.,vec2(-1.2),vec2(1.2)),uSun.z)),V=vec3(0,0,1),eN=vec3(n.x,-n.y,n.z);
    // sombra suave do outro lutador quando ele está entre este e a luz
    vec2 ot=(wp+L.xy*46.-uOPos.xy)*vec2(uOPos.z,1.)/uOPos.w+uOAnc.xy;ot/=uOSize;
    float os=(ot.x>0.&&ot.y>0.&&ot.x<1.&&ot.y<1.)?textureLod(uOther,ot,4.+log2(uK)).a:0.;
    float d=clamp((dot(n,L)+.38)/1.38,0.,1.)*(1.-.7*os);
    float sh=d*mix(.7,1.,ao);
    float gl=(1.-rough)*(1.-rough);
    if(u3d>.5){ // modelo 3D: material de verdade (couro, pele, metal), com a sombra do próprio corpo
      vec4 x=textureLod(uT2,uv,0.);float metal=x.r,skin=x.g,som=x.b*(1.-.7*os),pe=1.-.25*smoothstep(.62,.9,uv.y);vec3 alb=b*b;rough=max(rough,.12);
      float nl=dot(n,L);vec3 dif=vec3(smoothstep(-.02,1.,nl)*som);
      // pele: a luz entra e sai avermelhada na passagem para a sombra
      dif=mix(dif,vec3(smoothstep(-.38,1.,nl),smoothstep(-.16,1.,nl),smoothstep(-.08,1.,nl))*mix(vec3(.30,.10,.06),vec3(1),som),skin);
      vec3 ceu=mix(vec3(1),env(eN,5.)*1.15,.26)*(.62+.38*eN.y)*mix(.35,1.,ao)*pe;
      vec3 f0=mix(vec3(mix(.045,.032,skin)),alb*1.25,metal),hv=normalize(L+V);float a2=rough*rough;a2*=a2;float nh=max(dot(n,hv),0.),dn=nh*nh*(a2-1.)+1.,ggx=min(a2/(3.1416*dn*dn),22.);
      float nv=max(n.z,.05),vis=.25/mix(nv*max(nl,0.),1.,rough*.6+.1);vec3 fk=f0+(1.-f0)*pow(1.-max(dot(hv,V),0.),5.),fe=f0+(max(vec3(1.-rough),f0)-f0)*pow(1.-nv,4.);
      vec3 lin=alb*(1.-metal)*(ceu*.37+uKey*dif*1.3)+uKey*min(ggx*vis,.9)*fk*max(nl,0.)*som*1.4;
      vec3 rf=env(reflect(-V,n)*vec3(1,-1,1),rough*6.);lin+=rf*rf*fe*mix(.3,1.,ao)*mix(.6,.08,rough)*mix(.7,1.5,metal);
      float borda=pow(1.-nv,3.)*smoothstep(-.3,.7,n.x*sign(uSun.x-uPos.x)-n.y*.35);lin+=uRim*borda*.28*mix(.5,1.,ao)*(1.-.6*os);
      lin*=1.12/(1.+.42*max(lin.r,max(lin.g,lin.b))); // claros não estouram
      col=sqrt(max(lin,vec3(0)));
    }else{
    vec3 amb=mix(vec3(1),env(eN,5.),.3);
    float feet=1.-.2*smoothstep(.5,1.,uv.y);
    col=b*(amb*mix(.46,.88,ao)*feet+uKey*sh*.52);
    // brilho: reflexo da luz e do céu, conforme a rugosidade
    vec3 hv=normalize(L+V);
    col+=uKey*pow(max(dot(n,hv),0.),mix(70.,8.,rough))*gl*.9*(1.-os);
    float fr=.03+.5*pow(1.-n.z,4.);
    col+=env(reflect(-V,n)*vec3(1,-1,1),rough*6.)*fr*mix(1.,.15,rough)*.55*ao;
    // dispersão interna: pele fina deixa passar luz vermelha, e a borda da sombra fica quente
    float sk=smoothstep(.3,.5,b.r)*smoothstep(.02,.1,b.r-b.g)*smoothstep(.0,.06,b.g-b.b)*smoothstep(.62,.45,(b.r-b.b)/max(b.r,.01));
    float thin=1.-textureLod(uT0,uv,4.+log2(uK)).a;
    col+=sk*uKey*vec3(1.,.3,.16)*(thin*thin*(.45+.55*max(0.,-L.z)+.4*max(dot(n.xy,L.xy),0.))*.85+smoothstep(.0,.25,d)*smoothstep(.6,.25,d)*.1);
    // contorno aceso do lado da luz, com 2 medidas do desenho e esmaecendo para dentro
    float sd=sign(uSun.x-uPos.x)*uPos.z;col+=uRim*(1.-(at(t+vec2(sd,-1.)*uK).a+at(t+vec2(2.2*sd,-2.2)*uK).a)*.5)*(1.-.6*os)*.28;}
    for(int k=0;k<uNL;k++){vec3 q=vec3(uLP[k].xy-wp,70.);float a=max(0.,1.-length(q.xy)/uLP[k].z);a*=a;vec3 l=normalize(q);
      col+=uLC[k]*a*(mix(b,vec3(lum(b)),.25)*(.2+1.7*max(dot(n,l),0.))+pow(max(dot(n,normalize(l+V)),0.),24.)*gl*.8);}
    col=mix(col,vec3(1.),uFlash)*mix(1.,.8,uDim);col*=c.a;}
  vec4 f=vec4(col,c.a);f+=sm*(1.-c.a)*vec4(vec3(.95),1.)*.8;o=f*uAlpha;}`;

const FS_SCENE=HEAD+LIB+LIGHTS+`in vec2 p;uniform sampler2D uT0,uT1,uLayer,uNoise,uA0,uA1;uniform vec3 uCam,uKey;uniform vec4 uFloor,uSun,uF0,uF1,uN0,uN1;uniform vec2 uS0,uS1,uKs;
uniform float uTick,uDim,uHor,uIncl,uWet;uniform int uArena,uTaps;out vec4 o;
const vec2 R=vec2(${W}.,${H}.);const float G=592.;
// uFn = x, altura do pé, lado, deitado ; uNn = âncora, escala
float shadowOf(sampler2D s,vec4 f,vec4 a,vec2 sz,float K,vec2 w){float air=min(1.,f.y/320.),k=1.-air*.35,c=clamp((uSun.x-f.x)/140.,-1.,1.)*uIncl;
  float v=(w.y-G-2.)/(.2*k);if(v>0.)return 0.;vec2 t=vec2(f.z*(w.x-f.x-c*v)/k,v)/a.z+a.xy;
  float r=(1.+abs(v)*.026+air*9.)*K,s0=0.; // penumbra: cresce com a distância até o pé e com a altura do pulo
  for(int i=0;i<uTaps;i++){float an=float(i)*2.399+bayer(floor(w/2.))*6.28,q=sqrt((float(i)+.5)/float(uTaps));vec2 u=(t+vec2(cos(an),sin(an))*r*q)/sz;
    if(u.x>0.&&u.y>0.&&u.x<1.&&u.y<1.)s0+=textureLod(s,u,log2(r)*.7).a;}
  return s0/float(uTaps)*(1.-air*.6)*mix(1.,.55,clamp(-v/400.,0.,1.));}
float contact(vec4 f,vec2 w){float air=min(1.,f.y/260.);vec2 q=(w-vec2(f.x,G+2.))/(vec2(f.w>0.?135.:66.,10.)*(1.+air*.5));return exp(-dot(q,q)*1.3)*(1.-air)*(1.-air*.5);}
void main(){vec2 w=clamp((p-uCam.yz)/uCam.x,vec2(.5),R-.5),q=w;float inW=0.;
  if(uArena==0&&w.y>=393.&&w.y<495.){float x1=w.y<408.?600.:w.y<432.?700.:w.y<462.?836.:1144.,x0=w.y<408.?285.:w.y<462.?205.:200.;
    if(w.x>x0&&w.x<x1){inW=1.;float y=393.+floor((w.y-393.)/3.)*3.,d=(y-385.)/110.;q.x+=floor(sin(y*.42+uTick*.045)*(.6+d*1.6)+sin(y*.9-uTick*.03)*.8+.5)*2.;q.x=clamp(q.x,x0,x1);}}
  vec3 b=textureLod(uT0,q/R,0.).rgb;vec4 m=texture(uT1,q/R);vec3 n=vec3(m.xy*2.-1.,0.);n.z=sqrt(max(.05,1.-dot(n.xy,n.xy)));
  float fl=step(uFloor.x,w.y)*step(w.y,uFloor.y),dz=bayer(floor(w/2.))-.5;vec2 w2=floor(w/2.)*2.;
  vec3 c=b*mix(1.,m.w,.55);
  // céu em alta faixa: o sol e as lâmpadas passam de 1 e as nuvens clareiam devagar
  if(uArena==0){float warm=smoothstep(.8,.97,b.r)*smoothstep(.45,.8,b.g);
    c*=1.+1.15*warm*smoothstep(105.,70.,distance(w,uSun.xy))*step(w.y,300.);
    float sky=step(w.y,300.)*smoothstep(-.02,.1,b.r-b.g);c*=1.+sky*.34*(texture(uNoise,vec2(w2.x/1500.+uTick*.00012,w2.y/620.)).r-.5);
    c+=inW*vec3(1.,.75,.35)*pow(texture(uNoise,vec2(w2.x/330.,w2.y/70.+uTick*.0009)).g,5.)*1.3*exp(-pow((w.x-uSun.x+80.)/190.,2.));}
  // piso: relevo contra a luz, umidade e espelho plano do cenário
  vec3 L=normalize(vec3((uSun.xy-w)/500.,.6));float rel=dot(n,L)-L.z;
  c*=1.+clamp(rel,-.4,.4)*.5*(fl*.6+.4)*(1.-inW);
  if(fl>0.){float depth=(w.y-uHor)/(R.y-uHor),F=mix(.5,.26,depth)*mix(1.,.16,smoothstep(.05,.6,m.z))*mix(.8,1.35,uWet)*smoothstep(uFloor.x,uFloor.x+mix(8.,34.,uWet),w.y);
    c*=1.+(texture(uNoise,w2/90.).g-.5)*.16;
    vec2 mq=vec2(w.x+n.x*26.+sin(w2.y*.5+uTick*.05)*1.5*uWet,2.*uHor-w.y+n.y*18.);
    vec3 rf=vec3(0);for(int i=0;i<4;i++)rf+=textureLod(uT0,vec2(mq.x,mq.y+(float(i)-1.5)*m.z*16.)/R,1.+m.z*4.).rgb*.25;
    c=mix(c,rf*1.1,F);
    if(uArena==0)c+=uKey*exp(-pow((w.x-uSun.x+110.+n.x*90.)/150.,2.))*(1.-m.z)*b.r*.34*(.8+.2*sin(w2.y*.3+uTick*.03));}
  float s=max(shadowOf(uA0,uF0,uN0,uS0,uKs.x,w),shadowOf(uA1,uF1,uN1,uS1,uKs.y,w))*step(uFloor.x,w.y);s=floor(s*9.+dz+.5)/9.;
  c*=mix(vec3(1),vec3(.2,.13,.3),s);
  float oc=max(contact(uF0,w),contact(uF1,w));oc=floor(oc*7.+dz+.5)/7.;c*=mix(vec3(1),vec3(.22,.15,.28),oc);
  // reflexo plano dos lutadores no piso molhado
  if(uWet>0.&&w.y>G+1.){float sy=G-(w.y-G)/.7;vec4 r=vec4(0);float sp=1.+m.z*13.;
    for(int i=0;i<uTaps;i++){float f=float(i)-float(uTaps-1)*.5;vec2 u=vec2(w.x+n.x*12.+floor(sin(w2.y*.5+uTick*.07)*1.4+.5)*2.+f*sp*.25,sy+f*sp/2.);r+=texture(uLayer,(u*uCam.x+uCam.yz)/R);}
    r/=float(uTaps);float k=mix(.8,.42,smoothstep(.1,.6,m.z))*(1.-(w.y-G)/(R.y-G)*.45)*uWet;c=c*(1.-r.a*k)+r.rgb*k;}
  c=mix(c,vec3(.04,.016,.1),.55*uDim);
  float rec=fl>0.?1.:uArena==0?(w.y>uFloor.y?.8:.1):.65;
  for(int k=0;k<uNL;k++){vec3 l=vec3(uLP[k].xy-w,60.);if(fl>0.)l.y*=1.25;float a=max(0.,1.-length(l.xy)/(uLP[k].z*1.25));a=floor(a*a*10.+dz+.5)/10.;
    vec3 ld=normalize(l);c+=uLC[k]*a*rec*(mix(b,vec3(lum(b)+.06),.45)*(.7+1.7*max(dot(n,ld),0.))+pow(max(dot(n,normalize(ld+vec3(0,0,1))),0.),20.)*(1.-m.z)*.7*fl);}
  o=vec4(c,1);}`;

const FS_LAYER=HEAD+`in vec2 p;uniform sampler2D uT0;uniform vec2 uSize;out vec4 o;void main(){o=texture(uT0,p/uSize);}`;
/* quadro de efeito (projétil, golpe de investida) com brilho acima de 1 e rastro na direção do movimento */
const FS_SPRITE=HEAD+`in vec2 w;uniform sampler2D uT0;uniform vec4 uPos,uFr;uniform vec2 uSc,uSize,uVel;uniform float uAlpha,uGain;out vec4 o;
vec4 at(vec2 t){if(t.x<0.||t.y<0.||t.x>uFr.z||t.y>uFr.w)return vec4(0);return textureLod(uT0,(uFr.xy+t)/vec2(textureSize(uT0,0)),0.);}
void main(){vec2 t=(w-uPos.xy)/uSc+uPos.zw;vec4 c=at(t),s=vec4(0);for(int k=1;k<=6;k++)s+=at(t+uVel/uSc*float(k)*.55)*(1.-float(k)*.12);s*=.13;
  vec4 f=c+s*(1.-c.a);float l=max(f.r,max(f.g,f.b));f.rgb*=1.+uGain*l*l;o=f*uAlpha;}`;
const FS_RECTS=HEAD+`in vec4 c;out vec4 o;void main(){o=c;}`;

const FS_VOLUME=HEAD+LIB+LIGHTS+`in vec2 p;uniform sampler2D uT0,uLayer,uNoise;uniform vec3 uCam,uKey;uniform vec4 uSun;uniform float uTick;uniform int uArena,uTaps;out vec4 o;
const vec2 R=vec2(${W}.,${H}.);
void main(){vec2 s=p*4.,w=(s-uCam.yz)/uCam.x;vec3 c=vec3(0);
  float fog=.35+1.3*texture(uNoise,w/vec2(760.,420.)+vec2(uTick*.00035,uTick*-.0001)).r*texture(uNoise,w/330.-uTick*.0002).a;
  int N=uTaps*3;
  if(uArena==0){vec2 sun=uSun.xy*uCam.x+uCam.yz,st=(sun-s)/float(N);float a=0.;vec2 q=s+st*bayer(p);
    for(int i=0;i<N;i++){vec3 t=textureLod(uT0,q/R,0.).rgb;float near=smoothstep(230.,40.,distance(q,sun));a+=near*smoothstep(.9,1.7,t.r+t.g*.35);q+=st;}
    a/=float(N);c+=uKey*a*fog*.9*smoothstep(1000.,120.,distance(s,sun));}
  else{vec3 la[3]=vec3[3](vec3(327,166,1),vec3(852,166,1),vec3(1113,238,.6));
    for(int k=0;k<3;k++){vec2 d=w-la[k].xy;if(d.y<0.)continue;float hw=(12.+d.y*.44)*la[k].z,e=smoothstep(1.,.15,abs(d.x)/hw)*exp(-d.y/250.)*smoothstep(0.,12.,d.y);if(e<.01)continue;
      float oc=0.;for(int i=0;i<uTaps;i++){vec2 q=mix(w,la[k].xy,(float(i)+bayer(p))/float(uTaps));oc+=texture(uLayer,(q*uCam.x+uCam.yz)/R).a;}
      c+=vec3(1.,.66,.3)*e*fog*.75*la[k].z*(1.-min(1.,oc/float(uTaps)*1.6));}}
  for(int k=0;k<uNL;k++){float a=max(0.,1.-distance(w,uLP[k].xy)/uLP[k].z);c+=uLC[k]*a*a*a*fog*.95*uLP[k].w;}
  o=vec4(c,1);}`;
const FS_BLUR=HEAD+`in vec2 p;uniform sampler2D uT0;uniform vec2 uSize,uDir;uniform float uCut;out vec4 o;
vec3 g(vec2 q){vec3 c=textureLod(uT0,q/uSize,0.).rgb;if(uCut>0.){float m=max(c.r,max(c.g,c.b));c*=smoothstep(uCut,uCut+.8,m);}return min(c,vec3(4));}
void main(){vec3 c=g(p)*.2;c+=(g(p+uDir)+g(p-uDir))*.17;c+=(g(p+uDir*2.)+g(p-uDir*2.))*.12;c+=(g(p+uDir*3.)+g(p-uDir*3.))*.07;c+=(g(p+uDir*4.)+g(p-uDir*4.))*.04;o=vec4(c,1);}`;
/* correção de cor: uLift (sombras), uGain (luzes), uMix = saturação, contraste, vinheta, exposição */
const FS_FINAL=HEAD+LIB+`in vec2 p;uniform sampler2D uT0,uT1,uT2;uniform vec3 uLift,uGain;uniform vec4 uMix;out vec4 o;
void main(){vec2 u=p/vec2(${W}.,${H}.);vec3 c=textureLod(uT0,u,0.).rgb;
  // a luz somada (raios e brilho) desce em degraus pontilhados de 2 pixels
  vec2 g=floor(p/2.);vec2 gu=(g*2.+1.)/vec2(${W}.,${H}.);vec3 a=texture(uT1,gu).rgb+texture(uT2,gu).rgb*.55;a=max(vec3(0),floor(a*48.+bayer(g))/48.);
  c=(c+a*(1.-.35*min(c,1.)))*uMix.w;
  vec3 hi=.82+.18*(1.-exp(-(c-.82)/.3));c=mix(c,hi,step(.82,c));
  c=mix(c,c*c*(3.-2.*c),uMix.y);float l=lum(c);
  c+=uLift*(1.-l)*(1.-l);c*=mix(vec3(1),uGain,smoothstep(.15,.9,l));c=mix(vec3(lum(c)),c,uMix.x);
  vec2 v=(u-.5)*vec2(1.05,1.);c*=1.-uMix.z*smoothstep(.12,.55,dot(v,v)*1.35);
  o=vec4(clamp(c+(bayer(p)-.5)/255.,0.,1.),1);}`;

const hex={};function rgb(s){let c=hex[s];if(!c){const n=parseInt(s.slice(1),16);c=hex[s]=[(n>>16&255)/255,(n>>8&255)/255,(n&255)/255]}return c}

function create(opt){opt=opt||{};
  const cv=document.createElement('canvas');cv.width=W;cv.height=H;
  // sem placa de vídeo de verdade o navegador recusa, e o jogo segue no desenho 2D de antes
  const gl=cv.getContext('webgl2',{alpha:false,antialias:false,depth:false,stencil:false,powerPreference:'high-performance',failIfMajorPerformanceCaveat:!opt.force});
  if(!gl)return null;
  // alguns navegadores entregam um WebGL feito no processador mesmo com o pedido acima: lento demais para a luta
  const di=gl.getExtension('WEBGL_debug_renderer_info'),nm=String(gl.getParameter(di?di.UNMASKED_RENDERER_WEBGL:gl.RENDERER));
  if(!opt.force&&/swiftshader|llvmpipe|softpipe|software|basic render/i.test(nm)){const x=gl.getExtension('WEBGL_lose_context');if(x)x.loseContext();return null}
  const HDR=!!(gl.getExtension('EXT_color_buffer_float')||gl.getExtension('EXT_color_buffer_half_float'));
  let lost=false;cv.addEventListener('webglcontextlost',e=>{e.preventDefault();lost=true});

  /* ---------- programas ---------- */
  const mk=(type,src)=>{const s=gl.createShader(type);gl.shaderSource(s,src);gl.compileShader(s);return s};
  function prog(vs,fs){const p=gl.createProgram(),a=mk(gl.VERTEX_SHADER,vs),b=mk(gl.FRAGMENT_SHADER,fs);gl.attachShader(p,a);gl.attachShader(p,b);gl.linkProgram(p);return {p,a,b,u:null}}
  function ready(q){if(!gl.getProgramParameter(q.p,gl.LINK_STATUS))throw new Error('graficos: '+(gl.getShaderInfoLog(q.a)||'')+(gl.getShaderInfoLog(q.b)||'')+(gl.getProgramInfoLog(q.p)||''));
    q.u={};const n=gl.getProgramParameter(q.p,gl.ACTIVE_UNIFORMS);for(let i=0;i<n;i++){const s=gl.getActiveUniform(q.p,i),k=s.name.replace('[0]','');q.u[k]={l:gl.getUniformLocation(q.p,s.name),t:s.type}}}
  const PR={height:prog(VS_FULL,FS_HEIGHT),maps:prog(VS_FULL,FS_MAPS),arena:prog(VS_FULL,FS_ARENA),fighter:prog(VS_QUAD,FS_FIGHTER),scene:prog(VS_FULL,FS_SCENE),layer:prog(VS_FULL,FS_LAYER),
    sprite:prog(VS_QUAD,FS_SPRITE),rects:prog(VS_RECTS,FS_RECTS),volume:prog(VS_FULL,FS_VOLUME),blur:prog(VS_FULL,FS_BLUR),final:prog(VS_FULL,FS_FINAL)};
  for(const k in PR)ready(PR[k]);
  let M3=null,m3Falha=false; // lutadores em 3D (modelos3d.js)
  let cur=null,unit=0;
  function use(q,vals){cur=q;unit=0;gl.useProgram(q.p);set(vals)}
  function set(v){for(const k in v){const u=cur.u[k];if(!u)continue;const x=v[k];switch(u.t){
    case gl.SAMPLER_2D:gl.activeTexture(gl.TEXTURE0+unit);gl.bindTexture(gl.TEXTURE_2D,x);gl.uniform1i(u.l,unit++);break;
    case gl.INT:gl.uniform1i(u.l,x);break;case gl.FLOAT:gl.uniform1f(u.l,x);break;
    case gl.FLOAT_VEC2:gl.uniform2fv(u.l,x);break;case gl.FLOAT_VEC3:gl.uniform3fv(u.l,x);break;case gl.FLOAT_VEC4:gl.uniform4fv(u.l,x);break}}}

  /* ---------- texturas ---------- */
  function tex(min,mag,wrap){const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,t);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,min);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,mag);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,wrap||gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,wrap||gl.CLAMP_TO_EDGE);return t}
  function upload(src,mips){const t=tex(mips?gl.LINEAR_MIPMAP_LINEAR:gl.LINEAR,gl.LINEAR);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,true);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,src);gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);if(mips)gl.generateMipmap(gl.TEXTURE_2D);return t}
  function target(w,h,hdr,lin){const t=tex(lin?gl.LINEAR:gl.NEAREST,lin?gl.LINEAR:gl.NEAREST);
    if(hdr&&HDR)gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA16F,w,h,0,gl.RGBA,gl.HALF_FLOAT,null);else gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
    const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,t,0);return {t,f,w,h}}
  const bind=t=>{gl.bindFramebuffer(gl.FRAMEBUFFER,t?t.f:null);gl.viewport(0,0,t?t.w:cv.width,t?t.h:cv.height)};
  const vao=gl.createVertexArray(),full=()=>{gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLES,0,3)},quad=()=>{gl.bindVertexArray(vao);gl.drawArrays(gl.TRIANGLE_STRIP,0,4)};
  let LAY,SC1,rs=0;
  function size(k){if(k===rs)return;rs=k;for(const t of [LAY,SC1])if(t){gl.deleteFramebuffer(t.f);gl.deleteTexture(t.t)}
    cv.width=Math.round(W*k);cv.height=Math.round(H*k);LAY=target(cv.width,cv.height,true,true);SC1=target(cv.width,cv.height,true,true)}
  size(1);
  const VOL=target(W/4,H/4,true,true),B1=target(W/4,H/4,true,true),B2=target(W/4,H/4,true,true);

  /* 1. ruído procedural: soma de oitavas de ruído de valor, repetível nas bordas */
  function makeNoise(){const n=256,d=new Uint8Array(n*n*4);let seed=9137;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
    const oct=(per,out,amp)=>{const g=new Float32Array(per*per).map(rnd),st=n/per;for(let y=0;y<n;y++){const fy=y/st,y0=fy|0,ty=fy-y0,sy=ty*ty*(3-2*ty),a=y0%per*per,b=(y0+1)%per*per;
      for(let x=0;x<n;x++){const fx=x/st,x0=fx|0,tx=fx-x0,sx=tx*tx*(3-2*tx),x1=(x0+1)%per;out[y*n+x]+=amp*((g[a+x0]*(1-sx)+g[a+x1]*sx)*(1-sy)+(g[b+x0]*(1-sx)+g[b+x1]*sx)*sy)}}};
    [[4,8,16,32,64],[16,32,64,128],[128],[8,16,32,64]].forEach((ps,ch)=>{const o=new Float32Array(n*n);ps.forEach((p,i)=>oct(p,o,1/2**i));let lo=1e9,hi=-1e9;for(const v of o){lo=Math.min(lo,v);hi=Math.max(hi,v)}
      for(let i=0;i<n*n;i++)d[i*4+ch]=255*(o[i]-lo)/(hi-lo)});
    const t=tex(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR,gl.REPEAT);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,n,n,0,gl.RGBA,gl.UNSIGNED_BYTE,d);gl.generateMipmap(gl.TEXTURE_2D);return t}
  const NOISE=makeNoise();

  /* 5. céu HDRI: a frente do panorama é o céu pintado da arena, as costas são o mesmo céu espelhado e mais escuro,
     embaixo fica o piso. As áreas claras são expandidas acima de 1 e cada nível de mipmap serve a uma rugosidade. */
  function makeEnv(img,sky,floor){const w=128,h=64,c=document.createElement('canvas');c.width=w/2;c.height=h;const g=c.getContext('2d',{willReadFrequently:true});
    g.drawImage(img,sky[0],sky[1],sky[2]-sky[0],sky[3]-sky[1],0,0,w/2,h/2);g.drawImage(img,0,floor[0],W,floor[1]-floor[0],0,h/2,w/2,h/2);
    const s=g.getImageData(0,0,w/2,h).data;let a=new Float32Array(w*h*3),sum=0;
    for(let y=0;y<h;y++)for(let x=0;x<w;x++){const back=x<w/4||x>=w*3/4,sx=back?(x<w/4?w/4-1-x:w*5/4-1-x):x-w/4,i=(y*w/2+Math.min(w/2-1,Math.max(0,sx)))*4,m=Math.max(s[i],s[i+1],s[i+2])/255,k=(1+5*Math.max(0,m-.82)/.18*(s[i+1]/255))*(back?.65:1);
      for(let q=0;q<3;q++){const v=s[i+q]/255*k;a[(y*w+x)*3+q]=v;sum+=v}}
    const mean=sum/a.length;for(let i=0;i<a.length;i++)a[i]/=mean;
    const t=tex(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.REPEAT);
    let mw=w,mh=h;for(let l=0;;l++){gl.texImage2D(gl.TEXTURE_2D,l,gl.RGB9_E5,mw,mh,0,gl.RGB,gl.FLOAT,a);if(mw===1&&mh===1)break;
      const nw=Math.max(1,mw>>1),nh=Math.max(1,mh>>1),b=new Float32Array(nw*nh*3);
      for(let y=0;y<nh;y++)for(let x=0;x<nw;x++)for(let q=0;q<3;q++){const y1=Math.min(mh-1,y*2+1),x1=Math.min(mw-1,x*2+1);b[(y*nw+x)*3+q]=(a[(y*2*mw+x*2)*3+q]+a[(y*2*mw+x1)*3+q]+a[(y1*mw+x*2)*3+q]+a[(y1*mw+x1)*3+q])/4}
      a=b;mw=nw;mh=nh}
    return t}

  const ARE={};
  function arenaOf(key,img,g){if(ARE[key])return ARE[key];const bg=upload(img,true),m=target(W,H,false,true);bind(m);gl.disable(gl.BLEND);
    use(PR.arena,{uSize:[W,H],uFlip:1,uT0:bg,uNoise:NOISE,uFloor:[g.piso[0],g.piso[1],0,g.molhado?1:0]});full();return ARE[key]={bg,maps:m.t,env:makeEnv(img,g.ceu,g.piso)}}

  /* mapas de cada quadro do lutador: feitos uma vez na placa e guardados (os mais antigos saem) */
  const CACHE=new Map(),CMAX=56,crop=document.createElement('canvas'),cg=crop.getContext('2d');
  function frameOf(img,fr){let c=CACHE.get(fr);if(c){CACHE.delete(fr);CACHE.set(fr,c);return c}
    const k=fr.k||1,w=fr.w*k,h0=fr.h*k;
    crop.width=w;crop.height=h0;cg.drawImage(img,fr.x*k,fr.y*k,w,h0,0,0,w,h0);const a=upload(crop,true),h=target(w,h0),m=target(w,h0,false,true);gl.disable(gl.BLEND);
    bind(h);use(PR.height,{uSize:[w,h0],uFlip:1,uK:k,uT0:a});full();
    bind(m);use(PR.maps,{uSize:[w,h0],uFlip:1,uK:k,uT0:a,uT1:h.t,uNoise:NOISE});full();
    gl.deleteFramebuffer(h.f);gl.deleteTexture(h.t);gl.deleteFramebuffer(m.f);c={a,m:m.t,s:[w,h0],k};CACHE.set(fr,c);
    if(CACHE.size>CMAX){const k=CACHE.keys().next().value,o=CACHE.get(k);gl.deleteTexture(o.a);gl.deleteTexture(o.m);CACHE.delete(k)}return c}
  const SHEETS=new Map();const sheetOf=img=>{let t=SHEETS.get(img);if(!t){t=upload(img,false);SHEETS.set(img,t)}return t};

  /* retângulos de cor: um pincel com a mesma cara do canvas 2D, para as faíscas do jogo entrarem na luz */
  const MAXR=6000,buf=new Float32Array(MAXR*36),vb=gl.createBuffer(),rv=gl.createVertexArray();let nr=0;
  gl.bindVertexArray(rv);gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,buf.byteLength,gl.DYNAMIC_DRAW);
  gl.enableVertexAttribArray(0);gl.vertexAttribPointer(0,2,gl.FLOAT,false,24,0);gl.enableVertexAttribArray(1);gl.vertexAttribPointer(1,4,gl.FLOAT,false,24,8);
  const brush={fillStyle:'#ffffff',globalAlpha:1,gain:1,ox:0,oy:0,st:[],save(){this.st.push([this.fillStyle,this.globalAlpha,this.ox,this.oy])},restore(){[this.fillStyle,this.globalAlpha,this.ox,this.oy]=this.st.pop()},
    translate(x,y){this.ox+=x;this.oy+=y},
    fillRect(x,y,w,h){if(nr>=MAXR)return;x+=this.ox;y+=this.oy;const c=rgb(this.fillStyle),a=Math.max(0,Math.min(1,this.globalAlpha)),k=a*this.gain,r=c[0]*k,g=c[1]*k,b=c[2]*k,x1=x+w,y1=y+h;let o=nr++*36;
      for(const [u,v] of [[x,y],[x1,y],[x,y1],[x,y1],[x1,y],[x1,y1]]){buf[o++]=u;buf[o++]=v;buf[o++]=r;buf[o++]=g;buf[o++]=b;buf[o++]=a}}};

  /* 9. partículas próprias do motor, com sorteio separado do jogo */
  let fx=[],seed=4242;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
  const add=q=>{if(fx.length<700)fx.push(q)};
  const HOT={s:['#ffe9a0','#ffb43a','#ff7a1f'],h:['#fff0b0','#ff9a2e','#ff4a1f'],k:['#fff6c2','#ffb21f','#ff3a3a'],b:['#e8f8ff','#8fd0ff','#4a8aff']};
  function burst(x,y,k,dir,pal){const n={s:10,b:10,h:26,k:60}[k]||10,p=pal?pal.slice(1,4):HOT[k]||HOT.s,v=k==='k'?12:k==='h'?9:6;
    for(let i=0;i<n;i++){const a=(rnd()-.5)*2.2+(dir>0?0:Math.PI),s=v*(.25+rnd());add({k:'brasa',x,y,vx:Math.cos(a)*s,vy:Math.sin(a)*s-2.4,g:.2,d:.965,t:0,life:26+rnd()*44,c:p[rnd()*3|0],z:rnd()<.3?4:2})}
    if(k!=='b')for(let i=0;i<(k==='s'?3:8);i++)add({k:'fumo',x:x+(rnd()-.5)*24,y:y+(rnd()-.5)*24,vx:dir*rnd()*1.4,vy:-.4-rnd()*.8,g:-.006,d:.97,t:0,life:26+rnd()*22,c:'#b9a3b8',z:8+(rnd()*3|0)*4})}
  function ground(x,dir,n,wet){for(let i=0;i<n;i++){const s=dir||(i&1?1:-1);
    if(wet)add({k:'gota',x:x+s*rnd()*26,y:588,vx:s*(.6+rnd()*3.2),vy:-1.4-rnd()*3.6,g:.24,d:.99,t:0,life:34,c:rnd()<.5?'#cfe6ff':'#8fb4ff',z:2});
    else if(i%2===0)add({k:'fumo',x:x+s*rnd()*30,y:586,vx:s*(.4+rnd()*1.4),vy:-.25-rnd()*.5,g:-.004,d:.96,t:0,life:24+rnd()*20,c:'#c89a6c',z:6+(rnd()*3|0)*2})}}
  function trailOf(x,y,vx,col,big){for(let i=0;i<2;i++)add({k:'brasa',x:x-vx*rnd()*2,y:y+(rnd()-.5)*46*big,vx:vx*.25*rnd(),vy:(rnd()-.5)*1.6,g:-.01,d:.97,t:0,life:16+rnd()*18,c:col,z:rnd()<.3?4:2})}
  function stepFx(){for(const q of fx){q.t++;q.x+=q.vx;q.y+=q.vy;q.vy+=q.g;q.vx*=q.d;if(q.k==='brasa')q.vx+=Math.sin(q.t*.3+q.life)*.05;
      if(q.y>594&&q.vy>0){if(q.k==='gota')q.t=q.life;else{q.y=594;q.vy*=-.38;q.vx*=.7}}}
    fx=fx.filter(q=>q.t<q.life)}
  function drawFx(kind){for(const q of fx)if((q.k==='fumo')===kind){const k=1-q.t/q.life;brush.fillStyle=q.c;
      if(kind){const z=q.z+Math.floor(q.t/8)*2;brush.gain=1;brush.globalAlpha=.16*k;const x=Math.round(q.x/2)*2,y=Math.round(q.y/2)*2;brush.fillRect(x-z,y-z/2,z*2,z);brush.fillRect(x-z/2,y-z,z,z*2)}
      else{brush.gain=q.k==='gota'?1:2.6*k+.4;brush.globalAlpha=q.k==='gota'?.75:Math.min(1,k*2)*(q.t%7===3?.5:1);brush.fillRect(Math.round(q.x/2)*2-q.z/2,Math.round(q.y/2)*2-q.z/2,q.z,q.z)}}
    brush.gain=1;brush.globalAlpha=1}
  function flushRects(cam){if(!nr)return;gl.bindVertexArray(rv);gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferSubData(gl.ARRAY_BUFFER,0,buf,0,nr*36);use(PR.rects,{uCam:cam});gl.drawArrays(gl.TRIANGLES,0,nr*6);nr=0}

  /* ---------- um quadro ----------
     s: {tick, arena:{key,img,i,g}, cam:{x,y,z,sx,sy}, dim, ko, scale, F:[2 lutadores], order, trails, sprites, lights, paint(pincel,antes)} */
  let lastTick=-1;
  function render(s,q){if(lost)return null;size(s.rs||1);const lite=q<2,g=s.arena.g,A=arenaOf(s.arena.key,s.arena.img,g),z=s.cam.z,cam=[z,W/2-s.cam.x*z+s.cam.sx,H/2-s.cam.y*z+s.cam.sy];
    const dt=lastTick<0||s.tick<lastTick?1:Math.min(4,s.tick-lastTick);lastTick=s.tick;for(let i=0;i<dt;i++)stepFx();
    const em3=f=>!!(f.pose&&M3&&M3.has(f.id3)),Fr=s.F.map((f,i)=>{if(!em3(f))return frameOf(f.img,f.fr);const c=M3.draw({...f,slot:i,tick:s.tick,escala:s.scale},g.sol,lite?1.5:Math.min(2.9,s.scale*(s.rs||1)*1.05),lite);f.fr=M3.Q;f.lean=0;return c}),nl=Math.min(NL,s.lights.length),lp=new Float32Array(NL*4),lc=new Float32Array(NL*3);
    for(let i=0;i<nl;i++){const l=s.lights[i],c=rgb(l.c);lp.set([l.x,l.y,l.r,l.v==null?1:l.v],i*4);lc.set(c.map(v=>v*l.a),i*3)}
    const Lu={uNL:nl,uLP:lp,uLC:lc},sun=[g.sol[0],g.sol[1],g.sol[2],0];
    // camada dos lutadores
    bind(LAY);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT);gl.enable(gl.BLEND);gl.blendFunc(gl.ONE,gl.ONE_MINUS_SRC_ALPHA);
    const rect=(f,m)=>{const S=s.scale,x0=-f.fr.ax*S-m,x1=(f.fr.w-f.fr.ax)*S+m;return [f.x+(f.face>0?x0:-x1),f.y-f.fr.ay*S-m,f.x+(f.face>0?x1:-x0),f.y+(f.fr.h-f.fr.ay)*S+m]};
    for(const t of s.trails){const c=frameOf(t.img,t.fr);use(PR.fighter,{uRect:rect(t,0),uCam:cam,uT0:c.a,uT1:c.m,uOther:c.a,uEnv:A.env,uSize:c.s,uK:c.k,uPos:[t.x,t.y,t.face,s.scale/c.k],uAnc:[t.fr.ax*c.k,t.fr.ay*c.k,0,0],uSil:[...rgb(t.c),t.a],uLean:0});quad()}
    for(const i of s.order){const f=s.F[i],o=s.F[1-i],c=Fr[i],oc=Fr[1-i];
      use(PR.fighter,{uRect:rect(f,Math.min(70,Math.hypot(f.vx,f.vy)*1.6+(f.swing?40:0))+Math.abs(f.lean||0)*f.fr.h*s.scale*1.2),uLean:f.lean||0,uCam:cam,uT0:c.a,uT1:c.m,uT2:c.x||c.m,u3d:c.x?1:0,uOther:oc.a,uEnv:A.env,uSize:c.s,uK:c.k,uPos:[f.x,f.y,f.face,s.scale/c.k],uAnc:[f.fr.ax*c.k,f.fr.ay*c.k,0,0],uSil:[0,0,0,0],
        uOPos:[o.x,o.y,o.face,s.scale/oc.k],uOAnc:[o.fr.ax*oc.k,o.fr.ay*oc.k,0,0],uOSize:oc.s,uSun:sun,uKey:g.chave,uRim:g.contorno,uVel:[f.vx,f.vy],uSwing:f.swing,uAlpha:f.alpha,uFlash:f.flash,uDim:s.dim,uTaps:lite?5:10,...Lu});quad()}
    // cena
    gl.disable(gl.BLEND);bind(SC1);const f0=s.F[0],f1=s.F[1],S=s.scale,fu=f=>[f.x,s.ground-f.y,f.face,f.low?1:0],an=(f,c)=>[f.fr.ax*c.k,f.fr.ay*c.k,S/c.k,0];
    use(PR.scene,{uSize:[W,H],uFlip:1,uT0:A.bg,uT1:A.maps,uLayer:LAY.t,uNoise:NOISE,uA0:Fr[0].a,uA1:Fr[1].a,uCam:cam,uKey:g.chave,uFloor:[g.piso[0],g.piso[1],0,0],uSun:sun,uF0:fu(f0),uF1:fu(f1),uN0:an(f0,Fr[0]),uN1:an(f1,Fr[1]),uKs:[Fr[0].k,Fr[1].k],uS0:Fr[0].s,uS1:Fr[1].s,
      uTick:s.tick,uDim:s.dim,uHor:g.horizonte,uIncl:g.incl,uWet:g.molhado?1:0,uArena:s.arena.i,uTaps:lite?4:8,...Lu});full();
    gl.enable(gl.BLEND);s.paint(brush,true);drawFx(true);flushRects(cam);
    const quadros=tras=>{for(const p of s.sprites){if(!!p.tras!==tras)continue;const r=p.fr,k=r.k||1,m=Math.min(80,Math.abs(p.vx)*4),sx=S*p.sx,sy=S*p.sy,x0=p.x-r.ax*sx,x1=x0+r.w*sx,y0=p.y-r.ay*sy;
      use(PR.sprite,{uRect:[Math.min(x0,x1)-m,y0,Math.max(x0,x1)+m,y0+r.h*sy],uCam:cam,uT0:sheetOf(p.img),uPos:[p.x,p.y,r.ax*k,r.ay*k],uFr:[r.x*k,r.y*k,r.w*k,r.h*k],uSc:[sx/k,sy/k],uVel:[p.vx,0],uAlpha:p.a,uGain:.3});quad()}};
    quadros(true); // portal atrás do corpo
    use(PR.layer,{uSize:[W,H],uFlip:1,uT0:LAY.t});full();
    quadros(false);
    drawFx(false);s.paint(brush,false);flushRects(cam);gl.disable(gl.BLEND);
    // luz volumétrica e brilho, em um quarto do tamanho
    bind(VOL);use(PR.volume,{uSize:[W/4,H/4],uFlip:1,uT0:SC1.t,uLayer:LAY.t,uNoise:NOISE,uCam:cam,uKey:g.chave,uSun:sun,uTick:s.tick,uArena:s.arena.i,uTaps:lite?4:8,...Lu});full();
    const bl=(src,dst,d,cut)=>{bind(dst);use(PR.blur,{uSize:[W/4,H/4],uFlip:1,uT0:src,uDir:d,uCut:cut});full()};
    bl(SC1.t,B1,[1,0],HDR?1.02:.93);bl(B1.t,B2,[0,1],0);if(!lite){bl(B2.t,B1,[2.4,0],0);bl(B1.t,B2,[0,2.4],0)}
    const c=g.cor;bind(null);use(PR.final,{uSize:[W,H],uFlip:-1,uT0:SC1.t,uT1:VOL.t,uT2:B2.t,uLift:c.sombras,uGain:c.luzes,uMix:[c.sat*(1-.45*s.ko),c.contraste+.25*s.ko,c.vinheta+.15*s.ko,c.exp]});full();
    return cv}
  // recebe um modelo pronto: bin (ArrayBuffer) e as 3 imagens (cor, relevo, material)
  function add3d(id,bin,imgs){if(m3Falha||!window.PB3D)return false;try{M3=M3||window.PB3D.create(gl,{tex});M3.add(id,bin,imgs);return true}catch(e){m3Falha=true;M3=null;console.warn(e);return false}}
  return {canvas:cv,render,add3d,has3d:id=>!!M3&&M3.has(id),get m3(){return M3},burst,ground,trailOf,HDR,get lost(){return lost},reset(){fx=[];lastTick=-1},get fxCount(){return fx.length},get cacheCount(){return CACHE.size},CMAX,NOISE,error:()=>gl.getError(),
    // para os testes: lê um dos mapas de um quadro ou da arena
    readMap(img,fr){const c=frameOf(img,fr),f=gl.createFramebuffer(),d=new Uint8Array(c.s[0]*c.s[1]*4);gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,c.m,0);gl.readPixels(0,0,c.s[0],c.s[1],gl.RGBA,gl.UNSIGNED_BYTE,d);gl.deleteFramebuffer(f);return d}}}
window.PBGX={create};
})();
