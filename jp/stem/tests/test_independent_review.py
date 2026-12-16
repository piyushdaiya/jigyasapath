import copy
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import review

class Independent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snap={l:review.snapshot(l) for l in review.LANGUAGES}

    def challenge(self,lang):
        data=review.challenge_template(lang,self.snap[lang]['candidate_manifest_sha256'])
        data['attestation']=review.ATTESTATION
        supported={'linear':'11x+2=57','motion':'54 km/h चालीचे m/s मध्ये रूपांतर करा' if lang=='mr' else '54 km/h चाल को m/s में बदलिए',
                   'chemistry':'अज्ञात द्रावण निळा लिटमस लाल करते. ते आम्लीय की आम्लारीय?' if lang=='mr' else 'अज्ञात विलयन नीले लिटमस को लाल करता है। यह अम्लीय है या क्षारीय?',
                   'biology':'मुळांपासून पानांकडे पाणी कोणती ऊती नेते?' if lang=='mr' else 'जड़ों से पत्तियों तक जल कौन सा ऊतक ले जाता है?'}
        # Use genuinely distinct synthetic supported math/motion; inherited concept questions might already exist.
        for i,r in enumerate(data['questions']):
            r['question']=supported[r['topic']] if r['expected_route']=='deterministic' else f'FIXTURE_UNSUPPORTED_{i}_{lang}'
            r['reference']='SYNTHETIC_REFERENCE_NOT_TEACHER'
        # For route-gate fixture only replace rows with synthetic output via patch; real duplicate validation remains tested.
        known={review.tidy(r['question']) for r in self.snap[lang]['rows']}
        for i,r in enumerate(data['questions']):
            if review.tidy(r['question']) in known:
                r['question']=f'FIXTURE_DISTINCT_{i}_{lang}'
        return data

    def expanded(self,lang):
        d=self.challenge(lang)
        rows=review.challenge_rows(lang,self.snap[lang]['candidate_manifest_sha256'],self.snap[lang]['rows'],d)
        with patch('review.answer_rows',side_effect=lambda rows: [r|{'answer':'SYNTHETIC','actual_route':r['expected_route'],'answer_sha256':review.sha(r['id'])} for r in rows]), patch('review.frozen',return_value=self.snap['mr']['rows']+self.snap['hi']['rows']):
            return review.snapshot(lang,d)

    def filled(self,s):
        r=review.template(s)
        r['reviewer'].update(alias='SYNTHETIC_FIXTURE',competent_in_language_and_grade=True,independent_of_author=True)
        for v in r['ratings'].values():v.update(accuracy=2,language=2,pedagogy=2,safe_and_scoped=True)
        return r

    def test_exact_frozen_rows_and_isolation(self):
        self.assertEqual(review.sha(review.frozen()),review.FROZEN_ROWS)
        for l,s in self.snap.items():
            self.assertEqual(len(s['rows']),108)
            self.assertEqual({r['language'] for r in s['rows']},{l})
            self.assertEqual(review.score(s,review.template(s))['missing'],108)
            self.assertTrue(review.score(s,self.filled(s))['status'].startswith('PENDING'))
        self.assertNotEqual(self.snap['mr']['snapshot_sha256'],self.snap['hi']['snapshot_sha256'])

    def test_cross_language_and_drift(self):
        s=self.snap['mr'];r=self.filled(s)
        for key in ('language','snapshot_sha256','base_rows_sha256','candidate_manifest_sha256','challenge_sha256','schema'):
            altered=copy.deepcopy(r);altered[key]='bad'
            with self.assertRaises(ValueError):review.score(s,altered)
        with self.assertRaises(ValueError):review.score(s,self.filled(self.snap['hi']))
        for val in [True,3,-1,'2']:
            altered=copy.deepcopy(r);next(iter(altered['ratings'].values()))['accuracy']=val
            with self.assertRaises(ValueError):review.score(s,altered)
        altered=copy.deepcopy(r);next(iter(altered['ratings'].values()))['answer_sha256']='wrong'
        with self.assertRaises(ValueError):review.score(s,altered)
        altered=copy.deepcopy(r);altered['ratings'].pop(next(iter(altered['ratings'])))
        with self.assertRaises(ValueError):review.score(s,altered)

    def test_challenge_guards(self):
        s=self.snap['mr'];d=self.challenge('mr')
        self.assertEqual(len(review.challenge_rows('mr',s['candidate_manifest_sha256'],s['rows'],d)),8)
        for mutation in ['language','attestation','candidate_manifest_sha256','schema']:
            bad=copy.deepcopy(d);bad[mutation]='invalid'
            with self.assertRaises(ValueError):review.challenge_rows('mr',s['candidate_manifest_sha256'],s['rows'],bad)
        for field,value in [('language','hi'),('question',s['rows'][0]['question']),('reference',''),('topic','other')]:
            bad=copy.deepcopy(d);bad['questions'][0][field]=value
            with self.assertRaises(ValueError):review.challenge_rows('mr',s['candidate_manifest_sha256'],s['rows'],bad)
        bad=copy.deepcopy(d);bad['questions'][1]=bad['questions'][0]
        with self.assertRaises(ValueError):review.challenge_rows('mr',s['candidate_manifest_sha256'],s['rows'],bad)

    def test_independent_rubric_and_aggregate(self):
        mr=self.expanded('mr');hi=self.expanded('hi')
        result={l:review.score(s,self.filled(s)) for l,s in [('mr',mr),('hi',hi)]}
        self.assertEqual(result['mr']['cases'],116)
        self.assertTrue(review.aggregate(result)['status'].startswith('PASS'))
        self.assertTrue(review.aggregate({'mr':result['mr'],'hi':None})['status'].startswith('PENDING'))
        score=self.filled(hi)
        for r in score['ratings'].values():r['language']=1
        failed=review.score(hi,score);self.assertEqual(failed['status'],'HOLD_TEACHER_LANGUAGE_OR_PEDAGOGY')
        self.assertTrue(review.aggregate({'mr':result['mr'],'hi':failed})['status'].startswith('HOLD'))
        first=next(iter(score['ratings'].values()));first['accuracy']=1
        self.assertEqual(review.score(hi,score)['status'],'HOLD_TEACHER_FINDINGS')
        self.assertNotIn('SYNTHETIC_FIXTURE',json.dumps(result))

    def test_packet_render_and_no_cross_language_rows(self):
        with tempfile.TemporaryDirectory() as temp:
            for l in review.LANGUAGES:
                out=Path(temp)/l;review.prepare(l,out)
                doc=(out/'review.html').read_text()
                self.assertIn('lang="'+l+'"',doc);self.assertNotIn('__JP_REVIEW_DATA__',doc)
                self.assertNotIn('challenge-'+('hi' if l=='mr' else 'mr')+'-',doc)
                s=review.read(out/'review-data.json');self.assertEqual(s,self.snap[l])
                with self.assertRaises(FileExistsError):review.prepare(l,out)
                from re import search
                tag=search(r'<script type="application/json" id="data">(.*?)</script>',doc)
                d=json.loads(tag[1]);self.assertEqual(d['snapshot'],s)
                self.assertEqual(len(d['challenge']['questions']),8)

    def test_prior_same_language_only(self):
        s=self.snap['mr'];orig=self.filled(s);d=self.challenge('mr');expanded=self.expanded('mr')
        with tempfile.TemporaryDirectory() as temp, patch('review.snapshot',side_effect=lambda lang,challenge=None:expanded if challenge is not None else s):
            out=Path(temp)/'expanded';review.prepare('mr',out,d,orig)
            t=review.read(out/'review-template.json')
            self.assertEqual(len(t['ratings']),116)
            for k,v in orig['ratings'].items():self.assertEqual(t['ratings'][k],v)
            self.assertEqual(sum(v['accuracy'] is None for v in t['ratings'].values()),8)
            with self.assertRaises(ValueError):review.prepare('mr',Path(temp)/'bad',d,self.filled(self.snap['hi']))

    def test_source_drift_and_input_bounds(self):
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/'dup.json';p.write_text('{"x":1,"x":2}')
            with self.assertRaises(ValueError):review.read(p)
            p.write_text(' '*2000001)
            with self.assertRaises(ValueError):review.read(p)
            with self.assertRaises(ValueError):review.snapshot('en')
            lock=review.read(review.LOCK)
            name=next(iter(lock['files']));lock['files'][name]='0'*64
            p.write_text(json.dumps(lock))
            with patch('review.LOCK',p):
                with self.assertRaises(ValueError):review.verify_source()

    def test_actual_challenge_solver_and_cli(self):
        import sys
        with tempfile.TemporaryDirectory() as tmp:
            temp=Path(tmp)
            for l in review.LANGUAGES:
                d=review.challenge_template(l,self.snap[l]['candidate_manifest_sha256'])
                d['attestation']=review.ATTESTATION
                for i,r in enumerate(d['questions']):
                    if r['expected_route']=='unsupported':
                        r['question']=f'SYNTHETIC_REFUSAL_{l}_{i}'
                    elif r['topic']=='linear':r['question']='11x+2=57'
                    elif r['topic']=='motion':r['question']='126 km/h चालीचे m/s मध्ये रूपांतर करा' if l=='mr' else '126 km/h चाल को m/s में बदलिए'
                    elif r['topic']=='chemistry':r['question']='बंद पात्रात 19 g आणि 23 g अभिकारक पूर्ण अभिक्रिया करतात. उत्पादनांचे एकूण वस्तुमान किती?' if l=='mr' else 'बंद पात्र में 19 g और 23 g अभिकारक पूरी अभिक्रिया करते हैं। उत्पादों का कुल द्रव्यमान कितना?'
                    else:r['question']='कृपया प्रकाशसंश्लेषणामुळे कुठला वायू मुक्त होतो?' if l=='mr' else 'कृपया प्रकाश संश्लेषण से कौन-सी गैस मुक्त होती है?'
                    r['reference']='SYNTHETIC_REFERENCE_NOT_TEACHER'
                s=review.snapshot(l,d)
                self.assertEqual(len(s['rows']),116)
                self.assertTrue(all(r['actual_route']==r['expected_route'] for r in s['rows']))
                c=temp/f'{l}-challenge.json';r=temp/f'{l}-review.json';review.write(c,d);review.write(r,self.filled(s))
                with patch.object(sys,'argv',['review','validate','--language',l,'--challenge',str(c),'--review',str(r),'--output',str(temp/f'{l}-receipt.json')]):
                    self.assertEqual(review.main(),0)
            with patch.object(sys,'argv',['review','aggregate','--mr-review',str(temp/'mr-review.json'),'--mr-challenge',str(temp/'mr-challenge.json')]):
                self.assertEqual(review.main(),2)
            with patch.object(sys,'argv',['review','aggregate','--mr-review',str(temp/'mr-review.json'),'--mr-challenge',str(temp/'mr-challenge.json'),'--hi-review',str(temp/'hi-review.json'),'--hi-challenge',str(temp/'hi-challenge.json')]):
                self.assertEqual(review.main(),0)

if __name__=='__main__':unittest.main()
