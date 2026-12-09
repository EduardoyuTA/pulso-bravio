// Equilíbrio do Pulso Bravio: CPU contra CPU em todos os pares de lutadores, dos dois lados.
// Uso (na raiz do repositório):  node testes/equilibrio.mjs [lutas por lado, padrão 100]
// Mostra a porcentagem de vitórias de cada lutador e o placar de cada par. O resultado mede o lutador
// junto com o estilo da CPU (tabela STYLE no index.html), na dificuldade NORMAL.
import {createRequire} from 'node:module';
const {chromium}=createRequire(import.meta.url)('playwright');
import fs from 'node:fs';import path from 'node:path';import {fileURLToPath} from 'node:url';

const ROOT=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../jogo');
const N=+process.argv[2]||100;
const TYPES={'.html':'text/html','.json':'application/json','.webp':'image/webp','.png':'image/png','.jpg':'image/jpeg'};
const browser=await chromium.launch();const page=await browser.newPage();
await page.route('http://pulso.teste/**',r=>{const f=path.join(ROOT,decodeURIComponent(new URL(r.request().url()).pathname));
  if(!fs.existsSync(f))return r.fulfill({status:404,body:''});
  r.fulfill({status:200,body:fs.readFileSync(f),contentType:TYPES[path.extname(f)]||'application/octet-stream'})});
await page.goto('http://pulso.teste/index.html?teste');
await page.waitForFunction(()=>window.PB&&PB.scene==='title',null,{timeout:30000});
const res=await page.evaluate(N=>{PB.manual(true);const ids=Object.keys(PB.CH),tot={},pair={};
  for(const id of ids)tot[id]=[0,0];
  for(const a of ids)for(const b of ids){if(a===b)continue;
    for(let r=0;r<N;r++){PB.match(a,b,'1p');PB.P1.cpu=true;let g=0;while(PB.scene!=='result'&&g++<60*60*8)PB.update();
      const w=PB.P1.wins>PB.P2.wins?a:b,l=w===a?b:a;tot[w][0]++;tot[w][1]++;tot[l][1]++;
      const k=[a,b].sort().join(' x ');pair[k]=pair[k]||{};pair[k][w]=(pair[k][w]||0)+1}}
  return {tot,pair,n:ids.length}},N);
console.log('Vitórias ('+N*2*(res.n-1)+' lutas por lutador):');
for(const [id,[w,n]] of Object.entries(res.tot))console.log('  '+id.padEnd(7)+String(Math.round(100*w/n)).padStart(3)+'%');
console.log('\nPares:');for(const [k,v] of Object.entries(res.pair))console.log('  '+k.padEnd(16)+Object.entries(v).map(([id,w])=>id+' '+w).join('  '));
await browser.close();
