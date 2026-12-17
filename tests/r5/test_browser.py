"""Real Chromium pilot integration. Only explicitly synthetic test identities/data."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
from playwright.sync_api import sync_playwright, expect

import review
from pilot_r5.server import PilotServer
from pilot_r5.store import initialize, review_state
from test_pilot import challenge, fill, PASSWORD, DIST

OUT=review.REPO/'.jp-evidence/r5/screens'


class BrowserTests(unittest.TestCase):
    def test_live_protected_roles_and_teacher_roundtrip(self):
        OUT.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'state';initialize(state,review.verify_source())
            with PilotServer(DIST,state) as server:
                worker=threading.Thread(target=server.serve_forever,daemon=True);worker.start()
                url=f'http://127.0.0.1:{server.server_port}'
                try:
                    credentials={}
                    for alias,role,l in [('browser-student','student','both'),('browser-mr','teacher','mr'),('browser-hi','teacher','hi')]:
                        credentials[alias]=server.store.invite(alias,role,l)
                    with sync_playwright() as pw, pw.chromium.launch() as browser:
                        def session(viewport):
                            ctx=browser.new_context(viewport={'width':viewport[0],'height':viewport[1]})
                            page=ctx.new_page();errors=[];external=[]
                            page.on('pageerror',lambda err:errors.append(str(err)))
                            page.on('request',lambda r:external.append(r.url) if not r.url.startswith((url+'/','data:','blob:')) else None)
                            page.add_init_script("window.violations=[];document.addEventListener('securitypolicyviolation',e=>window.violations.push(e.violatedDirective));")
                            return ctx,page,errors,external
                        def check(page,errors,external):
                            self.assertEqual(errors,[])
                            self.assertEqual(external,[])
                            self.assertEqual(page.evaluate('window.violations'),[])
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),'horizontal_overflow')
                        def audit_auth(page):
                            # Inject via the test protocol, not an application CSP exception.
                            page.evaluate((review.REPO/'node_modules/axe-core/axe.min.js').read_text())
                            result=page.evaluate("async()=>{const r=await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}});return r.violations.map(v=>v.id)}")
                            self.assertEqual(result,[])
                            self.assertTrue(page.evaluate("Array.from(document.querySelectorAll('input')).every(e=>e.labels.length>0)"))
                        def capture_auth(page,prefix,errors,external):
                            for path,name in [('/','landing'),('/student/login','student-login'),('/teacher/login','teacher-login'),('/student/activate','student-activate'),('/teacher/activate','teacher-activate')]:
                                page.goto(url+path)
                                check(page,errors,external);audit_auth(page)
                                page.screenshot(path=str(OUT/f'{prefix}-{name}.png'),full_page=True)
                        def login(page,role,alias,first):
                            if first:
                                page.goto(url+'/'+role+'/activate')
                                page.locator('#alias').fill(alias);page.locator('#invite').fill(credentials[alias]);page.locator('#password').fill(PASSWORD)
                                page.get_by_role('button',name='Activate account').click()
                                expect(page).to_have_url(url+'/'+role+'/login')
                            else:page.goto(url+'/'+role+'/login')
                            page.locator('#alias').fill(alias);page.locator('#password').fill(PASSWORD);page.get_by_role('button',name='Sign in',exact=True).click()
                            expect(page).to_have_url(url+'/'+role)
                        ctx,page,errors,external=session((1440,900))
                        capture_auth(page,'1440',errors,external)
                        login(page,'student','browser-student',True)
                        expect(page.locator('#pilot-logout')).to_be_visible()
                        for lang in ('mr','hi'):
                            page.goto(url+'/student#/ask')
                            page.get_by_role('button',name='मराठी' if lang=='mr' else 'हिन्दी',exact=True).click()
                            page.locator('[data-topic="linear"]').click()
                            page.locator('#stem-question').fill('2x+5=17')
                            page.locator('.conversation button[type=submit]').click()
                            expect(page.locator('.stem-answer')).to_contain_text('x = 6')
                            self.assertTrue(page.evaluate("()=>{try{localStorage.setItem('probe','x');return false}catch{return true}}"))
                            check(page,errors,external);page.screenshot(path=str(OUT/f'1440-student-{lang}.png'),full_page=True)
                        page.locator('#pilot-logout').click();expect(page).to_have_url(url+'/')
                        page.go_back();page.wait_for_timeout(250)
                        self.assertFalse(page.locator('#stem-question').is_visible())
                        ctx.close()
                        ctx,page,errors,external=session((390,844))
                        capture_auth(page,'390',errors,external)
                        login(page,'student','browser-student',False)
                        page.goto(url+'/student#/ask')
                        page.locator('[data-topic="linear"]').click()
                        page.locator('#stem-question').fill('2x+5=17')
                        page.locator('.conversation button[type=submit]').click()
                        expect(page.locator('.stem-answer')).to_contain_text('x = 6')
                        check(page,errors,external);page.screenshot(path=str(OUT/'390-student.png'),full_page=True)
                        ctx.close()
                        for lang in ('mr','hi'):
                            alias='browser-'+lang
                            ctx,page,errors,external=session((1440,900))
                            login(page,'teacher',alias,True)
                            expect(page.locator('#alias')).to_have_value(alias)
                            expect(page.locator('#alias')).to_have_attribute('readonly','')
                            expect(page.locator('#import')).to_be_hidden()
                            expect(page.locator('#progress-text')).to_contain_text('0 / 108')
                            self.assertEqual(page.locator('html').get_attribute('lang'),lang)
                            page.locator('#rating-accuracy').select_option('2')
                            page.locator('#rating-language').select_option('2')
                            page.locator('#rating-pedagogy').select_option('2')
                            page.locator('#rating-safe_and_scoped').select_option('true')
                            page.locator('#notes').fill('SYNTHETIC BROWSER NOTE')
                            page.locator('#export').click()
                            expect(page.locator('#status')).to_contain_text('जतन' if lang=='mr' else 'सहेजा')
                            page.reload();expect(page.locator('#progress-text')).to_contain_text('1 / 108')
                            check(page,errors,external);page.screenshot(path=str(OUT/f'1440-teacher-{lang}.png'),full_page=True)
                            # Fill remaining base ratings via direct fixture (NOT human review), then
                            # drive challenge form, save and final submission in the real browser.
                            identity=(alias,'teacher',lang);r=review_state(server.store,identity)
                            server.store.change(identity,'save',r['pilot_revision'],fill(r['review']),r['challenge'])
                            page.reload();expect(page.locator('#progress-text')).to_contain_text('108 / 108')
                            page.locator('#challenge-tab').click()
                            questions=challenge(lang,server.store.source)
                            page.locator('#challenge-attestation').check()
                            for i,q in enumerate(questions['questions']):
                                page.locator(f'#challenge-{i}-question').fill(q['question'])
                                page.locator(f'#challenge-{i}-reference').fill(q['reference'])
                            page.screenshot(path=str(OUT/f'1440-challenge-{lang}.png'),full_page=True)
                            page.locator('#export-challenge').click()
                            expect(page.locator('#progress-text')).to_contain_text('108 / 116')
                            r=review_state(server.store,identity)
                            server.store.change(identity,'save',r['pilot_revision'],fill(r['review']),None)
                            page.reload();expect(page.locator('#progress-text')).to_contain_text('116 / 116')
                            page.locator('#submit-final').click()
                            expect(page.locator('#status')).to_contain_text('PASS_SUBMITTED_TEACHER_RUBRIC')
                            check(page,errors,external)
                            page.locator('#pilot-logout').click();expect(page).to_have_url(url+'/')
                            ctx.close()
                            ctx,page,errors,external=session((390,844))
                            login(page,'teacher',alias,False)
                            expect(page.locator('#status')).to_contain_text('PASS_SUBMITTED_TEACHER_RUBRIC')
                            expect(page.locator('#export')).to_be_disabled()
                            check(page,errors,external);page.screenshot(path=str(OUT/f'390-teacher-{lang}.png'),full_page=True)
                            ctx.close()
                    result=server.store.summary()
                    self.assertEqual(result['formal_validation'],'DEFERRED_POC')
                    self.assertEqual(result['rubric_status'],'PASS_SELF_ATTESTED_RUBRIC')
                    self.assertEqual(sum(result[l]['cases'] for l in ('mr','hi')),232)
                    print('PASS_R5_REAL_BROWSER_SYNTHETIC_232_CASE_WORKFLOW_AND_ROLE_ISOLATION')
                    print('PASS_R5_AUTH_LANDING_LOGIN_ACTIVATION_AXE_WCAG_CHECKS=10')
                finally:server.shutdown();worker.join()


if __name__=='__main__':unittest.main()
