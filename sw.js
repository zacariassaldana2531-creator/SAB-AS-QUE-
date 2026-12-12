/* Lumbrario — service worker: lectura sin conexión.
 * - Al instalar guarda la app básica, el índice del catálogo y el texto completo de cada categoría (data/).
 * - Archivos propios (JS, CSS, banderas, iconos, datos bajo demanda): se sirven de la copia guardada
 *   y se actualizan en segundo plano, así que los cambios publicados llegan en la siguiente visita.
 * - Páginas HTML: primero la red; sin conexión, la copia guardada o la app.
 * - No guarda: el panel editorial, peticiones a Wikipedia/Wiktionary ni imágenes de Wikimedia
 *   (las imágenes de otro dominio ocupan mucho espacio en la caché del navegador).
 * Para forzar que todos los usuarios descarguen de nuevo la app básica, sube VERSION.
 */
const VERSION = 'lumbrario-v3';
const CORE = ['/', '/index.html', '/styles.css', '/app.js', '/data/index.js', '/anatomy.js', '/reco.js', '/sync.js', '/dict.js', '/manifest.webmanifest', '/icons/icon-192.png', '/icons/icon-512.png', '/og-default.png'];

self.addEventListener('install', e => {
  /* App básica + texto completo de todas las categorías y la búsqueda (lista en data/files.json) */
  e.waitUntil(caches.open(VERSION).then(async c => {
    await c.addAll(CORE);
    try { const f = await (await fetch('/data/files.json', { cache: 'no-store' })).json(); await c.addAll(f.files); } catch (_) { /* se guardarán al abrirlos */ }
  }).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== VERSION).map(k => caches.delete(k)))).then(() => self.clients.claim()));
});

const skip = url => url.origin !== self.location.origin || /^\/(admin\.html|_vercel\/)/.test(url.pathname);

self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (skip(url)) return;

  if (req.mode === 'navigate') {
    e.respondWith((async () => {
      const c = await caches.open(VERSION);
      try {
        const res = await fetch(req);
        if (res.ok) c.put(req, res.clone());
        return res;
      } catch (_) {
        const saved = await c.match(req, { ignoreSearch: true });
        if (saved) return saved;
        /* Página estática no guardada (p. ej. /articulo/ID/): se abre la misma pieza dentro de la app */
        const m = url.pathname.match(/^\/(articulo|dato|pais|anatomia|gobernantes)\/(.+?)\/?$/);
        if (m && url.pathname !== '/') return Response.redirect('/#/' + m[1] + '/' + m[2], 302);
        return (await c.match('/index.html')) || Response.error();
      }
    })());
    return;
  }

  e.respondWith((async () => {
    const c = await caches.open(VERSION);
    /* data/c/*.js y data/search.js llevan ?v=<versión>: hay que respetar la versión exacta */
    const exact = url.pathname.startsWith('/data/') && url.search;
    const hit = await c.match(req, { ignoreSearch: !exact });
    const net = fetch(req).then(res => { if (res.ok && res.type === 'basic') c.put(req, res.clone()); return res; });
    if (hit) { e.waitUntil(net.catch(() => {})); return hit; }
    return net;
  })());
});
