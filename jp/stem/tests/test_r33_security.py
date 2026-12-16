"""R3 security and pipeline tests: executable negative cases, no educator data."""
import base64
import contextlib
import hashlib
from html.parser import HTMLParser
import io
import json
import os
from pathlib import Path
import random
import re
import runpy
import stat
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
import benchmark_local
import review
from tutor.retained_r2 import gateway

class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.csp='';self.blocks={};self.active=None;self.labels=[];self.ids=set();self.heads=[];self.item=None
    def handle_starttag(self,tag,attrs):
        attr=dict(attrs)
        if attr.get('http-equiv')=='Content-Security-Policy':self.csp=attr['content']
        if 'id' in attr:self.ids.add(attr['id'])
        if tag in ('style','script') and attr.get('type')!='application/json':
            self.active=tag;self.blocks[tag]=''
        if tag=='label':
            self.labels.append(attr.get('for'));self.item=('label','')
        if tag in ('h1','h2','h3'):self.item=(tag,'')
    def handle_data(self,data):
        if self.active:self.blocks[self.active]+=data
        if self.item:self.item=(self.item[0],self.item[1]+data)
    def handle_endtag(self,tag):
        if self.active==tag:self.active=None
        if self.item and self.item[0]==tag:self.heads.append(self.item);self.item=None

class ReviewSecurity(unittest.TestCase):
    def test_hashes_and_static_accessible_names(self):
        with tempfile.TemporaryDirectory() as t:
            for lang in review.LANGUAGES:
                out=Path(t)/lang;review.prepare(lang,out)
                doc=(out/'review.html').read_text();page=Page();page.feed(doc)
                self.assertNotIn('unsafe-inline',page.csp)
                self.assertIn("default-src 'none'",page.csp)
                self.assertIn("connect-src 'none'",page.csp)
                self.assertIn("base-uri 'none'",page.csp)
                for tag,directive in [('style','style-src'),('script','script-src')]:
                    digest=base64.b64encode(hashlib.sha256(page.blocks[tag].encode()).digest()).decode()
                    self.assertIn(f"{directive} 'sha256-{digest}'",page.csp)
                self.assertTrue(all(x and x in page.ids for x in page.labels))
                self.assertTrue(all(text.strip() for _,text in page.heads))
                self.assertNotIn('__JP_LABEL_',doc)
                self.assertEqual(stat.S_IMODE((out/'review.html').stat().st_mode),0o600)

    def test_csp_payload_cannot_close_data_tag(self):
        data={'text':review.read(review.ROOT/'qualification/teacher-mr-labels.json'),'value':'</script><script>bad()</script>&'}
        doc=review.render_html('mr',data)
        raw=re.search(r'<script type="application/json" id="data">(.*?)</script>',doc)[1]
        self.assertEqual(json.loads(raw)['value'],data['value'])
        self.assertNotIn('<script>bad()',doc)

    def test_regular_private_exclusive_io(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t);target=root/'test.json';review.write(target,{'data':1})
            self.assertEqual(stat.S_IMODE(target.stat().st_mode),0o600)
            self.assertEqual(review.read(target),{'data':1})
            with self.assertRaises(FileExistsError):review.write(target,{'data':2})
            link=root/'link.json';link.symlink_to(target)
            with self.assertRaises(OSError):review.read(link)
            with self.assertRaises(OSError):review.write(link,{'data':2})
            hard=root/'hard.json';os.link(target,hard)
            with self.assertRaisesRegex(ValueError,'single_link'):review.read(hard)
            fifo=root/'fifo.json';os.mkfifo(fifo)
            with self.assertRaisesRegex(ValueError,'regular'):review.read(fifo)
            with self.assertRaises((ValueError,OSError)):review.read(root)

    def test_cli_has_no_arbitrary_path_arguments(self):
        for args in [('prepare','--language','mr','--output','../../bad'),('validate','--language','hi','--review','/etc/passwd'),('aggregate','--mr-review','/etc/passwd')]:
            with patch.object(sys,'argv',['review',*args]),contextlib.redirect_stderr(io.StringIO()),self.assertRaises(SystemExit) as cm:
                review.main()
            self.assertEqual(cm.exception.code,2)
        with tempfile.TemporaryDirectory() as t,patch('review.Path.cwd',return_value=Path(t)):
            for lang in review.LANGUAGES:
                with patch.object(sys,'argv',['review','prepare','--language',lang]):self.assertEqual(review.main(),0)
                self.assertTrue((Path(t)/('teacher-'+lang)/'review.html').is_file())
            with patch.object(sys,'argv',['review','prepare','--language','mr','--prior-review']),self.assertRaisesRegex(ValueError,'prior_requires_challenge'):
                review.main()
            with patch.object(sys,'argv',['review','aggregate']),self.assertRaisesRegex(ValueError,'select_language'):
                review.main()
            existing=Path(t)/'mr-challenge.json';existing.symlink_to(Path(t)/'teacher-hi/review-data.json')
            with patch.object(sys,'argv',['review','prepare','--language','mr','--challenge']),self.assertRaises(OSError):
                review.main()

