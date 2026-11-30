#!/usr/bin/env python3
"""Fetch the official butler (itch.io's upload tool) into a fresh directory and check it against tools/release/butler-lock.json.

    python3 tools/release/fetch_butler.py [--dir .cache/butler/download-YYYY-MM-DD]       # fetch, compare, print the path to use with --butler
    python3 tools/release/fetch_butler.py --update-lock                                   # adopt a newer butler on purpose (rewrites the lock)

Source: https://broth.itch.zone/butler/linux-amd64/LATEST/archive/default (the permanent URL the butler manual names for automation). broth publishes no checksum,
so the lock pins the archive and binary hashes computed at the first download; a different binary is refused until the lock is updated deliberately.
Only `butler version` is run. No login, no upload, no credentials.
"""
import argparse
import datetime
import hashlib
import json
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / 'tools/release/butler-lock.json'
SOURCE = 'https://broth.itch.zone/butler/linux-amd64/LATEST/archive/default'


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''): digest.update(block)
    return digest.hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dir', default=str(ROOT / '.cache/butler' / ('download-' + datetime.date.today().isoformat())))
    parser.add_argument('--update-lock', action='store_true')
    args = parser.parse_args()
    target = Path(args.dir)
    if target.exists() and any(target.iterdir()): raise SystemExit('directory is not empty: %s (use a new one)' % target)
    target.mkdir(parents=True, exist_ok=True)
    archive = target / 'butler-linux-amd64.zip'
    with urllib.request.urlopen(SOURCE, timeout=120) as response: archive.write_bytes(response.read())
    unpacked = target / 'unpacked'
    with zipfile.ZipFile(archive) as bundle:
        for name in bundle.namelist():
            if name.startswith('/') or '..' in Path(name).parts: raise SystemExit('unsafe path in the archive: ' + name)
        bundle.extractall(unpacked)
    binary = unpacked / 'butler'
    binary.chmod(0o755)
    version = subprocess.run([str(binary), 'version'], capture_output=True, text=True, timeout=60).stdout.strip()
    found = {'archive_sha256': sha256_file(archive), 'binary_sha256': sha256_file(binary)}
    lock = json.loads(LOCK.read_text())
    print('butler: %s\nbinary: %s' % (version, binary))
    if all(found[k] == lock[k] for k in found):
        print('LOCK: matches butler-lock.json (%s)' % lock['version'])
        return
    if not args.update_lock:
        print('LOCK MISMATCH: the downloaded butler is not the pinned %s. Nothing was changed. Use --update-lock to adopt it on purpose.' % lock['version'], file=sys.stderr)
        sys.exit(1)
    lock.update(found, version=version.split(',')[0], ref=version.rsplit('ref ', 1)[-1], built=version.split('built on ')[-1].split(', ref')[0], fetched=datetime.date.today().isoformat())
    LOCK.write_text(json.dumps(lock, indent=1) + '\n')
    print('LOCK UPDATED to ' + lock['version'])


if __name__ == '__main__':
    main()
