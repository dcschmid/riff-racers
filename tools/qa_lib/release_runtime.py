"""Runs inside the private namespace. Readiness comes from the existing launcher API."""
import os
import signal
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_lib.common import ROOT, free_port, poll, stop, write_json
from qa_lib.x11 import owned_window


def main():
    def interrupted(signum, frame):
        raise KeyboardInterrupt('Release QA interrupted')
    signal.signal(signal.SIGTERM, interrupted)
    engine, project, directory, token = sys.argv[1:]
    out = Path(directory)
    port = free_port()
    ready = out / 'ready'
    profile = 'qa-release-' + out.name
    with (out / 'release.log').open('w') as stream:
        process = subprocess.Popen([engine, '--graphics-adapter=opengl',
            '--config=racing.qa_scenario=pitstop', '--config=racing.boot_mode=race',
            '--config=racing.preferences=' + profile, '--config=launcher.session_token=' + token,
            '--config=launcher.session_dir=' + str(out), '--config=profiler.remotery_port=' + str(free_port()),
            '--config=engine.webserver_port=' + str(port), project], cwd=ROOT,
            stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'DM_SERVICE_PORT': str(port), 'ALSOFT_DRIVERS': 'null'})
    try:
        def started():
            if process.poll() is not None:
                raise RuntimeError('Release engine exited before launcher readiness')
            return ready.exists() and ready.read_text().startswith(token + ' ')
        poll(started, 60, 'Release engine never signalled launcher readiness')
        owned = owned_window(process.pid)
        write_json(out / 'release-window.json', owned)
        assert (owned['width'], owned['height']) == (1600, 900), 'Fullscreen window did not fill the Xvfb screen'
        try:
            with urllib.request.urlopen(f'http://127.0.0.1:{port}/automation-bridge/v2/health', timeout=2) as response:
                raise AssertionError('Release health endpoint answered: ' + str(response.status))
        except urllib.error.HTTPError as error:
            assert error.code == 404, f'Unexpected release HTTP response: {error.code}'
        except urllib.error.URLError as error:
            # A release engine normally has no engine HTTP service at all.
            assert isinstance(error.reason, ConnectionRefusedError), str(error)
        text = (out / 'release.log').read_text()
        assert 'ERROR:SCRIPT:' not in text and 'AUTOMATION_ERROR' not in text, text[-2000:]
        assert 'QA_SCENARIO ' not in text and 'RACE_READY' not in text, 'Release accepted a development fixture/boot override'
        write_json(out / 'release-runtime.json', {'ready': True, 'debug_health': 'unreachable',
            'fullscreen_config_overridden': False, 'qa_fixture_override_ignored': True, 'window': owned})
    finally:
        stop(process)
        # sys.get_save_file uses XDG_CONFIG_HOME on Linux (profile suffix is supported in release too).
        config_root = Path(os.environ.get('XDG_CONFIG_HOME', Path.home() / '.config'))
        for suffix in ('', '.backup'):
            (config_root / 'riff_racers' / (profile + suffix)).unlink(missing_ok=True)


if __name__ == '__main__':
    main()
