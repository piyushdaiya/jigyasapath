import React, { useEffect, useRef, useState } from 'react';
import { Icon } from '../../src/art.tsx';
import { requestTutor, readExamples, type PocLang, type PocTopic, type PocReply } from './poc-client.ts';

const topics: Record<PocTopic, [string, string, string, string]> = {
    linear: ['रेषीय समीकरणे', 'रैखिक समीकरण', 'इयत्ता ९ · दोन चलांतील एकसामयिक समीकरणे. एका चलातील समीकरणांची उजळणी.', 'कक्षा ९ · दो चरों वाले युगपत समीकरण। एक चर वाले समीकरणों का पुनराभ्यास।'],
    motion: ['गती', 'गति', 'इयत्ता ९ · गती, सरासरी चाल, वेग आणि त्वरण.', 'कक्षा ९ · गति, औसत चाल, वेग और त्वरण।'],
    chemistry: ['रसायनशास्त्र', 'रसायन विज्ञान', 'इयत्ता ९ · पदार्थ, आम्ल व आम्लारी, वस्तुमान संरक्षण.', 'कक्षा ९ · पदार्थ, अम्ल और क्षार, द्रव्यमान संरक्षण।'],
    biology: ['जीवशास्त्र', 'जीव विज्ञान', 'इयत्ता ९ · जीवनप्रक्रिया आणि परिसंस्था.', 'कक्षा ९ · जीवन प्रक्रियाएँ और पारिस्थितिकी।']
};
function routeLabel(route:PocReply['route'], lang:PocLang):string {
    const labels:Record<PocReply['route'],[string,string]> = {
        deterministic:['नियमांवर आधारित','नियमों पर आधारित'],
        unsupported:['मर्यादित व्याप्ती','सीमित दायरा'],
        'verified-generated':['AI पायऱ्या · पडताळलेल्या','AI चरण · सत्यापित'],
        fallback:['AI उत्तर नाही · नियमांवर आधारित','AI उत्तर नहीं · नियमों पर आधारित'],
    };
    return labels[route][lang==='hi'?1:0];
}
export function StemTutor({lang,topic:initialTopic,onChoose,onLearn,onPractice}: {
    lang:PocLang; topic:'linear'|'motion'; onChoose:(t:'linear'|'motion')=>void; onLearn:()=>void; onPractice:()=>void;
}) {
    const t=(mr:string,hi:string)=>lang==='mr'?mr:hi;
    const [topic,setTopic]=useState<PocTopic>(initialTopic), [question,setQuestion]=useState(''), [samples,setSamples]=useState<string[]>([]);
    const [answer,setAnswer]=useState<PocReply|null>(null), [state,setState]=useState<'empty'|'busy'|'answer'|'error'|'required'>('empty'), [exampleError,setExampleError]=useState(false);
    const active=useRef<AbortController|null>(null);
    useEffect(()=>()=>{const ctl=active.current;active.current=null;ctl?.abort();},[]);
    useEffect(()=>{
        const ctl=new AbortController();
        setSamples([]);setExampleError(false);
        const timer=setTimeout(()=>{ctl.abort();setExampleError(true);},5000);
        void fetch('/api/jp-poc/examples',{cache:'no-store',redirect:'error',signal:ctl.signal})
            .then(r=>{if(!r.ok)throw Error('examples');return r.json();})
            .then(x=>{if(!ctl.signal.aborted)setSamples(readExamples(x,lang,topic));})
            .catch(()=>{if(!ctl.signal.aborted)setExampleError(true);})
            .finally(()=>clearTimeout(timer));
        return ()=>{clearTimeout(timer);ctl.abort();};
    },[lang,topic]);
    const reset=(q='')=>{active.current?.abort();active.current=null;setQuestion(q);setAnswer(null);setState('empty');};
    async function ask(e?:React.FormEvent) {
        e?.preventDefault(); if(active.current)return;
        if(!question.trim()){setState('required');return;}
        const ctl=new AbortController();active.current=ctl;setState('busy');setAnswer(null);
        const timer=setTimeout(()=>ctl.abort(),40000);
        try {
            const result=await requestTutor(lang,topic,question,ctl.signal);
            if(active.current===ctl){if(ctl.signal.aborted)setState('error');else{setAnswer(result);setState('answer');}}
        } catch {if(active.current===ctl)setState('error');}
        finally {clearTimeout(timer);if(active.current===ctl)active.current=null;}
    }
    const lines=answer?.answer.split('\n')??[];
    const finalLine=answer?.route!=='unsupported'&&lines.length>1&&lines[lines.length-1].startsWith('उत्तर:')?lines.pop():null;
    return <section className="stem-tutor" aria-label={t('STEM अभ्याससाथी','STEM अध्ययन साथी')}>
        <div className="notice stem-scope">{t('खाजगी POC · AI उपलब्ध असल्यास पडताळलेल्या पायऱ्या; अन्यथा नियमांवर आधारित उत्तर. वैयक्तिक माहिती देऊ नका.','निजी POC · AI उपलब्ध होने पर सत्यापित चरण; अन्यथा नियमों पर आधारित उत्तर। निजी जानकारी न दें।')}</div>
        <h2>{t('विषय निवडा','विषय चुनें')}</h2>
        <div className="stem-topics" role="group" aria-label={t('विषय','विषय')}>{(Object.keys(topics) as PocTopic[]).map(k=><button className="outline" type="button" key={k} data-topic={k} aria-pressed={topic===k} onClick={()=>{reset();setTopic(k);if(k==='linear'||k==='motion')onChoose(k);}}><Icon name={k==='linear'?'math':'science'}/>{t(topics[k][0],topics[k][1])}</button>)}</div>
        <div className="stem-grid">
            <div className="stem-stack"><section className="card conversation">
                <h2>{t('प्रश्न विचारा','प्रश्न पूछें')}</h2>
                <form onSubmit={ask}><label htmlFor="stem-question">{t('तुमचा प्रश्न','आपका प्रश्न')}</label><textarea id="stem-question" rows={4} maxLength={1000} value={question} onChange={e=>reset(e.target.value)}/>
                <div className="actions"><button type="submit" disabled={state==='busy'}>{state==='busy'?t('तपासत आहे…','जाँच रहे हैं…'):t('उत्तर पहा','उत्तर देखें')}</button><button type="button" className="outline" onClick={()=>reset()}>{t('साफ करा','साफ करें')}</button><small>{question.length} / 1000</small></div></form>
                {state==='required'&&<p role="status">{t('प्रश्न लिहा किंवा नमुना निवडा.','प्रश्न लिखें या नमूना चुनें।')}</p>}
            </section>
            {state!=='empty'&&state!=='required'&&<section className={'card stem-result'+(answer?.route==='unsupported'||state==='error'?' limited':'')} aria-live="polite">
                <div className="stem-result-header"><h2>{t('उत्तर आणि उकल','उत्तर और हल')}</h2>{answer&&<span className="stem-route">{routeLabel(answer.route,lang)}</span>}</div>
                {state==='busy'&&<p className="stem-answer" role="status">{t('उत्तर तपासत आहे…','उत्तर की जाँच हो रही है…')}</p>}
                {state==='error'&&<><p className="stem-answer" role="status">{t('स्थानिक उत्तर सेवा उपलब्ध नाही. पुन्हा प्रयत्न करा.','स्थानीय उत्तर सेवा उपलब्ध नहीं। फिर प्रयास करें।')}</p><button className="outline" onClick={()=>void ask()}>{t('पुन्हा प्रयत्न करा','फिर प्रयास करें')}</button></>}
                {state==='answer'&&answer&&<div className="tutor-message"><div className="stem-answer">{finalLine??answer.answer}</div>{finalLine&&<div className="stem-steps">{lines.join('\n')}</div>}</div>}
            </section>}</div>
            <aside className="stem-stack"><section className="card"><h2>{t('प्रश्नांचे नमुने','प्रश्नों के नमूने')}</h2><div className="stem-samples">{samples.map(s=><button key={s} className="outline" onClick={()=>reset(s)}>{s}</button>)}</div>{exampleError&&<p role="status">{t('नमुने उपलब्ध नाहीत.','नमूने उपलब्ध नहीं हैं।')}</p>}</section>
            <section className="card stem-context"><h2>{t('अभ्यासाची व्याप्ती','अध्ययन की सीमा')}</h2><p>{t(topics[topic][2],topics[topic][3])}</p><small>{t('मूळ शैक्षणिक नमुना · शिक्षक पडताळणी बाकी','मूल शैक्षिक नमूना · शिक्षक सत्यापन बाकी')}</small>{topic===initialTopic&&<div className="actions"><button className="outline" onClick={onLearn}>{t('धडा वाचा','पाठ पढ़ें')}</button><button className="outline" onClick={onPractice}>{t('सराव','अभ्यास')}</button></div>}</section></aside>
        </div>
    </section>;
}
