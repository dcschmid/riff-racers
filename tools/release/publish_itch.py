#!/usr/bin/env python3
"""The one release script for itch.io (ALPHA-12): local validation by default, a butler dry run on request, a real push only with explicit approval.

    publish_itch.py <version> <channel>                          # validate: local checks only, no network, no butler (default)
    publish_itch.py <version> <channel> --mode dry-run           # plus `butler push --dry-run` for both bundles (offline, no login)
    publish_itch.py <version> <channel> --mode push --target test|public --rc-manifest FILE \
        --approve-version V --approve-commit C --approve-hash-windows H --approve-hash-linux H [--approve-hash-macos-intel H --approve-hash-macos-arm64 H] \
        [--confirm-public] [--only windows|linux|macos-arm64|macos-intel] [--hidden]

What is pushed: the unpacked bundle folder `dist/<channel>/<version>/<linux|windows>/RiffchargedRacing`, never a ZIP, to the fixed itch.io channels `windows` and
`linux` (no version in the channel name) of a project from `itch-targets.json` (the allowlist). `--version` is the release manifest's `version_full`, e.g.
`0.1.0-alpha.1+rc.1`, and one version string is never reused for different content (ledger). Windows is pushed first, then Linux, one attempt each, no retry loop;
a failure marks the release INCOMPLETE and stops; running the same command again pushes only the channels that are not yet in the ledger.
Public pushes additionally need: manifest status `frozen`, the gate file's decision GO with a named approval, `--confirm-public`, and a finished rehearsal of
the same content on the test target (or the owner's written waiver, `--waive-rehearsal REASON`, which is printed and kept in the ledger). A push on a public page can be live at once, so GO comes before the first push, never after.

The API key is never read, printed or stored here: butler uses the owner's own login (`butler login`) or BUTLER_API_KEY. Nothing in this file contacts a network
itself; only `butler` does, and only in the modes dry-run (offline) and push.
"""
import argparse
import datetime
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release import rc_manifest
from release.packaging import KEYS, PROGRAMS, bundle_folder
from release.runtime import sha256
from release.versioning import ROOT, CHANNELS, SEMVER

CONFIG = ROOT / 'tools/release/itch-targets.json'
LOCK = ROOT / 'tools/release/butler-lock.json'
LEDGER = ROOT / 'docs/releases/alpha/artifacts/ledger/deploy-ledger.json'
GATE = ROOT / 'docs/releases/alpha/release-gate.md'
ORDER = ('windows', 'linux', 'macos-arm64', 'macos-intel')     # itch channel names, in push order; Windows and Linux are required, the macOS ones only when the release holds them (S5U-11)
REQUIRED = ('windows', 'linux')
CHANNEL_PLATFORM = {'windows': 'windows-x86_64', 'linux': 'linux-x86_64', 'macos-intel': 'macos-x86_64', 'macos-arm64': 'macos-arm64'}
PROJECT = re.compile(r'[a-z0-9_-]+/[a-z0-9_-]+')
COMMON = ('game.arcd', 'game.projectc', 'game.dmanifest', 'build-info.txt', 'README.txt', 'THIRD_PARTY_NOTICES.txt')
MAC_COMMON = ('build-info.txt', 'README.txt', 'THIRD_PARTY_NOTICES.txt')                # the engine data lives inside the .app
PUBLIC_ONLY = ('LICENSE.txt', 'FEEDBACK.txt')
MAC_CPU = {'macos-intel': 0x01000007, 'macos-arm64': 0x0100000C}                           # Mach-O cpu type of the program file


