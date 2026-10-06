#!/usr/bin/env python3
"""Optional butler interface. Dry run by default; publishing requires --publish."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from release.runtime import sha256
from release.packaging import KEYS
from release.versioning import ROOT, CHANNELS, validate_request


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version');parser.add_argument('channel', choices=CHANNELS)
    parser.add_argument('--publish', action='store_true')
    args = parser.parse_args();validate_request(args.version, args.channel)
    output = ROOT / 'dist' / args.channel / args.version
    manifest = json.loads((output / 'manifests/release.json').read_text())
    if manifest['version'] != args.version or manifest['channel'] != args.channel:
        raise ValueError('Release manifest does not match request')
    target = os.environ.get('ITCH_TARGET', '')
    if target and not re.fullmatch(r'[A-Za-z0-9_-]+/[A-Za-z0-9_-]+', target):
        raise ValueError('ITCH_TARGET must be owner/project')
    if args.publish and (not target or not shutil.which('butler')):
        raise ValueError('--publish requires ITCH_TARGET=owner/project and butler on PATH')
    commands = []
    reverse = {v:k for k,v in KEYS.items()}
    for key, artifact in sorted(manifest['platforms'].items()):
        if key != 'html5' and artifact.get('distribution') != 'itch':
            raise ValueError('itch publishing requires an explicit --distribution itch build; standalone launchers must not compete with itch updates')
        if Path(artifact['filename']).name != artifact['filename']: raise ValueError('Unsafe package filename')
        package = output / 'packages' / artifact['filename']
        if sha256(package) != artifact['sha256'] or package.stat().st_size != artifact['size']:
            raise ValueError('Package integrity failed: ' + artifact['filename'])
        platform = reverse[key]
        suffix = '' if args.channel == 'stable' else '-' + args.channel
        # Push the checked ZIP itself, so edited unpacked files cannot bypass integrity checks.
        commands.append(['butler', 'push', str(package), (target or '$ITCH_TARGET') + ':' + platform + suffix,
                         '--userversion', args.version])
    for command in commands:
        print(('PUBLISH: ' if args.publish else 'DRY RUN: ') + ' '.join(command), flush=True)
        if args.publish: subprocess.run(command, check=True)
    if not args.publish: print('Nothing uploaded. Set ITCH_TARGET and explicitly add --publish after release approval.')


if __name__ == '__main__':
    try: main()
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as error:
        print('ITCH FAILED: ' + str(error), file=sys.stderr);sys.exit(1)
