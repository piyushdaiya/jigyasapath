"""Real private loopback browser exercise, isolated synthetic state."""
import os
from pathlib import Path
import tempfile
import threading
import unittest

from playwright.sync_api import sync_playwright, expect
import review
from pilot_r6.server import ManagedServer
from pilot_r6.store import initialize


class BrowserTests(unittest.TestCase):
    def test_integrated_admin_student_teacher(self):
        out=review.REPO/'.jp-evidence/r6/screens'
        out.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp)/'state'
            initialize(state,review.verify_source())
            with ManagedServer(review.REPO/'.jp-evidence/stem/private-dist',state) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True)
                thread.start()
                url=f'http://127.0.0.1:{server.server_port}'
                try:
                    with sync_playwright() as pw,pw.chromium.launch() as browser:
                        failures=[]
                        def context(width=1440):
                            ctx=browser.new_context(viewport={'width':width,'height':900})
                            page=ctx.new_page()
                            page.on('pageerror',lambda err:failures.append(str(err)))
                            page.on('request',lambda r:failures.append('external request') if not r.url.startswith((url+'/','data:','blob:')) else None)
                            return ctx,page
                        def check(page,name):
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),name)
                            page.evaluate("document.fonts.ready")
                            page.evaluate((review.REPO/'node_modules/axe-core/axe.min.js').read_text())
                            defects=page.evaluate("""async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>({id:v.id,nodes:v.nodes.map(n=>n.target)}))""")
                            self.assertEqual(defects,[],name)
                            page.screenshot(path=str(out/(name+'.png')),full_page=True)
                        def login(page,role,fixture,bootstrap=False):
                            ticket=server.store.fixture_ticket(fixture,bootstrap)
                            page.goto(url+'/'+role+'/login')
                            page.locator('#ticket').fill(ticket)
                            page.get_by_role('button',name='Continue as '+('administrator' if role=='admin' else role)).click()
                            expect(page).to_have_url(url+'/')
                        admin,ap=context()
                        ap.goto(url+'/')
                        check(ap,'1440-landing')
                        for role in ('student','teacher','admin'):
                            ap.goto(url+'/'+role+'/login')
                            check(ap,'1440-'+role+'-login')
                        login(ap,'admin','operator-fixture',True)
                        expect(ap.get_by_role('heading',name='Administration',exact=True)).to_be_visible()
                        check(ap,'1440-admin')
                        ap.get_by_role('link',name='Enrollment codes',exact=True).click()
                        ap.locator('#label').fill('Standard 9 demo')
                        ap.locator('#quota').select_option('5')
                        ap.get_by_role('button',name='Generate code').click()
                        code=ap.locator('.notice.success strong').inner_text()
                        self.assertEqual(len(code),43)
                        ap.get_by_role('link',name='Return to enrollment codes').click()
                        self.assertNotIn(code,ap.locator('body').inner_text())
                        check(ap,'1440-codes')
                        learner,lp=context(390)
                        login(lp,'student','learner-fixture')
                        lp.get_by_role('link',name='Student enrollment').click()
                        check(lp,'390-enrollment')
                        lp.locator('#code').fill(code)
                        lp.locator('#alias').fill('learner-demo')
                        lp.locator('input[name=confirm]').check()
                        lp.get_by_role('button',name='Complete enrollment').click()
                        expect(lp.get_by_role('heading',name='learner-demo')).to_be_visible()
                        self.assertEqual(lp.request.get(url+'/admin/overview').status,403)
                        self.assertEqual(lp.request.get(url+'/teacher').status,403)
                        lp.goto(url+'/student#/ask')
                        for language in ('मराठी','हिन्दी'):
                            lp.get_by_role('button',name=language,exact=True).click()
                            lp.locator('[data-topic="linear"]').click()
                            lp.locator('#stem-question').fill('2x+5=17')
                            lp.locator('.conversation button[type=submit]').click()
                            expect(lp.locator('.stem-answer').last).to_contain_text('x = 6')
                        lp.screenshot(path=str(out/'390-student-tutor.png'),full_page=True)
                        teachers=[]
                        for lang in ('mr','hi'):
                            ctx,tp=context()
                            login(tp,'teacher','teacher-'+lang)
                            tp.get_by_role('link',name='Teacher registration').click()
                            check(tp,'1440-teacher-apply-'+lang)
                            tp.locator('#alias').fill('reviewer-'+lang)
                            tp.locator('#language').select_option(lang)
                            tp.locator('input[name=attested]').check()
                            tp.get_by_role('button',name='Submit application').click()
                            expect(tp.get_by_text('Pending',exact=True)).to_be_visible()
                            self.assertEqual(tp.request.get(url+'/teacher').status,403)
                            teachers.append((ctx,tp,lang))
                        ap.goto(url+'/admin/teachers')
                        check(ap,'1440-pending-teachers')
                        for ctx,tp,lang in teachers:
                            ap.goto(url+'/admin/teachers')
                            ap.get_by_role('row').filter(has_text='reviewer-'+lang).get_by_role('button',name='Review').click()
                            check(ap,'1440-review-'+lang)
                            ap.get_by_role('button',name='Confirm decision').click()
                            tp.goto(url+'/teacher')
                            expect(tp.locator('#alias')).to_have_value('reviewer-'+lang)
                            self.assertEqual(tp.locator('html').get_attribute('lang'),lang)
                            expect(tp.locator('#progress-text')).to_contain_text('0 / 108')
                            for field in ('accuracy','language','pedagogy'):
                                tp.locator('#rating-'+field).select_option('2')
                            tp.locator('#rating-safe_and_scoped').select_option('true')
                            tp.locator('#notes').fill('SYNTHETIC R6 BROWSER NOTE')
                            tp.locator('#export').click()
                            expect(tp.locator('#status')).to_contain_text('जतन' if lang=='mr' else 'सहेजा')
                            tp.reload()
                            expect(tp.locator('#progress-text')).to_contain_text('1 / 108')
                            self.assertEqual(tp.request.get(url+'/student').status,403)
                            self.assertEqual(tp.request.get(url+'/admin/accounts').status,403)
                            tp.screenshot(path=str(out/('1440-teacher-'+lang+'.png')),full_page=True)
                        ap.goto(url+'/admin/students')
                        ap.locator('#search').fill('learner-demo')
                        ap.get_by_role('button',name='Filter students').click()
                        check(ap,'1440-students')
                        ap.get_by_role('row').filter(has_text='learner-demo').get_by_role('button',name='Manage').click()
                        ap.locator('#action').select_option('suspend')
                        ap.get_by_role('button',name='Confirm account action').click()
                        self.assertEqual(lp.request.get(url+'/student').status,401)
                        # Revoke and reset are tested at transaction and HTTP boundaries.
                        ap.goto(url+'/admin/accounts')
                        check(ap,'1440-accounts')
                        ap.goto(url+'/admin/identity')
                        check(ap,'1440-identity')
                        self.assertEqual(ap.request.get(url+'/teacher').status,403)
                        # Fresh role admission on mobile under the same isolated synthetic admin.
                        mobile,mp=context(390)
                        login(mp,'admin','operator-fixture')
                        for route in ('overview','students','teachers','codes','accounts','identity'):
                            mp.goto(url+'/admin/'+route)
                            check(mp,'390-admin-'+route)
                        self.assertEqual(failures,[])
                        mobile.close()
                        learner.close()
                        for ctx,_,_ in teachers:
                            ctx.close()
                        admin.close()
                finally:
                    server.shutdown()
                    thread.join(timeout=5)
