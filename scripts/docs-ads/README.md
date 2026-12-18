# Analytics and AdSense on hosted OpenCV documentation

The publisher can add GA4 to reader pages and one manual right-side ad to recognized
articles on `https://docs.opencv.org`. Both features default to off in the downloader.
They run on extracted HTML, leaving the upstream templates and downloadable ZIP files
unchanged. Enable either one independently.

## Google Analytics

Use the existing OpenCV GA4 web stream, `G-48E6W9GRVZ`. Check the privacy disclosure,
consent controls and content security policy before enabling. On first use, an inline
prompt offers Allow and Decline. The choice applies across versions on this origin.
Visitors can change it under **Analytics settings** at the end of the content. If
local storage is unavailable, the decision lasts for that page only. No analytics
tag loads before opt-in. Withdrawing disables measurement and clears Docs-specific
analytics cookies. Global Privacy Control skips the integration.

Analytics covers mobile and desktop, including indexes, API lists and search pages.
The helper skips redirects, static helpers and crawler files. The loader skips previews,
existing Google tags and embedded frames, except for the main class frame in legacy
Javadoc. Review any `analytics-existing-tag` results before publishing. Check for
separately injected tags at the origin or CDN as well.

The [initial page view](https://developers.google.com/analytics/devguides/collection/ga4/views)
comes from one GA4 configuration call. It sends the page URL without the query or
fragment, limits the referrer to its origin and includes the served release as
`docs_version`. Check the stream's enhanced measurement settings separately.
Filter by **Host name** `docs.opencv.org` and use **Page path** to compare versions,
including `/ref/` and `/java/`. To report directly on `docs_version`, register it
as an event-scoped custom dimension in GA4. Redirects count at the destination.
Only opted-in visits are measured.

## AdSense

- Confirm AdSense site approval, the publisher and unit in `opencv-docs-ad.js`, the site's
  privacy disclosures and the content security policy. Leave Auto ads off for a single placement.
- Check the published European and US messages in AdSense Privacy & messaging.
  On eligible pages the AdSense tag loads Google's consent management platform (CMP).
  The loader uses [Google's callback queue](https://developers.google.com/funding-choices/fc-api-docs)
  to wait for the IAB TCF API. If the site already provides that API, it listens directly.
  Loading the tag to collect a decision contacts Google before a manual ad is requested.
  Global Privacy Control skips this integration entirely.
- The manual unit requires an explicit signal that GDPR does not apply or consent
  for purpose 1 and Google Advertising Products (vendor 755). Google also reads the TC
  string and handles US state opt-outs. Missing CMP data never authorizes the unit.
  Check the regional choices, withdrawal links and the Docs advertising notice before
  rolling out to additional versions.
- Check [Google's consent guidance](https://support.google.com/adsense/answer/13554116)
  and [responsive unit sizing](https://support.google.com/adsense/answer/9183363).

At desktop widths of at least 1280 CSS pixels, modern Sphinx uses a 200 × 200 unit
below a short contents list or above a long one. Articles without that list can use
a separate right column. Doxygen, legacy Sphinx and Java class pages use a 300 × 250
unit where there is room. A failed script load, an unfilled unit or a withdrawn
decision removes the placement. No ads run in frames or on local previews.

## Publish

The example `scripts/download_artifacts.sh` has a placeholder token and a test path.
Confirm the downloader and destination used by the scheduled job before deploying.
Install this directory alongside that downloader and retain the server's configuration.
The nightly job needs Python 3.8+ even when both features are off.

Before changing the scheduled job, run the offline publisher test from a checkout
on the hosting server. Set `TMPDIR` to a writable staging directory on the **same
filesystem** as the live versions. The test uses temporary sites and local ZIPs.

```sh
TMPDIR=/path/to/staging python3 scripts/docs-ads/test_publish.py
```

The job stages a full version next to the live directory. Allow space for both
trees, check that the web server can read the new files and keep server-managed
files outside the version directories. Use physical version directories on the
same mount as their parent. The publisher rejects symlink aliases. On Linux,
replacing an existing version requires
[`renameat2(RENAME_EXCHANGE)`](https://man7.org/linux/man-pages/man2/rename.2.html)
in libc and support from the filesystem. The test also supports macOS directory swaps.

The publisher requires a nonempty index and `js/bin/opencv.js`. It assembles and
prepares the new tree before switching directories in one operation. If validation,
preparation or the switch fails, the previous version stays in place. The job tries
both branches and exits nonzero with the failed branch names if either fails.
It removes the old tree after a successful swap. Keep a separate backup for rollback.

Set the appropriate environment variables in the job that publishes 4.x and 5.x.
Use `prepare.py` when publishing future numbered releases.

| Job environment | Helper argument | When to enable |
| --- | --- | --- |
| `OPENCV_DOCS_ANALYTICS=1` | `--analytics` | After verifying Analytics consent and the stream |
| `OPENCV_DOCS_ADS=1` | `--ads` | After site approval and ad privacy checks |

Pass both arguments to prepare both features. Invoking the helper with neither
argument retains its original ads-only behavior.

Start with a single version. Staging hosts skip Google tags by design. On the public
host check for one initial `page_view` in GA4 Realtime after opt-in and no Analytics
request after refusal. Test mobile and desktop, settings changes and cross-version
navigation. Verify the next scheduled build retains the changes. For ads check
the opt-out links, one unit at most on wide screens and no unit after refusal.
Do not click live ads to test them.

For existing versions, take a backup and work on a fresh staging copy of the
published site before generating compressed sidecars. The archive sweep discovers
physical versions under the site root, `ref/` and `java/`, including 2.x, prereleases
and nightly directories. It skips symlink aliases. Each version must have its own
`index.html` or `index.htm`. Compare the printed roots with the site's inventory.
Check redirect targets and any separately mounted archives. Pass atypically named
version directories explicitly. Verify actual legacy Sphinx and Javadoc pages in
the 2.x tree before switching the live files.

```sh
# Dry run, then prepare Analytics across the staged site.
python3 scripts/docs-ads/prepare.py --analytics --all-versions /stage/docs
python3 scripts/docs-ads/prepare.py --analytics --all-versions --apply /stage/docs

# For a single release, use the version directory directly.
python3 scripts/docs-ads/prepare.py --analytics --apply /stage/docs/5.1.0

# After ad approval, add ads to the same staged trees without changing Analytics.
python3 scripts/docs-ads/prepare.py --ads --all-versions --apply /stage/docs
```

Review the dry run for skipped files, existing tags and unknown ad layouts.
A page with existing AdSense markup gets no additional ad. Repeating the command
on the same output is safe. On error, discard the partial staging copy. Rebuild
precompressed files if used, verify nested asset URLs, then publish the checked tree
using the site's normal deployment process and refresh the affected cache entries.

## Roll back

Unset the corresponding flag and republish clean nightly artifacts. Restore saved
archive trees or run the following on a staging copy to remove Analytics alone.
Use `--ads` to remove ads alone or both flags to remove both. Rebuild compressed
copies, publish the checked trees and refresh the same cache entries.

```sh
python3 scripts/docs-ads/prepare.py --analytics --all-versions --remove --apply /stage/docs
```

## Check locally

```sh
python3 scripts/docs-ads/test_prepare.py
python3 scripts/docs-ads/test_publish.py
python3 scripts/docs-ads/check_analytics.py
python3 scripts/docs-ads/check_browser.py
```

The first two tests use the Python standard library and Bash. The browser tests
need Playwright for Python and an installed Chrome browser. They intercept all
requests and simulate Google's scripts without recording visits or serving ads.
