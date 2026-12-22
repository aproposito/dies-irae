const APP = 'dies-irae-app-2', AUDIO = 'dies-irae-audio-2';
const BASE = ['./', 'index.html', 'estilo.css', 'app.js', 'datos.js', 'tiempos.js', 'manifest.webmanifest', 'icons/icon-192.png', 'icons/icon-512.png'];
self.addEventListener('install', e => e.waitUntil(caches.open(APP).then(c => c.addAll(BASE.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting())));
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(l => Promise.all(l.filter(k => (k.startsWith('dies-irae-app') && k !== APP) || k === 'dies-irae-audio').map(k => caches.delete(k)))).then(() => self.clients.claim())));
// Safari pide el audio por tramos: hay que contestar 206 desde la copia guardada.
async function tramo(req, res) {
  const r = /bytes=(\d+)-(\d*)/.exec(req.headers.get('range') || '');
  if (!r) return res;
  const b = await res.arrayBuffer(), i = +r[1], f = r[2] ? Math.min(+r[2], b.byteLength - 1) : b.byteLength - 1;
  if (i >= b.byteLength) return new Response(null, { status: 416, headers: { 'Content-Range': `bytes */${b.byteLength}` } });
  return new Response(b.slice(i, f + 1), { status: 206, headers: { 'Content-Type': 'audio/mpeg', 'Accept-Ranges': 'bytes', 'Content-Range': `bytes ${i}-${f}/${b.byteLength}`, 'Content-Length': f - i + 1 } });
}
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  if (u.pathname.endsWith('.mp3')) {
    e.respondWith(caches.open(AUDIO).then(c => c.match(u.href)).then(r => r ? tramo(e.request, r) : fetch(e.request)));
  } else {
    e.respondWith(fetch(e.request).then(r => { if (r.ok) { const k = r.clone(); caches.open(APP).then(c => c.put(e.request, k)); } return r; }).catch(() => caches.match(e.request, { ignoreSearch: true })));
  }
});
