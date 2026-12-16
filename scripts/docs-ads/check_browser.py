"""Optional offline smoke test. Requires Playwright for Python and installed Chrome."""
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

from prepare import ASSETS, transform


def check(browser, *, width=1440, host='docs.opencv.org', scenario='allow'):
    with browser.new_context(viewport={'width': width, 'height': 900}, service_workers='block') as ctx:
        requests = []
        hosted = scenario.startswith('google-')
        body = '<!-- Doxygen --><div class="contents" style="height:450px">Text</div>'
        if scenario == 'old':
            body = ('<!-- Sphinx --><div class="document">'
                    '<div class="body" style="height:450px">Text</div></div>')
        if scenario == 'article':
            body = ('<style>.bd-main .bd-content .bd-article-container{max-width:960px}</style>'
                    '<main class="bd-main"><div class="bd-content"><div class="bd-article-container">'
                    '<article class="bd-article"><div style="height:450px">Text</div></article>'
                    '</div></div></main>')
        if scenario in ('short', 'long'):
            height = 140 if scenario == 'short' else 2000
            body = ('<article class="bd-article"></article><div class="bd-sidebar-secondary">'
                    f'<div class="sidebar-secondary-items" style="height:{height}px"></div></div>')
        original = f'<!doctype html><head><title>Test</title></head><body>{body}</body>'
        page_html, _ = transform(Path('guide.html'), original.encode())

        def route(r):
            url = urlsplit(r.request.url)
            if url.hostname == 'pagead2.googlesyndication.com':
                requests.append(url.path)
                if scenario in ('blocked', 'google-blocked'):
                    return r.abort()
                tag = """
                    window.__tcfapi = window.stub;
                    window.googlefc.callbackQueue.forEach(entry => entry.CONSENT_API_READY());
                """ if hosted else '/* no live ads */'
                return r.fulfill(body=tag, content_type='application/javascript',
                                 headers={'Access-Control-Allow-Origin': '*'})
            if url.hostname == host:
                if url.path == '/guide.html':
                    return r.fulfill(body=page_html, content_type='text/html')
                if url.path[1:] in ASSETS:
                    return r.fulfill(path=Path(__file__).with_name(url.path[1:]))
            r.abort()

        ctx.route('**/*', route)
        page = ctx.new_page()
        if scenario == 'gpc':
            page.add_init_script('Object.defineProperty(navigator, "globalPrivacyControl", {value:true})')
        if scenario != 'google-absent':
            page.add_init_script("""
                window.stub = (cmd, version, cb) => {
                    if (cmd === 'addEventListener' && version === 2) window.handler = cb;
                };
                window.decide = (allowed, event = 'tcloaded') => window.handler?.({
                    cmpStatus: 'loaded', eventStatus: event, gdprApplies: true,
                    purpose: {consents: {1: allowed}}, vendor: {consents: {755: true}}
                }, true);
            """ + ('' if hosted else 'window.__tcfapi = window.stub;'))
        page.goto(f'https://{host}/guide.html')
        unit = page.locator('ins.adsbygoogle')
        page.evaluate("""() => {
            window.decide?.(true, 'cmpuishown');
            window.decide?.(false);
            window.handler?.({cmpStatus: 'loaded', eventStatus: 'tcloaded', gdprApplies: true,
                              purpose: {consents: {1: true}}, vendor: {consents: {755: false}}}, true);
        }""")
        assert len(requests) == int(hosted) and not unit.count()
        assert not page.evaluate('window.adsbygoogle?.length')
        if scenario in ('outside', 'google-outside'):
            page.evaluate("window.handler({cmpStatus: 'loaded', gdprApplies: false}, true)")
        elif scenario in ('denied', 'google-denied', 'google-absent', 'google-blocked'):
            assert page.locator('#opencv-docs-privacy a').count() == 4
            assert not page.locator('.opencv-docs-columns').count()
            return
        else:
            page.evaluate('window.decide?.(true); window.decide?.(true)')
        if width < 1280 or host != 'docs.opencv.org' or scenario == 'gpc':
            assert not requests and not unit.count() and not page.locator('.opencv-docs-columns').count()
            return
        page.wait_for_function('window.adsbygoogle?.length === 1', timeout=3000)
        if scenario != 'blocked':
            assert unit.count() == 1
            box = unit.bounding_box()
            assert box['x'] + box['width'] <= width
            if scenario in ('short', 'long', 'article'):
                assert box['width'] == box['height'] == 200
                if scenario != 'article':
                    assert (box['y'] > 140) == (scenario == 'short')
                else:
                    assert page.locator('article').bounding_box()['width'] >= 900
            else:
                assert (box['width'], box['height']) == (300, 250)
            if scenario == 'unfilled':
                unit.evaluate("el => el.dataset.adStatus = 'unfilled'")
            else:
                page.evaluate('window.decide(false)')
        page.wait_for_selector('#opencv-docs-ad, .opencv-docs-columns', state='detached', timeout=3000)
        assert len(requests) == 1
        if scenario not in ('short', 'long'):
            assert page.locator('body > div.contents, .document > .body, .bd-article-container > article').count() == 1


if __name__ == '__main__':
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', chromium_sandbox=True)
        print('Chrome', browser.version)
        for case in ['allow', 'outside', 'short', 'long', 'article', 'old',
                     'denied', 'gpc', 'unfilled', 'blocked', 'google-allow', 'google-outside',
                     'google-absent', 'google-denied', 'google-blocked']:
            check(browser, scenario=case)
        check(browser, width=1279)
        check(browser, host='preview.example.org')
        browser.close()
        print('Browser checks passed')
