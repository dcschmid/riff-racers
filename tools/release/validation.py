"""Small fail-fast release checks; canonical asset validation remains tools/validate."""
import configparser
import json
import re
import shutil
import subprocess
from release.versioning import ROOT, validate_request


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


def inspect_bundle(bundle, platform):
    required = ['game.projectc', 'game.arci', 'game.arcd', 'game.dmanifest'] if platform != 'html5' else ['index.html']
    for name in required:
        if not (bundle / name).is_file(): raise ValueError('Bundle file missing: ' + str(bundle / name))
    if platform == 'linux':
        engines = list(bundle.glob('*.x86_64'))
        if len(engines) != 2 or not (bundle / 'riff-racers').stat().st_mode & 0o111:
            raise ValueError('Linux requires executable launcher and combined/OpenGL engines')
        for engine in engines:
            if engine.read_bytes()[:4] != b'\x7fELF' or not engine.stat().st_mode & 0o111:
                raise ValueError('Invalid Linux executable: ' + engine.name)
        for name in ('libopenal.so.1', 'libGLU.so.1', 'libOpenGL.so.0', 'libsndio.so.7', 'libbsd.so.0', 'libmd.so.0'):
            if not (bundle / 'lib' / name).is_file(): raise ValueError('Missing Linux runtime library: ' + name)
    elif platform == 'windows':
        for name in ('RiffRacers.exe', 'vulkan-1.dll'):
            if (bundle / name).read_bytes()[:2] != b'MZ': raise ValueError('Invalid Windows PE file: ' + name)
        imports = subprocess.check_output(['objdump', '-p', str(bundle / 'RiffRacers.exe')], text=True)
        if 'vulkan-1.dll' not in imports: raise ValueError('Windows combined Vulkan engine expected')
    else:
        wasm = list(bundle.glob('*.wasm'))
        if not wasm or any(p.read_bytes()[:4] != b'\0asm' for p in wasm): raise ValueError('HTML5 WASM executable missing/invalid')
        if not list(bundle.glob('*.js')) or not list(bundle.glob('archive/*')): raise ValueError('HTML5 loader/archive missing')
    print('Bundle integrity PASS: ' + platform, flush=True)
