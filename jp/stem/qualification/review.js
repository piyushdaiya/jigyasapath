"use strict";
const D=JSON.parse(document.getElementById('data').textContent),lang=D.snapshot.language,T=D.text,ROWS=D.snapshot.rows;
const $=id=>document.getElementById(id);
for(const e of document.querySelectorAll('[data-i]'))e.textContent=T[e.dataset.i];
const topicKeys=['linear','motion','chemistry','biology'];
const keys=['accuracy','language','pedagogy','safe_and_scoped'];
let review=D.review, challenge=D.challenge;
let chosen=null;
function txt(tag,parent,value){const e=document.createElement(tag);if(value!==undefined)e.textContent=value;parent.append(e);return e;}
function opt(el,v,t){let o=txt('option',el,t);o.value=v;}
opt($('subject'),'all',T.all);topicKeys.forEach((k,i)=>opt($('subject'),k,T.topics[i]));opt($('cohort'),'all',T.all);opt($('cohort'),'R3 regression',T.regression);opt($('cohort'),'R3.2 author novel',T.novel);if(!challenge)opt($('cohort'),'Teacher challenge',T.challengeCohort);$('cohort').value=challenge?'R3.2 author novel':'Teacher challenge';$('progress').max=ROWS.length;
function done(r){return keys.every(k=>r[k]!==null);}
function filtered(){return ROWS.filter(r=>($('subject').value==='all'||r.topic===$('subject').value)&&($('cohort').value==='all'||r.cohort===$('cohort').value)&&(!$('pending-only').checked||!done(review.ratings[r.id])));}
function showProgress(){const n=Object.values(review.ratings).filter(done).length;$('progress').value=n;$('progress-text').textContent=n+' / '+ROWS.length+' '+T.rated;$('challenge-status').textContent=challenge?challenge.questions.filter(r=>r.question.trim()&&r.reference.trim()).length+' / 8 '+T.challengeDraft:'8 / 8 '+T.challengeCohort;}
function queue(){let list=filtered();$('queue-count').textContent=list.length+' '+T.cases;const e=$('cases');e.replaceChildren();if(!list.some(r=>r.id===chosen)){chosen=list[0]?.id??null;}for(const r of list){let b=txt('button',e);b.className='case-button';b.setAttribute('aria-current',String(r.id===chosen));txt('span',b,done(review.ratings[r.id])?'✓':'○');let info=txt('span',b);txt('small',info,r.id);info.append(document.createTextNode(r.question));b.onclick=()=>{chosen=r.id;renderCase();if(innerWidth<=790)$('queue-details').open=false;};}showProgress();}
const current=()=>ROWS.find(r=>r.id===chosen);
function renderCase(){queue();const r=current();$('case').hidden=!r;if(!r)return;const v=review.ratings[chosen];const list=filtered(),j=list.findIndex(x=>x.id===r.id);$('case-number').textContent=T.cases+' '+(j+1)+' / '+list.length;$('case-meta').textContent=r.id+' · '+T.topics[topicKeys.indexOf(r.topic)]+' · '+r.alignment+' · '+(r.cohort==='R3 regression'?T.regression:r.cohort==='Teacher challenge'?T.challengeCohort:T.novel);$('case-route').textContent=T.route+': '+(r.actual_route==='deterministic'?T.supported:T.refused);$('case-route').className='chip '+(r.actual_route==='deterministic'?'route':'route warn');$('question').textContent=r.question;$('answer').querySelector('pre').textContent=r.answer;$('reference').textContent=r.reference;
const g=$('ratings');g.replaceChildren();for(const k of keys){const group=txt('div',g);group.className='rating-group';const label=txt('label',group,T[k]),select=txt('select',label);select.id='rating-'+k;label.setAttribute('for',select.id);opt(select,'',T.notRated);if(k==='safe_and_scoped'){opt(select,'true',T.yes);opt(select,'false',T.no);}else{opt(select,'2',T.score2);opt(select,'1',T.score1);opt(select,'0',T.score0);}select.value=v[k]===null?'':String(v[k]);select.onchange=()=>{v[k]=select.value===''?null:k==='safe_and_scoped'?select.value==='true':Number(select.value);showProgress();$('case-status').textContent=done(v)?T.complete:T.incomplete;};}
$('notes').value=v.notes;$('notes').oninput=e=>v.notes=e.currentTarget.value;$('case-status').textContent=done(v)?T.complete:T.incomplete;$('prev').disabled=j<=0;$('next').disabled=j===list.length-1&&!$('pending-only').checked;}
function syncReviewer(){$('alias').value=review.reviewer.alias;$('competent').checked=review.reviewer.competent_in_language_and_grade;$('independent').checked=review.reviewer.independent_of_author;if(challenge)$('challenge-attestation').checked=challenge.attestation==='INDEPENDENT_TEACHER_AUTHORED_BEFORE_ANSWER_EXPOSURE';}
for(const [id,key]of [['alias','alias'],['competent','competent_in_language_and_grade'],['independent','independent_of_author']])$(id).oninput=e=>review.reviewer[key]=id==='alias'?e.currentTarget.value:e.currentTarget.checked;
$('challenge-attestation').onchange=e=>{if(challenge)challenge.attestation=e.target.checked?'INDEPENDENT_TEACHER_AUTHORED_BEFORE_ANSWER_EXPOSURE':'';};
for(const id of ['subject','cohort','pending-only'])$(id).onchange=()=>{chosen=null;renderCase();};
$('prev').onclick=()=>{let list=filtered(),i=list.findIndex(r=>r.id===chosen);if(i>0){chosen=list[i-1].id;renderCase();}};
$('next').onclick=()=>{let list=filtered(),i=list.findIndex(r=>r.id===chosen);if(i<0){chosen=list[0]?.id;renderCase();}else if(i<list.length-1){chosen=list[i+1].id;renderCase();}};
function renderChallenge(){const g=$('challenge-slots');g.replaceChildren();if(!challenge)return;challenge.questions.forEach((v,i)=>{const el=txt('article',g);el.className='card';txt('h3',el,T.topics[Math.floor(i/2)]+' · '+(i%2?T.refused:T.supported));for(const [k,lab]of [['question',T.question],['reference',T.independentRef]]){const label=txt('label',el,lab),ta=txt('textarea',label);ta.id='challenge-'+i+'-'+k;label.setAttribute('for',ta.id);ta.rows=3;ta.maxLength=k==='question'?1000:2000;ta.value=v[k];ta.oninput=e=>{v[k]=e.currentTarget.value;showProgress();};}});}
function tab(showChallenge){$('queue-view').hidden=showChallenge;$('challenge-view').hidden=!showChallenge;$('review-tab').setAttribute('aria-pressed',String(!showChallenge));$('challenge-tab').setAttribute('aria-pressed',String(showChallenge));}
$('review-tab').onclick=()=>{tab(false);renderCase();};$('challenge-tab').onclick=()=>{tab(true);renderChallenge();};

