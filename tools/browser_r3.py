"""Fresh browser evidence; no automatic baseline acceptance."""
import hashlib
import json
import os
import platform
import signal
import subprocess
import time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.jp-evidence' / 'screens'
URL = 'http://127.0.0.1:4173/'
SCREENS = ('home','learn','ask','practice','experiments','revise','progress','settings')
VIEWPORTS = ((1440,1000),(768,1024),(390,844),(360,800),(344,882))
NAMES = {'mr':('नमस्कार! आज काय शिकूया?','अभ्यासक्रम','AI ट्यूटर','सराव','प्रयोग','पुनरावृत्ती','प्रगती','सेटिंग्ज'), 'hi':('नमस्कार! आज क्या सीखें?','पाठ्यक्रम','AI शिक्षक','अभ्यास','प्रयोग','दोहराएँ','प्रगति','सेटिंग्स')}

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def wait(process):
    for _ in range(120):
        if process.poll() is not None:
            raise RuntimeError('preview exited')
        try:
            with urlopen(URL,timeout=1) as r:
                if r.status == 200:
                    return
        except OSError:
            time.sleep(.25)
    raise RuntimeError('preview unavailable')

def route(page, name, lang):
    page.goto(URL + '#/' + name)
    expect(page.get_by_role('heading',level=1)).to_have_text(NAMES[lang][SCREENS.index(name)])
    page.evaluate('document.fonts.ready')

def click(page, name):
    page.locator('main').get_by_role('button',name=name,exact=True).click()

def capture(page, path):
    page.screenshot(path=str(path),full_page=True,animations='disabled',caret='hide')

def visual_inventory(environment):
    expected={f'{w}-{lang}-{theme}-{screen}.png' for w,_ in VIEWPORTS for lang in ('mr','hi') for theme in ('light','dark') for screen in SCREENS}
    actual={p.name for p in OUT.glob('*.png')}
    if expected != actual:
        raise RuntimeError(f'visual inventory mismatch: {len(actual)} vs {len(expected)}')
    return {'schema':1,'approval':'CANDIDATE_ONLY','environment':environment,'images':{n:digest(OUT/n) for n in sorted(expected)}}

def check_baseline(candidate, browser):
    base=ROOT/'docs/design/browser-r3'
    manifest=base/'manifest.json'
    if not manifest.exists():
        print('VISUAL_BASELINE=CANDIDATE_ONLY')
        return
    data=json.loads(manifest.read_text())
    if data.get('approval')!='OWNER_APPROVED' or set(data['images'])!=set(candidate['images']):
        raise RuntimeError('approved reference inventory mismatch')
    if {p.name for p in base.glob('*.png')}!=set(data['images']):
        raise RuntimeError('approved reference extra or missing files')
    for name,sha in data['images'].items():
        if (base/name).is_symlink() or digest(base/name)!=sha:
            raise RuntimeError('approved reference hash mismatch: '+name)
    if data['environment']!=candidate['environment']:
        print('VISUAL_COMPARISON=DIFFERENT_ENVIRONMENT_REVIEW_REQUIRED; historical reference integrity PASS')
        return
    changes=[name for name,sha in data['images'].items() if candidate['images'][name]!=sha]
    if changes:
        from visual_raster_policy import check_candidate
        results = check_candidate(browser, base, OUT, data, candidate, base/'raster-variance-policy.json')
        receipt = {'status':'PASS_EVIDENCE_BOUND_BROWSER_GOLDENS','exact_pngs':len(data['images'])-len(changes),
                   'registered_variant_pngs':sum(1 for n in changes if results[n]['different_pixels']-results[n]['owner_exception_pixels']-results[n]['rounding_pixels']-results[n]['canonical_language_pair_pixels']>0),
                   'owner_exception_pngs':sum(1 for n in changes if results[n]['owner_exception_pixels']>0),
                   'nonexact_pngs':len(changes),'owner_exception_pixels':sum(x['owner_exception_pixels'] for x in results.values()),
                   'rounding_pngs':sum(1 for n in changes if results[n]['rounding_pixels']>0),'rounding_pixels':sum(x['rounding_pixels'] for x in results.values()),
                   'canonical_language_pair_pixels':sum(x['canonical_language_pair_pixels'] for x in results.values()),'images':results,
                   'policy_sha256':digest(base/'raster-variance-policy.json')}
        (OUT.parent/'visual-raster-result.json').write_text(json.dumps(receipt,indent=2)+'\n')
        print('PASS_EVIDENCE_BOUND_BROWSER_GOLDENS='+str(len(data['images'])))
        print('JP_OWNER_EXACT_RASTER_EXCEPTION_PIXELS='+str(receipt['owner_exception_pixels']))
        print('JP_BOUNDED_RASTER_ROUNDING_PIXELS='+str(receipt['rounding_pixels']))
        print('JP_REVERSED_CANONICAL_LANGUAGE_PAIR_PIXELS='+str(receipt['canonical_language_pair_pixels']))
        return
    print('PASS_EXACT_BROWSER_GOLDENS')

