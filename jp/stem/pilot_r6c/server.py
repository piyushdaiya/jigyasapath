"""Unix-socket-only hosted-readiness origin, with mandatory Access admission."""
from collections import deque
from pathlib import Path
import os
import socketserver
import stat
from types import MappingProxyType

import review
from pilot_r5 import pages as student_pages
from pilot_r5.server import PilotServer, build_catalog, read_asset, MAX_ASSET_BYTES
from pilot_r5.store import Rejected, need, checked_path, token_ok
from pilot_r6 import pages
from pilot_r6.server import ManagedHandler, R6_ASSETS, ROOT, SIGNIN
from .access import HOST, ORIGIN, KeyCache, verify
from .store import HostedStore, SESSION_TTL

COOKIE = '__Host-jp_r6c'


def hosted_doc(doc):
    # Fixed template copy only; retained user data is escaped and pseudonymous.
    return (doc.replace('Local synthetic POC','Protected pilot readiness')
            .replace('Your synthetic identity is admitted','Your verified identity is admitted')
            .replace('Cloudflare Access (planned)','Cloudflare Access · verified assertions')
            .replace('Hosted authentication is not enabled. One-time operator-issued local identity tickets only.',
                     'Signed user assertion required on every request. No application role is granted by Access.')
            .replace('No real student data · Hosted identity not activated',
                     'Synthetic qualification only · Live edge activation not approved'))


class HostedServer(socketserver.UnixStreamServer):
    def __init__(self, dist, state, config, cache=None):
        self.configure(dist,state,config,cache)
        path = checked_path(state).parent/'access.sock'
        need(not path.exists() and not path.is_symlink(),'socket_exists')
        self.socket_owned = False
        super().__init__(str(path),HostedHandler,bind_and_activate=False)
        try:
            self.server_bind()
            self.socket_owned = True
            os.chmod(path,0o600)
            self.server_activate()
        except OSError:
            self.server_close()
            raise

    def configure(self,dist,state,config,cache):
        self.dist = Path(dist).resolve(strict=True)
        index = self.dist/'index.html'
        need(index.resolve()==index and index.is_file() and index.stat().st_size<=MAX_ASSET_BYTES,
             'missing_private_build')
        self.student_doc = student_pages.student_page(self.dist)
        assets = dict(build_catalog(self.dist))
        for route,name in R6_ASSETS.items():
            assets[route] = read_asset(ROOT,ROOT/name)
        self.assets = MappingProxyType(assets)
        self.store = HostedStore(state,review.verify_source(),config)
        review.frozen()
        self.config = config
        self.cache = cache if cache is not None else KeyCache(config)
        need(self.cache.config==config,'provider_binding_mismatch')
        self.cookie = COOKIE
        self.attempts = deque()
    admit_auth_attempt = PilotServer.admit_auth_attempt
    handle_error = PilotServer.handle_error

    def server_close(self):
        super().server_close()
        path = Path(self.server_address)
        if self.socket_owned and path.exists() and stat.S_ISSOCK(path.lstat().st_mode) and path.lstat().st_uid==os.getuid():
            path.unlink()


class HostedHandler(ManagedHandler):
    @property
    def origin(self):
        return ORIGIN

    def allowed(self):
        return self.headers.get_all('Host',[])==[HOST]

    def preflight(self):
        if not self.allowed():
            self.reply(403,{'error':'host_denied'})
            return False
        try:
            self.admission = verify(self.headers,self.server.config,self.server.cache)
        except Rejected:
            self.reply(401,{'error':'access_denied'})
            return False
        return True

    def do_GET(self):
        if self.preflight():
            super().do_GET()

    def do_POST(self):
        if self.preflight():
            super().do_POST()

    def raw_cookie(self):
        return self.server.store.bound_cookie(super().raw_cookie(),self.admission)

    def session_cookie(self, raw, age=0):
        need(raw is None or token_ok(raw),'invalid_session')
        need(type(age) is int and 0<=age<=SESSION_TTL,'invalid_session')
        return f'{COOKIE}={raw or ""}; Path=/; Max-Age={age}; Secure; HttpOnly; SameSite=Strict'

    def html(self, doc, status=200, **kwargs):
        return super().html(hosted_doc(doc),status,**kwargs)

    def get(self):
        if self.path=='/healthz':
            return self.reply(200,{'mode':'r6c-access-origin','live_edge_qualified':False})
        if self.path in SIGNIN:
            return self.redirect('/')
        if self.path=='/' and not self.principal():
            body = '<h2>Identity verified</h2><p>Continue to your JigyasaPath account. Students enroll with a code; teachers apply for language-specific approval.</p>'
            body += pages.form('/access/start','','Continue securely')
            return self.html(pages.card('Welcome to JigyasaPath','Cloudflare Access verifies admission. JigyasaPath manages your role.',body))
        return super().get()

    def post(self):
        if self.path in SIGNIN:
            return self.reply(404,{'error':'not_found'})
        if self.path=='/access/start':
            self.fields(())
            if self.principal():
                return self.redirect('/')
            if not self.server.admit_auth_attempt():
                return self.reply(429,{'error':'try_later'})
            raw,age = self.server.store.start(self.admission)
            return self.redirect('/',cookie=self.session_cookie(raw,age))
        return super().post()
