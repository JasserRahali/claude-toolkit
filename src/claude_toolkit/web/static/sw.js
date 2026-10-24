/* Toolkit — service worker : pages en réseau d'abord (copie hors ligne), statiques versionnés en cache. */
const VERSION = 'tk-v9';
const STATIQUES = VERSION + '-statiques';
const PAGES = VERSION + '-pages';
const MAX_PAGES = 40;
const PRECACHE = ['/static/toolkit.css?v=9', '/static/toolkit.js?v=9', '/static/icon.svg', '/static/icon-192.png', '/hors-ligne'];

self.addEventListener('install', (e) => {
  e.waitUntil(caches.open(STATIQUES).then((c) => c.addAll(PRECACHE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((cles) => Promise.all(cles.filter((k) => !k.startsWith(VERSION)).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

async function rognerPages() {
  const c = await caches.open(PAGES);
  const cles = await c.keys();
  for (let i = 0; i < cles.length - MAX_PAGES; i++) await c.delete(cles[i]);
}

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== self.location.origin) return;

  if (url.pathname.startsWith('/static/')) {
    e.respondWith(
      caches.match(req).then((trouve) => trouve || fetch(req).then((rep) => {
        if (rep.ok) { const copie = rep.clone(); caches.open(STATIQUES).then((c) => c.put(req, copie)); }
        return rep;
      }))
    );
    return;
  }

  if (req.mode === 'navigate') {
    e.respondWith(
      fetch(req).then((rep) => {
        if (rep.ok && !url.searchParams.has('annule')) {
          const copie = rep.clone();
          caches.open(PAGES).then((c) => c.put(req, copie)).then(rognerPages);
        }
        return rep;
      }).catch(() => caches.match(req).then((trouve) => trouve || caches.match('/hors-ligne')))
    );
  }
});
