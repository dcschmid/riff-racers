"""Read the one Lua data table and derive Bob settings and source provenance."""
import hashlib
import json
import os
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANNELS = ('dev', 'beta', 'stable')
PLATFORMS = {'linux': 'x86_64-linux', 'windows': 'x86_64-win32', 'html5': 'wasm-web'}
SEMVER = r'(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)(?:-[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?(?:\+[0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*)?'


def read_version(root=ROOT):
    text = re.sub(r'--[^\n]*', '', (root / 'game/core/version.lua').read_text())
    pattern = (r'\s*return\s*\{\s*GAME_VERSION\s*=\s*"(' + SEMVER + r')"\s*,\s*'
               r'SAVE_VERSION\s*=\s*([1-9][0-9]*)\s*,\s*'
               r'BUILD_CHANNEL\s*=\s*"(dev|beta|stable)"\s*,?\s*\}\s*')
    match = re.fullmatch(pattern, text)
    if not match:
        raise ValueError('game/core/version.lua must be a literal GAME_VERSION/SAVE_VERSION/BUILD_CHANNEL table (SemVer major.minor.patch)')
    pre = match[1].split('+', 1)[0].split('-', 1)
    if len(pre) == 2 and any(n.isdigit() and len(n) > 1 and n.startswith('0') for n in pre[1].split('.')):
        raise ValueError('Numeric SemVer prerelease components cannot have leading zeroes')
    return dict(GAME_VERSION=match[1], SAVE_VERSION=int(match[2]), BUILD_CHANNEL=match[3])


def validate_request(version, channel, root=ROOT):
    source = read_version(root)
    if version != source['GAME_VERSION']:
        raise ValueError('Requested version differs from game/core/version.lua; edit the version source first')
    if channel not in CHANNELS:
        raise ValueError('Channel must be dev, beta or stable')
    return source


def git(*args, root=ROOT):
    return subprocess.check_output(['git', '-C', str(root), *args], stderr=subprocess.DEVNULL).decode().strip()


def identity(root=ROOT):
    try:
        commit = git('rev-parse', 'HEAD', root=root)
        dirty = bool(git('status', '--porcelain', '--untracked-files=normal', root=root))
        paths = set(git('ls-files', '-co', '--exclude-standard', '-z', root=root).split('\0'))
        epoch = int(git('show', '-s', '--format=%ct', 'HEAD', root=root))
    except subprocess.CalledProcessError:
        commit, dirty, epoch = 'unknown', True, 315532800
        paths = {p.relative_to(root).as_posix() for name in ('game', 'assets', 'tools', 'scripts', 'input', 'launcher') for p in (root / name).rglob('*') if p.is_file() and 'target' not in p.parts}
        paths.update(('game.project', '.defignore'))
    digest = hashlib.sha256()
    for relative in sorted(paths):
        if not relative or not (relative in ('game.project', '.defignore') or relative.startswith(('game/', 'assets/', 'tools/', 'scripts/', 'input/', 'launcher/'))):
            continue
        path = root / relative
        if not path.is_file() or '__pycache__' in path.parts or 'target' in path.parts:
            continue
        digest.update(relative.encode() + b'\0')
        digest.update(hashlib.sha256(path.read_bytes()).digest())
    epoch = int(os.environ.get('SOURCE_DATE_EPOCH', epoch))
    if epoch < 0:
        raise ValueError('SOURCE_DATE_EPOCH must be nonnegative')
    return dict(commit=commit, dirty=dirty, source_fingerprint=digest.hexdigest(), source_date_epoch=epoch)


def public_itch_target():
    """account/slug of the public itch.io project (tools/release/itch-targets.json); the game derives the update query and the product page from it."""
    target = json.loads((ROOT / 'tools/release/itch-targets.json').read_text())['targets']['public']['project']
    if not re.fullmatch(r'[a-z0-9_-]+/[a-z0-9_-]+', target or ''): raise ValueError('itch-targets.json: the public target is not account/slug')
    return target


def settings(path, channel=None, platform='linux', provenance=None, distribution=None):
    version = read_version()
    channel = channel or version['BUILD_CHANNEL']
    validate_request(version['GAME_VERSION'], channel)
    provenance = provenance or identity()
    distribution = distribution or provenance.get('distribution', 'web' if platform == 'html5' else 'standalone')
    if distribution not in ('standalone', 'steam', 'itch', 'web'): raise ValueError('Invalid distribution')
    if platform == 'html5': distribution = 'web'
    build_id = '-'.join((version['GAME_VERSION'], channel, provenance['commit'][:7], provenance['source_fingerprint'][:12]))
    rc = str(provenance.get('rc') or '')
    # A7-03: desktop release builds write a log (log.txt beside the executable on Windows, overwritten at every start) so that a bug report can carry it; nothing is sent anywhere
    log = ['write_log_file = 2'] if channel != 'dev' and platform != 'html5' else []
    lines = ['[project]', 'version = ' + version['GAME_VERSION'], *log, '', '[release]', 'channel = ' + channel, *(['rc = ' + rc] if rc else []),
             'architecture = ' + {'html5': 'wasm32', 'macos-arm64': 'arm64'}.get(platform, 'x86_64'),
             'commit = ' + provenance['commit'], 'dirty = ' + str(int(provenance['dirty'])), 'build_id = ' + build_id,
             'source_fingerprint = ' + provenance['source_fingerprint'], 'distribution = ' + distribution]
    # ALPHA-14: the itch.io desktop build asks api.itch.io/wharf/latest for a newer version; the account/slug is the public project of tools/release/itch-targets.json (one source)
    if distribution == 'itch' and channel != 'dev' and platform != 'html5':
        lines[lines.index('[release]') + 1:lines.index('[release]') + 1] = ['update_target = ' + public_itch_target()]
    if channel != 'dev':
        lines += ['', '[racing]', 'boot_mode = shell', 'test_music = 0', 'audio_debug = 0', 'unlock_all = 0',
                  '', '[physics]', 'debug = 0', '', '[profiler]', 'enabled = 0']
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('\n'.join(lines) + '\n')
    return build_id


def dump(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')
