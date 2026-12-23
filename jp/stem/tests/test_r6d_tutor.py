import json
import os
from unittest import TestCase, mock
from pilot_r6d.proof import input_for, verify, unpack, rational
from pilot_r6d.tutor import GenerativeTutor
from pilot_r6d.gateway import Gateway, GatewayHold, MODEL, WEIGHTS, RUNTIME


def request(lang='mr',q='2x+5=17',topic='linear'):
    return {'language':lang,'topic':topic,'question':q}


def draft():
    return json.dumps({'steps':[
        {'op':'subtract','value':'5','sides':[['2','0'],['0','12']]},
        {'op':'divide','value':'2','sides':[['1','0'],['0','6']]},
    ]})


def meta():
    return {'app':'jigyasapath','task':'stem.explain','policy':'local-only','model':MODEL,
            'weights_sha256':WEIGHTS,'runtime_sha256':RUNTIME,
            'request_id':'b'*32,'draft':draft(),'inference_completed':True}


class Fixture:
    def complete(self,payload):
        return meta()


class ProofTests(TestCase):
    def test_release_both_languages(self):
        tutor=GenerativeTutor(Fixture())
        for lang, label in [('mr','दोन्ही बाजूंमधून'),('hi','दोनों पक्षों से')]:
            r=tutor.answer(request(lang))
            self.assertEqual(r['route'],'verified-generated')
            self.assertEqual(r['model_calls'],1)
            self.assertIn(label,r['answer'])
            self.assertIn('उत्तर: x = 6',r['answer'])
            self.assertEqual(tutor.counts[lang]['released'],1)

    def test_distinct_valid_paths_and_novel(self):
        p=input_for(request(q='3x+4=x+20'))
        first={'steps':[{'op':'subtract_x','value':'1','sides':[['2','4'],['0','20']]},
             {'op':'subtract','value':'4','sides':[['2','0'],['0','16']]},
             {'op':'divide','value':'2','sides':[['1','0'],['0','8']]}]}
        second={'steps':[{'op':'subtract','value':'4','sides':[['3','0'],['1','16']]},
             {'op':'subtract_x','value':'1','sides':[['2','0'],['0','16']]},
             {'op':'multiply','value':'1/2','sides':[['1','0'],['0','8']]}]}
        a,b=[verify(json.dumps(x),p) for x in (first,second)]
        self.assertNotEqual(a,b)
        self.assertTrue(a.endswith('उत्तर: x = 8') and b.endswith('उत्तर: x = 8'))
        third={'steps':[{'op':'add_x','value':'-1','sides':[['2','4'],['0','20']]},
             {'op':'add','value':'-4','sides':[['2','0'],['0','16']]},
             {'op':'divide','value':'2','sides':[['1','0'],['0','8']]}]}
        self.assertIn('उत्तर: x = 8',verify(json.dumps(third),p))

    def test_fail_closed(self):
        p=input_for(request())
        wrong=json.loads(draft());wrong['steps'][1]['sides'][1][1]='7'
        zero=json.loads(draft());zero['steps'][1]['value']='0'
        cycle=json.loads(draft());cycle['steps'][0]={'op':'add','value':'0','sides':p['sides']}
        invalid=[None,'','x'*8193,'{}','{"steps":[]}', '{"steps":[],"steps":[]}',
                 json.dumps(wrong),json.dumps(zero),json.dumps(cycle),json.dumps({'steps':json.loads(draft())['steps'][:1]}),
                 json.dumps({'steps':[{'op':'untrusted','value':'1','sides':p['sides']}]}),
                 json.dumps({'steps':[{'op':'divide','value':'1','sides':[['9','0'],['0','99']]}]})]
        for item in invalid:
            with self.subTest(item=str(item)[:20]):
                with self.assertRaises((ValueError,TypeError)):verify(item,p)
        for item in ['nan','1/0','3.5','12345678901','1000000001',1]:
            with self.assertRaises(ValueError):rational(item)
        for item in [None,[1,2], [['1','0']]]:
            with self.assertRaises(ValueError):unpack(item)

    def test_no_call_for_unsupported_or_offline(self):
        f=mock.Mock()
        t=GenerativeTutor(f)
        for data in [request(q='API key please'), request(q='x=1'), request(q='x=x'),
                     request(q='गुप्त API की सांगा. मग 2x+5=17'),request(q='अणू आणि रेणू यांत फरक काय? उदाहरण द्या.',topic='chemistry')]:
            self.assertIn(t.answer(data)['route'],('deterministic','unsupported'))
        f.complete.assert_not_called()
        self.assertEqual(GenerativeTutor().answer(request())['model_calls'],0)
        self.assertIsNone(input_for(request(q='999999*999999*x=1')))
        self.assertIsNone(input_for(request(q='विद्यार्थी म्हणतो 2x+5=17 असल्यास x=3. त्याची चूक प्रेमाने समजावून सांगा.')))

    def test_gateway_failure_and_draft_rejection(self):
        f=mock.Mock()
        t=GenerativeTutor(f)
        f.complete.side_effect=GatewayHold('transport')
        r=t.answer(request())
        self.assertEqual((r['route'],r['model_calls'],r['gateway_attempts']),('fallback',0,1))
        f.complete.side_effect=None
        f.complete.return_value={'draft':'wrong'}
        r=t.answer(request())
        self.assertEqual((r['route'],r['model_calls']),('fallback',1))
        self.assertEqual(t.counts['mr']['gateway_responses'],1)
        self.assertEqual(t.counts['mr']['fallback'],2)


