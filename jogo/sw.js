/* Service worker do Pulso Bravio: guarda o jogo no aparelho para abrir sem internet.
   - Na instalação, guarda o que o título e os menus usam.
   - Folhas dos lutadores e arenas são guardadas na primeira vez em que são baixadas
     (instalado como app, o jogo baixa o elenco inteiro em segundo plano).
   - Página: rede primeiro (pega atualização), cache se estiver offline.
   - As artes, o sprites.json e o graficos.js têm a versão no endereço (?v=), igual à do index.html: arte de uma
     versão nunca serve para outra.
   Ao publicar, codigo/empacotar.sh troca VERSAO, o que também limpa o cache antigo. */
const VERSAO = 'pulso-bravio-v1';
const IDS = ['iris', 'breu', 'dalia', 'faisca', 'brasa', 'garanca', 'lastro', 'pulso', 'elastica', 'matinta', 'umbra'];
const FIXOS = ['index.html', 'manifest.webmanifest',
  'assets/fontes/bungee.woff2', 'assets/fontes/press-start-2p.woff2', 'assets/icones/icone-192.png'];
const BASE = ['graficos.js', 'modelos3d.js', 'assets/sprites.json',
  'assets/title_a.jpg', 'assets/title_b.jpg', 'assets/selecao_fundo.jpg', 'assets/rostos.webp',
  ...IDS.map(i => `assets/${i}_parado.webp`),
  ...IDS.map(i => `assets/${i}_grande.webp`)];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSAO).then(c => c.addAll([
    ...FIXOS.map(f => new Request(f, {cache: 'no-cache'})), ...BASE.map(f => `${f}?v=${VERSAO}`)])).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('pulso-bravio-') && k !== VERSAO).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  const pagina = req.mode === 'navigate' || url.pathname.endsWith('.html');
  e.respondWith(caches.open(VERSAO).then(async c => {
    const key = pagina ? url.origin + url.pathname.replace(/\/$/, '/index.html') : req.url;
    const hit = await c.match(key);
    const net = () => fetch(req, pagina ? {cache: 'no-cache'} : {}).then(r => { if (r.ok) c.put(key, r.clone()); return r; });
    if (pagina) return net().catch(() => hit || Response.error());
    return hit || net();
  }));
});
