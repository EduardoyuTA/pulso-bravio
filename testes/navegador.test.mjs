// Testes do jogo no navegador: carga em duas etapas, controle de videogame e arquivos do app (PWA).
// Uso (na raiz do repositório):  node testes/navegador.test.mjs
// Usa ?teste=carga: o gancho window.PB existe, mas o jogo carrega como para o jogador (só o necessário).
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';import vm from 'node:vm';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.woff2':'font/woff2','.js':'text/javascript','.webmanifest':'application/manifest+json'};
let pass=0,fail=0;const out=[];
function check(name,r){if(r===true){pass++;out.push('  ok   '+name)}else{fail++;out.push('  FALHA '+name+'  → '+JSON.stringify(r))}}

/* ---------- arquivos do app ---------- */
{const m=JSON.parse(fs.readFileSync(path.join(ROOT,'manifest.webmanifest'),'utf8'));
  const miss=m.icons.map(i=>i.src).filter(s=>!fs.existsSync(path.join(ROOT,s)));
  check('Manifesto válido e ícones existem',m.name==='Pulso Bravio'&&m.icons.length>=2&&!miss.length||{miss});
  const sw=fs.readFileSync(path.join(ROOT,'sw.js'),'utf8');let ok=true;try{new vm.Script(sw)}catch(e){ok=e.message}
  const list=sw.slice(sw.indexOf('const BASE'),sw.indexOf('];',sw.indexOf('const BASE')));
  const base=[...list.matchAll(/'((?:assets\/)?[\w\-./]+\.(?:html|json|jpg|png|webp|woff2|webmanifest))'/g)].map(x=>x[1]).filter(f=>!f.includes('${'));
  const sprites=fs.readdirSync(path.join(ROOT,'assets')).filter(f=>/_parado\.webp$/.test(f));
  const IDS_SW=(sw.match(/const IDS = \[([^\]]*)\]/)||['',''])[1].split(',').filter(x=>x.trim()).length; // um _parado.webp por lutador do sw.js
  const absent=base.filter(f=>!fs.existsSync(path.join(ROOT,f)));
  check('Service worker sem erro de sintaxe e com todos os arquivos da lista',ok===true&&!absent.length&&sprites.length===IDS_SW||{ok,absent,sprites})}
{const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
  check('Nada vem de fora (fontes locais, joga offline)',!/https?:\/\/(?!claude\.ai)[^"' ]+\.(css|woff2|js)|fonts\.googleapis/.test(html)||'link externo no index.html')}

/* ---------- navegador ---------- */
const browser=await chromium.launch();
const page=await browser.newPage({viewport:{width:1152,height:648}});
const got=[];
await page.route('http://pulso.teste/**',r=>{const u=new URL(r.request().url()),f=path.join(ROOT,decodeURIComponent(u.pathname));got.push(u.pathname);
  if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
  r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
// controle de videogame falso: window.PADS[i].b[n] = true aperta o botão n do controle i
await page.addInitScript(()=>{window.PADS=[];
  const mk=i=>({index:i,id:'teste '+i,connected:true,mapping:'standard',axes:[0,0,0,0],b:{},get buttons(){return Array.from({length:17},(_,n)=>({pressed:!!this.b[n],value:this.b[n]?1:0}))}});
  window.addPad=()=>{const p=mk(PADS.length);PADS.push(p);return p.index};
  navigator.getGamepads=()=>{const a=[null,null,null,null];PADS.forEach(p=>a[p.index]=p);return a}});
const pageErrors=[];page.on('pageerror',e=>pageErrors.push(e.message));
await page.goto('http://pulso.teste/index.html?teste=carga');
await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
const IDS=['iris','breu','dalia','faisca','brasa','garanca','lastro','pulso'];
const sheets=()=>IDS.filter(id=>got.includes('/assets/'+id+'.webp'));
check('Antes do título não baixa nenhuma folha inteira de lutador nem arena',
  sheets().length===0&&!got.some(p=>/arena\.jpg|oficinas\.jpg/.test(p))&&IDS.every(id=>got.includes('/assets/'+id+'_parado.webp'))||{got});

// do título até a luta só com o controle: Start, baixo + A (1 jogador, abaixo do ARCADE), A escolhe a Dália
const res=await page.evaluate(async()=>{PB.manual(true);addPad();const P=PADS[0];
  const step=n=>{for(let i=0;i<n;i++)PB.update()};const press=async b=>{P.b[b]=true;step(2);P.b[b]=false;step(2)};
  const log=[];await press(9);log.push(PB.scene);P.axes[1]=1;step(2);P.axes[1]=0;step(2);await press(0);log.push(PB.scene,PB.MODE);
  P.axes[0]=1;step(2);P.axes[0]=0;step(2);P.axes[0]=1;step(2);P.axes[0]=0;step(2); // direita duas vezes
  await press(0);log.push(PB.scene);
  for(let i=0;i<400&&PB.scene!=='fight';i++){step(1);if(PB.scene==='vs')await new Promise(r=>setTimeout(r,5))}
  log.push(PB.scene,PB.P1&&PB.P1.id,PB.P2&&PB.P2.id);return log});
check('Controle leva do título à luta (Start, A confirma, direcional escolhe)',res[0]==='mode'&&res[1]==='select'&&res[2]==='1p'&&res[4]==='fight'&&res[5]==='dalia'||res);
check('Na luta só baixou a folha dos 2 lutadores dela',JSON.stringify(sheets().sort())===JSON.stringify([res[5],res[6]].sort())||{sheets:sheets(),res});

check('Na luta os botões do controle viram golpes (A chute, X soco, R1 especial) e soltam junto',await page.evaluate(()=>{const P=PADS[0],s=n=>{for(let i=0;i<n;i++)PB.update()};
  PB.phase='fight';const r=[];P.b[0]=true;s(1);r.push(PB.held.k);P.b[0]=false;s(1);r.push(PB.held.k);
  P.b[2]=true;s(1);r.push(PB.held.p);P.b[2]=false;P.b[5]=true;s(1);r.push(PB.held.s);P.b[5]=false;s(1);
  return r.join()==='true,false,true,true'||r}));

check('Dois controles no modo 2 jogadores: o segundo comanda o J2; controle desligado solta o botão',await page.evaluate(()=>{addPad();const [A,B]=PADS,s=n=>{for(let i=0;i<n;i++)PB.update()};
  PB.match('iris','breu','2p');PB.phase='fight';const r=[];
  B.axes[0]=-1;B.b[3]=true;s(1);r.push(PB.held['2left'],PB.held['2P'],!!PB.held.left);
  A.b[1]=true;s(1);r.push(PB.held.K,!!PB.held['2K']);
  PADS.pop();s(1);r.push(!!PB.held['2left'],!!PB.held['2P']);A.b[1]=false;s(1);
  return r.join()==='true,true,false,true,false,false,false'||r}));

check('Sem erros no console',pageErrors.length===0||pageErrors);
await browser.close();
console.log(out.join('\n')+`\n\n${pass} passaram, ${fail} falharam`);
process.exit(fail?1:0);
