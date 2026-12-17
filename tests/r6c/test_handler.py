"""Author-compatible HTTP wire harness: no network listener; same handler bytes."""
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from urllib.parse import urlencode
from email.parser import BytesParser
import json

import review
from pilot_r6c.server import HostedServer, HostedHandler
from pilot_r6c.store import initialize
from test_access import CONFIG, DIST, cache, admission, sign, HOST, ORIGIN

class Wire:
    def __init__(self, data):
        self.input=BytesIO(data)
        self.output=bytearray()

    def makefile(self, *_):
        return self.input

    def settimeout(self, _):
        pass

    def sendall(self,data):
        self.output.extend(data)

def wire_request(server,route,headers,method='GET',body=b''):
    headers=dict(headers)
    if method=='POST': headers['Content-Length']=str(len(body))
    data=(method+' '+route+' HTTP/1.1\r\n'+''.join(f'{k}: {v}\r\n' for k,v in headers.items())+'\r\n').encode()+body
    wire=Wire(data)
    HostedHandler(wire,'',server)
    head,_,body=bytes(wire.output).partition(b'\r\n\r\n')
    status,_,fields=head.partition(b'\r\n')
    return int(status.split()[1]),dict(BytesParser().parsebytes(fields+b'\r\n\r\n').items()),body

def app(state):
    initialize(state,review.verify_source(),CONFIG)
    server=object.__new__(HostedServer)
    server.configure(DIST,state,CONFIG,cache())
    return server

class HandlerTests(unittest.TestCase):
    def test_wire_workflows(self):
        from test_access import OriginTests
        with tempfile.TemporaryDirectory(dir=str(Path('/tmp').resolve())) as tmp:
            server=app(Path(tmp)/'s')
            class Harness:
                def __init__(self):
                    self.server=server
                    self.state=Path(tmp)/'s'
                def req(self,route='/',token=None,cookie=None,method='GET',data=None,origin=ORIGIN,host=HOST,**kw):
                    hdr={'Host':host}
                    if token:hdr['Cf-Access-Jwt-Assertion']=token
                    if cookie:hdr['Cookie']=cookie
                    if method=='POST':hdr.update({'Origin':origin,'Content-Type':'application/x-www-form-urlencoded'})
                    return wire_request(server,route,hdr,method,urlencode(data or {}).encode())
                def __getattr__(self,name):
                    return getattr(unittest.TestCase(),name)
                start=OriginTests.start
            harness=Harness()
            OriginTests.test_identity_roles_and_revocation(harness)
            OriginTests.test_short_assertion_session(harness)
            for route in ('/','/healthz','/pilot/pilot.css','/student','/teacher','/admin/identity'):
                self.assertEqual(harness.req(route)[0],401)
            token=sign()
            self.assertEqual(harness.req('/',token,host='wrong.invalid')[0],403)
            self.assertEqual(harness.req('/access/start',token,method='POST',origin='https://wrong.invalid')[0],403)
            self.assertEqual(harness.req('/student/login',token,method='POST')[0],404)
            self.assertEqual(harness.req('/healthz',token)[0],200)

