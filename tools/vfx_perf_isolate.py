#!/usr/bin/env python3
"""Sprint 3 / AP-22: where does a regression of the before/after benchmark (tools/vfx_baseline.py ab) come from? From the ENGINE'S OWN profiler: the same scenario in the BEFORE tree and in the AFTER tree
(same engine binary, same benchmark module, seed 731, twelve karts, HIGH, uncapped, 1280 x 720) plus ARMS of the AFTER tree with one group of the Sprint 3 effects switched off through the game's own
development switches, four profiler frames per run at fixed RACE seconds (racing.profile_at: the seeded race is the same moment of the same race in every run). The CPU time of the scopes (script update,
models, rigs, particle effects, render list) and of every script component, as medians over all frames of the arm; the deltas against the before arm say which scope grew, the deltas of the arms against
the after arm say which group of effects it is.

  tools/vfx_perf_isolate.py run    --out DIR --before-root DIR --track cathedral_of_ash [--arms before,after,no_arena,no_stage,lod_hard] [--reps 6] [--at 10,14,18,22]
  tools/vfx_perf_isolate.py report --out DIR [--json FILE]

The profiler is switched on in these runs: absolute times are for comparison inside one series (the arms alternate inside one repetition, so a drift of the machine hits all arms alike), not frame-rate claims.
Every engine command runs inside `unshare -rn` (a debug engine's service listens on every interface).
"""
import argparse
import json
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, write_json  # noqa: E402
from vfx_baseline import COMMON, RADEON_ICD, machine_state  # noqa: E402
from vfx_lod_profile import BENCH, parse, foreign_load, SUMMED  # noqa: E402

# the arms: `before` = the baseline tree, everything else the after tree. A switch is read from the game's own development configuration (inert in a release build).
ARMS = {
    'before': None,
    'after': [],
    'no_arena': ['racing.cap_fx_arena_off=1'],      # every atmosphere part of AP-12..AP-17 (arena swell, crowd groups, steam and ash puffs, motes, accents): game/core/environment/depth.lua `part`
    'no_stage': ['racing.cap_stage_off=1'],         # the two AP-18 additions: the pass swell and the banners' flutter (game/core/environment/cheer.lua)
    'lod_hard': ['racing.cap_lod_hard=1'],          # the hard edge of the classed props instead of the soft band of AP-19
    'no_crowd': ['racing.quality_override=crowd=0'],
    'no_fx': ['racing.quality_override=smoke=0,sparks=0,particles=0'],
    'noop_override': ['racing.quality_override=particles=1,smoke=1,sparks=1'],     # CONTROL: the override path with the values the HIGH tier already has
    'no_particles': ['racing.quality_override=particles=0'],    # the start smoke, the confetti, the density of the tyre smoke and of the wheel spray (their field never goes below 0.45)
    'no_sparks': ['racing.quality_override=sparks=0'],          # the contact sparks and the spark emitters
    'no_smoke': ['racing.quality_override=smoke=0'],            # the smoke emitters of fx.lua
}


