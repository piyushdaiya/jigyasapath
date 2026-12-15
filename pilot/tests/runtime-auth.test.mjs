import {test} from 'node:test';
import assert from 'node:assert/strict';
import {runtimeDiagnostic} from '../worker.mjs';
import worker from '../worker.mjs';
import {identity,mac} from '../policy.mjs';
const team='https://pilot-fixture.cloudflareaccess.com',aud='a'.repeat(64),idKey='b'.repeat(64);
const base='https://learn.jigyasapath.org',path='/__jp_auth_check';
const env={ACCESS_TEAM:team,ACCESS_AUD:aud,JP_ID_KEY:idKey,JP_ALLOWED_EMAILS:'["test@example.invalid"]',JP_PILOT_MODE:'off'};
const ctx={access:{aud}};
const pair=await crypto.subtle.generateKey({name:'RSASSA-PKCS1-v1_5',modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:'SHA-256'},true,['sign','verify']);
const jwk={...await crypto.subtle.exportKey('jwk',pair.publicKey),kid:'key',alg:'RS256'};
const enc=d=>Buffer.from(JSON.stringify(d)).toString('base64url');
const now=Math.floor(Date.now()/1000),claims={type:'app',iss:team,aud:[aud],exp:now+600,iat:now-5,sub:'fixture',email:'test@example.invalid'};
async function token(c=claims,h={alg:'RS256',kid:'key'}){const input=enc(h)+'.'+enc(c);return input+'.'+Buffer.from(await crypto.subtle.sign('RSASSA-PKCS1-v1_5',pair.privateKey,new TextEncoder().encode(input))).toString('base64url');}
const good=await token();
const keys=async()=>Response.json({keys:[jwk]});
function req(t=good,url=base+path,method='GET'){return new Request(url,{method,headers:t===null?{}:{'cf-access-jwt-assertion':t}});}
async function result(t,e=env,c=ctx,f=keys){const r=await runtimeDiagnostic(req(t),e,c,f);assert.equal(r.status,200);assert.equal(r.headers.get('cache-control'),'no-store');const d=await r.json();assert.deepEqual(Object.keys(d),['diagnostic']);return d.diagnostic;}
test('off-only diagnostic exact URL and trusted app context',async()=>{
 const noFetch=()=>{throw Error('unexpected fetch');};
 for(const [r,e,c] of [[req(),{...env,JP_PILOT_MODE:'edge-synthetic'},ctx],[req(),env,undefined],[req(),env,{access:{aud:'wrong'}}],[req(),{...env,ACCESS_AUD:'wrong'},ctx],[req(good,base+path+'?x=1'),env,ctx],[req(good,'https://wrong.example'+path),env,ctx],[req(good,base+path,'POST'),env,ctx]]){
  const response=await runtimeDiagnostic(r,e,c,noFetch);assert.equal(response.status,503);assert.deepEqual(await response.json(),{error:'request_not_admitted'});
 }
 const badCtx={get access(){throw Error('do not leak');}};assert.equal((await runtimeDiagnostic(req(),env,badCtx,noFetch)).status,503);
 assert.equal((await worker.fetch(req(null,base+'/'),env,ctx)).status,503);
 assert.equal((await worker.fetch(req(null),env,ctx)).status,200);
});
test('configuration and assertion categories',async()=>{
 assert.equal(await result(good,{...env,JP_ALLOWED_EMAILS:'bad'}),'ALLOWLIST_FORMAT');
 assert.equal(await result(good,{...env,ACCESS_TEAM:'bad'}),'PUBLIC_CONFIG');
 assert.equal(await result(good,{...env,JP_ID_KEY:'bad'}),'IDENTITY_KEY_FORMAT');
 assert.equal(await result(null),'ASSERTION_MISSING_OR_SIZE');
 assert.equal(await result('x'.repeat(16001)),'ASSERTION_MISSING_OR_SIZE');
 assert.equal(await result('broken'),'ASSERTION_FORMAT');
 assert.equal(await result('a.b.c'),'ASSERTION_FORMAT');
 for(const claim of [{...claims,aud:['wrong']},{...claims,email:'other@example.invalid'},{...claims,exp:now-1}])assert.equal(await result(await token(claim)),'CLAIMS');
});
test('runtime fetch, response and cryptographic categories',async()=>{
 // No successful JWKS response before these cases, so the module cache is cold.
 assert.equal(await result(good,env,ctx,async()=>{throw Error('private exception');}),'JWKS_TRANSPORT');
 assert.equal(await result(good,env,ctx,async()=>new Response('',{status:503})),'JWKS_HTTP');
 assert.equal(await result(good,env,ctx,async()=>Response.json({keys:[]})),'JWKS_SCHEMA');
 assert.equal(await result(good,env,ctx,async()=>Response.json({keys:[jwk,jwk]})),'JWKS_SCHEMA');
 assert.equal(await result(await token(claims,{alg:'RS256',kid:'other'})),'JWKS_KEY_SELECTION');
 assert.equal(await result(good.slice(0,good.lastIndexOf('.')+1)+'AAAA'),'SIGNATURE_OR_CRYPTO');
 assert.equal(await result(good),'PASS_RUNTIME_VALIDATOR');
 assert.equal(await identity(good,env,keys,now),await mac(idKey,'jp-p21-user\ntest@example.invalid'));
 assert.equal(await identity(null,env,keys,now),null);
 const denied=await worker.fetch(req('broken',base+'/'),{...env,JP_PILOT_MODE:'edge-synthetic'},ctx);
 assert.equal(denied.status,401);assert.deepEqual(await denied.json(),{error:'request_not_admitted'});
});
test('authenticated diagnostic never touches quota or origin',async()=>{
 const guarded={...env,get JP_QUOTA(){throw Error('unexpected quota access');},get JP_ORIGIN_KEY(){throw Error('unexpected origin access');}};
 assert.equal(await result(good,guarded),'PASS_RUNTIME_VALIDATOR');
 const valid=await identity(good,guarded,keys,now);assert.match(valid,/^[a-f0-9]{64}$/);
 const {handle}=await import('../worker.mjs');
 assert.equal((await handle(req(good,base+'/'),Object.assign(Object.create(guarded),{JP_PILOT_MODE:'edge-synthetic'}),keys)).status,200);
});
