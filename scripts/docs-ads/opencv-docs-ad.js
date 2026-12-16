/* OpenCV Docs AdSense */
// One manual unit on the public site. Keep previews, downloads and frames ad-free.
(() => {
    'use strict';
    if (location.origin !== 'https://docs.opencv.org' || window.top !== window ||
        navigator.globalPrivacyControl || typeof window.__tcfapi !== 'function' ||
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
    if (!content) return;

    const client = 'ca-pub-8582269986598641';
    const slot = '1951234583';
    let requested = false;
    let cleanup = () => {};

    function place() {
        if (requested || !content.isConnected ||
            document.querySelector('ins.adsbygoogle, #opencv-docs-ad')) return;
        const sidebar = layout === 'sphinx';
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
        const src = 'https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js';
        if (!document.querySelector('script[src^="' + src + '"]')) {
            const script = document.createElement('script');
            script.async = true;
            script.crossOrigin = 'anonymous';
            script.src = src + '?client=' + client;
            script.onerror = cleanup;
            document.head.append(script);
        }
        (window.adsbygoogle = window.adsbygoogle || []).push({});
    }

    // The site's certified CMP must install its TCF stub before this script.
    // Wait for a final decision. AdSense also reads the TC string itself.
    window.__tcfapi('addEventListener', 2, (data, success) => {
        if (!success || !data || data.cmpStatus !== 'loaded' ||
            !['tcloaded', 'useractioncomplete'].includes(data.eventStatus)) return;
        if (data.gdprApplies === false ||
            (data.gdprApplies === true && data.purpose?.consents?.[1] === true &&
             data.vendor?.consents?.[755] === true)) {
            place();
        } else {
            cleanup();
        }
    });
})();
