#!/usr/bin/env python3
"""Release-candidate manifest: every file of both bundles and both ZIPs with SHA-256, tied to the commit, version and build id.

    python3 tools/release/rc_manifest.py create 0.1.0-alpha.1 beta --out docs/releases/alpha/artifacts/alpha10/rc-manifest.json
    python3 tools/release/rc_manifest.py verify docs/releases/alpha/artifacts/alpha10/rc-manifest.json

`create` never calls a candidate frozen by itself word: `status` is `frozen` only when the release manifest is clean, names the commit that is checked out
now, and the working tree has no changes; otherwise it is `stale` (the build is older than the checked-out commit) or `dirty`. `verify` recomputes every hash and
exits 1 on any missing, extra or changed file, so "unchanged since test" (gate G14) is a command, not a claim. Nothing is built, uploaded or published.
"""
import argparse
import json
import subprocess
import sys
import zipfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release.runtime import sha256
from release.packaging import KEYS
from release.versioning import ROOT, CHANNELS, validate_request


DIRECTORY = {value: key for key, value in KEYS.items()}      # linux-x86_64 -> linux (the bundle folder under dist/<channel>/<version>/)


def git(*args):
    return subprocess.run(['git', '-C', str(ROOT), *args], capture_output=True, text=True, check=True).stdout.strip()


def tree(directory):
    files = []
    for path in sorted(p for p in directory.rglob('*') if p.is_file() or p.is_symlink()):
        if path.is_symlink(): raise ValueError('symbolic link in a bundle: %s' % path)
        files.append({'path': path.relative_to(directory).as_posix(), 'size': path.stat().st_size, 'sha256': sha256(path), 'executable': bool(path.stat().st_mode & 0o111)})
    return files


def zip_members(package):
    """Every file inside a release ZIP: path -> (size, sha256), read from the archive itself."""
    import hashlib
    members = {}
    with zipfile.ZipFile(package) as archive:
        for info in archive.infolist():
            if info.is_dir(): continue
            digest = hashlib.sha256()
            with archive.open(info) as handle:
                for block in iter(lambda: handle.read(1 << 20), b''): digest.update(block)
            members[info.filename] = (info.file_size, digest.hexdigest())
    return members


def archive_problems(key, package, files):
    """The unpacked bundle directory must be exactly what the ZIP holds: no leftovers from test runs, no missing or changed file."""
    inside = zip_members(package)
    outside = {f['path']: (f['size'], f['sha256']) for f in files}
    problems = ['%s: in the folder but not in the ZIP: %s' % (key, p) for p in sorted(outside.keys() - inside.keys())]
    problems += ['%s: in the ZIP but not in the folder: %s' % (key, p) for p in sorted(inside.keys() - outside.keys())]
    problems += ['%s: folder and ZIP differ: %s' % (key, p) for p in sorted(inside.keys() & outside.keys()) if inside[p] != outside[p]]
    return problems


def create(version, channel):
    validate_request(version, channel)
    output = ROOT / 'dist' / channel / version
    release = json.loads((output / 'manifests/release.json').read_text())
    if release['version'] != version or release['channel'] != channel: raise ValueError('release manifest does not match the request')
    head = git('rev-parse', 'HEAD')
    clean = git('status', '--porcelain') == ''
    if release.get('dirty'): status = 'dirty'
    elif release['commit'] != head: status = 'stale'
    else: status = 'frozen' if clean else 'dirty'
    archives, bundles = [], {}
    for key, artifact in sorted(release['platforms'].items()):
        package = output / 'packages' / artifact['filename']
        digest = sha256(package)
        if digest != artifact['sha256'] or package.stat().st_size != artifact['size']: raise ValueError('package does not match the release manifest: ' + artifact['filename'])
        archives.append({'platform': key, 'filename': artifact['filename'], 'size': artifact['size'], 'sha256': digest})
        base = output / DIRECTORY[key]
        if not base.is_dir(): raise ValueError('bundle directory missing: %s' % base)
        bundles[key] = tree(base)
        mismatch = archive_problems(key, package, bundles[key])
        if mismatch: raise ValueError('bundle folder and ZIP differ (%d, first: %s)' % (len(mismatch), mismatch[0]))
    return {'schema': 1, 'status': status, 'version': release['version'], 'version_full': release.get('version_full'), 'channel': channel, 'rc': release.get('rc'),
            'commit': release['commit'], 'build_id': release['build_id'], 'source_fingerprint': release['source_fingerprint'], 'distribution': release.get('distribution'),
            'checked_out_commit_when_created': head, 'working_tree_clean_when_created': clean, 'archives': archives, 'bundles': bundles}


def verify(manifest, root=None):
    output = (root or ROOT) / 'dist' / manifest['channel'] / manifest['version']
    problems = []
    for archive in manifest['archives']:
        package = output / 'packages' / archive['filename']
        if not package.is_file(): problems.append('missing archive ' + archive['filename']); continue
        if package.stat().st_size != archive['size'] or sha256(package) != archive['sha256']: problems.append('changed archive ' + archive['filename'])
    for key, recorded in manifest['bundles'].items():
        base = output / DIRECTORY[key]
        if not base.is_dir(): problems.append('missing bundle ' + key); continue
        actual = {f['path']: f for f in tree(base)}
        want = {f['path']: f for f in recorded}
        problems += ['%s: missing %s' % (key, p) for p in sorted(want.keys() - actual.keys())]
        problems += ['%s: extra %s' % (key, p) for p in sorted(actual.keys() - want.keys())]
        problems += ['%s: changed %s' % (key, p) for p in sorted(want.keys() & actual.keys()) if want[p]['sha256'] != actual[p]['sha256'] or want[p]['executable'] != actual[p]['executable']]
        package = output / 'packages' / next(x['filename'] for x in manifest['archives'] if x['platform'] == key)
        if package.is_file(): problems += archive_problems(key, package, list(actual.values()))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    c = sub.add_parser('create'); c.add_argument('version'); c.add_argument('channel', choices=CHANNELS); c.add_argument('--out', required=True)
    v = sub.add_parser('verify'); v.add_argument('manifest')
    args = parser.parse_args()
    if args.command == 'create':
        data = create(args.version, args.channel)
        out = Path(args.out); out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(data, indent=1) + '\n')
        print('%s: status=%s commit=%s files=%s' % (out, data['status'], data['commit'][:12], {k: len(f) for k, f in data['bundles'].items()}))
    else:
        problems = verify(json.loads(Path(args.manifest).read_text()))
        for line in problems[:40]: print('MISMATCH', line)
        print('RC VERIFY: ' + ('PASS, every file matches' if not problems else 'FAIL, %d differences' % len(problems)))
        sys.exit(1 if problems else 0)


if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print('RC MANIFEST FAILED: ' + str(error), file=sys.stderr); sys.exit(1)
