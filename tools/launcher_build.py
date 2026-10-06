#!/usr/bin/env python3
"""Portable launcher targets, built on the existing Ubuntu 22.04 baseline."""
import argparse
import fcntl
import json
import os
import shutil
import subprocess
import tomllib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('platform', choices=('linux', 'windows', 'all'), nargs='?', default='all')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--offline', action='store_true');mode.add_argument('--config', type=Path)
    parser.add_argument('--native', action='store_true', help='Development host build; release builds use Ubuntu 22.04 Docker')
    args = parser.parse_args()
    config = dict(offline=True, base_url='', keys={}) if args.offline else json.loads(args.config.read_text())
    from urllib.parse import urlparse
    if not args.offline:
        url = urlparse(config['base_url'])
        if config.get('offline') or url.scheme != 'https' or not url.hostname or url.username or url.password or url.query or url.fragment or not config['keys']: raise ValueError('Production configuration needs HTTPS endpoint and public keys')
        if set(config) != {'offline', 'base_url', 'keys'} or any(not i or len(i) > 64 for i in config['keys']): raise ValueError('Invalid configuration or public key ID')
        for key in config['keys'].values():
            if len(bytes.fromhex(key)) != 32: raise ValueError('Public key must contain 32 bytes')
    launcher = ROOT / 'launcher'
    launcher_version = (launcher / 'LAUNCHER_VERSION').read_text().strip()
    if tomllib.loads((launcher / 'Cargo.toml').read_text())['package']['version'] != launcher_version: raise ValueError('Cargo version must match LAUNCHER_VERSION')
    build = ROOT / 'build/launcher';build.mkdir(parents=True, exist_ok=True)
    build_lock = (build / 'build.lock').open('a');fcntl.flock(build_lock, fcntl.LOCK_EX)
    config_path = build / 'configuration.json';config_path.write_text(json.dumps(config, sort_keys=True))
    env = os.environ.copy();env['RR_LAUNCHER_CONFIG'] = str(config_path)
    # GNU ld honors this for PE timestamps, avoiding a different binary on each link.
    env['SOURCE_DATE_EPOCH'] = '0'
    targets = ('linux', 'windows') if args.platform == 'all' else (args.platform,)
    if not args.native:
        subprocess.run(['docker', 'build', '-t', 'riff-racers-launcher-builder:1.92', '-f', str(launcher / 'Dockerfile'), str(launcher)], check=True)
    for platform in targets:
        target = 'x86_64-unknown-linux-gnu' if platform == 'linux' else 'x86_64-pc-windows-gnu'
        command = ['cargo', 'build', '--locked', '--release', '--manifest-path', 'launcher/Cargo.toml', '--target', target]
        if args.native:
            env['CARGO_TARGET_DIR'] = str(build / 'native-target')
            subprocess.run(command, cwd=ROOT, env=env, check=True)
            cargo_root = build / 'native-target'
        else:
            subprocess.run(['docker', 'run', '--rm', '--user', str(os.getuid()) + ':' + str(os.getgid()), '-e', 'SOURCE_DATE_EPOCH=0', '-e', 'CARGO_HOME=/work/.cache/launcher-cargo', '-e', 'CARGO_TARGET_DIR=/work/build/launcher/target', '-e', 'RR_LAUNCHER_CONFIG=/work/build/launcher/configuration.json', '-e', 'CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER=x86_64-w64-mingw32-gcc', '-v', str(ROOT) + ':/work', 'riff-racers-launcher-builder:1.92', *command], check=True)
            cargo_root = build / 'target'
        suffix = '.exe' if platform == 'windows' else ''
        output = build / platform;output.mkdir(exist_ok=True)
        binary = output / ('RiffRacersLauncher' + suffix)
        temporary_binary = binary.with_suffix(suffix + '.build-tmp')
        shutil.copy2(cargo_root / target / 'release' / ('riff-racers-launcher' + suffix), temporary_binary)
        os.replace(temporary_binary, binary)
        licenses = output / 'licenses'
        if licenses.exists(): shutil.rmtree(licenses)
        licenses.mkdir()
        shutil.copy2(launcher / 'LICENSE', licenses / 'Launcher-NOTICE.txt')
        shutil.copy2(launcher / 'THIRD-PARTY.md', licenses / 'THIRD-PARTY.md')
        # Include registry licenses for exactly the locked dependencies; no private config enters packages.
        registry = ROOT / '.cache/launcher-cargo/registry/src' if not args.native else Path.home() / '.cargo/registry/src'
        for package in tomllib.loads((launcher / 'Cargo.lock').read_text())['package']:
            for folder in registry.glob('*/' + package['name'] + '-' + package['version']):
                for source in folder.rglob('*'):
                    relative = source.relative_to(folder)
                    if source.is_file() and (source.name.upper().startswith(('LICENSE', 'COPYING', 'NOTICE')) or 'LICENSES' in (p.upper() for p in relative.parts)):
                        dest = licenses / (package['name'] + '-' + package['version']) / relative
                        dest.parent.mkdir(parents=True, exist_ok=True);shutil.copy2(source, dest)
        (output / 'build.json').write_text(json.dumps(dict(version=launcher_version, platform=platform, local_test=False, offline=config['offline'], bytes=binary.stat().st_size, baseline='host development' if args.native else 'Ubuntu 22.04'), indent=2) + '\n')
        print(str(binary.relative_to(ROOT)) + ': ' + str(binary.stat().st_size) + ' bytes')


if __name__ == '__main__': main()
