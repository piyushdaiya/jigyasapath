"""Real Chromium integration; exclusively synthetic fixtures, not teacher approval."""
import argparse
import json
from pathlib import Path
import tempfile
import threading
from playwright.sync_api import sync_playwright, expect
import review
from tutor.server import Server, smoke

VIEWPORTS=((1440,900),(390,844),(1440,1440))
QUESTIONS={
    'mr': [('linear','3x+2y=21; x-y=2','उत्तर: x = 5, y = 3'),('motion','54 km/h चालीचे m/s मध्ये रूपांतर करा','उत्तर: 15 m/s'),('chemistry','अज्ञात द्रावण निळा लिटमस लाल करते. ते आम्लीय की आम्लारीय?','आम्लीय'),('biology','मुळांपासून पानांकडे पाणी कोणती ऊती नेते?','झायलम')],
    'hi': [('linear','3x+2y=21; x-y=2','उत्तर: x = 5, y = 3'),('motion','54 km/h चाल को m/s में बदलिए','उत्तर: 15 m/s'),('chemistry','अज्ञात विलयन नीले लिटमस को लाल करता है। यह अम्लीय है या क्षारीय?','अम्लीय'),('biology','जड़ों से पत्तियों तक जल कौन सा ऊतक ले जाता है?','जाइलम')]
}

def require(ok,label):
    if not ok:
        raise RuntimeError(label)


def page_guard(context, allowed):
    errors=[];external=[]
    page=context.new_page()
    page.on('pageerror',lambda e:errors.append(str(e)))
    def route(r):
        if allowed(r.request.url):
            r.continue_()
        else:
            external.append(r.request.url.split('?',1)[0])
            r.abort()
    context.route('**/*',route)
    return page,errors,external


def layout(page):
    require(page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),'horizontal_overflow')


def student(browser,url,viewport,lang,screens):
    w,h=viewport
    ctx=browser.new_context(viewport={'width':w,'height':h})
    page,errors,external=page_guard(ctx,lambda u:u.startswith(url+'/') or u.startswith('data:'))
    page.goto(url+'/#/ask')
    page.get_by_role('button',name='मराठी' if lang=='mr' else 'हिन्दी',exact=True).click()
    expect(page.locator('html')).to_have_attribute('lang',lang)
    expect(page.locator('.stem-scope')).to_contain_text('POC')
    q=page.locator('#stem-question');ask=page.locator('.conversation button[type=submit]')
    expect(q).to_be_visible()
    ask.click()
    expect(page.locator('.conversation [role=status]')).to_be_visible()
    for topic,question,expected in QUESTIONS[lang]:
        page.locator(f'[data-topic="{topic}"]').click()
        expect(page.locator('.stem-samples button').first).to_be_visible()
        page.locator('.stem-samples button').first.click();expect(q).not_to_have_value('')
        q.fill(question)
        ask.click()
        expect(page.locator('.stem-result .tutor-message')).to_contain_text(expected)
        if topic in ('linear','motion'):
            expect(page.locator('.stem-answer')).to_contain_text(expected)
            expect(page.locator('.stem-steps')).not_to_be_empty()
        layout(page)
        page.screenshot(path=str(screens/f'{w}x{h}-student-{lang}-{topic}.png'),full_page=True)
    page.locator('[data-topic="linear"]').click()
    q.fill('x..=2');ask.click()
    expect(page.locator('.stem-result')).to_have_class('card stem-result limited')
    expect(page.locator('.stem-answer')).to_contain_text('उपलब्ध नाही' if lang=='mr' else 'उपलब्ध नहीं')
    page.screenshot(path=str(screens/f'{w}x{h}-student-{lang}-unsupported.png'),full_page=True)
    page.route('**/api/jp-poc/tutor',lambda r:r.abort())
    q.fill('2x=4');ask.click()
    expect(page.locator('.stem-answer')).to_contain_text('उपलब्ध नाही' if lang=='mr' else 'उपलब्ध नहीं')
    expect(page.locator('.stem-result .tutor-message')).to_have_count(0)
    page.screenshot(path=str(screens/f'{w}x{h}-student-{lang}-failure.png'),full_page=True)
    page.unroute('**/api/jp-poc/tutor')
    page.evaluate("""()=>{const f=window.fetch;window.fetch=(input,opts)=>String(input).endsWith('/api/jp-poc/tutor')?new Promise((resolve,reject)=>setTimeout(()=>f(input,opts).then(resolve,reject),700)):f(input,opts);}""")
    page.locator('.stem-result button').click()
    expect(page.locator('.stem-result [role=status]')).to_be_visible()
    expect(page.locator('.stem-answer')).to_contain_text('उत्तर: x = 2')
    # Explicit loopback-only private delivery. Verify no tutor answer persisted.
    require(page.evaluate("async()=>!((await navigator.serviceWorker.getRegistrations()).length)&&!(await caches.keys()).length"),'private_cache')
    require(page.evaluate("()=>![...Object.values(localStorage),...Object.values(sessionStorage)].some(v=>v.includes('3x+2y=21')||v.includes('x = 5, y = 3'))"),'private_question_storage')
    for route in ['/teacher/login','/teacher-mr.html','/review.html','/review-data.json','/api/teacher','/sw.js']:
        require(ctx.request.get(url+route).status==404,'teacher_or_sw_route_served')
    layout(page);require(not errors and not external,'student_browser_errors_or_external')
    ctx.close()
    return {'screen':'student','language':lang,'viewport':[w,h],'topics':4,'answer_first':True,'empty_loading_failure_retry_refusal':True,'teacher_paths_denied':True,'no_external_requests':True,'no_question_storage':True}


