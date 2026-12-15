export const LIMITS=Object.freeze({minute:3,userDay:30,day:100,users:5,body:8192,tokens:1024});
export const HOST='learn.jigyasapath.org';
export const ORIGIN='https://origin.jigyasapath.org/p21/tutor';
const encoder=new TextEncoder();
export const bytes=s=>encoder.encode(s);
export const hex=b=>Array.from(new Uint8Array(b),x=>x.toString(16).padStart(2,'0')).join('');
export const validId=s=>typeof s==='string'&&/^[a-f0-9]{32}$/.test(s);
export const validUser=s=>typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);
export const exact=(x,keys)=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
export function textInput(x){return exact(x,['id','language','topic','question'])&&validId(x.id)&&['mr','hi'].includes(x.language)&&['motion','linear'].includes(x.topic)&&typeof x.question==='string'&&x.question.trim().length>0&&bytes(x.question).length<=4000;}
export function secret(s){return typeof s==='string'&&/^[a-f0-9]{64}$/.test(s);}
export async function mac(key,data){if(!secret(key))throw Error('configuration');const k=await crypto.subtle.importKey('raw',bytes(key),{name:'HMAC',hash:'SHA-256'},false,['sign']);return hex(await crypto.subtle.sign('HMAC',k,bytes(data)));}
export async function bounded(response,max=LIMITS.body){if(!response.body)throw Error('body');const reader=response.body.getReader();let size=0;const chunks=[];try{for(;;){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>max){await reader.cancel();throw Error('bound');}chunks.push(value);}}finally{reader.releaseLock();}const out=new Uint8Array(size);let i=0;for(const chunk of chunks){out.set(chunk,i);i+=chunk.length;}return new TextDecoder('utf-8',{fatal:true}).decode(out);}
function validEmail(x){
 if(typeof x!=='string'||x.length>254||x!==x.toLowerCase()||/\s/.test(x))return false;
 const at=x.indexOf('@');if(at<1||at!==x.lastIndexOf('@')||at>64)return false;
 const labels=x.slice(at+1).split('.');
 return labels.length>=2&&labels.every(label=>label.length>0&&label.length<=63&&!label.startsWith('-')&&!label.endsWith('-')&&!/[^a-z0-9-]/.test(label));
}
export function emails(raw){const a=JSON.parse(raw);if(!Array.isArray(a)||a.length<1||a.length>LIMITS.users||new Set(a).size!==a.length||!a.every(validEmail))throw Error('allowlist');return a;}
const decode=s=>{if(typeof s!=='string'||!/^[A-Za-z0-9_-]+$/.test(s))throw Error('jwt');return Uint8Array.from(atob(s.replace(/-/g,'+').replace(/_/g,'/').padEnd(Math.ceil(s.length/4)*4,'=')),c=>c.charCodeAt(0));};
const object=s=>JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(decode(s)));
let keyCache;
export async function identity(token,env,fetcher=fetch,now=Math.floor(Date.now()/1000),report=()=>{}){
 try{
  report('ALLOWLIST_FORMAT');
  const team=env.ACCESS_TEAM,aud=env.ACCESS_AUD,allowed=emails(env.JP_ALLOWED_EMAILS);
  report('PUBLIC_CONFIG');
  if(!/^https:\/\/[a-z0-9-]+\.cloudflareaccess\.com$/.test(team)||!/^[a-f0-9]{64}$/.test(aud) )return null;
  report('IDENTITY_KEY_FORMAT');if(!secret(env.JP_ID_KEY))return null;
  report('ASSERTION_MISSING_OR_SIZE');if(typeof token!=='string'||token.length>16000)return null;
  report('ASSERTION_FORMAT');
  const parts=token.split('.');if(parts.length!==3)return null;const [h,p,s]=parts,head=object(h),claim=object(p);
  report('CLAIMS');
  if(head.alg!=='RS256'||typeof head.kid!=='string'||head.kid.length>128||claim.iss!==team||claim.type!=='app'||!Array.isArray(claim.aud)||!claim.aud.includes(aud)||!Number.isSafeInteger(claim.exp)||claim.exp<=now||!Number.isSafeInteger(claim.iat)||claim.iat>now+30||claim.exp-claim.iat>86400||claim.exp<=claim.iat||claim.nbf!==undefined&&(!Number.isSafeInteger(claim.nbf)||claim.nbf>now)||typeof claim.sub!=='string'||!claim.sub||typeof claim.email!=='string'||!allowed.includes(claim.email.toLowerCase()))return null;
  if(!keyCache||keyCache.team!==team||keyCache.until<=now){report('JWKS_TRANSPORT');const r=await fetcher(team+'/cdn-cgi/access/certs',{redirect:'error',signal:AbortSignal.timeout(3000)});report('JWKS_HTTP');if(!r.ok)return null;report('JWKS_SCHEMA');const d=JSON.parse(await bounded(r,65536));if(!Array.isArray(d.keys)||d.keys.length<1||d.keys.length>16||new Set(d.keys.map(k=>k.kid)).size!==d.keys.length)return null;keyCache={team,until:now+120,keys:d.keys};}
  report('JWKS_KEY_SELECTION');
  const matches=keyCache.keys.filter(k=>k.kid===head.kid&&k.kty==='RSA'&&(!k.alg||k.alg==='RS256'));if(matches.length!==1)return null;
  report('SIGNATURE_OR_CRYPTO');
  const key=await crypto.subtle.importKey('jwk',matches[0],{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify']);if(!await crypto.subtle.verify('RSASSA-PKCS1-v1_5',key,decode(s),bytes(h+'.'+p)))return null;
  report('IDENTITY_MAC');
  const user=await mac(env.JP_ID_KEY,'jp-p21-user\n'+claim.email.toLowerCase());
  report('PASS_RUNTIME_VALIDATOR');return user;
 }catch{return null;}
}
export function reserve(old,user,id,now){
 if(!validUser(user)||!validId(id)||!Number.isSafeInteger(now)||now<0)throw Error('ledger input');
 const s=old??{last:0,day:-1,records:[],busy:null};
 if(now<s.last||s.busy)return {status:503,state:s};
 const day=Math.floor(now/86400);const rows=s.records.filter(r=>r.time>=day*86400||r.time>now-60);
 if(rows.some(r=>r.user===user&&r.id===id))return {status:409,state:s};
 const today=rows.filter(r=>r.time>=day*86400),mine=today.filter(r=>r.user===user);
 if(today.length>=LIMITS.day||mine.length>=LIMITS.userDay||rows.filter(r=>r.user===user&&r.time>now-60).length>=LIMITS.minute||(!mine.length&&new Set(today.map(r=>r.user)).size>=LIMITS.users))return {status:429,state:s};
 return {status:200,state:{last:now,day,records:[...rows,{user,id,time:now}],busy:id}};
}
export function finish(s,id){if(!s||s.busy!==id)throw Error('ledger ownership');return {...s,busy:null};}
