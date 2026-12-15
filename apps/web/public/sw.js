/* Public, immutable demo shell only. Never cache requests, API results or personal data. */
importScripts('/offline-manifest.js');
const prefix='jp-public-static-';
const cacheName=prefix+self.JP_STATIC.version;
const allowed=new Set(self.JP_STATIC.paths);
self.addEventListener('install',event=>event.waitUntil(caches.open(cacheName).then(cache=>cache.addAll(self.JP_STATIC.paths))));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(names=>Promise.all(names.filter(name=>name.startsWith(prefix)&&name!==cacheName).map(name=>caches.delete(name)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const request=event.request;
 const url=new URL(request.url);
 if(request.method!=='GET'||url.origin!==self.location.origin||url.search||!allowed.has(url.pathname))return;
 event.respondWith(caches.open(cacheName).then(async cache=>await cache.match(url.pathname)||fetch(request)));
});
