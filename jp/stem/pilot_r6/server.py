"""Loopback-only R6 server; no hosted or Cloudflare configuration switch."""
from collections import deque
from http.server import HTTPServer
from pathlib import Path
import secrets
import sqlite3
import time
from types import MappingProxyType
from urllib.parse import parse_qs, urlsplit

import review
from pilot_r5 import pages as retained_pages
from pilot_r5.server import (
    Handler, PilotServer, TEACHER_ACTIONS, ASSET, build_catalog, read_asset,
    MAX_ASSET_BYTES,
)
from pilot_r5.store import Rejected, need

from . import pages
from .store import ManagedStore

ROOT = Path(__file__).resolve().parent
SIGNIN = {'/student/login':'student','/teacher/login':'teacher','/admin/login':'admin'}
ADMIN = {'/admin/'+key:key for key in pages.NAV}
R6_ASSETS = {'/r6/admin.css':'admin.css','/r6/inter.woff2':'inter.woff2','/r6/noto.woff2':'noto.woff2'}


class ManagedServer(PilotServer):
    def __init__(self, dist, state, port=0, clock=time.time):
        self.dist = Path(dist).resolve(strict=True)
        index = self.dist/'index.html'
        need(index.resolve()==index and index.is_file() and index.stat().st_size<=MAX_ASSET_BYTES,'missing_private_build')
        self.student_doc = retained_pages.student_page(self.dist)
        assets=dict(build_catalog(self.dist))
        for route,name in R6_ASSETS.items():
            assets[route]=read_asset(ROOT,ROOT/name)
        self.assets=MappingProxyType(assets)
        self.store=ManagedStore(state,review.verify_source(),clock)
        review.frozen()
        self.cookie='id_'+secrets.token_hex(8)
        self.attempts=deque()
        # Fixed loopback binding with no hosted ingress option.
        HTTPServer.__init__(self,('127.0.0.1',port),ManagedHandler)


