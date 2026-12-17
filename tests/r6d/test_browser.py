"""Real browser and managed student role; explicitly synthetic model response."""
from pathlib import Path
import tempfile
import threading
from unittest import TestCase
from playwright.sync_api import sync_playwright, expect
import review
from pilot_r6.store import initialize
from pilot_r6d.server import GenerativeServer
import json


class Fixture:
    def complete(self,payload):
        return {'draft':json.dumps({'steps':[
            {'op':'subtract','value':'5','sides':[['2','0'],['0','12']]},
            {'op':'divide','value':'2','sides':[['1','0'],['0','6']]},
        ]})}


class Browser(TestCase):
    def test_bilingual_verified_and_denied(self):
        out=review.REPO/'.jp-evidence/r6d/screens'
        out.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp).resolve()/'state'
            initialize(state,review.verify_source())
            with GenerativeServer(review.REPO/'.jp-evidence/stem/private-dist',state,Fixture()) as server:
                thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
                url=f'http://127.0.0.1:{server.server_port}'
                try:
                    with sync_playwright() as pw,pw.chromium.launch() as browser:
                        ctx=browser.new_context(viewport={'width':390,'height':900})
                        page=ctx.new_page()
                        external=[];errors=[]
                        page.on('request',lambda r:external.append(r.url) if not r.url.startswith((url+'/','data:','blob:')) else None)
                        page.on('pageerror',lambda err:errors.append(str(err)))
                        self.assertEqual(ctx.request.post(url+'/api/jp-poc/tutor',data={'language':'mr','topic':'linear','question':'2x+5=17'},headers={'Origin':url}).status,401)
                        page.goto(url+'/admin/login')
                        page.locator('#ticket').fill(server.store.fixture_ticket('operator-r6d',True))
                        page.get_by_role('button',name='Continue as administrator').click()
                        page.get_by_role('link',name='Enrollment codes',exact=True).click()
                        page.locator('#label').fill('Synthetic')
                        page.locator('#quota').select_option('5')
                        page.get_by_role('button',name='Generate code').click()
                        code=page.locator('.notice.success strong').inner_text()
                        self.assertEqual(ctx.request.post(url+'/api/jp-poc/tutor',data={'language':'mr','topic':'linear','question':'2x+5=17'},headers={'Origin':url}).status,403)
                        ctx.close()
                        ctx=browser.new_context(viewport={'width':390,'height':900})
                        page=ctx.new_page()
                        page.on('request',lambda r:external.append(r.url) if not r.url.startswith((url+'/','data:','blob:')) else None)
                        page.on('pageerror',lambda err:errors.append(str(err)))
                        page.goto(url+'/student/login')
                        page.locator('#ticket').fill(server.store.fixture_ticket('student-r6d',False))
                        page.get_by_role('button',name='Continue as student').click()
                        page.get_by_role('link',name='Student enrollment').click()
                        page.locator('#code').fill(code)
                        page.locator('#alias').fill('r6d-learner')
                        page.locator('input[name=confirm]').check()
                        page.get_by_role('button',name='Complete enrollment').click()
                        page.goto(url+'/student#/ask')
                        for lang, name in [('mr','मराठी'),('hi','हिन्दी')]:
                            page.get_by_role('button',name=name,exact=True).click()
                            page.locator('[data-topic="linear"]').click()
                            page.locator('#stem-question').fill('2x+5=17')
                            page.locator('.conversation button[type=submit]').click()
                            expect(page.locator('.stem-route')).to_contain_text('AI')
                            expect(page.locator('.stem-answer').last).to_contain_text('x = 6')
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                            page.evaluate((review.REPO/'node_modules/axe-core/axe.min.js').read_text())
                            violations=page.evaluate("""async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>v.id)""")
                            self.assertEqual(violations,[])
                            page.screenshot(path=str(out/f'390-fixture-{lang}.png'),full_page=True)
                            page.set_viewport_size({'width':1440,'height':900})
                            self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
                            self.assertEqual(page.evaluate("""async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>v.id)"""),[])
                            page.screenshot(path=str(out/f'1440-fixture-{lang}.png'),full_page=True)
                            page.set_viewport_size({'width':390,'height':900})
                        self.assertFalse(external);self.assertFalse(errors)
                        self.assertEqual(server.tutor.counts['mr']['released'],1)
                        self.assertEqual(server.tutor.counts['hi']['released'],1)
                        ctx.close()
                finally:
                    server.shutdown();thread.join(5)