class Gateway(unittest.TestCase):
    def test_markup_equivalence_and_linear_adversarial(self):
        # Legacy expression only in test; bounded deterministic differential inputs.
        old=re.compile(r'<\s*/?\s*[a-zA-Z][^>]*>|https?://|javascript:|www\.',re.I)
        cases=['<a>','<  /  a>','<a<zzz>','<\tİ>','<\u00a0K>','<3>','< a','< / /a>','https://','WWW.','javaſcript:','नमस्कार','<a>\n']
        rng=random.Random(44)
        for _ in range(2500):cases.append(''.join(rng.choice('<>/; abcIİıſK\t\n\u00a0हऔ') for _ in range(rng.randrange(0,80))))
        for x in cases:self.assertEqual(bool(old.search(x)),gateway.markup_or_link(x),repr(x))
        start=time.perf_counter()
        for _ in range(50):
            self.assertFalse(gateway.markup_or_link('<'+' '*5998+'>'))
            self.assertFalse(gateway.markup_or_link('<a'*3000))
        self.assertLess(time.perf_counter()-start,2,'linear adversarial scan budget')

    def test_payload_response_and_transport(self):
        good={'language':'mr','topic':'linear','question':'2x=4'}
        data={'choices':[{'finish_reason':'stop','message':{'role':'assistant','content':'मराठी उत्तर योग्य आहे'}}]}
        self.assertEqual(gateway.request_payload(good)['model'],gateway.MODEL)
        self.assertEqual(gateway.extract_answer(data),'मराठी उत्तर योग्य आहे')
        for bad in [None,{},good|{'language':'en'},good|{'topic':'bad'},good|{'question':'\0'}]:
            with self.assertRaises(gateway.Hold):gateway.request_payload(bad)
        for bad in [None,{}, {'choices':[]},{'choices':[{'finish_reason':'length'}]}, {'choices':[{'finish_reason':'stop','message':{'role':'tool','content':'मराठी उत्तर'}}]}]:
            with self.assertRaises(gateway.Hold):gateway.extract_answer(bad)
        for content in ['<a>मराठी उत्तर योग्य आहे','https://foo.test मराठी उत्तर','English','','\x00']:
            altered=json.loads(json.dumps(data));altered['choices'][0]['message']['content']=content
            with self.assertRaises(gateway.Hold):gateway.extract_answer(altered)
        with self.assertRaises(gateway.Hold):gateway.Client('bad')
        class Response:
            status=200
            def __init__(self,raw,status=200):self.raw=raw;self.status=status
            def __enter__(self):return self
            def __exit__(self,*_):return False
            def read(self,n):return self.raw[:n]
        class Opener:
            def __init__(self,response):self.response=response
            def open(self,request,timeout):
                if isinstance(self.response,Exception):raise self.response
                return self.response
        wire=json.dumps(data).encode()
        self.assertEqual(gateway.Client('a'*64,Opener(Response(wire))).ask(good),'मराठी उत्तर योग्य आहे')
        for outcome in [Response(b'x'*(gateway.MAX_RESPONSE+1)),Response(b'bad'),Response(wire,201),URLError('fixture'),TimeoutError(),OSError(),HTTPError('http://127.0.0.1',500,'fixture',{},None)]:
            with self.assertRaises(gateway.Hold):gateway.Client('a'*64,Opener(outcome)).ask(good)
        self.assertIsNone(gateway.NoRedirect().redirect_request())

class Benchmark(unittest.TestCase):
    def test_stats_and_real_loopback(self):
        s=benchmark_local.stats([1.0,2.0,3.0])
        self.assertEqual(s,{'samples':3,'p50_ms':2.0,'p95_ms':3.0,'max_ms':3.0})
        result=benchmark_local.run(1)
        self.assertEqual(result['bank_questions'],216)
        self.assertTrue(result['identical_direct_and_http'])
        self.assertEqual(result['model_calls'],0)

if __name__=='__main__':unittest.main()