class ManagedHandler(Handler):
    def principal(self):
        return self.server.store.principal(self.raw_cookie())

    def identity(self):
        p=self.principal()
        return p.identity if p else None

    def role(self, identity, role):
        if identity is None and self.principal() is not None:
            self.reply(403,{'error':'role_denied'})
            return False
        return super().role(identity,role)

    def admin(self):
        return self.role(self.identity(),'admin')

    def get(self):
        path=self.path
        if path=='/healthz':
            return self.reply(200,{'mode':'r6-local-synthetic','hosted_identity_enabled':False,'formal_validation':'DEFERRED_POC'})
        if path in R6_ASSETS or path in ('/pilot/pilot.css','/pilot/mark.svg'):
            return self.serve_asset(path)
        principal=self.principal()
        identity=principal.identity if principal else None
        if path=='/':
            if not principal:
                return self.html(pages.landing())
            if identity and identity[1]=='admin':
                return self.html(pages.admin_view('overview',self.server.store.inventory(self.raw_cookie())))
            return self.html(pages.status(principal))
        if path in SIGNIN:
            return self.redirect('/') if principal else self.html(pages.login(SIGNIN[path]))
        if path in ('/enroll','/apply'):
            if not principal:
                return self.redirect('/student/login' if path=='/enroll' else '/teacher/login')
            if principal.role:
                return self.redirect('/')
            return self.html(pages.enrollment() if path=='/enroll' else pages.application())
        if path in ADMIN:
            if not self.admin():
                return None
            return self.html(pages.admin_view(ADMIN[path],self.server.store.inventory(self.raw_cookie())))
        # Query values only lookup database records. None can select a filesystem path.
        parsed=urlsplit(path)
        if parsed.path=='/admin/students' and parsed.query:
            if not self.admin():
                return None
            q=parse_qs(parsed.query,keep_blank_values=True,strict_parsing=True,max_num_fields=2)
            need(set(q)=={'search','filter'} and all(len(v)==1 for v in q.values())
                 and len(q['search'][0])<=32 and q['filter'][0] in ('all','active','suspended','revoked'),'query_invalid')
            data=self.server.store.inventory(self.raw_cookie())
            data.update(search=q['search'][0],filter=q['filter'][0])
            return self.html(pages.admin_view('students',data))
        if parsed.path in ('/admin/review','/admin/manage','/admin/revoke-code'):
            if not self.admin():
                return None
            q=parse_qs(parsed.query,strict_parsing=True,max_num_fields=1)
            data=self.server.store.inventory(self.raw_cookie())
            if parsed.path=='/admin/revoke-code':
                need(set(q)=={'id'} and len(q['id'])==1,'query_invalid')
                row=next((c for c in data['codes'] if c['id']==q['id'][0] and not c['revoked']),None)
                need(row is not None,'code_unavailable')
                return self.html(pages.revoke_confirmation(row['id']))
            need(set(q)=={'alias'} and len(q['alias'])==1,'query_invalid')
            a=next((a for a in data['accounts'] if a['alias']==q['alias'][0]),None)
            need(a is not None,'account_unavailable')
            if parsed.path=='/admin/review':
                need(a['role']=='teacher' and a['status']=='pending','application_unavailable')
                return self.html(pages.review_application(a))
            need(a['status'] in ('active','suspended'),'account_unavailable')
            return self.html(pages.manage_account(a))
        if path in ('/teacher','/pilot/client.js'):
            return super().get() if self.role(identity,'teacher') else None
        if (path in ('/student','/pilot/student.js','/api/jp-poc/examples','/welcome.html')
                or (ASSET.fullmatch(path[1:]) and path not in ('/index.html','/welcome.html'))):
            return super().get() if self.role(identity,'student') else None
        return self.reply(404,{'error':'not_found'})

    def fields(self, names):
        f=self.form()
        need(set(f)==set(names),'invalid_request')
        return f

    def post(self):
        path=self.path
        raw=self.raw_cookie()
        principal=self.principal()
        store=self.server.store
        if path in SIGNIN:
            if principal:
                return self.reply(409,{'error':'logout_first'})
            if not self.server.admit_auth_attempt():
                return self.reply(429,{'error':'try_later'})
            f=self.fields(('ticket',))
            try:
                session=store.sign_in(f['ticket'],SIGNIN[path])
            except Rejected:
                return self.html(pages.login(SIGNIN[path],True),401)
            return self.redirect('/',cookie=self.session_cookie(session))
        if path=='/logout':
            self.fields(())
            store.logout(raw)
            return self.redirect('/',cookie=self.session_cookie(None))
        if path in ('/enroll','/apply'):
            if not principal:
                return self.reply(401,{'error':'authentication_required'})
            if not self.server.admit_auth_attempt():
                return self.reply(429,{'error':'try_later'})
            if path=='/enroll':
                f=self.fields(('alias','code','confirm'))
                try:
                    need(f['confirm']=='yes','confirmation_required')
                    store.enroll(raw,f['alias'],f['code'])
                except (Rejected,sqlite3.IntegrityError):
                    return self.html(pages.enrollment(True),400)
            else:
                f=self.fields(('alias','language','attested'))
                try:
                    store.apply(raw,f['alias'],f['language'],f['attested']=='yes')
                except (Rejected,sqlite3.IntegrityError):
                    return self.html(pages.application(True),400)
            return self.redirect('/')
        if path in ('/admin/codes','/admin/review','/admin/manage','/admin/revoke-code'):
            if not self.admin():
                return None
            try:
                if path=='/admin/codes':
                    f=self.fields(('label','quota','days'))
                    code=store.new_code(raw,f['label'],int(f['quota']),int(f['days']))
                    return self.html(pages.generated(code))
                if path=='/admin/review':
                    f=self.fields(('alias','language','decision'))
                    need(f['decision'] in ('approve','decline'),'decision_invalid')
                    store.decision(raw,f['alias'],f['language'],f['decision']=='approve')
                elif path=='/admin/manage':
                    f=self.fields(('alias','action'))
                    store.lifecycle(raw,f['alias'],f['action'])
                else:
                    f=self.fields(('id',))
                    store.revoke_code(raw,f['id'])
            except (Rejected,ValueError,sqlite3.IntegrityError):
                return self.html(pages.card('Request not accepted','The requested account or language assignment may be unavailable.','<a class="btn" href="/">Return to administration</a>',True),400)
            return self.redirect('/')
        # Delegate only known retained learning/review actions, never R5 login/activation.
        if path=='/api/jp-poc/tutor' or path in TEACHER_ACTIONS:
            return super().post()
        return self.reply(404,{'error':'not_found'})
