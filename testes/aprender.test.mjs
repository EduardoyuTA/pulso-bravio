// Testes do modo APRENDER, do peso do corpo e dos menus por mouse e toque.
// Uso (na raiz do repositório):  node testes/aprender.test.mjs
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg','.js':'text/javascript','.woff2':'font/woff2'};
const browser=await chromium.launch();const page=await browser.newPage({viewport:{width:1152,height:900}});
const errs=[];page.on('pageerror',e=>errs.push(e.message));
await page.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
  if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
  r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
await page.goto('http://pulso.teste/index.html?teste');
await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
let pass=0,fail=0;const out=[];
function check(n,r){if(r===true){pass++;out.push('  ok   '+n)}else{fail++;out.push('  FALHA '+n+'  → '+JSON.stringify(r))}}
const test=async(n,fn)=>{let r;try{r=await page.evaluate(fn)}catch(e){r=e.message.split('\n')[0]}check(n,r)};

// um aluno que só usa os botões, como o jogador: joga cada lição até passar
await page.evaluate(()=>{PB.manual(true);const H=window.H={};const K=['left','right','up','down','p','P','k','K','s','x','g'];
  H.free=()=>{for(const k of K)PB.up(k)};H.step=(n=1)=>{for(let i=0;i<n;i++)PB.update()};H.tap=k=>{PB.down(k);PB.up(k)};
  H.start=(id,key)=>{PB.learn=true;PB.match(id,PB.licFoe(id),'treino');PB.learn=false;H.free();const L=PB.LIC;L.i=L.list.findIndex(q=>q.id===key);L.cd=80;L.n=0;L.ok=0;L.parts={}};
  H.place=g=>{PB.P1.x=400;PB.P2.x=400+g;PB.P1.face=1;PB.P2.face=-1};
  H.rest=()=>{H.free();let g=0;while(g++<200&&(PB.hitstop>0||!['idle','walk'].includes(PB.P1.st)||PB.P2.st!=='idle'))H.step()};
  // aperta os botões da sequência, cada um quando o golpe anterior encosta
  H.dial=(pre,keys,late=0)=>{if(pre)PB.down(pre==='f'?'right':'left');[...keys].forEach((k,i)=>{if(i){let g=0;while(!PB.P1.hitDone&&g++<40)H.step();H.step(late)}H.tap(k);H.step(1);if(!i){H.free();H.step(1)}})};
  H.go={corre:()=>{for(const k of ['right','left']){PB.down(k);H.step(2);PB.up(k);H.step(3);PB.down(k);H.step(3);PB.up(k);H.step(20);H.rest()}},
    botoes:()=>{for(const k of ['p','P','k','K']){H.place(135);H.tap(k);H.step(3);H.rest()}},
    pulo:n=>{H.place(280+(n%4)*30);PB.down('up');PB.down('right');H.step(4);H.free();H.step(28+(n>>2)*3);H.tap("k");H.step(3);H.rest()},
    rasteira:()=>{H.place(135);PB.down('down');H.step(3);H.tap('k');H.step(3);H.rest()},
    defesa:()=>{PB.down('g');H.step(150)},baixa:()=>{PB.down('down');PB.down('g');H.step(150)},
    agarrao:()=>{H.place(PB.P1.c.w+PB.P2.c.w+10);H.step(2);PB.down('right');H.tap('P');H.step(3);H.rest()},
    esp:()=>{H.place(240);H.tap('s');H.step(3);H.rest()},
    esp2:()=>{const a=PB.SP2[PB.P1.id].ai;H.place(Math.max(PB.P1.c.w+PB.P2.c.w+8,Math.min(a[1]-15,(a[0]+a[1])/2)));PB.down('down');H.step(2);H.tap('s');H.step(3);H.rest()},
    emenda:()=>{H.place(135);H.tap('P');let g=0;while(!PB.P1.hitDone&&g++<40)H.step();H.tap('s');H.step(3);H.rest()},
    turbo:()=>{H.place(200);H.tap('x');H.step(3);H.rest()},super:()=>{H.place(160);H.tap('x');H.step(400);H.rest()},
    gancho:()=>{H.place(130);PB.down('down');H.step(3);H.tap('P');H.step(2);H.rest()},
    perfeita:()=>{H.free();H.parry()},contra:()=>{H.free();if(H.parry()){PB.down('up');H.tap('P');H.step(40)}H.rest()}};
  Object.assign(H.go,{mk_rasteira:()=>{H.place(135);PB.down('down');H.step(3);H.tap('K');H.step(3);H.rest()},
    mk_agarrao:()=>{H.place(PB.P1.c.w+PB.P2.c.w+10);H.step(2);H.tap('p');H.step(1);H.tap('k');H.step(3);H.rest()},
    mk_turbo:()=>{H.place(200);H.tap('s');H.step(4);H.tap('x');H.step(3);H.rest()},
    mk_abaixe:()=>{H.free();H.place(130);PB.down('down');let g=0;while(g++<300&&PB.P2.mvn!=='jab'||PB.P2.st!=='atk'&&g<300)H.step();H.step(3);H.tap('P');H.step(3);H.rest()},
    mk_solta:()=>{H.free();H.place(130);let g=0;while(PB.P1.st!=='held'&&g++<300)H.step();H.step(3);H.tap('P');H.step(3);H.rest()}});
  H.parry=()=>{H.place(140);let g=0;while(g++<300){const B=PB.P2;if(B.st==='atk'&&B.mv&&B.mv.act[0]-B.t===2&&!PB.hitstop){PB.down('g');H.step(4);PB.up('g');return PB.P1.fb}H.step()}return false};
  // bate de novo enquanto o boneco está no ar
  H.ar=(n=0)=>{let g=0;while(g++<90&&!PB.LIC.ok){const A=PB.P1,B=PB.P2;if(B.st==='fall'&&B.jug&&['idle','walk'].includes(A.st)&&!PB.hitstop){const d=B.x-A.x;if(d>[150,165][n%2])PB.down('right');else{PB.up('right');if(B.y<[185,140,100,60][n%4])H.tap('pkKP'[n>>2])}}H.step()}H.free();H.rest()}});

