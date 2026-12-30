#!/usr/bin/env python3
"""Check a downloaded or installed build against the RC manifest, file by file (ALPHA-11, after publication).

    python3 tools/release/verify_download.py docs/releases/alpha/artifacts/alpha10/rc-manifest.json --platform linux-x86_64 ~/Downloads/RiffchargedRacing-....zip
    python3 tools/release/verify_download.py MANIFEST --platform windows-x86_64 /path/to/installed/folder --allow-extra '.itch/*' --allow-extra '.itch.toml'

itch.io may rebuild the ZIP container, so the ZIP's own hash is only printed; what must match is every file inside. A folder installed by the itch app may
lack the top folder `RiffchargedRacing/` (`RiffRacers/` in the two alphas before the rename; butler pushed its contents): that prefix is stripped automatically when every downloaded path lacks it. Files the itch app adds
are named with `--allow-extra`; anything else extra, missing or changed is a mismatch, and the exit code is 1. This reads files only; it never contacts itch.io.
"""
import argparse
import fnmatch
import json
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release.packaging import PROGRAMS
from release.runtime import sha256
from release.rc_manifest import tree, zip_members


def downloaded(path):
    """path -> (size, sha256, executable or None) for a ZIP or a folder."""
    if path.is_file():
        import zipfile
        with zipfile.ZipFile(path) as archive:
            modes = {info.filename: bool((info.external_attr >> 16) & 0o111) for info in archive.infolist() if not info.is_dir()}
        return {name: (size, digest, modes.get(name)) for name, (size, digest) in zip_members(path).items()}
    if path.is_dir(): return {f['path']: (f['size'], f['sha256'], f['executable']) for f in tree(path)}
    raise ValueError('not a ZIP file or a folder: %s' % path)


def compare(manifest, platform, path, allow_extra=()):
    recorded = {f['path']: f for f in manifest['bundles'][platform]}
    found = downloaded(path)
    for prefix in (name + '/' for name in PROGRAMS):
        if recorded and all(p.startswith(prefix) for p in recorded) and found and not any(p.startswith(prefix) for p in found):
            recorded = {p[len(prefix):]: f for p, f in recorded.items()}
    problems = ['missing %s' % p for p in sorted(recorded.keys() - found.keys())]
    extra = sorted(p for p in found.keys() - recorded.keys() if not any(fnmatch.fnmatch(p, g) for g in allow_extra))
    problems += ['extra %s' % p for p in extra]
    for p in sorted(recorded.keys() & found.keys()):
        size, digest, executable = found[p]
        if digest != recorded[p]['sha256'] or size != recorded[p]['size']: problems.append('changed %s' % p)
        elif executable is not None and platform.startswith(('linux', 'macos')) and recorded[p]['executable'] and not executable: problems.append('lost the executable bit: %s' % p)
    return problems, len(recorded)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('manifest'); parser.add_argument('path')
    parser.add_argument('--platform', required=True, choices=('linux-x86_64', 'windows-x86_64', 'macos-x86_64', 'macos-arm64'))
    parser.add_argument('--allow-extra', action='append', default=[], help='glob of files the itch app adds (repeatable)')
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text())
    if manifest.get('status') != 'frozen': print('NOTE: the manifest status is "%s", not "frozen": this is not a release candidate' % manifest.get('status'))
    path = Path(args.path)
    if path.is_file():
        want = next(a for a in manifest['archives'] if a['platform'] == args.platform)
        print('ZIP container hash %s the manifest (informational: itch.io may rebuild the container)' % ('equals' if sha256(path) == want['sha256'] else 'differs from'))
    problems, count = compare(manifest, args.platform, path, args.allow_extra)
    for line in problems[:40]: print('MISMATCH', line)
    print('DOWNLOAD VERIFY (%s, %d files in the manifest): %s' % (args.platform, count, 'PASS, every file matches' if not problems else 'FAIL, %d differences' % len(problems)))
    sys.exit(1 if problems else 0)


if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError, OSError) as error:
        print('DOWNLOAD VERIFY FAILED: ' + str(error), file=sys.stderr); sys.exit(1)
