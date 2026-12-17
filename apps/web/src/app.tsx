import React, { useEffect, useState } from 'react';
import { acceleration, bilingual, lesson, pages, route, readPreference, validateQuestion, type Lang, type Topic, type Page } from './logic.ts';
import { acknowledge, demoExplanation, evidence, fresh, plan, questions, restore, review, submit, topics, curriculum, graphCheck, type Rating, type RecordState } from './learning.ts';
import { Diagram, Icon, Landscape, SubjectArt } from './art.tsx';
const labels: Record<Page, [
    string,
    string,
    string
]> = { home: ['मुख्यपृष्ठ', 'मुखपृष्ठ', 'Home'], learn: ['अभ्यासक्रम', 'पाठ्यक्रम', 'Learn'], ask: ['AI ट्यूटर', 'AI शिक्षक', 'Ask AI'], practice: ['सराव', 'अभ्यास', 'Practice'], experiments: ['प्रयोग', 'प्रयोग', 'Experiments'], revise: ['पुनरावृत्ती', 'दोहराएँ', 'Revision'], progress: ['प्रगती', 'प्रगति', 'Progress'], settings: ['सेटिंग्ज', 'सेटिंग्स', 'Settings'] };
const KEY = 'jp-r3-demo-state';
const get = (key: string) => { try {
    return localStorage.getItem(key);
}
catch {
    return null;
} };
const put = (key: string, value: string) => { try {
    localStorage.setItem(key, value);
    return true;
}
catch {
    return false;
} };
function Card({ title, icon, children, className = '' }: {
    title: string;
    icon?: string;
    children: React.ReactNode;
    className?: string;
}) { return <section className={`card ${className}`}><h2>{icon && <Icon name={icon}/>} {title}</h2>{children}</section>; }
function Title({ text }: {
    text: string;
}) { return <h2 className="section-title">{text}</h2>; }
function TopicPicker({ lang, topic, onChange }: {
    lang: Lang;
    topic: Topic;
    onChange: (topic: Topic) => void;
}) { return <div className="actions topics">{topics.map(x => <button key={x} aria-pressed={topic === x} className={topic === x ? '' : 'outline'} onClick={() => onChange(x)}>{lesson(lang, x).title}</button>)}</div>; }
function Formula({ topic, solution = false }: {
    topic: Topic;
    solution?: boolean;
}) { const e = React.createElement; const token = (tag: string, text: string) => e(tag, null, text); const nodes = topic === 'motion' ? solution ? [token('mi', 'a'), token('mo', '='), e('mfrac', null, token('mn', '10'), token('mn', '2')), token('mo', '='), token('mn', '5')] : [token('mi', 'F'), token('mo', '='), token('mi', 'm'), token('mo', '×'), token('mi', 'a')] : solution ? [token('mn', '2'), token('mi', 'x'), token('mo', '='), token('mn', '8'), token('mo', '⇒'), token('mi', 'x'), token('mo', '='), token('mn', '4')] : [token('mn', '2'), token('mi', 'x'), token('mo', '+'), token('mn', '3'), token('mo', '='), token('mn', '11')]; return <div className="formula">{e('math', { 'aria-label': solution ? lesson('mr', topic).solution : lesson('mr', topic).formula }, ...nodes)}{topic === 'motion' && solution ? ' m/s²' : ''}</div>; }
function Glossary({ lang, topic }: {
    lang: Lang;
    topic: Topic;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); return <Card title={t('STEM शब्दकोश', 'STEM शब्दावली')} icon="learn"><dl>{lesson(lang, topic).terms.map(([en, local]) => <div key={en}><dt>{local}</dt><dd>{en}</dd></div>)}</dl></Card>; }
