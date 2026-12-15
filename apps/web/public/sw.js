/* Public, immutable demo shell only. Never cache requests, API results or personal data. */
importScripts('/offline-manifest.js');
const prefix='jp-public-static-';
const cacheName=prefix+self.JP_STATIC.version;
const allowed=new Set(self.JP_STATIC.paths);
const canonical=new Map([['/index.html','/'],['/welcome.html','/welcome']]);
self.addEventListener('install',event=>event.waitUntil(caches.open(cacheName).then(cache=>cache.addAll(self.JP_STATIC.paths))));
self.addEventListener('activate',event=>event.waitUntil(caches.keys().then(names=>Promise.all(names.filter(name=>name.startsWith(prefix)&&name!==cacheName).map(name=>caches.delete(name)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',event=>{
 const request=event.request;
 const url=new URL(request.url);
 const path=url.pathname==='/welcome'?'/welcome.html':url.pathname;
 if(request.method!=='GET'||url.origin!==self.location.origin||url.search||!allowed.has(path))return;
 event.respondWith(caches.open(cacheName).then(async cache=>{
  const response=await cache.match(path);
  if(!response)return fetch(request);
  if(!response.redirected)return response;
  // Navigation requests use manual redirects. A cached followed redirect cannot
  // be returned to such requests. Normalize only the two known HTML aliases.
  const target=canonical.get(path);
  if(!target||response.url!==new URL(target,self.location.origin).href||response.status!==200)return Response.error();
  const headers=new Headers(response.headers);
  // The body is already decoded; retain CSP and other security headers.
  headers.delete('content-encoding');
  headers.delete('content-length');
  return new Response(response.body,{status:200,headers});
 }));
});
