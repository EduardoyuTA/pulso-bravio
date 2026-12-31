/* Service worker do Pulso Bravio: guarda o jogo no aparelho para abrir sem internet.
   - Na instalação, guarda o que o título e os menus usam.
   - Folhas dos lutadores e arenas são guardadas na primeira vez em que são baixadas
     (instalado como app, o jogo baixa o elenco inteiro em segundo plano).
   - Página, graficos.js e sprites.json: rede primeiro (pega atualização), cache se estiver offline.
   Ao publicar uma versão nova, troque VERSAO para limpar o cache antigo. */
const VERSAO = 'pulso-bravio-v1';
const IDS = ['iris', 'breu', 'dalia', 'faisca', 'brasa', 'garanca', 'lastro', 'pulso', 'elastica', 'matinta', 'umbra'];
const BASE = ['index.html', 'graficos.js', 'manifest.webmanifest', 'assets/sprites.json',
  'assets/title_a.jpg', 'assets/title_b.jpg', 'assets/selecao_fundo.jpg', 'assets/rostos.webp',
  'assets/fontes/bungee.woff2', 'assets/fontes/press-start-2p.woff2',
  'assets/icones/icone-192.png',
  ...IDS.map(i => `assets/${i}_parado.webp`),
  ...IDS.map(i => `assets/${i}_grande.webp`)];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSAO).then(c => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k.startsWith('pulso-bravio-') && k !== VERSAO).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (req.method !== 'GET' || url.origin !== location.origin) return;
  const fresh = req.mode === 'navigate' || url.pathname.endsWith('.html') || url.pathname.endsWith('graficos.js') || url.pathname.endsWith('sprites.json');
  e.respondWith(caches.open(VERSAO).then(async c => {
    const key = url.pathname.endsWith('/') ? req.url + 'index.html' : req.url;
    const hit = await c.match(key, {ignoreSearch: true}) || await c.match(req, {ignoreSearch: true});
    const net = () => fetch(req).then(r => { if (r.ok) c.put(key, r.clone()); return r; });
    if (fresh) return net().catch(() => hit || Response.error());
    return hit || net();
  }));
});
