#!/usr/bin/env python3
"""HUD frame-time A/B for UI sprint 2, package 09 (docs/engineering/ui-ux-sprint-2/08-hud-improvements.md Teil B, 10-performance.md Teil C).

    hud_ab.py --out DIR [--rounds 3] [--seconds 60] [--size 1280x720] [--track iron_chorus]

Variants run round by round (never all repetitions of one variant in a row), the order rotating each round (A B C D, B C D A, ...), so a drift of the machine
(temperature, other load) hits every variant alike and no variant is always first or last. Every variant is one DEBUG engine in the private nested Xwayland of ./tools/dev, an autoplay race on the same seed (racing.race_seed=731, 12 racers,
Warm-Up) and one 60 s window after a 15 s settle, measured by the in-game RR_PERF sampler (wall-clock deltas between update() calls, 5 s windows, percentiles = medians over the windows):

  before    the archive built from the commit before the HUD changes (build/pkg09-before), HUD as shipped
  after     the archive with the package 09 changes (build/pkg09-after), HUD as shipped
  off       the same archive with racing.hud_off=1: the HUD is built but never stepped or drawn (the cost of the HUD = after - off)
  core_long the same archive with racing.hud_preview=core_long: the HUD draws twelve racers, lap 10 / 11, 10:47 and a boosted 137 km/h (the widest values) over the real race

A run counts only when the screen was on and unlocked before, during and after it (scratchpad guard `display_ok`, the dpms/kscreenlocker test of package 00); a run that fails the
guard is discarded and repeated. Nothing is averaged across variants: the table lists every run.
"""
import argparse, json, subprocess, sys, time
from pathlib import Path

ROOT = Path('/home/danielschmid/dev/github/riff-racers')
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib import perf                               # noqa: E402
from dev_lib.common import write_json                  # noqa: E402

DEV = ['racing.devtools=1', 'racing.devtools_perf=1', 'racing.hud_cost=1']
GUARD = Path('/tmp/claude-1000/-home-danielschmid-dev-github-riff-racers/e1e078fc-e378-4ce7-81c2-45eca2d499c7/scratchpad/display_ok.sh')
VARIANTS = [
    ('before', 'build/pkg09-before', []),
    ('after', 'build/pkg09-after', []),
    ('off', 'build/pkg09-after', ['racing.hud_off=1']),
    ('core_long', 'build/pkg09-after', ['racing.hud_preview=core_long']),
    # builds for the Lua-cost comparison: the same dev instrumentation (hud.gui_script, racing.hud_cost=1) on the HUD code of three commits
    ('c_before', 'build/pkg09-cost-before', []),         # game/ui/hud as of a6167e8 (before package 09)
    ('c_after', 'build/pkg09-cost-after', []),           # game/ui/hud as of 6de4e66 (first fix: shrinking time, map right and 75 %)
    ('c_after2', 'build/pkg09-cost-after2', []),         # game/ui/hud as of the follow-up (label column, map dodges the tyre panel)
    ('after2', 'build/pkg09-after2', []),           # the follow-up build: label column instead of the shrink, map dodging the tyre panel
    ('core_long2', 'build/pkg09-after2', ['racing.hud_preview=core_long']),
]


def result_log(out, name):
    return (Path(out) / name / 'engine.log').read_text()


def hud_cost(out, name):
    """Median over the 5 s windows of the HUD's Lua time per frame (microseconds), from the HUD_COST lines of the engine log; None without the instrumentation."""
    import re, statistics
    rows = [(float(a), float(b)) for a, b in re.findall(r'HUD_COST frames=\d+ mean_us=([0-9.]+) max_us=([0-9]+)', result_log(out, name))]
    if not rows:
        return None
    return {'mean_us_median': round(statistics.median(r[0] for r in rows), 1), 'max_us_worst': max(r[1] for r in rows), 'windows': len(rows)}


def display_ok():
    return subprocess.run([str(GUARD)]).returncode == 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--rounds', type=int, default=3)
    ap.add_argument('--seconds', type=int, default=60)
    ap.add_argument('--size', default='1280x720')
    ap.add_argument('--track', default='iron_chorus')
    ap.add_argument('--variants', default='before,after,off,core_long', help='comma list of variant names (default: the four of the first run)')
    args = ap.parse_args()
    size = tuple(int(v) for v in args.size.split('x'))
    out = Path(args.out)
    rows = []
    chosen = [v for v in VARIANTS if v[0] in args.variants.split(',')]
    for rnd in range(1, args.rounds + 1):
        shift = (rnd - 1) % len(chosen)             # the order rotates each round (a Latin square), so no variant is always first or always last
        for name, build, extra in chosen[shift:] + chosen[:shift]:
            label = '%s-r%d' % (name, rnd)
            for attempt in range(1, 4):
                while not display_ok():
                    print('DISPLAY BAD, waiting', time.strftime('%H:%M:%S'), flush=True)
                    time.sleep(10)
                result = perf.measure(out, label if attempt == 1 else '%s-try%d' % (label, attempt), configs=[*DEV, *extra], seconds=args.seconds, track=args.track, size=size,
                                      engine_bin=str(ROOT / build / 'engine/x86_64-linux/dmengine'), project=str(ROOT / build / 'game.projectc'))
                valid = display_ok()
                frames = result.get('frames', {})
                row = {'variant': name, 'round': rnd, 'attempt': attempt, 'valid': valid, 'avg_fps': frames.get('avg_fps'), 'p50_ms': frames.get('median_frametime_ms'),
                       'p95_ms': frames.get('p95_ms_median_of_windows'), 'p99_ms': frames.get('p99_ms_median_of_windows'), 'max_ms': frames.get('max_frame_ms'),
                       'windows': frames.get('windows'), 'cpu_cores_total': result.get('cpu_cores_total'), 'cpu_cores_main': result.get('cpu_cores_main_thread'),
                       'hud_cost_us': hud_cost(out, label if attempt == 1 else '%s-try%d' % (label, attempt)),
                       'window_max_ms': [r['max_ms'] for r in perf.perf_windows(result_log(out, label if attempt == 1 else '%s-try%d' % (label, attempt)), 0, 1e12)][-args.seconds // 5:],
                       'gfx_busy_pct': (result.get('gpu') or {}).get('engine_gfx_busy_pct') if isinstance(result.get('gpu'), dict) else None}
                print(json.dumps(row), flush=True)
                if valid:
                    rows.append(row)
                    break
    write_json(out / 'ab.json', rows)
    print('AB DONE', len(rows), 'valid runs')


if __name__ == '__main__':
    main()
