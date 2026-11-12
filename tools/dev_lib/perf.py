"""Performance measurement groups for Sprint 6 (docs/engineering/sprint-6/09-performance.md): A normal, B recorder active, C debugger, D release.

Every number comes from the running process: frame times from the in-game RR_PERF sampler (wall-clock deltas between update() calls), CPU from
/proc/<pid>/task/*/stat, resident memory from /proc/<pid>/status, GPU engine time and GPU memory from the amdgpu DRM fdinfo of the engine's own file
descriptors (so the RTX 5070 can never be mistaken for the reference GPU), the recorder numbers from the MP4 itself. What cannot be read is
reported as NOT MEASURED.
"""
import json
import os
import re
import statistics
import time
from pathlib import Path

from . import capture
from .common import Engine, host_facts

HZ = os.sysconf('SC_CLK_TCK')
BASE = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.weather=off', 'racing.preferences=dev-perf']


def cpu_ticks(pid):
    total, main = 0, 0
    for tid in os.listdir('/proc/%d/task' % pid):
        try:
            fields = Path('/proc/%d/task/%s/stat' % (pid, tid)).read_text().rsplit(')', 1)[1].split()
        except OSError:
            continue
        ticks = int(fields[11]) + int(fields[12])
        total += ticks
        if int(tid) == pid:
            main = ticks
    return total, main


def rss_kib(pid):
    match = re.search(r'VmRSS:\s+(\d+) kB', Path('/proc/%d/status' % pid).read_text())
    return int(match[1]) if match else None


def drm(pid):
    """GPU engine nanoseconds and memory of the engine process (amdgpu fdinfo); None when the kernel exposes none."""
    seen, gfx, vram, gtt, driver = set(), 0, 0, 0, None
    for fd in Path('/proc/%d/fdinfo' % pid).iterdir():
        try:
            text = fd.read_text()
        except OSError:
            continue
        if 'drm-driver' not in text:
            continue
        client = re.search(r'drm-client-id:\s+(\d+)', text)
        key = (re.search(r'drm-pdev:\s+(\S+)', text) or [0, ''])[1], client[1] if client else fd.name
        if key in seen:
            continue
        seen.add(key)
        driver = re.search(r'drm-driver:\s+(\S+)', text)[1]
        for name, target in (('drm-engine-gfx', 'gfx'), ('drm-memory-vram', 'vram'), ('drm-memory-gtt', 'gtt')):
            found = re.search(name + r':\s+(\d+)', text)
            if found:
                value = int(found[1])
                gfx += value if target == 'gfx' else 0
                vram += value if target == 'vram' else 0
                gtt += value if target == 'gtt' else 0
    return {'driver': driver, 'gfx_ns': gfx, 'vram_kib': vram, 'gtt_kib': gtt, 'clients': len(seen)} if driver else None


def perf_windows(log, start, end):
    rows = []
    for match in re.finditer(r'RR_PERF (\{.*\})', log):
        row = json.loads(match[1])
        if start <= row['w'] - row['span_s'] and row['w'] <= end + 0.5:
            rows.append(row)
    return rows


def summarize_frames(rows):
    if not rows:
        return {'windows': 0, 'note': 'NOT MEASURED (no RR_PERF windows)'}
    frames = sum(r['frames'] for r in rows)
    span = sum(r['span_s'] for r in rows)
    return {'windows': len(rows), 'frames': frames, 'avg_fps': round(frames / span, 2), 'median_frametime_ms': round(statistics.median(r['p50_ms'] for r in rows), 2),
            'p95_ms_median_of_windows': round(statistics.median(r['p95_ms'] for r in rows), 2), 'p99_ms_median_of_windows': round(statistics.median(r['p99_ms'] for r in rows), 2),
            'worst_window_p99_ms': max(r['p99_ms'] for r in rows), 'max_frame_ms': max(r['max_ms'] for r in rows),
            'note': 'percentiles are medians over 5-second windows of per-frame wall-clock deltas'}


