"""Offline GA4 checks. Intercept every request, including the Google tag."""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from prepare import GA_ASSET, GA_STYLE, transform_analytics

ORIGIN = 'https://docs.opencv.org'
ID = 'G-48E6W9GRVZ'
KEY = 'opencv-docs-analytics'


def check(browser, scenario):
    width = 390 if scenario == 'mobile' else 1440
    with browser.new_context(viewport={'width': width, 'height': 900}, service_workers='block') as ctx:
        requests = []
        errors = []

        def route(r):
            url = urlsplit(r.request.url)
            if url.hostname == 'www.googletagmanager.com':
                requests.append(r.request.url)
                return r.fulfill(body='/* simulated Google tag */', content_type='application/javascript')
            if url.hostname not in ('docs.opencv.org', 'preview.example.org'):
                return r.abort()
            name = Path(url.path).name
            if name in (GA_ASSET, GA_STYLE):
                return r.fulfill(path=Path(__file__).with_name(name))
            body = '<body><div class="document"><div class="body">Legacy Sphinx</div></div></body>'
            if url.path == '/java/2.4.11/index.html':
                body = ('<frameset cols="25%,75%"><frame src="nav.html" name="nav">'
                        '<frame src="Mat.html" name="classFrame"></frameset>')
            elif url.path == '/5.x/index.html':
                body = '<body><article class="bd-article">Sphinx<iframe src="example.html"></iframe></article></body>'
            elif url.path.startswith('/ref/'):
                body = '<body><div class="contents">Doxygen</div></body>'
            html = f'<!doctype html><html><head><title>Test</title></head>{body}</html>'
            output, _ = transform_analytics(Path(url.path[1:]), html.encode())
            return r.fulfill(body=output, content_type='text/html')

        ctx.route('**/*', route)
        ctx.set_default_timeout(4000)
        page = ctx.new_page()
        page.on('pageerror', lambda e: errors.append(str(e)))
        origin = 'https://preview.example.org' if scenario == 'preview' else ORIGIN
        if scenario in ('preview', 'gpc', 'existing'):
            page.add_init_script(f"localStorage.setItem('{KEY}', 'allow')")
            if scenario == 'gpc':
                page.add_init_script("Object.defineProperty(navigator, 'globalPrivacyControl', {value:true})")
            if scenario == 'existing':
                page.add_init_script("window.gtag = () => {}")
        if scenario == 'storage-blocked':
            page.add_init_script("Object.defineProperty(window, 'localStorage', {get() {throw Error('blocked')}})")
        page.goto(origin + '/2.4.13.7/index.html?query=private#anchor',
                  referer='https://example.org/user?query=private')
        settings = page.locator('#' + KEY)
        assert not requests and not errors
        if scenario in ('preview', 'gpc', 'existing'):
            assert not settings.count()
            return

        assert settings.locator('button:visible').count() == 2
        settings.get_by_text('Decline').click()
        if scenario != 'storage-blocked':
            page.reload()
        assert '(off)' in settings.inner_text() and not requests
        settings.locator('summary').click()
        with page.expect_request('https://www.googletagmanager.com/**'):
            settings.get_by_text('Allow').click()
        assert requests == ['https://www.googletagmanager.com/gtag/js?id=' + ID]
        page.add_script_tag(url=ORIGIN + '/' + GA_ASSET)
        commands = page.evaluate('dataLayer.map(cmd => Array.from(cmd))')
        assert [cmd[0] for cmd in commands] == ['js', 'config']
        _, measurement, config = commands[1]
        assert measurement == ID and config['docs_version'] == '2.4.13.7'
        assert config['page_location'] == ORIGIN + '/2.4.13.7/index.html'
        assert config['page_referrer'] == 'https://example.org/'
        assert len(requests) == 1 and not errors
        if scenario == 'storage-blocked':
            page.reload()
            assert settings.locator('button:visible').count() == 2 and len(requests) == 1
            return

        for count, (path, version) in enumerate([('5.x/index.html', '5.x'),
                                                 ('java/2.4.11/index.html', '2.4.11'),
                                                 ('ref/2.4.13.7/classes.html', '2.4.13.7')], 2):
            page.goto(ORIGIN + '/' + path)
            frame = page.frame(name='classFrame') if path.startswith('java/') else page
            assert frame.evaluate('dataLayer[1][2].docs_version') == version
            assert len(requests) == count and not errors, (requests, errors)
        other = ctx.new_page()
        other.goto(ORIGIN + '/4.x/index.html')
        page.evaluate("document.cookie = 'ocvdocs_ga=test; Domain=docs.opencv.org; Path=/; Secure'")
        settings.locator('summary').click()
        settings.get_by_text('Decline').click()
        assert page.evaluate(f"window['ga-disable-{ID}']")
        other.wait_for_function(f"window['ga-disable-{ID}']")
        assert 'ocvdocs_ga=' not in page.evaluate('document.cookie')
        page.reload()
        assert len(requests) == 5 and not errors


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', chromium_sandbox=True)
        print('Chrome', browser.version)
        for case in ['desktop', 'mobile', 'storage-blocked', 'preview', 'gpc', 'existing']:
            check(browser, case)
        browser.close()
        print('Analytics checks passed')
