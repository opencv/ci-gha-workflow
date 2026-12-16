/* OpenCV Docs Analytics */
// One opt-in decision for the hosted Docs origin, independent of ad eligibility.
(() => {
    'use strict';
    const id = 'G-48E6W9GRVZ';
    const key = 'opencv-docs-analytics';
    const disabled = 'ga-disable-' + id;
    if (location.origin !== 'https://docs.opencv.org' || navigator.globalPrivacyControl ||
        window[disabled] || window.gtag || document.getElementById(key) ||
        document.querySelector('script[src*="googletagmanager.com/"]') ||
        !document.body || document.body.tagName === 'FRAMESET') return;

    // Old Javadoc uses a frameset. Only its same-origin main class document counts.
    if (window.top !== window && !(window.parent === window.top &&
        window.frameElement?.name === 'classFrame' &&
        window.parent.document.body?.tagName === 'FRAMESET')) return;

    const content = document.querySelector('article.bd-article, div.contents, .document .body, .contentContainer') ||
        document.querySelector('main') || document.body;
    const settings = document.createElement('details');
    settings.id = key;
    const summary = document.createElement('summary');
    summary.textContent = 'Analytics settings';
    const policy = document.createElement('a');
    policy.href = 'https://opencv.org/privacy-policy/';
    policy.textContent = 'Privacy policy';

    let started = false;
    function measure() {
        window[disabled] = false;
        if (started) return;
        started = true;
        const version = location.pathname.match(/^\/(?:ref\/|java\/)?([^/]+)/);
        const layer = window.dataLayer = window.dataLayer || [];
        function gtag() { layer.push(arguments); }
        gtag('js', new Date());
        // The config command sends the initial page_view. Don't send it twice.
        gtag('config', id, {
            page_location: location.origin + location.pathname,
            page_referrer: document.referrer ? new URL(document.referrer).origin + '/' : '',
            docs_version: version ? version[1] : 'unknown',
            cookie_domain: location.hostname,
            cookie_prefix: 'ocvdocs',
            allow_google_signals: false,
            allow_ad_personalization_signals: false
        });
        const tag = document.createElement('script');
        tag.async = true;
        tag.referrerPolicy = 'origin';
        tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
        document.head.append(tag);
    }

    function update(choice) {
        const allowed = choice === 'allow';
        const decided = allowed || choice === 'decline';
        settings.open = !decided;
        summary.textContent = 'Analytics settings' + (decided ? (allowed ? ' (on)' : ' (off)') : '');
        if (decided) content.append(settings);
        else content.prepend(settings);
        if (allowed) {
            measure();
        } else {
            window[disabled] = true;
            let cookies;
            try { cookies = document.cookie; } catch { return; }
            for (const cookie of cookies.split(';')) {
                const name = cookie.split('=')[0].trim();
                if (name.startsWith('ocvdocs_')) {
                    document.cookie = name + '=; Max-Age=0; Path=/; Domain=docs.opencv.org; Secure';
                }
            }
        }
    }

    function button(label, choice) {
        const el = document.createElement('button');
        el.type = 'button';
        el.textContent = label;
        el.addEventListener('click', () => {
            try { localStorage.setItem(key, choice); } catch { /* Current page only. */ }
            update(choice);
            summary.focus({preventScroll: true});
        });
        return el;
    }

    const panel = document.createElement('div');
    const text = document.createElement('span');
    const actions = document.createElement('span');
    text.append('May OpenCV use Google Analytics cookies to measure visits to Docs? ', policy);
    actions.append(button('Allow', 'allow'), ' ', button('Decline', 'decline'));
    panel.append(text, actions);
    settings.append(summary, panel);

    function readChoice() {
        try { return localStorage.getItem(key); } catch { return null; }
    }
    update(readChoice());
    window.addEventListener('storage', event => {
        if (event.key === key || event.key === null) update(readChoice());
    });
})();