def mac_problems(folder, name):
    """A staged macOS bundle holds exactly one .app whose program file is a thin Mach-O of the right CPU and is executable (the ZIP keeps the Unix mode)."""
    apps = [p for p in folder.iterdir() if p.suffix == '.app']
    if len(apps) != 1: return ['the folder must hold exactly one .app, found %d' % len(apps)]
    app = apps[0]
    problems = []
    for needed in ('Contents/Info.plist', 'Contents/Resources/game.projectc', 'Contents/Resources/game.arcd', 'Contents/Resources/game.dmanifest'):
        if not (app / needed).is_file(): problems.append('app file missing: ' + needed)
    programs = [p for p in (app / 'Contents/MacOS').glob('*') if p.is_file()] if (app / 'Contents/MacOS').is_dir() else []
    if len(programs) != 1: return problems + ['Contents/MacOS must hold exactly one program file']
    head = programs[0].read_bytes()[:8]
    if len(head) < 8 or struct.unpack('<I', head[:4])[0] != 0xFEEDFACF or struct.unpack('<i', head[4:8])[0] & 0xFFFFFFFF != MAC_CPU[name]: problems.append('program file is not a 64-bit Mach-O file for %s' % name)
    if not programs[0].stat().st_mode & 0o111: problems.append('program file is not executable')
    return problems


class Refusal(ValueError):
    pass


def load_config(path=CONFIG):
    config = json.loads(Path(path).read_text())
    if config.get('channels') not in ({'windows': 'windows-x86_64', 'linux': 'linux-x86_64'}, CHANNEL_PLATFORM): raise Refusal('itch-targets.json: channels must be windows and linux, optionally macos-intel and macos-arm64')
    projects = {}
    for name in ('public', 'test'):
        project = config['targets'][name]['project']
        if project is not None and not PROJECT.fullmatch(project): raise Refusal('itch-targets.json: target %s is not account/slug (lower case)' % name)
        projects[name] = project
    if projects['public'] and projects['public'] == projects['test']: raise Refusal('itch-targets.json: the test target must be a different page than the public one')
    return projects


def inspect(version, channel, public=False, root=ROOT):
    """Local validation of one release folder. Returns (release manifest, [problems])."""
    problems = []
    if channel not in CHANNELS or channel == 'dev': raise Refusal('channel must be beta or stable (a dev build is never uploaded)')
    base_version = version.split('+', 1)[0]
    if not re.fullmatch(SEMVER, version) or not re.fullmatch(SEMVER, base_version): raise Refusal('not a valid SemVer version: %r' % version)
    output = root / 'dist' / channel / base_version
    if not (output / 'manifests/release.json').is_file(): raise Refusal('no release manifest for %s %s (build it first)' % (base_version, channel))
    release = json.loads((output / 'manifests/release.json').read_text())
    if release.get('version') != base_version or release.get('channel') != channel: problems.append('release manifest names another version or channel')
    if version not in (base_version, release.get('version_full', base_version)): problems.append('version %s is not the manifest version %s' % (version, release.get('version_full')))
    if release.get('dirty'): problems.append('the build was made from a dirty working tree')
    held = set(release.get('platforms', {}))
    if not {CHANNEL_PLATFORM[c] for c in REQUIRED} <= held or held - set(CHANNEL_PLATFORM.values()): problems.append('the manifest must hold Windows and Linux and may hold the two macOS builds, nothing else')
    for key, artifact in sorted(release.get('platforms', {}).items()):
        name = rc_manifest.DIRECTORY.get(key)
        if artifact.get('distribution') != 'itch': problems.append('%s: not an itch distribution build' % key)
        package = output / 'packages' / str(artifact.get('filename', ''))
        if not package.is_file() or package.stat().st_size == 0: problems.append('%s: package missing or empty' % key); continue
        if sha256(package) != artifact['sha256'] or package.stat().st_size != artifact['size']: problems.append('%s: package does not match the release manifest' % key)
        folder = bundle_folder(output / str(name))
        if not folder.is_dir() or not any(folder.iterdir()): problems.append('%s: bundle folder missing or empty' % key); continue
        mac = name.startswith('macos')
        for needed in (MAC_COMMON if mac else COMMON) + (PUBLIC_ONLY if public else ()):
            if not (folder / needed).is_file(): problems.append('%s: required file missing: %s' % (key, needed))
        info = {}
        if (folder / 'build-info.txt').is_file():
            info = dict(line.split('=', 1) for line in (folder / 'build-info.txt').read_text().splitlines() if '=' in line)
        if info.get('PLATFORM') != name: problems.append('%s: build-info.txt says platform %r (swapped bundles?)' % (key, info.get('PLATFORM')))
        if info.get('COMMIT') != release.get('commit') or info.get('GAME_VERSION') != base_version: problems.append('%s: build-info.txt does not match the release manifest' % key)
        if mac:
            problems += ['%s: %s' % (key, p) for p in mac_problems(folder, name)]
            continue
        program = PROGRAMS[folder.name]
        executable = folder / program[name]
        if not executable.is_file(): problems.append('%s: game executable missing' % key)
        else:
            magic = executable.read_bytes()[:4]
            if name == 'linux' and (magic != b'\x7fELF' or not executable.stat().st_mode & 0o111): problems.append('linux: %s is not an executable ELF file' % executable.name)
            if name == 'windows' and magic[:2] != b'MZ': problems.append('windows: %s is not a Windows executable' % executable.name)
        if name == 'linux':
            launcher = folder / program['start']
            if not launcher.is_file() or not launcher.stat().st_mode & 0o111: problems.append('linux: launcher %s missing or not executable' % launcher.name)
    return release, problems


