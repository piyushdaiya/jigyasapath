"""Authenticated local-only pilot; no Cloudflare/public route, no student data storage."""
from collections import deque
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from pathlib import Path
import re
import secrets
import sqlite3
import time
from types import MappingProxyType
from urllib.parse import parse_qs

import review
from tutor.r32 import solve, examples
from tutor.service import TOPICS
from tutor.server import ASSET

from . import pages
from .store import Rejected, SESSION_SECONDS, Store, need, token_ok

ROOT=Path(__file__).resolve().parent
FORM='application/x-www-form-urlencoded'
JSON='application/json'
MAX_REVIEW=2_000_000
LOGIN_PATHS={f'/{r}/{a}':(r,a) for r in ('student','teacher') for a in ('login','activate')}
TEACHER_ACTIONS={f'/api/teacher/{a}':a for a in ('save','challenge','submit')}
FILES={'/pilot/pilot.css':'pilot.css','/pilot/client.js':'client.js','/pilot/student.js':'student.js'}
MIME_TYPES={
    '.css':'text/css','.js':'text/javascript; charset=utf-8',
    '.svg':'image/svg+xml','.png':'image/png','.woff':'font/woff',
    '.woff2':'font/woff2','.webmanifest':'application/manifest+json','.txt':'text/plain',
}
MAX_ASSET_BYTES=32*1024*1024
MAX_CATALOG_BYTES=64*1024*1024
REDIRECTS=('/', '/student', '/teacher', '/student/login', '/teacher/login')


def read_asset(root,path):
    # Called during startup using only trusted filenames from the retained build.
    need(path.is_relative_to(root) and path.resolve()==path and path.is_file(),'invalid_asset_path')
    need(path.stat().st_size<=MAX_ASSET_BYTES,'asset_too_large')
    with path.open('rb') as handle:
        data=handle.read(MAX_ASSET_BYTES+1)
    need(len(data)<=MAX_ASSET_BYTES,'asset_too_large')
    return data,MIME_TYPES[path.suffix]


def build_catalog(dist):
    # Requests can select a preloaded entry, never construct or open a disk path.
    paths={route:(ROOT,ROOT/name) for route,name in FILES.items()}
    paths['/pilot/mark.svg']=(dist,dist/'mark.svg')
    for name in ('landing.css','mark.svg','manifest.webmanifest','icon-192.png','icon-512.png'):
        path=dist/name
        if path.exists() or path.is_symlink():
            paths['/'+name]=(dist,path)
    for name in ('assets','licenses'):
        folder=dist/name
        if folder.exists() or folder.is_symlink():
            need(folder.resolve()==folder and folder.is_dir(),'invalid_asset_directory')
            for path in sorted(folder.iterdir()):
                relative=path.relative_to(dist).as_posix()
                if ASSET.fullmatch(relative):
                    paths['/'+relative]=(dist,path)
    catalog={}
    total=0
    for route,(root,path) in paths.items():
        data,kind=read_asset(root,path)
        total+=len(data)
        need(total<=MAX_CATALOG_BYTES,'asset_catalog_too_large')
        catalog[route]=(data,kind)
    return MappingProxyType(catalog)


def validate_header(value):
    # Reject control characters before any response bytes are sent.
    need(isinstance(value,str) and all(32<=ord(c)<=126 for c in value),'invalid_response_header')


class PilotServer(HTTPServer):
    allow_reuse_address=False

    def __init__(self,dist,state,port=0,clock=time.time):
        self.dist=Path(dist).resolve(strict=True)
        index=self.dist/'index.html'
        need(index.resolve()==index and index.is_file() and index.stat().st_size<=MAX_ASSET_BYTES,'missing_private_build')
        self.student_doc=pages.student_page(self.dist)
        self.assets=build_catalog(self.dist)
        self.store=Store(state,review.verify_source(),clock)
        # Keep the original solver and frozen qualification evidence.
        review.frozen()
        self.cookie='id_'+secrets.token_hex(8)
        self.attempts=deque()
        super().__init__(('127.0.0.1',port),Handler)

    def admit_auth_attempt(self):
        now=time.monotonic()
        while self.attempts and self.attempts[0]<=now-60:
            self.attempts.popleft()
        if len(self.attempts)>=30:
            return False
        self.attempts.append(now)
        return True

    def handle_error(self,*args):
        # No request or credential logging.
        pass


