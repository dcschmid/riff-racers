#!/usr/bin/env python3
"""Sprint 3 / AP-09 follow-up: what the contact-spark pool costs the real engine, GPU and CPU, with the pool permanently full against no sparks at all.

One engine per window, the same race (racing.autoplay, same seed, same track), alternating runs so a slow drift of the machine hits every variant alike:
  off      the race as it is
  sparks   racing.spark_load=sparks: game/main/devcap.lua keeps the 18-object pool full of warm, cooling, stretching sparks at kart 1 (6 sparks every 0.1 s, life 0.2 to 0.45 s)
  chips    racing.spark_load=chips: the same with squat tumbling chips of stone
The numbers are the engine's own: frame times from the in-game RR_PERF sampler, the process's GPU engine time from the amdgpu DRM fdinfo of ITS file descriptors (tools/dev_lib/perf.py),
CPU from /proc. GPU ms per frame = busy fraction / frames per second. A difference smaller than the spread between repeats of one variant is not a difference.

  tools/vfx_spark_cost.py run --out DIR [--track iron_chorus] [--repeats 3] [--seconds 45] [--backend vulkan]
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import perf  # noqa: E402
from dev_lib.capture_studio import screenshot  # noqa: E402
import time  # noqa: E402
from dev_lib.common import Blocked, ensure_private_netns, write_json  # noqa: E402

VARIANTS = (('off', []), ('sparks', ['racing.spark_load=sparks']), ('chips', ['racing.spark_load=chips']))


def digest(res):
    gpu = res.get('gpu')
    frames = res.get('frames', {})
    fps = frames.get('avg_fps')
    busy = gpu.get('engine_gfx_busy_pct') if isinstance(gpu, dict) else None
    return {'gpu_busy_pct': busy, 'avg_fps': fps, 'gpu_ms_per_frame': round(busy / 100 / fps * 1000, 3) if busy is not None and fps else None,
            'frame_ms_p50': frames.get('median_frametime_ms'), 'frame_ms_p95': frames.get('p95_ms_median_of_windows'), 'frame_ms_p99': frames.get('p99_ms_median_of_windows'),
            'cpu_main_thread_cores': res.get('cpu_cores_main_thread'), 'cpu_total_cores': res.get('cpu_cores_total'), 'gpu_driver': gpu.get('driver') if isinstance(gpu, dict) else gpu}


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = {name: [] for name, _ in VARIANTS}
    for rep in range(args.repeats):
        for name, extra in VARIANTS:
            def shot(engine, name=name, rep=rep):
                time.sleep(4)
                dest = out / ('%s_%d' % (name, rep + 1)) / 'load.png'
                return {'screenshot': dest.name if screenshot(engine, dest, (1280, 720)) else 'FAILED'}
            res = perf.measure(out, '%s_%d' % (name, rep + 1), ['racing.devtools=1', 'racing.devtools_perf=1', *extra], seconds=args.seconds, settle=args.settle, track=args.track,
                               difficulty='headliner', during=shot)
            row = digest(res)
            runs[name].append(row)
            print(name, rep + 1, json.dumps(row), flush=True)
    summary = {}
    for name, rows in runs.items():
        def med(key):
            values = [r[key] for r in rows if r[key] is not None]
            return round(statistics.median(values), 3) if values else None

        def spread(key):
            values = [r[key] for r in rows if r[key] is not None]
            return [min(values), max(values)] if values else None
        summary[name] = {k: {'median': med(k), 'range': spread(k)} for k in ('gpu_ms_per_frame', 'gpu_busy_pct', 'avg_fps', 'frame_ms_p50', 'frame_ms_p99', 'cpu_main_thread_cores')}
    base = summary['off']['gpu_ms_per_frame']['median']
    for name in ('sparks', 'chips'):
        now = summary[name]['gpu_ms_per_frame']['median']
        summary[name]['gpu_ms_per_frame_delta_vs_off'] = round(now - base, 3) if now is not None and base is not None else None
    result = {'track': args.track, 'seconds': args.seconds, 'repeats': args.repeats, 'runs': runs, 'summary': summary,
              'note': 'pool kept full (about 18 live) by racing.spark_load; a delta inside the range of the off runs is noise'}
    write_json(out / 'spark_cost.json', result)
    print(json.dumps(summary, indent=1))
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--track', default='iron_chorus')
    r.add_argument('--repeats', type=int, default=3)
    r.add_argument('--seconds', type=int, default=45)
    r.add_argument('--settle', type=int, default=12)
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
