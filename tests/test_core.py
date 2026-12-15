import http.client
import json
import threading
import unittest
from http.server import HTTPServer, BaseHTTPRequestHandler
from unittest.mock import patch
from jp.core import LocalProvider, acceleration, tutor
from jp.server import handler

D = 'a' * 64
MODEL = 'jp-test:latest'
VALID = {'language': 'mr', 'topic': 'motion', 'question': 'बल म्हणजे काय?'}


class CoreTests(unittest.TestCase):
    def test_demo(self):
        for lang in ('mr', 'hi'):
            for topic in ('motion', 'linear'):
                self.assertEqual(tutor(VALID | {'language': lang, 'topic': topic})['mode'], 'original-demo')

    def test_bad_input(self):
        for data in ([], {}, VALID | {'language': 'en'}, VALID | {'topic': 'x'}, VALID | {'question': ''}, VALID | {'question': 'x'*1001}, VALID | {'question': 1}):
            with self.subTest(data=data), self.assertRaises(ValueError):
                tutor(data)

    def test_math(self):
        for f, m, expected in [('10', '2', '5'), ('-2', '4', '-0.5'), ('1', '3', '0.333333')]:
            self.assertEqual(acceleration(f, m), expected)
        for f, m in [('x', '1'), ('1', '0'), ('1', '-1'), ('1e3', '2'), (2, '1')]:
            with self.assertRaises(ValueError):
                acceleration(f, m)

    def test_config(self):
        for port, model, digest in [(0, MODEL, D), (1, 'cloud:latest', D), (1, MODEL, 'bad')]:
            with self.assertRaises(ValueError):
                LocalProvider(port, model, digest)

    def test_provider(self):
        p = LocalProvider(1, MODEL, 'sha256:' + D)
        inventory = {'models': [{'name': MODEL, 'digest': D}]}
        completion = {'model': MODEL, 'done': True, 'message': {'content': 'उत्तर'}}
        for lang in ('mr', 'hi'):
            with patch.object(p, 'request', side_effect=[inventory, completion]) as call:
                self.assertEqual(tutor(VALID | {'language': lang}, p)['answer'], 'उत्तर')
                payload = call.call_args.args[2]
                self.assertEqual(payload['keep_alive'], 0)
                self.assertIn('Marathi' if lang == 'mr' else 'Hindi', payload['messages'][0]['content'])
        for bad in ({'models': []}, {'models': [{'name': MODEL, 'digest': D, 'remote_host': 'external'}]}, {'models': [{'name': MODEL, 'digest': 'b'*64}]}):
            with patch.object(p, 'request', return_value=bad), self.assertRaises(RuntimeError):
                tutor(VALID, p)
        for bad in ({}, completion | {'done': False}, completion | {'remote_model': 'x'}, completion | {'message': []}, completion | {'message': {'content': ''}}):
            with patch.object(p, 'request', side_effect=[inventory, bad]), self.assertRaises(RuntimeError):
                tutor(VALID, p)


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.server = HTTPServer(('127.0.0.1', 0), handler())
        self.thread = threading.Thread(target=self.server.serve_forever, kwargs={'poll_interval': .01}, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.server.shutdown()
        self.thread.join()
        self.server.server_close()

    def req(self, method, path, data=None, headers=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.server.server_port, timeout=2)
        try:
            conn.request(method, path, data, headers or {})
            r = conn.getresponse()
            return r.status, r.read(), dict(r.getheaders())
        finally:
            conn.close()

    def test_get(self):
        for path in ('/', '/app.js', '/style.css', '/sw.js', '/manifest.webmanifest', '/healthz'):
            status, body, headers = self.req('GET', path)
            self.assertEqual(status, 200)
            self.assertTrue(body)
            self.assertEqual(headers['Cache-Control'], 'no-store')
        self.assertEqual(self.req('GET', '/../../etc/passwd')[0], 404)
        self.assertEqual(self.req('GET', '/', headers={'Host':'evil.example'})[0], 403)

    def test_loopback_origin_policy(self):
        port = self.server.server_port
        headers = {'Content-Type': 'application/json'}
        body = json.dumps(VALID)
        for host in (f'127.0.0.1:{port}', f'localhost:{port}'):
            with self.subTest(host=host):
                self.assertEqual(self.req('POST', '/api/tutor', body, headers | {'Host': host, 'Origin': f'http://{host}'})[0], 200)
                for origin in ('null', 'https://' + host, f'http://127.0.0.1:{port + 1}', f'http://{host}/', f'http://{host}.evil.example'):
                    self.assertEqual(self.req('POST', '/api/tutor', body, headers | {'Host': host, 'Origin': origin})[0], 403)
        self.assertEqual(self.req('POST', '/api/tutor', body, headers | {'Host': f'localhost:{port}', 'Origin': f'http://127.0.0.1:{port}'})[0], 403)
        for duplicate in ('Host', 'Origin'):
            conn = http.client.HTTPConnection('127.0.0.1', port, timeout=2)
            try:
                conn.putrequest('POST', '/api/tutor', skip_host=True)
                conn.putheader('Host', f'127.0.0.1:{port}')
                conn.putheader('Origin', f'http://127.0.0.1:{port}')
                conn.putheader(duplicate, 'https://evil.example')
                conn.putheader('Content-Type', 'application/json')
                conn.putheader('Content-Length', str(len(body.encode())))
                conn.endheaders(body.encode())
                self.assertEqual(conn.getresponse().status, 403)
            finally:
                conn.close()

    def test_post(self):
        h = {'Content-Type':'application/json'}
        status, body, _ = self.req('POST', '/api/tutor', json.dumps(VALID), h)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)['mode'], 'original-demo')
        status, body, _ = self.req('POST', '/api/acceleration', json.dumps({'force':'10','mass':'2'}), h)
        self.assertEqual(json.loads(body)['acceleration'], '5')
        for path, data, headers, expected in [('/api/tutor','{',h,400),('/api/tutor','{}',{},400),('/api/tutor','x'*8193,h,400),('/api/acceleration','[]',h,400),('/api/tutor','{}',h|{'Origin':'https://evil.example'},403),('/bad','{}',h,404)]:
            self.assertEqual(self.req('POST',path,data,headers)[0],expected)
        with patch('jp.server.tutor', side_effect=RuntimeError('secret')):
            status, body, _ = self.req('POST','/api/tutor',json.dumps(VALID),h)
            self.assertEqual(status,503)
            self.assertNotIn(b'secret',body)


class WireTests(unittest.TestCase):
    def test_wire(self):
        class Fake(BaseHTTPRequestHandler):
            def log_message(self,*args):
                pass
            def do_GET(self):
                status, body = { '/ok':(200,b'{"ok":true}'), '/error':(503,b'{}'), '/large':(200,b'x'*262145), '/array':(200,b'[]') }[self.path]
                self.send_response(status)
                self.end_headers()
                self.wfile.write(body)
        with HTTPServer(('127.0.0.1',0),Fake) as server:
            t=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True)
            t.start()
            try:
                p=LocalProvider(server.server_port,MODEL,D)
                self.assertEqual(p.request('GET','/ok'),{'ok':True})
                for path in ('/error','/large','/array'):
                    with self.assertRaises(RuntimeError):
                        p.request('GET',path)
            finally:
                server.shutdown()
                t.join()
