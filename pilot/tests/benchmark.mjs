import {performance} from 'node:perf_hooks';
import {reserve,finish,mac} from '../policy.mjs';
import assert from 'node:assert/strict';
const user='a'.repeat(64),id='b'.repeat(32),key='c'.repeat(64),rows=Array.from({length:99},(_,i)=>({user:String(i%5).repeat(64),id:i.toString(16).padStart(32,'0'),time:172800+i}));
const old={last:172900,day:2,records:rows,busy:null};
const times=[];for(let i=0;i<10000;i++){const start=performance.now();const r=reserve(old,user,id,173000);assert.equal(r.status,429);times.push(performance.now()-start)}
times.sort((a,b)=>a-b);const p95=times[Math.ceil(times.length*.95)-1];
const signs=[];for(let i=0;i<250;i++){const start=performance.now();await mac(key,'jp-p21\nPOST\n/p21/tutor\n'+JSON.stringify({id,user}));signs.push(performance.now()-start)}signs.sort((a,b)=>a-b);
console.log(JSON.stringify({mode:'in-process synthetic, not Cloudflare or GPU latency',ledger_samples:times.length,ledger_p95_ms:p95,hmac_samples:signs.length,hmac_p95_ms:signs[Math.ceil(signs.length*.95)-1]}));assert.ok(p95<10,'ledger performance budget');
