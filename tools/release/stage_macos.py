#!/usr/bin/env python3
"""S5U-08: stage one Bob-built macOS `.app` for testers and for butler, apart from the build system. Nothing is uploaded.

    python3 tools/release/stage_macos.py --arch intel|arm64 --app "<dir>/RIFFCHARGED RACING.app" [--out dist/s5u08-macos-<arch>]
    python3 tools/release/stage_macos.py --arch intel|arm64 --app "<dir>/RIFFCHARGED RACING.app" --release dist/beta/<version>     # S5U-11: add it to a built release

The staging folder holds exactly one `.app` next to the notices of the other desktop packages; the build settings are read back from the app itself
(game.projectc), never recomputed from the working tree. Only the real executable gets 0755. A ZIP with the Unix modes is written beside the folder.
"""
import argparse
import configparser
import hashlib
import json
import plistlib
import shutil
import struct
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release import packaging, runtime
from release.versioning import ROOT, dump, identity, read_version

ARCH = {'intel': dict(cpu=0x01000007, name='x86_64', label='macOS-Intel', key='macos-intel'),
        'arm64': dict(cpu=0x0100000C, name='arm64', label='macOS-AppleSilicon', key='macos-arm64')}


def macho(path):
    """CPU, minimum macOS and the names of the linked system libraries of a program file."""
    head = path.read_bytes()[:64 * 1024 * 1024]
    magic, cpu = struct.unpack('<Ii', head[:8])
    if magic != 0xFEEDFACF: raise ValueError('not a thin 64-bit Mach-O file: ' + str(path))
    count, offset, minimum, libraries = struct.unpack('<I', head[16:20])[0], 32, None, set()
    for _ in range(count):
        command, size = struct.unpack('<II', head[offset:offset + 8])
        if command == 0x32: minimum = struct.unpack('<I', head[offset + 12:offset + 16])[0]       # LC_BUILD_VERSION: minos
        if command == 0xC:                                                                          # LC_LOAD_DYLIB
            name = head[offset + struct.unpack('<I', head[offset + 8:offset + 12])[0]:offset + size].split(b'\0')[0]
            libraries.add(name.decode().rsplit('/', 1)[-1])
        offset += size
    return cpu & 0xFFFFFFFF, '%d.%d' % (minimum >> 16, (minimum >> 8) & 255) if minimum else None, libraries


def settings(app):
    parser = configparser.RawConfigParser(strict=False); parser.optionxform = str
    parser.read_string((app / 'Contents/Resources/game.projectc').read_text(encoding='utf-8'))
    return parser


def check(app, arch):
    """Every problem found in the built app, as sentences; empty means it may be staged."""
    problems, want = [], ARCH[arch]
    if not (app.is_dir() and app.suffix == '.app'): return ['not a .app folder: ' + str(app)]
    links = [p for p in app.rglob('*') if p.is_symlink()]
    for link in links:
        if not link.exists(): problems.append('broken symlink: ' + str(link.relative_to(app)))
    info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    parser = settings(app)
    executable = app / 'Contents/MacOS' / str(info.get('CFBundleExecutable'))
    if not executable.is_file(): return problems + ['the program file named by CFBundleExecutable is missing: ' + str(executable.name)]
    expected = {'CFBundleIdentifier': root_setting('osx', 'bundle_identifier'), 'CFBundleShortVersionString': read_version()['GAME_VERSION']}
    for key, value in expected.items():
        if info.get(key) != value: problems.append('%s is %r, game.project/version.lua say %r' % (key, info.get(key), value))
    if parser['project']['version'] != info.get('CFBundleShortVersionString'): problems.append('game.projectc version differs from Info.plist')
    if not (app / 'Contents/Resources' / str(info.get('CFBundleIconFile'))).is_file(): problems.append('icon file named by Info.plist is missing')
    if parser['release'].get('architecture') != want['name']: problems.append('game.projectc architecture is %r, expected %r' % (parser['release'].get('architecture'), want['name']))
    cpu, minimum, libraries = macho(executable)
    for name in ('Metal', 'OpenGL'):
        if name not in libraries: problems.append('program file lacks a graphics interface: ' + name)
    if cpu != want['cpu']: problems.append('program file CPU 0x%x does not match %s' % (cpu, arch))
    if parser['release'].get('dirty') != '0': problems.append('the app was built from a dirty tree')
    return problems


def root_setting(section, key):
    parser = configparser.RawConfigParser(strict=False); parser.optionxform = str
    parser.read_string((ROOT / 'game.project').read_text(encoding='utf-8'))
    return parser[section][key]


