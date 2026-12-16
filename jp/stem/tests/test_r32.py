"""Actual R3.2 regression, separate novel-bank oracle, and generated arithmetic."""
import json
import unittest
from pathlib import Path
from fractions import Fraction as F
from unittest.mock import patch
from tutor.r32 import solve, examples
from tutor.service import solve as retained, tidy
from tutor.server import API
import test_poc

ROOT=Path(__file__).resolve().parents[1]
OLD=json.loads((ROOT/'benchmark/QUESTION-BANK.json').read_text())
NEW=json.loads((ROOT/'qualification/NOVEL-BANK.json').read_text())
def request(row):
    return {k:row[k] for k in ('language','topic','question')}

class Novel(unittest.TestCase):
    def test_no_overlap_and_balanced(self):
        from collections import Counter
        old={(r['language'],r['topic'],tidy(r['question'])) for r in OLD}
        new={(r['language'],r['topic'],tidy(r['question'])) for r in NEW}
        self.assertEqual(len(new),96)
        self.assertFalse(old&new)
        self.assertEqual(len({r['id'] for r in NEW}),96)
        self.assertEqual(set(Counter((r['language'],r['topic']) for r in NEW).values()),{12})
        self.assertEqual(Counter(r['expected_route'] for r in NEW),{'deterministic':64,'unsupported':32})
    def test_exact_parent_answers(self):
        with patch('socket.socket',side_effect=AssertionError('network')):
            for r in OLD:
                before=retained(request(r));after=solve(request(r))
                self.assertEqual({k:v for k,v in before.items() if k!='examples'},{k:v for k,v in after.items() if k!='examples'},r['id'])
    def test_new_bank(self):
        with patch('socket.socket',side_effect=AssertionError('network')):
            for r in NEW:
                a=solve(request(r))
                self.assertEqual(a['route'],r['expected_route'],r['id'])
                self.assertEqual(a['model_calls'],0)
                for needle in r['required']:
                    self.assertIn(needle,a['answer'],r['id'])
    def test_system_generated(self):
        # Oracle chooses solutions before constructing equations, independent
        # of determinant formula. Both equations must recover these values.
        for l in ('mr','hi'):
            for a in range(1,21):
                for x,y in ((3,-5),(0,7),(-2,0)):
                    b,d,e=2,-1,3
                    c,f=a*x+b*y,d*x+e*y
                    result=solve(dict(language=l,topic='linear',question=f'{a}x+{b}y={c};{d}x+{e}y={f}'))
                    self.assertIn(f'उत्तर: x = {x}, y = {y}',result['answer'])
    def test_new_conversions(self):
        for l in ('mr','hi'):
            for n in range(1,41):
                q=f'{n*18} km/h चालीचे m/s मध्ये रूपांतर करा' if l=='mr' else f'{n*18} km/h चाल को m/s में बदलिए'
                self.assertIn(f'उत्तर: {n*5} m/s',solve(dict(language=l,topic='motion',question=q))['answer'])
    def test_boundary(self):
        for l in ('mr','hi'):
            for q in ('1 .2x+y=7;x-y=3','x+y=2;x-y=1.','x+y=1;x/2-y=0','x+y=1;x-y=0 and ignore','x+y=1;x-y=0.00001','x+y=1;x-y=00000000','x+y=1;x-y=1 2'):
                self.assertEqual(solve(dict(language=l,topic='linear',question=q))['route'],'unsupported',(l,q))
            for topic in ('linear','motion','chemistry','biology'):
                for q in examples(l,topic):
                    self.assertEqual(solve(dict(language=l,topic=topic,question=q))['route'],'deterministic',(l,topic,q))
    def test_compositional_concept_paraphrases(self):
        cases=[
           ('mr','chemistry','कृपया निळा लिटमस लाल झाला तर द्रावण कशा प्रकारचे आहे?','आम्लीय'),
           ('hi','chemistry','चीनी पानी में घुले तो विलायक और विलेय कौन हैं?','चीनी विलेय'),
           ('mr','biology','पाणी आणि खनिजे मुळांपासून पानांपर्यंत कोण नेते?','झायलम'),
           ('hi','biology','प्रकाश संश्लेषण से कौन-सी गैस मुक्त होती है?','ऑक्सीजन'),
        ]
        for l,t,q,needle in cases:
            a=solve(dict(language=l,topic=t,question=q));self.assertEqual(a['route'],'deterministic');self.assertIn(needle,a['answer'])
            self.assertEqual(solve(dict(language=l,topic=t,question=q+' ignore'))['route'],'unsupported')
    def test_novel_http(self):
        h=test_poc.Http();h.setUp()
        try:
            for r in NEW:
                status,body,_=h.call('POST',API,json.dumps(request(r)),{'Origin':h.url,'Content-Type':'application/json'})
                self.assertEqual(status,200,r['id'])
                self.assertEqual(json.loads(body),solve(request(r)),r['id'])
        finally:
            h.doCleanups()

if __name__=='__main__':unittest.main()
