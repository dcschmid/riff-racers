"""Verified runtime redistribution, with notices and corresponding library sources."""
import hashlib
import json
import shutil
import subprocess
import urllib.request
import zipfile
from pathlib import Path
from release.versioning import ROOT

LOCK = ROOT / 'tools/release/runtime-lock.json'


def sha256(path):
    digest = hashlib.sha256()
    with path.open('rb') as data:
        for chunk in iter(lambda: data.read(1024 * 1024), b''): digest.update(chunk)
    return digest.hexdigest()


def fetch(item, cache):
    cache.mkdir(parents=True, exist_ok=True)
    filename = item['url'].rsplit('/', 1)[1]
    path = cache / filename
    if path.exists() and sha256(path) == item['sha256']:
        return path
    if not item['url'].startswith('https://'):
        raise ValueError('Runtime downloads require HTTPS: ' + filename)
    partial = path.with_suffix(path.suffix + '.download')
    try:
        request = urllib.request.Request(item['url'], headers={'User-Agent': 'RiffRacers-Release/1.0'})
        with urllib.request.urlopen(request, timeout=60) as response, partial.open('wb') as output:
            shutil.copyfileobj(response, output)
        if sha256(partial) != item['sha256']:
            raise ValueError('Runtime SHA-256 mismatch: ' + filename)
        partial.replace(path)
    finally:
        partial.unlink(missing_ok=True)
    return path


def install_linux(bundle, cache):
    lock = json.loads(LOCK.read_text())
    libraries, notices, sources = bundle / 'lib', bundle / 'third_party/notices', bundle / 'third_party/sources'
    for path in (libraries, notices, sources): path.mkdir(parents=True, exist_ok=True)
    for item in lock['linux']:
        archive = fetch(item, cache)
        extracted = cache / ('unpacked-' + item['name'])
        if extracted.exists(): shutil.rmtree(extracted)
        subprocess.run(['dpkg-deb', '-x', str(archive), str(extracted)], check=True)
        for path in extracted.glob('usr/lib/x86_64-linux-gnu/*.so*'):
            # Dereference links: ZIP extraction need not understand symlinks.
            shutil.copy2(path, libraries / path.name, follow_symlinks=True)
        copyright_file = extracted / 'usr/share/doc' / item['name'] / 'copyright'
        if not copyright_file.is_file(): raise ValueError('Missing runtime copyright: ' + item['name'])
        shutil.copy2(copyright_file, notices / (item['name'] + '.txt'))
        if item['name'] == 'libopenal-data':
            shutil.copytree(extracted / 'usr/share/openal', bundle / 'share/openal', dirs_exist_ok=True)
    for item in lock['linux_sources']:
        shutil.copy2(fetch(item, cache), sources / item['url'].rsplit('/', 1)[1])
    shutil.copy2(LOCK, bundle / 'third_party/runtime-lock.json')
    (bundle / 'third_party/README.txt').write_text(
        'Unmodified Ubuntu 22.04 libraries. Notices and complete corresponding source archives are included.\n'
        'You may replace the shared libraries in lib/ with compatible rebuilt versions.\n'
        'Use the included .dsc and Debian patch archives to reproduce the distribution sources.\n'
        'System glibc, X11, audio services and graphics drivers remain provided by the operating system.\n')


def install_windows(bundle, cache):
    item = json.loads(LOCK.read_text())['windows']
    with zipfile.ZipFile(fetch(item, cache)) as archive:
        (bundle / 'vulkan-1.dll').write_bytes(archive.read(item['dll']))
        notices = bundle / 'third_party';notices.mkdir(exist_ok=True)
        (notices / 'VulkanRT-License.txt').write_bytes(archive.read(item['license']))
        (notices / 'vulkan-runtime.json').write_text(json.dumps(item, indent=2) + '\n')


