"""Origin, authorization and request-boundary regression over real HTTP."""
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from urllib.parse import urlencode

import review
from pilot_r6.server import ManagedServer
from pilot_r6.store import initialize


class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state=Path(self.tmp.name)/'state'
        initialize(self.state,review.verify_source())
        self.server=ManagedServer(review.REPO/'.jp-evidence/stem/private-dist',self.state)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.close)
        self.origin=f'http://127.0.0.1:{self.server.server_port}'
        self.admin=self.signin('admin','admin-fixture',True)

    def close(self):
        self.server.shutdown()
        self.thread.join(timeout=5)
        self.server.server_close()

    def request(self,path,method='GET',form=None,cookie=None,origin=True,headers=None,raw=None):
        hdr=dict(headers or {})
        if cookie:
            hdr['Cookie']=cookie
        body=None
        if method=='POST':
            if origin:
                hdr['Origin']=self.origin
            hdr.setdefault('Content-Type','application/x-www-form-urlencoded')
            body=urlencode(form or {}) if raw is None else raw
        conn=http.client.HTTPConnection('127.0.0.1',self.server.server_port,timeout=5)
        try:
            conn.request(method,path,body,headers=hdr)
            r=conn.getresponse()
            return r.status,dict(r.getheaders()),r.read()
        finally:
            conn.close()

    def signin(self,role,fixture,bootstrap=False):
        ticket=self.server.store.fixture_ticket(fixture,bootstrap)
        status,h,_=self.request('/'+role+'/login','POST',{'ticket':ticket})
        self.assertEqual(status,303)
        self.assertIn('HttpOnly',h['Set-Cookie'])
        self.assertIn('SameSite=Strict',h['Set-Cookie'])
        return h['Set-Cookie'].split(';')[0]

    def test_http_role_and_origin(self):
        for path in ('/admin/overview','/admin/students','/admin/teachers','/admin/codes','/admin/accounts','/admin/identity','/teacher','/student','/pilot/client.js','/pilot/student.js','/api/jp-poc/examples'):
            self.assertEqual(self.request(path)[0],401)
        self.assertEqual(self.request('/healthz')[0],200)
        self.assertEqual(self.request('/r6/admin.css')[0],200)
        self.assertEqual(self.request('/r6/inter.woff2')[0],200)
        self.assertEqual(self.request('/r6/../pilot.sqlite3')[0],404)
        self.assertEqual(self.request('/r6/%2e%2e/pilot.sqlite3')[0],404)
        self.assertEqual(self.request('/',headers={'Host':'attacker.invalid'})[0],403)
        self.assertEqual(self.request('/admin/codes','POST',{'label':'Demo','quota':'1','days':'1'},self.admin,False)[0],403)
        self.assertEqual(self.request('/admin/codes','POST',{'label':'Demo','quota':'1','days':'1'},self.admin,False,{'Origin':'https://attacker.invalid'})[0],403)
        self.assertEqual(self.request('/admin/codes','POST',{'label':'Demo','quota':'1','days':'1'},self.admin,True,{'Transfer-Encoding':'chunked'})[0],400)
        student=self.signin('student','student-fixture')
        self.assertEqual(self.request('/admin/codes','POST',{'label':'Demo','quota':'1','days':'1'},student)[0],403)
        self.assertEqual(self.request('/enroll','POST',{'alias':'learner-01','code':'not-valid','confirm':'yes'},student)[0],400)
        self.assertEqual(self.request('/student/login','POST',{'ticket':'x'},student)[0],409)
        self.assertEqual(self.request('/logout','POST',{},student)[0],303)
        self.assertEqual(self.request('/admin/overview',cookie=student)[0],401)

    def test_code_lifecycle_and_pending(self):
        st,h,b=self.request('/admin/codes','POST',{'label':'Demo','quota':'1','days':'1'},self.admin)
        self.assertEqual(st,200)
        self.assertEqual(h['Cache-Control'],'no-store')
        from re import search
        code=search(rb'<strong class="code">([A-Za-z0-9_-]{43})</strong>',b)[1].decode()
        self.assertNotIn(code.encode(),self.request('/admin/codes',cookie=self.admin)[2])
        s=self.signin('student','student-fixture')
        self.assertEqual(self.request('/enroll','POST',{'alias':'learner-01','code':code,'confirm':'yes'},s)[0],303)
        self.assertEqual(self.request('/student',cookie=s)[0],200)
        self.assertEqual(self.request('/admin/overview',cookie=s)[0],403)
        self.assertEqual(self.request('/api/jp-poc/tutor','POST',cookie=s,headers={'Content-Type':'application/json'},raw='{}')[0],400)
        t=self.signin('teacher','teacher-fixture')
        self.assertEqual(self.request('/apply','POST',{'alias':'reviewer-01','language':'hi','attested':'yes'},t)[0],303)
        self.assertEqual(self.request('/teacher',cookie=t)[0],403)
        self.assertEqual(self.request('/admin/review','POST',{'alias':'reviewer-01','language':'hi','decision':'approve'},t)[0],403)
        self.assertEqual(self.request('/admin/review','POST',{'alias':'reviewer-01','language':'hi','decision':'approve'},self.admin)[0],303)
        self.assertEqual(self.request('/teacher',cookie=t)[0],200)
        self.assertEqual(self.request('/api/teacher/save','POST',cookie=t,headers={'Content-Type':'application/json'},raw='{}')[0],400)
        self.assertEqual(self.request('/student',cookie=t)[0],403)
        self.assertEqual(self.request('/admin/manage','POST',{'alias':'reviewer-01','action':'revoke'},self.admin)[0],303)
        self.assertEqual(self.request('/teacher',cookie=t)[0],401)

    def test_admin_form_validation(self):
        for route,body in [('/admin/codes',{'label':'<invalid>','quota':'1','days':'1'}),('/admin/review',{'alias':'unknown-user','language':'hi','decision':'approve'}),('/admin/manage',{'alias':'unknown-user','action':'revoke'}),('/admin/revoke-code',{'id':'unknown'})]:
            self.assertEqual(self.request(route,'POST',body,self.admin)[0],400)
        self.assertEqual(self.request('/admin/review?alias=unknown-user',cookie=self.admin)[0],503)
        self.assertEqual(self.request('/admin/students?search=no-match&filter=all',cookie=self.admin)[0],200)
        self.assertEqual(self.request('/unknown',cookie=self.admin)[0],404)
        self.assertEqual(self.request('/admin/identity',cookie=self.admin)[0],200)
