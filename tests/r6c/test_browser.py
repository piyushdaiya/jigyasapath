"""Real Chromium with a synthetic HTTPS Access edge, never a live domain call."""
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright, expect
import review
from pilot_r6c.server import HostedServer
from pilot_r6c.store import initialize
from test_access import CONFIG,DIST,HOST,ORIGIN,cache,sign,admission,UnixHTTP
from test_handler import app,wire_request

@contextmanager
def origin(state):
    # Explicit author-only fixture for environments that deny AF_UNIX syscalls.
    # Local/CI qualification rejects this flag and exercises the actual socket.
    if os.environ.get('JP_R6C_AUTHOR_WIRE')=='1':
        server=app(state)
        yield server,lambda route,headers,method,body:wire_request(server,route,headers,method,body)
        return
    initialize(state,review.verify_source(),CONFIG)
    with HostedServer(DIST,state,CONFIG,cache()) as server:
        thread=threading.Thread(target=server.serve_forever,daemon=True)
        thread.start()
        def forward(route,headers,method,body):
            conn=UnixHTTP(server.server_address)
            try:
                conn.request(method,route,headers=headers,body=body if method=='POST' else None)
                resp=conn.getresponse()
                return resp.status,dict(resp.getheaders()),resp.read()
            finally:conn.close()
        try:yield server,forward
        finally:
            server.shutdown()
            thread.join(5)

class BrowserTests(unittest.TestCase):
    def test_managed_identity_ui(self):
        out=review.REPO/'.jp-evidence/r6c/screens'
        out.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=str(Path('/tmp').resolve()),prefix='jpc-') as tmp, origin(Path(tmp)/'s') as (server,forward),sync_playwright() as pw,pw.chromium.launch() as browser:
            errors=[]
            def context(subject,width=1440):
                token=sign(subject)
                ctx=browser.new_context(viewport={'width':width,'height':900},service_workers='block')
                def edge(route):
                    req=route.request
                    url=urlsplit(req.url)
                    if url.scheme!='https' or url.netloc!=HOST:
                        errors.append('external request');route.abort();return
                    path=url.path+('?' +url.query if url.query else '')
                    hdr={k:v for k,v in req.all_headers().items() if k in ('cookie','origin','content-type')}
                    hdr.update({'Host':HOST,'Cf-Access-Jwt-Assertion':token})
                    status,headers,body=forward(path,hdr,req.method,req.post_data_buffer or b'')
                    # Playwright interception does not re-intercept a fulfilled
                    # HTTP redirect reliably. Convert only the fixture redirect
                    # into a new same-origin document navigation; HTTP tests
                    # independently assert the real 303 and Location fields.
                    if status==303:
                        location=headers.pop('Location')
                        assert location in ('/','/student','/teacher','/student/login','/teacher/login')
                        status=200
                        headers['Content-Type']='text/html; charset=utf-8'
                        body=('<!doctype html><meta http-equiv="refresh" content="0;url='+location+'">').encode()
                    route.fulfill(status=status,headers={k:v for k,v in headers.items() if k.lower() not in ('connection','server','date','content-length')},body=body)
                ctx.route('**/*',edge)
                page=ctx.new_page()
                page.on('pageerror',lambda err:errors.append(str(err)))
                return ctx,page
            def check(page,name):
                page.evaluate('document.fonts.ready')
                self.assertTrue(page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'),name)
                page.evaluate((review.REPO/'node_modules/axe-core/axe.min.js').read_text())
                self.assertEqual(page.evaluate("""async()=> (await axe.run(document,{runOnly:{type:'tag',values:['wcag2a','wcag2aa','wcag21a','wcag21aa']}})).violations.map(v=>v.id)"""),[],name)
                page.screenshot(path=str(out/(name+'.png')),full_page=True)
            def start(page):
                page.goto(ORIGIN+'/')
                expect(page.get_by_role('heading',name='Identity verified')).to_be_visible()
                page.get_by_role('button',name='Continue securely').click()
                expect(page).to_have_url(ORIGIN+'/')
            server.store.bootstrap(admission('operator'))
            admin,ap=context('operator')
            ap.goto(ORIGIN+'/')
            check(ap,'1440-managed-signin')
            start(ap)
            expect(ap.get_by_role('heading',name='Administration',exact=True)).to_be_visible()
            ap.goto(ORIGIN+'/admin/identity')
            check(ap,'1440-managed-identity')
            cookie=next(c for c in admin.cookies() if c['name']=='__Host-jp_r6c')
            self.assertTrue(cookie['secure'] and cookie['httpOnly'] and cookie['sameSite']=='Strict')
            code=server.store.new_code(cookie['value'],'Synthetic cohort',5,1)
            learner,lp=context('learner',390)
            lp.goto(ORIGIN+'/')
            check(lp,'390-managed-signin')
            start(lp)
            lp.get_by_role('link',name='Student enrollment').click()
            lp.locator('#code').fill(code)
            lp.locator('#alias').fill('learner-demo')
            lp.locator('input[name=confirm]').check()
            lp.get_by_role('button',name='Complete enrollment').click()
            expect(lp.get_by_role('heading',name='learner-demo')).to_be_visible()
            check(lp,'390-student-account')
            lp.goto(ORIGIN+'/student#/ask')
            for language in ('मराठी','हिन्दी'):
                lp.get_by_role('button',name=language,exact=True).click()
                lp.locator('[data-topic="linear"]').click()
                lp.locator('#stem-question').fill('2x+5=17')
                lp.locator('.conversation button[type=submit]').click()
                expect(lp.locator('.stem-answer').last).to_contain_text('x = 6')
            check(lp,'390-bilingual-tutor')
            for lang in ('mr','hi'):
                ctx,tp=context('teacher-'+lang)
                start(tp)
                tp.get_by_role('link',name='Teacher registration').click()
                tp.locator('#alias').fill('reviewer-'+lang)
                tp.locator('#language').select_option(lang)
                tp.locator('input[name=attested]').check()
                tp.get_by_role('button',name='Submit application').click()
                expect(tp.get_by_text('Pending',exact=True)).to_be_visible()
                server.store.decision(cookie['value'],'reviewer-'+lang,lang,True)
                tp.goto(ORIGIN+'/teacher')
                expect(tp.locator('#alias')).to_have_value('reviewer-'+lang)
                self.assertEqual(tp.locator('html').get_attribute('lang'),lang)
                expect(tp.locator('#progress-text')).to_contain_text('0 / 108')
                check(tp,'1440-teacher-'+lang)
                ctx.close()
            ap.goto(ORIGIN+'/admin/overview')
            ap.get_by_role('button',name='Sign out').click()
            expect(ap.get_by_role('heading',name='Identity verified')).to_be_visible()
            self.assertFalse(any(c['name']=='__Host-jp_r6c' for c in admin.cookies()))
            learner.close();admin.close()
            self.assertEqual(errors,[])
