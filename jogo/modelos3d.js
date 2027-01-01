/* Pulso Bravio - lutadores em 3D dentro do motor de luz (graficos.js).
   Cada modelo (assets/3d/<id>.bin e 3 texturas) tem corpo, roupa, cabelo, esqueleto e uma pose para cada quadro desenhado da folha.
   O jogo continua mandando no combate: ele diz o quadro atual e este arquivo leva o esqueleto até a pose daquele quadro,
   com movimento contínuo entre um quadro e outro. A capa e as pontas da faixa são panos simulados.
   O resultado de cada lutador é um "quadro" com cor, normais e material, que o motor ilumina como os desenhos.
   Os arquivos são gerados por codigo/modelos3d/ (ver o README de lá). */
(function(){
'use strict';
const HEAD=`#version 300 es
precision highp float;precision highp int;precision highp sampler2D;precision highp sampler2DShadow;
`;
// medidas do quadro virtual, na unidade das folhas: largura, altura e a âncora nos pés
const Q={w:420,h:360,ax:190,ay:318},PERSP=.10,NB=56;
const VS=(sombra)=>HEAD+`layout(location=0)in vec3 aP;layout(location=1)in vec3 aN;layout(location=2)in vec2 aUV;layout(location=3)in vec4 aC;layout(location=4)in uvec4 aJ;layout(location=5)in vec4 aW;layout(location=6)in vec4 aX;
uniform vec4 uB[${NB*3}];uniform vec3 uMin,uTam,uVento,uCab;uniform vec4 uVista;uniform mat4 uLuz;uniform float uPano,uT;
out vec3 vN,vL;out vec2 vUV;out vec4 vC;out vec4 vX;out vec3 r0,r1,r2;
void main(){vec3 p,n;mat3 R=mat3(1.);
  if(uPano>.5){p=aP;n=aN;}
  else{vec4 a=vec4(0),b=vec4(0),c=vec4(0);for(int i=0;i<4;i++){int j=int(aJ[i])*3;a+=uB[j]*aW[i];b+=uB[j+1]*aW[i];c+=uB[j+2]*aW[i];}
    vec4 q=vec4(uMin+aP*uTam,1.);p=vec3(dot(a,q),dot(b,q),dot(c,q));R=mat3(vec3(a.x,b.x,c.x),vec3(a.y,b.y,c.y),vec3(a.z,b.z,c.z));n=R*aN;
    if(aX.x*255.>.5&&aX.x*255.<1.5){float s=aX.y;p+=(uVento*s+vec3(.006,.004,.005)*sin(uT*.07+q.xyz*24.)*s);} } // cabelo balança pela ponta
  vN=n;vUV=aUV;vC=aC;vX=vec4(aX.x*255.,aX.yzw);r0=R[0];r1=R[1];r2=R[2];vec4 l=uLuz*vec4(p,1.);vL=l.xyz*.5+.5;
  ${sombra?'gl_Position=l;':`float k=1.+p.z*${PERSP.toFixed(2)};vec2 s=vec2(p.x,(p.y-1.)*k+1.);s.x*=k;gl_Position=vec4(s.x*uVista.x+uVista.y,-(s.y*uVista.z+uVista.w),-p.z*.3,1.);`}}`;
const FS_SOMBRA=HEAD+`void main(){}`;
const FS=HEAD+`in vec3 vN,vL;in vec2 vUV;in vec4 vC,vX;in vec3 r0,r1,r2;uniform sampler2D uCor,uRel,uMat;uniform sampler2DShadow uSomb;uniform vec3 uDirL,uForro,uBorda;uniform float uPano,uTemBorda,uNu;
layout(location=0)out vec4 o0;layout(location=1)out vec4 o1;layout(location=2)out vec4 o2;
float h1(float x){return fract(sin(x*91.345)*47453.5453);}
float vn(float x){float i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(h1(i),h1(i+1.),f);}
void main(){vec3 n=normalize(vN),c;float ro=.5,me=0.,pele=0.,ao=vX.w;int m=int(vX.x+.5);
  if(uPano>.5){ // capa e faixa: por fora, forro por dentro e vivo dourado na borda
    bool dentro=n.z*(gl_FrontFacing?1.:-1.)<0.;n=faceforward(n,vec3(0,0,-1),n);c=(vC.a>.5)?vC.rgb:uForro;
    float e=min(min(vUV.x,1.-vUV.x)*uNu*.84*(1.+1.3*vUV.y),(1.-vUV.y)*vX.z*40.);float b=uTemBorda*smoothstep(.72,.60,e);
    float fio=(vn(vUV.x*900.)+vn(vUV.y*700.))*.5;c*=.86+.28*fio;ro=.72;c=mix(c,uBorda*(.8+.4*fio),b);ro=mix(ro,.45,b);me=b*.45;ao=1.;}
  else if(m==0){vec4 t=texture(uCor,vUV);c=t.rgb;c*=c;vec3 q=texture(uRel,vUV).rgb*2.-1.;n=normalize(mat3(r0,r1,r2)*q);vec3 x=texture(uMat,vUV).rgb;ao=x.r;ro=x.g;me=smoothstep(.72,.9,x.b);pele=me>.1?0.:smoothstep(.25,.45,x.b);c=sqrt(c);}
  else if(m==1){float u=vX.z*9.,f=vn(u*3.+vC.r*40.)*.6+vn(u*9.+vC.g*60.)*.4;c=vC.rgb*(.74+.5*f);n=normalize(n+vec3(f-.5,0.,0.)*.55);ro=.40+.16*f;ao*=.7+.3*f;}
  else if(m==2){c=vC.rgb;ro=.74;}
  else if(m==3){c=vC.rgb;ro=.24;me=1.;}
  else if(m==4){c=vC.rgb;ro=.42;}
  else{if(vX.z<.2)discard;float b=smoothstep(.245,.235,vX.z);c=mix(vC.rgb,vec3(.85,.64,.26),b);ro=mix(.72,.3,b);me=b;}
  // sombra do próprio corpo (mapa de sombra da luz principal)
  float nl=dot(n,uDirL),s=0.;vec3 l=vL;l.z-=.0035+.006*(1.-clamp(nl,0.,1.));for(int i=0;i<9;i++)s+=texture(uSomb,vec3(l.xy+vec2(float(i%3)-1.,float(i/3)-1.)*1.3/768.,l.z));s/=9.;
  o0=vec4(c,1.);o1=vec4(n.x*.5+.5,-n.y*.5+.5,clamp(ro,.05,1.),ao);o2=vec4(me,pele,s,n.z*.5+.5);}`;

/* ---------- contas ---------- */
const qmul=(a,b)=>[a[3]*b[0]+a[0]*b[3]+a[1]*b[2]-a[2]*b[1],a[3]*b[1]-a[0]*b[2]+a[1]*b[3]+a[2]*b[0],a[3]*b[2]+a[0]*b[1]-a[1]*b[0]+a[2]*b[3],a[3]*b[3]-a[0]*b[0]-a[1]*b[1]-a[2]*b[2]];
const qrot=(x,y,z,a)=>{const s=Math.sin(a/2);return [x*s,y*s,z*s,Math.cos(a/2)]};
function nlerp(a,ai,b,bi,k){let d=0;for(let i=0;i<4;i++)d+=a[ai+i]*b[bi+i];const s=d<0?-1:1;let l=0;for(let i=0;i<4;i++){a[ai+i]+=(b[bi+i]*s-a[ai+i])*k;l+=a[ai+i]*a[ai+i]}l=1/Math.sqrt(l);for(let i=0;i<4;i++)a[ai+i]*=l}

function create(gl,tools){
  const prog=(vs,fs)=>{const p=gl.createProgram();for(const [t,s] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){const h=gl.createShader(t);gl.shaderSource(h,s);gl.compileShader(h);if(!gl.getShaderParameter(h,gl.COMPILE_STATUS))throw new Error('modelos3d: '+gl.getShaderInfoLog(h));gl.attachShader(p,h)}
    gl.linkProgram(p);if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw new Error('modelos3d: '+gl.getProgramInfoLog(p));const u={};const n=gl.getProgramParameter(p,gl.ACTIVE_UNIFORMS);for(let i=0;i<n;i++){const s=gl.getActiveUniform(p,i).name;u[s.replace('[0]','')]=gl.getUniformLocation(p,s)}return {p,u}};
  let P1=null,PS=null;const MOD=new Map(),EST=new Map(),ALVO=new Map();
  // mapa de sombra, um para cada lutador na vez dele
  let SOM=null;
  function sombra(){if(SOM)return SOM;const t=gl.createTexture();gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,t);gl.texImage2D(gl.TEXTURE_2D,0,gl.DEPTH_COMPONENT16,768,768,0,gl.DEPTH_COMPONENT,gl.UNSIGNED_SHORT,null);
    for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.LINEAR],[gl.TEXTURE_MAG_FILTER,gl.LINEAR],[gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE],[gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE],[gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL]])gl.texParameteri(gl.TEXTURE_2D,k,v);
    const f=gl.createFramebuffer();gl.bindFramebuffer(gl.FRAMEBUFFER,f);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,t,0);gl.drawBuffers([gl.NONE]);return SOM={t,f}}
  // alvo de um lutador: 3 texturas, com suavização de serrilhado na placa
  function alvo(slot,k){let a=ALVO.get(slot);const w=Math.round(Q.w*k),h=Math.round(Q.h*k);if(a&&a.w===w)return a;if(a){gl.deleteFramebuffer(a.ms);gl.deleteFramebuffer(a.f);a.rb.forEach(r=>gl.deleteRenderbuffer(r));a.t.forEach(t=>gl.deleteTexture(t))}
    const am=Math.min(4,gl.getParameter(gl.MAX_SAMPLES)),ms=gl.createFramebuffer(),f=gl.createFramebuffer(),rb=[],t=[];gl.bindFramebuffer(gl.FRAMEBUFFER,ms);
    for(let i=0;i<4;i++){const r=gl.createRenderbuffer();gl.bindRenderbuffer(gl.RENDERBUFFER,r);gl.renderbufferStorageMultisample(gl.RENDERBUFFER,am,i<3?gl.RGBA8:gl.DEPTH_COMPONENT16,w,h);gl.framebufferRenderbuffer(gl.FRAMEBUFFER,i<3?gl.COLOR_ATTACHMENT0+i:gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,r);rb.push(r)}
    gl.drawBuffers([gl.COLOR_ATTACHMENT0,gl.COLOR_ATTACHMENT1,gl.COLOR_ATTACHMENT2]);gl.bindFramebuffer(gl.FRAMEBUFFER,f);
    for(let i=0;i<3;i++){const x=tools.tex(i?gl.LINEAR:gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0+i,gl.TEXTURE_2D,x,0);t.push(x)}
    a={ms,f,rb,t,w,h,k};ALVO.set(slot,a);return a}

  /* ---------- modelo ---------- */
  function add(id,buf,imgs){if(!P1){P1=prog(VS(false),FS);PS=prog(VS(true),FS_SOMBRA)}
    const n=new DataView(buf).getUint32(0,true),h=JSON.parse(new TextDecoder().decode(new Uint8Array(buf,4,n))),o=4+n,vb=gl.createBuffer(),ib=gl.createBuffer(),vao=gl.createVertexArray();
    gl.bindVertexArray(vao);gl.bindBuffer(gl.ARRAY_BUFFER,vb);gl.bufferData(gl.ARRAY_BUFFER,new Uint8Array(buf,o,h.nv*32),gl.STATIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint8Array(buf,o+h.nv*32,h.nf*12),gl.STATIC_DRAW);
    const at=(i,s,t,nm,of)=>{gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,s,t,nm,32,of)};
    at(0,3,gl.UNSIGNED_SHORT,true,0);at(1,3,gl.BYTE,true,8);at(2,2,gl.UNSIGNED_SHORT,true,12);at(3,4,gl.UNSIGNED_BYTE,true,16);gl.enableVertexAttribArray(4);gl.vertexAttribIPointer(4,4,gl.UNSIGNED_BYTE,32,20);at(5,4,gl.UNSIGNED_BYTE,true,24);at(6,4,gl.UNSIGNED_BYTE,true,28);gl.bindVertexArray(null);
    const q=new Int16Array(buf.slice(o+h.nv*32+h.nf*12)),quats=new Float32Array(q.length);for(let i=0;i<q.length;i++)quats[i]=q[i]/32767;
    const af=gl.getExtension('EXT_texture_filter_anisotropic'),tx=imgs.map(im=>{const t=tools.tex(gl.LINEAR_MIPMAP_LINEAR,gl.LINEAR);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.NONE);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,im);gl.pixelStorei(gl.UNPACK_COLORSPACE_CONVERSION_WEBGL,gl.BROWSER_DEFAULT_WEBGL);gl.generateMipmap(gl.TEXTURE_2D);if(af)gl.texParameterf(gl.TEXTURE_2D,af.TEXTURE_MAX_ANISOTROPY_EXT,4);return t});
    const I={};h.ossos.forEach((b,i)=>I[b]=i);const qi={};h.quadros.forEach((f,i)=>qi[f]=i);
    MOD.set(id,{h,vao,quats,tx,I,qi,nu:h.usados.length})}

  /* ---------- pose ---------- */
  const ALONGA=new Set(['anteL','antbL','maoL','anteR','antbR','maoR']);
  function novo(M){const e={q:new Float32Array(M.nu*4),r:[0,0,0],s:[1,1],m:[0,0,0],mL:[1,0,0],mR:[1,0,0],tick:-1,G:new Float32Array(M.h.ossos.length*4),X:new Float32Array(M.h.ossos.length*3),B:new Float32Array(NB*12),pan:null,vento:[0,0,0],x:0,y:0,lean:0};return e}
  function alvoPose(M,i,e,k){for(let b=0;b<M.nu;b++)nlerp(e.q,b*4,M.quats,(i*M.nu+b)*4,k);
    for(let a=0;a<3;a++)e.r[a]+=(M.h.raiz[i][a]-e.r[a])*k;for(let a=0;a<2;a++)e.s[a]+=(M.h.est[i][a]-e.s[a])*Math.min(1,k*1.3);
    for(let a=0;a<3;a++){e.mL[a]+=((M.h.mao[i][0]===a?1:0)-e.mL[a])*k;e.mR[a]+=((M.h.mao[i][1]===a?1:0)-e.mR[a])*k}}
  const EIXO={col2:[1,0,0],peito:[1,0,0]};
  function esqueleto(M,e,f){const h=M.h,n=h.ossos.length,L=new Array(n),G=e.G,X=e.X,J=h.J;
    h.usados.forEach((b,i)=>{L[b]=[e.q[i*4],e.q[i*4+1],e.q[i*4+2],e.q[i*4+3]]});
    h.dedos.forEach((b,i)=>{const m=h.ossos[b].endsWith('L')?e.mL:e.mR,q=new Float32Array(4);for(let a=0;a<3;a++){const t=h.maos[a][i];for(let c=0;c<4;c++)q[c]+=t[c]*m[a]}const l=Math.hypot(...q)||1;L[b]=[q[0]/l,q[1]/l,q[2]/l,q[3]/l]});
    // respiração e balanço de guarda
    const t=f.tick*.055+(f.slot?1.7:0),am=e.calma;L[M.I.peito]=qmul(L[M.I.peito],qrot(1,0,0,-.028*Math.sin(t)*am));L[M.I.col2]=qmul(L[M.I.col2],qrot(1,0,0,.016*Math.sin(t+.6)*am));
    for(const s of ['L','R']){L[M.I['braco'+s]]=qmul(L[M.I['braco'+s]],qrot(1,0,0,.035*Math.sin(t+.9+(s==='L'?0:.7))*am))}
    const le=e.lean,cl=Math.cos(le),sl=Math.sin(le);
    for(let j=0;j<n;j++){const p=h.pais[j];let q,x,y,z;
      if(p<0){q=qmul(qrot(0,0,1,-le),L[j]);const rx=e.r[0],ry=e.r[1]-.012*Math.sin(t+.3)*am*.6;x=rx*cl+ry*sl;y=-rx*sl+ry*cl;z=e.r[2]}
      else{const a=G[p*4],b=G[p*4+1],c=G[p*4+2],d=G[p*4+3],k=ALONGA.has(h.ossos[j])?e.s[h.ossos[j].endsWith('L')?0:1]:1,vx=(J[j][0]-J[p][0])*k,vy=(J[j][1]-J[p][1])*k,vz=(J[j][2]-J[p][2])*k,tx=2*(b*vz-c*vy),ty=2*(c*vx-a*vz),tz=2*(a*vy-b*vx);
        x=X[p*3]+vx+d*tx+b*tz-c*ty;y=X[p*3+1]+vy+d*ty+c*tx-a*tz;z=X[p*3+2]+vz+d*tz+a*ty-b*tx;q=qmul([a,b,c,d],L[j])}
      G.set(q,j*4);X[j*3]=x;X[j*3+1]=y;X[j*3+2]=z;
      // matriz do osso; o braço elástico estica também a malha, no sentido do osso
      const [a,b,c,d]=q,m=[1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d),2*(a*b+c*d),1-2*(a*a+c*c),2*(b*c-a*d),2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)],nm=h.ossos[j],es=/^(braco|ante|antb)[LR]$/.test(nm)?e.s[nm.endsWith('L')?0:1]:1;
      if(es>1.001){const w=j+1,ux=J[w][0]-J[j][0],uy=J[w][1]-J[j][1],uz=J[w][2]-J[j][2],l=Math.hypot(ux,uy,uz),u=[ux/l,uy/l,uz/l],af=1/Math.sqrt(es);
        for(let r=0;r<3;r++){const v=m[r*3]*u[0]+m[r*3+1]*u[1]+m[r*3+2]*u[2];for(let s=0;s<3;s++)m[r*3+s]=m[r*3+s]*af+v*u[s]*(es-af)}}
      for(let r=0;r<3;r++){const o=j*12+r*4;e.B[o]=m[r*3];e.B[o+1]=m[r*3+1];e.B[o+2]=m[r*3+2];e.B[o+3]=(r===0?x:r===1?y:z)-(m[r*3]*J[j][0]+m[r*3+1]*J[j][1]+m[r*3+2]*J[j][2])}}}
  const ponto=(e,j,p,o)=>{const B=e.B,b=j*12;o[0]=B[b]*p[0]+B[b+1]*p[1]+B[b+2]*p[2]+B[b+3];o[1]=B[b+4]*p[0]+B[b+5]*p[1]+B[b+6]*p[2]+B[b+7];o[2]=B[b+8]*p[0]+B[b+9]*p[1]+B[b+10]*p[2]+B[b+11];return o};

  /* ---------- panos: partículas ligadas por distância, presas em cima e empurradas para fora do corpo ---------- */
  function panos(M,e){e.pan=M.h.panos.map(d=>{const n=d.nu*d.nv,p=new Float32Array(n*3),v=gl.createVertexArray(),b=gl.createBuffer(),ib=gl.createBuffer(),ix=[];for(let j=0;j<d.nv-1;j++)for(let i=0;i<d.nu-1;i++){const a=j*d.nu+i;ix.push(a,a+1,a+d.nu,a+1,a+d.nu+1,a+d.nu)}
      gl.bindVertexArray(v);gl.bindBuffer(gl.ARRAY_BUFFER,b);gl.bufferData(gl.ARRAY_BUFFER,n*64,gl.DYNAMIC_DRAW);gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER,ib);gl.bufferData(gl.ELEMENT_ARRAY_BUFFER,new Uint16Array(ix),gl.STATIC_DRAW);
      [[0,3,0],[1,3,12],[2,2,24],[3,4,32],[6,4,48]].forEach(([l,s,o])=>{gl.enableVertexAttribArray(l);gl.vertexAttribPointer(l,s,gl.FLOAT,false,64,o)});gl.enableVertexAttribArray(4);gl.vertexAttribIPointer(4,4,gl.UNSIGNED_BYTE,64,0);gl.bindVertexArray(null); // o 4 não é usado no pano, mas precisa ser inteiro
      const q={d,n,p,o:new Float32Array(n*3),v,b,ni:ix.length,buf:new Float32Array(n*16),pin:new Float32Array(d.nu*3),dir:new Float32Array(d.nu*3)};solta(M,e,q);return q})}
  const _a=[0,0,0],_b=[0,0,0];
  function pinos(M,e,q){const d=q.d,j=M.I[d.osso];for(let i=0;i<d.nu;i++){ponto(e,j,d.pinos[i],_a);const P=d.pinos[i],D=d.dir[i];ponto(e,j,[P[0]+D[0],P[1]+D[1],P[2]+D[2]],_b);for(let a=0;a<3;a++){q.pin[i*3+a]=_a[a];q.dir[i*3+a]=_b[a]-_a[a]}}}
  function solta(M,e,q){const d=q.d;pinos(M,e,q);for(let j=0;j<d.nv;j++)for(let i=0;i<d.nu;i++){const s=d.comp[i]*j/(d.nv-1),o=(j*d.nu+i)*3,ab=Math.min(s,.14);q.p[o]=q.pin[i*3]+q.dir[i*3]*ab;q.p[o+1]=q.pin[i*3+1]+q.dir[i*3+1]*ab-Math.max(0,s-.10);q.p[o+2]=q.pin[i*3+2]+q.dir[i*3+2]*ab}q.o.set(q.p)}
  const CAPS=[['quadril','col2',.150],['col2','peito',.140],['bracoL','bracoR',.082],['bracoL','anteL',.062],['bracoR','anteR',.062],['anteL','maoL',.05],['anteR','maoR',.05],['coxaL','pernaL',.100],['coxaR','pernaR',.100],['pernaL','peL',.068],['pernaR','peR',.068],['coxaL','coxaR',.125],['pescoco','cabeca',.075]];
  function passoPano(M,e,q,dx,dy){const d=q.d,p=q.p,o=q.o,nu=d.nu,nv=d.nv,g=-.00235,t=e.tick;pinos(M,e,q);
    // o lutador anda: para o pano, é como um vento ao contrário
    for(let k=nu;k<q.n;k++){const a=k*3,vx=(p[a]-o[a])*.965-dx*.07,vy=(p[a+1]-o[a+1])*.965-dy*.07,vz=(p[a+2]-o[a+2])*.965,ic=(k%nu)*3,inf=d.infla?.00085*Math.min(1,(k/nu)/6):0,w=.00030*Math.sin(t*.045+p[a+1]*3.+p[a+2]*5.)-.00080;o[a]=p[a];o[a+1]=p[a+1];o[a+2]=p[a+2];p[a]+=Math.max(-.06,Math.min(.06,vx))+w+q.dir[ic]*inf;p[a+1]+=Math.max(-.06,Math.min(.06,vy))+g;p[a+2]+=Math.max(-.06,Math.min(.06,vz))-.00006+q.dir[ic+2]*inf}
    const caps=CAPS.map(([a,b,r])=>{const i=M.I[a]*3,j=M.I[b]*3,X=e.X;return [X[i],X[i+1],X[i+2],X[j]-X[i],X[j+1]-X[i+1],X[j+2]-X[i+2],r]});
    const liga=(a,b,c,fa)=>{a*=3;b*=3;const x=p[b]-p[a],y=p[b+1]-p[a+1],z=p[b+2]-p[a+2],l=Math.hypot(x,y,z)||1e-6;let f=(l-c)/l*.5*fa;if(a<nu*3){f*=2;p[b]-=x*f;p[b+1]-=y*f;p[b+2]-=z*f}else{p[a]+=x*f;p[a+1]+=y*f;p[a+2]+=z*f;p[b]-=x*f;p[b+1]-=y*f;p[b+2]-=z*f}};
    if(!q.lu){q.lu=[];for(let i=0;i<nu-1;i++){const A=d.pinos[i],B=d.pinos[i+1];q.lu.push(Math.hypot(A[0]-B[0],A[1]-B[1],A[2]-B[2]))}}
    for(let it=0;it<5;it++){for(let i=0;i<nu;i++)for(let a=0;a<3;a++)p[i*3+a]=q.pin[i*3+a];
      for(let j=0;j<nv;j++){const ab=1+d.abre*j/(nv-1);for(let i=0;i<nu;i++){const k=j*nu+i;if(j<nv-1)liga(k,k+nu,d.comp[i]/(nv-1),1);if(i<nu-1&&j>0){const c=q.lu[i]*ab,a3=k*3,l=Math.hypot(p[a3+3]-p[a3],p[a3+4]-p[a3+1],p[a3+5]-p[a3+2]);liga(k,k+1,c,l>c?.9:.6)}if(j<nv-2)liga(k,k+2*nu,2*d.comp[i]/(nv-1),.12)}}
      for(let k=nu;k<q.n;k++){const a=k*3;for(const c of caps){const x=p[a]-c[0],y=p[a+1]-c[1],z=p[a+2]-c[2],l2=c[3]*c[3]+c[4]*c[4]+c[5]*c[5],s=Math.max(0,Math.min(1,(x*c[3]+y*c[4]+z*c[5])/l2)),u=x-c[3]*s,v=y-c[4]*s,w=z-c[5]*s,l=u*u+v*v+w*w,r=c[6];if(l<r*r&&l>1e-9){const f=r/Math.sqrt(l)-1;p[a]+=u*f;p[a+1]+=v*f;p[a+2]+=w*f}}
        if(p[a+1]<.012){p[a+1]=.012;o[a]=p[a]+(o[a]-p[a])*.5;o[a+2]=p[a+2]+(o[a+2]-p[a+2])*.5}}}}
  function malhaPano(q){const d=q.d,nu=d.nu,nv=d.nv,p=q.p,B=q.buf;for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){const k=j*nu+i,a=k*3,l=Math.max(0,i-1)+j*nu,r=Math.min(nu-1,i+1)+j*nu,u=i+Math.max(0,j-1)*nu,b=i+Math.min(nv-1,j+1)*nu,
      x1=p[r*3]-p[l*3],y1=p[r*3+1]-p[l*3+1],z1=p[r*3+2]-p[l*3+2],x2=p[b*3]-p[u*3],y2=p[b*3+1]-p[u*3+1],z2=p[b*3+2]-p[u*3+2];let nx=y2*z1-z2*y1,ny=z2*x1-x2*z1,nz=x2*y1-y2*x1;const n=Math.hypot(nx,ny,nz)||1,o=k*16;
      B[o]=p[a];B[o+1]=p[a+1];B[o+2]=p[a+2];B[o+3]=nx/n;B[o+4]=ny/n;B[o+5]=nz/n;B[o+6]=i/(nu-1);B[o+7]=j/(nv-1);B[o+8]=d.cor[0];B[o+9]=d.cor[1];B[o+10]=d.cor[2];B[o+11]=1;B[o+12]=2/255;B[o+13]=0;B[o+14]=d.comp[i];B[o+15]=1}
    gl.bindBuffer(gl.ARRAY_BUFFER,q.b);gl.bufferSubData(gl.ARRAY_BUFFER,0,B)}

  /* ---------- um lutador ---------- f: {slot,id3,pose,tick,x,y,face,lean,vivo}; sol: [x,y,z] da arena; k: pontos por medida */
  const RAPIDO=/^(jab|strong|kick|hkick|cpunch|ckick|jp|jk|spec|super|grab|hit|ko)/,CALMO=/^(idle|block|crouch|cblock|win)/;
  function passo(M,e,f){const i=M.qi[f.pose]==null?M.qi.idle0:M.qi[f.pose],dt=e.tick<0||f.tick<e.tick||f.tick-e.tick>30?-1:f.tick-e.tick,calmo=CALMO.test(f.pose),esc=M.h.esc*f.escala;
    const le=(f.lean||0)*f.face;
    if(dt<0){e.calma=calmo?1:0;e.lean=le;alvoPose(M,i,e,1);e.q.set(M.quats.subarray(i*M.nu*4,(i+1)*M.nu*4));e.tick=f.tick;e.x=f.x;e.y=f.y;e.face=f.face;esqueleto(M,e,f);if(!e.pan)panos(M,e);else e.pan.forEach(q=>solta(M,e,q));for(let s=0;s<40;s++)for(const q of e.pan)passoPano(M,e,q,0,0);e.pan.forEach(malhaPano);return}
    if(!dt)return;
    const k=RAPIDO.test(f.pose)?.42:calmo?.20:.28;let dx=(f.x-e.x)*f.face/esc,dy=-(f.y-e.y)/esc;if(Math.abs(dx)>.6||Math.abs(dy)>.6||e.face!==f.face){dx=dy=0}
    for(let s=0;s<Math.min(dt,4);s++){e.tick=f.tick;alvoPose(M,i,e,k);e.calma+=((calmo?1:.15)-e.calma)*.1;e.lean+=(le-e.lean)*.4;esqueleto(M,e,f);for(const q of e.pan)passoPano(M,e,q,dx/dt,dy/dt);
      const c=M.I.cabeca*3,v=[-(e.X[c]-(e.cx==null?e.X[c]:e.cx))-dx/dt,-(e.X[c+1]-(e.cy==null?e.X[c+1]:e.cy))-dy/dt];e.cx=e.X[c];e.cy=e.X[c+1];for(let a=0;a<2;a++)e.vento[a]+=(Math.max(-.07,Math.min(.07,v[a]*1.6))-e.vento[a])*.22}
    e.x=f.x;e.y=f.y;e.face=f.face;e.pan.forEach(malhaPano)}
  function desenha(f,sol,k,lite){const M=MOD.get(f.id3);let e=EST.get(f.slot);if(!e||e.id!==f.id3){e=novo(M);e.id=f.id3;EST.set(f.slot,e)}passo(M,e,f);
    const A=alvo(f.slot,k),S=sombra(),h=M.h;
    // luz principal no espaço do lutador (ele é espelhado quando olha para a esquerda)
    const cl=v=>Math.max(-1.2,Math.min(1.2,v)),l=[cl((sol[0]-f.x)/420)*f.face,-cl((sol[1]-(f.y-150))/420),sol[2]],ln=Math.hypot(...l),d=l.map(v=>v/ln);
    const cx=e.X[0],cy=Math.max(.75,e.X[1]),R=1.5,up=Math.abs(d[1])>.95?[1,0,0]:[0,1,0];let sx=[up[1]*d[2]-up[2]*d[1],up[2]*d[0]-up[0]*d[2],up[0]*d[1]-up[1]*d[0]];const sl=Math.hypot(...sx);sx=sx.map(v=>v/sl);const sy=[d[1]*sx[2]-d[2]*sx[1],d[2]*sx[0]-d[0]*sx[2],d[0]*sx[1]-d[1]*sx[0]],c=[cx,cy,0],dt=(a)=>-(a[0]*c[0]+a[1]*c[1]+a[2]*c[2])/R;
    const LZ=new Float32Array([sx[0]/R,sy[0]/R,-d[0]/R,0,sx[1]/R,sy[1]/R,-d[1]/R,0,sx[2]/R,sy[2]/R,-d[2]/R,0,dt(sx),dt(sy),-dt(d),1]);
    const esc=h.esc,px=2*esc/Q.w,py=2*esc/Q.h,vista=[px,2*Q.ax/Q.w-1,py,1-2*Q.ay/Q.h];
    gl.disable(gl.BLEND);gl.enable(gl.DEPTH_TEST);gl.depthMask(true);gl.depthFunc(gl.LEQUAL);
    const cena=(P,som)=>{gl.useProgram(P.p);const u=P.u;gl.uniform4fv(u.uB,e.B);gl.uniform3fv(u.uMin,h.min);gl.uniform3fv(u.uTam,h.max.map((v,i)=>v-h.min[i]));gl.uniform3fv(u.uVento,e.vento);gl.uniformMatrix4fv(u.uLuz,false,LZ);if(u.uVista)gl.uniform4fv(u.uVista,vista);gl.uniform1f(u.uT,f.tick);gl.uniform1f(u.uPano,0);
      if(!som){[M.tx[0],M.tx[1],M.tx[2],S.t].forEach((t,i)=>{gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,t)});gl.uniform1i(u.uCor,0);gl.uniform1i(u.uRel,1);gl.uniform1i(u.uMat,2);gl.uniform1i(u.uSomb,3);gl.uniform3fv(u.uDirL,d)}
      gl.bindVertexArray(M.vao);gl.drawElements(gl.TRIANGLES,h.nf*3,gl.UNSIGNED_INT,0);gl.uniform1f(u.uPano,1);
      for(const q of e.pan){if(!som){gl.uniform3fv(u.uForro,q.d.forro);gl.uniform3fv(u.uBorda,q.d.borda||[0,0,0]);gl.uniform1f(u.uTemBorda,q.d.borda?1:0);gl.uniform1f(u.uNu,q.d.nu-1)}gl.bindVertexArray(q.v);gl.drawElements(gl.TRIANGLES,q.ni,gl.UNSIGNED_SHORT,0)}};
    gl.bindFramebuffer(gl.FRAMEBUFFER,S.f);gl.viewport(0,0,768,768);gl.clear(gl.DEPTH_BUFFER_BIT);gl.enable(gl.POLYGON_OFFSET_FILL);gl.polygonOffset(1.5,2);cena(PS,true);gl.disable(gl.POLYGON_OFFSET_FILL);
    gl.bindFramebuffer(gl.FRAMEBUFFER,A.ms);gl.viewport(0,0,A.w,A.h);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);cena(P1,false);gl.disable(gl.DEPTH_TEST);gl.bindVertexArray(null);
    gl.bindFramebuffer(gl.READ_FRAMEBUFFER,A.ms);gl.bindFramebuffer(gl.DRAW_FRAMEBUFFER,A.f);const N=gl.NONE,CA=gl.COLOR_ATTACHMENT0;
    for(let i=0;i<3;i++){gl.readBuffer(CA+i);gl.drawBuffers([i===0?CA:N,i===1?CA+1:N,i===2?CA+2:N]);gl.blitFramebuffer(0,0,A.w,A.h,0,0,A.w,A.h,gl.COLOR_BUFFER_BIT,gl.NEAREST)}
    gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,A.t[0]);gl.generateMipmap(gl.TEXTURE_2D);
    return {a:A.t[0],m:A.t[1],x:A.t[2],s:[A.w,A.h],k:A.w/Q.w}}
  /* efeito pintado no quadro (magia, laço), recortado da folha: {k, q:{pose:{x,y,w,h,ax,ay,tras}}} */
  const efeito=(id,pose)=>{const m=MOD.get(id),e=m&&m.h.efeitos,q=e&&e.q[pose];return q?{x:q.x/e.k,y:q.y/e.k,w:q.w/e.k,h:q.h/e.k,ax:q.ax/e.k,ay:q.ay/e.k,k:e.k,tras:!!q.tras}:null};
  return {add,efeito,has:id=>MOD.has(id),draw:desenha,Q,reset(){EST.clear()},state:s=>EST.get(s),MOD}}
window.PB3D={create,Q};
})();
