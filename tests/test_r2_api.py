import unittest
from unittest.mock import Mock,patch
from fastapi.testclient import TestClient
from jp_r2.api import create_app,from_env
VALID={'language':'mr','topic':'motion','question':'बल?'}
class ApiTests(unittest.TestCase):
    def test_demo(self):
        with TestClient(create_app()) as c:
            self.assertEqual(c.get('/healthz').json()['mode'],'original-demo')
            self.assertEqual(c.post('/api/tutor',json=VALID).json()['mode'],'original-demo')
            for data in ({},VALID|{'language':'en'},[]):self.assertEqual(c.post('/api/tutor',json=data).status_code,400)
            self.assertEqual(c.post('/api/tutor',content='x').status_code,400)
            self.assertEqual(c.post('/api/tutor',content='x'*8193,headers={'content-type':'application/json'}).status_code,413)
            self.assertEqual(c.post('/api/tutor',content='{',headers={'content-type':'application/json'}).status_code,400)
    def test_origin(self):
        with self.assertRaises(ValueError):create_app(origin_token='short')
        with self.assertRaises(ValueError):create_app(provider=Mock(),origin_token='a'*43)
        with TestClient(create_app(origin_token='a'*43)) as c:
            self.assertEqual(c.post('/api/tutor',json=VALID).status_code,401)
            self.assertEqual(c.post('/api/tutor',json=VALID,headers={'x-jp-origin-token':'x'*43}).status_code,401)
            self.assertEqual(c.post('/api/tutor',json=VALID,headers={'x-jp-origin-token':'a'*43}).status_code,200)
    def test_provider(self):
        p=Mock();p.answer.return_value='उत्तर'
        with TestClient(create_app(p)) as c:
            self.assertEqual(c.get('/healthz').json()['mode'],'isolated-model-trial')
            self.assertEqual(c.post('/api/tutor',json=VALID).json()['answer'],'उत्तर')
            p.answer.side_effect=RuntimeError('secret')
            r=c.post('/api/tutor',json=VALID);self.assertEqual(r.status_code,503);self.assertNotIn('secret',r.text)
    def test_config(self):
        for mode,extra in [('demo',{}),('origin-demo',{'JP_ORIGIN_TOKEN':'a'*43}),('isolated-trial',{'JP_OLLAMA_PORT':'12345','JP_MODEL':'jp-test:latest','JP_MODEL_DIGEST':'a'*64})]:
            with patch.dict('os.environ',{'JP_MODE':mode}|extra,clear=True):self.assertIsNotNone(from_env())
        with patch.dict('os.environ',{'JP_MODE':'bad'},clear=True),self.assertRaises(ValueError):from_env()
