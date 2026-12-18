"""Exercise the nightly publisher with local ZIPs and no network access."""
import json
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from prepare import GA_START, START
from publish import publish

HERE = Path(__file__).resolve().parent
HTML = 'doc/doxygen/html/'
BRANCHES = ('4.x', '5.x')
PAGE = b'<head></head><body><article class="bd-article">Guide</article></body>'


class PublishTest(unittest.TestCase):
    def setUp(self):
        # An explicit staging filesystem must not silently fall back to /tmp.
        tmp = tempfile.TemporaryDirectory(dir=os.environ.get('TMPDIR') or None)
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.site = self.root / 'site'
        for branch in BRANCHES:
            live = self.site / branch
            live.mkdir(parents=True)
            (live / 'index.html').write_bytes(b'previous')
            (live / 'opencv.js').write_bytes(b'previous JS')
            self.archive(branch)

        # Run a copy with isolated paths and a shell function in place of curl.
        job = (HERE.parent / 'download_artifacts.sh').read_text()
        for variable, folder in [('DEST_DIR', 'site'), ('TMP_DIR', 'tmp')]:
            job, count = re.subn(rf'^{variable}=.*$', f'{variable}="$PWD/{folder}"', job, flags=re.M)
            self.assertEqual(count, 1)
        self.listing = self.root / 'artifacts.json'
        self.listing.write_text(json.dumps({'artifacts': [
            {'name': 'opencv-docs-4.x', 'id': 4, 'created_at': '2026-12-18'},
            {'name': 'opencv-docs-5.x', 'id': 5, 'created_at': '2026-12-18'},
            {'name': 'opencv-docs-4.x', 'id': 1, 'created_at': '2026-12-17'},
            {'name': 'opencv-docs-4.x', 'id': 2, 'created_at': '2026-12-19', 'expired': True},
        ]}))
        stub = r"""
curl() {
    case "${!#}" in
        */actions/artifacts) cat artifacts.json; return ;;
        */4/zip) source=4.x.zip ;;
        */5/zip) source=5.x.zip ;;
        *) return 22 ;;
    esac
    while [[ $# -gt 1 ]]; do
        if [[ "$1" == -o ]]; then cp "$source" "$2"; return; fi
        shift
    done
    return 1
}
"""
        (self.root / 'nightly.sh').write_text(stub + job)
        (self.root / 'docs-ads').symlink_to(HERE)

    def archive(self, branch, *, index=True, js=True, conflict=False):
        with ZipFile(self.root / (branch + '.zip'), 'w') as z:
            if index:
                z.writestr(HTML + 'index.html', branch)
            z.writestr(HTML + 'guide.html', PAGE)
            z.writestr(HTML + 'opencv.js', 'placeholder')
            if js:
                z.writestr('js/bin/opencv.js', branch + ' JS')
                z.writestr('js/bin/opencv.wasm', 'companion')
            if conflict:
                z.writestr(HTML + 'opencv-docs-analytics.js', 'foreign asset')

    def run_job(self, analytics=False, ads=False):
        env = dict(os.environ, OPENCV_DOCS_ANALYTICS=str(int(analytics)),
                   OPENCV_DOCS_ADS=str(int(ads)), PYTHONDONTWRITEBYTECODE='1')
        result = subprocess.run(['bash', 'nightly.sh'], cwd=self.root, env=env,
                                text=True, capture_output=True, timeout=30)
        self.assertCountEqual(self.site.iterdir(), [self.site / b for b in BRANCHES])
        self.assertEqual(list((self.root / 'tmp').iterdir()), [])
        return result

    def check_site(self, branch, previous=False):
        live = self.site / branch
        expected = b'previous' if previous else branch.encode()
        self.assertEqual((live / 'index.html').read_bytes(), expected)
        self.assertEqual((live / 'opencv.js').read_bytes(), expected + b' JS')
        self.assertEqual((live / 'guide.html').exists(), not previous)
        self.assertEqual((live / 'opencv.wasm').exists(), not previous)

    def test_feature_combinations(self):
        for analytics in (False, True):
            for ads in (False, True):
                with self.subTest(analytics=analytics, ads=ads):
                    run = self.run_job(analytics, ads)
                    self.assertEqual(run.returncode, 0, run.stderr)
                    for branch in BRANCHES:
                        self.check_site(branch)
                        page = (self.site / branch / 'guide.html').read_bytes()
                        self.assertEqual(page.count(GA_START), int(analytics))
                        self.assertEqual(page.count(START), int(ads))

    def test_no_valid_artifact(self):
        listing = json.loads(self.listing.read_text())
        for item in listing['artifacts']:
            if item['name'] == 'opencv-docs-4.x':
                item['expired'] = True
        self.listing.write_text(json.dumps(listing))
        run = self.run_job()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('No valid artifact found for opencv-docs-4.x', run.stderr)
        self.check_site('4.x', previous=True)
        self.check_site('5.x')

    def test_missing_index(self):
        self.archive('4.x', index=False)
        run = self.run_job()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Failed to publish: 4.x', run.stderr)
        self.assertNotIn('Done', run.stdout)
        self.check_site('4.x', previous=True)
        self.check_site('5.x')

    def test_preparation_failure(self):
        self.archive('4.x', conflict=True)
        run = self.run_job(analytics=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Unrecognized file', run.stderr)
        self.check_site('4.x', previous=True)
        self.check_site('5.x')
        self.assertIn(GA_START, (self.site / '5.x/guide.html').read_bytes())

    def test_failed_second_download(self):
        (self.root / '5.x.zip').unlink()
        run = self.run_job()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Failed to publish: 5.x', run.stderr)
        self.check_site('4.x')
        self.check_site('5.x', previous=True)

    def test_missing_js_and_broken_zip(self):
        self.archive('4.x', js=False)
        (self.root / '5.x.zip').write_bytes(b'incomplete')
        run = self.run_job()
        self.assertNotEqual(run.returncode, 0)
        self.assertIn('Failed to publish: 4.x 5.x', run.stderr)
        for branch in BRANCHES:
            self.check_site(branch, previous=True)

    def test_failed_exchange(self):
        def fail(staged, live):
            self.assertEqual(staged.stat().st_dev, live.stat().st_dev)
            self.assertEqual((staged / 'opencv.js').read_bytes(), b'4.x JS')
            self.assertIn(GA_START, (staged / 'guide.html').read_bytes())
            self.check_site('4.x', previous=True)
            raise OSError('exchange failed')

        with patch('publish.exchange', side_effect=fail), self.assertRaisesRegex(OSError, 'exchange failed'):
            publish(self.root / '4.x.zip', self.site / '4.x', analytics=True)
        self.check_site('4.x', previous=True)
        self.assertEqual(list(self.site.glob('.4.x.*')), [])

    def test_first_release_and_alias(self):
        first = self.site / 'new'
        publish(self.root / '5.x.zip', first)
        self.assertEqual((first / 'opencv.js').read_bytes(), b'5.x JS')
        alias = self.site / 'alias'
        alias.symlink_to(first)
        with self.assertRaises(ValueError):
            publish(self.root / '4.x.zip', alias)
        self.assertTrue(alias.is_symlink())
        self.assertEqual((first / 'opencv.js').read_bytes(), b'5.x JS')


if __name__ == '__main__':
    unittest.main()
