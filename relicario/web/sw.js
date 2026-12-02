// App do celular: guarda só a "casca" (HTML, CSS, JS, ícones) para abrir rápido.
// Fotos e dados vêm sempre do computador; nada pessoal fica em cache aqui.
const SHELL = 'relicario-v4';
const FILES = ['/app.css', '/app.js', '/show.js', '/i18n.js', '/i18n-en.js', '/i18n-es.js', '/logo.svg', '/icon-192.png', '/manifest.webmanifest'];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(SHELL).then(c => c.addAll(FILES)).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k !== SHELL).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (e.request.method !== 'GET' || url.origin !== location.origin || !FILES.includes(url.pathname)) return;
  // rede primeiro (sempre a versão nova); sem rede, a cópia guardada
  e.respondWith(fetch(e.request).then(r => {
    const copy = r.clone();
    caches.open(SHELL).then(c => c.put(e.request, copy));
    return r;
  }).catch(() => caches.match(e.request)));
});
