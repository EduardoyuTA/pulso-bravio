// Testes de combate do Pulso Bravio.
// Uso (na raiz do repositório):  node testes/combate.test.mjs
// Precisa do Playwright com Chromium (npm i -D playwright && npx playwright install chromium).
// Abre jogo/index.html?teste num navegador sem janela, servindo a pasta jogo/ como o servidor do README,
// e avança a simulação quadro a quadro (60 atualizações por segundo) pelo gancho window.PB.
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const TYPES={'.html':'text/html','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg'};
const browser=await chromium.launch();
const page=await browser.newPage({viewport:{width:1152,height:648}});
await page.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
  if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
  r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
const pageErrors=[];page.on('pageerror',e=>pageErrors.push(e.message));
await page.goto('http://pulso.teste/index.html?teste');
await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});

// helpers that run inside the page
await page.evaluate(()=>{PB.manual(true);
  const H=window.H={};
  H.fight=(a,b,mode='2p')=>{PB.match(a,b,mode);PB.phase='fight';PB.hitstop=0;for(const k in PB.held)PB.held[k]=false;return [PB.P1,PB.P2]};
  H.step=(n=1)=>{for(let i=0;i<n;i++)PB.update()};
  H.tap=k=>{PB.down(k);PB.up(k)};
  H.place=(x1,x2)=>{PB.P1.x=x1;PB.P2.x=x2;PB.P1.face=x2>x1?1:-1;PB.P2.face=-PB.P1.face};
  // runs until the hitstop is over so the clock of the fighters moves again
  H.settle=()=>{let g=0;while(PB.hitstop>0&&g++<60)PB.update()};
  // ↓ ↘ → : 'gap' frames between steps, then 'wait' frames before the caller presses the punch
  H.motion=(pre,fwd,wait=0,gap=2)=>{PB.down(pre+'down');H.step(gap);PB.down(pre+fwd);H.step(gap);PB.up(pre+'down');H.step(1+wait)};
  // o supergolpe só sai como golpe fatal, com pouca vida
  H.sup=f=>{f.hp=25;H.tap('x')};
  // agarrão: soco + chute, com → para a frente e sem direção para trás
  H.grab=(fw,pre='')=>{if(fw)PB.down(pre+'right');H.tap(pre+'p');H.step(1);H.tap(pre+'k')};
  H.release=pre=>{for(const k of ['left','right','down','up'])PB.up(pre+k)};
});

let pass=0,fail=0;const out=[];
async function test(name,fn){try{const r=await page.evaluate(fn);if(r===true){pass++;out.push('  ok   '+name)}else{fail++;out.push('  FALHA '+name+'  → '+JSON.stringify(r))}}
  catch(e){fail++;out.push('  ERRO '+name+'  → '+e.message.split('\n')[0])}}

/* ---------- 1. golpes aéreos ---------- */
await test('Golpes aéreos de todo o elenco: preparação sem caixa, impacto com caixa, recuperação sem caixa, quadro e colisão no mesmo relógio',()=>{
  const bad=[];
  for(const id of Object.keys(PB.CH))for(const mv of ['jp','jk']){
    H.fight(id,id==='breu'?'iris':'breu','treino');const A=PB.P1,m=PB.CH[id].moves[mv];
    A.st='jump';A.y=200;A.vy=0;PB.startMove(A,mv);
    for(let t=0;t<m.len;t++){A.t=t;const fr=PB.curFrame(A),hb=PB.hitbox(A),inImpact=t>=m.act[0]&&t<m.act[1];
      if(!!hb!==inImpact)bad.push(id+'.'+mv+' t='+t+' caixa='+!!hb);
      if(inImpact&&fr!==m.frames[m.k])bad.push(id+'.'+mv+' t='+t+' quadro errado no impacto');
      if(!inImpact&&fr===m.frames[m.k]&&m.frames.length>1)bad.push(id+'.'+mv+' t='+t+' pose de impacto fora da janela')}
    if(!(m.act[0]>0&&m.act[1]<m.len))bad.push(id+'.'+mv+' sem preparação ou recuperação')}
  return bad.length?bad.slice(0,6):true});

await test('Íris salta e chuta Breu: joelho não acerta, perna estendida acerta uma vez',()=>{
  const [I,B]=H.fight('iris','breu','treino');H.place(500,640);
  I.st='jump';I.y=120;I.vy=2;I.vx=0;I.airUsed=true;PB.startMove(I,'jk');const m=I.mv;
  const hp0=B.hp,log=[];
  for(let i=0;i<m.len+2&&I.st!=='idle';i++){I.vy=Math.min(I.vy,1);I.y=Math.max(I.y,100);B.x=640;H.step();H.settle();log.push([I.t,B.hp])}
  const firstHit=log.findIndex(([t,hp])=>hp<hp0);const hitT=firstHit<0?-1:log[firstHit][0];
  const hits=new Set(log.map(l=>l[1])).size-1;
  return hitT>=m.act[0]&&hitT<m.act[1]&&hits===1||{hitT,act:m.act,hits,log:log.slice(0,14)}});

await test('Entrar no alcance durante a recuperação do chute aéreo não causa dano',()=>{
  const [I,B]=H.fight('iris','breu','treino');H.place(400,900);
  I.st='jump';I.y=150;I.vy=0;I.airUsed=true;PB.startMove(I,'jk');const m=I.mv,hp0=B.hp;
  for(let i=0;i<m.len;i++){I.y=150;I.vy=0;if(I.t>=m.act[1])B.x=I.x+150;H.step()}
  return B.hp===hp0||{hp:B.hp}});

await test('Chute aéreo que erra: sem dano e volta à pose de salto até aterrissar',()=>{
  const [I,B]=H.fight('iris','breu','treino');H.place(300,900);
  PB.down('up');H.step();PB.up('up');H.step(6);H.tap('k');H.step();const hp0=B.hp,st=[];
  for(let i=0;i<60&&I.st!=='idle';i++){H.step();st.push(I.st)}
  const backToJump=st.indexOf('jump')>0&&st.indexOf('airatk')<st.indexOf('jump');
  return B.hp===hp0&&backToJump&&I.st==='idle'&&I.mv===null||{hp:B.hp,st:st.join(',')}});

await test('Aterrissar antes do fim encerra o ataque aéreo e só um golpe por salto',()=>{
  const [I]=H.fight('iris','breu','treino');H.place(300,900);
  PB.down('up');H.step();PB.up('up');H.step(30);H.tap('k');H.step();const a=I.st;
  for(let i=0;i<30&&I.st!=='idle';i++)H.step();
  const landed=I.st==='idle'&&I.mv===null&&I.y===0;
  PB.down('up');H.step();PB.up('up');H.step(4);H.tap('p');H.step(2);const first=I.st;H.step(I.mv?I.mv.len+1:1);H.tap('k');H.step(2);
  return a==='airatk'&&landed&&first==='airatk'&&I.st==='jump'||{a,landed,first,now:I.st}});

/* ---------- 2. golpes simultâneos ---------- */
// both moves are started so that their impact windows begin on the same simulation step
const trade=(a,b,mv,dist,flip)=>page.evaluate(([a,b,mv,dist,flip])=>{const [P1,P2]=H.fight(a,b);if(flip)H.place(600+dist,600);else H.place(600,600+dist);
  const s1=PB.CH[a].moves[mv].s,s2=PB.CH[b].moves[mv].s,h1=P1.hp,h2=P2.hp;
  if(s1>=s2){PB.startMove(P1,mv);H.step(s1-s2);PB.startMove(P2,mv)}else{PB.startMove(P2,mv);H.step(s2-s1);PB.startMove(P1,mv)}
  H.step(Math.min(s1,s2)+1);H.settle();return {p1:h1-P1.hp,p2:h2-P2.hp}},[a,b,mv,dist,flip]);
async function testN(name,fn){try{const r=await fn();if(r===true){pass++;out.push('  ok   '+name)}else{fail++;out.push('  FALHA '+name+'  → '+JSON.stringify(r))}}
  catch(e){fail++;out.push('  ERRO '+name+'  → '+e.message.split('\n')[0])}}
await testN('Dois golpes válidos no mesmo quadro: os dois acertam, dos dois lados',async()=>{
  const r=[];for(const [a,b] of [['iris','iris'],['breu','breu'],['iris','breu'],['dalia','faisca']])for(const flip of [0,1]){
    const x=await trade(a,b,'jab',150,flip);r.push(a+'/'+b+(flip?' inv':'')+': '+x.p1+'/'+x.p2);if(!(x.p1>0&&x.p2>0))return r}
  return true});
await testN('Troca simétrica: mesmo resultado com lados e controles invertidos',async()=>{
  const r=[];for(const [a,b] of [['iris','breu'],['dalia','faisca'],['breu','faisca']])for(const mv of ['jab','kick','strong','hkick'])for(const d of [150,200,250]){
    const x=await trade(a,b,mv,d,0),y=await trade(b,a,mv,d,1);if(x.p1!==y.p2||x.p2!==y.p1)r.push(a+'/'+b+' '+mv+' '+d+' '+JSON.stringify([x,y]))}
  return r.length?r:true});
await test('Só o golpe com alcance acerta (chute lateral do Faísca contra chute da Íris, de longe)',()=>{
  const r=[];for(const flip of [0,1]){const [P1,P2]=H.fight('faisca','iris');flip?H.place(690,400):H.place(400,690);PB.startMove(P1,'kick');PB.startMove(P2,'kick');
    const h1=P1.hp,h2=P2.hp;for(let i=0;i<16;i++){H.step();H.settle()}r.push([h1-P1.hp,h2-P2.hp])}
  return r.every(([a,b])=>a===0&&b>0)||r});
await test('Golpe que entra antes ainda interrompe o outro',()=>{
  const [P1,P2]=H.fight('iris','breu');H.place(600,750);PB.startMove(P1,'jab');H.step(1);PB.startMove(P2,'strong');
  const h1=P1.hp;for(let i=0;i<30;i++){H.step();H.settle()}
  return P1.hp===h1&&P2.hp<100||{p1:P1.hp,p2:P2.hp,st:P2.st}});
await test('Defesa alta e baixa, empurrão e dano de defesa',()=>{
  const r={};
  let [A,D]=H.fight('iris','breu');H.place(600,750);PB.down('2g');H.step();PB.startMove(A,'jab');H.step(A.mv.act[0]);H.settle();
  r.alta=[D.st,100-D.hp];PB.up('2g');
  [A,D]=H.fight('iris','breu');H.place(600,750);PB.down('2g');H.step();PB.startMove(A,'ckick');H.step(A.mv.act[0]);H.settle();
  r.baixaEmPe=[D.st];PB.up('2g');
  [A,D]=H.fight('iris','breu');H.place(600,750);PB.down('2g');PB.down('2down');H.step();PB.startMove(A,'ckick');const x0=D.x;H.step(A.mv.act[0]);H.settle();H.step(3);
  r.baixaAgachado=[D.st,100-D.hp,Math.round(D.x-x0)];PB.up('2g');PB.up('2down');
  return r.alta[0]==='bstun'&&r.alta[1]===0&&r.baixaEmPe[0]!=='bstun'&&r.baixaAgachado[0]==='bstun'&&r.baixaAgachado[2]>0||r});
