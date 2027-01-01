// Testes dos lutadores em 3D (jogo/modelos3d.js), em teste com Umbra e Elástica.
// Uso (na raiz do repositório):  node testes/modelos3d.test.mjs
// O navegador de teste não tem placa de vídeo: ?gx=1 obriga o motor a rodar em software, e sem ele a luta usa os desenhos.
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.js':'text/javascript','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2'};
const browser=await chromium.launch({args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
let pass=0,fail=0;const out=[],errs=[];
async function open(q){const page=await browser.newPage({viewport:{width:1152,height:648}});page.on('pageerror',e=>errs.push(e.message));page.on('console',m=>{if(m.type()==='warning'&&/graficos|modelos3d|TypeError|ReferenceError/.test(m.text()))errs.push(m.text())});
  await page.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await page.goto('http://pulso.teste/index.html?teste'+q);await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  await page.evaluate(()=>{PB.manual(true);window.H={go(a,b,ar,x1=400,x2=760){PB.match(a,b,'2p');PB.arena=ar;PB.phase='fight';PB.hitstop=0;PB.P1.x=x1;PB.P2.x=x2;for(const k in PB.held)PB.held[k]=false},
    st(n){for(let i=0;i<n;i++)PB.update()},
    // cor média de um retângulo do último quadro do motor
    px(x,y,w,h){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');g.drawImage(document.getElementById('c'),x,y,w,h,0,0,w,h);const d=g.getImageData(0,0,w,h).data,s=[0,0,0];for(let i=0;i<d.length;i+=4)for(let q=0;q<3;q++)s[q]+=d[i+q];return s.map(v=>v*4/d.length)}}});return page}
async function test(page,name,fn){let r;try{r=await page.evaluate(fn)}catch(e){r=e.message.split('\n')[0]}if(r===true){pass++;out.push('  ok   '+name)}else{fail++;out.push('  FALHA '+name+'  → '+JSON.stringify(r))}}

const pg=await open('&gx=1');
await pg.evaluate(async()=>{await Promise.all(PB.TEM3D.map(i=>PB.need3d(i)));for(const i of PB.TEM3D)PB.use3d(i)});

await test(pg,'Os modelos carregam e toda pose desenhada na folha tem a sua em 3D',()=>{const bad=[];H.go('umbra','elastica',0);H.st(1);PB.draw();for(const id of PB.TEM3D){if(!PB.use3d(id)){bad.push(id);continue}
  const m=PB.GX.m3.MOD.get(id);for(const [n,a] of Object.entries(PB.META.chars[id].anims))a.frames.forEach((f,i)=>{if(PB.poseName(id,f)!==n+i||m.qi[n+i]==null)bad.push(id+' '+n+i)})}return !bad.length||bad});

await test(pg,'As duas lutam em 3D nas duas arenas, viradas para os dois lados, sem erro de WebGL',()=>{const r=[];for(const a of [0,1])for(const [p,q] of [['umbra','elastica'],['elastica','umbra']]){H.go(p,q,a);H.st(2);PB.draw();r.push(!!PB.GX&&!PB.GX.error()&&!!PB.GX.m3.state(0)&&!!PB.GX.m3.state(1))}return r.every(Boolean)||r});

await test(pg,'O corpo 3D fica no lugar do desenho: mesma área da tela, pés no chão',()=>{const ocupa=(id,d)=>{PB.S.l3d=d;H.go(id,'breu',1,400,1100);H.st(1);if(d)PB.GX.m3.reset();const c=document.getElementById('c');const foto=()=>{PB.draw();const k=document.createElement('canvas');k.width=400;k.height=440;k.getContext('2d').drawImage(c,200,200,400,440,0,0,400,440);return k.getContext('2d').getImageData(0,0,400,440).data};
    const com=foto();PB.P1.x=-900;const sem=foto();let x0=999,x1=0,y0=999;for(let y=0;y<330;y++)for(let x=0;x<400;x++){const i=(y*400+x)*4;if(Math.abs(com[i]-sem[i])+Math.abs(com[i+1]-sem[i+1])+Math.abs(com[i+2]-sem[i+2])>120){x0=Math.min(x0,x);x1=Math.max(x1,x);y0=Math.min(y0,y)}}return [x0,x1,y0]};
  const r=PB.TEM3D.map(id=>[ocupa(id,true),ocupa(id,false)]);PB.S.l3d=true;return r.every(([a,b])=>Math.abs((a[0]+a[1]-b[0]-b[1])/2)<45&&Math.abs(a[2]-b[2])<45)||r});

await test(pg,'A magia pintada no desenho da Umbra continua na luta em 3D',()=>{const e=p=>PB.GX.m3.efeito('umbra',p);return ['strong1','hkick1','spec2','super8','grab1'].every(p=>e(p)&&!e(p).tras)&&['spec20','spec21','spec22'].every(p=>e(p)&&e(p).tras)&&!e('idle0')&&!!PB.GX.m3.efeito('elastica','spec21')});

await test(pg,'A capa acompanha a luta sem estourar: 400 quadros de CPU contra CPU',()=>{H.go('umbra','elastica',1);PB.P1.cpu=PB.P2.cpu=true;let pior=0;for(let i=0;i<100;i++){H.st(4);if(i%4===0){PB.draw();const e=PB.GX.m3.state(0);for(const q of e.pan)for(let k=0;k<q.n;k++){const a=Math.hypot(q.p[k*3]-e.X[0],q.p[k*3+1]-e.X[1],q.p[k*3+2]-e.X[2]);pior=Math.max(pior,isFinite(a)?a:99)}}}return pior<2.2||pior});

await test(pg,'O 3D não muda a luta: mesma sorte, mesmo resultado com ele ligado e desligado',()=>{const rnd=Math.random,run=d=>{let seed=7;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;PB.S.l3d=d;PB.match('umbra','elastica','1p');PB.P1.cpu=true;let g=0,log=[];
    while(g++<1200&&PB.scene==='fight'){PB.update();if(g%150===0)PB.draw();if(g%50===0)log.push([PB.P1.hp,PB.P2.hp,Math.round(PB.P1.x),Math.round(PB.P2.x)].join())}return log.join('|')};
  const a=run(true),b=run(false);Math.random=rnd;PB.S.l3d=true;return a===b||{a:a.slice(0,200),b:b.slice(0,200)}});

await test(pg,'Opções liga e desliga os lutadores 3D',()=>{PB.S.l3d=true;const a=PB.use3d('umbra'),y=186+7*40;PB.scene='options';const linha=PB.rowAt(576,y),fim=PB.rowAt(576,186+8*40);PB.S.l3d=false;const b=PB.use3d('umbra');PB.S.l3d=true;return a&&!b&&linha===7&&fim===8||{a,b,linha,fim}});

await test(pg,'Quem não tem modelo continua com o desenho, contra quem tem',()=>{H.go('umbra','breu',0);H.st(2);PB.draw();return !PB.use3d('breu')&&PB.use3d('umbra')&&!!PB.GX&&!PB.GX.error()});

const ruim=await browser.newPage();await ruim.route('http://pulso.teste/**',r=>{const p=new URL(r.request().url()).pathname,f=path.join(ROOT,decodeURIComponent(p));if(/assets\/3d\//.test(p)||!fs.existsSync(f))return r.fulfill({status:404,body:''});r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
await ruim.goto('http://pulso.teste/index.html?teste&gx=1');await ruim.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
await test(ruim,'Se o modelo não baixa, a luta sai com os desenhos',async()=>{PB.manual(true);await PB.need3d('umbra');PB.match('umbra','elastica','2p');PB.phase='fight';for(let i=0;i<3;i++)PB.update();PB.draw();return !!PB.GX&&!PB.use3d('umbra')&&!PB.GX.error()});

console.log(out.join('\n'));console.log(`\n${pass} passaram, ${fail} falharam`+(errs.length?`\nerros na página: ${errs.join(' | ')}`:''));
await browser.close();process.exit(fail||errs.length?1:0);
