// Teste de atualização: quem já jogou uma versão antiga abre a nova e tem que receber as artes novas.
// Em 31/12/2026 o service worker juntou folhas antigas com o sprites.json novo e os lutadores saíram cortados.
// Uso (na raiz do repositório):  node testes/atualizacao.test.mjs
// Para conferir publicações de verdade:  node testes/atualizacao.test.mjs <pasta antiga> <pasta nova>
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import os from 'node:os';import path from 'node:path';import http from 'node:http';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2','.js':'text/javascript','.webmanifest':'application/manifest+json'};
let pass=0,fail=0;
function check(name,r){if(r===true){pass++;console.log('  ok   '+name)}else{fail++;console.log('  FALHA '+name+'  → '+JSON.stringify(r))}}
// o service worker publicado até 31/12/2026: arte guardada primeiro, sem olhar o ?v=
const SW_ANTIGO=`const VERSAO='pulso-bravio-antiga';
self.addEventListener('install',e=>e.waitUntil(self.skipWaiting()));
self.addEventListener('activate',e=>e.waitUntil(self.clients.claim()));
self.addEventListener('fetch',e=>{const req=e.request,url=new URL(req.url);if(req.method!=='GET'||url.origin!==location.origin)return;
  const fresh=req.mode==='navigate'||/\\.html$|graficos\\.js$|sprites\\.json$/.test(url.pathname);
  e.respondWith(caches.open(VERSAO).then(async c=>{const key=url.pathname.endsWith('/')?req.url+'index.html':req.url;
    const hit=await c.match(key,{ignoreSearch:true});const net=()=>fetch(req).then(r=>{if(r.ok)c.put(key,r.clone());return r});
    return fresh?net().catch(()=>hit||Response.error()):hit||net()}))});`;

/* uma publicação: pasta base + arquivos trocados */
const site=(dir,muda={})=>p=>muda[p]!==undefined?muda[p]:fs.existsSync(path.join(dir,p))?fs.readFileSync(path.join(dir,p)):null;
const publica=(v,extra={})=>{const troca=f=>fs.readFileSync(path.join(ROOT,f),'utf8').replaceAll('pulso-bravio-v1','pulso-bravio-'+v);
  return site(ROOT,{'index.html':troca('index.html'),'sw.js':troca('sw.js'),...extra})};
const real=process.argv.length>3,outra=f=>fs.readFileSync(path.join(ROOT,'assets',f)); // na versão antiga, a folha da Umbra é outra imagem
const antiga=real?site(process.argv[2]):publica('antiga',{'sw.js':SW_ANTIGO,'assets/umbra.webp':outra('umbra_parado.webp'),'assets/umbra_parado.webp':outra('iris_parado.webp')});
const nova=real?site(process.argv[3]):publica('nova');
let no=antiga;
// como no GitHub Pages, o navegador guarda tudo por um tempo (lá são 10 minutos, aqui 6 segundos)
const srv=http.createServer((q,r)=>{const p=decodeURIComponent(new URL(q.url,'http://x').pathname).slice(1)||'index.html',b=no(p);
  if(b==null){r.writeHead(404);return r.end()}
  r.writeHead(200,{'content-type':TYPES[path.extname(p)]||'application/octet-stream','cache-control':'max-age=6'});r.end(b)});
await new Promise(ok=>srv.listen(0,'127.0.0.1',ok));
const URLB=`http://localhost:${srv.address().port}/`;
const tam=async b=>{const pg=await ctx.newPage();const r=await pg.evaluate(async s=>{const i=new Image();i.src='data:image/webp;base64,'+s;await i.decode();return i.naturalWidth+'x'+i.naturalHeight},b.toString('base64'));await pg.close();return r};

const perfil=fs.mkdtempSync(path.join(os.tmpdir(),'pulso-'));
const ctx=await chromium.launchPersistentContext(perfil,{viewport:{width:640,height:360}});
try{
  const pg=await ctx.newPage();
  const pronto=()=>pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  // abre como jogador (registra o service worker) e depois com ?teste, que baixa todas as folhas, para ler as folhas em uso
  const visita=async()=>{await pg.goto(URLB);await pg.evaluate(()=>navigator.serviceWorker.ready.then(()=>{}));await pg.waitForFunction(()=>navigator.serviceWorker.controller)};
  const folha=async()=>{await pg.goto(URLB+'index.html?teste');await pronto();
    return pg.evaluate(()=>{const t=i=>i?i.naturalWidth+'x'+i.naturalHeight:'não carregou';return [t(PB.sheet('umbra')),t(PB.sheet('umbra_parado'))]})};
  const esperado=async s=>[await tam(s('assets/umbra.webp')),await tam(s('assets/umbra_parado.webp'))];
  const igual=(a,b)=>a.join()===b.join()||{veio:a,esperado:b};
  const eA=await esperado(antiga),eN=await esperado(nova);
  await visita();check('Versão antiga abre com a arte dela',igual(await folha(),eA));
  no=nova;await new Promise(ok=>setTimeout(ok,6500)); // passou o prazo do cache do navegador; sobra o do service worker
  check('Primeira abertura depois da publicação já usa a arte nova',igual(await folha(),eN));
  await visita();check('E continua com a arte nova nas aberturas seguintes',igual(await folha(),eN));
  if(!real){
    no=publica('terceira',{'assets/umbra.webp':outra('iris_parado.webp')});
    check('A publicação seguinte também troca a arte na hora',igual(await folha(),await esperado(no)));
    await visita();
    // espera o service worker novo terminar de guardar (waitForFunction não espera promessas)
    const limpo=await pg.evaluate(async()=>{for(let i=0;i<200;i++){const k=await caches.keys();
      if(k.length===1&&k[0]==='pulso-bravio-terceira'&&(await (await caches.open(k[0])).keys()).length>20)return true;await new Promise(r=>setTimeout(r,100))}return caches.keys()});
    check('Depois da troca só sobra o cache da versão nova',limpo);
    await folha();await new Promise(ok=>{srv.close(ok);srv.closeAllConnections()});
    check('Sem internet o jogo abre com o que está guardado',igual(await folha(),await esperado(no)));
  }
}finally{await ctx.close();srv.close();fs.rmSync(perfil,{recursive:true,force:true})}
console.log(`\n${pass} passaram, ${fail} falharam`);process.exit(fail?1:0);
