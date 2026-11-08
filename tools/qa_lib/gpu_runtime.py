"""One GPU sample on the physical display, isolated network, existing native benchmark."""
import hashlib
import json
import os
import re
import signal
import struct
import subprocess
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from qa_lib.common import ROOT, Blocked, free_port, stop, write_json
from qa_lib.x11 import owned_window
from qa_lib.gpu import validate_sample, nvidia_glx_proof
from qa_lib.startup_diagnostics import capture as capture_startup
sys.path.insert(0, str(ROOT / 'tools/linux'))
from graphics_evidence import inspect, glxinfo


def main():
    def interrupted(signum, frame):
        raise KeyboardInterrupt('GPU sample interrupted')
    signal.signal(signal.SIGTERM, interrupted)
    engine, project, directory, label, mode, size, backend = sys.argv[1:]
    out = Path(directory)
    dimensions = tuple(map(int, size.split('x')))
    port = free_port()
    profile = 'qa-gpu-' + out.name + '-' + label
    config = {'racing.boot_mode': 'race', 'racing.autoplay': '1', 'racing.menu_probe': '1',
        'racing.benchmark': '1', 'racing.benchmark_racing': '1', 'racing.benchmark_warmup': '5',
        'racing.benchmark_seconds': '25', 'racing.race_seed': '731', 'racing.difficulty': 'warm_up',
        'racing.track': 'iron_chorus', 'racing.weather': 'off', 'racing.graphics_quality': 'HIGH',
        'racing.dynamic_resolution': 'OFF', 'racing.vsync': '0', 'racing.frame_limit': '0',
        'display.fullscreen': '0', 'display.high_dpi': '0', 'display.vsync': '0', 'display.swap_interval': '0',
        'display.display_device_info': '1', 'engine.run_while_iconified': '1',
        'racing.display_sync': '0', 'racing.menu_window': size, 'racing.preferences': profile,
        'racing.automation': '0' if mode == 'bridge_off' else '1',
        'engine.webserver_port': str(port), 'profiler.remotery_port': str(free_port())}
    log = out / (label + '.log')
    os_evidence = glxinfo() if backend == 'opengl' else ''
    if backend == 'opengl':
        (out / (label + '-glxinfo.txt')).write_text(os_evidence)
    started = time.monotonic()
    window, shot = None, False
    startup, diagnosed = {}, False
    capture_deadline, capture_errors = None, []
    with log.open('w') as stream:
        process = subprocess.Popen([engine, '--graphics-adapter=' + backend,
            *['--config=' + k + '=' + v for k, v in config.items()], project], cwd=ROOT,
            stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'ALSOFT_DRIVERS': 'null', 'DM_SERVICE_PORT': str(port)})
    try:
        while process.poll() is None:
            if time.monotonic() - started > 90:
                raise RuntimeError('GPU sample deadline exceeded')
            text = log.read_text()
            elapsed = time.monotonic() - started
            if 'SHELL_SAVE_PATH ' in text:
                startup.setdefault('wall_to_script_seconds', elapsed)
            if 'RENDER_BENCHMARK_WARMUP ' in text:
                startup.setdefault('wall_to_warmup_seconds', elapsed)
            if elapsed > 30 and not diagnosed and 'wall_to_script_seconds' not in startup:
                diagnosed = capture_startup(process, out, label, text, elapsed)
            # The shell owns window sizing. Touching the native window before
            # render-script initialization can send resize messages to no @render socket.
            if not window and 'RENDER_BENCHMARK_WARMUP ' in text:
                try:
                    window = owned_window(process.pid)
                    write_json(out / (label + '-window.json'), window)
                except RuntimeError:
                    pass
            if not shot and window and 'RENDER_BENCHMARK_WARMUP ' in text:
                # Warmup only: framebuffer readback/compression is outside the timed sample.
                capture_deadline = capture_deadline or time.monotonic() + 3
                remaining = capture_deadline - time.monotonic()
                if remaining <= 0:
                    raise Blocked('Owned-window capture was not ready within warmup: ' + str(capture_errors))
                png = out / (label + '-warmup.png')
                try:
                    capture = subprocess.run(['import', '-silent', '-window', window['id'], 'png:' + str(png)],
                                             capture_output=True, text=True, timeout=remaining)
                except subprocess.TimeoutExpired as error:
                    raise Blocked('Owned-window readback exceeded its warmup deadline') from error
                if capture.returncode:
                    capture_errors.append(capture.stderr.strip())
                    write_json(out / (label + '-capture-errors.json'), capture_errors)
                    time.sleep(.05)
                    continue  # retry readiness only inside the warmup deadline
                data = png.read_bytes()
                assert data[:8] == b'\x89PNG\r\n\x1a\n' and struct.unpack('>II', data[16:24]) == dimensions
                write_json(out / (label + '-capture.json'), {'phase': 'warmup', 'sha256': hashlib.sha256(data).hexdigest(),
                    'readiness_errors': capture_errors})
                shot = True
            time.sleep(.05)
        assert process.returncode == 0, 'GPU engine exited with an error'
        text = log.read_text()
        assert not re.search(r'ERROR:(SCRIPT|RESOURCE|GAMEOBJECT|GAMESYS):', text), 'Engine script/resource error'
        match = re.search(r'RENDER_BENCHMARK (\{[^\n]+\})', text)
        assert match, 'No native benchmark result'
        row = json.loads(match[1])
        row.update(inspect(text, os_evidence))
        if backend == 'opengl' and row['hardware'] == 'unverified' and nvidia_glx_proof(row['selected_device_log'], os_evidence):
            row.update(hardware='hardware', opengl_hardware_evidence='Matching native/direct NVIDIA GLX renderer and dedicated VRAM')
        validate_sample(row, dimensions, backend)
        if diagnosed:
            raise Blocked('Native startup required diagnostics; timing sample excluded')
        assert shot, 'Warmup-only visual evidence was not captured'
        row.update(mode=mode, label=label, load_average=os.getloadavg(), config=config, startup=startup)
        write_json(out / (label + '.json'), row)
        return 0
    except Blocked as error:
        write_json(out / (label + '-blocked.json'), {'reason': str(error)})
        return 2
    finally:
        stop(process)
        for path in re.findall(r'SHELL_SAVE_PATH ([^\r\n]+)', log.read_text()):
            saved = Path(path)
            if profile in saved.name:
                saved.unlink(missing_ok=True)
                Path(str(saved) + '.backup').unlink(missing_ok=True)


if __name__ == '__main__':
    sys.exit(main())
