"""Optional Playwright smoke check. Build first, or set TEST_URL to a deployed page."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright, expect

def main():
    url = os.getenv('TEST_URL')
    if not url:
        dist = Path(__file__).resolve().parents[1] / 'dist'
        server = ThreadingHTTPServer(('127.0.0.1',0), partial(SimpleHTTPRequestHandler,directory=str(dist)))
        Thread(target=server.serve_forever,daemon=True).start()
        url = f'http://127.0.0.1:{server.server_port}/'
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
        for width in (320, 1200):
            page = browser.new_page(viewport=dict(width=width,height=850))
            errors = []
            page.on('pageerror',lambda e: errors.append(str(e)))
            page.goto(url,wait_until='domcontentloaded')
            check(page)
            assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors, errors
            page.close()
        browser.close()
    print('Phone and desktop checks passed')

def check(page):
    expect(page.locator('#primary')).to_have_value('CA')
    page.locator('[data-example=provinces]').click()
    page.locator('#inspect').press('Home')
    before=page.locator('#inspect-value').inner_text()
    assert 'British Columbia' in before and 'Nova Scotia' in before
    page.reload()
    expect(page.locator('#inspect-value')).to_have_text(before)
    page.locator('#chart').click()
    assert page.locator('#inspect-value').inner_text()!=before
    page.locator('[data-example=metros]').click()
    expect(page.locator('#inspect-value')).to_contain_text('Halifax')
    with page.expect_download():
        page.locator('#export').click()
    page.locator('[data-example=national]').click()
    expect(page.locator('#secondary')).to_have_value('')

if __name__ == '__main__':
    main()