def stage(app, arch, out):
    problems = check(app, arch)
    if problems: raise ValueError('; '.join(problems))
    out = Path(out)
    if out.exists(): raise ValueError('staging folder exists, refusing to overwrite: ' + str(out))
    info = plistlib.loads((app / 'Contents/Info.plist').read_bytes())
    release, version = settings(app)['release'], read_version()
    out.mkdir(parents=True)
    target = out / app.name
    shutil.copytree(app, target, symlinks=True)
    (target / 'Contents/MacOS' / info['CFBundleExecutable']).chmod(0o755)      # the only permission change: the real program file
    metadata = dict(version=info['CFBundleShortVersionString'], rc='', save_version=version['SAVE_VERSION'], channel=release['channel'], build_id=release['build_id'],
                    commit=release['commit'], dirty=release['dirty'] != '0', source_fingerprint=release['source_fingerprint'], distribution=release['distribution'])
    runtime.common_files(out, metadata, ARCH[arch]['key'], ARCH[arch]['name'])
    return out, metadata


def into_release(app, arch, output):
    """S5U-11: stage the app as `<release>/macos-<arch>/RiffchargedRacing`, zip it like the other platforms and record it in the release manifest.
    The app must come from the very build the release manifest describes (commit, build id, fingerprint, version, channel, distribution)."""
    output = Path(output)
    path = output / 'manifests/release.json'
    release = json.loads(path.read_text())
    key = ARCH[arch]['key']
    if packaging.KEYS[key] in release['platforms']: raise ValueError(key + ' is already part of this release; rebuild the release to replace it')
    if not (app / 'Contents/Resources/game.projectc').is_file(): raise ValueError('not a built app: Contents/Resources/game.projectc is missing')
    built = dict(settings(app)['release'])
    version = plistlib.loads((app / 'Contents/Info.plist').read_bytes()).get('CFBundleShortVersionString')
    wanted = dict(commit=release['commit'], build_id=release['build_id'], source_fingerprint=release['source_fingerprint'], channel=release['channel'], distribution=release['distribution'])
    problems = ['%s: the app says %r, the release says %r' % (name, built.get(name), value) for name, value in wanted.items() if built.get(name) != value]
    if version != release['version']: problems.append('version: the app says %r, the release says %r' % (version, release['version']))
    if problems: raise ValueError('the app does not belong to this release: ' + '; '.join(problems))
    folder, metadata = stage(app, arch, output / key / packaging.NAME)
    artifact = packaging.package(folder, output / 'packages' / packaging.filename(release['version'], release['channel'], key), release['source_date_epoch'], key)
    artifact['distribution'] = release['distribution']
    release['platforms'][packaging.KEYS[key]] = artifact
    release['platforms'] = dict(sorted(release['platforms'].items()))
    dump(path, release)
    with (output / 'checksums/SHA256SUMS.txt').open('a') as sums: sums.write(artifact['sha256'] + '  packages/' + artifact['filename'] + '\n')
    return folder, artifact


def checksums(folder):
    lines = ['%s  %s' % (hashlib.sha256(p.read_bytes()).hexdigest(), p.relative_to(folder).as_posix()) for p in sorted(folder.rglob('*')) if p.is_file() and p.name != 'SHA256SUMS.txt']
    (folder / 'SHA256SUMS.txt').write_text('\n'.join(lines) + '\n')
    return len(lines)


def archive(folder, destination, epoch):
    """ZIP of the staging folder with its Unix modes (the program file stays executable); symlinks are refused because the bundle has none."""
    stamp = time.gmtime(max(epoch, 315532800))
    date = (stamp.tm_year, stamp.tm_mon, stamp.tm_mday, stamp.tm_hour, stamp.tm_min, stamp.tm_sec // 2 * 2)
    with zipfile.ZipFile(destination, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for path in sorted(folder.rglob('*')):
            if path.is_symlink(): raise ValueError('symlink in staging folder: ' + str(path))
            if path.is_dir(): continue
            entry = zipfile.ZipInfo(path.relative_to(folder).as_posix(), date); entry.compress_type = zipfile.ZIP_DEFLATED
            entry.external_attr = (0o100000 | (path.stat().st_mode & 0o777)) << 16
            z.writestr(entry, path.read_bytes())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--arch', choices=ARCH, required=True)
    parser.add_argument('--app', required=True, type=Path)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--release', type=Path, help='add the app to this built release folder (dist/<channel>/<version>) instead of a free staging folder')
    args = parser.parse_args(argv)
    if args.release:
        folder, artifact = into_release(args.app, args.arch, args.release)
        print('added %s to %s (%s, %d bytes)' % (args.arch, args.release, artifact['filename'], artifact['size'])); return
    out = args.out or ROOT / 'dist' / ('s5u08-macos-' + args.arch)
    folder, metadata = stage(args.app, args.arch, out)
    count = checksums(folder)
    zip_path = folder.parent / packaging.filename(metadata['version'], metadata['channel'], ARCH[args.arch]['key'])
    archive(folder, zip_path, identity()['source_date_epoch'])
    print('staged %s (%d files, checksums written), ZIP %s' % (folder, count, zip_path))


if __name__ == '__main__':
    main()