await test('Duplo nocaute vira empate de round sem ponto para ninguém',()=>{
  const [P1,P2]=H.fight('iris','iris','2p');H.place(600,750);P1.hp=P2.hp=3;PB.startMove(P1,'strong');PB.startMove(P2,'strong');
  for(let i=0;i<20;i++)H.step();const msg=PB.msg;for(let i=0;i<400&&PB.phase!=='end';i++)H.step();
  return msg==='DUPLO K.O.!'&&PB.winner===null&&PB.msg==='EMPATE'&&P1.wins===0&&P2.wins===0||{msg,end:PB.msg,w:[P1.wins,P2.wins]}});
await test('Troca de golpes conta um dano, uma faísca e um combo por contato',()=>{
  const [P1,P2]=H.fight('iris','iris');H.place(600,750);PB.startMove(P1,'jab');PB.startMove(P2,'jab');H.step(4);const c=PB.lastHits;H.settle();H.step(5);
  return c.length===2&&P1.combo===1&&P2.combo===1&&100-P1.hp===4&&100-P2.hp===4||{n:c.length,combo:[P1.combo,P2.combo],hp:[P1.hp,P2.hp]}});

/* ---------- 3. comando de especial ---------- */
await test('Meia-lua rápida + soco sai o especial, dos dois lados',()=>{
  const r=[];for(const flip of [0,1]){const [P1]=H.fight('iris','breu','treino');flip?H.place(800,500):H.place(400,700);H.step(2);
    H.motion('',flip?'left':'right');PB.down('p');H.step(2);r.push(P1.mvn);PB.up('p');H.release('')}
  return r.join()==='spec,spec'||r});
await test('Meia-lua, espera longa e soco sai soco normal',()=>{
  const [P1]=H.fight('iris','breu','treino');H.place(400,700);H.step(2);H.motion('','right',20);H.release('');H.step(1);PB.down('p');H.step(2);PB.up('p');
  return P1.mvn==='jab'||P1.mvn});
await test('Segurar para a frente depois da meia-lua não deixa o especial armado',()=>{
  const [P1]=H.fight('iris','breu','treino');H.place(400,700);H.step(2);H.motion('','right',10);PB.down('p');H.step(2);PB.up('p');H.release('');
  return P1.mvn==='jab'||P1.mvn});
await test('Meia-lua lenta demais (↘ a → em mais de 18 quadros) não conta',()=>{
  const [P1]=H.fight('iris','breu','treino');H.place(400,700);H.step(2);H.motion('','right',0,20);PB.down('p');H.step(2);PB.up('p');H.release('');
  return P1.mvn==='jab'||P1.mvn});
await test('Metade do comando de um lado e metade depois de cruzar não vale',()=>{
  const [P1,P2]=H.fight('iris','breu','treino');H.place(400,700);H.step(2);
  PB.down('down');H.step(2);PB.down('right');H.step(2);PB.up('down');PB.up('right');
  H.place(700,400);H.step(1);PB.down('left');H.step(1);PB.down('p');H.step(2);PB.up('p');H.release('');
  return P1.mvn==='jab'||P1.mvn});
await test('Histórico de um jogador não interfere no outro (versus local)',()=>{
  const [P1,P2]=H.fight('iris','faisca','2p');H.place(400,700);H.step(2);H.motion('','right');PB.down('2p');H.step(2);PB.up('2p');H.release('');
  const a=P2.mvn;H.step(40);H.motion('2','left');PB.down('2p');H.step(2);PB.up('2p');H.release('2');
  return a==='jab'&&P2.mvn==='spec'&&P1.mvn!=='spec'||{a,b:P2.mvn,p1:P1.mvn}});
await test('Atalho de especial continua funcionando e entradas são limpas no novo round',()=>{
  const [P1]=H.fight('breu','iris','treino');H.place(400,700);H.step(2);H.tap('s');H.step(2);const a=P1.mvn;
  H.step(40);H.motion('','right');const had=P1.dirs.length>0;PB.startRound();const cleared=PB.P1.dirs.length===0&&had;
  return a==='spec'&&cleared||{a,cleared}});

/* ---------- 4. alcance ---------- */
await test('Alcance: rasteira da Dália é baixa e o chute do Faísca tem vantagem de distância',()=>{
  const reach=(a,mv,d)=>{let best=0;for(let dist=80;dist<420;dist+=2){const [A,D]=H.fight(a,d,'treino');H.place(400,400+dist);PB.startMove(A,mv);A.t=A.mv.act[0];
    const hb=PB.hitbox(A),hs=PB.hurt(D);if(hb&&hs.some(h=>hb.x0<h.x1&&hb.x1>h.x0&&hb.y0<h.y1&&hb.y1>h.y0))best=dist}return best};
  const sweep=(()=>{const [A]=H.fight('dalia','iris','treino');PB.startMove(A,'ckick');A.t=A.mv.act[0];const hb=PB.hitbox(A);return 592-hb.y0})();
  const fk=reach('faisca','kick','iris'),others=['iris','breu','dalia'].map(a=>reach(a,'kick','iris'));
  return sweep<80&&fk>=Math.max(...others)+30||{sweepTop:sweep,fk,others}});

/* ---------- especiais, projéteis, supergolpes, queda ---------- */
await test('Projétil do especial acerta de longe e pode ser defendido',()=>{
  let [A,D]=H.fight('iris','breu');H.place(300,800);PB.startMove(A,'spec');let g=0;while(D.hp===100&&g++<200){H.step()}const hit=100-D.hp;
  [A,D]=H.fight('iris','breu');H.place(300,800);PB.down('2g');H.step();PB.startMove(A,'spec');g=0;let blk=false;while(g++<200){H.step();if(D.st==='bstun')blk=true}PB.up('2g');
  return hit>0&&blk&&D.hp>=97||{hit,blk,hp:D.hp}});
await test('Supergolpe da Dália encaixa os 5 golpes (30 de dano)',()=>{
  const [A,D]=H.fight('dalia','iris');H.place(400,560);H.sup(A);let g=0,drops=0,hp=D.hp;
  while(g++<600&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
  return drops===5&&100-D.hp===30||{drops,hp:D.hp}});
await test('Rasteira derruba, lutador levanta e volta a agir',()=>{
  const [A,D]=H.fight('dalia','iris');H.place(400,640);PB.startMove(A,'sweep');const seen=new Set();let g=0;
  while(g++<200){H.step();seen.add(D.st);if(seen.has('rise')&&D.st==='idle')break}
  return ['fall','down','rise'].every(s=>seen.has(s))&&D.st==='idle'||[...seen]});

await test('Supergolpe defendido pode ser punido na recuperação do último golpe',()=>{
  const r={};
  for(const id of ['iris','breu','faisca']){ // a Dália começa com rasteira, que pega quem defende em pé
    const [A,D]=H.fight(id,'iris');H.place(400,560);PB.down('2g');H.sup(A);
    let g=0,open=0,hit=false;const hp0=A.hp;
    while(g++<600){const last=!(A.supQ&&A.supQ.length)&&A.mv&&A.mv.sup&&A.mv.kd;
      if(last&&A.st==='atk'&&A.inv===0&&!['bstun','hit'].includes(D.st)){open++;
        if(!hit){PB.up('2g');D.x=A.x+150; // chega perto e bate
          PB.down('2p');H.step();PB.up('2p');hit=true;continue}}
      H.step();if(hit&&PB.hitstop===0&&A.st!=='atk'&&g>60)break}
    PB.up('2g');r[id]={open,dano:hp0-A.hp};}
  return Object.values(r).every(x=>x.open>0&&x.dano>0)||r});
await test('Encostado no canto, soco fraco repetido não vira sequência infinita',()=>{
  const r={};
  for(const corner of [0,1]){const [A,D]=H.fight('iris','breu','2p');corner?H.place(1082-150,1082):H.place(400,550);
    let g=0,max=0;while(g++<900&&D.hp>0){if(['idle','walk'].includes(A.st)&&PB.hitstop===0)H.tap('p');H.step();max=Math.max(max,A.combo||0)}
    r[corner?'canto':'meio']={max,hp:D.hp}}
  return r.canto.max<=r.meio.max&&r.canto.max<=8&&r.canto.hp>50||r});

await test('Todo lutador consegue pular por cima de todo projétil (com o tempo certo, pulando para a frente)',()=>{
  const ids=Object.keys(PB.CH),bad=[];
  for(const s of ids){const sp=PB.CH[s].sp;if(!sp||sp.type!=='proj')continue;
    for(const j of ids){let ok=0;
      for(const dist of [320,440,560])for(let delay=0;delay<60&&!ok;delay++){const [A,B]=H.fight(s,j,'2p');H.place(250,250+dist);PB.startMove(A,'spec');A.st='atk';
        for(let i=0;i<160;i++){if(i===delay){PB.down('2up');PB.down('2left')}H.step();PB.hitstop=0;if(i>=delay)PB.up('2up');if(B.hp<100||(!PB.projs.length&&i>20))break}
        PB.up('2left');if(B.hp===100)ok=1}
      if(!ok)bad.push(j+' não passa por cima de '+s)}}
  return bad.length?bad:true});

/* ---------- Garança e Lastro ---------- */
await test('Vazante (Garança) e Âncora (Lastro) são baixas: pegam quem defende em pé, não quem defende agachado',()=>{
  const r={};
  for(const id of ['garanca','lastro'])for(const crouch of [0,1]){
    const [A,D]=H.fight(id,'iris');H.place(300,id==='garanca'?520:700);PB.down('2g');if(crouch)PB.down('2down');H.step();
    PB.startMove(A,'spec');let g=0,blk=false;while(g++<200){H.step();if(D.st==='bstun')blk=true}
    PB.up('2g');PB.up('2down');r[id+(crouch?' agachado':' em pé')]={blk,dano:100-D.hp}}
  const ok=['garanca','lastro'].every(id=>!r[id+' em pé'].blk&&r[id+' em pé'].dano>=10&&r[id+' agachado'].blk&&r[id+' agachado'].dano<=3);
  return ok||r});
await test('Supergolpes da Garança e do Lastro encaixam todos os golpes',()=>{
  const r={};
  for(const id of ['garanca','lastro']){const [A,D]=H.fight(id,'iris');H.place(400,560);H.sup(A);let g=0,drops=0,hp=D.hp;
    while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
    r[id]={drops,dano:100-D.hp}}
  return r.garanca.drops===5&&r.garanca.dano===30&&r.lastro.drops===4&&r.lastro.dano===32||r});
await test('Garança, Lastro, Pulso, Elástica, Matinta e Umbra na seleção: 11 lutadores e retratos carregados',()=>{
  const ids=Object.keys(PB.CH);const miss=['garanca','lastro','pulso','elastica','matinta','umbra'].filter(id=>!ids.includes(id)||!PB.META.chars[id]);
  return miss.length===0&&ids.length===11||{ids,miss}});
await test('Pulso Ascendente: avança e derruba; defendido em pé tira pouco; Taquicardia encaixa os 7 golpes',()=>{
  let [A,D]=H.fight('pulso','iris');H.place(300,520);PB.startMove(A,'spec');const seen=new Set();let g=0;
  while(g++<120){H.step();seen.add(D.st)}const dano=100-D.hp,kd=seen.has('fall')||seen.has('down');
  [A,D]=H.fight('pulso','iris');H.place(300,520);PB.down('2g');H.step();PB.startMove(A,'spec');g=0;let blk=false;
  while(g++<120){H.step();if(D.st==='bstun')blk=true}PB.up('2g');const chip=100-D.hp;
  [A,D]=H.fight('pulso','iris');H.place(400,560);H.sup(A);g=0;let drops=0,hp=D.hp;
  while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
  return dano>=12&&kd&&blk&&chip<=3&&drops===7&&100-D.hp===31||{dano,kd,blk,chip,drops,sup:100-D.hp}});

await test('Estalo Elástico: o braço esticado acerta de longe (onde o soco fraco não chega) e defendido tira pouco; Onda de Retorno encaixa os 5 golpes',()=>{
  const reach=(mv,gap)=>{const [A,D]=H.fight('elastica','iris','treino');H.place(300,300+gap);PB.startMove(A,mv);let g=0;while(g++<60)H.step();return 100-D.hp};
  const longe=reach('spec',230),jab=reach('jab',230);
  let [A,D]=H.fight('elastica','iris');H.place(300,520);PB.down('2g');H.step();PB.startMove(A,'spec');let g=0,blk=false;
  while(g++<60){H.step();if(D.st==='bstun')blk=true}PB.up('2g');const chip=100-D.hp;
  [A,D]=H.fight('elastica','iris');H.place(400,560);H.sup(A);g=0;let drops=0,hp=D.hp;
  while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
  return longe>=12&&jab===0&&blk&&chip<=3&&drops===5||{longe,jab,blk,chip,drops,sup:100-D.hp}});

await test('Matinta: o Assobio atravessa a tela, o Voo da Rasga-Mortalha reaparece colado e chuta, e a Noite da Matinta encaixa os 4 golpes',()=>{
  let [A,D]=H.fight('matinta','iris','treino');H.place(250,800);PB.startMove(A,'spec');let g=0,hp=D.hp;while(g++<160&&D.hp===hp)H.step();const assobio=100-D.hp;
  [A,D]=H.fight('matinta','iris','treino');H.place(250,700);const x0=A.x;PB.startMove(A,'spec2');let perto=1e9,inv=0;g=0;
  while(g++<60){H.step();perto=Math.min(perto,Math.abs(D.x-A.x));if(A.t>=1&&A.t<=15&&A.inv>0)inv++}const voo=100-D.hp,anda=Math.abs(A.x-x0);
  [A,D]=H.fight('matinta','iris');H.place(400,560);H.sup(A);g=0;let drops=0;hp=D.hp;
  while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
  return assobio>=8&&voo>=9&&perto<=130&&anda>=300&&inv>=14&&drops===4||{assobio,voo,perto,anda,inv,drops,sup:100-D.hp}});

await test('Umbra: o Orbe do Vazio atravessa a tela, a Passagem Sombria sai atrás do adversário (na frente, se ele estiver no canto) e o Eclipse Total encaixa os 3 golpes',()=>{
  let [A,D]=H.fight('umbra','iris','treino');H.place(250,800);PB.startMove(A,'spec');let g=0,hp=D.hp;while(g++<200&&D.hp===hp)H.step();const orbe=100-D.hp;
  const portal=(a,b)=>{[A,D]=H.fight('umbra','iris','treino');H.place(a,b);PB.startMove(A,'spec2');g=0;let lado=0,vira=0;
    while(g++<60){H.step();if(A.t===12){lado=Math.sign(A.x-D.x);vira=A.face}}return {dano:100-D.hp,lado,vira}};
  const meio=portal(300,600),canto=portal(700,1100);
  [A,D]=H.fight('umbra','iris');H.place(400,560);H.sup(A);g=0;let drops=0;hp=D.hp;
  while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80)){H.step();if(D.hp<hp){drops++;hp=D.hp}}
  return orbe>=9&&meio.dano>=9&&meio.lado===1&&meio.vira===-1&&canto.dano>=9&&canto.lado===-1&&canto.vira===1&&drops===3||{orbe,meio,canto,drops,sup:100-D.hp}});

