"""Signed synthetic assertions, real crypto and a real Unix-socket origin."""
import base64
import email.message
import http.client
import json
from pathlib import Path
import socket
import ssl
import tempfile
import threading
import time
import unittest
from datetime import datetime, timedelta, timezone
from unittest.mock import patch
from urllib.parse import urlencode

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa, padding
from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
import review
from pilot_r5.store import Rejected
from pilot_r6c.access import AccessConfig, KeyCache, verify, HOST, ORIGIN, fetch_keys, parse_keys, CERT_PATH
from pilot_r6c.server import HostedServer
from pilot_r6c.store import HostedStore, initialize, SESSION_TTL

CONFIG=AccessConfig('https://fixture.cloudflareaccess.com','a'*64)
PRIVATE=rsa.generate_private_key(public_exponent=65537,key_size=2048)
OTHER=rsa.generate_private_key(public_exponent=65537,key_size=2048)
DIST=review.REPO/'.jp-evidence/stem/private-dist'

def jwk(private=PRIVATE,kid='fixture-key'):
    value=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()))
    return dict(value,kid=kid,alg='RS256',use='sig')

def claims(subject='fixture-user',**extra):
    now=int(time.time())
    return dict(iss=CONFIG.issuer,aud=[CONFIG.audience],sub=subject,type='app',
                iat=now-1,exp=now+3600,**{}) | extra

def sign(subject='fixture-user',private=PRIVATE,kid='fixture-key',**extra):
    return jwt.encode(claims(subject,**extra),private,algorithm='RS256',headers={'kid':kid})

def headers(token):
    result=email.message.Message()
    if token is not None:
        result['Cf-Access-Jwt-Assertion']=token
    return result

def cache():
    return KeyCache(CONFIG,lambda _: {'keys':[jwk()]})

def admission(subject):
    return verify(headers(sign(subject)),CONFIG,cache())