def assert_teacher_accessibility(page):
    result=page.evaluate("""() => {
        const controls=[...document.querySelectorAll('input,select,textarea')];
        const visible=e=>e.getClientRects().length>0;
        return {
            headings:[...document.querySelectorAll('h1,h2,h3')].filter(e=>visible(e)&&!e.textContent.trim()).length,
            unlabeled:controls.filter(e=>visible(e)&&![...e.labels].some(l=>l.textContent.trim())).length,
            mismatches:[...document.querySelectorAll('label[for]')].filter(e=>!e.control).length,
            csp:window.jpCspViolations,
            style:getComputedStyle(document.body).margin
        };
    }""")
    require(result=={'headings':0,'unlabeled':0,'mismatches':0,'csp':[],'style':'0px'},'teacher_accessibility_or_csp:'+str(result))


def teacher(browser,packets,viewport,lang,screens,temp):
    w,h=viewport;out=packets[lang];other=packets['hi' if lang=='mr' else 'mr']
    ctx=browser.new_context(viewport={'width':w,'height':h},accept_downloads=True)
    page,errors,external=page_guard(ctx,lambda u:u.startswith('file:') or u.startswith('data:') or u.startswith('blob:'))
    page.add_init_script("window.jpCspViolations=[]; document.addEventListener('securitypolicyviolation',e=>window.jpCspViolations.push(e.violatedDirective));")
    page.goto((out/'review.html').as_uri())
    expect(page.locator('html')).to_have_attribute('lang',lang)
    expect(page.locator('#progress-text')).to_contain_text('0 / 108')
    embedded=page.evaluate("JSON.parse(document.getElementById('data').textContent)")
    require(len(embedded['snapshot']['rows'])==108 and {r['language'] for r in embedded['snapshot']['rows']}=={lang},'mixed_language_packet')
    assert_teacher_accessibility(page)
    layout(page);page.screenshot(path=str(screens/f'{w}x{h}-teacher-{lang}.png'),full_page=True)
    page.locator('#alias').fill('SYNTHETIC_UI_FIXTURE')
    page.locator('#competent').check();page.locator('#independent').check()
    for i in range(4):page.locator('#ratings select').nth(i).select_option('2' if i<3 else 'true')
    page.locator('#notes').fill('SYNTHETIC_UI_FIXTURE')
    expect(page.locator('#progress-text')).to_contain_text('1 / 108')
    with page.expect_download() as dl:page.locator('#export').click()
    receipt=temp/f'{w}x{h}-{lang}-fixture-review.json';dl.value.save_as(receipt)
    data=review.read(receipt)
    summary=review.score(embedded['snapshot'],data)
    require(summary['missing']==107 and summary['reviewer_attestations_present'],'fixture_rating_or_review_roundtrip')
    page.reload();expect(page.locator('#progress-text')).to_contain_text('0 / 108')
    page.locator('#import').set_input_files(str(receipt));expect(page.locator('#alias')).to_have_value('SYNTHETIC_UI_FIXTURE')
    expect(page.locator('#progress-text')).to_contain_text('1 / 108')
    page.locator('#import').set_input_files(str(other/'review-template.json'));expect(page.locator('#status')).to_have_text(embedded['text']['rejected'])
    tampered=temp/f'{w}x{h}-{lang}-tampered.json';data['snapshot_sha256']='wrong';review.write(tampered,data)
    page.locator('#import').set_input_files(str(tampered));expect(page.locator('#status')).to_have_text(embedded['text']['rejected'])
    expect(page.locator('#progress-text')).to_contain_text('1 / 108')
    page.locator('#challenge-tab').click();expect(page.locator('#challenge-slots article')).to_have_count(8)
    assert_teacher_accessibility(page)
    layout(page);page.screenshot(path=str(screens/f'{w}x{h}-teacher-{lang}-challenge.png'),full_page=True)
    # These synthetic inputs are not independent teacher-authored questions.
    for i in range(8):
        slot=page.locator('#challenge-slots article').nth(i)
        slot.locator('textarea').nth(0).fill(f'SYNTHETIC_BROWSER_QUESTION_{lang}_{i}')
        slot.locator('textarea').nth(1).fill('SYNTHETIC_BROWSER_REFERENCE')
    page.locator('#challenge-attestation').check()
    with page.expect_download() as dl:page.locator('#export-challenge').click()
    path=temp/f'{w}x{h}-{lang}-fixture-challenge.json';dl.value.save_as(path)
    d=review.read(path);expanded=temp/f'{w}x{h}-{lang}-expanded'
    review.prepare(lang,expanded,d,review.read(receipt))
    page.goto((expanded/'review.html').as_uri())
    expect(page.locator('#progress-text')).to_contain_text('1 / 116')
    expect(page.locator('#challenge-tab')).to_be_hidden()
    require(page.evaluate("JSON.parse(document.getElementById('data').textContent).snapshot.rows.length") == 116,'expanded_inventory')
    assert_teacher_accessibility(page)
    layout(page);require(not errors and not external,'teacher_browser_errors_or_external')
    ctx.close()
    return {'screen':'teacher','language':lang,'viewport':[w,h],'base_cases':108,'expanded_cases':116,'challenge_slots':8,'same_language_resume':True,'wrong_language_and_tampered_rejection':True,'fixture_only':True,'no_external_requests':True}