await test('Lições: um aluno só com os botões passa em todas, com cada um dos 11 lutadores',()=>{localStorage.removeItem('pb_licoes');const bad=[];
  for(const id of Object.keys(PB.CH)){const list=PB.licList(id);if(list.length!==(PB.MK[id]?24:20))bad.push(id+' tem '+list.length);
    for(const l of list){H.start(id,l.id);let n=0;
      while(!PB.LIC.ok&&n++<16){if(!l.q)(H.go[l.id]||H.go[l.id.slice(3)])(n);else{H.place(130);H.dial(l.q.pre,l.q.keys,!l.mais&&n>3?2:0);if(l.mais)H.ar(n);else{H.step(25);H.rest()}}if(PB.LIC.list[PB.LIC.i].id!==l.id)break}
      if(!PB.licDone()[l.id]||!l.q&&PB.LIC.list[PB.LIC.i].id===l.id&&!PB.LIC.ok)bad.push(id+':'+l.id)}}
  return !bad.length||bad});
await test('Lições: o que foi feito fica guardado, e quem terminou tudo ganha a marca de completo',()=>{const f=Object.keys(PB.CH).flatMap(id=>PB.licList(id).filter(q=>!PB.licDone()[q.id]).map(q=>q.id));return !f.length||f});
await test('Lições: golpe errado não conta, defesa simples não vale como perfeita, e passar leva à próxima',()=>{localStorage.removeItem('pb_licoes');
  H.start('iris','rasteira');H.place(135);H.tap('p');H.step(3);H.rest();const a=PB.LIC.n===0;
  H.start('iris','perfeita');H.place(140);PB.down('g');H.step(200);const b=!PB.LIC.ok;H.start('iris','rasteira');H.go.rasteira();H.go.rasteira();H.step(100);return a&&b&&PB.LIC.list[PB.LIC.i].id!=='rasteira'||{a,b,i:PB.LIC.i}});