def wait_for_controller(page):
    # CDP evaluation with an explicit function; no in-page string eval under CSP.
    deadline=time.monotonic()+30
    while time.monotonic()<deadline:
        if page.evaluate('() => navigator.serviceWorker.controller !== null'):
            return
        time.sleep(.1)
    raise RuntimeError('service worker did not control page within 30 seconds')

def functional(browser):
    context=browser.new_context(viewport={'width':390,'height':844},service_workers='allow')
    page=context.new_page()
    errors=[]
    outgoing=[]
    page.on('pageerror',lambda error: errors.append(str(error)))
    page.on('request',lambda r: outgoing.append(r.url) if not r.url.startswith(URL) and not r.url.startswith('data:') else None)
    page.goto(URL)
    expect(page.get_by_role('heading',level=1)).to_have_text(NAMES['mr'][0])
    page.locator('.subject.math').click()
    click(page,'समजले · पुढे');click(page,'समजले · पुढे');click(page,'सूचना');click(page,'उकल');click(page,'धडा पूर्ण करा')
    expect(page.locator('main [role=status]')).to_contain_text('धडा पूर्ण')
    route(page,'practice','mr')
    expect(page.locator('main').get_by_role('button',name='उत्तर तपासा')).to_be_disabled()
    for i,key in enumerate((2,1,0,3,1)):
        page.locator('fieldset').nth(i).get_by_role('radio').nth(key).check()
    click(page,'उत्तर तपासा');expect(page.locator('main [role=status]')).to_have_text('5/5 बरोबर')
    route(page,'revise','mr');click(page,'उत्तर पहा');click(page,'चांगले');click(page,'उत्तर पहा')
    expect(page.locator('main')).to_contain_text('पुढील उजळणी')
    route(page,'ask','mr');click(page,'नमुना प्रश्न');click(page,'विचारा');expect(page.locator('.exchange')).to_have_count(1)
    click(page,'उदाहरण द्या');expect(page.locator('.exchange')).to_have_count(2)
    click(page,'संवाद साफ करा');expect(page.locator('.exchange')).to_have_count(0)
    route(page,'experiments','mr');page.locator('input[type=range]').first.press('Home');
    for _ in range(20):page.locator('input[type=range]').first.press('ArrowRight')
    expect(page.locator('.formula')).to_contain_text('10 m/s²')
    route(page,'progress','mr');expect(page.locator('.evidence')).to_contain_text('1/2');expect(page.locator('.evidence')).to_contain_text('5/5')
    page.locator('select').select_option('15');assert page.locator('.task').count()>=1
    for screen in ('experiments','revise','progress','settings'):
        page.locator('.mobile button[aria-expanded]').click();page.locator(f'.more-menu [data-page="{screen}"]').click()
        expect(page.get_by_role('heading',level=1)).to_have_text(NAMES['mr'][SCREENS.index(screen)])
    page.get_by_role('checkbox').check();expect(page.locator('html')).to_have_attribute('data-theme','dark')
    # Initial online navigation is required before a static shell can work offline.
    wait_for_controller(page)
    context.set_offline(True)
    page.reload();expect(page.get_by_role('heading',level=1)).to_have_text(NAMES['mr'][-1]);expect(page.get_by_role('checkbox')).to_be_checked()
    route(page,'progress','mr');expect(page.locator('.evidence')).to_contain_text('5/5')
    route(page,'ask','mr');click(page,'नमुना प्रश्न');click(page,'विचारा');expect(page.locator('.exchange')).to_have_count(1)
    keys=page.evaluate("async()=>{const all=await caches.keys();const paths=[];for(const key of all.filter(x=>x.startsWith('jp-public-static-'))){for(const request of await (await caches.open(key)).keys()) paths.push(new URL(request.url).pathname)}return paths}")
    assert keys and not any('/api/' in x for x in keys),keys
    for path in ('welcome.html','welcome'):
        page.goto(URL+path);expect(page.locator('h1')).to_contain_text('आपल्या भाषेत')
        page.locator('a.start').click();expect(page.locator('h1')).to_have_text(NAMES['mr'][0])
    page.goto(URL+'index.html');expect(page.locator('h1')).to_have_text(NAMES['mr'][0])
    context.set_offline(False)
    route(page,'settings','mr');click(page,'नमुना प्रगती रीसेट');click(page,'होय, हटवा')
    route(page,'progress','mr');expect(page.locator('.evidence')).to_contain_text('0/2')
    page.goto(URL+'welcome.html');expect(page.locator('h1')).to_contain_text('आपल्या भाषेत');page.locator('a.start').click();expect(page.locator('h1')).to_have_text(NAMES['mr'][0])
    assert not errors and not outgoing,(errors,outgoing)
    context.close()
    print('PASS_R3_FUNCTIONAL_OFFLINE_RELOAD_RESET')

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    for path in OUT.glob('*.png'):
        path.unlink()
    try:
        with urlopen(URL,timeout=1):
            raise RuntimeError('preview port already in use')
    except OSError:
        pass
    proc=subprocess.Popen(['npm','run','preview'],cwd=ROOT,start_new_session=True)
    violations=[]
    try:
        wait(proc)
        with sync_playwright() as p:
            browser=p.chromium.launch()
            environment={'os':platform.system(),'architecture':platform.machine(),'browser':browser.version,'lock_sha256':digest(ROOT/'package-lock.json'),'viewport':list(map(list,VIEWPORTS))}
            for width,height in VIEWPORTS:
                for lang in ('mr','hi'):
                    context=browser.new_context(viewport={'width':width,'height':height},device_scale_factor=1,service_workers='block')
                    page=context.new_page()
                    errors=[]
                    page.on('pageerror',lambda error:errors.append(str(error)))
                    page.goto(URL)
                    page.get_by_role('button',name='मराठी' if lang=='mr' else 'हिन्दी',exact=True).click()
                    for theme in ('light','dark'):
                        route(page,'settings',lang)
                        checkbox=page.get_by_role('checkbox')
                        if theme=='dark':checkbox.check()
                        else:checkbox.uncheck()
                        expect(page.locator('html')).to_have_attribute('data-theme',theme)
                        for screen in SCREENS:
                            route(page,screen,lang)
                            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'),(width,lang,theme,screen)
                            capture(page,OUT/f'{width}-{lang}-{theme}-{screen}.png')
                            if width in (1440,390):
                                if not page.evaluate('typeof window.axe !== "undefined"'):
                                    page.add_script_tag(path=str(ROOT/'node_modules/axe-core/axe.min.js'))
                                result=page.evaluate("async()=>{const r=await axe.run({runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa','wcag22aa']}});return r.violations.map(x=>({id:x.id,impact:x.impact,nodes:x.nodes.map(n=>n.target)}))}")
                                if result:violations.append({'width':width,'lang':lang,'theme':theme,'screen':screen,'violations':result})
                    assert not errors,errors
                    context.close()
            candidate=visual_inventory(environment)
            (OUT.parent/'visual-candidate.json').write_text(json.dumps(candidate,indent=2)+'\n')
            (OUT.parent/'accessibility.json').write_text(json.dumps(violations,ensure_ascii=False,indent=2)+'\n')
            check_baseline(candidate, browser)
            functional(browser)
            browser.close()
        print('PASS_R3_BROWSER_SCREEN_INVENTORY=160')
        if violations:
            raise RuntimeError('automated accessibility violations: see .jp-evidence/accessibility.json')
        print('PASS_R3_AUTOMATED_ACCESSIBILITY; manual assessment remains')
    finally:
        if proc.poll() is None:os.killpg(proc.pid,signal.SIGTERM)
        try:proc.wait(timeout=5)
        except subprocess.TimeoutExpired:os.killpg(proc.pid,signal.SIGKILL);proc.wait()

if __name__=='__main__':main()
