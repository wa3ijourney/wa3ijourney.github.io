// تشغيل نسخة الآيفون التجريبية من غير نت. بيتحكم في ios-install.html بس، ومبيلمسش اللينك الأساسي ولا app.html.
const CACHE = 'waei-ios-de4a510080';
const FILES = ['./ios-install.html', './ios-install.webmanifest', './app-icon-180.png', './app-icon-192.png', './app-icon-512.png'];
self.addEventListener('install', e => { e.waitUntil(caches.open(CACHE).then(c => c.addAll(FILES))); self.skipWaiting(); });
self.addEventListener('activate', e => { e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n.startsWith('waei-ios-') && n !== CACHE && n !== 'waei-ios-fonts').map(n => caches.delete(n)))).then(() => self.clients.claim())); });
self.addEventListener('fetch', e => {
  const r = e.request; if (r.method !== 'GET') return;
  const u = new URL(r.url);
  if (/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)) {
    e.respondWith(caches.open('waei-ios-fonts').then(c => c.match(r).then(hit => hit || fetch(r).then(res => { c.put(r, res.clone()); return res; }))));
    return;
  }
  if (u.origin !== location.origin) return;
  if (!/\/(ios-install\.html|ios-install\.webmanifest|app-icon-(180|192|512)\.png)$/.test(u.pathname)) return;
  e.respondWith(fetch(r).then(res => { if (res.ok) { const copy = res.clone(); caches.open(CACHE).then(c => c.put(r, copy)); } return res; })
    .catch(() => caches.match(r, { ignoreSearch: true })));
});
