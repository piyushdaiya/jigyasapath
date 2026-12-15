// @vitest-environment jsdom
import React,{act} from 'react';
import {createRoot} from 'react-dom/client';
import {afterEach,beforeEach,expect,test,vi} from 'vitest';
import {App} from './app.tsx';
let root,host;
const node=(s)=>{const e=document.querySelector(s);expect(e,`missing ${s}`).toBeTruthy();return e};
const click=(e)=>act(()=>e.click());
const btn=(name)=>{const e=[...document.querySelectorAll('main button')].find(x=>x.textContent.trim()===name);expect(e,`button ${name}`).toBeTruthy();return e};
const go=(p)=>click(node(`.sidebar [data-page="${p}"]`));
const input=(e,v)=>act(()=>{const proto=e instanceof HTMLTextAreaElement?HTMLTextAreaElement.prototype:e instanceof HTMLSelectElement?HTMLSelectElement.prototype:HTMLInputElement.prototype;Object.getOwnPropertyDescriptor(proto,'value').set.call(e,v);e.dispatchEvent(new Event('input',{bubbles:true}));e.dispatchEvent(new Event('change',{bubbles:true}))});
beforeEach(async()=>{globalThis.IS_REACT_ACT_ENVIRONMENT=true;vi.stubGlobal('scrollTo',()=>{});localStorage.clear();history.replaceState(null,'','/');host=document.createElement('div');document.body.append(host);root=createRoot(host);await act(async()=>root.render(React.createElement(App)))});
afterEach(async()=>{await act(async()=>root.unmount());host.remove();vi.unstubAllGlobals();localStorage.clear()});
test('all routes and language, lesson, quiz, revision, experiment and settings',async()=>{
 expect(node('h1').textContent).toContain('नमस्कार');click(node('.subject.math'));expect(node('h1').textContent).toBe('अभ्यासक्रम');click(btn('समजले · पुढे'));click(btn('समजले · पुढे'));click(btn('सूचना'));click(btn('उकल'));click(btn('धडा पूर्ण करा'));expect(node('[role=status]').textContent).toContain('धडा पूर्ण');
 go('practice');expect(node('main button:disabled')).toBeTruthy();for(const field of document.querySelectorAll('fieldset'))click(field.querySelector('input'));click(btn('उत्तर तपासा'));expect(node('[role=status]').textContent).toContain('/5');click(btn('पुन्हा सराव'));
 go('revise');click(btn('उत्तर पहा'));click(btn('उत्तर लपवा'));click(btn('उत्तर पहा'));click(btn('चांगले'));click(btn('उत्तर पहा'));expect(node('main').textContent).toContain('पुढील उजळणी');
 go('ask');click(btn('विचारा'));expect(node('[role=status]').textContent).toContain('१०००');click(btn('नमुना प्रश्न'));click(btn('विचारा'));expect(node('.student-message').textContent).toBeTruthy();click(btn('उदाहरण द्या'));click(btn('सोप्या भाषेत'));click(btn('सूचना'));click(btn('संवाद साफ करा'));expect(document.querySelector('.exchange')).toBeNull();click(btn('गतीचे नियम'));expect(node('main').textContent).toContain('गतीचे नियम');click(btn('धडा वाचा'));expect(node('main').textContent).toContain('गतीचे नियम');
 go('experiments');expect(node('.formula').textContent).toContain('5');input(node('input[type=range]'),'20');go('progress');input(node('select'),'15');expect(node('select').value).toBe('15');click(node('.task'));go('settings');click(node('input[type=checkbox]'));expect(document.documentElement.dataset.theme).toBe('dark');click(btn('नमुना प्रगती रीसेट'));click(btn('रद्द'));click(btn('नमुना प्रगती रीसेट'));click(btn('होय, हटवा'));expect(JSON.parse(localStorage.getItem('jp-r3-demo-state')).completed).toEqual([]);
 click([...document.querySelectorAll('.language button')][1]);expect(document.documentElement.lang).toBe('hi');click(node('.mobile button[aria-expanded]'));click(node('.more-menu [data-page="revise"]'));expect(node('h1').textContent).toBe('दोहराएँ');go('home');expect(node('h1').textContent).toContain('नमस्कार');click(node('.quick button'));expect(node('h1').textContent).toBe('पाठ्यक्रम');
});
test('storage unavailable does not prevent demo and hash navigation',async()=>{vi.spyOn(Storage.prototype,'setItem').mockImplementation(()=>{throw Error('quota')});go('settings');click(btn('नमुना प्रगती रीसेट'));click(btn('होय, हटवा'));expect(node('[role=alert]')).toBeTruthy();await act(async()=>{location.hash='/experiments';window.dispatchEvent(new HashChangeEvent('hashchange'))});expect(node('h1').textContent).toBe('प्रयोग');vi.restoreAllMocks()});
