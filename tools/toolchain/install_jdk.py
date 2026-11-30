#!/usr/bin/env python3
"""Install the pinned JDK of tools/toolchain/toolchain.json into a new directory and print `JAVA_HOME=<path>`.

    python3 tools/toolchain/install_jdk.py --dest .cache/jdk [--archive FILE]

The tarball is the Eclipse Temurin release named in the lock; its size and SHA-256 are checked before anything is unpacked, and a mismatch deletes the
file and stops. Only `java -version` is run. No credentials, no other network access than the one pinned URL (none with --archive).
"""
import argparse
import hashlib
import json
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / 'tools/toolchain/toolchain.json'


class Refusal(ValueError):
    pass


def sha256_file(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(1 << 20), b''): digest.update(block)
    return digest.hexdigest()


def install(dest, archive=None, lock=LOCK, run_java=True):
    pin = json.loads(Path(lock).read_text())['jdk']
    dest = Path(dest)
    if dest.exists() and any(dest.iterdir()): raise Refusal('destination is not empty: %s' % dest)
    dest.mkdir(parents=True, exist_ok=True)
    if archive is None:
        archive = dest / 'jdk.tar.gz'
        with urllib.request.urlopen(pin['url'], timeout=300) as response, archive.open('wb') as out:
            while True:
                block = response.read(1 << 20)
                if not block: break
                out.write(block)
                if out.tell() > pin['size']: archive.unlink(); raise Refusal('the download is larger than the pinned size')
    archive = Path(archive)
    if archive.stat().st_size != pin['size'] or sha256_file(archive) != pin['sha256']:
        if archive.parent == dest: archive.unlink()
        raise Refusal('the JDK archive does not match the pinned size and SHA-256 (%s)' % pin['release'])
    with tarfile.open(archive) as bundle:
        bundle.extractall(dest / 'unpacked', filter='data')
    homes = [p for p in (dest / 'unpacked').iterdir() if p.is_dir()]
    if len(homes) != 1 or not (homes[0] / 'bin/java').is_file(): raise Refusal('unexpected JDK layout')
    if run_java:
        shown = subprocess.run([str(homes[0] / 'bin/java'), '-version'], capture_output=True, text=True, timeout=60)
        if pin['version_output'] not in shown.stderr + shown.stdout: raise Refusal('java -version does not report %s' % pin['version_output'])
    return homes[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--dest', required=True); parser.add_argument('--archive')
    args = parser.parse_args()
    home = install(args.dest, args.archive)
    print('JAVA_HOME=%s' % home.resolve())


if __name__ == '__main__':
    try: main()
    except (Refusal, OSError, KeyError, json.JSONDecodeError) as error:
        print('INSTALL JDK REFUSED: %s' % error, file=sys.stderr); sys.exit(1)
