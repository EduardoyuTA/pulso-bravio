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
  const list=sw.slice(sw.indexOf('const FIXOS'),sw.indexOf('];',sw.indexOf('const BASE')));
  const base=[...list.matchAll(/'((?:assets\/)?[\w\-./]+\.(?:html|json|jpg|png|webp|woff2|webmanifest))'/g)].map(x=>x[1]).filter(f=>!f.includes('${'));
  const sprites=fs.readdirSync(path.join(ROOT,'assets')).filter(f=>/_parado\.webp$/.test(f));
  const IDS_SW=(sw.match(/const IDS = \[([^\]]*)\]/)||['',''])[1].split(',').filter(x=>x.trim()).length; // um _parado.webp por lutador do sw.js
  const absent=base.filter(f=>!fs.existsSync(path.join(ROOT,f)));
  check('Service worker sem erro de sintaxe e com todos os arquivos da lista',ok===true&&!absent.length&&sprites.length===IDS_SW||{ok,absent,sprites})}
{const html=fs.readFileSync(path.join(ROOT,'index.html'),'utf8');
  const sa=[...(((html.match(/const SUPER_ART=\{([^}]*)\}/)||[])[1]||'').matchAll(/(\w+):'(recorte|faixa)'/g))].map(x=>x[1]);
  const semArq=sa.filter(i=>!fs.existsSync(path.join(ROOT,'assets',i+'_super.webp')));
  check('Arte do supergolpe: cada lutador da lista SUPER_ART tem o arquivo',/const SUPER_ART=\{/.test(html)&&!semArq.length||{semArq});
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
const IDS=['iris','breu','dalia','faisca','brasa','garanca','lastro','pulso','elastica','matinta','umbra'];
const sheets=()=>IDS.filter(id=>got.includes('/assets/'+id+'.webp'));
check('Antes do título não baixa nenhuma folha inteira de lutador nem arena',
  sheets().length===0&&!got.some(p=>/arena\.jpg|oficinas\.jpg/.test(p))&&IDS.every(id=>got.includes('/assets/'+id+'_parado.webp'))||{got});

// do título até a luta só com o controle: Start, baixo 2x + A (1 jogador, abaixo de HISTÓRIA e ARCADE), A escolhe a Dália
const res=await page.evaluate(async()=>{PB.manual(true);addPad();const P=PADS[0];
  const step=n=>{for(let i=0;i<n;i++)PB.update()};const press=async b=>{P.b[b]=true;step(2);P.b[b]=false;step(2)};
  const log=[];await press(9);log.push(PB.scene);P.axes[1]=1;step(2);P.axes[1]=0;step(2);P.axes[1]=1;step(2);P.axes[1]=0;step(2);await press(0);log.push(PB.scene,PB.MODE);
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

/* ---------- tela de seleção: prévia ao navegar, mesma id na arte, na ficha, na moldura e na escolha ---------- */
{const pg=await browser.newPage({viewport:{width:1152,height:648}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));
  await pg.route('http://pulso.teste/**',r=>{const u=new URL(r.request().url()),f=path.join(ROOT,decodeURIComponent(u.pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
    r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await pg.goto('http://pulso.teste/index.html?teste=carga');
  await pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  const key=async k=>{await pg.keyboard.press(k);await pg.waitForTimeout(60)};
  const view=()=>pg.evaluate(()=>({...PB.SELVIEW,scene:PB.scene,locked:PB.locked}));
  const want=id=>pg.evaluate(id=>({name:PB.CH[id].name,style:(PB.META.chars[id].style||'').toUpperCase(),special:PB.CH[id].sp.name}),id);
  const shows=async id=>{await pg.waitForFunction(id=>PB.SELVIEW&&PB.SELVIEW.cursor===id&&PB.SELVIEW.art===id,id,{timeout:5000}).catch(()=>{});
    const v=await view(),w=await want(id);return v.cursor===id&&v.art===id&&v.name===w.name&&v.style===w.style&&v.special===w.special&&v.scene==='select'&&!v.locked||{id,v,w}};
  // título → modo → 1 JOGADOR → seleção
  await key('Enter');await key('ArrowDown');await key('Enter');await pg.waitForFunction(()=>PB.scene==='select');
  const start=await shows('iris');const v0=await view();
  check('Seleção abre com Íris em destaque: ÍRIS / BOXE VELOZ / ESPECIAL · MARÉ DE PUNHOS',start===true&&v0.style==='BOXE VELOZ'&&v0.special==='MARÉ DE PUNHOS'||{start,v0});
  // percorre os 9 com as setas, sem confirmar: cada passo troca retrato e ficha na hora
  const path8=[['ArrowRight','breu'],['ArrowRight','dalia'],['ArrowRight','faisca'],['ArrowDown','pulso'],['ArrowDown','umbra'],['ArrowLeft','matinta'],['ArrowLeft','elastica'],['ArrowUp','brasa'],['ArrowRight','garanca'],['ArrowRight','lastro'],['ArrowUp','dalia'],['ArrowLeft','breu'],['ArrowLeft','iris']];
  const walk=[];for(const [k,id] of path8){await key(k);walk.push(await shows(id))}
  check('As setas percorrem os 11 lutadores (grade 4 + 4 + 3) e cada um mostra o próprio retrato e a ficha certa, sem sair da seleção',walk.every(r=>r===true)||walk.filter(r=>r!==true));
  // mouse sobre uma miniatura troca a prévia; toque na miniatura mostra a prévia e não confirma
  const cell=i=>pg.evaluate(i=>{const r=document.querySelector('canvas').getBoundingClientRect(),G=[[0,1,2,3],[4,5,6,7],[8,9,10]],row=G.findIndex(g=>g.includes(i)),col=G[row].indexOf(i),n=G[row].length,CS=100,CG=30,x=784-(n*CS+(n-1)*CG)/2+col*(CS+CG)+CS/2,y=134+row*(CS+44)+CS/2;
    return[r.left+x*r.width/1152,r.top+y*r.height/648]},i);
  let [mx,my]=await cell(6);await pg.mouse.move(mx,my);const hover=await shows('lastro');
  [mx,my]=await cell(2);await pg.evaluate(([x,y])=>{const c=document.querySelector('canvas');c.dispatchEvent(new PointerEvent('pointerdown',{clientX:x,clientY:y,pointerType:'touch',bubbles:true}))},[mx,my]);
  await pg.waitForTimeout(100);const tap=await shows('dalia');
  check('Mouse por cima e toque na miniatura mostram a prévia sem confirmar',hover===true&&tap===true||{hover,tap});
  // fluxo completo: de Íris, ↓ destaca Brasa (logo abaixo na grade), a arte dela aparece antes do Enter, e a luta começa com Brasa
  [mx,my]=await cell(0);await pg.mouse.move(mx,my);await shows('iris');await pg.mouse.move(2,2);
  await key('ArrowDown');const pre=await shows('brasa');
  await key('Enter');await pg.waitForFunction(()=>PB.scene==='fight',null,{timeout:20000}).catch(()=>{});
  const fight=await pg.evaluate(()=>({scene:PB.scene,p1:PB.P1ID,id:PB.P1&&PB.P1.id}));
  check('Íris ↓ mostra Brasa antes de confirmar; Enter leva à luta com Brasa',pre===true&&fight.scene==='fight'&&fight.p1==='brasa'&&fight.id==='brasa'||{pre,fight});
  check('Seleção sem erros no console',errs.length===0||errs);
  await pg.close()}

/* ---------- VS, resultado e final do arcade: retratos grandes no visual da seleção ---------- */
{const pg=await browser.newPage({viewport:{width:1152,height:648}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));
  await pg.route('http://pulso.teste/**',r=>{const u=new URL(r.request().url()),f=path.join(ROOT,decodeURIComponent(u.pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
    r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await pg.goto('http://pulso.teste/index.html?teste=carga');
  await pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  await pg.waitForFunction(()=>['faisca','lastro'].every(i=>PB.loaded.includes(i+'_grande')),null,{timeout:10000}).catch(()=>{});
  const at=(sc,fn,arg)=>pg.evaluate(([sc,fn,arg])=>{PB.manual(true);new Function('arg',fn)(arg);PB.scene=sc;for(let i=0;i<5;i++)PB.update();
    return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r({...PB.SCVIEW,scene:PB.scene}))))},[sc,fn,arg]);
  const vs=await at('vs',"PB.match('faisca','lastro','1p')");
  check('VS mostra os retratos grandes: Faísca à esquerda, Lastro à direita',vs.scene==='vs'&&vs.left==='faisca'&&vs.right==='lastro'&&vs.arts.join()==='faisca,lastro'||vs);
  // no jogo a tela de VS espera as folhas dos dois lutadores e a arena; aqui a luta é chamada direto, então espera igual
  await pg.waitForFunction(()=>['faisca','lastro','faisca_fx','lastro_fx',PB.ARENAS[PB.arena].img].every(k=>PB.loaded.includes(k)),null,{timeout:20000}).catch(()=>{});
  const won=await pg.evaluate(()=>{PB.match('faisca','lastro','1p');let g=0;while(PB.scene!=='result'&&g++<4000){PB.P2.hp=0;PB.update()}for(let i=0;i<60;i++)PB.update();
    return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r({...PB.SCVIEW,scene:PB.scene}))))});
  check('Resultado mostra o retrato grande de quem venceu',won.scene==='result'&&won.winner==='faisca'&&won.arts[0]==='faisca'&&won.title==='VOCÊ VENCEU!'||won);
  await pg.waitForFunction(()=>PB.ARENAS.every(a=>PB.loaded.includes(a.img)),null,{timeout:20000}).catch(()=>{});
  const end=await at('ending',"PB.match('faisca','lastro','arcade');PB.startArcade('faisca')");
  check('Final do arcade mostra o retrato grande do campeão',end.scene==='ending'&&end.winner==='faisca'&&end.arts[0]==='faisca'&&end.title==='CAMPEÃO'||end);
  const talk=await at('story',"PB.match('lastro','breu','historia');PB.startStory('lastro');PB.ARC.stage=5;PB.storyPre()");
  check('Conversa da história mostra os retratos grandes dos dois e o nome de quem fala',talk.scene==='story'&&talk.who==='breu'&&talk.arts.join()==='lastro,breu'&&talk.title==='O RIVAL'||talk);
  const hend=await at('ending',"PB.match('lastro','elastica','historia');PB.startStory('lastro')");
  check('Final da história mostra o campeão',hend.scene==='ending'&&hend.winner==='lastro'&&hend.title==='CAMPEÃO'||hend);
  check('Telas de VS, resultado e final sem erros no console',errs.length===0||errs);
  await pg.close()}
/* ---------- lista de golpes: pausa e ficha da seleção ---------- */
{const pg=await browser.newPage({viewport:{width:1152,height:648}});const errs=[];pg.on('pageerror',e=>errs.push(e.message));
  await pg.route('http://pulso.teste/**',r=>{const u=new URL(r.request().url()),f=path.join(ROOT,decodeURIComponent(u.pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
    r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await pg.goto('http://pulso.teste/index.html?teste');
  await pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  const pause=mode=>pg.evaluate(mode=>{PB.manual(true);PB.match('lastro','elastica',mode);PB.paused=true;
    return new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(PB.PAUSEVIEW))))},mode);
  const p1=await pause('1p');const sp=r=>r&&r[0];
  check('Pausa mostra os golpes dos dois lutadores, com o especial e o super de cada um',
    p1&&p1.p1==='lastro'&&p1.p2==='elastica'&&sp(p1.rows[0])[1]==='ÂNCORA'&&p1.rows[0][3][1]==='ÂNCORA DO CAIS'&&p1.rows[0][1][1]==='ESTACAS DO CAIS'&&p1.rows[0][2][0]==='AGARRÃO'&&sp(p1.rows[1])[1]==='ESTALO ELÁSTICO'&&sp(p1.rows[0])[2].endsWith('C')||p1);
  const p2=await pause('2p');
  check('No modo 2 jogadores cada lista mostra as teclas do próprio lado (H e L para o especial)',sp(p2.rows[0])[2].endsWith('H')&&sp(p2.rows[1])[2].endsWith('L')||p2);
  const all=await pg.evaluate(()=>Object.keys(PB.CH).every(id=>{const r=PB.moveRows(id,0);return r[0][1]===PB.CH[id].sp.name&&r[1][1]===PB.SP2[id].name&&r.length===7}));
  check('Todos os lutadores têm lista de golpes',all===true);
  const pg2=await pg.evaluate(()=>Object.keys(PB.CH).every(id=>{const r=PB.seqRows(id,0),q=PB.CH[id].seq;return r.length===q.length+1&&q.every((s,i)=>r[i][1]===s.name&&r[i][2].split(', ').length===s.keys.length)&&PB.defRows(id,0).length===(PB.MK[id]?7:6)}));
  check('Pausa: a segunda página traz as sequências e o gancho de cada lutador, a terceira a defesa',pg2===true);
  const nav=await pg.evaluate(()=>{PB.match('iris','breu','1p');PB.paused=true;PB.listPg=0;const see=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r(PB.PAUSEVIEW.rows[0][0][0]))));const go=k=>{PB.down(k);PB.update();PB.up(k);return see()};
    return (async()=>[await go('right'),await go('right'),await go('right'),await go('left')])()});
  check('Pausa: ← → trocam a página da lista',nav.join()==='SEQ. 1,PERFEITA,ESPECIAL,PERFEITA'||nav);
  check('Lista de golpes sem erros no console',errs.length===0||errs);
  await pg.close()}
/* ---------- trocar teclas (Opções → CONTROLES) ---------- */
{const ctx=await browser.newContext({viewport:{width:1152,height:648}});const pg=await ctx.newPage();const errs=[];pg.on('pageerror',e=>errs.push(e.message));
  await pg.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
    if(!fs.existsSync(f))return r.fulfill({status:404,body:''});r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
  await pg.goto('http://pulso.teste/index.html?teste');await pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  const key=async k=>{await pg.keyboard.press(k);await pg.waitForTimeout(60)};
  await key('ArrowDown');await key('Enter');for(let i=0;i<6;i++)await key('ArrowDown');await key('Enter');
  const sc=await pg.evaluate(()=>PB.scene);
  for(let i=0;i<4;i++)await key('ArrowDown');await key('Enter');const wait=await pg.evaluate(()=>PB.keyWait);await key('KeyQ');
  const a=await pg.evaluate(()=>({p:PB.KMAP.kb.p,q:PB.KEYS.KeyQ,z:PB.KEYS.KeyZ,help:document.getElementById('hk2').textContent,lbl:PB.KEYN.kb.p}));
  check('CONTROLES: Enter na linha SOCO e depois Q faz o Q socar (Z deixa de socar) e a legenda mostra Q',sc==='keys'&&wait&&a.p==='KeyQ'&&a.q==='p'&&!a.z&&a.help.startsWith('Q soco')&&a.lbl==='Q'||{sc,wait,a});
  await key('ArrowDown');await key('Enter');await key('KeyQ');
  const b=await pg.evaluate(()=>({p:PB.KMAP.kb.p,P:PB.KMAP.kb.P}));
  check('Tecla já usada: as duas ações trocam de tecla',b.P==='KeyQ'&&b.p==='KeyA'||b);
  await pg.evaluate(()=>PB.assignKey('j1','s','KeyL'));const c=await pg.evaluate(()=>({j1:PB.KMAP.j1.s,j2:PB.KMAP.j2.s,k2:PB.KEYS2P.KeyL,kH:PB.KEYS2P.KeyH}));
  check('No modo 2 jogadores a tecla do outro jogador também troca (J1 especial em L, J2 fica com H)',c.j1==='KeyL'&&c.j2==='KeyH'&&c.k2==='s'&&c.kH==='2s'||c);
  await pg.reload();await pg.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
  const d=await pg.evaluate(()=>({P:PB.KMAP.kb.P,s:PB.KMAP.j1.s}));
  check('As teclas trocadas continuam depois de recarregar a página',d.P==='KeyQ'&&d.s==='KeyL'||d);
  await key('ArrowDown');await key('Enter');for(let i=0;i<6;i++)await key('ArrowDown');await key('Enter');for(let i=0;i<11;i++)await key('ArrowDown');await key('Enter');
  const e=await pg.evaluate(()=>JSON.stringify(PB.KMAP.kb)===JSON.stringify(PB.KDEF.kb));
  check('RESTAURAR PADRÃO volta Z, A, X, S, C, D e F (defesa)',e===true);
  check('Controles sem erros no console',errs.length===0||errs);
  await ctx.close()}
await browser.close();
console.log(out.join('\n')+`\n\n${pass} passaram, ${fail} falharam`);
process.exit(fail?1:0);
