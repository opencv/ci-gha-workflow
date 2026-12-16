# AdSense on hosted OpenCV documentation

This optional publishing step adds one manual right-side unit to recognized articles on
`https://docs.opencv.org`. It runs on extracted HTML. The build artifacts, downloadable
ZIP files and upstream Sphinx and Doxygen templates stay unchanged.

## Before enabling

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
With Python 3.8+ available, set `OPENCV_DOCS_ADS=1` in the job environment to prepare
the extracted 4.x and 5.x sites. It is off by default. Check the actual destinations
of redirects separately.

Start with a single version. Staging hosts skip the Google tag by design. On the
public host check the consent and opt-out links, one unit at most on wide screens,
and no unit after refusal. Check code samples, the contents list and mobile layouts.
Do not click live ads to test them.

For existing versions, take a backup and work on a fresh staging copy of each
physical version directory. Skip symlink aliases and redirects. Each root must
contain its own `index.html`. Run before generating compressed sidecars.

```sh
python3 scripts/docs-ads/prepare.py /stage/4.13.0 /stage/5.1.0
python3 scripts/docs-ads/prepare.py --apply /stage/4.13.0 /stage/5.1.0
```

The first command reports the layouts and proposed changes without writing files.
Review unknown layouts and skipped files, including navigation, search and standalone
examples. A page with existing AdSense markup is left alone. Repeating the command
on the same output is safe. On error, discard the partial staging copy. Rebuild
precompressed files if used, verify nested asset URLs, then publish the checked tree
using the site's normal deployment process and refresh the affected cache entries.

## Roll back

Unset the flag and republish clean nightly artifacts. Restore the saved archive
trees or use `python3 scripts/docs-ads/prepare.py --remove --apply /stage/4.13.0`
on a staging copy before compression and publication. Refresh the same cache entries.

## Check locally

```sh
python3 scripts/docs-ads/test_prepare.py
python3 scripts/docs-ads/check_browser.py
```

The first test uses the Python standard library. The optional browser test needs
Playwright for Python and an installed Chrome browser. It intercepts all page
requests and uses a simulated CMP and ad script. It does not serve real ads.