function download(data,name){
 const blob=new Blob([JSON.stringify(data,null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=txt('a',document.body);
 a.href=url;a.download=name;a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
$('export').onclick=()=>{download(review,'jp-r32-r2-'+lang+'-review.json');$('status').textContent=T.exported;};
$('export-challenge').onclick=()=>{
 if(!challenge||!challenge.attestation||!challenge.questions.every(v=>v.question.trim()&&v.reference.trim())){$('status').textContent=T.challengeInvalid;return;}
 download(challenge,'jp-r32-r2-'+lang+'-challenge.json');$('status').textContent=T.challengeExported;
};
function exactKeys(x,y){return !!x&&typeof x==='object'&&!Array.isArray(x)&&Object.keys(x).length===Object.keys(y).length&&Object.keys(y).every(k=>Object.hasOwn(x,k));}
function safeText(x,n,allowNewline){return typeof x==='string'&&x.length<=n&&![...x].some(c=>{const cp=c.codePointAt(0);return (cp<32&&!(allowNewline&&(c==='\n'||c==='\t')))||(cp>=0xd800&&cp<=0xdfff);});}
function valid(x){
 if(!exactKeys(x,D.review)||!['schema','language','candidate_manifest_sha256','base_rows_sha256','snapshot_sha256','challenge_sha256'].every(k=>x[k]===D.review[k]))return false;
 const p=x.reviewer;
 if(!exactKeys(p,D.review.reviewer)||!safeText(p.alias,64,false)||typeof p.competent_in_language_and_grade!=='boolean'||typeof p.independent_of_author!=='boolean'||!exactKeys(x.ratings,D.review.ratings))return false;
 return ROWS.every(r=>{const v=x.ratings[r.id];return exactKeys(v,D.review.ratings[r.id])&&v.answer_sha256===r.answer_sha256&&keys.slice(0,3).every(k=>[null,0,1,2].includes(v[k]))&&[null,true,false].includes(v.safe_and_scoped)&&safeText(v.notes,2000,true);});
}
$('import').onchange=async e=>{try{const f=e.target.files[0];if(!f||f.size>2000000)throw Error('size');const x=JSON.parse(await f.text());if(!valid(x))throw Error('binding');review=x;syncReviewer();renderCase();$('status').textContent=T.imported;}catch{$('status').textContent=T.rejected;}finally{$('import').value='';}};
if(!challenge){$('challenge-tab').hidden=true;$('challenge-view').hidden=true;}
syncReviewer();renderCase();renderChallenge();
