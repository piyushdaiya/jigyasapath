import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {afterEach,beforeEach,describe,expect,it,vi} from 'vitest';
import {StemTutor} from './stem-tutor.tsx';
const samples={mr:{linear:['2x=4'],motion:['12/3'],chemistry:['O₂'],biology:['प्रकाशसंश्लेषण']},hi:{linear:['2x=4'],motion:['12/3'],chemistry:['O₂'],biology:['प्रकाश संश्लेषण']}};
const answer={mode:'private-poc',model_calls:0,route:'deterministic',answer:'2x = 4\nउत्तर: x = 2',examples:[]};
const response=value=>({ok:true,json:async()=>value});
let host,root,send,choose,learn,practice;
const select=s=>host.querySelector(s);
const click=async s=>{await act(async()=>select(s).click());};
const submit=async()=>{await act(async()=>select('form').dispatchEvent(new Event('submit',{bubbles:true,cancelable:true})));};
const input=async value=>{await act(async()=>{const el=select('textarea');Object.getOwnPropertyDescriptor(HTMLTextAreaElement.prototype,'value').set.call(el,value);el.dispatchEvent(new Event('input',{bubbles:true}));});};
const render=async(lang='mr',topic='linear')=>{await act(async()=>root.render(React.createElement(StemTutor,{lang,topic,onChoose:choose,onLearn:learn,onPractice:practice})));};
beforeEach(()=>{globalThis.IS_REACT_ACT_ENVIRONMENT=true;host=document.createElement('div');document.body.append(host);root=createRoot(host);choose=vi.fn();learn=vi.fn();practice=vi.fn();send=vi.fn().mockResolvedValue(response(answer));vi.stubGlobal('fetch',vi.fn((url,options)=>url.endsWith('/examples')?Promise.resolve(response(samples)):send(url,options)));});
afterEach(async()=>{await act(async()=>root.unmount());host.remove();vi.unstubAllGlobals();vi.restoreAllMocks();});
describe('private StemTutor synthetic component cases',()=>{
 it('loads samples, rejects empty prompt, shows final answer before exact steps and clears',async()=>{
   await render();await submit();expect(select('[role=status]').textContent).toContain('प्रश्न लिहा');
   await click('.stem-samples button');expect(select('textarea').value).toBe('2x=4');
   await submit();expect(select('.stem-answer').textContent).toBe('उत्तर: x = 2');expect(select('.stem-steps').textContent).toBe('2x = 4');
   expect(JSON.parse(send.mock.calls[0][1].body)).toEqual({language:'mr',topic:'linear',question:'2x=4'});
   await click('.conversation button.outline');expect(select('textarea').value).toBe('');expect(select('.stem-result')).toBeNull();
   await click('.stem-context button:first-child');expect(learn).toHaveBeenCalled();
   await click('.stem-context button:last-child');expect(practice).toHaveBeenCalled();
 });
 it('switches topics and language, shows clearly bounded refusal without invented steps',async()=>{
   await render('hi');await click('[data-topic="motion"]');expect(choose).toHaveBeenCalledWith('motion');
   await click('[data-topic="biology"]');await click('.stem-samples button');
   send.mockResolvedValueOnce(response({...answer,route:'unsupported',answer:'उत्तर उपलब्ध नहीं।'}));
   await submit();expect(select('.stem-result').className).toContain('limited');expect(select('.stem-steps')).toBeNull();expect(select('.stem-route').textContent).toContain('सीमित');
   await click('[data-topic="chemistry"]');expect(select('.stem-result')).toBeNull();
   await input('O₂');expect(select('textarea').value).toBe('O₂');
   await submit();expect(JSON.parse(send.mock.calls.at(-1)[1].body).topic).toBe('chemistry');
 });
 it('distinguishes connection failure from refusal and can retry',async()=>{
   await render('hi');await click('.stem-samples button');
   send.mockRejectedValueOnce(new Error('fixture network'));
   await submit();expect(select('.stem-answer').textContent).toContain('स्थानीय उत्तर सेवा उपलब्ध नहीं');expect(select('.tutor-message')).toBeNull();
   await click('.stem-result button');expect(select('.stem-answer').textContent).toBe('उत्तर: x = 2');
 });
 it('cancels obsolete requests, exposes loading, and ignores stale answer',async()=>{
   await render();await click('.stem-samples button');
   let resolve;send.mockImplementationOnce(()=>new Promise(r=>{resolve=r;}));
   await submit();expect(select('.stem-answer').textContent).toContain('उत्तर तपासत आहे');
   expect(select('button[type=submit]').disabled).toBe(true);
   await click('[data-topic="biology"]');expect(select('.stem-result')).toBeNull();
   await act(async()=>resolve(response(answer)));expect(select('.stem-result')).toBeNull();
   await click('.stem-samples button');send.mockResolvedValueOnce(response({...answer,answer:'संकल्पना'}));await submit();expect(select('.stem-answer').textContent).toBe('संकल्पना');
 });
 it('shows sample admission failure without an external request',async()=>{
   vi.stubGlobal('fetch',vi.fn().mockResolvedValue({ok:false}));
   await render('hi');expect(select('.stem-stack aside')??host).toBeTruthy();expect(host.textContent).toContain('नमूने उपलब्ध नहीं');
 });
});

it('distinguishes verified model steps and safe fallback without changing student workflow',async()=>{
 await render('hi');await click('.stem-samples button');
 send.mockResolvedValueOnce(response({...answer,route:'verified-generated',model_calls:1,gateway_attempts:1}));
 await submit();expect(select('.stem-route').textContent).toContain('AI चरण');expect(select('.stem-steps').textContent).toContain('2x = 4');
 await click('.stem-samples button');send.mockResolvedValueOnce(response({...answer,route:'fallback',model_calls:0,gateway_attempts:1}));
 await submit();expect(select('.stem-route').textContent).toContain('AI उत्तर नहीं');expect(select('.stem-answer').textContent).toContain('x = 2');
});
