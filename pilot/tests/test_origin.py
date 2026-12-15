import hashlib
import hmac
import http.client
import json
import sqlite3
import tempfile
import threading
import time
import unittest
from pathlib import Path
from pilot.origin import Ledger, Server, admit, verify

KEY='a'*64
NOW=172800
USER='b'*64

def item(i=1, user=USER, now=NOW, **extra):
    return dict(v=1,mode='synthetic-only',user=user,id=f'{i:032x}',time=now,language='mr',topic='motion',question='बल?',max_tokens=1024)|extra

def wire(d):
    raw=json.dumps(d,ensure_ascii=False).encode() if not isinstance(d,bytes) else d
    sig=hmac.new(KEY.encode(),b'jp-p21\nPOST\n/p21/tutor\n'+raw,hashlib.sha256).hexdigest()
    return raw,sig

class Tests(unittest.TestCase):
    def setUp(self):
        self.dir=tempfile.TemporaryDirectory();self.addCleanup(self.dir.cleanup)
        self.ledger=Ledger(Path(self.dir.name)/'db')

    def send(self,d,now=NOW):
        raw,sig=wire(d);return admit(raw,sig,KEY,self.ledger,now)

    def test_contract(self):
        raw,sig=wire(item());self.assertEqual(verify(raw,sig,KEY,NOW),item())
        for d in [[],{},item(v=True),item(mode='live'),item(user='x'),item(id='x'),item(time=NOW-31),item(language='en'),item(topic='x'),item(question=' '),item(question='a'*4001),item(max_tokens=2048),item(extra=1),item(question=1),item(user=None),b'{"a":1,"a":2}',b'\xff',b'x'*8193]:
            with self.subTest(d=str(d)[:80]):
                self.assertIsNone(verify(*wire(d),KEY,NOW))
        self.assertIsNone(verify(raw,'x',KEY,NOW));self.assertIsNone(verify(raw,'0'*64,KEY,NOW))
        self.assertEqual(admit(raw,'0'*64,KEY,self.ledger,NOW)[0],403)

    def test_replay_and_minute(self):
        self.assertEqual(self.send(item())[0],200);self.assertEqual(self.send(item())[0],409)
        for i in (2,3):self.assertEqual(self.send(item(i))[0],200)
        self.assertEqual(self.send(item(4))[0],429)
        self.assertEqual(self.send(item(4,now=NOW+60,language='hi'),NOW+60)[0],200)
        self.assertEqual(self.send(item(5),NOW)[0],503)
        self.assertEqual(Ledger(self.ledger.path).admit(item(4,now=NOW+60),NOW+60),409)

    def test_caps(self):
        for i in range(100):
            u=f'{i%5:064x}';now=NOW+i*60
            self.assertEqual(self.send(item(i+1,u,now),now)[0],200)
        self.assertEqual(self.send(item(101,now=NOW+6000),NOW+6000)[0],429)
        self.assertEqual(self.send(item(102,now=NOW+86400),NOW+86400)[0],200)

    def test_user_limit_and_latch(self):
        for i in range(30):self.assertEqual(self.send(item(i+1,now=NOW+i*60),NOW+i*60)[0],200)
        self.assertEqual(self.send(item(31,now=NOW+1800),NOW+1800)[0],429)
        for i in range(4):self.assertEqual(self.send(item(32+i,f'{i:064x}',NOW+1801),NOW+1801)[0],200)
        self.assertEqual(self.send(item(36,'f'*64,NOW+1802),NOW+1802)[0],429)
        self.assertEqual(self.ledger.admit(item(99,'0'*64,NOW+1803),NOW+1803),200)
        self.assertEqual(self.send(item(100,now=NOW+1804),NOW+1804)[0],503)
        with self.assertRaises(RuntimeError):self.ledger.finish('0'*32)
        self.ledger.finish(item(99)['id'])

    def test_db_failure(self):
        self.ledger.path.unlink();self.assertEqual(self.send(item())[0],503)

    def test_wire(self):
        with self.assertRaises(ValueError):Server(0,'x',self.ledger)
        with Server(0,KEY,self.ledger) as server:
            t=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);t.start()
            try:
                raw,sig=wire(item(now=int(time.time())))
                headers={'Host':'origin.jigyasapath.org','Content-Type':'application/json','X-JP-Signature':sig}
                def post(path='/p21/tutor',h=None,body=raw):
                    c=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
                    try:
                        c.request('POST',path,body,h if h is not None else headers);r=c.getresponse();r.read();return r.status
                    finally:c.close()
                self.assertEqual(post(),200);self.assertEqual(post(),409)
                for path,h in [('/wrong',headers),('/p21/tutor',headers|{'Host':'evil.example'}),('/p21/tutor',headers|{'Origin':'https://evil.example'}),('/p21/tutor',headers|{'Content-Encoding':'gzip'}),('/p21/tutor',headers|{'X-JP-Signature':'0'*64})]:self.assertEqual(post(path,h),403)
                self.assertEqual(post(h=headers,body=b'x'*8193),400)
            finally:server.shutdown();t.join()

    def test_origin_response_is_not_reflected_html(self):
        with Server(0,KEY,self.ledger) as server:
            thread=threading.Thread(target=server.serve_forever,kwargs={'poll_interval':.01},daemon=True);thread.start()
            try:
                for i,fields,status in ((1,{'question':'<script>alert(1)</script>'},200),(2,{'id':'<script>alert(1)</script>'},403)):
                    raw,sig=wire(item(i,now=int(time.time()),**fields))
                    conn=http.client.HTTPConnection('127.0.0.1',server.server_port,timeout=2)
                    try:
                        conn.request('POST','/p21/tutor',raw,{'Host':'origin.jigyasapath.org','Content-Type':'application/json','X-JP-Signature':sig})
                        response=conn.getresponse();body=response.read()
                        self.assertEqual(response.status,status)
                        self.assertEqual(response.getheader('Content-Type'),'application/json; charset=utf-8')
                        self.assertEqual(response.getheader('X-Content-Type-Options'),'nosniff')
                        self.assertEqual(response.getheader('Content-Security-Policy'),"default-src 'none'; frame-ancestors 'none'")
                        self.assertNotIn(b'<script>',body);self.assertNotIn(b'alert(1)',body)
                        obj=json.loads(body)
                        if status==200:self.assertEqual(obj,{'mode':'synthetic-only','id':f'{i:032x}','answer':'सुरक्षा तपासणी यशस्वी. प्रत्यक्ष AI जोडलेले नाही.'})
                        else:self.assertEqual(obj,{'error':'request_not_admitted'})
                    finally:conn.close()
            finally:server.shutdown();thread.join()

    def test_cli_refuses_path_and_port_overrides(self):
        import subprocess, sys
        from pilot.origin import STATE_DIR, KEY_FILE, PORT
        self.assertEqual((STATE_DIR,KEY_FILE,PORT),(Path('/var/lib/jp-p21-origin'),Path('/etc/jp-p21-origin/origin.key'),18767))
        for args in (['--state','../../etc'],['--key-file','/etc/passwd'],['--port','9999']):
            result=subprocess.run([sys.executable,'-m','pilot.origin',*args],capture_output=True,text=True,timeout=5)
            self.assertEqual(result.returncode,2);self.assertIn('unrecognized arguments',result.stderr)

    def test_state_metadata(self):
        import os
        from pilot.origin import open_state
        root=Path(self.dir.name).resolve(strict=True)
        state=root/'private';state.mkdir(mode=0o700)
        key=root/'key';key.write_text(KEY);key.chmod(0o600)
        old=os.umask(0o077)
        try:
            value,ledger=open_state(state,key);self.assertEqual(value,KEY)
            self.assertEqual(ledger.path.stat().st_mode & 0o777,0o600)
            self.assertEqual(open_state(state,key)[0],KEY)
            alias=root/'alias';alias.symlink_to(root,target_is_directory=True)
            with self.assertRaises(ValueError):open_state(alias/'private',key)
            with self.assertRaises(ValueError):open_state(state,alias/'key')
            key.chmod(0o644)
            with self.assertRaises(ValueError):open_state(state,key)
            key.chmod(0o600);key.write_text('bad')
            with self.assertRaises(ValueError):open_state(state,key)
            key.write_text(KEY);ledger.path.chmod(0o644)
            with self.assertRaises(ValueError):open_state(state,key)
            ledger.path.unlink();ledger.path.symlink_to(key)
            with self.assertRaises(ValueError):open_state(state,key)
            link=root/'link';link.symlink_to(key)
            with self.assertRaises(ValueError):open_state(state,link)
        finally:os.umask(old)

    def test_cross_runtime_signature(self):
        import subprocess
        # Real WebCrypto signature from the actual Worker envelope function;
        # only transport is substituted, not signature generation.
        code="""import {syntheticOrigin} from './pilot/worker.mjs';
        const d={id:'00000000000000000000000000000001',language:'mr',topic:'motion',question:'बल?'};
        await syntheticOrigin({JP_ORIGIN_KEY:'a'.repeat(64),JP_ID_KEY:'b'.repeat(64),CF_ORIGIN_CLIENT_ID:'fixture',CF_ORIGIN_CLIENT_SECRET:'fixture'},'b'.repeat(64),d,async(url,opt)=>{console.log(JSON.stringify({body:opt.body,signature:opt.headers['x-jp-signature']}));return Response.json({mode:'synthetic-only',id:d.id,answer:'fixture'})},172800);"""
        result=subprocess.run(['node','--input-type=module','-e',code],capture_output=True,text=True,check=True,timeout=10)
        envelope=json.loads(result.stdout)
        status,body=admit(envelope['body'].encode(),envelope['signature'],KEY,self.ledger,NOW)
        self.assertEqual(status,200);self.assertEqual(body['mode'],'synthetic-only')
        self.assertEqual(admit(envelope['body'].encode(),envelope['signature'],KEY,self.ledger,NOW)[0],409)