class AccessTests(unittest.TestCase):
    def test_valid_and_invalid(self):
        c=cache()
        self.assertEqual(verify(headers(sign(role='admin',email='fixture@example.invalid')),CONFIG,c).subject,'fixture-user')
        bad=[None,'x',sign(private=OTHER),sign(aud=['a'*64,'b'*64]),sign(aud='a'*64),
             sign(iss='https://other.cloudflareaccess.com'),sign(type='service'),sign(sub=''),
             sign(exp=int(time.time())-100),sign(iat=int(time.time())+100),
             sign(nbf=int(time.time())+100),sign(common_name='service'),sign(exp=True),
             jwt.encode(claims(),'fixture secret with 32 bytes minimum',algorithm='HS256',headers={'kid':'fixture-key'}),
             sign(kid='missing')]
        for value in bad:
            with self.subTest(value=bad.index(value)),self.assertRaises(Rejected):
                verify(headers(value),CONFIG,c)
        duplicate=headers(sign())
        duplicate['Cf-Access-Jwt-Assertion']=sign()
        with self.assertRaises(Rejected):verify(duplicate,CONFIG,c)
        for issuer in ('http://fixture.cloudflareaccess.com','https://example.org','https://fixture.cloudflareaccess.com/'):
            with self.assertRaises(Rejected):AccessConfig(issuer,'a'*64)

    def test_duplicate_json_is_rejected_even_with_valid_signature(self):
        def b64(data):
            return base64.urlsafe_b64encode(data).rstrip(b'=')
        header=b64(b'{"alg":"RS256","kid":"fixture-key","typ":"JWT"}')
        payload=b64(json.dumps(claims()).encode()[:-1]+b', "sub":"other"}')
        message=header+b'.'+payload
        token=(message+b'.'+b64(PRIVATE.sign(message,padding.PKCS1v15(),hashes.SHA256()))).decode()
        with self.assertRaises(Rejected):verify(headers(token),CONFIG,cache())

    def test_cache_rotation_expiry_errors(self):
        now=[0]
        values=[{'keys':[jwk()]}, {'keys':[jwk(OTHER,'next')]}, OSError('fixture')]
        def fetch(_):
            item=values.pop(0)
            if isinstance(item,Exception):raise item
            return item
        c=KeyCache(CONFIG,fetch,lambda:now[0])
        c.get('fixture-key')
        with self.assertRaises(Rejected):c.get('next')
        now[0]=16
        c.get('next')
        now[0]=317
        with self.assertRaises(Rejected):c.get('next')
        with self.assertRaises(Rejected):c.get('next')
        for doc in ({},{'keys':[jwk(),jwk()]},{'keys':[dict(jwk(),d='private')]},{'keys':[dict(jwk(),alg='HS256')]}):
            with self.assertRaises(Rejected):parse_keys(doc)

    def test_tls_fetch_contract(self):
        with patch('pilot_r6c.access.HTTPSConnection') as connect:
            connection=connect.return_value
            response=connection.getresponse.return_value
            response.status=200
            response.headers.get_content_type.return_value='application/json'
            response.read.return_value=json.dumps({'keys':[jwk()]}).encode()
            self.assertEqual(fetch_keys(CONFIG)['keys'][0]['kid'],'fixture-key')
            self.assertEqual(connect.call_args.args[0],'fixture.cloudflareaccess.com')
            self.assertEqual(connect.call_args.kwargs['timeout'],5)
            context=connect.call_args.kwargs['context']
            self.assertEqual(context.verify_mode,ssl.CERT_REQUIRED)
            self.assertTrue(context.check_hostname)
            self.assertEqual(context.minimum_version,ssl.TLSVersion.TLSv1_2)
            connection.request.assert_called_with('GET',CERT_PATH,headers={'Accept':'application/json'})
            connection.close.assert_called_once()
            response.status=302
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            response.status=200
            response.headers.get_content_type.return_value='text/html'
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            response.headers.get_content_type.return_value='application/json'
            response.read.return_value=b'x'*65537
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            connection.getresponse.side_effect=ssl.SSLCertVerificationError('fixture')
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            connection.getresponse.side_effect=http.client.HTTPException('fixture')
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            self.assertEqual(connection.close.call_count,6)

    def test_tls_certificate_and_hostname_validation(self):
        # Capture the production context without contacting any network endpoint,
        # then exercise TLS handshakes over in-memory BIOs using ephemeral keys.
        with patch('pilot_r6c.access.HTTPSConnection') as connect:
            connect.return_value.getresponse.side_effect=OSError('fixture')
            with self.assertRaises(Rejected):fetch_keys(CONFIG)
            context=connect.call_args.kwargs['context']
        now=datetime.now(timezone.utc)
        ca_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        name=x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,'Fixture Root')])
        ca=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
            .public_key(ca_key.public_key()).serial_number(x509.random_serial_number())
            .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(days=1))
            .add_extension(x509.BasicConstraints(ca=True,path_length=0),critical=True)
            .sign(ca_key,hashes.SHA256()))
        dns='fixture.cloudflareaccess.com'
        leaf_key=rsa.generate_private_key(public_exponent=65537,key_size=2048)
        leaf=(x509.CertificateBuilder().subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME,dns)]))
              .issuer_name(name).public_key(leaf_key.public_key()).serial_number(x509.random_serial_number())
              .not_valid_before(now-timedelta(minutes=1)).not_valid_after(now+timedelta(hours=1))
              .add_extension(x509.BasicConstraints(ca=False,path_length=None),critical=True)
              .add_extension(x509.SubjectAlternativeName([x509.DNSName(dns)]),critical=False)
              .sign(ca_key,hashes.SHA256()))
        with tempfile.TemporaryDirectory() as folder:
            cert=Path(folder)/'certificate.pem'
            key=Path(folder)/'private.pem'
            cert.write_bytes(leaf.public_bytes(serialization.Encoding.PEM)+ca.public_bytes(serialization.Encoding.PEM))
            key.write_bytes(leaf_key.private_bytes(serialization.Encoding.PEM,serialization.PrivateFormat.PKCS8,serialization.NoEncryption()))
            server=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server.load_cert_chain(cert,key)
            def handshake(hostname):
                ci,co,si,so=(ssl.MemoryBIO() for _ in range(4))
                client=context.wrap_bio(ci,co,server_hostname=hostname)
                peer=server.wrap_bio(si,so,server_side=True)
                completed=set()
                for _ in range(20):
                    for endpoint,outgoing,incoming in ((client,co,si),(peer,so,ci)):
                        if endpoint not in completed:
                            try:
                                endpoint.do_handshake()
                                completed.add(endpoint)
                            except ssl.SSLWantReadError:
                                pass
                        if outgoing.pending:incoming.write(outgoing.read())
                    if len(completed)==2:return client.version()
                self.fail('TLS handshake stalled')
            with self.assertRaises(ssl.SSLCertVerificationError):handshake(dns)
            context.load_verify_locations(cadata=ca.public_bytes(serialization.Encoding.PEM).decode())
            self.assertIn(handshake(dns),('TLSv1.2','TLSv1.3'))
            with self.assertRaises(ssl.SSLCertVerificationError):handshake('other.cloudflareaccess.com')

    def test_bounded_assertion_grammar(self):
        for token in ('-'*16384, '-'*16385, 'a.b.c.d', 'a..c', '.b.c',
                      'a.b.', 'a.b.c=', 'a.b.c ', 'a.b.ç'):
            with self.subTest(size=len(token)),self.assertRaises(Rejected):
                verify(headers(token),CONFIG,cache())
        self.assertEqual(verify(headers(sign()),CONFIG,cache()).subject,'fixture-user')


