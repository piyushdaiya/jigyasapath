import assert from 'node:assert/strict';
import test from 'node:test';
import {JSDOM} from 'jsdom';
import {bindTeacher, postJSON, revalidateOnBack} from '../../jp/stem/pilot_r5/client.js';

function fixture(lang='mr',submitted=false,expanded=false){
  const {document}=new JSDOM('<input id="alias"><label><input id="import"></label><button id="export"></button><button id="export-challenge"></button><button id="submit-final"></button><button id="pilot-logout"></button><div id="status"></div>').window;
  const state={language:lang,revision:0,submitted,getReview:()=>({test:1}),getChallenge:()=>expanded?null:{test:2}};
  let response={status:200,ok:true,json:async()=>({revision:state.revision+1})};
  let reloaded=0,calls=[];
  const act=bindTeacher(document,state,async(url,data)=>{calls.push({url,data});if(response instanceof Error)throw response;return response},()=>{reloaded++});
  return {document,state,act,calls,change:r=>{response=r},reloads:()=>reloaded};
}

test('save, challenge expansion and submit control wiring',async()=>{
  for(const lang of ['mr','hi']){
    const f=fixture(lang);
    assert.ok(f.document.querySelector('#alias').readOnly);
    assert.ok(f.document.querySelector('#import').disabled);
    assert.ok(f.document.querySelector('#submit-final').hidden);
    await f.document.querySelector('#export').onclick();
    assert.equal(f.state.revision,1);
    assert.equal(f.calls[0].url,'/api/teacher/save');
    assert.match(f.document.querySelector('#status').textContent,lang==='mr'?/जतन/:/सहेजा/);
    await f.document.querySelector('#export-challenge').onclick();
    assert.equal(f.reloads(),1);
    assert.ok(f.state.submitted);
    await f.act('save');
    assert.equal(f.calls.length,2);
  }
  const f=fixture('mr',false,true);
  assert.equal(f.document.querySelector('#submit-final').hidden,false);
  await f.document.querySelector('#submit-final').onclick();
  assert.equal(f.calls[0].url,'/api/teacher/submit');
});
test('error outcomes and immutable submitted controls',async()=>{
  const final=fixture('hi',true,true);
  assert.ok(final.document.querySelector('#export').disabled);
  assert.equal(final.document.querySelector('#pilot-logout').disabled,false);
  for(const l of ['mr','hi']){
    const f=fixture(l);
    for(const status of [401,403,409,400]){
      f.change({status,ok:false});
      await f.act('save');assert.equal(f.state.revision,0);assert.ok(f.document.querySelector('#status').textContent);assert.equal(f.document.querySelector('#export').disabled,false);
    }
    f.change({status:200,ok:true,json:async()=>({revision:7})});await f.act('save');assert.equal(f.state.revision,0);
    f.change(new Error('offline'));await f.act('save');assert.equal(f.state.revision,0);
  }
});
test('blocked duplicate request while busy',async()=>{
  const {document}=new JSDOM('<input id="alias"><label><input id="import"></label><button id="export"></button><button id="export-challenge"></button><button id="submit-final"></button><div id="status"></div>').window;
  let done,calls=0;
  const act=bindTeacher(document,{language:'mr',revision:0,submitted:false,getReview:()=>({}),getChallenge:()=>({})},()=>{calls++;return new Promise(r=>done=r)},()=>{});
  let p=act('save');await act('save');assert.equal(calls,1);
  done({status:200,ok:true,json:async()=>({revision:1})});await p;
});
test('network policy and bfcache guard',async()=>{
  const old=globalThis.fetch;let called;
  globalThis.fetch=async(...args)=>{called=args;return {ok:true}};
  try{await postJSON('/api/teacher/save',{revision:0});assert.equal(called[1].redirect,'error');assert.equal(called[1].credentials,'same-origin');assert.equal(called[1].cache,'no-store');}
  finally{globalThis.fetch=old;}
  let event,count=0;
  revalidateOnBack({addEventListener:(k,f)=>{assert.equal(k,'pageshow');event=f},location:{reload:()=>count++}});
  event({persisted:false});event({persisted:true});assert.equal(count,1);
});
test('student ephemeral storage and bfcache guard',async()=>{
  let callback,count=0;
  globalThis.window={addEventListener:(k,f)=>{assert.equal(k,'pageshow');callback=f},location:{reload:()=>count++}};
  try{
    await import('../../jp/stem/pilot_r5/student.js');
    assert.throws(()=>window.localStorage,/pilot_session_only/);
    callback({persisted:false});callback({persisted:true});assert.equal(count,1);
  }finally{delete globalThis.window;}
});
