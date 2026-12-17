export type PocLang = 'mr' | 'hi';
export type PocTopic = 'linear' | 'motion' | 'chemistry' | 'biology';
export type PocReply = {answer:string; route:'deterministic'|'unsupported'; model_calls:0; mode:'private-poc'; examples:string[]};
export function parseReply(x: unknown): PocReply {
    if (typeof x !== 'object' || x === null) throw new Error('reply');
    const r = x as Record<string,unknown>;
    if (r.mode !== 'private-poc' || r.model_calls !== 0 || (r.route !== 'deterministic' && r.route !== 'unsupported') || typeof r.answer !== 'string' || !r.answer.trim() || r.answer.length > 8000 || !Array.isArray(r.examples) || r.examples.length > 12 || !r.examples.every(v => typeof v === 'string' && v.length <= 1000)) throw new Error('reply');
    return r as PocReply;
}
export async function requestTutor(language:PocLang, topic:PocTopic, question:string, signal:AbortSignal):Promise<PocReply> {
    if (!question.trim() || question.length > 1000) throw new Error('question');
    const response=await fetch('/api/jp-poc/tutor',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({language,topic,question}),credentials:'same-origin',cache:'no-store',redirect:'error',signal});
    if (!response.ok) throw new Error('request');
    return parseReply(await response.json());
}
export function readExamples(x:unknown,l:PocLang,t:PocTopic):string[] {
    if (typeof x !== 'object' || x === null) throw new Error('examples');
    const group=(x as Record<string,unknown>)[l];
    if (typeof group !== 'object' || group === null) throw new Error('examples');
    const items=(group as Record<string,unknown>)[t];
    if (!Array.isArray(items) || items.length>12 || !items.every(v=>typeof v==='string' && v.length<=1000)) throw new Error('examples');
    return items;
}
