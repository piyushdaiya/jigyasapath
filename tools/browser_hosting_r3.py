"""Cloudflare-like HTML routing and strict CSP regression, on loopback only."""
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from playwright.sync_api import sync_playwright, expect
import browser_r3

DIST = Path(__file__).resolve().parents[1] / 'dist'
CSP = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; font-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"


class HostingFixture(BaseHTTPRequestHandler):
    def log_message(self, *_args):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        if path in ('/welcome.html', '/index.html'):
            self.send_response(307)
            self.send_header('Location', '/welcome' if path == '/welcome.html' else '/')
            self.send_header('Content-Length', '0')
            self.send_header('Content-Security-Policy', CSP)
            self.end_headers()
            return
        name = {'/': 'index.html', '/welcome': 'welcome.html'}.get(path, path.lstrip('/'))
        asset = (DIST / name).resolve()
        if not asset.is_relative_to(DIST.resolve()) or not asset.is_file():
            self.send_error(404)
            return
        body = asset.read_bytes()
        self.send_response(200)
        kind = 'text/javascript' if asset.suffix == '.js' else mimetypes.guess_type(asset.name)[0] or 'application/octet-stream'
        self.send_header('Content-Type', kind)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Content-Security-Policy', CSP)
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.end_headers()
        self.wfile.write(body)


def main():
    with ThreadingHTTPServer(('127.0.0.1', 0), HostingFixture) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            browser_r3.URL = f'http://127.0.0.1:{server.server_port}/'
            with sync_playwright() as p:
                browser = p.chromium.launch()
                ctx = browser.new_context(service_workers='allow')
                page = ctx.new_page()
                page.goto(browser_r3.URL)
                browser_r3.wait_for_controller(page)
                evidence = page.evaluate("""async () => {
                    const welcome = await caches.match('/welcome.html');
                    const index = await caches.match('/index.html');
                    return [welcome?.redirected, index?.redirected];
                }""")
                assert evidence == [True, True], evidence
                ctx.set_offline(True)
                for path in ('welcome.html', 'welcome'):
                    response = page.goto(browser_r3.URL + path)
                    assert response.status == 200
                    assert response.headers['content-security-policy'] == CSP
                    expect(page.locator('h1')).to_contain_text('आपल्या भाषेत')
                page.goto(browser_r3.URL + 'index.html')
                expect(page.locator('h1')).to_have_text(browser_r3.NAMES['mr'][0])
                ctx.close()
                browser_r3.functional(browser)
                browser.close()
            print('PASS_R3_STRICT_CSP_CANONICAL_REDIRECT_OFFLINE_FIXTURE')
        finally:
            server.shutdown()
            thread.join(timeout=5)


if __name__ == '__main__':
    main()