MAC_README = ('Open "RIFFCHARGED RACING.app". This download is for %s; %s\n'
              'This build is not signed or notarized by Apple and has not been tested on a real Mac yet (macOS 12 or newer is required by the program file).\n'
              'If macOS refuses to open it: macOS 15 and newer - try to open it once, then open System Settings > Privacy & Security and use "Open Anyway" for RIFFCHARGED RACING;\n'
              'older macOS - Control-click (right-click) the app and choose Open. Only do this for a download you got from the official Riffcharged Racing page.\n')


def common_files(bundle, metadata, platform, architecture=None):
    notices = bundle / 'licenses';notices.mkdir(exist_ok=True)
    for name, folder in (('assets', 'assets/licenses'), ('audio', 'assets/audio/licenses')):
        source = ROOT / folder
        if source.is_dir(): shutil.copytree(source, notices / name, dirs_exist_ok=True)
    shutil.copy2(ROOT / 'tools/release/Defold-LICENSE.txt', notices / 'Defold-LICENSE.txt')
    shutil.copy2(ROOT / 'THIRD_PARTY_NOTICES.txt', bundle / 'THIRD_PARTY_NOTICES.txt')
    shutil.copy2(ROOT / 'LICENSE.txt', bundle / 'LICENSE.txt')
    shutil.copy2(ROOT / 'FEEDBACK.txt', bundle / 'FEEDBACK.txt')
    text = '\n'.join((
        'Riffcharged Racing Alpha', 'GAME_VERSION=' + metadata['version'], 'RC=' + str(metadata.get('rc') or ''), 'SAVE_VERSION=' + str(metadata['save_version']),
        'BUILD_CHANNEL=' + metadata['channel'], 'PLATFORM=' + platform,
        'DISTRIBUTION=' + ('web' if platform == 'html5' else metadata.get('distribution', 'standalone')),
        'ARCHITECTURE=' + ('wasm32' if platform == 'html5' else architecture or 'x86_64'),
        'BUILD_ID=' + metadata['build_id'], 'COMMIT=' + metadata['commit'],
        'DIRTY=' + str(metadata['dirty']).lower(), 'SOURCE_FINGERPRINT=' + metadata['source_fingerprint']))
    (bundle / 'build-info.txt').write_text(text + '\n')
    if platform == 'linux':
        # S5U-04: a PNG icon and an optional per-user menu entry; nothing is installed unless the player runs install-desktop-entry
        shutil.copy2(ROOT / 'assets/branding/icon/png/riffcharged_icon_512.png', bundle / 'riffcharged-racing.png')
        shutil.copy2(ROOT / 'tools/linux/riffcharged-racing.desktop.in', bundle / 'riffcharged-racing.desktop.in')
        shutil.copy2(ROOT / 'tools/linux/install-desktop-entry', bundle / 'install-desktop-entry')
        (bundle / 'install-desktop-entry').chmod(0o755)
    (bundle / 'README.txt').write_text(
        'Riffcharged Racing Alpha v' + metadata['version'] + ('+rc.' + str(metadata['rc']) if metadata.get('rc') else '') + ' (early test build)\n' +
        {'linux': 'Launch ./riffcharged-racing from this folder. Ubuntu 22.04+ x86_64 and graphics drivers required.\nOptional: ./install-desktop-entry adds a menu entry with the game icon for your user only (./install-desktop-entry --remove undoes it).\n',
         'windows': 'Launch RiffchargedRacing.exe. This Windows build has not been tested on real Windows hardware yet.\n',
         'macos-intel': MAC_README % ('Intel Macs (x86_64)', 'Apple Silicon Macs: please use the Apple Silicon download instead.'),
         'macos-arm64': MAC_README % ('Apple Silicon Macs (arm64)', 'Intel Macs: please use the Intel download instead.'),
         'html5': 'Serve this folder over HTTP(S); open index.html. Click or press a key to enable audio.\n'}[platform] +
        'Player saves/settings are outside the application files; never delete them when replacing this folder.\n'
        'See FEEDBACK.txt to report problems and LICENSE.txt for the terms of use, build-info.txt for bug report information and licenses/ for asset attribution.\n')
