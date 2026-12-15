import {HOST,ORIGIN,LIMITS,identity,validUser,textInput,bounded,mac,secret,exact,reserve,finish} from './policy.mjs';
import {HTML,CSS,JS} from './ui.mjs';
const headers={'cache-control':'no-store','x-content-type-options':'nosniff','referrer-policy':'no-referrer','content-security-policy':"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",'permissions-policy':'camera=(), microphone=(), geolocation=()'};
export const json=(status,data)=>new Response(JSON.stringify(data),{status,headers:{...headers,'content-type':'application/json; charset=utf-8'}});
const deny=status=>json(status,{error:'request_not_admitted'});
const file=(body,type)=>new Response(body,{headers:{...headers,'content-type':type+'; charset=utf-8'}});
const active=env=>['edge-synthetic','origin-synthetic'].includes(env.JP_PILOT_MODE);
export async function handle(req,env,fetcher=fetch){
 try{
  const url=new URL(req.url);if(url.origin!=='https://'+HOST||url.search||!active(env))return deny(503);
  const user=await identity(req.headers.get('cf-access-jwt-assertion'),env,fetcher);if(!user)return deny(401);
  if(req.method==='GET'){
   if(url.pathname==='/')return file(HTML,'text/html');if(url.pathname==='/pilot.css')return file(CSS,'text/css');if(url.pathname==='/pilot.js')return file(JS,'text/javascript');return deny(404);
  }
  if(req.method!=='POST'||url.pathname!=='/api/pilot')return deny(404);
  if(req.headers.get('origin')!==url.origin||req.headers.get('content-type')!=='application/json'||req.headers.get('x-jp-client')!=='pilot-v1'||req.headers.has('content-encoding'))return deny(403);
  let data;try{data=JSON.parse(await bounded(req));}catch{return deny(400);}if(!textInput(data))return deny(400);
  const stub=env.JP_QUOTA.get(env.JP_QUOTA.idFromName('jp-p21-global-v1'));
  return await stub.fetch('https://quota.invalid/admit',{method:'POST',headers:{'content-type':'application/json'},body:JSON.stringify({user,data})});
 }catch{return deny(503);}
}
export async function syntheticOrigin(env,user,data,fetcher=fetch,now=Math.floor(Date.now()/1000)){
 if(!secret(env.JP_ORIGIN_KEY)||env.JP_ORIGIN_KEY===env.JP_ID_KEY||typeof env.CF_ORIGIN_CLIENT_ID!=='string'||!env.CF_ORIGIN_CLIENT_ID||typeof env.CF_ORIGIN_CLIENT_SECRET!=='string'||!env.CF_ORIGIN_CLIENT_SECRET)throw Error('origin configuration');
 const body=JSON.stringify({v:1,mode:'synthetic-only',user,id:data.id,time:now,language:data.language,topic:data.topic,question:data.question,max_tokens:LIMITS.tokens});
 const signature=await mac(env.JP_ORIGIN_KEY,'jp-p21\nPOST\n/p21/tutor\n'+body);
 const r=await fetcher(ORIGIN,{method:'POST',redirect:'error',signal:AbortSignal.timeout(20000),headers:{'content-type':'application/json','x-jp-signature':signature,'CF-Access-Client-Id':env.CF_ORIGIN_CLIENT_ID,'CF-Access-Client-Secret':env.CF_ORIGIN_CLIENT_SECRET},body});
 if(!r.ok)throw Error('origin unavailable');const result=JSON.parse(await bounded(r));if(!exact(result,['mode','id','answer'])||result.mode!=='synthetic-only'||result.id!==data.id||typeof result.answer!=='string'||result.answer.length>2000)throw Error('origin contract');return result;
}
export class PilotQuota{
 constructor(ctx,env){this.storage=ctx.storage;this.env=env;}
 async fetch(req){
  try{
   if(req.method!=='POST'||new URL(req.url).pathname!=='/admit'||!active(this.env))return deny(503);
   const payload=JSON.parse(await bounded(req));if(!exact(payload,['user','data'])||!validUser(payload.user)||!textInput(payload.data))return deny(400);
   const {user,data}=payload,now=Math.floor(Date.now()/1000);
   const result=await this.storage.transaction(async tx=>{const next=reserve(await tx.get('ledger'),user,data.id,now);if(next.status===200)await tx.put('ledger',next.state);return next.status;});
   if(result!==200)return deny(result);
   // A failed/uncertain dispatch leaves the persistent busy latch set. No retry or fallback.
   const answer=this.env.JP_PILOT_MODE==='edge-synthetic'?{mode:'synthetic-only',id:data.id,answer:data.language==='mr'?'सुरक्षा तपासणी यशस्वी. प्रत्यक्ष AI जोडलेले नाही.':'सुरक्षा जाँच सफल। वास्तविक AI जुड़ा नहीं है।'}:await syntheticOrigin(this.env,user,data);
   await this.storage.transaction(async tx=>{await tx.put('ledger',finish(await tx.get('ledger'),data.id));});
   return json(200,answer);
  }catch{return deny(503);}
 }
}
// Read-only diagnostic: available only while disabled and to the exact Access application.
// No JWT, identity, secret, key, exception text, quota access or logs are returned.
export async function runtimeDiagnostic(req,env,ctx,fetcher=fetch){
 try{
  const url=new URL(req.url);
  if(env.JP_PILOT_MODE!=='off'||req.method!=='GET'||url.href!=='https://'+HOST+'/__jp_auth_check'||
     !ctx?.access||!/^[a-f0-9]{64}$/.test(env.ACCESS_AUD)||ctx.access.aud!==env.ACCESS_AUD)return deny(503);
  let reason='UNCLASSIFIED';
  await identity(req.headers.get('cf-access-jwt-assertion'),env,fetcher,undefined,stage=>{reason=stage;});
  return json(200,{diagnostic:reason});
 }catch{return deny(503);}
}
export default {fetch(req,env,ctx){
 if(new URL(req.url).pathname==='/__jp_auth_check')return runtimeDiagnostic(req,env,ctx);
 return handle(req,env);
}};
