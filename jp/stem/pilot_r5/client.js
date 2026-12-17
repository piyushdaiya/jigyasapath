// Integrated teacher controls. All permissions and rubric validation are server-side.
export function bindTeacher(doc, state, transport, reload) {
    const el=id=>doc.getElementById(id);
    const buttons=['export','export-challenge','submit-final'].map(el);
    let busy=false;
    const say=text=>{el('status').textContent=text;};
    const language=state.language;
    const mr=language==='mr';
    const messages={
        saved:mr?'मसुदा जतन झाला.':'मसौदा सहेजा गया।',
        stale:mr?'दुसऱ्या सत्रात बदल झाला. पृष्ठ पुन्हा उघडा.':'दूसरे सत्र में बदलाव हुआ। पृष्ठ फिर खोलें।',
        failed:mr?'सादरीकरण नाकारले. मूल्यांकन, साक्ष व प्रश्न तपासा.':'प्रस्तुति अस्वीकृत। मूल्यांकन, प्रमाणन और प्रश्न जाँचें।',
        expired:mr?'सत्र संपले. पुन्हा प्रवेश करा.':'सत्र समाप्त। फिर प्रवेश करें।',
    };
    const setBusy=value=>{
        busy=value;
        for(const b of buttons)b.disabled=value;
    };
    async function act(action){
        if(busy || state.submitted)return;
        setBusy(true);
        try {
            const response=await transport('/api/teacher/'+action,{
                revision:state.revision,review:state.getReview(),challenge:state.getChallenge()
            });
            if(response.status===401 || response.status===403){say(messages.expired);return;}
            if(response.status===409){say(messages.stale);return;}
            if(!response.ok){say(messages.failed);return;}
            const result=await response.json();
            if(!Number.isInteger(result.revision)||result.revision!==state.revision+1)throw Error('revision');
            state.revision=result.revision;
            if(action==='save'){say(messages.saved);}
            else {state.submitted=true;setBusy(true);reload();}
        }catch{say(messages.failed);}
        finally{if(!state.submitted)setBusy(false);}
    }
    el('alias').readOnly=true;
    el('import').disabled=true;
    el('import').closest('label').hidden=true;
    el('export').onclick=()=>act('save');
    el('export-challenge').onclick=()=>act('challenge');
    el('submit-final').onclick=()=>act('submit');
    el('submit-final').hidden=!!state.getChallenge()||state.submitted;
    if(state.submitted){
        // Server also enforces final immutability.
        for(const input of doc.querySelectorAll('input,textarea,select,button')){
            if(input.id!=='pilot-logout')input.disabled=true;
        }
    }
    return act;
}
export function postJSON(url,data){
    return fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data),credentials:'same-origin',cache:'no-store',redirect:'error'});
}
export function revalidateOnBack(page){
    page.addEventListener('pageshow',event=>{if(event.persisted)page.location.reload();});
}
