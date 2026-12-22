"""One fixed local-only HAG task, TLS verified, no implicit proxy or retry."""
import http.client
import json
import os
import re
import ssl
import time
from dataclasses import dataclass
from .proof import unique

TASK = '/v1/tasks/stem.explain'
MODEL = 'dhir-5b-q8'
WEIGHTS = '864d24e8572c5d781272d740ca9f6b4e56343f496dc59442a44508ebcb8d1945'
RUNTIME = '119fa78ad19fbfc66c2932c6c369e2493a3edb7a7b2da6f44b7754f29ad4428e'
LIMIT = 16384


class GatewayHold(ValueError):
    """Only fixed failure categories; no upstream details or credentials."""


@dataclass(frozen=True, repr=False)
class Gateway:
    host: str
    credential: str

    def __post_init__(self):
        if not re.fullmatch(r'[a-z0-9][a-z0-9-]{0,62}\.[a-z0-9][a-z0-9-]{0,62}\.ts\.net', self.host):
            raise GatewayHold('endpoint')
        if not re.fullmatch(r'j_[A-Za-z0-9_-]{43}',self.credential):
            raise GatewayHold('credential_scope')

    def request(self, method, payload=None):
        if os.environ.get('SSLKEYLOGFILE'):
            raise GatewayHold('tls_logging')
        deadline = time.monotonic() + 18
        context = ssl.create_default_context()
        context.verify_mode = ssl.CERT_REQUIRED
        context.check_hostname = True
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        conn = http.client.HTTPSConnection(self.host,8443,context=context,timeout=5)
        try:
            headers = {'Authorization':'Bearer '+self.credential,'Accept':'application/json',
                       'Accept-Encoding':'identity','Connection':'close'}
            body = None
            if payload is not None:
                headers['Content-Type'] = 'application/json'
                body = json.dumps(payload,ensure_ascii=True).encode()
            conn.request(method,TASK,body=body,headers=headers)
            # A bounded response; no redirects or cross-origin credential forwarding.
            if conn.sock is not None:
                conn.sock.settimeout(max(0.1,deadline-time.monotonic()))
            resp=conn.getresponse()
            if resp.status != 200:
                raise GatewayHold('admission_or_capacity')
            if resp.getheader('Content-Encoding','identity') != 'identity':
                raise GatewayHold('wire')
            parts = bytearray()
            while True:
                if time.monotonic() >= deadline:
                    raise GatewayHold('deadline')
                chunk = resp.read1(min(4096,LIMIT+1-len(parts)))
                parts.extend(chunk)
                if len(parts)>LIMIT:
                    raise GatewayHold('wire')
                if not chunk:
                    break
            result = json.loads(parts,object_pairs_hook=unique)
            if type(result) is not dict:
                raise GatewayHold('wire')
            return result
        except (OSError,http.client.HTTPException,ValueError,RecursionError) as exc:
            if isinstance(exc,GatewayHold):
                raise
            raise GatewayHold('transport') from None
        finally:
            conn.close()

    @staticmethod
    def check_identity(result):
        if any(result.get(k)!=v for k,v in {
            'app':'jigyasapath','task':'stem.explain','policy':'local-only',
            'model':MODEL,'weights_sha256':WEIGHTS,'runtime_sha256':RUNTIME,
        }.items()):
            raise GatewayHold('model_identity')

    def admit(self):
        self.check_identity(self.request('GET'))

    def complete(self,payload):
        result = self.request('POST',payload)
        self.check_identity(result)
        if result.get('inference_completed') is not True or not re.fullmatch(r'[a-f0-9]{32}',str(result.get('request_id',''))) or not isinstance(result.get('draft'),str):
            raise GatewayHold('wire')
        return result
