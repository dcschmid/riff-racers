#!/usr/bin/env python3
"""The same noninteractive release entry point for local Linux and future CI."""
import argparse
import fcntl
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from defold_build import build
from release import packaging, runtime, validation, versioning, standalone
from release.versioning import ROOT, CHANNELS, PLATFORMS, dump


def clean(path, parent):
    generated_roots = (ROOT / 'build', ROOT / 'dist')
    if (not any(parent.resolve().is_relative_to(p) for p in generated_roots)
            or path.parent.resolve() != parent.resolve() or path.is_symlink()):
        raise ValueError('Refusing unsafe generated directory cleanup: ' + str(path))
    if path.exists(): shutil.rmtree(path)
    path.mkdir(parents=True)


def run_platform(platform, output, work, metadata, cache):
    print('Building ' + platform + ' (' + metadata['channel'] + ')', flush=True)
    staging = output / ('.bob-' + platform)
    clean(staging, output)
    scratch = work / platform;clean(scratch, work)
    settings = scratch / 'release.settings'
    versioning.settings(settings, metadata['channel'], platform, metadata)
    variant = 'debug' if metadata['channel'] == 'dev' else 'release'
    report = output / 'reports' / (platform + '-bob')
    binary = ROOT / 'build' if platform == 'html5' else scratch / 'engine'
    # Bob 1.14.0's HTML bundler locates its merged template in root/build/wasm-web.
    if platform == 'html5' and (binary / 'wasm-web').exists(): shutil.rmtree(binary / 'wasm-web')
    build(cache, variant, ('--bundle-output', staging, 'resolve', 'build', 'bundle'),
          binary_output=binary, platform=PLATFORMS[platform], data_output=scratch / 'data',
          settings_paths=(settings,), report=report, log=output / 'reports' / (platform + '-build.log'))
    children = [p for p in staging.iterdir() if p.is_dir()]
    if len(children) != 1: raise ValueError('Expected one Bob bundle in ' + str(staging))
    platform_dir = output / platform;clean(platform_dir, output)
    bundle = platform_dir if platform == 'html5' else platform_dir / packaging.NAME
    if platform == 'html5':
        shutil.copytree(children[0], bundle, dirs_exist_ok=True)
    else: shutil.move(str(children[0]), bundle)
    shutil.rmtree(staging)
    if platform == 'linux':
        engines = list(bundle.glob('*.x86_64'))
        if len(engines) != 1: raise ValueError('Expected one primary Linux executable')
        engines[0].chmod(0o755)
        rescue_binary = scratch / 'opengl-engine'
        build(cache, variant, compatibility=True, binary_output=rescue_binary, data_output=scratch / 'opengl-data',
              settings_paths=(settings,), report=output / 'reports/linux-opengl-bob', log=output / 'reports/linux-opengl-build.log')
        rescue = engines[0].with_name(engines[0].stem + '.opengl.x86_64')
        shutil.copy2(rescue_binary / 'x86_64-linux/dmengine', rescue);rescue.chmod(0o755)
        shutil.copy2(ROOT / 'tools/linux/riffcharged-racing', bundle / 'riffcharged-racing');(bundle / 'riffcharged-racing').chmod(0o755)
        runtime.install_linux(bundle, cache / 'runtime')
    elif platform == 'windows':
        executables = list(bundle.glob('*.exe'))
        if len(executables) != 1: raise ValueError('Expected one Windows executable')
        executables[0].rename(bundle / (packaging.NAME + '.exe'))
        runtime.install_windows(bundle, cache / 'runtime')
    runtime.common_files(bundle, metadata, platform)
    validation.inspect_bundle(bundle, platform)
    artifact = packaging.package(bundle, output / 'packages' / packaging.filename(metadata['version'], metadata['channel'], platform),
                                  metadata['source_date_epoch'], platform)
    artifact['distribution'] = 'web' if platform == 'html5' else metadata['distribution']
    print('Packaged ' + artifact['filename'] + ' (' + str(artifact['size']) + ' bytes)', flush=True)
    return bundle, artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('version');parser.add_argument('channel', choices=CHANNELS)
    parser.add_argument('platform', nargs='?', choices=PLATFORMS)
    parser.add_argument('--validate-only', action='store_true')
    parser.add_argument('--revalidate', action='store_true', help='run the full validation even if this exact tree already passed it')
    parser.add_argument('--distribution', choices=('standalone', 'steam', 'itch', 'web'), default='standalone')
    parser.add_argument('--rc', type=int, help='release-candidate number: recorded as SemVer build metadata (+rc.N) in the manifest, build-info.txt and the title')
    parser.add_argument('--with-launcher', action='store_true')
    parser.add_argument('--offline-launcher', action='store_true')
    parser.add_argument('--launcher-config')
    args = parser.parse_args()
    platforms = [args.platform] if args.platform else list(PLATFORMS)
    if args.with_launcher and args.distribution != 'standalone': raise ValueError('Launcher packages require standalone distribution')
    source = validation.preflight(args.version, args.channel, platforms)
    if args.validate_only:
        (ROOT / 'build').mkdir(exist_ok=True)
        with (ROOT / 'build/validation-last.log').open('w') as log: validation.full_gate(log, force=args.revalidate, echo=True)
        print('Validation complete; no release outputs or downloads created.');return
    if args.with_launcher:
        standalone.build_launchers(platforms, args.launcher_config, args.offline_launcher)
    output_parent = ROOT / 'dist' / args.channel
    output = output_parent / args.version
    work_parent = ROOT / 'build/releases';work_parent.mkdir(parents=True, exist_ok=True)
    # Prevent parallel releases from cleaning one another or racing Bob's shared HTML template.
    with (ROOT / 'build/.release.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        provenance = versioning.identity()
        if args.rc is not None and args.rc < 1: raise ValueError('--rc must be 1 or higher')
        metadata = dict(version=args.version, save_version=source['SAVE_VERSION'], channel=args.channel, distribution=args.distribution, **provenance)
        if args.rc is not None: metadata['rc'] = args.rc
        metadata['build_id'] = '-'.join((args.version, args.channel, provenance['commit'][:7], provenance['source_fingerprint'][:12]))
        previous = output / 'manifests/release.json'
        artifacts = {}
        if args.platform and previous.is_file():
            old = json.loads(previous.read_text())
            for key in metadata:
                if old.get(key) != metadata[key]: raise ValueError('Partial rebuild provenance differs; run a full build to clean this release')
            reverse = {v:k for k,v in packaging.KEYS.items()}
            artifacts = {reverse[k]:v for k,v in old['platforms'].items() if reverse[k] != args.platform}
            for artifact in artifacts.values():
                path = output / 'packages' / artifact['filename']
                if not path.is_file() or runtime.sha256(path) != artifact['sha256']:
                    raise ValueError('Retained package checksum mismatch; perform a full build')
        else: clean(output, output_parent)
        for folder in ('packages', 'checksums', 'manifests', 'reports'): (output / folder).mkdir(exist_ok=True)
        # Never leave an old successful manifest describing a failed rebuild.
        previous.unlink(missing_ok=True);(output / 'checksums/SHA256SUMS.txt').unlink(missing_ok=True)
        work = work_parent / (args.channel + '-' + args.version);clean(work, work_parent)
        with (output / 'reports/validation.log').open('w') as log:
            validation.full_gate(log, force=args.revalidate)
        bundles = {k: output / k / packaging.NAME if k != 'html5' else output / k for k in artifacts}
        cache = ROOT / '.cache/defold'
        for platform in platforms:
            bundles[platform], artifacts[platform] = run_platform(platform, output, work, metadata, cache)
        after = versioning.identity()
        if after != provenance: raise ValueError('Sources changed during build; retry from a consistent source tree')
        packaging.size_report(output, bundles, artifacts)
        portable = {k: standalone.package(output, bundles[k], artifacts[k], metadata, k) for k in platforms if args.with_launcher and k != 'html5'}
        packaging.manifests(output, metadata, artifacts, portable)
        print('Release build complete: ' + str(output.relative_to(ROOT)), flush=True)
        print('Checksums: (cd ' + str(output.relative_to(ROOT)) + ' && sha256sum -c checksums/SHA256SUMS.txt)', flush=True)


if __name__ == '__main__':
    try: main()
    except (ValueError, RuntimeError, OSError, subprocess.CalledProcessError) as error:
        print('RELEASE FAILED: ' + str(error), file=sys.stderr);sys.exit(1)