await test('Lições: soltar só parte da sequência não conta',()=>{const c=PB.CH.iris.seq[0];H.start('iris','iris0');H.place(130);H.dial('',c.keys.slice(0,-1));H.step(30);H.rest();return !PB.LIC.ok});
await test('Treino comum continua sem lições',()=>{PB.match('iris','breu','treino');return PB.LIC===null});

await test('Peso do corpo: recua no preparo, avança no impacto, volta ao prumo, e as caixas não mudam',()=>{PB.learn=false;const go=on=>{const k={...PB.LEAN};if(!on)for(const q in PB.LEAN)if(q!=='ease')PB.LEAN[q]=0;
    PB.match('umbra','elastica','2p');H.free();PB.P1.x=400;PB.P2.x=540;PB.tick=0;PB.startMove(PB.P1,'strong');let lo=0,hi=0,pain=0;const box=[];for(let i=0;i<90;i++){H.step();lo=Math.min(lo,PB.P1.lean);hi=Math.max(hi,PB.P1.lean);pain=Math.max(pain,PB.P2.lean);box.push(PB.hurt(PB.P2),PB.hitbox(PB.P1))}
    Object.assign(PB.LEAN,k);return {lo,hi,pain,fim:PB.P1.lean,box:JSON.stringify(box)}};
  const a=go(true),b=go(false);return a.lo<-.02&&a.hi>.04&&a.pain>.05&&a.fim===0&&a.box===b.box&&b.hi===0||{...a,box:a.box===b.box}});

/* ---------- mouse, toque e pausa ---------- */
const box=await page.locator('#c').boundingBox();const click=async(x,y)=>{await page.mouse.click(box.x+x*box.width/1152,box.y+y*box.height/648);await page.evaluate(()=>PB.update())};
const S=fn=>page.evaluate(fn);
await S(()=>{PB.scene='mode';PB.modeSel=0});await click(576,180+5*48+4);
check('Menu: um clique em APRENDER abre a seleção',await S(()=>PB.scene==='select'&&PB.MODE==='treino'));
await click(1075,26);check('Seleção: VOLTAR na tela (no celular não há Esc)',await S(()=>PB.scene==='title'));
await S(()=>{PB.scene='options'});const som=await S(()=>PB.S.snd);await click(400,190+2*43);check('Opções: o clique muda a linha clicada, não a que estava marcada',await S(()=>PB.S.snd)===!som);
await click(400,190+2*43);
await S(()=>{PB.match('iris','breu','1p');H.free();H.step(3);window.dispatchEvent(new Event('blur'))});
check('Sair da janela no meio da luta pausa',await S(()=>PB.paused));
await click(576,145);check('Pausa: clicar em RECOMEÇAR volta ao primeiro round, com a vida cheia',await S(()=>!PB.paused&&PB.phase==='intro'&&PB.P1.hp===100));
await S(()=>{PB.match('iris','breu','1p');PB.paused=true});await click(576,170);check('Pausa: TROCAR LUTADOR volta à seleção no mesmo modo',await S(()=>PB.scene==='select'&&PB.MODE==='1p'&&!PB.paused));
await test('Arcade: a pausa não oferece recomeçar nem trocar de lutador',()=>{PB.match('iris','breu','arcade');const r=PB.pauseOpts().join();PB.match('iris','breu','1p');return r==='CONTINUAR,VOLTAR AO INÍCIO'||r});
check('Sem erros no console',errs.length===0||errs);
await browser.close();
console.log(out.join('\n')+`\n\n${pass} passaram, ${fail} falharam`);process.exit(fail?1:0);