/* ---------- arenas ---------- */
await test('Arenas: as duas carregam, ALTERNAR troca a cada luta e a escolha fixa vale',()=>{
  const S=PB.S,old=S.arena,seq=[];
  S.arena=0;for(let i=0;i<4;i++){PB.pickArena();seq.push(PB.arena)}
  S.arena=2;PB.pickArena();const fixed=PB.arena;S.arena=1;PB.pickArena();const fixed1=PB.arena;S.arena=old;
  const alt=seq[0]!==seq[1]&&seq[1]!==seq[2]&&seq[0]===seq[2];
  return PB.ARENAS.length===2&&alt&&fixed===1&&fixed1===0||{seq,fixed,fixed1}});

/* ---------- modo arcade ---------- */
await test('Arcade: escolhe no menu, enfrenta todos os outros sem repetir, perde, continua e chega à tela final',()=>{
  const key=k=>{PB.down(k);PB.update();PB.up(k);PB.update()};
  PB.scene='title';key('start');                // LUTAR → modo de jogo (HISTÓRIA é a primeira opção, ARCADE a segunda)
  key('down');key('start');if(PB.MODE!=='arcade')return {mode:PB.MODE};
  key('right');key('start');const me=PB.P1ID,arc=PB.ARC;
  const order=arc&&arc.order.slice();
  const n=Object.keys(PB.CH).length-1;if(!order||order.length!==n||new Set(order).size!==n||order.includes(me))return {order,me};
  const seen=[];let lost=false,g=0;
  while(PB.scene!=='ending'&&g++<40){
    let h=0;while(PB.scene!=='fight'&&h++<600)PB.update();
    seen.push(PB.P2ID);const loseNow=!lost&&PB.ARC.stage===2;
    h=0;while(PB.scene==='fight'&&h++<30000){if(PB.phase==='fight'){const v=loseNow?PB.P1:PB.P2;v.hp=0;v.lag=0}PB.update()}
    for(let i=0;i<50;i++)PB.update();
    if(loseNow){lost=true;if(PB.P2.wins<2)return {semDerrota:PB.P2.wins}}
    key('start')}
  const exp=[...order.slice(0,3),order[2],...order.slice(3)];
  return PB.scene==='ending'&&PB.ARC.cont===1&&JSON.stringify(seen)===JSON.stringify(exp)||{scene:PB.scene,cont:PB.ARC&&PB.ARC.cont,seen,exp}});
await test('Arcade: a CPU fica mais difícil ao longo da escada e respeita a dificuldade escolhida',()=>{
  const S=PB.S,d0=S.dif,out=[];
  for(const d of [0,1,2]){S.dif=d;PB.match('iris','breu','arcade');PB.startArcade('iris');const r=[];for(let k=0;k<PB.ARC.order.length;k++){PB.ARC.stage=k;r.push(PB.curDif())}out.push(r.join(''))}
  S.dif=d0;return out.join(' ')==='0000000011 0011111122 1122222222'||out});
await test('Frases de vitória e finais em pt-BR para todo o elenco, curtas para caber na tela',()=>{
  const bad=[];for(const id of Object.keys(PB.CH)){const q=PB.QUOTES[id],e=PB.ENDINGS[id];
    if(!q||q.length<2||q.some(t=>t.length>70))bad.push(id+' frases');if(!e||e.length>110)bad.push(id+' final')}
  return bad.length?bad:true});

/* ---------- modo história ---------- */
await test('História: escolhe no menu, abertura, 7 lutas com o rival na 6ª e o campeão na 7ª, perde e continua, salva o progresso e chega ao final',()=>{
  const key=k=>{PB.down(k);PB.update();PB.up(k);PB.update()};
  try{localStorage.removeItem('pb_hist');localStorage.removeItem('pb_hist_fim')}catch(e){}
  PB.scene='title';key('start');key('start');if(PB.MODE!=='historia')return {mode:PB.MODE};
  key('right');key('right');key('start');const me=PB.P1ID,arc=PB.ARC,st=PB.STORY[me];
  if(me!=='dalia'||!arc||!arc.story)return {me,arc};
  const o=arc.order;if(o.length!==7||new Set(o).size!==7||o.includes(me)||o[5]!==st.rival||o[6]!==PB.storyCamp(me))return {order:o};
  // a abertura aparece depois da seleção; ENTER avança (primeiro completa a fala, depois passa)
  let h=0;while(PB.scene!=='story'&&h++<200)PB.update();
  if(!PB.TALK||PB.TALK.lines.length!==PB.ABERTURA.length+st.intro.length)return {abertura:PB.TALK&&PB.TALK.lines.length};
  const talks=[];let lost=false,g=0,saved=null;
  let cur=null;const pass=()=>{let n=0;while(PB.scene==='story'&&n++<60){if(PB.TALK!==cur){cur=PB.TALK;talks.push(PB.ARC.stage+':'+cur.lines.length)}for(let i=0;i<8;i++)PB.update();key('start')}};
  while(PB.scene!=='ending'&&g++<40){
    if(PB.scene==='story'){pass();continue}
    h=0;while(PB.scene!=='fight'&&h++<600)PB.update();if(PB.scene!=='fight')return {preso:PB.scene};
    const loseNow=!lost&&PB.ARC.stage===2;
    h=0;while(PB.scene==='fight'&&h++<30000){if(PB.phase==='fight'){const v=loseNow?PB.P1:PB.P2;v.hp=0;v.lag=0}PB.update()}
    for(let i=0;i<50;i++)PB.update();
    if(loseNow)lost=true;
    key('start');if(PB.ARC&&PB.ARC.stage===4&&!saved)saved=PB.loadStory()}
  const done=PB.storyDone(),after=PB.loadStory();
  // conversas: abertura, desafio antes da 2ª e da 4ª, rival antes e depois, campeão antes da final, final
  const exp=['0:'+(PB.ABERTURA.length+st.intro.length),'1:2','3:2','5:'+st.pre.length,'6:'+st.pos.length,'6:3','6:'+st.end.length];
  return PB.scene==='ending'&&PB.ARC.cont===1&&JSON.stringify(talks)===JSON.stringify(exp)&&saved&&saved.id==='dalia'&&saved.stage===4&&!after&&done.includes('dalia')
    ||{scene:PB.scene,talks,exp,saved,after,done}});
await test('História: ESC pula a conversa e o jogo retoma a luta salva da mesma lutadora',()=>{
  const key=k=>{PB.down(k);PB.update();PB.up(k);PB.update()};
  try{localStorage.setItem('pb_hist',JSON.stringify({id:'breu',order:['iris','dalia','faisca','brasa','garanca','lastro','elastica'],stage:3,cont:2}))}catch(e){}
  PB.scene='title';key('start');key('start');for(let i=0;i<1;i++)key('right');key('start');
  if(PB.P1ID!=='breu'||PB.ARC.stage!==3||PB.ARC.cont!==2)return {p1:PB.P1ID,arc:PB.ARC};
  let h=0;while(PB.scene!=='story'&&h++<200)PB.update();const t=PB.TALK&&PB.TALK.title;
  key('esc');h=0;while(PB.scene==='story'&&h++<5)PB.update();
  try{localStorage.removeItem('pb_hist')}catch(e){}
  return t==='LUTA 4 DE 7'&&PB.scene==='vs'&&PB.P2ID==='brasa'||{t,scene:PB.scene,p2:PB.P2ID}});