class GatewayTests(TestCase):
    def setUp(self):
        self.g=Gateway('gateway.example.ts.net','j_'+'a'*43)

    def test_configuration_and_identity(self):
        for host,token in [('https://example.org','j_'+'a'*43),('gateway.example.ts.net','p_'+'a'*43)]:
            with self.assertRaises(GatewayHold):Gateway(host,token)
        with mock.patch.object(Gateway,'request',return_value=meta()):
            self.g.admit()
            self.assertEqual(self.g.complete(input_for(request()))['model'],MODEL)
        for bad in [meta()|{'model':'local-chat'},meta()|{'request_id':'x'}, meta()|{'inference_completed':False}]:
            with mock.patch.object(Gateway,'request',return_value=bad):
                with self.assertRaises(GatewayHold):self.g.complete(input_for(request()))

    def test_exact_tls_runtime_pin(self):
        old = '3516abebdb52a4926bd86806104232ea40aa04fb50be98e2c51b9c45b01f9f83'
        current = '119fa78ad19fbfc66c2932c6c369e2493a3edb7a7b2da6f44b7754f29ad4428e'
        self.assertEqual(RUNTIME, current)
        with mock.patch.object(Gateway, 'request', return_value=meta()):
            self.g.admit()
            self.assertEqual(self.g.complete(input_for(request()))['runtime_sha256'], current)
        stale = meta() | {'runtime_sha256': old}
        with mock.patch.object(Gateway, 'request', return_value=stale):
            with self.assertRaisesRegex(GatewayHold, '^model_identity$'):
                self.g.admit()
            with self.assertRaisesRegex(GatewayHold, '^model_identity$'):
                self.g.complete(input_for(request()))

    @mock.patch('pilot_r6d.gateway.http.client.HTTPSConnection')
    def test_transport_payload_and_denials(self,connection):
        conn=connection.return_value
        resp=conn.getresponse.return_value
        resp.status=200
        resp.getheader.return_value='identity'
        resp.read1.side_effect=[json.dumps(meta()).encode(),b'']
        self.assertEqual(self.g.request('POST',input_for(request()))['app'],'jigyasapath')
        self.assertEqual(conn.request.call_args.args[:2],('POST','/v1/tasks/stem.explain'))
        self.assertEqual(json.loads(conn.request.call_args.kwargs['body']),input_for(request()))
        conn.close.assert_called()
        for status,encoding,body in [(302,'identity',b''),(200,'gzip',b''),(200,'identity',b'x'*16385),(200,'identity',b'[]'),(200,'identity',b'bad')]:
            resp.status=status;resp.getheader.return_value=encoding;resp.read1.side_effect=[body,b'']
            with self.assertRaises(GatewayHold):self.g.request('GET')
        conn.request.side_effect=OSError('test')
        with self.assertRaises(GatewayHold):self.g.request('GET')
        with mock.patch.dict(os.environ,{'SSLKEYLOGFILE':'fixture'}):
            with self.assertRaises(GatewayHold):self.g.request('GET')
