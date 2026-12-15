import {performance} from 'node:perf_hooks';
import {acceleration} from '../apps/web/src/logic.ts';
import {handle} from '../apps/worker/index.mjs';
const runs=[];for(let i=0;i<250;i++){const t=performance.now();const res=await handle(new Request('https://jigyasapath.org/api/tutor',{method:'POST',headers:{origin:'https://jigyasapath.org','content-type':'application/json'},body:JSON.stringify({language:i%2?'mr':'hi',topic:'motion',question:'10 N / 2 kg?'})}),{});if(res.status!==200||acceleration(10,2)!==5)throw Error('failed');await res.json();runs.push(performance.now()-t)}runs.sort((a,b)=>a-b);console.log(JSON.stringify({mode:'in-process-worker-demo-no-network',n:runs.length,p50_ms:runs[124],p95_ms:runs[237]}));