await test('História: todo o elenco tem abertura, rival, conversas e final em pt-BR que cabem na caixa',()=>{
  const bad=[],ids=Object.keys(PB.CH),ok=w=>w==='vz'||w==='nr'||ids.includes(w);
  for(const id of ids){const s=PB.STORY[id];if(!s){bad.push(id+' sem história');continue}
    if(!ids.includes(s.rival)||s.rival===id||s.rival===PB.storyCamp(id))bad.push(id+' rival');
    if(!PB.CHAL[id]||PB.CHAL[id].length<2)bad.push(id+' desafio');
    for(const k of ['intro','pre','pos','fin','end'])if(!s[k]||!s[k].length||s[k].some(l=>!ok(l[0])||!l[1]||l[1].length>186))bad.push(id+' '+k);
    if(s.pre&&!s.pre.some(l=>l[0]===s.rival))bad.push(id+' rival não fala');
    if(!s.fim||s.fim.length>110)bad.push(id+' fim')}
  for(const c of ['elastica','lastro'])if(!PB.CAMPF[c])bad.push(c+' campeão');
  return bad.length?bad:true});

/* ---------- 5. partida inteira ---------- */
/* ---------- CPU (09/12): projéteis, punição e leitura ---------- */
await test('Investida especial atravessa projétil: Giro Violeta passa pela Maré de Punhos e acerta a Íris',()=>{
  const [I,D]=H.fight('iris','dalia','2p');H.place(420,700);
  PB.startMove(I,'spec');let g=0;while(!PB.projs.length&&g++<40)H.step();
  // a Dália sai na investida quando o projétil está quase nela
  g=0;while(Math.abs(PB.projs[0].x-D.x)>200&&g++<60)H.step();
  const hpD=D.hp,hpI=I.hp;PB.startMove(D,'spec');
  for(let i=0;i<60;i++){H.step();H.settle()}
  return (D.hp===hpD&&I.hp<hpI)||{hpD:[hpD,D.hp],hpI:[hpI,I.hp]}});

await test('CPU no NORMAL resiste a quem só segura trás e solta especial: vence ao menos 20% (antes, 2%)',()=>{
  // sorteios fixos, para o resultado não variar de uma execução para outra
  const rnd=Math.random;let seed=20261209;PB.tick=0;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;
  let cpu=0,n=0;
  for(let rep=0;rep<2;rep++)for(const a of ['iris','breu','brasa','faisca','lastro'])for(const b of ['dalia','lastro','faisca','breu']){if(a===b)continue;
    PB.match(a,b,'1p');let t=0,g=0;
    while(PB.scene==='fight'&&g++<60*400){const P=PB.P1,C=PB.P2,fwd=C.x>P.x?'right':'left',back=fwd==='right'?'left':'right';
      for(const k of ['left','right','up','down'])PB.up(k);
      if(PB.phase==='fight'){PB.down(back);if(t++%40===0){PB.up(back);H.tap('s')}}
      PB.update()}
    for(const k of ['left','right','up','down'])PB.up(k);
    n++;if(PB.P2.wins>=2)cpu++}
  Math.random=rnd;
  return cpu/n>=.2||{cpuVenceu:cpu,lutas:n}});

await test('CPU contra CPU até o fim: rounds, vitória e tela de resultado',()=>{
  PB.match('iris','breu','1p');PB.P1.cpu=true;let g=0;while(PB.scene!=='result'&&g++<60*60*8)PB.update();
  return PB.scene==='result'&&(PB.P1.wins===2||PB.P2.wins===2)||{scene:PB.scene,w:[PB.P1.wins,PB.P2.wins],round:PB.round}});
await test('Dália contra Faísca (CPU) termina e a revanche começa do zero',()=>{
  PB.match('dalia','faisca','1p');PB.P1.cpu=true;let g=0;while(PB.scene!=='result'&&g++<60*60*8)PB.update();
  const ended=PB.scene==='result';for(let i=0;i<50;i++)PB.update();PB.down('start');PB.update();PB.up('start');
  return ended&&PB.scene==='fight'&&PB.P1.wins===0&&PB.P2.wins===0&&PB.round===1||{ended,scene:PB.scene,w:[PB.P1.wins,PB.P2.wins]}});

await test('Soco em pé do Lastro pega a Pulso agachada golpeando (antes passava por cima)',()=>{
  const ov=(a,b)=>a.x0<b.x1&&a.x1>b.x0&&a.y0<b.y1&&a.y1>b.y0,res={};
  for(const mv of ['jab','strong']){let n=0,t=0;for(const pm of ['cpunch','ckick'])for(let d=120;d<=200;d+=8){
    PB.match('lastro','pulso','2p');PB.P1.x=400;PB.P2.x=400+d;PB.startMove(PB.P1,mv);PB.P1.t=PB.P1.mv.act[0];
    PB.startMove(PB.P2,pm);for(let k=0;k<PB.P2.mv.len;k+=2){PB.P2.t=k;t++;const hb=PB.hitbox(PB.P1),hu=PB.hurt(PB.P2)||[];if(hb&&hu.some(b=>ov(hb,b)))n++}}
    res[mv]=Math.round(100*n/t)}
  return res.jab>=30&&res.strong>=30||res});

/* ---------- agarrão e segundo especial ---------- */
await test('Segundo especial sai com ↓ ↙ ← + chute e com ↓ + especial, dos dois lados; meia-lua para a frente + chute continua chute',()=>{
  const r=[];
  for(const side of [0,1]){const [A]=H.fight('iris','breu','2p');if(side)H.place(700,400);else H.place(400,700);H.step(2);
    const back=side?'right':'left',fw=side?'left':'right';
    H.motion('',back);H.tap('k');H.step(1);r.push(A.mvn);H.release('');
    H.fight('iris','breu','2p');if(side)H.place(700,400);else H.place(400,700);H.step(2);PB.down('down');H.step(1);H.tap('s');H.step(1);r.push(PB.P1.mvn);H.release('');
    H.fight('iris','breu','2p');if(side)H.place(700,400);else H.place(400,700);H.step(2);H.motion('',fw);H.tap('k');H.step(1);r.push(PB.P1.mvn);H.release('')}
  return r.join()==='spec2,spec2,kick,spec2,spec2,kick'||r});

await test('Segundo especial de cada lutador acerta o boneco parado na distância em que a CPU usa',()=>{
  const bad={};
  for(const id of Object.keys(PB.CH)){const s2=PB.SP2[id],B=id==='breu'?'iris':'breu';
    const [A,D]=H.fight(id,B,'treino');const d=Math.max(A.c.w+D.c.w+8,Math.min(s2.ai[1]-15,(s2.ai[0]+s2.ai[1])/2));H.place(400,400+d);
    PB.startMove(A,'spec2');let g=0;while(g++<150&&A.st==='atk'){H.step();H.settle()}
    if(D.hp>=100)bad[id]={d,hp:D.hp}}
  return Object.keys(bad).length?bad:true});

await test('Tremor do Cais e Estacas do Cais são baixas; Joelhada Cardíaca é alta',()=>{
  const r={};
  for(const [id,low] of [['breu',1],['lastro',1],['pulso',0]])for(const crouch of [0,1]){
    const [A,D]=H.fight(id,'iris');H.place(400,400+Math.max(140,(PB.SP2[id].ai[0]+PB.SP2[id].ai[1])/2-20));PB.down('2g');if(crouch)PB.down('2down');H.step();
    PB.startMove(A,'spec2');let g=0,blk=false;while(g++<150){H.step();if(D.st==='bstun')blk=true}
    H.release('2');r[id+(crouch?' agachado':' em pé')]=blk}
  const ok=r['breu em pé']===false&&r['breu agachado']&&r['lastro em pé']===false&&r['lastro agachado']&&r['pulso em pé']&&r['pulso agachado']===false;
  return ok||r});

await test('Gancho da Correnteza (Íris) passa invulnerável pelo chute aéreo do Breu e derruba',()=>{
  const [I,B]=H.fight('iris','breu','treino');H.place(500,620);
  B.st='jump';B.y=150;B.vy=2;B.vx=-1;B.airUsed=true;PB.startMove(B,'jk');PB.startMove(I,'spec2');
  let g=0,fell=false;while(g++<60){H.step();H.settle();if(['fall','down'].includes(B.st))fell=true}
  return I.hp===100&&fell||{iris:I.hp,breu:B.hp,st:B.st}});

await test('Voadora Elétrica (Faísca) atravessa a Maré de Punhos e acerta a Íris',()=>{
  const [F,I]=H.fight('faisca','iris','treino');H.place(380,760);
  PB.startMove(I,'spec');let g=0;while(g++<80&&!PB.projs.length)H.step();
  while(g++<200&&PB.projs.length&&Math.abs(PB.projs[0].x-F.x)>200)H.step();
  PB.startMove(F,'spec2');const hp0=F.hp;let k=0;while(k++<60){H.step();H.settle()}
  return F.hp===hp0&&I.hp<100||{faisca:F.hp,iris:I.hp}});

await test('Laço Elástico puxa o adversário para perto',()=>{
  const [E,D]=H.fight('elastica','breu','treino');H.place(400,590);const d0=D.x-E.x;
  PB.startMove(E,'spec2');let g=0;while(g++<40){H.step();H.settle()}
  return D.hp<100&&D.x-E.x<d0-20||{d0,d:D.x-E.x,hp:D.hp}});

await test('Agarrão: de perto, soco + chute agarra quem defende, tira 12 e derruba; com → para a frente, sem direção para trás',()=>{
  const r=[];
  for(const back of [0,1]){const [A,D]=H.fight('iris','dalia','2p');H.place(400,400+A.c.w+D.c.w+20);PB.down('2g');H.step(2);
    H.grab(!back);H.step(PB.GRAB.s+1);const grabbed=A.st==='grab'&&D.st==='held';H.release('');H.release('2');
    let g=0,fell=false,lado=0;while(g++<90){H.step();H.settle();if((D.st==='fall'||D.st==='down')&&!fell){fell=true;lado=Math.sign(D.x-A.x)}}
    r.push({grabbed,fell,dano:100-D.hp,lado})}
  const ok=r[0].grabbed&&r[0].fell&&r[0].dano===PB.GRAB.dmg&&r[0].lado===1&&r[1].grabbed&&r[1].fell&&r[1].lado===-1;
  return ok||r});

await test('Agarrão: de longe a mão passa no vazio; não agarra quem está atordoado nem no ar',()=>{
  const r=[];let [A,D]=H.fight('iris','dalia','2p');H.place(400,640);H.step(2);H.grab(1);H.step(PB.GRAB.s+2);r.push(A.st+!!A.grabT);H.release('');
  [A,D]=H.fight('iris','dalia','2p');H.place(400,400+A.c.w+D.c.w);D.st='hit';D.stun=20;r.push(PB.canGrab(A,D));
  D.st='jump';D.y=40;r.push(PB.canGrab(A,D));D.st='idle';D.y=0;r.push(PB.canGrab(A,D));
  return r.join()==='grabfalse,false,false,true'||r});

await test('Agarrão: quem aperta soco forte até 12 quadros depois de ser pego escapa sem dano',()=>{
  const [A,D]=H.fight('breu','pulso','2p');H.place(400,400+A.c.w+D.c.w+10);H.step(2);
  H.grab(1);H.step(PB.GRAB.s+12);const held=D.st==='held';H.tap('2P');let g=0;while(g++<60){H.step();H.settle()}H.release('');
  return held&&D.hp===100&&A.hp===100&&!['fall','down'].includes(D.st)||{held,d:D.hp,st:D.st}});

