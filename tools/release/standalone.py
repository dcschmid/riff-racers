"""Add launcher-inclusive portable packages without changing game ZIP names."""
import json
import shutil
import subprocess
from pathlib import Path
from release import packaging
from release.versioning import ROOT, dump


def build_launchers(platforms, config, offline):
    targets = [p for p in platforms if p != 'html5']
    for platform in targets:
        command = [str(ROOT / 'scripts/build-launcher.sh'), platform]
        if offline: command += ['--offline']
        elif config: command += ['--config', str(Path(config).resolve())]
        else: raise ValueError('Choose --offline-launcher or --launcher-config explicitly')
        subprocess.run(command, check=True)


def package(output, bundle, artifact, metadata, platform):
    receipt = dict(version=metadata['version'], save_version=metadata['save_version'], channel=metadata['channel'], artifact=artifact)
    root = output / ('standalone-' + platform) / 'RiffRacers'
    if root.exists(): shutil.rmtree(root)
    game = root / 'app/versions' / artifact['sha256']
    shutil.copytree(bundle, game)
    launcher = 'RiffRacersLauncher' + ('.exe' if platform == 'windows' else '')
    source = ROOT / 'build/launcher' / platform
    info = json.loads((source / 'build.json').read_text())
    if info['local_test']: raise ValueError('Local-test launcher cannot enter a release')
    shutil.copy2(source / launcher, root / launcher)
    shutil.copytree(source / 'licenses', root / 'launcher-licenses')
    dump(root / 'launcher-data/install.json', dict(schema_version=1, current=receipt, previous=None, pending=False, save_watermark=metadata['save_version']))
    (root / 'README.txt').write_text('Launch ' + launcher + '. Updates never replace player saves.\n')
    name = packaging.filename(metadata['version'], metadata['channel'], platform).replace('-' + packaging.LABELS[platform], '-Standalone-' + packaging.LABELS[platform])
    # Portable ZIP is an initial distribution, never an updater input.
    result = packaging.package(root, output / 'packages' / name, metadata['source_date_epoch'], platform)
    result.update(distribution='standalone', launcher_version=info['version'], offline_launcher=info['offline'])
    return result
