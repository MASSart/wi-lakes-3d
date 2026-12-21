// Offline cache for WISice. Bump VERSION when files change.
const VERSION = 'wi-lakes-v40';
const CORE = [
  './', 'index.html', 'manifest.webmanifest', 'icon-180.png', 'icon-192.png', 'icon-512.png', 'icon-maskable-512.png',
  'lakes.json', 'fish.json', 'landmarks.json', 'lakestats.json', 'regs.json', 'stocking.json', 'gauges.json', 'levels.json',
  'mohawksin.json', 'mohawksin.png', 'mohawksin_c.png',
  'spirit.json', 'spirit.png', 'spirit_c.png',
  'nokomis.json', 'nokomis.png', 'nokomis_c.png', 'nokomis_u.png',
  'bridge.json', 'bridge.png', 'bridge_c.png', 'halfmoon.json', 'halfmoon.png', 'halfmoon_c.png', 'crystal.json', 'crystal.png', 'crystal_c.png', 'clara.json', 'clara.png', 'clara_c.png',
  'deer.json', 'deer.png', 'deer_c.png', 'manson.json', 'manson.png', 'manson_c.png',
  'crescent.json', 'crescent.png', 'crescent_c.png', 'squash.json', 'squash.png', 'squash_c.png', 'sevenisland.json', 'sevenisland.png', 'sevenisland_c.png', 'bearskin.json', 'bearskin.png', 'bearskin_c.png', 'littlebearskin.json', 'littlebearskin.png', 'littlebearskin_c.png', 'pesobic.json', 'pesobic.png', 'pesobic_c.png', 'mcnaughton.json', 'mcnaughton.png', 'mcnaughton_c.png', 'virgin.json', 'virgin.png', 'virgin_c.png', 'pine.json', 'pine.png', 'pine_c.png', 'wood.json', 'wood.png', 'wood_c.png',
  'jerseycity.json', 'jerseycity.png', 'jerseycity_c.png', 'rice.json', 'rice.png', 'rice_c.png',
  'muskellunge.json', 'muskellunge.png', 'muskellunge_c.png', 'silver.json', 'silver.png', 'silver_c.png', 'clear.json', 'clear.png', 'clear_c.png',
  'willow.json', 'willow.png', 'willow_c.png',
  'easthorsehead.json', 'easthorsehead.png', 'easthorsehead_c.png', 'westhorsehead.json', 'westhorsehead.png', 'westhorsehead_c.png', 'washburn.json', 'washburn.png', 'washburn_c.png',
  'minocqua.json', 'minocqua.png', 'minocqua_c.png', 'midlake.json', 'midlake.png', 'midlake_c.png', 'bigarborvitae.json', 'bigarborvitae.png', 'bigarborvitae_c.png', 'booth.json', 'booth.png', 'booth_c.png', 'madeline.json', 'madeline.png', 'madeline_c.png',
  'kawaguesaga.json', 'kawaguesaga.png', 'kawaguesaga_c.png', 'littletomahawk.json', 'littletomahawk.png', 'littletomahawk_c.png', 'bluelake.json', 'bluelake.png', 'bluelake_c.png', 'gunlock.json', 'gunlock.png', 'gunlock_c.png', 'littlearborvitae.json', 'littlearborvitae.png', 'littlearborvitae_c.png',
  'alice.json', 'alice.png', 'alice_c.png', 'alice_u.png',
  'prairie.json', 'prairie.png', 'prairie_c.png', 'prairie_u.png',
  'mercer.json', 'mercer.png', 'mercer_c.png', 'julia.json', 'julia.png', 'julia_c.png'
];

// Download every file fresh (bypassing the browser's HTTP cache), so a new version never
// gets filled with stale copies of the old files.
self.addEventListener('install', e => {
  e.waitUntil(caches.open(VERSION)
    .then(c => Promise.all(CORE.map(u => fetch(u, { cache: 'reload' }).then(r => { if (r.ok) return c.put(u, r); }).catch(() => {}))))
    .then(() => self.skipWaiting()));
});

self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(keys => Promise.all(keys.filter(k => k !== VERSION).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener('fetch', e => {
  const req = e.request, url = new URL(req.url);
  if (url.origin !== location.origin) return;            // weather API etc. go straight to network
  const isApp = req.mode === 'navigate' || /\.(html|json|js|webmanifest|png)$/.test(url.pathname) || url.pathname.endsWith('/');
  if (isApp) {
    // Network first for the app itself and its data: updates arrive as soon as there's signal,
    // and the saved copy is used on the ice. Gives up after 4 s so a weak signal doesn't stall.
    e.respondWith((async () => {
      const cache = await caches.open(VERSION);
      try {
        const res = await Promise.race([fetch(req, { cache: 'no-cache' }), new Promise((_, rej) => setTimeout(rej, 4000))]);
        if (res.ok) cache.put(req, res.clone());
        return res;
      } catch (err) {
        return (await caches.match(req, { ignoreSearch: true })) || (await caches.match('index.html')) || Response.error();
      }
    })());
    return;
  }
  // Images: cache first, refresh in the background
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(hit => {
    const net = fetch(req).then(res => {
      if (res.ok) caches.open(VERSION).then(c => c.put(req, res.clone()));
      return res;
    }).catch(() => hit);
    return hit || net;
  }));
});
