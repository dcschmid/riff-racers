"""Repeated physical-GPU comparison of matching builds; no Xvfb fallback."""
import json
import os
import re
import statistics
import subprocess
import sys
from .common import ROOT, Blocked, isolated_command, run_logged, write_json


def nvidia_glx_proof(selected_log, evidence):
    # NVIDIA does not expose Mesa's "Accelerated: yes" field. Require the
    # actual engine renderer to match a direct NVIDIA context with dedicated VRAM.
    renderer = re.search(r'Renderer:\s*(.+)', '\n'.join(selected_log))
    external = re.search(r'^OpenGL renderer string:\s*(.+)$', evidence, re.M)
    return bool(renderer and external and renderer[1].strip() == external[1].strip()
                and 'NVIDIA' in renderer[1] and re.search(r'^direct rendering:\s*Yes$', evidence, re.M)
                and 'OpenGL vendor string: NVIDIA Corporation' in evidence
                and re.search(r'Dedicated video memory:\s*[1-9]\d* MB', evidence))


def validate_sample(row, dimensions, backend='vulkan'):
    if row['hardware'] != 'hardware' or not any('NVIDIA' in s for s in row['selected_device_log']):
        raise Blocked('Physical NVIDIA GPU selection could not be verified')
    if row['backend'] != backend or (row['width'], row['height']) != dimensions or (row['render_width'], row['render_height']) != dimensions:
        raise Blocked('Requested physical/render resolution or backend differs')
    if row['sample_scope'] != 'racing' or row['seconds'] < 19 or row['frames'] < 120 or not row['racing_valid'] or row['warmup_seconds'] < 5:
        raise Blocked('Insufficient uninterrupted racing samples')
    progress = row['race_elapsed_end'] - row['race_elapsed_start']
    # Warmup uses wall time; its five seconds are not exactly five fixed-step
    # simulation seconds. Check the racing gate and the measured clock interval.
    if row['race_elapsed_start'] < 2 or abs(progress - row['seconds']) > max(.5, row['seconds'] * .05):
        raise Blocked('Race clock did not advance consistently with the timed sample')
    assert row['racers'] == 12 and row['quality'] == 'HIGH' and row['debug'] is True


def run(report, args):
    if not os.environ.get('DISPLAY'):
        raise Blocked('Physical GPU benchmark requires the real X11/XWayland display')
    if not 3 <= args.repeats <= 10:
        raise ValueError('GPU baseline needs 3..10 repetitions')
    width, height = map(int, args.size.split('x'))
    if not 640 <= width <= 3840 or not 360 <= height <= 2160:
        raise ValueError('Unsupported GPU benchmark window size')
    env = {'__NV_PRIME_RENDER_OFFLOAD': '1', '__VK_LAYER_NV_optimus': 'NVIDIA_only', '__GLX_VENDOR_LIBRARY_NAME': 'nvidia'}
    try:
        hardware = subprocess.run(['nvidia-smi', '--query-gpu=name,uuid,driver_version,utilization.gpu', '--format=csv'],
                                  capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise Blocked('Cannot identify the physical NVIDIA GPU: ' + str(error)) from error
    if hardware.returncode:
        raise Blocked('nvidia-smi unavailable; cannot identify the requested physical NVIDIA GPU')
    (report.out / 'gpu-hardware.csv').write_text(hardware.stdout)
    report.data['gpu_environment'] = {'display': os.environ['DISPLAY'], 'environment': env, 'hardware': hardware.stdout}
    for bridge, label in ((False, 'normal'), (True, 'bridge')):
        command = ['tools/defold', 'build', *(['--bridge'] if bridge else [])]
        result = run_logged(command, report.out / ('build-' + label + '.log'), timeout=600)
        assert result.returncode == 0, label + ' build failed'
    settings = {'resolution': args.size, 'backend': args.backend, 'quality': 'HIGH', 'seed': 731,
                'warmup_seconds': 5, 'measurement_seconds': 20, 'repetitions': args.repeats}
    report.data['settings'] = settings
    rows = []
    modes = ['normal', 'bridge_off', 'bridge_on']
    for repeat in range(args.repeats):
        # Rotate order so warm caches/temperature do not always favor the last mode.
        order = modes[repeat % 3:] + modes[:repeat % 3]
        for mode in order:
            label = f'{repeat + 1}-{mode}'
            data = ROOT / ('build/default' if mode == 'normal' else 'build/bridge')
            engine = (ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine' if mode == 'normal'
                      else ROOT / 'build/bridge/engine/x86_64-linux/dmengine')
            command = [sys.executable, 'tools/qa_lib/gpu_runtime.py', str(engine), str(data / 'game.projectc'),
                       str(report.out), label, mode, args.size, args.backend]
            result = run_logged(isolated_command(command, real_display=True), report.out / (label + '-client.log'),
                                extra_env=env, timeout=120)
            if result.returncode == 2:
                raise Blocked('GPU identity, fixed resolution or measurement requirements not met; see ' + label)
            assert result.returncode == 0, label + ' GPU benchmark failed'
            row = json.loads((report.out / (label + '.json')).read_text())
            if rows and row['selected_device_log'] != rows[0]['selected_device_log']:
                raise Blocked('Selected GPU identity changed between samples')
            rows.append(row)
            report.check(label + ' physical GPU racing sample', file=label + '.json', **row)
    groups = {}
    for mode in modes:
        samples = [r for r in rows if r['mode'] == mode]
        groups[mode] = {key: statistics.median(r[key] for r in samples) for key in ('fps', 'median_ms', 'p95_ms', 'p99_ms', 'max_ms')}
        medians = [r['median_ms'] for r in samples]
        groups[mode]['median_spread_percent'] = (max(medians) / min(medians) - 1) * 100
    summary = {'groups': groups, 'settings': settings, 'samples': rows,
               'interpretation': 'Observed repeated debug-build timings on this GPU/display; no universal performance budget or optimization claim.'}
    write_json(report.out / 'gpu-summary.json', summary)
    report.data['gpu_summary'] = summary
    if any(g['median_spread_percent'] > 15 for g in groups.values()):
        raise Blocked('Between-run median spread exceeds 15%; baseline retained but not certified as stable')
    report.check('Repeated GPU baseline stable within the configured 15% spread bound', file='gpu-summary.json')
