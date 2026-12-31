// Testes do motor de luz (jogo/graficos.js).
// Uso (na raiz do repositório):  node testes/graficos.test.mjs
// O navegador de teste não tem placa de vídeo: ?gx=1 obriga o motor a rodar em software, e sem ele o jogo deve cair no desenho 2D.
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.js':'text/javascript','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2'};
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
let pass=0,fail=0;const out=[],errs=[];
async function open(q){const page=await browser.newPage({viewport:{width:1152,height:648}});page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='warning'&&/graficos|TypeError|ReferenceError/.test(m.text()))errs.push(m.text())});
  await page.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await page.goto('http://pulso.teste/index.html?teste'+q);await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  await page.evaluate(()=>{PB.manual(true);window.H={go(a,b,ar,x1=400,x2=760){PB.match(a,b,'2p');PB.arena=ar;PB.phase='fight';PB.hitstop=0;PB.P1.x=x1;PB.P2.x=x2;for(const k in PB.held)PB.held[k]=false},
    st(n){for(let i=0;i<n;i++)PB.update()},
    // cor média de um retângulo do último quadro do motor
    px(x,y,w,h){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.drawImage(document.getElementById('c'),x,y,w,h,0,0,w,h);const d=g.getImageData(0,0,w,h).data,s=[0,0,0];for(let i=0;i<d.length;i+=4)for(let q=0;q<3;q++)s[q]+=d[i+q];return s.map(v=>v*4/d.length)}}});return page}
async function test(page,name,fn){let r;try{r=await page.evaluate(fn)}catch(e){r=e.message.split('\n')[0]}if(r===true){pass++;out.push('  ok   '+name)}else{fail++;out.push('  FALHA '+name+'  → '+JSON.stringify(r))}}

const [soft,pg]=await Promise.all([open(''),open('&gx=1')]);
await test(soft,'Sem placa de vídeo o motor não liga e a luta sai no desenho 2D',()=>{H.go('iris','breu',0);H.st(3);PB.draw();const p=H.px(560,300,40,40);return !PB.GX&&p[0]+p[1]+p[2]>30||{gx:!!PB.GX,p}});

await test(pg,'O motor liga e desenha as duas arenas sem erro de WebGL, nos dois níveis',()=>{const r=[];
  for(const q of [2,1])for(const a of [0,1]){PB.GXQ=q;H.go('dalia','lastro',a);H.st(3);PB.draw();r.push(!!PB.GX&&!PB.GX.error()&&H.px(500,300,60,60).some(v=>v>30))}PB.GXQ=2;return r.every(Boolean)||r});

await test(pg,'Mapas de todo o elenco: normais apontam para fora dos dois lados, rugosidade e oclusão variam',()=>{const bad=[];
  for(const id of Object.keys(PB.CH)){const fr=PB.frames(id,'idle')[0],d=PB.GX.readMap(PB.sheet(id),fr),w=fr.w*fr.k,h=fr.h*fr.k,al=PB.silBuf(id,fr,'#000000').getContext('2d').getImageData(0,0,w,h).data;
    let L=0,R=0,nl=0,nr=0,r0=255,r1=0,a0=255,a1=0;for(let y=0;y<h;y++){let x0=-1,x1=-1;for(let x=0;x<w;x++)if(al[(y*w+x)*4+3]>127){if(x0<0)x0=x;x1=x;const i=(y*w+x)*4;r0=Math.min(r0,d[i+2]);r1=Math.max(r1,d[i+2]);a0=Math.min(a0,d[i+3]);a1=Math.max(a1,d[i+3])}
      if(x1-x0>20){L+=d[(y*w+x0+2)*4]-127.5;nl++;R+=d[(y*w+x1-2)*4]-127.5;nr++}}
    if(!(L/nl<-20&&R/nr>20&&r1-r0>50&&a1-a0>30))bad.push([id,L/nl,R/nr,r1-r0,a1-a0])}return !bad.length||bad});

await test(pg,'Sombra e contato escurecem o chão junto dos pés; o piso molhado reflete o lutador',()=>{
  const at=(ar,x,box)=>{H.go('lastro','breu',ar,x,1000);H.st(2);PB.draw();return H.px(...box)},sum=p=>p[0]+p[1]+p[2];
  const s1=sum(at(0,560,[545,578,30,10])),s0=sum(at(0,250,[545,578,30,10]));const r1=at(1,560,[500,600,120,30]),r0=at(1,250,[500,600,120,30]);
  const dif=Math.abs(r1[0]-r0[0])+Math.abs(r1[1]-r0[1])+Math.abs(r1[2]-r0[2]);return s1<s0*.85&&dif>6||{s1,s0,r1,r0}});

