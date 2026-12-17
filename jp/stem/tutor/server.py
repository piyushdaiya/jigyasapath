"""Single-user, same-origin local preview. Never bind outside loopback."""
from http.server import HTTPServer, BaseHTTPRequestHandler
import json
import mimetypes
from pathlib import Path
import re
from urllib.request import build_opener, ProxyHandler, Request
from .r32 import solve, examples
from .service import TOPICS

API='/api/jp-poc/tutor'
ASSET=re.compile(r'(?:index\.html|welcome\.html|landing\.css|mark\.svg|manifest\.webmanifest|icon-(?:192|512)\.png|assets/[A-Za-z0-9_.-]+\.(?:js|css|woff2?|png|svg)|licenses/(?:inter|noto-sans)\.txt)')


def unique(pairs):
    result={}
    for k,v in pairs:
        if k in result:
            raise ValueError('duplicate')
        result[k]=v
    return result


class Handler(BaseHTTPRequestHandler):
    timeout=5

    def log_message(self,*args):
        pass

    def allowed(self):
        return self.client_address[0]=='127.0.0.1' and self.headers.get_all('Host',[]) == [f'127.0.0.1:{self.server.server_port}']

    def reply(self,status,data,kind='application/json; charset=utf-8'):
        if isinstance(data,dict):
            data=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'; form-action 'self'; worker-src 'none'")
        self.send_header('Permissions-Policy','camera=(), microphone=(), geolocation=()')
        self.send_header('Connection','close')
        self.end_headers()
        self.wfile.write(data)
        self.close_connection=True

    def do_GET(self):
        if not self.allowed():
            return self.reply(403,{'error':'host_denied'})
        if self.path=='/healthz':
            return self.reply(200,{'mode':'private-poc','model_calls':0})
        if self.path=='/api/jp-poc/examples':
            return self.reply(200,{l:{t:examples(l,t) for t in TOPICS} for l in ('mr','hi')})
        path='index.html' if self.path=='/' else self.path[1:]
        if not ASSET.fullmatch(path):
            return self.reply(404,{'error':'not_found'})
        root=self.server.dist
        candidate=root/path
        if candidate.resolve()!=candidate or not candidate.is_file() or candidate.stat().st_size>32*1024*1024:
            return self.reply(404,{'error':'not_found'})
        kind=mimetypes.guess_type(candidate.name)[0] or 'application/octet-stream'
        return self.reply(200,candidate.read_bytes(),kind)

    def do_POST(self):
        origin=f'http://127.0.0.1:{self.server.server_port}'
        if not self.allowed() or self.headers.get_all('Origin',[]) != [origin]:
            return self.reply(403,{'error':'origin_denied'})
        if self.path!=API:
            return self.reply(404,{'error':'not_found'})
        lengths=self.headers.get_all('Content-Length',[])
        if (self.headers.get_all('Content-Type',[])!=['application/json'] or self.headers.get_all('Transfer-Encoding',[]) or self.headers.get_all('Content-Encoding',[]) or len(lengths)!=1 or not re.fullmatch(r'[0-9]{1,4}',lengths[0]) or not 1<=int(lengths[0])<=8192):
            return self.reply(400,{'error':'invalid_request'})
        try:
            raw=self.rfile.read(int(lengths[0]))
            if len(raw)!=int(lengths[0]):
                raise ValueError('short_body')
            result=solve(json.loads(raw.decode('utf-8'),object_pairs_hook=unique))
        except (ValueError,UnicodeError,RecursionError,TypeError):
            return self.reply(400,{'error':'invalid_request'})
        return self.reply(200,result)

    def handle_expect_100(self):
        self.reply(417,{'error':'invalid_request'})
        return False


class Server(HTTPServer):
    allow_reuse_address=False

    def __init__(self,dist,port=0):
        self.dist=Path(dist).resolve(strict=True)
        if not (self.dist/'index.html').is_file():
            raise ValueError('missing_build')
        super().__init__(('127.0.0.1',port),Handler)

    def handle_error(self,*args):
        # Never print a user request or stack trace in the preview.
        pass


def smoke(url):
    opener=build_opener(ProxyHandler({}))
    with opener.open(url+'/healthz',timeout=5) as response:
        if json.load(response)!={'mode':'private-poc','model_calls':0}:
            raise RuntimeError('health_shape')
    for language in ('mr','hi'):
        req=Request(url+API,data=json.dumps({'language':language,'topic':'linear','question':'2x+5=17'}).encode(),headers={'Origin':url,'Content-Type':'application/json'})
        with opener.open(req,timeout=5) as response:
            r=json.load(response)
            if r['route']!='deterministic' or 'x = 6' not in r['answer'] or r['model_calls']!=0:
                raise RuntimeError('smoke_answer')
