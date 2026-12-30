"""Deterministic ZIP serialization, checksums and the future updater contract."""
import datetime
import json
import os
import zipfile
from release.runtime import sha256
from release.versioning import ROOT, dump

NAME = 'RiffchargedRacing'      # folder in the ZIP, ZIP name and Windows program since 0.3.0 (the game is called Riffcharged Racing)
# The two published alphas carry the old name; the upload and download checks still read them. `linux` is Bob's file name, made from the project title.
PROGRAMS = {NAME: dict(linux='RIFFCHARGEDRACING.x86_64', windows=NAME + '.exe', start='riffcharged-racing'),
            'RiffRacers': dict(linux='RIFFRACERS.x86_64', windows='RiffRacers.exe', start='riff-racers')}
EDITION = 'alpha'   # E-3: the public wordmark is "Alpha" (was "Demo"); the launcher/updater contract still reads the old "RiffRacers-Demo-v" prefix (launcher/src/manifest.rs) and is not part of the alpha ZIPs (E-4)
LABELS = {'linux': 'Linux-x86_64', 'windows': 'Windows-x86_64', 'html5': 'HTML5', 'macos-intel': 'macOS-Intel', 'macos-arm64': 'macOS-AppleSilicon'}
KEYS = {'linux': 'linux-x86_64', 'windows': 'windows-x86_64', 'html5': 'html5', 'macos-intel': 'macos-x86_64', 'macos-arm64': 'macos-arm64'}
MAC = ('macos-intel', 'macos-arm64')       # S5U-11: bundles built by Bob on Linux and staged by stage_macos.py; they are not part of build.py's PLATFORMS


def bundle_folder(directory):
    """The game folder of a built platform: the old name only where a build from before the rename lies there."""
    return next((directory / name for name in PROGRAMS if (directory / name).is_dir()), directory / NAME)


def filename(version, channel, platform):
    suffix = '' if channel == 'stable' else '-' + channel
    return NAME + '-' + EDITION.capitalize() + '-v' + version + suffix + '-' + LABELS[platform] + '.zip'


def package(bundle, destination, epoch, platform):
    if platform != 'html5': inventory(bundle, platform)
    destination.parent.mkdir(parents=True, exist_ok=True)
    # ZIP dates cannot represent dates before 1980 or after 2107; UTC only.
    stamp = datetime.datetime.fromtimestamp(max(315532800, min(epoch, 4354819198)), datetime.timezone.utc)
    date = (stamp.year, stamp.month, stamp.day, stamp.hour, stamp.minute, stamp.second // 2 * 2)
    partial = destination.with_suffix('.zip.partial')
    try:
        with zipfile.ZipFile(partial, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
            for path in sorted(bundle.rglob('*')):
                if path.is_symlink(): raise ValueError('Bundle symlinks must be resolved before packaging: ' + str(path))
                if not path.is_file(): continue
                relative = path.relative_to(bundle).as_posix()
                name = relative if platform == 'html5' else NAME + '/' + relative
                info = zipfile.ZipInfo(name, date)
                info.create_system = 3
                mode = 0o755 if (platform == 'linux' or platform in MAC) and (path.stat().st_mode & 0o111) else 0o644
                info.external_attr = (0o100000 | mode) << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                archive.writestr(info, path.read_bytes(), compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
        with zipfile.ZipFile(partial) as archive:
            if archive.testzip() is not None: raise ValueError('ZIP integrity check failed')
        os.replace(partial, destination)
    finally: partial.unlink(missing_ok=True)
    result = dict(filename=destination.name, sha256=sha256(destination), size=destination.stat().st_size)
    if platform != 'html5':
        files = [p for p in bundle.rglob('*') if p.is_file()]
        result.update(unpacked_size=sum(p.stat().st_size for p in files), file_count=len(files),
                      inventory_sha256=sha256(bundle / 'package-files.json'))
    return result


def inventory(bundle, platform):
    entries = []
    for path in sorted(bundle.rglob('*')):
        if path.is_symlink(): raise ValueError('Inventory cannot contain symlinks')
        if path.is_file() and path != bundle / 'package-files.json':
            entries.append(dict(path=path.relative_to(bundle).as_posix(), size=path.stat().st_size,
                                sha256=sha256(path), executable=bool((platform == 'linux' or platform in MAC) and path.stat().st_mode & 0o111)))
    dump(bundle / 'package-files.json', dict(schema_version=1, files=entries))


def manifests(output, metadata, artifacts, standalone=None):
    pin = json.loads((ROOT / 'tools/defold-version.json').read_text())
    if metadata.get('rc'): metadata = dict(metadata, version_full=metadata['version'] + '+rc.' + str(metadata['rc']))
    release = dict(schema_version=1, game='Riff Racers', edition=EDITION, mandatory=False, notes=[],
                   engine=dict(name='Defold', version=pin['version'], sha1=pin['sha1']),
                    platforms={KEYS[k]: v for k, v in sorted(artifacts.items())}, **metadata)
    if standalone: release['standalone_packages'] = {KEYS[k]: v for k, v in sorted(standalone.items())}
    dump(output / 'manifests/release.json', release)
    sums = output / 'checksums/SHA256SUMS.txt';sums.parent.mkdir(exist_ok=True)
    sums.write_text(''.join(v['sha256'] + '  packages/' + v['filename'] + '\n' for k, v in sorted(artifacts.items())) +
                   ''.join(v['sha256'] + '  packages/' + v['filename'] + '\n' for k, v in sorted((standalone or {}).items())))
    return release


def size_report(output, bundles, artifacts):
    report = {}
    extensions = {'audio': {'.ogg', '.wav'}, 'textures': {'.png', '.jpg', '.jpeg', '.texturec'},
                  'models': {'.glb', '.gltf', '.modelc', '.meshc'}}
    source = {}
    for group, suffixes in extensions.items():
        source[group] = sum(p.stat().st_size for p in (ROOT / 'assets').rglob('*') if p.is_file() and 'source' not in p.parts and p.suffix.lower() in suffixes)
    source['music'] = sum(p.stat().st_size for p in (ROOT / 'assets/audio/processed/music').rglob('*') if p.is_file() and p.suffix.lower() in extensions['audio'])
    for platform, bundle in bundles.items():
        files = [p for p in bundle.rglob('*') if p.is_file()]
        report[platform] = dict(package_bytes=artifacts[platform]['size'], unpacked_bytes=sum(p.stat().st_size for p in files),
                                largest_files=[dict(path=p.relative_to(bundle).as_posix(), bytes=p.stat().st_size) for p in sorted(files, key=lambda p:p.stat().st_size, reverse=True)[:12]])
    dump(output / 'reports/sizes.json', dict(source_asset_bytes=source, bundles=report,
         note='Source sizes are visibility estimates; compiled/compressed resource sizes are in each Bob report.'))