def check_manifest(release, manifest_path, root=ROOT):
    """The recorded RC manifest must describe exactly these files (folder, ZIP, hashes)."""
    manifest = json.loads(Path(manifest_path).read_text())
    problems = []
    if manifest.get('commit') != release.get('commit') or manifest.get('build_id') != release.get('build_id'): problems.append('the RC manifest belongs to another build')
    old = rc_manifest.ROOT; rc_manifest.ROOT = root
    try: problems += ['RC manifest: ' + p for p in rc_manifest.verify(manifest)[:5]]
    finally: rc_manifest.ROOT = old
    return manifest, problems


def gate_allows_public(path=GATE):
    text = Path(path).read_text() if Path(path).is_file() else ''
    return '**Entscheidung: GO**' in text and 'Entwicklerfreigabe:** nicht erteilt' not in text and 'Entwicklerfreigabe:** [' not in text


def load_ledger(path):
    return json.loads(Path(path).read_text()) if Path(path).is_file() else {'schema': 1, 'entries': []}


def save_ledger(path, ledger):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(ledger, indent=1) + '\n')


def record(ledger, project, version, channel, manifest_sha, status, note=None):
    ledger['entries'].append({'project': project, 'version': version, 'channel': channel, 'manifest_sha256': manifest_sha, 'status': status, **({'note': note} if note else {}),
                              'at': datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')})


def pushed(ledger, project, version, manifest_sha=None):
    """Channels already pushed for this project and version; a different manifest under the same version is a refusal."""
    done = {}
    for entry in ledger['entries']:
        if entry['project'] != project or entry['version'] != version: continue
        if manifest_sha and entry['manifest_sha256'] != manifest_sha and entry['status'] == 'pushed': raise Refusal('version %s was already pushed to %s with different content' % (version, project))
        if entry['status'] == 'pushed' and entry['manifest_sha256'] == manifest_sha: done[entry['channel']] = entry
    return done


def check_butler(path, lock=LOCK):
    lock = json.loads(Path(lock).read_text())
    if not path or not Path(path).is_file(): raise Refusal('butler binary not found (python3 tools/release/fetch_butler.py, then --butler PATH)')
    if sha256(Path(path)) != lock['binary_sha256']: raise Refusal('this butler is not the pinned %s (butler-lock.json); fetch_butler.py --update-lock adopts a new one on purpose' % lock['version'])


def confirmed(output, channel, version):
    """The row butler status prints for the channel: `| windows | #123 | ✓ #456 | 0.1.0-alpha.1+rc.1 |`. The check mark means the build is processed."""
    for line in output.splitlines():
        cells = [c.strip() for c in line.strip().strip('|').split('|')]
        if len(cells) == 4 and cells[0] == channel: return cells[3] == version and cells[2].startswith('\u2713')
    return False


def wait_for_status(run, butler, project, channel, version, sleep=time.sleep, tries=12, delay=10):
    """A fresh build is still processed by itch.io for a while; wait a bounded time (this is not a retry of the push), then give up as UNCONFIRMED."""
    for attempt in range(tries):
        result = run([butler, 'status', '--assume-yes', project])
        if result.returncode == 0 and confirmed(result.stdout, channel, version): return True
        if attempt + 1 < tries: sleep(delay)
    return False


def execute(command):
    return subprocess.run(command, text=True, capture_output=True, env=os.environ.copy())


def main(argv=None, run=execute, root=ROOT, config=CONFIG, ledger_path=LEDGER, gate=GATE, check_binary=True, sleep=time.sleep):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('version'); parser.add_argument('channel')
    parser.add_argument('--mode', choices=('validate', 'dry-run', 'push'), default='validate')
    parser.add_argument('--publish', action='store_true', help=argparse.SUPPRESS)           # the old flag: same as --mode push
    parser.add_argument('--target', choices=('test', 'public'))
    parser.add_argument('--rc-manifest'); parser.add_argument('--butler', default=shutil.which('butler'))
    parser.add_argument('--approve-version'); parser.add_argument('--approve-commit')
    parser.add_argument('--approve-hash-windows'); parser.add_argument('--approve-hash-linux')
    parser.add_argument('--approve-hash-macos-intel'); parser.add_argument('--approve-hash-macos-arm64')
    parser.add_argument('--confirm-public', action='store_true'); parser.add_argument('--allow-stale', action='store_true')
    parser.add_argument('--waive-rehearsal', metavar='REASON', help='public pushes only: the owner waives the rehearsal on the test target; the reason is printed and written into the ledger')
    parser.add_argument('--only', choices=ORDER); parser.add_argument('--hidden', action='store_true')
    args = parser.parse_args(argv)
    mode = 'push' if args.publish else args.mode
    projects = load_config(config)
    public = args.target == 'public'
    release, problems = inspect(args.version, args.channel, public=public, root=root)
    manifest = None
    if args.rc_manifest:
        manifest, more = check_manifest(release, args.rc_manifest, root); problems += more
    for line in problems: print('PROBLEM', line)
    if problems: raise Refusal('validation failed (%d problems); nothing was pushed' % len(problems))
    channels = tuple(c for c in ORDER if KEYS[c] in release['platforms'])                  # the channels this release holds, in push order
    folders = {c: bundle_folder(root / 'dist' / args.channel / release['version'] / rc_manifest.DIRECTORY[KEYS[c]]) for c in channels}
    print('VALIDATE: %s %s, commit %s, all %d bundles complete, packages match the release manifest' % (release.get('version_full') or release['version'], args.channel, release['commit'][:12], len(channels)))
    if mode == 'validate':
        print('Nothing was pushed; no network and no butler used.'); return 0
    project = (projects[args.target] if args.target else None) or 'example/project'       # a dry run contacts nobody; the name is only printed
    if mode == 'push' and not args.target: raise Refusal('--target test|public is required for a push')
    if mode == 'push' and not projects[args.target]: raise Refusal('target %s has no project in itch-targets.json (BLOCKED: the owner creates the page and enters it)' % args.target)
    if check_binary: check_butler(args.butler)
    version = release.get('version_full', release['version'])
    if mode == 'dry-run':
        for channel in channels:
            result = run([args.butler, 'push', '--dry-run', '--assume-yes', str(folders[channel]), '%s:%s' % (project, channel), '--userversion', version])
            found = re.search(r'Would push .*? \((\d+) files', result.stdout + result.stderr)
            if result.returncode != 0 or not found: raise Refusal('butler dry run failed for %s' % channel)
            print('DRY RUN %s: butler would push %s files from %s' % (channel, found[1], folders[channel].relative_to(root)))
            expected = len([p for p in folders[channel].rglob('*') if p.is_file()])
            if int(found[1]) != expected: raise Refusal('butler would push %s files but the folder holds %d (ignore rules?)' % (found[1], expected))
        print('Nothing was pushed.'); return 0
    # ---- real push: every gate before the first byte leaves the machine
    given = {'windows': args.approve_hash_windows, 'linux': args.approve_hash_linux, 'macos-intel': args.approve_hash_macos_intel, 'macos-arm64': args.approve_hash_macos_arm64}
    asked = {'version': args.approve_version, 'commit': args.approve_commit, **{c: given[c] for c in channels}}
    if None in asked.values(): raise Refusal('a push needs --approve-version, --approve-commit and one --approve-hash-<channel> for every channel of the release (%s)' % ', '.join(channels))
    if {c for c, h in given.items() if h} - set(channels): raise Refusal('a hash was approved for a channel this release does not hold')
    if asked['version'] != version: raise Refusal('approved version %r is not the manifest version %r' % (asked['version'], version))
    if len(asked['commit']) < 12 or not release['commit'].startswith(asked['commit']): raise Refusal('approved commit does not match the build commit %s' % release['commit'][:12])
    for channel in channels:
        if asked[channel] != release['platforms'][KEYS[channel]]['sha256']: raise Refusal('approved %s hash does not match the package hash' % channel)
    if not manifest: raise Refusal('a push needs --rc-manifest (the recorded manifest of the tested files)')
    if manifest['status'] != 'frozen' and not (args.target == 'test' and args.allow_stale): raise Refusal('the RC manifest is %s, not frozen' % manifest['status'])
    manifest_sha = sha256(Path(args.rc_manifest))
    ledger = load_ledger(ledger_path)
    if public:
        if not args.confirm_public: raise Refusal('a public push needs --confirm-public')
        if not gate_allows_public(gate): raise Refusal('the release gate does not record a GO with a named developer approval')
        if args.waive_rehearsal:
            if not args.waive_rehearsal.strip(): raise Refusal('--waive-rehearsal needs a reason')
            print('REHEARSAL WAIVED by the owner: %s' % args.waive_rehearsal)
        else:
            rehearsal = pushed(ledger, projects['test'] or '', version, manifest_sha) if projects['test'] else {}
            if set(rehearsal) != set(channels): raise Refusal('no finished rehearsal of this exact content on the test target (every channel of the release) in the ledger')
    done = pushed(ledger, project, version, manifest_sha)
    if args.only and args.only not in channels: raise Refusal('--only %s: this release does not hold that channel' % args.only)
    todo = [c for c in channels if c not in done and (not args.only or c == args.only)]
    if args.only and any(c not in done for c in channels[:channels.index(args.only)]): raise Refusal('--only %s needs every channel before it already pushed with this content (a retry, not a new release)' % args.only)
    for channel in done: print('SKIP %s: already pushed with this content' % channel)
    for channel in todo:
        command = [args.butler, 'push', '--assume-yes', str(folders[channel]), '%s:%s' % (project, channel), '--userversion', version] + (['--hidden'] if args.hidden else [])
        print('PUSH %s -> %s:%s (%s)' % (channel, project, channel, version), flush=True)
        result = run(command)
        for line in (result.stdout + result.stderr).strip().splitlines()[-3:]: print('  butler:', line)       # progress and the final summary line; never credentials
        if result.returncode != 0:
            record(ledger, project, version, channel, manifest_sha, 'failed'); save_ledger(ledger_path, ledger)
            print('INCOMPLETE: the %s push failed (exit %s); the release is not complete, the other channel was not touched. Diagnose, then run the same command again.' % (channel, result.returncode), file=sys.stderr)
            return 2
        record(ledger, project, version, channel, manifest_sha, 'pushed', note=('rehearsal waived: ' + args.waive_rehearsal) if public and args.waive_rehearsal else None); save_ledger(ledger_path, ledger)
        if not wait_for_status(run, args.butler, project, channel, version, sleep):
            print('UNCONFIRMED: butler status does not show %s at %s as a processed build; check it by hand (butler status %s) before going on.' % (channel, version, project), file=sys.stderr)
            return 2
        print('CONFIRMED %s: butler status shows the processed build at %s' % (channel, version))
    final = pushed(load_ledger(ledger_path), project, version, manifest_sha)
    complete = set(final) == set(channels)
    print('RELEASE %s: %s' % ('COMPLETE' if complete else 'INCOMPLETE', ', '.join(sorted(final)) or 'no channel'))
    return 0 if complete else 2


if __name__ == '__main__':
    try: sys.exit(main())
    except (Refusal, KeyError, OSError, json.JSONDecodeError) as error:
        print('REFUSED: ' + str(error), file=sys.stderr); sys.exit(1)
