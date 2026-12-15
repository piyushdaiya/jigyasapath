"""Bounded, local-only tutoring provider and original demonstration lessons."""
import http.client
import json
import re
from decimal import Decimal

LESSONS = {
    'motion': {'mr': 'परिणामी बल = वस्तुमान × त्वरण. उदाहरण: 2 kg वर 10 N बल असल्यास त्वरण 5 m/s².', 'hi': 'परिणामी बल = द्रव्यमान × त्वरण। उदाहरण: 2 kg पर 10 N बल से त्वरण 5 m/s² होगा।'},
    'linear': {'mr': 'समीकरणाच्या दोन्ही बाजूंवर समान क्रिया करा. 2x + 3 = 11 असल्यास x = 4.', 'hi': 'समीकरण के दोनों पक्षों पर समान क्रिया करें। 2x + 3 = 11 में x = 4 है।'},
}


def validate(data):
    if not isinstance(data, dict) or set(data) != {'language', 'topic', 'question'}:
        raise ValueError('invalid fields')
    lang, topic, question = (data[k] for k in ('language', 'topic', 'question'))
    if not all(isinstance(v, str) for v in (lang, topic, question)):
        raise ValueError('invalid types')
    if lang not in ('mr', 'hi') or topic not in LESSONS or not 1 <= len(question.strip()) <= 1000:
        raise ValueError('invalid input')
    return lang, topic, question.strip()


def acceleration(force, mass):
    if not all(isinstance(v, str) and re.fullmatch(r'-?\d{1,8}(?:\.\d{1,6})?', v) for v in (force, mass)):
        raise ValueError('invalid number')
    if Decimal(mass) <= 0:
        raise ValueError('mass must be positive')
    return str((Decimal(force) / Decimal(mass)).quantize(Decimal('0.000001')).normalize())


class LocalProvider:
    def __init__(self, port, model, digest):
        if not 1 <= port <= 65535 or not re.fullmatch(r'jp-[a-z0-9-]+:latest', model) or not re.fullmatch(r'(?:sha256:)?[a-f0-9]{64}', digest):
            raise ValueError('invalid provider configuration')
        self.port, self.model, self.digest = port, model, digest.removeprefix('sha256:')

    def request(self, method, path, payload=None):
        conn = http.client.HTTPConnection('127.0.0.1', self.port, timeout=90)
        try:
            conn.request(method, path, None if payload is None else json.dumps(payload), {'Content-Type': 'application/json', 'Accept-Encoding': 'identity'})
            response = conn.getresponse()
            if response.status != 200 or response.getheader('Content-Encoding', 'identity') != 'identity':
                raise RuntimeError('provider unavailable')
            raw = response.read(262145)
            if len(raw) > 262144:
                raise RuntimeError('provider response too large')
            result = json.loads(raw)
            if not isinstance(result, dict):
                raise RuntimeError('invalid provider response')
            return result
        finally:
            conn.close()

    def answer(self, lang, topic, question):
        models = self.request('GET', '/api/tags').get('models', [])
        if not any(isinstance(m, dict) and m.get('name') == self.model and str(m.get('digest', '')).removeprefix('sha256:') == self.digest and not m.get('remote_host') and not m.get('remote_model') for m in models):
            raise RuntimeError('model identity not admitted')
        language = 'Marathi' if lang == 'mr' else 'Hindi'
        result = self.request('POST', '/api/chat', {'model': self.model, 'stream': False, 'keep_alive': 0, 'options': {'num_ctx': 2048, 'num_predict': 384, 'temperature': 0.2}, 'messages': [{'role': 'system', 'content': f'You are a grade 9 STEM tutor. Respond in {language}. Explain safely, give a hint and short example. Do not invent textbook citations. If uncertain say so. Original reference note: {LESSONS[topic][lang]}'}, {'role': 'user', 'content': question}]})
        message = result.get('message', {})
        answer = message.get('content') if isinstance(message, dict) else None
        if result.get('model') != self.model or result.get('done') is not True or result.get('remote_host') or result.get('remote_model') or not isinstance(answer, str) or not 1 <= len(answer.strip()) <= 12000:
            raise RuntimeError('invalid completion')
        return answer


def tutor(data, provider=None):
    lang, topic, question = validate(data)
    if provider is None:
        return {'answer': LESSONS[topic][lang], 'mode': 'original-demo', 'source': 'JP original example; not textbook verified'}
    return {'answer': provider.answer(lang, topic, question), 'mode': 'local-ai', 'source': 'JP original example; AI response not educator verified'}