await test(pg,'Projétil ilumina o chão e solta partículas, e elas acabam',()=>{H.go('brasa','umbra',1,250,1050);PB.startMove(PB.P1,'spec');let g=0;while(!PB.projs.length&&g++<60)H.st(1);H.st(8);
  const x=Math.round(PB.projs[0].x);let n=0;for(let i=0;i<5;i++){PB.draw();H.st(1);n=Math.max(n,PB.GX.fxCount)}const lit=H.px(x-40,520,80,20);H.go('brasa','umbra',1,250,1050);H.st(1);PB.draw();const base=H.px(x-40,520,80,20);
  PB.addSpark(500,300,'k',1);const big=PB.GX.fxCount;for(let i=0;i<60;i++){H.st(4);PB.draw()}return n>0&&lit[0]>base[0]+8&&big>30&&PB.GX.fxCount<big/4||{n,lit,base,big,end:PB.GX.fxCount}});

await test(pg,'O motor não muda a luta: mesma sorte, mesmo resultado com ele ligado e desligado',()=>{const rnd=Math.random,run=q=>{let seed=99;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;PB.GXQ=q;PB.match('iris','breu','1p');PB.P1.cpu=true;const t0=PB.tick;
    let g=0,log=[];while(g++<1500&&PB.scene==='fight'){PB.update();if(q&&g%150===0)PB.draw();if(g%50===0)log.push([PB.P1.hp,PB.P2.hp,Math.round(PB.P1.x),Math.round(PB.P2.x)].join())}return log.join('|')};
  const a=run(2),b=run(0);Math.random=rnd;PB.GXQ=2;return a===b||{a:a.slice(0,200),b:b.slice(0,200)}});

await test(pg,'A memória dos mapas tem limite',()=>{let n=0;H.go('iris','breu',0);for(const id of ['iris','breu','dalia'])for(const a of ['idle','walk','jab','strong','kick','hkick','jump','hit','ko','win'])for(const fr of PB.frames(id,a)){PB.GX.readMap(PB.sheet(id),fr);n++}
  return n>0&&PB.GX.cacheCount<=PB.GX.CMAX&&!PB.GX.error()||{n,c:PB.GX.cacheCount}});

await test(pg,'Folhas em alta definição: todo quadro cabe na folha e cai no mesmo lugar em qualquer definição de tela',()=>{const bad=[];
  for(const id of Object.keys(PB.CH)){const c=PB.META.chars[id],im=PB.sheet(id);if(c.res!==2)bad.push(id+' sem res');
    for(const n in c.anims)for(const f of c.anims[n].frames)if((f.x+f.w)*f.k>im.width||(f.y+f.h)*f.k>im.height)bad.push(id+' '+n)}
  const cv=document.getElementById('c'),r=[];for(const s of [1,2]){PB.RS=s;H.go('breu','iris',0);H.st(2);PB.draw();r.push([cv.width,PB.GX.canvas.width],H.px(...[380,430,60,60].map(v=>v*s)))}PB.RS=1;
  if(r[0].join()!=='1152,1152'||r[2].join()!=='2304,2304'||r[1].some((v,i)=>Math.abs(v-r[3][i])>6))bad.push(r);return !bad.length||bad});

await test(pg,'Em aparelho lento a definição da tela cai antes do motor de luz',()=>{H.go('iris','breu',0);PB.GXQ=2;PB.FXQ=2;PB.RS=2;for(let i=0;i<200;i++)PB.watchSpeed(40);const r=[PB.RS,PB.GXQ,PB.FXQ].join();PB.RS=1;return r==='1,2,2'||r});

await test(pg,'Em aparelho lento baixa primeiro o motor de luz e só depois os efeitos 2D',()=>{H.go('iris','breu',0);PB.GXQ=2;PB.FXQ=2;const run=n=>{for(let i=0;i<n;i++)PB.watchSpeed(40);return PB.GXQ+''+PB.FXQ},r=[run(200),run(200),run(200)];PB.GXQ=2;PB.FXQ=2;return r[0]==='12'&&r[1]==='02'&&r[2]==='01'||r});

await test(pg,'Se a placa de vídeo cair no meio da luta, o jogo segue no desenho 2D',async()=>{H.go('iris','breu',0);H.st(2);PB.draw();PB.GX.canvas.getContext('webgl2').getExtension('WEBGL_lose_context').loseContext();await new Promise(r=>setTimeout(r,100));
  H.st(2);PB.draw();const p=H.px(560,300,40,40);return PB.GX.lost&&p[0]+p[1]+p[2]>30||{lost:PB.GX.lost,p}});

console.log(out.join('\n'));console.log(`\n${pass} passaram, ${fail} falharam`+(errs.length?`\nerros na página: ${errs.join(' | ')}`:''));
await browser.close();process.exit(fail||errs.length?1:0);
