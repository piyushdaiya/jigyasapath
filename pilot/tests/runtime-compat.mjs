// Local-only workerd integration; no production binding, credential or remote URL.
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import {readFile} from 'node:fs/promises';
import {createServer} from 'node:http';
import {once} from 'node:events';
const require = createRequire(import.meta.url);
const wranglerRequire = createRequire(require.resolve('wrangler'));
const {Miniflare, convertV4MiniflareOptions} = wranglerRequire('miniflare');
assert.equal(typeof convertV4MiniflareOptions, 'function', 'Miniflare v5 migration API');
const config = JSON.parse(await readFile(new URL('../wrangler.jsonc', import.meta.url), 'utf8'));
assert.equal(config.compatibility_date, '2026-12-01');
assert.deepEqual(config.compatibility_flags, ['fetch_redirect_error']);
let followed = 0;
const server = createServer((req,res) => {
  if (req.url === '/redirect') { res.writeHead(302,{location:'/target'}); res.end(); }
  else if (req.url === '/ok') { res.end('fixture-ok'); }
  else { followed++; res.end('unexpected'); }
});
server.listen(0,'127.0.0.1');
await once(server,'listening');
const origin = `http://127.0.0.1:${server.address().port}`;
const script = `export default {async fetch(req,env){try{
 const path=new URL(req.url).pathname;
 const r=await fetch(env.FIXTURE+path,{redirect:'error',signal:AbortSignal.timeout(3000)});
 return new Response(await r.text(),{status:r.status});
 }catch{return new Response('rejected',{status:502});}}}`;
async function verify(flags, expected) {
 const mf = new Miniflare(convertV4MiniflareOptions({modules:true,script,compatibilityDate:config.compatibility_date,
  compatibilityFlags:flags,bindings:{FIXTURE:origin},cf:false,host:'127.0.0.1',port:0}));
 try {
  const good=await mf.dispatchFetch('https://fixture.invalid/ok');
  assert.equal(good.status,expected);
  assert.equal(await good.text(),expected===200?'fixture-ok':'rejected');
  const redirected=await mf.dispatchFetch('https://fixture.invalid/redirect');
  assert.equal(redirected.status,502);
  assert.equal(await redirected.text(),'rejected');
 } finally {await mf.dispose();}
}
try {
 await verify(config.compatibility_flags,200);
 await verify([],502);
 assert.equal(followed,0,'redirect target must never be contacted');
 console.log('PASS_R6_WORKERD_FETCH_REDIRECT_ERROR_POSITIVE_NEGATIVE');
} finally {server.closeAllConnections(); await new Promise(resolve=>server.close(resolve));}
