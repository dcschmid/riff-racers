#!/usr/bin/env python3
"""Sprint 5 (S5-35) engine profile of the pit wave of an 11-lap race. Development evidence, not shipped.

Legendary Set, twelve karts, Iron Chorus, seed 731, HIGH, uncapped. The ENGINE's own profiler dumps one frame at each of the given RACE seconds (racing.profile_at: the seeded race is the same
moment in every run), before the AI's tyre services (lap 3 and 4 of 11: about race second 155 to 310), in them and after them. Every dump reports the CPU time of the scopes (script update, rigs,
models, render list, GUI) and the pit state of the field (RIFF_PIT requests and releases counted in the engine log up to that frame). The profiler is on: absolute times are for comparison inside
one series, not frame-rate claims.

    python3 tools/validation/pit_wave_profile.py OUT_DIR --before-root DIR [--reps 2] [--at 60,120,170,190,210,230,250,270,300,340]

Arms alternate inside a repetition (before, after / after, before). `--before-root` is a `git archive` of the baseline commit, built with ./tools/defold build.
Every engine command runs inside `unshare -rn` (a debug engine's service listens on every interface). Output: OUT_DIR/pit-wave-results.json and pit-wave.md.
"""
import argparse
import statistics
import sys
import time
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, write_json  # noqa: E402
from vfx_baseline import RADEON_ICD, SEED, machine_state  # noqa: E402
from vfx_lod_profile import BENCH, parse  # noqa: E402


def pit_counts(log, frame_count):
    """For every PROFILE_FRAME of the log: (requests, releases, services) counted before it."""
    out, req, rel, srv = [], 0, 0, 0
    for line in log.splitlines():
        if 'PROFILE_FRAME' in line:
            out.append((req, rel, srv))
        elif 'RIFF_PIT state=PIT_REQUESTED' in line:
            req += 1
        elif 'RIFF_PIT state=RACING released' in line:
            rel += 1
        elif 'RIFF_PIT service=tyres' in line:
            srv += 1
    return out[:frame_count]


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    before_root = Path(args.before_root).resolve()
    results = []
    for rep in range(1, args.reps + 1):
        for arm in (('before', 'after') if rep % 2 else ('after', 'before')):
            if not machine_state()['screen_ok']:
                raise Blocked('screen locked')
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=iron_chorus', 'racing.profile_dump=1', 'racing.race_seed=' + SEED, 'racing.difficulty=legendary_set',
                       'racing.weather=off', *BENCH, 'racing.profile_at=' + args.at, *args.config]
            configs = ['%s=%s' % kv for kv in dict(c.split('=', 1) for c in configs).items()]
            project = (before_root if arm == 'before' else ROOT) / 'build/default/game.projectc'
            row: dict[str, Any] = dict(arm=arm, rep=rep, project=str(project))
            try:
                with Engine(out / 'raw' / ('%s_r%d' % (arm, rep)), configs=configs, size=(1280, 720), project=project,
                            env={'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD}) as engine:
                    deadline = time.time() + args.timeout
                    while engine.alive() and time.time() < deadline:
                        time.sleep(.5)
                    log = engine.log()
                frames = parse(log)
                for frame, counts in zip(frames, pit_counts(log, len(frames))):
                    frame['pit_requests'], frame['pit_releases'], frame['pit_services'] = counts
                row['frames'] = frames
            except Exception as error:  # noqa: BLE001
                row['error'] = repr(error)
            results.append(row)
            print(arm, rep, len(row.get('frames', [])), 'frames', row.get('error', ''), flush=True)
            write_json(out / 'pit-wave-results.json', results)
    report(out, results)


def report(out, results):
    rows = {}
    for r in results:
        for f in r.get('frames', []):
            rows.setdefault((round(f['race_time'] / 10) * 10, r['arm']), []).append(f)
    lines = ['| race s (rounded) | arm | frames | in pit process (requests - releases, median) | services so far (median) | Step ms | Sim ms | script ms | RigUpdate ms | model ms | guic ms | draw ms |', '|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    for key in sorted(rows):
        fs = rows[key]

        def med(name):
            return statistics.median(f['scopes'].get(name, 0.0) for f in fs)
        busy = statistics.median(f['pit_requests'] - f['pit_releases'] for f in fs)
        lines.append('| %d | %s | %d | %.1f | %.0f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f |' % (key[0], key[1], len(fs), busy, statistics.median(f['pit_services'] for f in fs), med('Step'), med('Sim'),
                                                                                                         med('scriptc'), med('RigUpdate'), med('modelc'), med('guic'), med('DrawRenderList')))
    (out / 'pit-wave.md').write_text('\n'.join(lines) + '\n')
    print('\n'.join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('out')
    parser.add_argument('--before-root', required=True)
    parser.add_argument('--reps', type=int, default=2)
    parser.add_argument('--at', default='60,120,170,190,210,230,250,270,300,340')
    parser.add_argument('--timeout', type=int, default=480)
    parser.add_argument('--config', action='append', default=[], help='an extra engine option, e.g. racing.devtools=1 (RR_EV lines with the tyre damage events); repeatable')
    args = parser.parse_args()
    try:
        ensure_private_netns([sys.executable, *sys.argv])
        run(args)
    except Blocked as blocked:
        print('BLOCKED:', blocked)
        sys.exit(2)


if __name__ == '__main__':
    main()
