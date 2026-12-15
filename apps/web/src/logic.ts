export type Lang = 'mr' | 'hi';
export type Topic = 'motion' | 'linear';
export type Page = 'home' | 'learn' | 'ask' | 'practice' | 'experiments' | 'revise' | 'progress' | 'settings';
export const pages: Page[] = ['home','learn','ask','practice','experiments','revise','progress','settings'];
export const bilingual = (lang:Lang, mr:string, hi:string) => lang === 'mr' ? mr : hi;
export function acceleration(force:number,mass:number):number {
  if (!Number.isFinite(force) || !Number.isFinite(mass) || mass <= 0 || Math.abs(force)>1000 || mass>1000) throw new Error('invalid numbers');
  return Math.round(force/mass*1e6)/1e6;
}
export function validateQuestion(q:string):string {
  const clean=q.trim(); if(!clean || clean.length>1000) throw new Error('invalid question'); return clean;
}
export function checkAnswer(topic:Topic, value:string):boolean {const clean=value.trim().replace(/[०-९]/g,d=>String(d.charCodeAt(0)-0x966));return /^\d+(?:\.\d+)?$/.test(clean) && Number(clean)===(topic==='motion'?5:4);}
export function progress(done:Topic[]):number {return Math.round(new Set(done.filter(x=>x==='motion'||x==='linear')).size/2*100);}
export function route(hash:string):Page {const p=hash.replace(/^#\/?/,'') as Page; return pages.includes(p)?p:'home';}
export function readPreference(value:string|null):Lang {return value==='hi'?'hi':'mr';}
export function lesson(lang:Lang,topic:Topic) {
  if(topic==='motion') return {title:bilingual(lang,'गतीचे नियम','गति के नियम'),en:'Laws of motion',body:bilingual(lang,'वस्तूवर कार्य करणारे परिणामी बल हे वस्तुमान आणि त्वरण यांच्या गुणाकाराइतके असते.','किसी वस्तु पर लगने वाला परिणामी बल उसके द्रव्यमान और त्वरण के गुणनफल के बराबर होता है।'),formula:'F = m × a',question:bilingual(lang,'2 kg वस्तूवर 10 N बल कार्य करते. त्वरण किती?','2 kg की वस्तु पर 10 N बल लगता है। त्वरण कितना है?'),hint:bilingual(lang,'बलाला वस्तुमानाने भागा.','बल को द्रव्यमान से भाग दें।'),solution:'a = 10 ÷ 2 = 5 m/s²',terms:[['Force','बल'],['Mass',bilingual(lang,'वस्तुमान','द्रव्यमान')],['Acceleration','त्वरण']]};
  return {title:bilingual(lang,'एकचल समीकरण','एक चर वाला समीकरण'),en:'Linear equation',body:bilingual(lang,'समीकरणाच्या दोन्ही बाजूंवर समान क्रिया करून चलाचे मूल्य शोधा.','समीकरण के दोनों पक्षों पर समान क्रिया करके चर का मान ज्ञात करें।'),formula:'2x + 3 = 11',question:bilingual(lang,'2x + 3 = 11 असल्यास x किती?','2x + 3 = 11 में x का मान क्या है?'),hint:bilingual(lang,'दोन्ही बाजूंमधून 3 वजा करा, नंतर 2 ने भागा.','दोनों पक्षों से 3 घटाएँ, फिर 2 से भाग दें।'),solution:'2x = 8 → x = 4',terms:[['Equation','समीकरण'],['Variable','चल'],['Solution',bilingual(lang,'उकल','हल')]]};
}