def measure(out, name, configs, seconds=60, settle=15, track='iron_chorus', difficulty='warm_up', variant='debug', pre=None, during=None, record_fps=None, extra_env=None, size=(1280, 720), engine_bin=None, project=None, shell=False):
    """One engine, one scene, one measurement window. `during(engine)` runs at the start of the window (attach a debugger, start a recording...)."""
    out = Path(out) / name
    config = ['racing.preferences=dev-perf-shell', *configs] if shell else [*BASE, 'racing.track=' + track, 'racing.difficulty=' + difficulty, *configs]
    result = {'name': name, 'configs': config, 'variant': variant, 'seconds': seconds, 'track': track}
    with Engine(out, variant=variant, configs=config, size=size, env=extra_env, engine_bin=engine_bin, project=project) as engine:
        if pre:
            result['pre'] = pre(engine)
        if shell:                    # title/intro screen: the release engine logs nothing and ignores racing.* switches, so both variants are compared in the same menu state
            time.sleep(settle)
        elif variant == 'debug':
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 240, 'racing phase') if 'racing.devtools=1' in config else engine.wait_for(r'RIFF_DISPLAY', 240)
        else:
            engine.wait_for(r'RIFF_DISPLAY', 240)
        if not shell:
            time.sleep(settle if 'racing.devtools=1' in config else settle + 25)       # without the sampler the race start cannot be seen: wait for the grid out of the log instead
        pid = engine.proc.pid
        t0, c0, d0, r0 = time.time(), cpu_ticks(pid), drm(pid), rss_kib(pid)
        handle = during(engine) if during else None
        receipt = None
        if record_fps and engine.port:
            receipt = capture.record(engine, seconds, record_fps, out, name, expect_size=size)
        else:
            time.sleep(seconds)
        t1, c1, d1, r1 = time.time(), cpu_ticks(pid), drm(pid), rss_kib(pid)
        wall = t1 - t0
        result['cpu_cores_total'] = round((c1[0] - c0[0]) / HZ / wall, 3)
        result['cpu_cores_main_thread'] = round((c1[1] - c0[1]) / HZ / wall, 3)
        result['rss_mib_start_end'] = [round(r0 / 1024, 1), round(r1 / 1024, 1)]
        if d0 and d1:
            result['gpu'] = {'driver': d1['driver'], 'engine_gfx_busy_pct': round((d1['gfx_ns'] - d0['gfx_ns']) / 1e9 / wall * 100, 1), 'vram_mib': round(d1['vram_kib'] / 1024, 1),
                             'gtt_mib': round(d1['gtt_kib'] / 1024, 1), 'note': 'process engine time and memory from amdgpu fdinfo; APU memory is shared DRAM, never add it to RSS'}
        else:
            result['gpu'] = 'NOT MEASURED (no DRM fdinfo for this process)'
        log = engine.log()
        result['frames'] = summarize_frames(perf_windows(log, t0, t1))
        result['rr_lines'] = {'count': len(re.findall(r'\bRR_[A-Z]+ ', log)), 'bytes': sum(len(l) for l in log.splitlines() if re.search(r'\bRR_[A-Z]+ ', l)), 'log_bytes_total': len(log)}
        result['host'] = {k: host_facts(log)[k] for k in ('gpu', 'graphics_backend', 'engine_version')}
        if receipt:
            result['recording'] = {'requested_fps': record_fps, 'effective_fps': receipt['media']['verdict'] and receipt['media']['timing'].get('effective_fps'),
                                   'median_gap_ms': receipt['media']['timing'].get('median_gap_ms'), 'gaps_over_1_5x_median': receipt['media']['timing'].get('gaps_over_1_5x_median'),
                                   'unique_ratio': receipt['media']['frames'].get('unique_ratio'), 'file_bytes': receipt['download']['size'], 'recorded_wall_s': receipt['recorded_wall_s'],
                                   'finalize_s': receipt['finalize_s'], 'decode_errors': len(receipt['media']['decode_errors'])}
        result['handle'] = handle if isinstance(handle, (dict, list, str, int, float)) else None
    return result
