import {test,expect,vi} from 'vitest';
test('service workers register restricted static handlers and normalize only known HTML redirects',async()=>{
 const handlers={};let hit=true;let current='cached';
 const cache={addAll:async()=>{},match:async()=>hit?current:undefined};
 const self={location:{origin:'https://demo.example'},JP_STATIC:{version:'1',paths:['/','/index.html','/welcome.html','/assets/a.js']},clients:{claim:async()=>{}},skipWaiting:()=>{},addEventListener:(name,fn)=>handlers[name]=fn};
 vi.stubGlobal('self',self);vi.stubGlobal('importScripts',()=>{});vi.stubGlobal('caches',{open:async()=>cache,keys:async()=>['jp-public-static-old','other','jp-public-static-1'],delete:async()=>true});vi.stubGlobal('fetch',async()=> 'network');
 try{
  await import('../apps/web/public/sw.js');let pending;handlers.install({waitUntil:p=>pending=p});await pending;handlers.activate({waitUntil:p=>pending=p});await pending;
  function request(url,method='GET'){let res;handlers.fetch({request:{url,method},respondWith:p=>res=p});return res}
  expect(await request('https://demo.example/')).toBe('cached');hit=false;expect(await request('https://demo.example/assets/a.js')).toBe('network');hit=true;
  for(const [url,method] of [['https://other.example/','GET'],['https://demo.example/api/tutor','GET'],['https://demo.example/?x=1','GET'],['https://demo.example/','POST']])expect(request(url,method)).toBeUndefined();
  function redirected(target,status=200){return Object.defineProperties(new Response('html',{status,headers:{'content-type':'text/html','content-security-policy':"script-src 'self'",'content-length':'9','content-encoding':'gzip'}}),{redirected:{value:true},url:{value:target}})}
  for(const [path,target] of [['/welcome.html','/welcome'],['/welcome','/welcome'],['/index.html','/']]){
   current=redirected('https://demo.example'+target);const res=await request('https://demo.example'+path);
   expect(res.redirected).toBe(false);expect(res.status).toBe(200);expect(await res.text()).toBe('html');expect(res.headers.get('content-security-policy')).toBe("script-src 'self'");expect(res.headers.get('content-encoding')).toBeNull();expect(res.headers.get('content-length')).toBeNull();
  }
  for(const [path,target,status] of [['/assets/a.js','https://demo.example/assets/b.js',200],['/welcome.html','https://other.example/welcome',200],['/welcome.html','https://demo.example/welcome',201]]){
   current=redirected(target,status);expect((await request('https://demo.example'+path)).type).toBe('error');
  }
  await import('../web/sw.js');handlers.install({});handlers.activate({waitUntil:p=>pending=p});await pending;
 }finally{vi.unstubAllGlobals()}
});
