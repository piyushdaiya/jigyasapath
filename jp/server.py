"""Loopback-only private POC server. No accounts, logs or external calls."""
import argparse
import json
import os
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from jp.core import LocalProvider, acceleration, tutor

WEB = Path(__file__).resolve().parents[1] / 'web'
FILES = {'/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript; charset=utf-8'), '/style.css': ('style.css', 'text/css'), '/manifest.webmanifest': ('manifest.webmanifest', 'application/manifest+json'), '/sw.js': ('sw.js', 'text/javascript')}


def handler(provider=None):
    class Handler(BaseHTTPRequestHandler):
        timeout = 10

        def log_message(self, *_args):
            pass

        def reply(self, status, body, content_type='application/json'):
            self.send_response(status)
            self.send_header('Content-Type', content_type)
            self.send_header('Content-Length', str(len(body)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Content-Security-Policy', "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
            self.send_header('Referrer-Policy', 'no-referrer')
            self.end_headers()
            self.wfile.write(body)

        def json_reply(self, status, data):
            self.reply(status, json.dumps(data, ensure_ascii=False).encode())

        def allowed(self):
            port = self.server.server_port
            return self.client_address[0] == '127.0.0.1' and self.headers.get_all('Host', []) in ([f'127.0.0.1:{port}'], [f'localhost:{port}'])

        def allowed_origin(self):
            origins = self.headers.get_all('Origin', [])
            if not origins:
                return True
            # Local POC only: accept a single exact loopback origin matching Host.
            # Public/remote traffic is handled by the HTTPS Worker, never here.
            port = self.server.server_port
            allowed = {
                f'127.0.0.1:{port}': f'http://127.0.0.1:{port}',
                f'localhost:{port}': f'http://localhost:{port}',
            }
            return origins == [allowed.get(self.headers.get('Host'))]

        def do_GET(self):
            if not self.allowed():
                return self.json_reply(403, {'error': 'host denied'})
            if self.path == '/healthz':
                return self.json_reply(200, {'mode': 'local-ai-configured' if provider else 'original-demo'})
            if self.path not in FILES:
                return self.json_reply(404, {'error': 'not found'})
            name, kind = FILES[self.path]
            self.reply(200, (WEB / name).read_bytes(), kind)

        def do_POST(self):
            if not self.allowed() or not self.allowed_origin():
                return self.json_reply(403, {'error': 'origin denied'})
            if self.path not in ('/api/tutor', '/api/acceleration'):
                return self.json_reply(404, {'error': 'not found'})
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if self.headers.get_all('Content-Type') != ['application/json'] or len(self.headers.get_all('Content-Length', [])) != 1 or self.headers.get('Transfer-Encoding') or not 1 <= length <= 8192:
                    raise ValueError('invalid body')
                data = json.loads(self.rfile.read(length))
                if self.path == '/api/tutor':
                    result = tutor(data, provider)
                else:
                    if not isinstance(data, dict) or set(data) != {'force', 'mass'}:
                        raise ValueError('invalid fields')
                    result = {'acceleration': acceleration(data['force'], data['mass']), 'unit': 'm/s²'}
                return self.json_reply(200, result)
            except (ValueError, UnicodeError, RecursionError):
                return self.json_reply(400, {'error': 'invalid request'})
            except (OSError, RuntimeError, TypeError):
                return self.json_reply(503, {'error': 'local provider unavailable'})
    return Handler


def main():  # pragma: no cover - exercised via launch smoke test
    parser = argparse.ArgumentParser()
    parser.add_argument('--port', type=int, default=8765)
    parser.add_argument('--live', action='store_true')
    args = parser.parse_args()
    provider = LocalProvider(int(os.environ['JP_OLLAMA_PORT']), os.environ['JP_MODEL'], os.environ['JP_MODEL_DIGEST']) if args.live else None
    with HTTPServer(('127.0.0.1', args.port), handler(provider)) as server:
        server.serve_forever()


if __name__ == '__main__':  # pragma: no cover
    main()