class UnixHTTP(http.client.HTTPConnection):
    def __init__(self,path):
        super().__init__(HOST,timeout=10)
        self.path=path
    def connect(self):
        self.sock=socket.socket(socket.AF_UNIX,socket.SOCK_STREAM)
        self.sock.settimeout(self.timeout)
        self.sock.connect(self.path)

def request(path,route='/',token=None,cookie=None,method='GET',data=None,origin=ORIGIN,host=HOST,content_type='application/x-www-form-urlencoded'):
    conn=UnixHTTP(path)
    hdr={'Host':host}
    if token is not None:hdr['Cf-Access-Jwt-Assertion']=token
    if cookie:hdr['Cookie']=cookie
    if method=='POST':hdr.update({'Origin':origin,'Content-Type':content_type})
    body=urlencode(data or {}) if content_type.startswith('application/x') else json.dumps(data)
    try:
        conn.request(method,route,body=body if method=='POST' else None,headers=hdr)
        response=conn.getresponse()
        return response.status,dict(response.getheaders()),response.read()
    finally:conn.close()

class OriginTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=str(Path('/tmp').resolve()),prefix='jpc-')
        self.addCleanup(self.temp.cleanup)
        self.state=Path(self.temp.name)/'s'
        initialize(self.state,review.verify_source(),CONFIG)
        self.server=HostedServer(DIST,self.state,CONFIG,cache())
        self.addCleanup(self.server.server_close)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()
        self.addCleanup(self.thread.join,5)
        self.addCleanup(self.server.shutdown)
        self.path=self.server.server_address

    def req(self,route='/',token=None,cookie=None,**kw):
        return request(self.path,route,token,cookie,**kw)

    def start(self,subject):
        token=sign(subject)
        status,h,_=self.req('/access/start',token,method='POST')
        self.assertEqual(status,303)
        raw=h['Set-Cookie']
        self.assertIn('Secure; HttpOnly; SameSite=Strict',raw)
        self.assertIn('Max-Age=1800',raw)
        return token,raw.split(';')[0]

    def test_identity_roles_and_revocation(self):
        store=self.server.store
        store.bootstrap(admission('operator'))
        with self.assertRaises(Rejected):store.bootstrap(admission('other'))
        with self.assertRaises(Rejected):store.fixture_ticket('fixture')
        with self.assertRaises(Rejected):store.sign_in('fixture','admin')
        at,ac=self.start('operator')
        lt,lc=self.start('learner')
        mt,mc=self.start('marathi')
        ht,hc=self.start('hindi')
        self.assertEqual(self.req('/admin/identity',at,ac)[0],200)
        self.assertEqual(self.req('/admin/identity',lt,ac)[0],401)
        self.assertEqual(self.req('/admin/identity',lt,lc)[0],403)
        code=store.new_code(ac.split('=',1)[1],'Cohort',5,1)
        self.assertEqual(self.req('/enroll',lt,lc,method='POST',data={'alias':'learner-demo','code':code,'confirm':'yes'})[0],303)
        self.assertEqual(self.req('/student',lt,lc)[0],200)
        self.assertEqual(self.req('/teacher',lt,lc)[0],403)
        for token,cookie,lang in ((mt,mc,'mr'),(ht,hc,'hi')):
            self.assertEqual(self.req('/apply',token,cookie,method='POST',data={'alias':'teacher-'+lang,'language':lang,'attested':'yes'})[0],303)
            self.assertEqual(self.req('/teacher',token,cookie)[0],403)
            self.assertEqual(self.req('/admin/review',at,ac,method='POST',data={'alias':'teacher-'+lang,'language':lang,'decision':'approve'})[0],303)
            status,_,body=self.req('/teacher',token,cookie)
            self.assertEqual(status,200)
            self.assertIn(('lang="'+lang+'"').encode(),body)
            self.assertEqual(self.req('/student',token,cookie)[0],403)
        for action in ('suspend','restore','reset','revoke'):
            self.assertEqual(self.req('/admin/manage',at,ac,method='POST',data={'alias':'learner-demo','action':action})[0],303)
            self.assertNotEqual(self.req('/student',lt,lc)[0],200)
        self.assertEqual(self.req('/access/start',lt,method='POST')[0],400)
        self.assertEqual(self.req('/logout',at,ac,method='POST')[0],303)
        self.assertEqual(self.req('/admin/identity',at,ac)[0],401)
        self.assertNotIn(b'fixture@example.invalid',(self.state/'pilot.sqlite3').read_bytes())
        self.assertNotIn(b'operator\x00',(self.state/'pilot.sqlite3').read_bytes())

    def test_ingress_and_direct_bypass(self):
        token=sign()
        for route in ('/','/healthz','/pilot/pilot.css','/student','/teacher','/admin/identity'):
            self.assertEqual(self.req(route)[0],401)
        self.assertEqual(self.req('/',token,host='127.0.0.1')[0],403)
        self.assertEqual(self.req('/access/start',token,method='POST',origin='https://evil.invalid')[0],403)
        self.assertEqual(self.req('/student/login',token,method='POST',data={'ticket':'fake'})[0],404)
        self.assertEqual(self.req('/student/activate',token,method='POST')[0],404)
        self.assertEqual(self.req('/healthz',token)[0],200)
        self.assertEqual(self.req('/student/login',token)[0],303)
        self.assertEqual(self.req('/../../etc/passwd',token)[0],404)
        self.assertEqual(Path(self.path).stat().st_mode&0o777,0o600)
        with self.assertRaises(Rejected):HostedServer(DIST,self.state,CONFIG,cache())
        self.assertTrue(Path(self.path).exists())
        with self.assertRaises(Rejected):HostedStore(self.state,review.verify_source(),AccessConfig(CONFIG.issuer,'b'*64))
        with self.assertRaises(Rejected):HostedStore(self.state,'different-source',CONFIG)
        self.assertEqual(self.server.address_family,socket.AF_UNIX)

    def test_short_assertion_session(self):
        a=verify(headers(sign(exp=int(time.time())+30)),CONFIG,cache())
        raw,age=self.server.store.start(a)
        self.assertTrue(0<age<=30)
        self.assertEqual(self.server.store.bound_cookie(raw,a),raw)
        self.assertIsNone(self.server.store.bound_cookie(raw,admission('other')))
        self.assertIsNone(self.server.store.bound_cookie('invalid',a))
