// Offline cache for WI Lakes 3D. Bump VERSION when files change.
const VERSION = 'wi-lakes-v4';
const CORE = [
  './', 'index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-512.png',
  'lakes.json', 'fish.json',
  'mohawksin.json', 'mohawksin.png', 'mohawksin_c.png',
  'spirit.json', 'spirit.png', 'spirit_c.png',
  'nokomis.json', 'nokomis.png', 'nokomis_c.png', 'nokomis_u.png'
];

self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION).then(c => c.addAll(CORE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const url = new URL(e.request.url);
  if (url.origin !== location.origin) return;            // weather API etc. go straight to network
  e.respondWith(
    caches.match(e.request, { ignoreSearch: true }).then(hit => {
      const net = fetch(e.request).then(res => {
        if (res.ok) caches.open(VERSION).then(c => c.put(e.request, res.clone()));
        return res;
      }).catch(() => hit);
      return hit || net;                                  // cache first, refresh in background
    })
  );
});