class Handler(BaseHTTPRequestHandler):
    timeout=5

    def log_message(self,*args):
        pass

    @property
    def origin(self):
        return f'http://127.0.0.1:{self.server.server_port}'

    def allowed(self):
        return self.client_address[0]=='127.0.0.1' and self.headers.get_all('Host',[])==[f'127.0.0.1:{self.server.server_port}']

    def reply(self,status,data,kind='application/json; charset=utf-8',*,csp=pages.BASE_CSP,location=None,cookie=None):
        if isinstance(data,dict):
            data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        elif isinstance(data,str):
            data=data.encode()
        headers=[
            ('Content-Type',kind),('Content-Length',str(len(data))),('Cache-Control','no-store'),
            ('X-Content-Type-Options','nosniff'),('Referrer-Policy','same-origin'),
            ('Content-Security-Policy',csp),('X-Frame-Options','DENY'),
            ('Permissions-Policy','camera=(), microphone=(), geolocation=()'),
            ('Cross-Origin-Resource-Policy','same-origin'),('Connection','close')]
        if location is not None:
            need(location in REDIRECTS,'invalid_redirect')
            headers.append(('Location',location))
        if cookie is not None:headers.append(('Set-Cookie',cookie))
        # Validate the complete header set before starting the response.
        for name,value in headers:
            validate_header(name)
            validate_header(value)
        self.send_response(status)
        for name,value in headers:
            # Defense in depth at the header sink, even after rejection above.
            self.send_header(name.replace('\r','').replace('\n',''),value.replace('\r','').replace('\n',''))
        self.end_headers()
        self.wfile.write(data)
        self.close_connection=True

    def html(self,doc,status=200,csp=pages.BASE_CSP):
        return self.reply(status,doc,'text/html; charset=utf-8',csp=csp)

    def redirect(self,path,cookie=None):
        return self.reply(303,b'',location=path,cookie=cookie)

    def raw_cookie(self):
        headers=self.headers.get_all('Cookie',[])
        if len(headers)!=1 or len(headers[0])>4096:return None
        matches=[]
        for part in headers[0].split(';'):
            key,sep,value=part.strip().partition('=')
            if key==self.server.cookie and sep:matches.append(value)
        return matches[0] if len(matches)==1 and token_ok(matches[0]) else None

    def identity(self):
        return self.server.store.session(self.raw_cookie())

    def session_cookie(self,raw):
        # Loopback HTTP only: Secure would make the preview incompatible with
        # some browsers. Never expose this server through a network proxy.
        return f'{self.server.cookie}={raw or ""}; Path=/; Max-Age={SESSION_SECONDS if raw else 0}; HttpOnly; SameSite=Strict'

    def role(self,identity,role):
        if not identity:
            self.reply(401,{'error':'authentication_required'})
            return False
        if identity[1]!=role:
            self.reply(403,{'error':'role_denied'})
            return False
        return True

    def serve_asset(self,route):
        entry=self.server.assets.get(route)
        if entry is None:return self.reply(404,{'error':'not_found'})
        data,kind=entry
        return self.reply(200,data,kind)

    def body(self,kind,maximum):
        lengths=self.headers.get_all('Content-Length',[])
        need(self.headers.get_all('Content-Type',[])==[kind] and not self.headers.get_all('Transfer-Encoding',[]) and not self.headers.get_all('Content-Encoding',[]) and len(lengths)==1 and re.fullmatch(r'[0-9]{1,7}',lengths[0]) is not None,'invalid_request')
        size=int(lengths[0])
        need(0<=size<=maximum,'invalid_request')
        raw=self.rfile.read(size)
        need(len(raw)==size,'invalid_request')
        return raw.decode('utf-8')

    def form(self,maximum=4096):
        pairs=parse_qs(self.body(FORM,maximum),keep_blank_values=True,strict_parsing=True,max_num_fields=3,encoding='utf-8',errors='strict')
        need(all(len(v)==1 for v in pairs.values()),'invalid_request')
        return {k:v[0] for k,v in pairs.items()}

    def json_body(self,maximum):
        return json.loads(self.body(JSON,maximum),object_pairs_hook=review.unique,parse_constant=lambda _: (_ for _ in ()).throw(Rejected('invalid_request')))

    def do_GET(self):
        if not self.allowed():return self.reply(403,{'error':'host_denied'})
        try:
            return self.get()
        except (Rejected,ValueError,TypeError,KeyError,OSError,sqlite3.Error):
            return self.reply(503,{'error':'pilot_unavailable'})

    def get(self):
        path=self.path
        if path=='/healthz':
            return self.reply(200,{'mode':'protected-local-poc','model_calls':0,'educational_validation':'pending'})
        if path=='/pilot/pilot.css':
            return self.serve_asset('/pilot/pilot.css')
        if path=='/pilot/mark.svg':
            return self.serve_asset('/pilot/mark.svg')
        identity=self.identity()
        if path=='/':
            return self.redirect('/'+identity[1]) if identity else self.html(pages.landing())
        if path in LOGIN_PATHS:
            role,action=LOGIN_PATHS[path]
            if identity:return self.redirect('/'+identity[1])
            return self.html(pages.login_page(role,action=='activate'))
        if path=='/student':
            if not identity:return self.redirect('/student/login')
            if not self.role(identity,'student'):return None
            return self.html(self.server.student_doc)
        if path=='/teacher':
            if not identity:return self.redirect('/teacher/login')
            if not self.role(identity,'teacher'):return None
            doc,csp=pages.teacher_page(self.server.store,identity)
            return self.html(doc,csp=csp)
        if path=='/pilot/client.js':
            if not self.role(identity,'teacher'):return None
            return self.serve_asset('/pilot/client.js')
        if path=='/pilot/student.js':
            if not self.role(identity,'student'):return None
            return self.serve_asset('/pilot/student.js')
        if path=='/api/jp-poc/examples':
            if not self.role(identity,'student'):return None
            return self.reply(200,{l:{t:examples(l,t) for t in TOPICS} for l in ('mr','hi')})
        if path=='/welcome.html':
            if not self.role(identity,'student'):return None
            # Do not expose a route that bypasses the session chrome.
            return self.redirect('/student')
        if ASSET.fullmatch(path[1:]) and path not in ('/index.html','/welcome.html'):
            if not self.role(identity,'student'):return None
            return self.serve_asset(path)
        return self.reply(404,{'error':'not_found'})

    def do_POST(self):
        if not self.allowed() or self.headers.get_all('Origin',[])!=[self.origin]:
            return self.reply(403,{'error':'origin_denied'})
        try:
            return self.post()
        except (Rejected,ValueError,UnicodeError,RecursionError,TypeError,KeyError):
            return self.reply(400,{'error':'invalid_request'})
        except (OSError,sqlite3.Error):
            return self.reply(503,{'error':'pilot_unavailable'})

    def auth(self,path,identity):
        if identity:return self.reply(409,{'error':'logout_first'})
        role,action=LOGIN_PATHS[path]
        if not self.server.admit_auth_attempt():return self.reply(429,{'error':'try_later'})
        form=self.form()
        expected={'alias','password','invite'} if action=='activate' else {'alias','password'}
        need(set(form)==expected,'invalid_request')
        try:
            if action=='activate':
                self.server.store.activate(role,form['alias'],form['invite'],form['password'])
                return self.redirect('/'+role+'/login')
            raw=self.server.store.login(role,form['alias'],form['password'])
            return self.redirect('/'+role,cookie=self.session_cookie(raw))
        except Rejected:
            return self.html(pages.login_page(role,action=='activate',True),401)

    def post(self):
        path=self.path
        identity=self.identity()
        if path in LOGIN_PATHS:return self.auth(path,identity)
        if path=='/logout':
            need(self.form()=={},'invalid_request')
            self.server.store.logout(self.raw_cookie())
            return self.redirect('/',cookie=self.session_cookie(None))
        if path=='/api/jp-poc/tutor':
            if not self.role(identity,'student'):return None
            return self.reply(200,solve(self.json_body(8192)))
        if path in TEACHER_ACTIONS:
            if not self.role(identity,'teacher'):return None
            data=self.json_body(MAX_REVIEW)
            need(isinstance(data,dict) and set(data)=={'revision','review','challenge'},'invalid_request')
            try:
                return self.reply(200,self.server.store.change(identity,TEACHER_ACTIONS[path],data['revision'],data['review'],data['challenge']))
            except Rejected as exc:
                if str(exc) in ('stale_revision','review_already_submitted','challenge_already_frozen'):
                    return self.reply(409,{'error':'review_conflict'})
                return self.reply(400,{'error':'review_not_accepted'})
        return self.reply(404,{'error':'not_found'})

    def handle_expect_100(self):
        self.reply(417,{'error':'invalid_request'})
        return False