def run(args):
    out = Path(args.out)
    before_root = Path(args.before_root).resolve()
    arms = args.arms.split(',') if args.arms else list(ARMS)
    results_file = out / 'isolate-results.json'
    results = json.loads(results_file.read_text()) if results_file.exists() and args.resume else []
    done = {(r['track'], r['arm'], r['rep']) for r in results if 'error' not in r}
    for rep in range(1, args.reps + 1):
        for arm in (arms if rep % 2 else arms[::-1]):
            if (args.track, arm, rep) in done:
                continue
            if not machine_state()['screen_ok']:
                raise Blocked('screen locked')
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=' + args.track, 'racing.profile_dump=1', *COMMON, *BENCH, 'racing.profile_at=' + args.at]
            configs = ['%s=%s' % kv for kv in dict(c.split('=', 1) for c in configs).items()]
            project = before_root / 'build/default/game.projectc' if arm == 'before' else ROOT / 'build/default/game.projectc'
            configs += ARMS[arm] or []
            row = dict(track=args.track, arm=arm, rep=rep, machine=foreign_load(), project=str(project))
            try:
                with Engine(out / 'raw' / ('%s_%s_r%d' % (args.track, arm, rep)), configs=configs, size=(1280, 720), project=project,
                            env={'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD}) as engine:         # the loader sees the Radeon's driver only (see tools/vfx_baseline.py nvidia_probe_safe)
                    deadline = time.time() + 200
                    while engine.alive() and time.time() < deadline:
                        time.sleep(.5)
                    row['frames'] = parse(engine.log())
            except Exception as error:  # noqa: BLE001
                row['error'] = repr(error)
            results.append(row)
            print(args.track, arm, rep, len(row.get('frames', [])), 'frames', row.get('error', ''), flush=True)
            write_json(results_file, results)


def med(values):
    return round(statistics.median(values), 3) if values else None


def summarise(results):
    arms = {}
    for r in results:
        if 'error' in r:
            continue
        cell = arms.setdefault(r['arm'], {'frames': [], 'runs': 0, 'load1': []})
        cell['frames'].extend(r['frames'])
        cell['runs'] += 1
        cell['load1'].append(r['machine']['load1'])
    rows = {}
    for arm, cell in arms.items():
        frames = cell['frames']
        row = dict(arm=arm, runs=cell['runs'], frames=len(frames), load1=med(cell['load1']))
        for name in SUMMED:
            row['ms_' + name] = med([f['scopes'][name] for f in frames if name in f['scopes']])
        names = {n for f in frames for n in f['scripts']}
        row['scripts'] = {n: med([f['scripts'].get(n, 0.0) for f in frames]) for n in names}
        counters = {}
        for f in frames:
            for k, v in f['counters'].items():
                counters.setdefault(k, []).append(v)
        row['counters'] = {k: max(v) for k, v in counters.items()}
        rows[arm] = row
    return rows


def report(args):
    results = json.loads((Path(args.out) / 'isolate-results.json').read_text())
    rows = summarise(results)
    order = [a for a in ARMS if a in rows]
    cols = [('Step', 'ms_Step'), ('Sim', 'ms_Sim'), ('script', 'ms_scriptc'), ('model', 'ms_modelc'), ('rig', 'ms_RigUpdate'), ('part', 'ms_particlefxc'), ('draw', 'ms_DrawRenderList')]
    print('%-9s %4s %4s %6s ' % ('arm', 'runs', 'frms', 'load1') + ' '.join('%8s' % c[0] for c in cols))
    for arm in order:
        r = rows[arm]
        print('%-9s %4d %4d %6s ' % (arm, r['runs'], r['frames'], r['load1']) + ' '.join('%8s' % ('-' if r[k] is None else '%.3f' % r[k]) for _, k in cols))
    base = rows.get('before')
    if base:
        print('\nDelta against the before arm (ms per frame, median of the frames of the arm):')
        for arm in order:
            if arm == 'before':
                continue
            r = rows[arm]
            print('%-9s          ' % arm + ' '.join('%8s' % ('-' if r[k] is None or base[k] is None else '%+.3f' % (r[k] - base[k])) for _, k in cols))
        after = rows.get('after')
        if after:
            print('\nThe script components that grew most from before to after (ms per frame, median):')
            names = set(base['scripts']) | set(after['scripts'])
            diff = sorted(((after['scripts'].get(n, 0.0) - base['scripts'].get(n, 0.0), n, base['scripts'].get(n, 0.0), after['scripts'].get(n, 0.0)) for n in names), reverse=True)
            for d, n, b, a in diff[:10]:
                print('  %+.3f  %-60s before %.3f  after %.3f' % (d, n, b, a))
    if args.json:
        write_json(Path(args.json), rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('run')
    p.add_argument('--out', required=True)
    p.add_argument('--before-root', required=True)
    p.add_argument('--track', required=True)
    p.add_argument('--arms')
    p.add_argument('--reps', type=int, default=6)
    p.add_argument('--at', default='10,14,18,22')
    p.add_argument('--resume', action='store_true')
    p = sub.add_parser('report')
    p.add_argument('--out', required=True)
    p.add_argument('--json')
    args = parser.parse_args()
    try:
        if args.command == 'run':
            ensure_private_netns([sys.executable, *sys.argv])
        {'run': run, 'report': report}[args.command](args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
