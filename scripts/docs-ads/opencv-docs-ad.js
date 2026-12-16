/* OpenCV Docs AdSense */
// One manual unit on the public site. Keep previews, downloads and frames ad-free.
(() => {
    'use strict';
    if (location.origin !== 'https://docs.opencv.org' || window.top !== window ||
        navigator.globalPrivacyControl ||
        !window.matchMedia('screen and (min-width: 1280px)').matches) return;

    const layout = document.currentScript.dataset.layout;
    const selector = {
        sphinx: '.bd-sidebar-secondary .sidebar-secondary-items',
        'sphinx-article': 'article.bd-article',
        doxygen: 'div.contents',
        'legacy-sphinx': '.document .body',
        javadoc: '.contentContainer, main[role="main"]'
    }[layout];
    const content = document.querySelector(selector);
    if (!content || document.querySelector('ins.adsbygoogle, #opencv-docs-privacy')) return;
    const sidebar = layout === 'sphinx';
    if (!sidebar && (content.parentElement.clientWidth < 960 || content.clientHeight < 250)) return;

    const client = 'ca-pub-8582269986598641';
    const slot = '1951234583';
    let requested = false;
    let cleanup = () => {};

    function link(label, url) {
        const a = document.createElement('a');
        a.textContent = label;
        a.href = url;
        return a;
    }

    // Keep the disclosure available even if the visitor declines or the unit is empty.
    const privacy = document.createElement('details');
    privacy.id = 'opencv-docs-privacy';
    const summary = document.createElement('summary');
    summary.textContent = 'Advertising privacy on OpenCV Docs';
    privacy.append(summary,
        'OpenCV Docs uses Google AdSense. Google and other advertising partners may use cookies ',
        'and device identifiers to measure ads and personalize them based on visits to this and other sites. ',
        'You can turn off personalized Google ads in ',
        link('My Ad Center', 'https://myadcenter.google.com/'),
        ' and manage participating providers at ', link('YourAdChoices', 'https://optout.aboutads.info/'),
        '. Read ', link('how Google uses information', 'https://policies.google.com/technologies/partner-sites'),
        ' and the ', link('OpenCV privacy policy', 'https://opencv.org/privacy-policy/'), '.');
    (document.querySelector('article.bd-article') || content).append(privacy);

    function loadTag() {
        const src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';
        if (document.querySelector('script[src^="' + src + '"]')) return;
        const script = document.createElement('script');
        script.async = true;
        script.crossOrigin = 'anonymous';
        script.src = src + '?client=' + client;
        script.onerror = () => cleanup();
        document.head.append(script);
    }

    function place() {
        if (requested || !content.isConnected ||
            document.querySelector('ins.adsbygoogle, #opencv-docs-ad')) return;
        const ad = document.createElement('aside');
        ad.id = 'opencv-docs-ad';
        ad.setAttribute('aria-label', 'Advertisements');
        const unit = document.createElement('ins');
        unit.className = 'adsbygoogle';
        unit.dataset.adClient = client;
        unit.dataset.adSlot = slot;
        ad.append('Advertisements', unit);

        let columns;
        if (sidebar) {
            // A reference page may have hundreds of section links.
            if (content.getBoundingClientRect().bottom + 250 > window.innerHeight) {
                content.before(ad);
            } else {
                content.after(ad);
            }
        } else {
            if (content.parentElement.clientWidth < 960 || content.clientHeight < 250) return;
            columns = document.createElement('div');
            columns.className = 'opencv-docs-columns';
            content.before(columns);
            columns.append(content, ad);
        }

        const observer = new MutationObserver(() => {
            if (unit.dataset.adStatus === 'unfilled') cleanup();
        });
        cleanup = () => {
            observer.disconnect();
            ad.remove();
            if (columns && columns.isConnected) columns.replaceWith(content);
        };
        const box = unit.getBoundingClientRect();
        if (!box.width || !box.height || box.left < 0 ||
            box.right > document.documentElement.clientWidth ||
            getComputedStyle(ad).visibility !== 'visible') {
            cleanup();
            return;
        }
        requested = true;
        observer.observe(unit, {attributes: true, attributeFilter: ['data-ad-status']});
        loadTag();
        (window.adsbygoogle = window.adsbygoogle || []).push({});
    }

    function listen() {
        if (typeof window.__tcfapi !== 'function') return;
        window.__tcfapi('addEventListener', 2, (data, success) => {
            if (!success || !data || data.cmpStatus !== 'loaded') return;
            if (data.gdprApplies === false) {
                place();
                return;
            }
            if (!['tcloaded', 'useractioncomplete'].includes(data.eventStatus)) return;
            if (data.gdprApplies === true && data.purpose?.consents?.[1] === true &&
                data.vendor?.consents?.[755] === true) {
                place();
            } else {
                cleanup();
            }
        });
    }

    if (typeof window.__tcfapi === 'function') {
        listen();
    } else {
        // The AdSense tag delivers Google's privacy messages. With Auto ads off,
        // only place() queues a manual unit. Never infer consent from a timeout.
        const fc = window.googlefc = window.googlefc || {};
        fc.callbackQueue = fc.callbackQueue || [];
        fc.callbackQueue.push({CONSENT_API_READY: listen});
        loadTag();
    }
})();