def run(dist,out):
    out=Path(out).absolute()
    if out.resolve()!=out or not out.is_dir():
        raise ValueError('private_evidence_directory_required')
    screens=out/'screens';screens.mkdir(exist_ok=False)
    with tempfile.TemporaryDirectory(prefix='jp-stem-fixture-') as t, Server(dist) as server:
        temp=Path(t);packets={l:temp/l for l in review.LANGUAGES}
        for l,p in packets.items():review.prepare(l,p)
        worker=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.02});worker.start()
        try:
            url=f'http://127.0.0.1:{server.server_port}';smoke(url)
            results=[]
            with sync_playwright() as pw:
                browser=pw.chromium.launch()
                for viewport in VIEWPORTS:
                    for l in review.LANGUAGES:
                        results.append(student(browser,url,viewport,l,screens))
                        results.append(teacher(browser,packets,viewport,l,screens,temp))
                browser.close()
        finally:
            server.shutdown();worker.join()
    result={'status':'PASS_R32_R2_REAL_BROWSER_FIXTURE','scenarios':results,'screenshots':len(list(screens.glob('*.png'))),'scope':'Synthetic browser interaction checks; not visual or educator approval.'}
    review.write(out/'browser-result.json',result)
    print('PASS_R32_R2_REAL_BROWSER_FIXTURE=12')


if __name__=='__main__':
    argparse.ArgumentParser(description=__doc__).parse_args()
    out=review.REPO/'.jp-evidence/stem'
    run(out/'private-dist',out)