await test('Botão de defesa: segurando F (sem trás) defende soco em pé; com ↓ defende rasteira; em pé leva a rasteira',()=>{
  const r=[];
  for(const [mv,down] of [['jab',0],['ckick',1],['ckick',0]]){const [A,D]=H.fight('iris','breu','2p');H.place(400,400+A.c.w+D.c.w+30);H.step(2);
    PB.down('2g');if(down)PB.down('2down');H.step(2);const st=D.st;PB.startMove(A,mv);let g=0,blk=false;while(g++<40){H.step();H.settle();if(D.st==='bstun')blk=true}
    H.release('2');PB.up('2g');r.push(st+':'+(blk&&D.hp>=99?'defendeu':'apanhou'))}
  return r.join()==='block:defendeu,cblock:defendeu,block:apanhou'||r});

await test('Treino mostra a vantagem do último golpe: soco fraco defendido é quase neutro, especial da Pulso defendido é muito negativo',()=>{
  const r={};
  for(const [id,mv] of [['iris','jab'],['pulso','spec']]){const [A,D]=H.fight(id,'breu','treino');PB.dummy=1;H.place(400,400+A.c.w+D.c.w+(mv==='spec'?120:20));H.step(2);
    PB.startMove(A,mv);let g=0;while(g++<150&&!(PB.trainAdv&&PB.trainAdv.v!=null)){H.step()}r[id]=PB.trainAdv}
  PB.dummy=0;
  return r.iris&&r.iris.blk&&Math.abs(r.iris.v)<=6&&r.pulso&&r.pulso.blk&&r.pulso.v<=-12||r});

await test('Agarrão: a mão leva alguns quadros; quem pula antes escapa e quem agarrou fica parado',()=>{
  const [A,D]=H.fight('garanca','iris','2p');H.place(400,400+A.c.w+D.c.w+10);H.step(2);
  H.grab(1);H.step(1);PB.down('2up');H.step(PB.GRAB.s+2);H.release('');H.release('2');
  const whiff=A.st==='grab'&&!A.grabT&&D.st!=='held';let g=0;while(A.st==='grab'&&g++<60)H.step();
  return whiff&&g>=PB.GRAB.whiff-PB.GRAB.s-6||{whiff,a:A.st,d:D.st,g}});

await test('Agarrão: logo depois de defender ninguém pode ser agarrado (a mão passa no vazio)',()=>{
  const [A,D]=H.fight('breu','dalia','2p');H.place(400,400+A.c.w+D.c.w+10);H.step(2);
  D.st='bstun';D.stun=1;D.t=0;H.step(1);const prot=D.noGrab>0&&!PB.canGrab(A,D);
  H.grab(1);H.release('');const mv=D.st;
  let g=0;while(D.noGrab>0&&g++<30)H.step();
  return prot&&mv!=='held'||{prot,mv,ng:D.noGrab}});

/* ---------- física dos corpos ---------- */
await test('Andar tem aceleração e freada curtas: começa devagar, chega à velocidade cheia e desliza pouco ao soltar',()=>{
  const [I]=H.fight('iris','breu');H.place(200,1000);const xs=[I.x];PB.down('right');for(let i=0;i<14;i++){H.step();xs.push(I.x)}PB.up('right');
  const v=xs.slice(1).map((x,i)=>x-xs[i]),x0=I.x;H.step(12);const slide=I.x-x0,x1=I.x;H.step(5);const full=PB.CH.iris.walk[0];
  return v[0]>0&&v[0]<full*.6&&Math.abs(v[13]-full)<.1&&slide>1&&slide<12&&Math.abs(I.x-x1)<.1||{v,slide}});
await test('Golpe em movimento leva o embalo do passo; parado não sai do lugar',()=>{
  const go=walk=>{const [I]=H.fight('iris','breu');H.place(200,1000);if(walk)PB.down('right');H.step(12);PB.up('right');const x=I.x;H.tap('p');H.step(10);return I.x-x};
  const a=go(true),b=go(false);return a>6&&a<30&&b===0||{a,b}});
await test('Pulo tem preparo no chão e aceita a direção apertada durante o preparo',()=>{
  const [I]=H.fight('iris','breu');H.place(300,1000);PB.down('up');H.step();PB.up('up');const st=I.st,y=I.y;PB.down('right');H.step(1);PB.up('right');
  let g=0;while(I.st==='prejump'&&g++<10)H.step();const x=I.x;H.step(10);
  return st==='prejump'&&y===0&&g>0&&g<5&&I.st==='jump'&&I.y>60&&I.x-x>30||{st,y,g,now:I.st,h:I.y,dx:I.x-x}});
await test('Pouso: alguns quadros sem golpear, mas dá para defender; golpe aéreo pousa mais pesado',()=>{
  const land=atk=>{const [I]=H.fight('iris','breu');H.place(300,1000);PB.down('up');H.step();PB.up('up');H.step(36);if(atk)H.tap('k');let g=0;while(I.st!=='land'&&g++<60)H.step();
    let n=0;while(I.st==='land'&&n<20){H.step();n++}return n};
  const a=land(false),b=land(true);
  const [B,I]=H.fight('breu','iris');H.place(500,640);I.st='land';I.t=0;I.landT=6;PB.down('2g');PB.startMove(B,'jab');B.t=B.mv.act[0]-1;H.step();PB.up('2g');
  return a>0&&a<b&&b<=8&&I.st==='bstun'||{a,b,st:I.st}});
await test('Queda quica uma vez, desliza e para; o lutador levanta depois',()=>{
  const [I,B]=H.fight('iris','breu');H.place(400,540);PB.startMove(I,'sweep');const ys=[];let g=0;while(B.st!=='down'&&g++<200){H.step();ys.push(B.y)}
  let tops=0;for(let i=1;i<ys.length-1;i++)if(ys[i]>1.5&&ys[i]>ys[i-1]&&ys[i]>=ys[i+1])tops++;const x0=B.x;H.step(20);const x1=B.x;H.step(5);const x2=B.x;for(let i=0;i<60;i++)H.step();
  return tops===2&&x1-x0>1&&Math.abs(x2-x1)<.2&&B.st==='idle'&&B.vx===0||{tops,d1:x1-x0,d2:x2-x1,st:B.st,vx:B.vx}});
await test('Peso: o mesmo golpe empurra mais a Íris do que o Breu e o Lastro',()=>{
  const d=id=>{const [,D]=H.fight('dalia',id);H.place(500,640);PB.startMove(PB.P1,'jab');const x=D.x;for(let i=0;i<40;i++)H.step();return D.x-x};
  const r=['iris','breu','lastro'].map(d);return r[0]>r[1]*1.1&&r[0]>r[2]*1.1&&r[1]>5||r});
await test('Corpos sobrepostos se separam aos poucos (sem teleporte), inclusive no canto',()=>{
  const r=[];for(const [x1,x2] of [[600,610],[1082,1080],[70,72]]){const [A,B]=H.fight('breu','lastro');A.x=x1;B.x=x2;let max=0;const min=A.c.w+B.c.w;
    for(let i=0;i<40;i++){const a=A.x,b=B.x;H.step();max=Math.max(max,Math.abs(A.x-a),Math.abs(B.x-b))}
    r.push([Math.round(max*10)/10,Math.round(Math.abs(A.x-B.x)),min])}
  return r.every(([m,d,min])=>m<=14&&d>=min-1)||r});

/* ---------- arrancada, emenda e contra-ataque ---------- */
await test('Dois toques para a frente arrancam mais longe que andar; um toque ou toques lentos só andam',()=>{
  const go=(gap,n)=>{const [I]=H.fight('iris','breu');H.place(200,1000);const x=I.x;let d=0;for(let j=0;j<n;j++){PB.down('right');H.step(2);PB.up('right');H.step(gap);if(I.st==='dash')d=1}for(let i=0;i<25;i++){H.step();if(I.st==='dash')d=1}return [d,I.x-x,I.st]};
  const a=go(3,2),b=go(3,1),c=go(20,2);return a[0]===1&&a[1]>80&&a[2]==='idle'&&b[0]===0&&c[0]===0||{a,b,c}});
await test('Recuo rápido: dois toques para trás, escapa de um golpe no começo e fica aberto no fim',()=>{
  const go=late=>{const [B,I]=H.fight('breu','iris');H.place(500,640);const tap=()=>{PB.down('2right');H.step();PB.up('2right');H.step()};tap();PB.down('2right');H.step();PB.up('2right');const st=I.st;
    if(late)H.step(10);I.x=B.x+140;PB.startMove(B,'jab');B.t=B.mv.act[0]-1;H.step();return [st,I.hp]};
  const a=go(false),b=go(true);return a[0]==='bdash'&&a[1]===100&&b[1]<100||{a,b}});
await test('Da arrancada sai golpe com embalo e dá para defender com o botão',()=>{
  const dash=()=>{const [I]=H.fight('iris','breu');H.place(200,1000);PB.down('right');H.step();PB.up('right');H.step();PB.down('right');H.step();PB.up('right');H.step(6);return I};
  let I=dash();const x=I.x;H.tap('P');H.step(8);const a=[I.mvn,I.st,I.x-x];I=dash();PB.down('g');H.step(2);const b=I.st;PB.up('g');return a[0]==='strong'&&a[2]>12&&b==='block'||{a,b}});
await test('Golpe que acerta emenda no especial e no supergolpe; no vazio não emenda',()=>{
  const go=(x2,key,meter)=>{const [I,B]=H.fight('iris','breu');H.place(500,x2);I.meter=meter;PB.startMove(I,'strong');H.step(I.mv.act[0]+1);H.settle();const len=I.mv.len;if(key==='x')I.hp=25;H.tap(key);H.step(2);return [I.mvn,PB.cutinOn,I.t<len]};
  const a=go(650,'s',0),b=go(1000,'s',0),c=go(650,'x',100);return a[0]==='spec'&&b[0]==='strong'&&c[1]===true||{a,b,c}});
await test('Emenda é combo de verdade: soco forte da Íris e Maré de Punhos somam 2 golpes, e ninguém fica preso para sempre',()=>{
  const [I,B]=H.fight('iris','breu');H.place(500,650);PB.startMove(I,'strong');H.step(I.mv.act[0]+1);H.settle();H.tap('s');let m=0;for(let i=0;i<60;i++){H.step();m=Math.max(m,I.combo)}
  // no canto: soco forte + especial repetidos sem parar; o combo tem de acabar
  let worst=0;for(const id of Object.keys(PB.CH)){const [A,D]=H.fight(id,'breu');H.place(920,1082);for(let i=0;i<500;i++){D.hp=100;if(i%4===0)H.tap(A.st==='atk'&&A.hitDone?'s':'P');H.step();worst=Math.max(worst,A.combo)}}
  return m===2&&worst<=8||{m,worst}});