function Evidence({ lang, state }: {
    lang: Lang;
    state: RecordState;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const e = evidence(state, Date.now()); const pct = Math.round(100 * e.completed / e.total); return <Card title={t('माझी प्रगती', 'मेरी प्रगति')} icon="progress" className="evidence"><div className="evidence-body"><svg className="ring" viewBox="0 0 104 104" role="img" aria-label={`${pct}% lesson coverage`}><circle cx="52" cy="52" r="43" fill="none" stroke="var(--khadi)" strokeWidth="10"/><circle cx="52" cy="52" r="43" fill="none" stroke="var(--ochre)" strokeWidth="10" strokeDasharray={`${pct * 2.702} 270.2`} transform="rotate(-90 52 52)"/><text x="52" y="58" textAnchor="middle" fill="currentColor" fontSize="23" fontWeight="bold">{pct}%</text></svg><div><p>{t('धडे पूर्ण', 'पाठ पूरे')}: <b>{e.completed}/{e.total}</b></p><p>{t('स्वतंत्र उत्तरे', 'स्वतंत्र उत्तर')}: <b>{e.assessed ? `${e.correct}/${e.assessed}` : '—'}</b></p><p>{t('उजळणी बाकी', 'दोहराना बाकी')}: <b>{e.due}</b></p></div></div><small>{t('धडे, उत्तरे व उजळणी स्वतंत्र मोजमापे आहेत.', 'पाठ, उत्तर और दोहराव अलग माप हैं।')}</small></Card>; }
function Quiz({ lang, topic, state, onSave }: {
    lang: Lang;
    topic: Topic;
    state: RecordState;
    onSave: (s: RecordState) => void;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const qs = questions(lang, topic); const [answers, setAnswers] = useState<Record<string, number>>({}); const [result, setResult] = useState<number | null>(null); return <Card title={t('स्वतंत्र सराव · ५ प्रश्न', 'स्वतंत्र अभ्यास · ५ प्रश्न')} icon="practice"><p className="muted">{t('सर्व उत्तरे निवडा. तपासणीपूर्वी उकल दाखवली जाणार नाही.', 'सभी उत्तर चुनें। जाँच से पहले हल नहीं दिखेगा।')}</p>{qs.map((q, i) => <fieldset key={q.id} disabled={result !== null}><legend>{i + 1}. {q.prompt}</legend><div className="choices">{q.options.map((o, index) => <label key={o} className="choice"><input type="radio" name={q.id} checked={answers[q.id] === index} onChange={() => setAnswers({ ...answers, [q.id]: index })}/>{o}</label>)}</div>{result !== null && <p className="muted">{t('बरोबर उत्तर', 'सही उत्तर')}: {q.options[q.correct]}</p>}</fieldset>)}{result === null ? <button disabled={Object.keys(answers).length !== qs.length} onClick={() => { onSave(submit(state, topic, answers, Date.now())); setResult(qs.filter(q => q.correct === answers[q.id]).length); }}>{t('उत्तर तपासा', 'उत्तर जाँचें')}</button> : <><p role="status">{result}/{qs.length} {t('बरोबर', 'सही')}</p><button className="outline" onClick={() => { setAnswers({}); setResult(null); }}>{t('पुन्हा सराव', 'फिर अभ्यास')}</button></>}</Card>; }
function LessonReader({ lang, topic, state, onSave, onChoose, onPractice }: {
    lang: Lang;
    topic: Topic;
    state: RecordState;
    onSave: (s: RecordState) => void;
    onChoose: (x: Topic) => void;
    onPractice: () => void;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const l = lesson(lang, topic); const step = state.step[topic]; const [hint, setHint] = useState(false); const [reveal, setReveal] = useState(false); const done = state.completed.includes(topic); return <div className="reader-grid"><Card title={t('नमुना अभ्यासक्रम', 'नमूना पाठ्यक्रम')} icon="learn"><div className="topic-list">{graphCheck(curriculum).map(id => { const x = id as Topic; return <button className="outline" key={id} aria-current={topic === x ? 'true' : undefined} onClick={() => onChoose(x)}>{lesson(lang, x).title}<small>{state.completed.includes(x) ? t('पूर्ण', 'पूरा') : t('धडा', 'पाठ')}</small></button>; })}</div><small>{t('मूळ उदाहरणे · अधिकृत पाठ्यपुस्तक नाही.', 'मूल उदाहरण · आधिकारिक पाठ्यपुस्तक नहीं।')}</small></Card><Card title={l.title} icon="learn"><p className="muted">{l.en} · {t('उद्दिष्ट: नियम समजून वापरणे', 'उद्देश्य: नियम समझना और उपयोग करना')}</p><div className="steps" aria-label="Lesson steps">{[t('संकल्पना', 'अवधारणा'), t('उदाहरण', 'उदाहरण'), t('स्वतः पडताळा', 'स्वयं जाँचें')].map((s, i) => <span key={s} aria-current={i === step ? 'step' : undefined}>{i + 1}. {s}</span>)}</div><p>{l.body}</p><Formula topic={topic}/>{topic === 'motion' && <Diagram />}{step >= 1 && <><h3>{t('सोडवलेले उदाहरण', 'हल किया गया उदाहरण')}</h3><p>{l.question}</p><Formula topic={topic} solution/></>}{step === 2 && <><p>{t('उत्तर स्वतः समजावून सांगा.', 'उत्तर स्वयं समझाएँ।')}</p><div className="actions"><button className="outline" onClick={() => setHint(!hint)}>{t('सूचना', 'संकेत')}</button><button className="outline" onClick={() => setReveal(!reveal)}>{t('उकल', 'हल')}</button></div>{hint && <p>{l.hint}</p>}{reveal && <p>{l.solution}</p>}</>}<div className="actions">{!done && <button disabled={step === 2 && !reveal} onClick={() => onSave(acknowledge(state, topic))}>{step === 2 ? t('धडा पूर्ण करा', 'पाठ पूरा करें') : t('समजले · पुढे', 'समझा · आगे')}</button>}<button className="outline" onClick={onPractice}>{t('स्वतंत्र सराव', 'स्वतंत्र अभ्यास')}</button></div>{done && <p role="status">{t('धडा पूर्ण · ही प्रावीण्याची हमी नाही.', 'पाठ पूरा · यह महारत की गारंटी नहीं है।')}</p>}</Card><Glossary lang={lang} topic={topic}/></div>; }
function Tutor({ lang, topic, onChoose, onLearn, onPractice }: {
    lang: Lang;
    topic: Topic;
    onChoose: (x: Topic) => void;
    onLearn: () => void;
    onPractice: () => void;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const l = lesson(lang, topic); const [question, setQuestion] = useState(''); const [messages, setMessages] = useState<{
    q: string;
    a: string;
}[]>([]); const [notice, setNotice] = useState(''); function add(q: string, a: string) { setMessages(old => [...old.slice(-4), { q, a }]); setNotice(''); setQuestion(''); } function ask(e: React.FormEvent) { e.preventDefault(); try {
    add(validateQuestion(question), l.body + ' ' + l.solution);
}
catch {
    setNotice(t('१ ते १००० अक्षरांचा प्रश्न लिहा.', '१ से १००० अक्षरों का प्रश्न लिखें।'));
} } return <div className="learning"><div><Card title={t('तुमचा अभ्याससाथी', 'आपका अध्ययन साथी')} icon="ask" className="conversation"><p className="notice">{t('ऑफलाइन नमुना शिक्षक · सर्वसाधारण प्रश्नांची AI उत्तरे नाहीत. प्रश्न सर्व्हरवर पाठवले जात नाहीत.', 'ऑफलाइन नमूना शिक्षक · सामान्य प्रश्नों के AI उत्तर नहीं। प्रश्न सर्वर पर नहीं भेजे जाते।')}</p><div className="tutor-message"><Icon name="ask"/><div><b>{l.title}</b><p>{l.body}</p><Formula topic={topic}/>{topic === 'motion' && <Diagram />}</div></div>{messages.map((m, i) => <div key={i} className="exchange"><p className="student-message">{m.q}</p><div className="tutor-message"><Icon name="ask"/><div><small>{t('निवडलेल्या विषयाचे नमुना उत्तर', 'चुने विषय का नमूना उत्तर')}</small><p>{m.a}</p></div></div></div>)}<div className="actions">{(['example', 'simple', 'hint'] as const).map((mode, i) => <button key={mode} className="outline" onClick={() => add([t('उदाहरण', 'उदाहरण'), t('सोप्या भाषेत', 'सरल भाषा'), t('सूचना', 'संकेत')][i], demoExplanation(lang, topic, mode))}>{[t('उदाहरण द्या', 'उदाहरण दें'), t('सोप्या भाषेत', 'सरल भाषा'), t('सूचना', 'संकेत')][i]}</button>)}</div><form onSubmit={ask}><label>{t('तुमचा नमुना प्रश्न', 'आपका नमूना प्रश्न')}<textarea rows={2} maxLength={1000} value={question} onChange={e => setQuestion(e.target.value)}/></label><div className="actions"><button type="button" className="outline" onClick={() => setQuestion(l.question)}>{t('नमुना प्रश्न', 'नमूना प्रश्न')}</button><button type="submit">{t('विचारा', 'पूछें')} <Icon name="arrow"/></button>{messages.length > 0 && <button type="button" className="outline" onClick={() => setMessages([])}>{t('संवाद साफ करा', 'बातचीत साफ करें')}</button>}</div>{notice && <p role="status">{notice}</p>}</form><small>{t('प्रत्यक्ष AI व आवाज पुढील टप्प्यात.', 'लाइव AI और आवाज़ अगले चरण में।')}</small></Card></div><aside><Card title={t('सध्याचा विषय', 'वर्तमान विषय')} icon="learn"><TopicPicker lang={lang} topic={topic} onChange={onChoose}/><div className="actions"><button className="outline" onClick={onLearn}>{t('धडा वाचा', 'पाठ पढ़ें')}</button><button className="outline" onClick={onPractice}>{t('सराव', 'अभ्यास')}</button></div></Card><Glossary lang={lang} topic={topic}/></aside></div>; }
function Revision({ lang, topic, state, onSave }: {
    lang: Lang;
    topic: Topic;
    state: RecordState;
    onSave: (s: RecordState) => void;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const [flip, setFlip] = useState(false); const l = lesson(lang, topic); const due = state.reviews[topic]?.due ?? 0; return <Card title={t('उजळणी कार्ड', 'दोहराव कार्ड')} icon="revise"><p>{l.question}</p><button className="outline" onClick={() => setFlip(!flip)}>{flip ? t('उत्तर लपवा', 'उत्तर छिपाएँ') : t('उत्तर पहा', 'उत्तर देखें')}</button>{flip && <><Formula topic={topic} solution/><p>{l.solution}</p>{due <= Date.now() ? <div className="actions">{(['again', 'hard', 'good', 'easy'] as Rating[]).map((rating, i) => <button key={rating} onClick={() => { onSave(review(state, topic, rating, Date.now())); setFlip(false); }}>{[t('पुन्हा', 'फिर'), t('कठीण', 'कठिन'), t('चांगले', 'अच्छा'), t('सोपे', 'आसान')][i]}</button>)}</div> : <p>{t('पुढील उजळणी', 'अगला दोहराव')}: {new Date(due).toLocaleString(lang === 'mr' ? 'mr-IN' : 'hi-IN')}</p>}</>}<p className="muted">{t('स्वतःचे मूल्यांकन; स्वतंत्र परीक्षेचा गुण नाही.', 'स्व-मूल्यांकन; स्वतंत्र परीक्षा का अंक नहीं।')}</p></Card>; }
function Experiment({ lang }: {
    lang: Lang;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const [force, setForce] = useState(10); const [mass, setMass] = useState(2); return <Card title={t('बल आणि त्वरण', 'बल और त्वरण')} icon="experiments"><Diagram force={force} mass={mass}/><label>Force / {t('बल', 'बल')}: {force} N<input type="range" min="0" max="30" value={force} onChange={e => setForce(Number(e.target.value))}/></label><label>Mass / {t('वस्तुमान', 'द्रव्यमान')}: {mass} kg<input type="range" min="1" max="10" value={mass} onChange={e => setMass(Number(e.target.value))}/></label><div className="formula">a = F/m = {acceleration(force, mass)} m/s²</div><p>{t('आदर्श नमुना: परिणामी बल, स्थिर वस्तुमान.', 'आदर्श उदाहरण: परिणामी बल, स्थिर द्रव्यमान।')}</p></Card>; }
function Planner({ lang, state, onOpen }: {
    lang: Lang;
    state: RecordState;
    onOpen: (page: Page, topic: Topic) => void;
}) { const t = (a: string, b: string) => bilingual(lang, a, b); const [minutes, setMinutes] = useState(30); const tasks = plan(state, minutes, Date.now()); return <Card title={t('आजचा अभ्यास', 'आज का अध्ययन')} icon="progress"><label>{t('उपलब्ध वेळ', 'उपलब्ध समय')} <select value={minutes} onChange={e => setMinutes(Number(e.target.value))}>{[5, 15, 30, 45, 60].map(n => <option key={n} value={n}>{n} min</option>)}</select></label>{tasks.length ? tasks.map(x => <button className="task outline" key={x.kind + x.topic} onClick={() => onOpen(x.kind, x.topic)}><Icon name={x.kind}/><span>{labels[x.kind][lang === 'mr' ? 0 : 1]} · {lesson(lang, x.topic).title}</span><small>{x.minutes} min</small></button>) : <p>{t('सध्या कोणतेही सुचवलेले काम नाही.', 'अभी कोई सुझाया कार्य नहीं है।')}</p>}<small>{t('सुचवलेला आराखडा · वेळ अंदाज आहे.', 'सुझाई योजना · समय अनुमान है।')}</small></Card>; }
export function App({ TutorView = Tutor, privateStem = false }: { TutorView?: React.ComponentType<React.ComponentProps<typeof Tutor>>; privateStem?: boolean } = {}) {
    const [lang, setLang] = useState<Lang>(() => readPreference(get('jp-language')));
    const [dark, setDark] = useState(() => get('jp-r3-theme') === 'dark');
    const [page, setPage] = useState<Page>(() => route(location.hash));
    const [topic, setTopic] = useState<Topic>('motion');
    const [state, setState] = useState(() => restore(get(KEY)));
    const [more, setMore] = useState(false);
    const [saved, setSaved] = useState(true);
    const [reset, setReset] = useState(false);
    const t = (a: string, b: string) => bilingual(lang, a, b);
    const label = (p: Page) => labels[p][lang === 'mr' ? 0 : 1];
    const l = lesson(lang, topic);
    useEffect(() => { document.documentElement.lang = lang; put('jp-language', lang); }, [lang]);
    useEffect(() => { document.documentElement.dataset.theme = dark ? 'dark' : 'light'; put('jp-r3-theme', dark ? 'dark' : 'light'); }, [dark]);
    useEffect(() => { setSaved(put(KEY, JSON.stringify(state))); }, [state]);
    useEffect(() => { const fn = () => { if (location.hash.startsWith('#/')) {
        setPage(route(location.hash));
        setMore(false);
    } }; window.addEventListener('hashchange', fn); return () => window.removeEventListener('hashchange', fn); }, []);
    function go(p: Page, x?: Topic) { if (x)
        setTopic(x); setPage(p); setMore(false); location.hash = '/' + p; window.scrollTo(0, 0); }
    const picker = <TopicPicker lang={lang} topic={topic} onChange={setTopic}/>;
    const nav = (p: Page) => <button key={p} data-page={p} aria-current={page === p ? 'page' : undefined} onClick={() => go(p)}><Icon name={p}/><span>{label(p)}</span></button>;
    return <div className="layout"><a className="skip" href="#main">Skip to content</a><aside className="sidebar"><div className="brand"><img src="/mark.svg" alt=""/><b>जिज्ञासापथ</b><span>JigyasaPath</span><small>{t('STEM शिक्षण मंच', 'STEM शिक्षा मंच')}</small></div><nav aria-label={t('मुख्य नेव्हिगेशन', 'मुख्य नेविगेशन')}>{pages.map(nav)}</nav><Landscape className="sideart"/><small className="side-caption">{t('जिज्ञासा · प्रयोग · आकलन', 'जिज्ञासा · प्रयोग · समझ')}</small></aside><div className="workspace"><header>{privateStem && <div className="stem-mobile-brand"><img src="/mark.svg" alt=""/><span>जिज्ञासापथ<br/><small>JigyasaPath</small></span></div>}<div className="grade"><Icon name="learn"/> {t('इयत्ता ९', 'कक्षा ९')} / Standard 9</div><span className="board">{t('महाराष्ट्र राज्य मंडळ — लक्ष्य', 'महाराष्ट्र राज्य बोर्ड — लक्ष्य')}</span><div className="language" aria-label="Language"><button aria-pressed={lang === 'mr'} onClick={() => setLang('mr')}>मराठी</button><button aria-pressed={lang === 'hi'} onClick={() => setLang('hi')}>हिन्दी</button></div></header><main id="main" tabIndex={-1}><div className={`hero ${page === 'home' ? 'home-hero' : 'inner-hero'}${privateStem && page === 'ask' ? ' stem-hero' : ''}`}><div><p className="eyebrow">JIGYASAPATH · POC</p><h1>{page === 'home' ? t('नमस्कार! आज काय शिकूया?', 'नमस्कार! आज क्या सीखें?') : privateStem && page === 'ask' ? t('STEM अभ्याससाथी', 'STEM अध्ययन साथी') : label(page)}</h1>{privateStem && page === 'ask' && <p>{t('संकल्पना समजून घ्या आणि उदाहरणांची उकल पाहा.', 'अवधारणाएँ समझें और उदाहरणों के हल देखें।')}</p>}{page === 'home' && <p>{t('आपल्या भाषेत शिका. जिज्ञासेला नवी दिशा द्या.', 'अपनी भाषा में सीखें। जिज्ञासा को नई दिशा दें।')}</p>}</div>{page === 'home' && <Landscape className="heroart"/>}</div><p className="scope">{t('मूळ नमुना धडे · अधिकृत अभ्यासक्रम पडताळणी बाकी · वैयक्तिक माहिती देऊ नका.', 'मूल नमूना पाठ · आधिकारिक पाठ्यक्रम सत्यापन बाकी · व्यक्तिगत जानकारी न दें।')}</p>{!saved && <p role="alert">{t('स्थानिक संचय उपलब्ध नाही. या सत्रापुरती प्रगती.', 'स्थानीय संग्रह उपलब्ध नहीं। केवल इस सत्र की प्रगति।')}</p>}
 {page === 'home' && <><Title text={t('झटपट सुरुवात / Quick Actions', 'जल्दी शुरू करें / Quick Actions')}/><div className="quick">{(['learn', 'ask', 'practice', 'experiments', 'revise'] as Page[]).map(p => <button key={p} onClick={() => go(p)}><Icon name={p}/><span>{label(p)}<small>{labels[p][2]}</small></span><Icon name="arrow"/></button>)}</div><div className="grid subject-row">{topics.map(x => <button className={`subject ${x === 'linear' ? 'math' : 'science'}`} key={x} onClick={() => go('learn', x)}><div><strong>{x === 'linear' ? 'गणित' : 'विज्ञान'}</strong><small>{x === 'linear' ? 'Mathematics' : 'Science & Technology'}</small><SubjectArt math={x === 'linear'}/></div><span>{x === 'linear' ? t('समीकरणे आणि सराव', 'समीकरण और अभ्यास') : t('संकल्पना आणि प्रयोग', 'अवधारणाएँ और प्रयोग')} <Icon name="arrow"/></span></button>)}<Evidence lang={lang} state={state}/></div><div className="grid feature-row"><Card title={t('आजचा विशेष धडा', 'आज का विशेष पाठ')} icon="learn"><div className="feature-content">{topic === 'motion' ? <Diagram /> : <SubjectArt math/>}<div><h3>{l.title}</h3><small>{l.en}</small><p><button className="outline" onClick={() => go('learn')}>{t('धडा उघडा', 'पाठ खोलें')} <Icon name="arrow"/></button></p></div></div></Card><Card title={t('AI ट्यूटर — STEM साथी', 'AI शिक्षक — STEM साथी')} icon="ask"><p>{t('संकल्पना समजून घ्या, उदाहरणे मागा.', 'अवधारणाएँ समझें, उदाहरण माँगें।')}</p><p className="notice">{l.question}</p><button onClick={() => go('ask')}>{t('ट्यूटर उघडा', 'शिक्षक खोलें')} <Icon name="arrow"/></button></Card><Card title={t('आजचा सराव', 'आज का अभ्यास')} icon="practice"><p>{l.question}</p><p className="muted">{t('५ स्वतंत्र प्रश्न · गुण व उकल', '५ स्वतंत्र प्रश्न · अंक और हल')}</p><button className="outline" onClick={() => go('practice')}>{t('सराव करा', 'अभ्यास करें')} <Icon name="arrow"/></button></Card></div><div className="grid two"><Planner lang={lang} state={state} onOpen={go}/><Glossary lang={lang} topic={topic}/></div></>}
 {page === 'learn' && <LessonReader key={topic} lang={lang} topic={topic} state={state} onSave={setState} onChoose={setTopic} onPractice={() => go('practice')}/>}
 {page === 'ask' && <TutorView key={`${lang}-${topic}`} lang={lang} topic={topic} onChoose={setTopic} onLearn={() => go('learn')} onPractice={() => go('practice')}/>}
 {page === 'practice' && <>{picker}<Quiz key={topic} lang={lang} topic={topic} state={state} onSave={setState}/></>}
 {page === 'experiments' && <Experiment lang={lang}/>}
 {page === 'revise' && <>{picker}<Revision key={topic} lang={lang} topic={topic} state={state} onSave={setState}/></>}
 {page === 'progress' && <div className="grid two"><Evidence lang={lang} state={state}/><Planner lang={lang} state={state} onOpen={go}/></div>}
 {page === 'settings' && <Card title={t('स्वरूप आणि गोपनीयता', 'रूप और गोपनीयता')} icon="settings"><label className="toggle"><input type="checkbox" checked={dark} onChange={e => setDark(e.target.checked)}/>{t('गडद थीम', 'गहरा थीम')}</label><p>{t('या ब्राउझरमध्ये फक्त नमुना प्रगती आणि भाषा जतन होतात. खाती, वैयक्तिक माहिती किंवा AI संवाद जतन होत नाहीत.', 'इस ब्राउज़र में केवल नमूना प्रगति और भाषा सहेजी जाती हैं। खाते, व्यक्तिगत जानकारी या AI बातचीत नहीं सहेजी जाती।')}</p><button className="outline" onClick={() => setReset(true)}>{t('नमुना प्रगती रीसेट', 'नमूना प्रगति रीसेट')}</button>{reset && <div className="notice"><p>{t('सर्व स्थानिक नमुना प्रगती हटवायची?', 'सारी स्थानीय नमूना प्रगति हटाएँ?')}</p><div className="actions"><button onClick={() => { setState(fresh()); setReset(false); }}>{t('होय, हटवा', 'हाँ, हटाएँ')}</button><button className="outline" onClick={() => setReset(false)}>{t('रद्द', 'रद्द')}</button></div></div>}</Card>}
 <footer>JigyasaPath · जिज्ञासापथ · <a href="/welcome.html">About</a> · {t('मूळ शैक्षणिक नमुना, अधिकृत पाठ्यपुस्तक नाही.', 'मूल शैक्षिक नमूना, आधिकारिक पाठ्यपुस्तक नहीं।')}</footer></main></div><nav className="mobile" aria-label="Mobile navigation">{(['home', 'learn', 'ask', 'practice'] as Page[]).map(nav)}<button aria-expanded={more} onClick={() => setMore(!more)}><Icon name="more"/><span>{t('अधिक', 'अधिक')}</span></button></nav>{more && <nav className="more-menu" aria-label="More navigation">{(['experiments', 'revise', 'progress', 'settings'] as Page[]).map(nav)}</nav>}</div>;
}
