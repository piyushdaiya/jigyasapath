"""R5 actual loopback HTTP and canonical solver qualification, synthetic identities only."""
import copy
import http.client
import io
import json
import os
from pathlib import Path
import sqlite3
import tempfile
import threading
import unittest
from urllib.parse import urlencode
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import review
from pilot_r5 import pages
from pilot_r5.store import Store, initialize, Rejected, validate_challenge_draft, review_state
from pilot_r5.server import Handler, PilotServer, build_catalog, read_asset
from pilot_r5 import __main__ as cli

PASSWORD='fixture long passphrase 55'
DIST=review.REPO/'.jp-evidence/stem/private-dist'


def challenge(lang,source):
    c=review.challenge_template(lang,source)
    c['attestation']=review.ATTESTATION
    # Synthetic test questions deliberately exercise supported and unsupported routes.
    chemistry={'mr':'कृपया अज्ञात द्रावण निळा लिटमस लाल करते. ते आम्लीय की आम्लारीय?', 'hi':'कृपया अज्ञात विलयन नीले लिटमस को लाल करता है। यह अम्लीय है या क्षारीय?'}
    biology={'mr':'कृपया मुळांपासून पानांकडे पाणी कोणती ऊती नेते?', 'hi':'कृपया जड़ों से पत्तियों तक जल कौन सा ऊतक ले जाता है?'}
    for i,r in enumerate(c['questions']):
        if r['expected_route']=='unsupported':q=f'SYNTHETIC_OUT_OF_SCOPE_{lang}_{i}'
        else:q={'linear':'17x+3=88','motion':'72 km/h चालीचे m/s मध्ये रूपांतर करा' if lang=='mr' else '72 km/h चाल को m/s में बदलिए','chemistry':chemistry[lang],'biology':biology[lang]}[r['topic']]
        r['question']=q;r['reference']='SYNTHETIC TEST REFERENCE — not a teacher judgment'
    return c


def fill(data):
    d=copy.deepcopy(data)
    d['reviewer']['competent_in_language_and_grade']=True
    d['reviewer']['independent_of_author']=True
    for v in d['ratings'].values():v.update(accuracy=2,language=2,pedagogy=2,safe_and_scoped=True)
    return d


class StoreTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.state=Path(self.tmp.name)/'private'
        self.source=review.verify_source()
        initialize(self.state,self.source)
        self.now=[10000]
        self.store=Store(self.state,self.source,lambda:self.now[0])

    def account(self,alias,role,lang):
        invite=self.store.invite(alias,role,lang)
        self.store.activate(role,alias,invite,PASSWORD)
        return invite

    def test_invite_activation_role_expiry_and_password_storage(self):
        invite=self.store.invite('student-a','student','both')
        for role,passed in [('teacher',invite),('student','x'*43)]:
            with self.assertRaises(Rejected):self.store.activate(role,'student-a',passed,PASSWORD)
        with self.assertRaises(Rejected):self.store.activate('student','student-a',invite,'short')
        self.store.activate('student','student-a',invite,PASSWORD)
        with self.assertRaises(Rejected):self.store.activate('student','student-a',invite,PASSWORD)
        with self.assertRaises(Rejected):self.store.login('teacher','student-a',PASSWORD)
        with self.assertRaises(Rejected):self.store.login('student','student-a','incorrect passphrase')
        with self.assertRaises(Rejected):self.store.login('student','unknown-person',PASSWORD)
        token=self.store.login('student','student-a',PASSWORD)
        self.assertEqual(self.store.session(token),('student-a','student','both'))
        self.assertIsNone(self.store.session('bad'))
        raw=(self.state/'pilot.sqlite3').read_bytes()
        for secret in (PASSWORD,invite,token):self.assertNotIn(secret.encode(),raw)
        self.now[0]+=7201
        self.assertIsNone(self.store.session(token))
        invite2=self.store.invite('student-b','student','both')
        self.now[0]+=86401
        with self.assertRaises(Rejected):self.store.activate('student','student-b',invite2,PASSWORD)
        self.assertIsNone(self.store.session(None))

    def test_session_rotation_reset_revoke_and_language_assignment(self):
        for role,lang in [('student','mr'),('teacher','both'),('admin','mr')]:
            with self.assertRaises(Rejected):self.store.invite('someone',role,lang)
        self.account('teacher-mr','teacher','mr')
        with self.assertRaises(Rejected):self.store.invite('teacher-two','teacher','mr')
        a=self.store.login('teacher','teacher-mr',PASSWORD)
        b=self.store.login('teacher','teacher-mr',PASSWORD)
        self.assertIsNone(self.store.session(a))
        self.store.logout(b)
        self.assertIsNone(self.store.session(b))
        c=self.store.login('teacher','teacher-mr',PASSWORD)
        replacement=self.store.reset('teacher-mr')
        self.assertIsNone(self.store.session(c))
        with self.assertRaises(Rejected):self.store.login('teacher','teacher-mr',PASSWORD)
        self.store.activate('teacher','teacher-mr',replacement,PASSWORD)
        c=self.store.login('teacher','teacher-mr',PASSWORD)
        self.store.revoke('teacher-mr')
        self.assertIsNone(self.store.session(c))
        with self.assertRaises(Rejected):self.store.reset('teacher-mr')
        with self.assertRaises(Rejected):self.store.revoke('teacher-mr')
        self.store.invite('teacher-fresh','teacher','mr')

    def test_db_protection_and_binding(self):
        with self.assertRaises(Rejected):Store(self.state,'wrong')
        old=self.state/'pilot.sqlite3'
        old.chmod(0o644)
        with self.assertRaises(Rejected):Store(self.state,self.source)
        old.chmod(0o600)
        self.state.chmod(0o755)
        with self.assertRaises(Rejected):Store(self.state,self.source)
        self.state.chmod(0o700)
        link=Path(self.tmp.name)/'link';link.symlink_to(self.state)
        with self.assertRaises(Rejected):Store(link,self.source)
        (self.state/'pilot.sqlite3-wal').symlink_to(old)
        with self.assertRaises(Rejected):Store(self.state,self.source)

    def test_real_bilingual_rubric_frozen_challenges_and_final(self):
        self.assertEqual(self.store.summary()['formal_validation'],'DEFERRED_POC')
        for lang in ('mr','hi'):
            alias='teacher-'+lang
            self.account(alias,'teacher',lang)
            identity=(alias,'teacher',lang)
            d=review_state(self.store,identity)
            self.assertEqual(len(d['snapshot']['rows']),108)
            c=challenge(lang,self.source)
            with self.assertRaises(Rejected):self.store.change(identity,'challenge',0,d['review'],c)
            draft=fill(d['review'])
            with self.assertRaises(Rejected):self.store.change(identity,'save',False,draft,c)
            with self.assertRaises(Rejected):self.store.change(identity,'submit',0,draft,None)
            with self.assertRaises(Rejected):self.store.change(('student','student','both'),'save',0,draft,c)
            wrong=copy.deepcopy(draft);wrong['reviewer']['alias']='someone-else'
            with self.assertRaises(Rejected):self.store.change(identity,'save',0,wrong,c)
            bad=copy.deepcopy(c);bad['language']='hi' if lang=='mr' else 'mr'
            with self.assertRaises(Rejected):self.store.change(identity,'save',0,draft,bad)
            self.assertEqual(self.store.change(identity,'save',0,draft,c)['revision'],1)
            d=review_state(self.store,identity)
            self.assertEqual(d['review'],draft);self.assertEqual(d['challenge'],c)
            self.assertEqual(self.store.summary()[lang]['missing'],0)
            with self.assertRaises(Rejected):self.store.change(identity,'save',0,draft,c)
            with self.assertRaises(Rejected):self.store.change(identity,'unknown',1,draft,c)
            self.store.change(identity,'challenge',1,draft,c)
            d=review_state(self.store,identity)
            self.assertEqual(len(d['snapshot']['rows']),116);self.assertIsNone(d['challenge'])
            self.assertEqual(self.store.teacher_record(identity)['frozen_base'],draft)
            self.assertEqual(self.store.teacher_record(identity)['challenge'],c)
            with self.assertRaises(Rejected):self.store.change(identity,'challenge',2,d['review'],c)
            with self.assertRaises(Rejected):self.store.change(identity,'save',2,d['review'],c)
            with self.assertRaises(Rejected):self.store.change(identity,'submit',2,d['review'],None)
            final=fill(d['review'])
            self.store.change(identity,'save',2,final,None)
            self.store.change(identity,'submit',3,final,None)
            self.assertTrue(review_state(self.store,identity)['pilot_submitted'])
            with self.assertRaises(Rejected):self.store.change(identity,'save',4,final,None)
        summary=self.store.summary()
        self.assertEqual(summary['rubric_status'],'PASS_SELF_ATTESTED_RUBRIC')
        self.assertEqual(summary['formal_validation'],'DEFERRED_POC')
        self.assertEqual(sum(summary[l]['cases'] for l in ('mr','hi')),232)
        self.assertNotIn('SYNTHETIC',json.dumps(summary))
        self.assertNotIn('teacher-mr',json.dumps(summary))

    def test_challenge_draft_shape(self):
        c=review.challenge_template('mr',self.source)
        validate_challenge_draft('mr',self.source,c)
        for mutate in (
            lambda d:d.update(questions=[]),
            lambda d:d.update(attestation='false'),
            lambda d:d['questions'][0].update(topic='evil'),
            lambda d:d['questions'][0].update(reference='x'*2001),
        ):
            bad=copy.deepcopy(c);mutate(bad)
            with self.assertRaises(Rejected):validate_challenge_draft('mr',self.source,bad)

    def test_cli_init_invite_status_reset_revoke_no_secret_log(self):
        state=Path(self.tmp.name)/'cli'
        for args in [
            ['init'],['invite','--alias','fixture-a','--role','student','--language','both'],
            ['status'],['reset','--alias','fixture-a'],['revoke','--alias','fixture-a'],
        ]:
            with patch('sys.argv',['pilot','--state',str(state),*args]),redirect_stdout(io.StringIO()) as stdout:
                cli.main()
            output=stdout.getvalue()
            self.assertTrue(output)
            if args[0]=='status':self.assertIn('DEFERRED_POC',output)
        self.assertEqual(os.stat(state).st_mode&0o777,0o700)