await test('Contra-ataque dá mais dano; punição avisa; troca de golpes não conta como contra-ataque',()=>{
  const go=(t,both)=>{const [B,I]=H.fight('breu','iris');H.place(500,650);PB.startMove(I,'hkick');I.t=t;if(both){I.t=I.mv.act[0]-1}PB.startMove(B,'jab');B.t=B.mv.act[0]-1;H.step();return [100-I.hp,PB.calls.map(c=>c.k).filter(k=>k!=='first').join()]};
  const [B,I]=H.fight('breu','iris');H.place(500,650);PB.startMove(B,'jab');B.t=B.mv.act[0]-1;H.step();const base=[100-I.hp,PB.calls.map(c=>c.k).join()];
  const ctr=go(1),pun=go(PB.CH.iris.moves.hkick.act[1]+1),tr=go(0,true);
  return base[1]==='first'&&ctr[0]>base[0]&&ctr[1]==='ctr'&&pun[0]===base[0]&&pun[1]==='pun'&&tr[1]===''||{base,ctr,pun,tr}});
await test('Supergolpe de cada lutador encaixa inteiro em todo o elenco (nenhum golpe passa por cima)',()=>{
  const ids=Object.keys(PB.CH),bad=[];for(const a of ids)for(const d of ids){const [A,D]=H.fight(a,d);H.place(300,480);H.sup(A);for(let i=0;i<400;i++)H.step();
    const got=(100-D.hp)/(PB.CH[d].armor||1);if(got<28)bad.push(a+' em '+d+': '+Math.round(got))}return bad.length?bad:true});
await test('Supergolpe vira para o adversário que passou para as costas entre um golpe e outro',()=>{
  const [I,B]=H.fight('iris','breu');H.place(500,1000);H.sup(I);let g=0;while(!(I.st==='atk'&&I.mv.sup)&&g++<200)H.step();B.x=250;const a=I.face,id=I.atkId;while(I.atkId===id&&g++<300)H.step();
  return a===1&&I.face===-1||{a,f:I.face}});
/* ---------- supergolpes e especial turbinado ---------- */
await test('Supergolpe que não encosta no primeiro golpe acaba ali e deixa quem errou aberto; de longe a corrida alcança',()=>{
  const r={};for(const id of Object.keys(PB.CH)){
    let [A,D]=H.fight(id,'iris');H.place(200,1000);H.sup(A);let g=0,open=0;while(g++<400&&(PB.cutinOn||A.st!=='idle'||g<5)){H.step();if(A.st==='swhiff'&&A.inv===0)open++}
    const vazio=D.hp===100&&open>=15&&!A.supQ&&!PB.projs.length;
    [A,D]=H.fight(id,'iris');H.place(300,700);H.sup(A);g=0;while(g++<700&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<100))H.step();
    if(!vazio||100-D.hp<30)r[id]={open,hp:D.hp}}
  return Object.keys(r).length===0||r});
await test('Supergolpe defendido em pé: ninguém leva a sequência pela defesa (só o desgaste)',()=>{
  const r={};for(const id of Object.keys(PB.CH)){const [A,D]=H.fight(id,'iris');H.place(400,560);PB.down('2g');H.sup(A);let g=0;while(g++<600&&(A.supQ||PB.hitstop>0||A.st==='atk'||g<80))H.step();PB.up('2g');if(D.hp<88||D.hp===100)r[id]=D.hp}
  return Object.keys(r).length===0||r});
await test('Final do supergolpe: cada lutador tem o seu, aparece no último golpe e some sozinho',()=>{
  const r={};for(const id of Object.keys(PB.CH)){const [A,D]=H.fight(id,'iris');H.place(400,560);H.sup(A);let g=0,mx=0;while(g++<520){H.step();mx=Math.max(mx,PB.vfx.length);if(PB.vfx.length&&g%9===0)PB.draw()}
    if(mx<4||PB.vfx.length||!PB.ELEM[id])r[id]={mx,resta:PB.vfx.length}}
  return Object.keys(r).length===0||r});
await test('Especial turbinado: gasta meia barra, tira mais e derruba, nos 11 lutadores; sem meia barra não sai',()=>{
  const go=(id,ex,meter=50)=>{const [A,D]=H.fight(id,'iris');H.place(400,570);A.meter=meter;if(ex)H.tap('x');else PB.startMove(A,'spec');let g=0,kd=false,inv=0;while(g++<150){H.step();if(D.st==='fall')kd=true;if(A.st==='atk'&&A.inv>0)inv++}return{dano:100-D.hp,kd,m:A.meter,inv}};
  const r={};for(const id of Object.keys(PB.CH)){const n=go(id,false),t=go(id,true);if(!(t.dano>n.dano&&t.kd&&t.m<20&&t.inv>=3))r[id]={n,t}}
  const no=go('iris',true,49);if(no.dano)r.semBarra=no;return Object.keys(r).length===0||r});
await test('Turbinado direto: o botão sozinho solta o especial 1 e com ↓ o especial 2; barra cheia não solta supergolpe',()=>{
  const [A]=H.fight('iris','breu');H.place(300,800);A.meter=60;PB.down('down');H.step(2);H.tap('x');H.step(2);const a=A.mvn==='spec2'&&!!A.mv.ex&&A.meter<11;PB.up('down');
  const [B]=H.fight('iris','breu');H.place(300,800);B.meter=100;H.tap('x');H.step(2);const b=!PB.cutinOn&&B.mvn==='spec'&&!!B.mv.ex&&B.meter<51;return a&&b||{a,b}});
await test('Projétil turbinado apaga o projétil comum e segue; dois comuns se anulam',()=>{
  const go=ex=>{const [A,B]=H.fight('iris','matinta');H.place(200,950);if(ex){A.meter=50;H.tap('x')}else PB.startMove(A,'spec');PB.startMove(B,'spec');let g=0;while(g++<200&&B.hp===100)H.step();return 100-B.hp};
  const ex=go(true),n=go(false);return ex>=14&&n===0||{ex,n}});
await test('Nocaute com golpe fatal mostra K.O. FATAL!',()=>{
  const [A,D]=H.fight('breu','iris');H.place(400,560);D.hp=30;H.sup(A);let g=0;while(g++<500&&PB.phase==='fight')H.step();const m=PB.msg;
  const [B,E]=H.fight('breu','iris');H.place(400,540);E.hp=3;PB.startMove(B,'jab');g=0;while(g++<60&&PB.phase==='fight')H.step();return m==='K.O. FATAL!'&&PB.msg==='K.O.!'||[m,PB.msg]});
// a CPU decide pelo contador de quadros (tick), que depende do tempo de carga da página: zerado aqui, a semente dá sempre as mesmas lutas
await test('CPU usa arrancada, recuo rápido e emenda',()=>{
  const rnd=Math.random;let seed=99;PB.tick=0;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;const u={dash:0,bdash:0,emenda:0};
  for(const [a,b] of [['iris','breu'],['dalia','faisca'],['umbra','pulso'],['garanca','lastro'],['brasa','elastica'],['matinta','iris'],['breu','dalia'],['faisca','umbra']]){PB.match(a,b,'1p');PB.P1.cpu=true;let g=0;const pr=[{},{}];
    while(PB.scene==='fight'&&g++<7200){PB.update();[PB.P1,PB.P2].forEach((f,i)=>{const q=pr[i];if(f.st!==q.st&&u[f.st]!=null)u[f.st]++;if(f.atkId!==q.id&&q.st==='atk'&&q.hit&&f.st==='atk'&&/^spec/.test(f.mvn)&&!f.supQ)u.emenda++;pr[i]={st:f.st,id:f.atkId,hit:f.hitDone}})}}
  Math.random=rnd;return u.dash>=8&&u.bdash>=8&&u.emenda>=4||u});

/* ---------- gráficos ---------- */
await test('Luz da arena: o quadro iluminado muda de cor, mantém a silhueta e o cache tem limite',()=>{
  const px=c=>c.getContext('2d').getImageData(0,0,c.width,c.height).data;H.fight('iris','breu');const fr=PB.frames('iris','idle')[0],raw=PB.silBuf('iris',fr,'#000000'),lit=PB.litBuf('iris',fr,1),a=px(raw),b=px(lit);
  let sil=0,op=0;for(let i=3;i<a.length;i+=4){if((a[i]>127)!==(b[i]>127))sil++;if(b[i]>127)op++}
  const l2=px(PB.litBuf('iris',fr,-1));let dif=0;for(let i=0;i<b.length;i+=4)if(b[i+3]>127&&Math.abs(b[i]-l2[i])>8)dif++;
  for(const id of Object.keys(PB.CH))for(const n of ['idle','walk','jab','kick','ko'])for(const f of PB.frames(id,n))if(PB.hasSheet(id)){PB.litBuf(id,f,1);PB.litBuf(id,f,-1)}
  return sil===0&&op>1000&&dif>50&&PB.bufCount()<=PB.BUFMAX||{sil,op,dif,n:PB.bufCount()}});
await test('Investida e supergolpe deixam rastro que some sozinho; golpe comum não deixa',()=>{
  const max=(id,mv)=>{const [A]=H.fight(id,'breu');H.place(200,1000);PB.startMove(A,mv);let m=0;for(let i=0;i<A.c.moves[mv].len;i++){H.step();m=Math.max(m,PB.trails.length)}H.step(40);return [m,PB.trails.length]};
  const a=max('dalia','spec'),b=max('dalia','jab');return a[0]>=3&&a[1]===0&&b[0]===0||{a,b}});
await test('Câmera de impacto: aproxima no nocaute, nunca mostra fora da arena e volta ao normal',()=>{
  const [A,B]=H.fight('iris','breu');H.place(930,1075);B.hp=1;PB.startMove(A,'strong');let z=1,out=0;
  for(let i=0;i<130;i++){H.step();const c=PB.cam;z=Math.max(z,c.z);const x0=c.x-576/c.z,y0=c.y-324/c.z;if(x0<-.01||y0<-.01||x0+1152/c.z>1152.01||y0+648/c.z>648.01)out++}
  const [C]=H.fight('iris','breu');H.place(200,1000);H.step(60);return z>1.08&&z<1.3&&out===0&&PB.cam.z===1||{z,out,end:PB.cam.z}});
await test('Aparelho lento: os efeitos baixam sozinhos; um engasgo curto ou 60 quadros por segundo não mexem',()=>{
  H.fight('iris','breu');PB.FXQ=2;const run=(dt,n)=>{for(let i=0;i<n;i++)PB.watchSpeed(dt)};run(16.7,180);const a=PB.FXQ;run(40,40);run(16.7,180);const b=PB.FXQ;run(40,270);const c=PB.FXQ;PB.FXQ=2;
  return a===2&&b===2&&c<2||{a,b,c}});
await test('As duas arenas desenham em todos os níveis de efeito sem erro',()=>{
  for(const q of [0,1,2])for(const a of [0,1]){PB.FXQ=q;H.fight('umbra','matinta');PB.arena=a;for(let i=0;i<12;i++){H.step(5);PB.draw()}}PB.FXQ=2;return true});

await test('CPU usa o agarrão e o segundo especial',()=>{
  const rnd=Math.random;let seed=777;PB.tick=0;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;
  const used={grab:0,spec2:0};
  for(const [a,b] of [['iris','breu'],['lastro','dalia'],['faisca','pulso'],['elastica','garanca'],['brasa','breu']]){
    PB.match(a,b,'1p');PB.P1.cpu=true;let g=0,seen={};
    while(PB.scene==='fight'&&g++<60*120){PB.update();for(const f of [PB.P1,PB.P2]){const k=f.st+'|'+f.atkId;if(f.st==='grab'&&!seen[k]){seen[k]=1;used.grab++}
      if(f.st==='atk'&&f.mvn==='spec2'&&!seen[k]){seen[k]=1;used.spec2++}}}}
  Math.random=rnd;
  return used.grab>=3&&used.spec2>=5||used});

