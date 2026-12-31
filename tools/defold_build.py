"""Pinned Bob/custom-engine handling. `build` leaves loose compiled files, `bundle` packs the archive (Defold 1.14.2)."""
import json
import shutil
import subprocess
import hashlib
import os
import sys
import fcntl
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PIN = json.loads((ROOT / 'tools/defold-version.json').read_text())
BRIDGE_SETTINGS = ROOT / 'tools/automation-bridge.settings'      # development overlay: the Automation Bridge extension (docs/automation-bridge.md)


def setup(cache):
    cache.mkdir(parents=True, exist_ok=True)
    target = cache / 'bob.jar'
    expected = PIN.get('bob_sha256')
    if not target.is_file() or (expected and hashlib.sha256(target.read_bytes()).hexdigest() != expected):
        partial = target.with_suffix('.download')
        url = 'https://d.defold.com/archive/' + PIN['sha1'] + '/bob/bob.jar'
        subprocess.run(['curl', '-L', '--fail', '--retry', '2', '--max-time', '180', url, '-o', str(partial)], check=True)
        if expected and hashlib.sha256(partial.read_bytes()).hexdigest() != expected:
            partial.unlink(missing_ok=True)
            raise RuntimeError('Downloaded Bob SHA-256 does not match tools/defold-version.json')
        partial.replace(target)


def binary_dir(variant, compatibility=False):
    return ROOT / 'build/engines' / variant / ('opengl' if compatibility else 'combined')


def engine(variant, compatibility=False):
    # Bob appends the platform even with an explicit --binary-output.
    path = binary_dir(variant, compatibility) / 'x86_64-linux/dmengine'
    if not path.is_file():
        raise RuntimeError('Custom engine missing: ' + str(path))
    path.chmod(0o755)
    return path


def bob_environment(platform):
    """Bob 1.14.2 translates the Windows shaders with libdxcompiler.so. On Linux that library takes over the signals Java itself needs, and Bob died with a
    segmentation fault in the middle of the build. libjsig, a part of the JDK, lets both have them."""
    environment = dict(os.environ)
    java = shutil.which('java')
    if platform != 'x86_64-win32' or not sys.platform.startswith('linux') or not java: return environment
    chaining = Path(java).resolve().parents[1] / 'lib/libjsig.so'
    if chaining.is_file(): environment['LD_PRELOAD'] = ' '.join(filter(None, (str(chaining), environment.get('LD_PRELOAD'))))
    else: print('WARN: ' + str(chaining) + ' is missing; Bob may crash while it builds the Windows shaders', flush=True)
    return environment


def build(cache, variant='debug', commands=(), compatibility=False, binary_output=None,
          platform='x86_64-linux', data_output=None, settings_paths=(), report=None, log=None, bridge=False):
    # bridge=True adds the Automation Bridge (debug-only native extension, tools/automation-bridge.settings) to a Linux debug build. It is opt-in, never the default:
    # `./tools/defold build --bridge` builds it into build/bridge, apart from the engine every other probe uses. Release, bundle and web builds never see it.
    if bridge and (variant != 'debug' or platform != 'x86_64-linux' or compatibility):
        raise RuntimeError('The Automation Bridge belongs to Linux debug builds only')
    if bridge and 'bundle' in commands:
        raise RuntimeError('The Automation Bridge must never be bundled')
    setup(cache)
    from release.versioning import settings as version_settings
    (ROOT / 'build').mkdir(exist_ok=True)
    with (ROOT / 'build/.defold.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        generated = ROOT / 'build/version.settings'
        version_settings(generated, platform='html5' if platform == 'wasm-web' else 'windows' if platform == 'x86_64-win32' else 'linux')
        settings = ['--settings', str(generated)]
        if compatibility: settings += ['--settings', str(ROOT / 'tools/graphics-opengl.settings')]
        if bridge: settings += ['--settings', str(BRIDGE_SETTINGS)]
        for path in settings_paths: settings += ['--settings', str(path)]
        args = ['java', '-jar', str(cache / 'bob.jar'), '--platform', platform,
                '--variant', variant, '--binary-output', str(binary_output or binary_dir(variant, compatibility)), *settings]
        if platform == 'wasm-web': args += ['--architectures', 'wasm-web', '--with-sha1']
        if data_output:
            output_path = Path(data_output)
            if output_path.is_absolute(): output_path = output_path.relative_to(ROOT)
            args += ['--output', output_path.as_posix()]
        if report: args += ['--build-report-json', str(report) + '.json', '--build-report-html', str(report) + '.html']
        args += [str(value) for value in (commands or ('resolve', 'build'))]
        from defold_audio import refresh_streaming_outputs
        audio_output=ROOT/(str(args[args.index('--output')+1]) if '--output' in args else 'build/default')
        refreshed=refresh_streaming_outputs(ROOT,audio_output)
        if refreshed: print('Streaming archive: refreshing '+str(refreshed)+' compiled audio outputs (Defold 1.14.0 cache flags)',flush=True)
        from defold_output import drop_archive
        stale = drop_archive(ROOT, audio_output)      # the engine prefers an archive to the loose files: one of an earlier build would hide this build
        if stale: print('Removed the archive of an earlier build: ' + ', '.join(stale), flush=True)
        if log:
            with Path(log).open('w') as output:
                output.write('COMMAND: ' + json.dumps(args) + '\n');output.flush()
                result = subprocess.run(args, cwd=ROOT, stdout=output, stderr=subprocess.STDOUT, env=bob_environment(platform))
            if result.returncode:
                raise RuntimeError('Bob failed; see ' + str(log) + '\n' + '\n'.join(Path(log).read_text().splitlines()[-18:]))
        else: subprocess.run(args, cwd=ROOT, check=True, env=bob_environment(platform))
    if platform != 'x86_64-linux': return
    if binary_output:
        executable=Path(binary_output)/'x86_64-linux/dmengine'
        if not executable.is_file(): raise RuntimeError('Custom engine missing: '+str(executable))
        executable.chmod(0o755)
    else: engine(variant, compatibility)


def bundle(cache, variant):
    output = ROOT / 'dist/bundle' / variant
    build(cache, variant, ('--bundle-output', str(output), 'resolve', 'build', 'bundle'))
    build(cache, variant, compatibility=True)
    executables = [p for p in output.glob('*/*.x86_64') if '.opengl.' not in p.name]
    if len(executables) != 1:
        raise RuntimeError('Expected one Linux bundle executable: ' + str(executables))
    executable = executables[0]
    rescue = executable.with_name(executable.stem + '.opengl.x86_64')
    shutil.copy2(engine(variant, True), rescue)
    rescue.chmod(0o755)
    launcher = executable.parent / 'riffcharged-racing'
    shutil.copy2(ROOT / 'tools/linux/riffcharged-racing', launcher)
    launcher.chmod(0o755)
    print('Linux bundle launcher: ' + str(launcher))
