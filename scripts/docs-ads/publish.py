"""Publish one nightly ZIP without removing the live site during preparation."""
import argparse
import ctypes
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from prepare import prepare


def exchange(staged, live):
    """Atomically swap two nonempty directories, or fail without a delete fallback."""
    libc = ctypes.CDLL(None, use_errno=True)
    src, dst = os.fsencode(staged), os.fsencode(live)
    if sys.platform == 'linux' and hasattr(libc, 'renameat2'):
        at_fdcwd, rename_exchange = -100, 2
        result = libc.renameat2(at_fdcwd, src, at_fdcwd, dst, rename_exchange)
    elif sys.platform == 'darwin' and hasattr(libc, 'renamex_np'):
        rename_swap = 2
        result = libc.renamex_np(src, dst, rename_swap)
    else:
        raise RuntimeError("Atomic directory exchange unavailable on this host")
    if result != 0:
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(live))


def publish(archive, live, *, ads=False, analytics=False):
    if live.is_symlink() or (live.exists() and not live.is_dir()):
        raise ValueError(f"Expected a physical version directory: {live}")

    # The private staging directory and live version must share a filesystem.
    # After an exchange only the old release is inside the temporary directory.
    with TemporaryDirectory(dir=live.parent, prefix=f'.{live.name}.') as tmp:
        with ZipFile(archive) as z:
            z.extractall(tmp)
        html = Path(tmp) / 'doc/doxygen/html'
        js = Path(tmp) / 'js/bin/opencv.js'
        for path in (html / 'index.html', js):
            if not path.is_file() or not path.stat().st_size:
                raise ValueError(f"Missing or empty {path.relative_to(tmp)} in {archive}")
        # Retain companion assets as well as the canonical OpenCV.js build.
        for asset in list(js.parent.iterdir()):
            if asset != js and (html / asset.name).exists():
                raise ValueError(f"Conflicting JS asset: {asset.name}")
            asset.replace(html / asset.name)
        if ads or analytics:
            counts = prepare(html, apply=True, ads=ads, analytics=analytics)
            print(live, dict(counts))

        if live.exists():
            exchange(html, live)
        else:
            html.rename(live)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ads', action='store_true')
    parser.add_argument('--analytics', action='store_true')
    parser.add_argument('archive', type=Path)
    parser.add_argument('live', type=Path)
    publish(**vars(parser.parse_args()))