/* ---------- combate cadenciado: sequências, gancho, corpo no ar e defesa ---------- */
await page.evaluate(()=>{
  // digita uma sequência (q de CH[id].seq) depressa, um botão a cada 5 quadros, com a direção só no primeiro golpe
  H.dial=(q,pre='',fw='right',bk='left')=>{if(q.pre)PB.down(pre+(q.pre==='f'?fw:bk));[...q.keys].forEach((k,i)=>{H.tap(pre+k);H.step(i?5:2);if(!i&&q.pre)PB.up(pre+(q.pre==='f'?fw:bk));if(!i)H.step(3)})}});
await test('Sequências: cada lutador tem 6, e digitadas depressa encaixam inteiras em todo o elenco',()=>{
  const ids=Object.keys(PB.CH),bad=[];
  for(const a of ids){if(PB.CH[a].seq.length!==6)bad.push(a+' tem '+PB.CH[a].seq.length);for(const q of PB.CH[a].seq)for(const d of ids){
    const [A,D]=H.fight(a,d);H.place(400,400+A.c.w+D.c.w+25);let m=0;H.dial(q);for(let i=0;i<70;i++){H.step();m=Math.max(m,A.combo)}
    if(m<q.keys.length)bad.push(a+' '+q.name+' em '+d+': '+m+'/'+q.keys.length)}}
  return bad.length?bad.length+' '+bad.slice(0,14).join('; '):true});
await test('Sequência defendida: segurar a defesa certa segura a sequência inteira; golpe baixo passa pela defesa em pé',()=>{
  const bad=[];for(const a of Object.keys(PB.CH))for(const q of PB.CH[a].seq){
    const run=smart=>{const [A,D]=H.fight(a,'iris');H.place(400,400+A.c.w+D.c.w+25);PB.down('2g');H.step(8);let hit=false,g=0;
      const chk=()=>{const low=A.mv&&A.mv.low;if(smart){low?PB.down('2down'):PB.up('2down')}if(['hit','fall'].includes(D.st))hit=true};
      if(q.pre)PB.down(q.pre==='f'?'right':'left');for(const k of q.keys){H.tap(k);for(let i=0;i<5;i++){H.step();chk()}H.release('')}while(g++<70){H.step();chk()}H.release('2');PB.up('2g');return hit};
    if(run(true))bad.push(a+' '+q.name+' fura a defesa certa');
    if(q.st.some(s=>s.fl.includes('l'))&&!run(false))bad.push(a+' '+q.name+' baixo defendido em pé')}
  return bad.length?bad:true});
await test('Sequência certa: a direção muda a sequência, botão fora da lista não emenda e a 2P tem a fila dela',()=>{
  const r=[];let [A,B]=H.fight('iris','breu');H.place(400,545);H.tap('p');H.step(8);H.tap('K');H.step(12);r.push(A.combo,A.st==='atk'&&A.sq?A.sq.keys:'');
  [A,B]=H.fight('iris','breu');H.place(400,545);H.dial(B.c.seq[0],'2','left','right');H.step(20);r.push(B.combo,A.combo||0);return r.join()==='1,p,2,0'||r.join()==='1,,2,0'||r});
await test('Gancho: ↓ + soco forte lança o adversário alto; com ele no ar dá para bater de novo, no máximo até o limite, e ele sempre cai',()=>{
  const bad=[];for(const id of Object.keys(PB.CH)){const [A,D]=H.fight(id,'iris');H.place(400,540);PB.down('down');H.step(3);H.tap('P');H.step(2);PB.up('down');if(A.mvn!=='upper')bad.push(id+' '+A.mvn);
    let top=0,g=0;while(g++<140&&D.st!=='down'){H.step();top=Math.max(top,D.y)}if(top<130||D.st!=='down'||100-D.hp<9)bad.push([id,top,D.st,D.hp])}
  const [A,D]=H.fight('iris','breu');H.place(960,1082);let n=0,g=0;PB.startMove(A,'upper');while(g++<500&&D.st!=='down'){D.hp=100;if(['idle','walk'].includes(A.st)&&PB.hitstop===0)H.tap('p');H.step();n=Math.max(n,A.combo)}
  return !bad.length&&n>=2&&n<=PB.JUG.max+1&&D.st==='down'||{bad,n,st:D.st}});
await test('Nenhuma sequência repetida vira combo infinito, no meio ou no canto',()=>{
  const bad=[];for(const id of Object.keys(PB.CH))for(const q of PB.CH[id].seq)for(const x of [400,930]){const [A,D]=H.fight(id,'breu');H.place(x,x+A.c.w+D.c.w+25);let m=0,j=0,w=0;
    for(let i=0;i<420;i++){D.hp=100;if(A.st!=='atk'){j=0;w=0}if(w<=0&&j<q.keys.length&&(j||PB.hitstop===0)){if(!j&&q.pre)PB.down(q.pre==='f'?'right':'left');H.tap(q.keys[j++]);w=6}w--;H.step();H.release('');m=Math.max(m,A.combo)}
    if(m>12)bad.push(id+' '+q.name+': '+m)}
  return bad.length?bad:true});
await test('Golpe esmagador: gancho em contra-ataque dói mais e lança mais alto, uma vez por luta',()=>{
  const go=fresh=>{const [A,D]=fresh||H.fight('breu','iris');Object.assign(D,{hp:100,st:'idle',y:0,inv:0,jug:0,mv:null,vx:0});Object.assign(A,{st:'idle',mv:null,combo:0});PB.hitstop=0;H.place(500,640);
    PB.startMove(D,'hkick');D.t=1;PB.startMove(A,'upper');A.t=A.mv.act[0]-1;PB.stepFight();const c=PB.calls.map(c=>c.k).includes('esm');PB.calls.length=0;return [100-D.hp,c,D.vy,[A,D]]};
  const a=go(),b=go(a[3]);return a[1]&&!b[1]&&a[0]>b[0]&&a[2]>b[2]||[a.slice(0,3),b.slice(0,3)]});
await test('Defesa perfeita: apertada na hora não desgasta e abre o contra-golpe (1 bloco); apertada cedo é defesa comum',()=>{
  const go=early=>{const [A,D]=H.fight('breu','iris');H.place(500,650);if(early)PB.down('2g');H.step(12);PB.startMove(A,'spec2');A.mv={...A.mv,low:0,chip:2};A.t=A.mv.act[0]-3;PB.down('2g');H.step(3);const hp=D.hp,fb=D.fb;
    H.settle();PB.down('2up');H.tap('2P');H.step(2);const mv=D.st==='atk'?D.mvn:'';let g=0;PB.up('2g');PB.up('2up');while(g++<40)H.step();return {hp,fb:!!fb,mv,def:D.def<65,dano:100-A.hp}};
  const a=go(false),b=go(true);return a.hp===100&&a.fb&&a.mv==='rev'&&a.def&&a.dano>0&&!b.fb&&b.hp<100&&b.mv!=='rev'||{a,b}});
await test('No chão: → → rola e gasta 1 bloco, ↓ segura a queda, ↑ + soco forte levanta golpeando; sem barra não sai',()=>{
  const fall=()=>{const [A,D]=H.fight('dalia','iris');H.place(400,560);PB.startMove(A,'sweep');let g=0;while(D.st!=='down'&&g++<150)H.step();A.x=80;H.step(10);return D};
  const tt=()=>{PB.down('2left');H.step();PB.up('2left');H.step(2);PB.down('2left');H.step();PB.up('2left')};
  let D=fall();const x=D.x;tt();const roll=[D.st,D.def<60];H.step(25);const dx=Math.abs(D.x-x);
  D=fall();D.def=10;tt();const no=D.st;
  const wait=dn=>{D=fall();if(dn)PB.down('2down');let g=0;while(D.st==='down'&&g++<99)H.step();PB.up('2down');return g};const w0=wait(0),w1=wait(1);
  D=fall();while(D.st!=='rise')H.step();PB.down('2up');H.tap('2P');H.step(2);const rev=D.mvn+D.st+(D.inv>0);PB.up('2up');
  return roll[0]==='roll'&&roll[1]&&dx>80&&no==='down'&&w1-w0===20&&rev==='revatktrue'||{roll,dx,no,w0,w1,rev}});
await test('Escape: apanhando no ar, ↓ + defesa gasta os 2 blocos e ninguém acerta até ele levantar; sem os 2 blocos não sai',()=>{
  const go=def=>{const [A,D]=H.fight('iris','breu');H.place(500,650);D.def=def;PB.startMove(A,'upper');H.step(A.mv.act[0]+1);H.settle();H.step(4);PB.down('2down');PB.down('2g');H.step(2);H.release('2');PB.up('2g');return [D.inv>50,D.def<20]};
  const a=go(100),b=go(60);return a[0]&&a[1]&&!b[0]&&!b[1]||{a,b}});
await test('Pulo curto: ↑ junto com o golpe sobe menos, já sai golpeando e só se defende em pé',()=>{
  const go=cr=>{const [A,D]=H.fight('iris','breu');H.place(420,620);if(cr)PB.down('2down');PB.down('2g');PB.down('right');H.step(1);PB.down('up');H.tap('k');H.step(1);PB.up('up');let top=0,hit=false,air='';for(let i=0;i<50;i++){H.step();top=Math.max(top,A.y);if(A.st==='airatk')air=A.mvn;if(['hit','fall'].includes(D.st))hit=true}H.release('');H.release('2');PB.up('2g');return{top,hit,air}};
  const a=go(0),b=go(1);return a.top>70&&a.top<170&&a.air==='jk'&&!a.hit&&b.hit||{a,b}});
await test('Golpe fatal: com pouca vida o supergolpe sai de graça, uma vez por luta; se errar, volta depois de uma espera',()=>{
  const wait=()=>{let g=0;while(g++<420)H.step()};
  let [A,D]=H.fight('iris','breu');H.place(400,560);A.hp=50;A.meter=0;H.tap('x');H.step(2);const cedo=PB.cutinOn;A.hp=25;H.step(9);H.tap('x');H.step(2);const sai=PB.cutinOn;wait();const d1=100-D.hp;H.tap('x');H.step(2);const dn=PB.cutinOn;
  [A,D]=H.fight('iris','breu');H.place(100,1080);A.hp=25;H.tap('x');for(let i=0;i<140;i++)H.step();const errou=D.hp===100&&!A.fatalUsed&&!PB.canFatal(A);wait();return !cedo&&sai&&d1>=20&&!dn&&errou&&PB.canFatal(A)||{cedo,sai,d1,dn,errou,fim:PB.canFatal(A)}});
