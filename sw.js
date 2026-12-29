/* Ovryk — service worker: cache-first for the app shell so it loads with no
   network after the first visit. Bump CACHE_VERSION whenever a static asset
   listed in PRECACHE_URLS changes shape; the old cache is dropped on activate. */
var CACHE_VERSION = 'v234';
var CACHE_NAME = 'ovryk-static-' + CACHE_VERSION;

var PRECACHE_URLS = [
  './',
  './index.html',
  './manifest.json',
  './icon-192.png',
  './icon-512.png',
  './favicon.png',
  './apple-touch-icon.png',
  './data/wod-bibliotheque.js',
  './data/wod-chrono.js',
  './assets/fonts/inter-var.woff2',
  './assets/fonts/space-grotesk-var.woff2',
  './assets/fonts/barlow-400.woff2',
  './assets/fonts/barlow-500.woff2',
  './assets/fonts/barlow-600.woff2',
  './assets/fonts/barlow-700.woff2',
  './assets/fonts/barlow-800.woff2',
  './assets/fonts/barlow-condensed-600.woff2',
  './assets/fonts/barlow-condensed-700.woff2'
];

self.addEventListener('install', function (event) {
  event.waitUntil(
    caches.open(CACHE_NAME)
      /* v164 : cache 'reload' contourne le cache HTTP du navigateur
         (GitHub Pages : max-age=600), sinon un index.html encore frais dans
         ce cache pouvait être copié dans la nouvelle version du cache et
         l'ancienne app continuait de s'ouvrir. */
      .then(function (cache) {
        return cache.addAll(PRECACHE_URLS.map(function (url) { return new Request(url, { cache: 'reload' }); }));
      })
      .then(function () { return self.skipWaiting(); })
  );
});

self.addEventListener('activate', function (event) {
  event.waitUntil(
    caches.keys()
      .then(function (keys) {
        return Promise.all(
          keys
            .filter(function (key) { return key.indexOf('ovryk-static-') === 0 && key !== CACHE_NAME; })
            .map(function (key) { return caches.delete(key); })
        );
      })
      .then(function () { return self.clients.claim(); })
  );
});

/* push, lot 2 : notification de fin de repos envoyée par le serveur. Toujours
   visible (Safari retire l'autorisation si un push n'affiche rien), contenu
   fixe (le serveur n'envoie aucune donnée), même tag que la notification
   locale de l'app : l'une remplace l'autre, pas de doublon. */
self.addEventListener('push', function (event) {
  event.waitUntil(
    self.registration.showNotification('Repos terminé', {
      body: 'C’est reparti pour la série suivante.',
      tag: 'ovryk-rest-timer',
      icon: 'icon-192.png',
      badge: 'icon-192.png',
      vibrate: [200, 100, 200]
    })
  );
});

self.addEventListener('notificationclick', function (event) {
  event.notification.close();
  event.waitUntil(
    self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(function (clientsArr) {
      for (var i = 0; i < clientsArr.length; i++) {
        if ('focus' in clientsArr[i]) return clientsArr[i].focus();
      }
      if (self.clients.openWindow) return self.clients.openWindow('./');
    })
  );
});

self.addEventListener('fetch', function (event) {
  var request = event.request;
  /* lot 16 : les appels à Supabase (connexion, jetons, données) partent
     toujours directement au réseau, jamais mis en cache, quelle que soit la
     méthode. Les autres domaines (polices Google) restent mis en cache. */
  var host = '';
  try { host = new URL(request.url).hostname; } catch (e) { host = ''; }
  if (/\.supabase\.co$/.test(host)) return;
  /* push, lot 2 : le serveur de notification ne passe jamais par le cache */
  if (host === 'ovryk-push.ovryk-app.workers.dev') return;
  if (request.method !== 'GET') return;

  event.respondWith(
    caches.match(request).then(function (cached) {
      if (cached) return cached;

      return fetch(request).then(function (response) {
        var isCacheable = response && (response.status === 200 || response.type === 'opaque');
        if (isCacheable) {
          var responseClone = response.clone();
          caches.open(CACHE_NAME).then(function (cache) { cache.put(request, responseClone); });
        }
        return response;
      }).catch(function () {
        if (request.mode === 'navigate') return caches.match('./index.html');
        return undefined;
      });
    })
  );
});
