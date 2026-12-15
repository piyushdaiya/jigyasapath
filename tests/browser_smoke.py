"""Run an actual Chromium smoke test against loopback, never the live GPU."""
import os
import threading
from http.server import HTTPServer
from playwright.sync_api import sync_playwright, expect
from jp.server import handler

with HTTPServer(('127.0.0.1', 0), handler()) as server:
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(executable_path=os.getenv('JP_CHROMIUM') or None)
            for viewport in ({'width': 390, 'height': 844}, {'width': 1280, 'height': 800}):
                page = browser.new_page(viewport=viewport)
                errors = []
                page.on('pageerror', lambda error: errors.append(str(error)))
                page.goto(f'http://127.0.0.1:{server.server_port}/')
                for lang in ('mr', 'hi'):
                    page.locator('#lang').select_option(lang)
                    page.locator('#question').fill('बल?')
                    page.locator('#ask').click()
                    expect(page.locator('#source')).to_contain_text('original-demo')
                    expect(page.locator('#answer')).to_contain_text('5 m/s²')
                page.locator('#calculate').click()
                expect(page.locator('#result')).to_have_text('5 m/s²')
                page.locator('#mass').fill('0')
                page.locator('#calculate').click()
                expect(page.locator('#result')).to_have_text('सेवा उपलब्ध नहीं है।')
                assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                assert not errors, errors
                page.close()
            browser.close()
    finally:
        server.shutdown()
        thread.join()
print('PASS_BROWSER_SMOKE: Chromium desktop + mobile viewport; Marathi + Hindi; calculator; error state')