await test('CPU usa sequências, gancho, golpes no ar, contra-golpe, rolamento e escape',()=>{
  const rnd=Math.random;let seed=4242;PB.tick=0;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;const u={seq:0,upper:0,ar:0,rev:0,roll:0,esc:0};
  for(const [a,b] of [['iris','breu'],['dalia','faisca'],['umbra','pulso'],['garanca','lastro'],['brasa','matinta'],['elastica','iris']]){PB.match(a,b,'1p');PB.P1.cpu=true;let g=0;const pr=[{},{}];
    while(PB.scene==='fight'&&g++<9000){PB.update();[PB.P1,PB.P2].forEach((f,i)=>{const q=pr[i];if(f.atkId!==q.id){if(f.sq&&f.sq.keys.length>1)u.seq++;if(f.mvn==='upper')u.upper++;if(f.mvn==='rev')u.rev++}if(f.st==='roll'&&q.st!=='roll')u.roll++;if((f.jug||0)>1&&f.jug!==q.jug)u.ar++;pr[i]={id:f.atkId,st:f.st,jug:f.jug}});u.esc+=PB.calls.filter(c=>c.k==='esc'&&c.t===1).length}}
  Math.random=rnd;return u.seq>20&&u.upper>2&&u.ar>3&&u.rev>0&&u.roll>0&&u.esc>0||u});

/* ---------- regras no estilo do Mortal Kombat 11 ---------- */
await test('Regras MK: a barra de ataque começa cheia, enche com o tempo e não com golpes',()=>{const [A,D]=H.fight('umbra','elastica');PB.startRound();const ini=PB.P1.meter;PB.match('umbra','elastica','2p');H.place(400,520);const P=PB.P1;P.meter=0;PB.startMove(P,'strong');H.step(40);const t=P.meter;return ini===100&&t>1&&t<5&&PB.P2.hp<100||{ini,t}});
await test('Regras MK: andar para trás não defende, o botão defende, com os 11',()=>{
  const go=(d,key)=>{const [A,D]=H.fight(d==='iris'?'breu':'iris',d);H.place(400,530);PB.down(key);H.step(2);PB.startMove(A,'strong');let b=false;for(let i=0;i<30;i++){H.step();if(D.st==='bstun')b=true}PB.up(key);return b};
  const r=Object.keys(PB.CH).filter(d=>go(d,'2right')||!go(d,'2g'));return !r.length||r});
await test('Regras MK: soco fraco e chute forte passam por cima de quem se abaixa; soco forte e cutucada pegam',()=>{
  const r={};for(const a of Object.keys(PB.CH))for(const d of Object.keys(PB.CH)){const go=(mv,cr)=>{const [A,D]=H.fight(a,d);H.place(400,400+A.c.w+D.c.w+20);if(cr)PB.down('2down');H.step(8);PB.startMove(A,mv);H.step(45);PB.up('2down');return D.hp<100};
    const q=['jab','hkick','strong','ckick','sweep'].map(m=>+go(m,true)).join('')+go('jab',false)+go('hkick',false);if(q!=='00111truetrue')r[a+' em '+d]=q}
  return !Object.keys(r).length||r});
await test('Regras MK: soco + chute agarra; com → arremessa para a frente, sem direção para trás; quem se abaixa escapa, quem defende agachado não',()=>{
  const go=(fw,hold)=>{const [A,D]=H.fight('umbra','elastica');H.place(500,500+A.c.w+D.c.w+10);for(const k of hold)PB.down('2'+k);H.step(4);if(fw)PB.down('right');H.tap('p');H.step(1);H.tap('k');H.step(6);const h=D.st==='held';PB.up('right');for(const k of hold)PB.up('2'+k);H.step(60);return [h,100-D.hp>=12,Math.sign(D.x-A.x)].join()};
  const r=[go(1,[]),go(0,[]),go(0,['down']).split(',').slice(0,2).join(),go(0,['down','g']).split(',')[0]];return r.join('|')==='true,true,1|true,true,-1|false,false|true'||r});
await test('Regras MK: o agarrão solta com o botão do lado certo, e só o primeiro botão vale',()=>{
  const go=(fw,...ks)=>{const [A,D]=H.fight('umbra','elastica');H.place(500,500+A.c.w+D.c.w+10);if(fw)PB.down('right');H.tap('p');H.step(1);H.tap('k');H.step(6);PB.up('right');if(D.st!=='held')return 'x';for(const k of ks){H.tap('2'+k);H.step(2)}H.step(60);return D.hp===100};
  const r=[go(1,'P'),go(1,'K'),go(1,'p'),go(0,'p'),go(0,'k'),go(0,'P'),go(1,'p','P')];return r.join()==='true,true,false,true,true,false,false'||r});
await test('Regras MK: turbinar durante o especial gasta 1 bloco; barra cheia não solta supergolpe',()=>{
  const r={};for(const id of Object.keys(PB.CH)){const go=(two)=>{const [A,D]=H.fight(id,'iris');H.place(400,570);A.meter=100;if(two)PB.down('down');H.step(2);H.tap('s');H.step(1);const n=!A.mv.ex;H.tap('x');H.step(1);PB.up('down');return n&&!!A.mv.ex&&A.mvn===(two?'spec2':'spec')&&A.meter<52&&A.meter>=50};
    const [A]=H.fight(id,'iris');H.place(200,900);A.meter=100;H.tap('x');H.step(2);const q=[go(0),go(1),!PB.cutinOn];if(q.includes(false))r[id]=q}return !Object.keys(r).length||r});
await test('Regras MK: golpe esmagador da rasteira em quem defende em pé e do terceiro agarrão',()=>{
  const [A,D]=H.fight('elastica','iris');H.place(400,530);PB.down('2g');H.step(3);PB.startMove(A,'sweep');H.step(30);PB.up('2g');const a=!!A.esmUsed.r;
  const [B,E]=H.fight('umbra','iris');const n=[];for(let i=0;i<3;i++){E.hp=100;E.st='idle';E.y=0;E.inv=0;E.noGrab=0;B.st='idle';H.place(500,500+B.c.w+E.c.w+10);H.tap('p');H.step(1);H.tap('k');let g=0;while(g++<50)H.step();n.push(!!B.esmUsed.a);H.step(120)}
  return a&&n.join()==='false,false,true'||{a,n,grab:B.grabN}});
await test('FINALIZE!: no round decisivo a adversária fica de pé; ↓ ↓ + botão finaliza, golpe comum derruba e sem nada ela cai',()=>{
  const go=(mode,id='umbra')=>{const [A,D]=H.fight(id,'iris');A.wins=1;H.place(400,530);D.hp=2;PB.startMove(A,'strong');let g=0;while(PB.phase==='fight'&&g++<60)H.step();const fz=PB.phase;g=0;while(D.st!=='dizzy'&&g++<200)H.step();H.step(110);const st=D.st;
    if(mode==='fin'){for(let i=0;i<2;i++){PB.down('down');H.step(3);if(!i){PB.up('down');H.step(3)}}H.tap('x');H.step(1);PB.up('down')}if(mode==='soco'){H.place(400,530);H.tap('P')}
    g=0;while(PB.phase==='finish'&&g++<900)H.step();const m=PB.msg;g=0;while(PB.scene==='fight'&&g++<900)PB.update();return [fz,st,m,PB.scene].join()};
  const r=[go('fin'),go('fin','breu'),go('soco'),go('')];
  const f='finish,dizzy,';return r.join('|')===[f+'FINALIZAÇÃO!,result',f+'FINALIZAÇÃO!,result',f+'K.O.!,result',f+'K.O.!,result'].join('|')||r});
await test('Regras MK: CPU contra CPU usa agarrão, rasteira, turbinado e abaixa de golpe alto, e a luta sempre termina',()=>{
  const rnd=Math.random;let seed=31;PB.tick=0;Math.random=()=>(seed=(seed*1103515245+12345)%2147483648)/2147483648;const u={grab:0,sweep:0,ex:0,duck:0,fin:0,preso:0};
  for(let r=0;r<8;r++){PB.match(['iris','breu','dalia','faisca'][r%4],['lastro','umbra','elastica','matinta'][(r>>1)%4],'1p');PB.P1.cpu=true;let g=0;const id={};while(PB.scene==='fight'&&g++<40000){PB.update();for(const f of [PB.P1,PB.P2]){if(f.ai.duck&&f.st==='crouch')u.duck++;if(id[f.id]!==f.atkId){id[f.id]=f.atkId;if(f.st==='grab')u.grab++;if(f.mvn==='sweep')u.sweep++}if(f.mv&&f.mv.ex&&!f.mv.sup)u.ex++;if(f.finOn)u.fin++}}if(PB.scene==='fight')u.preso++}
  Math.random=rnd;return u.grab>2&&u.sweep>2&&u.ex>5&&u.duck>2&&u.fin>0&&!u.preso||u});
await test('Misericórdia: só no terceiro round e uma vez por luta; ↓ ↓ + defesa devolve um pouco de vida e a luta continua',()=>{
  const cmd=()=>{for(let i=0;i<2;i++){PB.down('down');H.step(3);if(!i){PB.up('down');H.step(3)}}PB.down('g');H.step(2);PB.up('g');PB.up('down')};
  const fin=(A,D)=>{A.st='idle';H.place(400,530);D.hp=2;PB.startMove(A,'strong');let g=0;while(PB.phase==='fight'&&g++<60)H.step();g=0;while(D.st!=='dizzy'&&g++<200)H.step();H.step(100)};
  const go=w2=>{const [A,D]=H.fight('lastro','dalia');A.wins=1;D.wins=w2;fin(A,D);cmd();return [A,D,PB.phase,D.hp]};
  const a=go(0),b=go(1),[A,D]=b;H.step(20);const anda=PB.phase==='fight'&&D.st==='idle';H.step(60);fin(A,D);cmd();const dn=PB.phase;
  return a[2]==='finish'&&b[2]==='fight'&&b[3]===PB.MERCY.hp&&anda&&dn==='finish'||{a:a.slice(2),b:b.slice(2),anda,dn}});
await test('Contra-golpe de longe: ↑ + chute forte ao levantar avança, alcança quem está longe do soco e gasta 1 bloco de cada barra',()=>{
  const go=(id,k)=>{const [A,D]=H.fight(id,id==='iris'?'breu':'iris');H.place(400,700);A.st='rise';A.t=4;H.step(1);PB.down('up');H.tap(k);H.step(2);PB.up('up');const mv=A.mvn,m=A.meter,df=A.def;H.step(50);return {mv,hit:D.hp<100,pago:m<52&&df<52}};
  const r={};for(const id of Object.keys(PB.CH)){const a=go(id,'K'),b=go(id,'P');if(a.mv!=='rev2'||!a.hit||!a.pago||b.mv!=='rev'||b.hit)r[id]=[a,b]}return !Object.keys(r).length||r});
await test('Enquadramento: perto a câmera chega mais, longe mostra a arena toda, e nunca sai dela',()=>{
  const go=(x1,x2)=>{const [A,B]=H.fight('iris','breu');H.place(x1,x2);let out=0;for(let i=0;i<120;i++){H.step();const c=PB.cam,x0=c.x-576/c.z,y0=c.y-324/c.z;if(x0<-.01||y0<-.01||x0+1152/c.z>1152.01||y0+648/c.z>648.01)out++}return [PB.cam.z,out]};
  const a=go(500,640),b=go(930,1075),c=go(150,1000);return a[0]>1.1&&b[0]>1.1&&c[0]===1&&!(a[1]+b[1]+c[1])||{a,b,c}});

console.log(out.join('\n'));
console.log(`\n${pass} passaram, ${fail} falharam`+(pageErrors.length?`\nerros na página: ${pageErrors.join(' | ')}`:''));
await browser.close();process.exit(fail||pageErrors.length?1:0);