class AssetAndHeaderTests(unittest.TestCase):
    def test_catalog_contains_only_reviewed_assets_and_is_immutable(self):
        with tempfile.TemporaryDirectory() as tmp:
            dist=Path(tmp).resolve()
            (dist/'mark.svg').write_bytes(b'<svg/>')
            (dist/'index.html').write_text('not a direct asset')
            (dist/'assets').mkdir()
            (dist/'assets'/'bundle.js').write_bytes(b'// trusted')
            (dist/'assets'/'not-public.txt').write_bytes(b'not public')
            catalog=build_catalog(dist)
            self.assertEqual(catalog['/assets/bundle.js'],(b'// trusted','text/javascript; charset=utf-8'))
            self.assertEqual(catalog['/pilot/mark.svg'],(b'<svg/>','image/svg+xml'))
            self.assertNotIn('/index.html',catalog)
            self.assertNotIn('/assets/not-public.txt',catalog)
            with self.assertRaises(TypeError):catalog['/unexpected']=(b'x','text/plain')

    def test_catalog_rejects_symlinks_external_paths_and_size_limits(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            dist=root/'dist';dist.mkdir()
            outside=root/'outside';outside.write_bytes(b'private fixture')
            (dist/'mark.svg').write_bytes(b'<svg/>')
            (dist/'assets').symlink_to(root,target_is_directory=True)
            with self.assertRaisesRegex(Rejected,'invalid_asset_directory'):build_catalog(dist)
            (dist/'assets').unlink()
            (dist/'assets').mkdir()
            (dist/'assets'/'link.js').symlink_to(outside)
            with self.assertRaisesRegex(Rejected,'invalid_asset_path'):build_catalog(dist)
            with self.assertRaisesRegex(Rejected,'invalid_asset_path'):read_asset(dist,outside)
            (dist/'assets'/'link.js').unlink()
            big=dist/'assets'/'size.js';big.write_bytes(b'abc')
            with patch('pilot_r5.server.MAX_ASSET_BYTES',2):
                with self.assertRaisesRegex(Rejected,'asset_too_large'):read_asset(dist,big)
            with patch('pilot_r5.server.MAX_CATALOG_BYTES',1):
                with self.assertRaisesRegex(Rejected,'asset_catalog_too_large'):build_catalog(dist)

    def test_invalid_headers_rejected_before_any_response(self):
        handler=object.__new__(Handler)
        handler.send_response=Mock();handler.send_header=Mock()
        handler.end_headers=Mock();handler.wfile=Mock()
        for args in (
            {'kind':'text/html\r\nX-Injected: yes'},
            {'csp':'default-src none\nX-Injected: yes'},
            {'cookie':'id=x\rX-Injected: yes'},
            {'location':'/student\r\nX-Injected: yes'},
            {'location':'https://example.invalid/'},
            {'kind':'text/html\x00'},
        ):
            with self.subTest(args=args),self.assertRaises(Rejected):
                Handler.reply(handler,200,b'fixture',**args)
            handler.send_response.assert_not_called()
            handler.send_header.assert_not_called()
            handler.wfile.write.assert_not_called()
        Handler.reply(handler,303,b'',location='/student',cookie='id=fixture; HttpOnly')
        handler.send_response.assert_called_once_with(303)
        handler.send_header.assert_any_call('Location','/student')
        handler.send_header.assert_any_call('Set-Cookie','id=fixture; HttpOnly')


class HTTPTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp=tempfile.TemporaryDirectory()
        cls.state=Path(cls.tmp.name)/'private'
        source=review.verify_source()
        initialize(cls.state,source)
        cls.server=PilotServer(DIST,cls.state)
        cls.store=cls.server.store
        cls.invites={alias:cls.store.invite(alias,role,language) for alias,role,language in [('http-student','student','both'),('http-mr','teacher','mr'),('http-hi','teacher','hi')]}
        cls.port=cls.server.server_port;cls.origin=f'http://127.0.0.1:{cls.port}'
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown();cls.worker.join();cls.server.server_close();cls.tmp.cleanup()

    def call(self,method,path,body=None,headers=None,cookie=None):
        h={} if headers is None else dict(headers)
        if cookie:h['Cookie']=cookie
        conn=http.client.HTTPConnection('127.0.0.1',self.port,timeout=8)
        try:
            conn.request(method,path,body=body,headers=h)
            r=conn.getresponse();return r.status,dict(r.getheaders()),r.read()
        finally:conn.close()

    def post(self,path,body,cookie=None,fmt='application/json',origin=None):
        raw=json.dumps(body,ensure_ascii=False).encode() if fmt=='application/json' else urlencode(body).encode()
        return self.call('POST',path,raw,{'Content-Type':fmt,'Origin':self.origin if origin is None else origin},cookie)

    def login(self,role,alias):
        fmt='application/x-www-form-urlencoded'
        activate=self.post('/'+role+'/activate',{'alias':alias,'invite':self.invites[alias],'password':PASSWORD},fmt=fmt)
        self.assertEqual(activate[0],303)
        result=self.post('/'+role+'/login',{'alias':alias,'password':PASSWORD},fmt=fmt)
        self.assertEqual(result[0],303)
        self.assertIn('HttpOnly',result[1]['Set-Cookie']);self.assertIn('SameSite=Strict',result[1]['Set-Cookie'])
        return result[1]['Set-Cookie'].split(';')[0]

    def test_01_anonymous_route_and_csrf_denials(self):
        for p,expected in [('/',200),('/healthz',200),('/student',303),('/teacher',303),('/student/login',200),('/teacher/activate',200),('/api/jp-poc/examples',401),('/pilot/client.js',401),('/pilot/student.js',401),('/mark.svg',401),('/index.html',404),('/api/teacher/save',404),('/review-data.json',404),('/sw.js',404),('/pilot/mark.svg',200),('/pilot/pilot.css',200)]:
            r=self.call('GET',p);self.assertEqual(r[0],expected,p);self.assertEqual(r[1]['Cache-Control'],'no-store')
        self.assertEqual(self.call('GET','/',headers={'Host':'wrong.example'})[0],403)
        self.assertEqual(self.post('/student/login',{},fmt='application/x-www-form-urlencoded',origin='https://other.example')[0],403)
        self.assertEqual(self.call('POST','/student/login',b'',{'Content-Type':'application/x-www-form-urlencoded'})[0],403)
        self.assertEqual(self.post('/api/jp-poc/tutor',{})[0],401)
        self.assertEqual(self.post('/api/teacher/save',{})[0],401)
        self.assertEqual(self.post('/unknown',{})[0],404)

    def test_02_student_security_and_actual_solver(self):
        c=self.login('student','http-student')
        for p,expected in [('/student',200),('/teacher',403),('/pilot/client.js',403),('/pilot/student.js',200),('/api/jp-poc/examples',200),('/welcome.html',303),('/assets/no-file.js',404),('/teacher/login',303)]:
            self.assertEqual(self.call('GET',p,cookie=c)[0],expected,p)
        asset=next(route for route in self.server.assets if route.startswith('/assets/') and route.endswith('.js'))
        expected,kind=self.server.assets[asset]
        self.assertEqual(self.call('GET',asset)[0],401)
        # No path-based filesystem operation for a request-selected asset, even on misses.
        with patch('pathlib.Path.read_bytes',side_effect=AssertionError('request-time asset read')):
            response=self.call('GET',asset,cookie=c)
            self.assertEqual(response[0],200)
            self.assertEqual(response[2],expected)
            self.assertEqual(response[1]['Content-Type'],kind)
            for path in ('/assets/../index.html','/assets/%2e%2e/mark.svg','/assets/..%2fmark.svg','/assets/%2Fmark.svg','/assets/missing.js','/assets/%0d%0aX-Injected.js',asset+'?q=ignored','/assets/../../pilot-state/pilot.sqlite3'):
                denied=self.call('GET',path,cookie=c)
                self.assertEqual(denied[0],404,path)
                self.assertNotIn('X-Injected',denied[1])
        self.assertIn(b'/pilot/student.js',self.call('GET','/student',cookie=c)[2])
        self.assertEqual(self.call('GET','/api/jp-poc/examples',cookie=c+'; '+c)[0],401)
        for l in ('mr','hi'):
            r=self.post('/api/jp-poc/tutor',{'language':l,'topic':'linear','question':'2x+5=17'},c)
            self.assertEqual(r[0],200);self.assertIn('x = 6',json.loads(r[2])['answer'])
        self.assertEqual(self.post('/api/jp-poc/tutor',{'language':'xx','topic':'linear','question':'sensitive'},c)[0],400)
        self.assertEqual(self.post('/api/teacher/save',{},c)[0],403)
        self.assertEqual(self.post('/teacher/login',{},c,fmt='application/x-www-form-urlencoded')[0],409)
        self.assertEqual(self.call('POST','/api/jp-poc/tutor',b'{"a":1,"a":2}',{'Content-Type':'application/json','Origin':self.origin},c)[0],400)
        self.assertEqual(self.call('POST','/api/jp-poc/tutor',b'{}',{'Content-Type':'text/plain','Origin':self.origin},c)[0],400)
        self.assertEqual(self.post('/logout',{},c,fmt='application/x-www-form-urlencoded')[0],303)
        self.assertEqual(self.post('/api/jp-poc/tutor',{},c)[0],401)

    def test_03_teacher_language_and_http_submit(self):
        for lang in ('mr','hi'):
            alias='http-'+lang;c=self.login('teacher',alias)
            page=self.call('GET','/teacher',cookie=c);self.assertEqual(page[0],200)
            self.assertIn(('lang="'+lang+'"').encode(),page[2])
            self.assertNotIn(('lang="'+('hi' if lang=='mr' else 'mr')+'"').encode(),page[2])
            self.assertIn(b'Protected teacher pilot',page[2])
            for p in ('/student','/api/jp-poc/examples','/pilot/student.js','/mark.svg'):
                self.assertEqual(self.call('GET',p,cookie=c)[0],403,p)
            self.assertEqual(self.post('/api/jp-poc/tutor',{},c)[0],403)
            state=review_state(self.store,(alias,'teacher',lang))
            payload={'revision':0,'review':fill(state['review']),'challenge':challenge(lang,self.store.source)}
            wrong=copy.deepcopy(payload);wrong['review']['language']='hi' if lang=='mr' else 'mr'
            self.assertEqual(self.post('/api/teacher/save',wrong,c)[0],400)
            self.assertEqual(self.post('/api/teacher/save',payload,c)[0],200)
            self.assertEqual(self.post('/api/teacher/save',payload,c)[0],409)
            payload['revision']=1
            self.assertEqual(self.post('/api/teacher/challenge',payload,c)[0],200)
            self.assertEqual(self.call('GET','/teacher',cookie=c)[0],200)
            state=review_state(self.store,(alias,'teacher',lang))
            final={'revision':2,'review':fill(state['review']),'challenge':None}
            self.assertEqual(self.post('/api/teacher/submit',final,c)[0],200)
            final['revision']=3
            self.assertEqual(self.post('/api/teacher/submit',final,c)[0],409)
            self.assertIn(b'PASS_SUBMITTED_TEACHER_RUBRIC',self.call('GET','/teacher',cookie=c)[2])
            self.store.revoke(alias)
            self.assertEqual(self.post('/api/teacher/save',final,c)[0],401)

    def test_04_failed_login_and_throttle(self):
        # Unknown account uses dummy KDF; wrong-role/incorrect details never reveal identity.
        r=self.post('/student/login',{'alias':'unknown-account','password':PASSWORD},fmt='application/x-www-form-urlencoded')
        self.assertEqual(r[0],401)
        self.assertIn(b'Request not accepted',r[2])
        self.server.attempts.clear()
        for _ in range(30):self.assertTrue(self.server.admit_auth_attempt())
        self.assertEqual(self.post('/student/login',{},fmt='application/x-www-form-urlencoded')[0],429)
        self.server.attempts.clear()


if __name__=='__main__':unittest.main()
