// LingMate service worker — roadmap C.8 (d) part 2: offline app shell.
// Served from /sw.js (scope "/"). Only the page itself and its static files are cached:
// the shell holds no personal data (user data comes from /api/* after login), and /api/*
// always goes to the network, so progress, SRS and chat are never stale or shown offline.
// Strategy for the shell: stale-while-revalidate — the cached page opens at once, even
// while the free Render instance wakes up (cold start), and a fresh copy is fetched in the
// background; when it differs (new deploy), open pages get a 'shell-updated' message.
const CACHE = 'lingmate-shell-v2';
const SHELL = [
  '/',
  '/static/manifest.webmanifest',
  '/static/icons/yuji-180.png',
  '/static/icons/yuji-192.png',
  '/static/icons/yuji-512.png',
  '/static/yuji-lingmate.png',
  '/static/yuji/greeting.svg',
  '/static/yuji/thinking.svg',
  '/static/yuji/celebrating.svg',
  '/static/yuji/encouraging.svg',
];

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.startsWith('lingmate-') && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

function isShell(url, request) {
  if (url.origin !== self.location.origin) return false;
  if (url.pathname.startsWith('/api/') || url.pathname === '/healthz' || url.pathname === '/sw.js') return false;
  return SHELL.includes(url.pathname);  // '/' covers navigations to the app; /docs etc. stay online-only
}

function versionOf(response) {
  return response ? (response.headers.get('etag') || response.headers.get('last-modified') || '') : '';
}

async function notifyUpdated() {
  const pages = await self.clients.matchAll({ type: 'window' });
  pages.forEach((p) => p.postMessage({ type: 'shell-updated' }));
}

async function staleWhileRevalidate(event, key) {
  const cache = await caches.open(CACHE);
  const cached = await cache.match(key);
  const fresh = fetch(event.request).then(async (response) => {
    if (response && response.ok && response.type === 'basic') {
      const changed = cached && versionOf(cached) !== versionOf(response);
      await cache.put(key, response.clone());
      if (changed && key === '/') await notifyUpdated();
    }
    return response;
  });
  if (cached) {
    event.waitUntil(fresh.catch(() => {}));  // offline or waking up: the cached copy is enough
    return cached;
  }
  return fresh;
}

self.addEventListener('fetch', (event) => {
  const request = event.request;
  if (request.method !== 'GET') return;
  const url = new URL(request.url);
  if (!isShell(url, request)) return;  // network as usual (API, other sites)
  event.respondWith(staleWhileRevalidate(event, url.pathname));
});
