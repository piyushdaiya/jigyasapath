// Tests actual preview JavaScript handlers in a small DOM fixture, NOT a browser or visual approval.
const assert=require('node:assert/strict'), fs=require('node:fs'), vm=require('node:vm'), path=require('node:path');
const root=process.env.JP_TEACHER_FIXTURE||process.argv[2];
class E{
 constructor(tag='div'){this.tag=tag;this.children=[];this.attrs={};this.style={};this.dataset={};this._value='';this.checked=false;this.hidden=false;this.disabled=false;this.open=true;this.textContent='';this.clientWidth=1200;this.classList={toggle(){},add(){},remove(){}};this.firstPre=null;}
 get value(){return this._value;} set value(v){this._value=v;if(this.tag==='option'&&this.parent?.tag==='select'&&this.parent.children[0]===this)this.parent._value=v;}
 append(...items){for(const x of items){x.parent=this;this.children.push(x);if(x.tag==='option'&&this.children.length===1)this.value=x.value;}}
 replaceChildren(...items){this.children=[];this.append(...items)}
 setAttribute(k,v){this.attrs[k]=v;} getAttribute(k){return this.attrs[k];}
 querySelector(q){if(q==='pre'){return this.firstPre??=new E('pre');}throw Error('unexpected query '+q);}
 focus(){} click(){if(this.onclick)this.onclick({currentTarget:this,target:this});} remove(){}
}
function fixture(name){
 const source=fs.readFileSync(path.join(root,name),'utf8');
 const m=source.match(/<script[^>]*id="(?:data|pages)"[^>]*>([\s\S]*?)<\/script>/);assert(m);
 const data=JSON.parse(m[1]);const code=source.slice(source.lastIndexOf('<script>')+8,source.lastIndexOf('</script>'));
 const elements={};
 for(const x of source.matchAll(/<([a-z]+)[^>]*\bid="([^"]+)"[^>]*>/gi)){if(!elements[x[2]])elements[x[2]]=new E(x[1]);}
 const id='data';elements[id].textContent=JSON.stringify(data);
 elements['fit']&&(elements.fit.checked=true);
 elements['preview-state']&&(elements['preview-state'].value='normal');
 const screen=['student','teacher-mr','teacher-hi'].map(x=>{const e=new E('button');e.dataset.screen=x;return e});
 const device=['desktop','mobile','square'].map(x=>{const e=new E('button');e.dataset.device=x;return e});
 const translations=[...source.matchAll(/data-i="([^"]+)"/g)].map(x=>{const e=new E();e.dataset.i=x[1];return e});
 const doc={documentElement:new E('html'),body:new E('body'),getElementById:id=>{assert(elements[id],'missing id '+id);return elements[id]},querySelectorAll:s=>s==='[data-screen]'?screen:s==='[data-device]'?device:s==='[data-i]'?translations:[],createElement:tag=>new E(tag),createElementNS:(_,tag)=>new E(tag),createTextNode:v=>({textContent:v})};
 const downloads=[]; const fakeURL={createObjectURL:b=>{downloads.push(b);return 'blob:synthetic';},revokeObjectURL(){}};
 const ctx={document:doc,window:{addEventListener(){}},innerWidth:1200,console,JSON,Math,URL:fakeURL,Blob,setTimeout:fn=>fn(),clearTimeout};
 const filename=path.resolve(__dirname,"../qualification/review.js");assert.equal(code,fs.readFileSync(filename,"utf8"));
 vm.createContext(ctx);vm.runInContext(code,ctx,{filename});
 return {ctx,e:elements,data,screen,device,translations,downloads};
}

async function run(){for(const l of ['mr','hi']){
 const t=fixture('teacher-'+l+'/review.html');
 assert.equal(t.data.snapshot.language,l);assert.equal(t.data.snapshot.rows.length,108);
 assert(t.data.snapshot.rows.every(r=>r.language===l));
 assert(t.translations.every(el=>typeof el.textContent==='string'&&el.textContent.length),'missing localization');
 assert(t.e['progress-text'].textContent.startsWith('0 / 108'));
 t.e.alias.value='SYNTHETIC_UI_FIXTURE';t.e.alias.oninput({currentTarget:t.e.alias});
 t.e.competent.checked=true;t.e.competent.oninput({currentTarget:t.e.competent});
 t.e.independent.checked=true;t.e.independent.oninput({currentTarget:t.e.independent});
 const d=vm.runInContext('review',t.ctx);assert.equal(d.reviewer.alias,'SYNTHETIC_UI_FIXTURE');
 assert.equal(d.reviewer.competent_in_language_and_grade,true);
 assert.equal(d.reviewer.independent_of_author,true);
 const selects=t.e.ratings.children.map(x=>x.children[0].children[0]);
 for(let i=0;i<4;i++){selects[i].value=i===3?'true':'2';selects[i].onchange();}
 assert(t.e['progress-text'].textContent.startsWith('1 / 108'));
 t.e.notes.value='synthetic';t.e.notes.oninput({currentTarget:t.e.notes});
 assert.equal(Object.values(d.ratings).filter(v=>v.notes==='synthetic').length,1);
 assert(vm.runInContext('valid(review)',t.ctx));
 assert(!vm.runInContext('valid({...review,language:'+JSON.stringify(l==='mr'?'hi':'mr')+'})',t.ctx));
 assert(!vm.runInContext('valid({...review,snapshot_sha256:"wrong"})',t.ctx));
 t.e['challenge-tab'].click();assert(!t.e['challenge-view'].hidden);
 assert.equal(t.e['challenge-slots'].children.length,8);
 t.e['export-challenge'].click();assert.equal(t.e.status.textContent,t.data.text.challengeInvalid);
 for(const [i,slot] of t.e['challenge-slots'].children.entries()){
  for(const [j,label] of slot.children.filter(x=>x.tag==='label').entries()){
   const input=label.children[0];assert.equal(label.getAttribute('for'),input.id);
   input.value='synthetic '+i+' '+j;input.oninput({currentTarget:input});
  }
 }
 t.e['challenge-attestation'].checked=true;t.e['challenge-attestation'].onchange({target:t.e['challenge-attestation']});
 assert.equal(vm.runInContext('challenge.attestation',t.ctx),'INDEPENDENT_TEACHER_AUTHORED_BEFORE_ANSWER_EXPOSURE');
 t.e['export-challenge'].click();assert.equal(t.e.status.textContent,t.data.text.challengeExported);
 assert.equal(JSON.parse(await t.downloads[0].text()).questions.length,8);
 t.e['review-tab'].click();assert(!t.e['queue-view'].hidden);
 t.e.export.click();assert.equal(t.e.status.textContent,t.data.text.exported);
 const returned=JSON.parse(await t.downloads[1].text());
 assert.equal(returned.reviewer.alias,'SYNTHETIC_UI_FIXTURE');
 const upload=async x=>{t.e.import.files=[{size:x.length,text:async()=>x}];await t.e.import.onchange({target:t.e.import});};
 await upload(JSON.stringify({...returned,language:l==='mr'?'hi':'mr'}));assert.equal(t.e.status.textContent,t.data.text.rejected);
 await upload('not json');assert.equal(t.e.status.textContent,t.data.text.rejected);
 await upload(JSON.stringify(returned));assert.equal(t.e.status.textContent,t.data.text.imported);
 assert.equal(t.e.alias.value,'SYNTHETIC_UI_FIXTURE');
 t.e.next.click();t.e.prev.click();

 console.log('PASS_'+l.toUpperCase()+'_REAL_PACKET_DOM_EVENT_FIXTURE');
}}
run().catch(e=>{console.error(e);process.exitCode=1;});
