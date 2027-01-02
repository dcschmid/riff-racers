"""Small fail-fast release checks; canonical asset validation remains tools/validate."""
import configparser
import hashlib
import json
import re
import shutil
import subprocess
import time
from pathlib import Path
from release.versioning import ROOT, validate_request

STAMP = ROOT / 'build/validation-stamp.json'
STAMP_LOG = ROOT / 'build/validation-stamp.log'


def tree_key():
    """sha256 over the path and content of every tracked or untracked, not ignored file: what `tools/validate` can see, tests and docs included."""
    listing = subprocess.run(['git', 'ls-files', '-co', '--exclude-standard', '-z'], cwd=ROOT, capture_output=True, text=True, check=True).stdout
    digest = hashlib.sha256()
    for relative in sorted(p for p in listing.split('\0') if p):
        path = ROOT / relative
        if not path.is_file(): continue
        digest.update(relative.encode() + b'\0' + hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def full_gate(log, force=False, echo=False):
    """Runs the full `tools/validate` gate into the open file `log` (and to the terminal when `echo`), unless this exact tree already
    passed it (build/validation-stamp.json).

    A release always uses the full gate (never --quick). Linux and Windows packages of one tree are built by separate invocations of the
    builder; the second one reuses the first one's PASS instead of repeating the same checks. Any change to any file of the tree changes
    the key, so a stamp can never vouch for different content. Returns True when the gate ran, False when a stamp was reused.
    """
    key = tree_key()
    if not force and STAMP.is_file() and STAMP_LOG.is_file():
        try: stamp = json.loads(STAMP.read_text())
        except ValueError: stamp = {}
        if stamp.get('key') == key:
            header = 'VALIDATION REUSED: this exact tree (%s) passed the full gate at %s in %d s; the log of that run follows.\n\n' % (key[:12], stamp.get('finished_at'), stamp.get('seconds', 0))
            log.write(header + STAMP_LOG.read_text())
            log.flush()
            print(header.strip(), flush=True)
            return False
    started = time.monotonic()
    process = subprocess.Popen([str(ROOT / 'tools/validate')], cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for line in process.stdout:
        log.write(line)
        if echo: print(line, end='', flush=True)
    if process.wait() != 0: raise subprocess.CalledProcessError(process.returncode, 'tools/validate')
    seconds = int(time.monotonic() - started)
    log.flush()
    STAMP.parent.mkdir(parents=True, exist_ok=True)
    STAMP_LOG.write_text(Path(log.name).read_text())
    STAMP.write_text(json.dumps(dict(key=key, seconds=seconds, finished_at=time.strftime('%Y-%m-%dT%H:%M:%S%z')), indent=1) + '\n')
    return True


def preflight(version, channel, platforms):
    source = validate_request(version, channel)
    for command in ('java', 'curl', 'dpkg-deb', 'objdump', 'readelf'):
        if not shutil.which(command): raise ValueError('Missing build dependency: ' + command)
    result = subprocess.run(['java', '-version'], capture_output=True, text=True, check=True)
    match = re.search(r'version "(\d+)', result.stderr + result.stdout)
    if not match or int(match[1]) < 25: raise ValueError('Pinned Defold Bob requires Java 25 or newer')
    project = configparser.ConfigParser(strict=False)
    project.read(ROOT / 'game.project')
    if project.has_option('project', 'version'): raise ValueError('Remove duplicated game.project version; use game/core/version.lua')
    for relative in ('game/app/controller.script', 'game/ui/title/screen.lua', 'game/core/progression/profile.lua',
                     'game/core/progression/migrations.lua', 'tools/release/runtime-lock.json'):
        if not (ROOT / relative).is_file(): raise ValueError('Required release file missing: ' + relative)
    # Check catalog IDs/assets without assuming a fixed number of demo tracks.
    tracks = json.loads((ROOT / 'game/content/tracks.json').read_text())
    if not tracks: raise ValueError('Track catalog is empty')
    profile = (ROOT / 'game/core/progression/profile.lua').read_text()
    if 'game.core.version' not in profile: raise ValueError('Save profile must use the canonical SAVE_VERSION')
    migrations = (ROOT / 'game/core/progression/migrations.lua').read_text()
    for old in range(1, source['SAVE_VERSION']):
        if not re.search(r'\[' + str(old) + r'\]\s*=', migrations):
            raise ValueError('Missing explicit migration from save version ' + str(old))
    print('Preflight PASS: version/schema/channel, required files and Java; targets=' + ','.join(platforms), flush=True)
    return source


def windows_interfaces(imports):
    """`objdump -p` of the program: DirectX 12 (the default since Defold 1.14.2), Vulkan and OpenGL must all be linked."""
    missing = [name for name in ('d3d12.dll', 'vulkan-1.dll', 'opengl32.dll') if name not in imports.lower()]
    if missing: raise ValueError('Windows program lacks a graphics interface: ' + ', '.join(missing).replace('opengl32', 'OPENGL32'))


def inspect_bundle(bundle, platform):
    required = ['game.projectc', 'game.arci', 'game.arcd', 'game.dmanifest'] if platform != 'html5' else ['index.html']
    for name in required:
        if not (bundle / name).is_file(): raise ValueError('Bundle file missing: ' + str(bundle / name))
    if platform == 'linux':
        engines = list(bundle.glob('*.x86_64'))
        if len(engines) != 2 or not (bundle / 'riffcharged-racing').stat().st_mode & 0o111:
            raise ValueError('Linux requires executable launcher and combined/OpenGL engines')
        for engine in engines:
            if engine.read_bytes()[:4] != b'\x7fELF' or not engine.stat().st_mode & 0o111:
                raise ValueError('Invalid Linux executable: ' + engine.name)
        icon, installer, template = bundle / 'riffcharged-racing.png', bundle / 'install-desktop-entry', bundle / 'riffcharged-racing.desktop.in'
        if not (icon.is_file() and installer.is_file() and template.is_file()) or icon.read_bytes()[:8] != b'\x89PNG\r\n\x1a\n' or not installer.stat().st_mode & 0o111:
            raise ValueError('Linux icon, desktop template or installer missing or invalid')
        for name in ('libopenal.so.1', 'libGLU.so.1', 'libOpenGL.so.0', 'libsndio.so.7', 'libbsd.so.0', 'libmd.so.0'):
            if not (bundle / 'lib' / name).is_file(): raise ValueError('Missing Linux runtime library: ' + name)
    elif platform == 'windows':
        for name in ('RiffchargedRacing.exe', 'vulkan-1.dll'):
            if (bundle / name).read_bytes()[:2] != b'MZ': raise ValueError('Invalid Windows PE file: ' + name)
        imports = subprocess.check_output(['objdump', '-p', str(bundle / 'RiffchargedRacing.exe')], text=True)
        windows_interfaces(imports)
    else:
        wasm = list(bundle.glob('*.wasm'))
        if not wasm or any(p.read_bytes()[:4] != b'\0asm' for p in wasm): raise ValueError('HTML5 WASM executable missing/invalid')
        if not list(bundle.glob('*.js')) or not list(bundle.glob('archive/*')): raise ValueError('HTML5 loader/archive missing')
    print('Bundle integrity PASS: ' + platform, flush=True)
