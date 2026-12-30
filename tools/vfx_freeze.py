#!/usr/bin/env python3
"""Sprint 3 / AP-23: the gameplay freeze, proven three ways against the sprint's base commit (default f4e953f).

  tools/vfx_freeze.py static   [--base SHA] [--out FILE]
      which files of the sprint touch a protected area (kart physics, race flow, AI/rivalry, weather, pit strategy, results, championship, Riff Rewind, audio/music, input, game.project)
      and why each one is allowed (a named exception) or is a finding.
  tools/vfx_freeze.py headless [--base SHA] --out DIR [--tracks a,b] [--scenarios dry,weather,finish] [--seconds N] [--jobs N]
      tools/vfx_freeze_hash.lua in three arms: BASE tree (git archive), HEAD with the presentation stack off, HEAD with the whole presentation stack on (vfx=1). Per race second one digest per
      top-level key of the session; the arms must agree on every key except the two the sprint owns (`cheer` = the arena swell, `bus` = how many listeners the bus has).
  tools/vfx_freeze.py compare  --a LOG --b LOG        compare two hash logs (what `headless` does for each pair)
  tools/vfx_freeze.py engine   [--base SHA] --out DIR [--tracks a,b] [--seconds N]
      the REAL engine (same binary for both trees, seed 731, 12 karts, autoplay) in the BASE tree and in HEAD with racing.cap_log=1; the 10 Hz kart rows (distance, lateral, speed, flags, position, pit
      state, tyre condition) and the bus events are compared by race second.

Reading is all it does: the trees are copies under build/ap23, nothing of the game is written.
"""
import argparse
import concurrent.futures
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE_DEFAULT = 'f4e953f'
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
OWNED_KEYS = {'cheer', 'stands', 'bus', 'all'}        # what the presentation adds to a race session: the swell (session.cheer), what the spectators' shader reads (session.stands) and the bus listeners; `all` is the digest over everything

# areas the sprint must not change functionally (AGENTS.md / the package's gameplay freeze)
PROTECTED = [
    ('physics', ('game/core/kart/', 'game/main/runtime.lua', 'game/core/track/')),
    ('race flow', ('game/core/race/', 'game/core/session.lua', 'game/core/scoring/', 'game/core/results/', 'game/core/progression/')),
    ('AI / rivalry', ('game/core/ai/', 'game/content/foundation/ai.', 'game/content/foundation/personalities.', 'game/content/foundation/difficulties.', 'game/content/foundation/rivalry.')),
    ('weather / tyres', ('game/core/weather/', 'game/content/foundation/weather.', 'game/core/pit/', 'game/content/foundation/pitstop.')),
    ('championship / results', ('game/core/championship/', 'game/content/foundation/championships.', 'game/content/foundation/results.', 'game/content/foundation/scoring.', 'game/content/foundation/progression.')),
    ('Riff Rewind', ('game/core/rewind/', 'game/main/rewind.lua')),
    ('audio / music', ('game/core/audio/', 'game/core/groove/', 'game/core/remix/', 'game/main/music.sound', 'game/main/audio_probe.lua', 'assets/audio', 'audio-handoff/')),
    ('input / camera / coop', ('game/core/input/', 'game/core/camera/', 'game/core/coop/', 'game/main/controls.input_binding', 'game/main/chase.camera', 'game/main/cameras.lua')),
    ('reactions', ('game/core/reactions/', 'game/content/foundation/reactions.')),
    ('project settings', ('game.project',)),
    ('UI / HUD (Sprint 2)', ('game/ui/', 'game/app/')),
    ('asset pipeline (Sprint 1)', ('tools/blender', 'tools/asset_import', 'assets/source', 'tools/blender_upgrade')),
]
# a protected file that is allowed to differ, with the reason (each one is re-checked by a test or by the hash runs below)
EXCEPTIONS = {
    'game/core/kart/body.script': 'AP-09 follow-up: ADDITIVE payload fields (px,py,pz,nx,nz) on the two barrier events for the sparks; the response below reads none of them (response lines pinned by tests/test_vfx_sparks.py, Bullet collision probe PASS on 5 tracks)',
    'game/core/track/material.lua': 'AP-08 follow-up (owner: "Mach das bitte auch"): a NEW read-only module that names the ground under a kart from rules the track builders already apply; `query.surface` (road / offroad, the one the handling reads) is untouched and no physics, AI, race-flow or pit module requires it (only effects, render, tests and tools do: `git grep core.track.material`); found by AP-24 because the protected list of AP-23 named two files of this directory, the conflict matrix names all of it',
    'game/core/audio/presentation.lua': 'named audio/ but computes the SHADER palette (emissive energy/pulse); read only by life.lua and render/lighting.lua, no audio or music module calls it (checked by `static`, tests/vfx_arena.lua)',
}


def git(*args, cwd=ROOT, text=True):
    return subprocess.run(['git', *args], cwd=cwd, check=True, capture_output=True, text=text).stdout


def classify(path):
    for name, prefixes in PROTECTED:
        if any(path == p or path.startswith(p) for p in prefixes):
            return name
    return None


def static(args):
    base = args.base
    rows = [line.split('\t') for line in git('diff', '--name-status', base, 'HEAD').splitlines()]
    changed = [(r[0], r[-1]) for r in rows]
    protected, exceptions, other = [], [], {}
    for status, path in changed:
        area = classify(path)
        if area:
            (exceptions if path in EXCEPTIONS else protected).append(dict(status=status, path=path, area=area, reason=EXCEPTIONS.get(path)))
        else:
            top = '/'.join(path.split('/')[:2]) if path.startswith(('game/', 'docs/', 'tools/', 'tests/')) else path.split('/')[0]
            other[top] = other.get(top, 0) + 1
    # a CALLER of the exception: who reads game/core/audio/presentation.lua values
    readers = subprocess.run(['grep', '-rln', '--include=*.lua', '--include=*.script', 'audio.presentation', 'game'], cwd=ROOT, capture_output=True, text=True).stdout.split()
    result = dict(base=base, head=git('rev-parse', '--short', 'HEAD').strip(), files_changed=len(changed), protected_changes=protected, allowed_exceptions=exceptions,
                  other_areas=dict(sorted(other.items(), key=lambda kv: -kv[1])), readers_of_audio_presentation=sorted(readers),
                  game_project_changed=any(p == 'game.project' for _, p in changed))
    print('base %s head %s: %d files changed' % (base, result['head'], len(changed)))
    print('PROTECTED areas touched without a named exception: %d' % len(protected))
    for row in protected:
        print('   FINDING %s %s (%s)' % (row['status'], row['path'], row['area']))
    print('named exceptions: %d' % len(exceptions))
    for row in exceptions:
        print('   %s %s: %s' % (row['status'], row['path'], row['reason']))
    print('game.project changed: %s' % result['game_project_changed'])
    print('readers of game/core/audio/presentation.lua: %s' % ', '.join(result['readers_of_audio_presentation']))
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(result, indent=1) + '\n')
    return 0 if not protected and not result['game_project_changed'] else 1


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def tree(base, path):
    """The base commit as a plain directory (git archive; the build output is not needed for the headless runs)."""
    path = Path(path)
    if not (path / 'game').exists():
        path.mkdir(parents=True, exist_ok=True)
        archive = subprocess.Popen(['git', 'archive', base], cwd=ROOT, stdout=subprocess.PIPE)
        subprocess.run(['tar', '-x', '-C', str(path)], stdin=archive.stdout, check=True)
        archive.wait()
    return path


def read_hash_log(path):
    rows, end, static_line = {}, None, None
    for line in Path(path).read_text(errors='replace').splitlines():
        if line.startswith('FREEZE_T'):
            parts = dict(item.split('=', 1) for item in line.split()[1:])
            rows[int(parts['t'])] = parts
        elif line.startswith('FREEZE_END'):
            end = line
        elif line.startswith('FREEZE_STATIC'):
            static_line = line
    return dict(rows=rows, end=end, static=static_line)


def compare_logs(a, b, ignore=OWNED_KEYS):
    """Seconds compared, the keys that differ anywhere (minus `ignore`), the first second they differ, and whether the end lines agree on what the race did."""
    differing, first, seconds = {}, None, 0
    for t in sorted(set(a['rows']) & set(b['rows'])):
        seconds += 1
        for key in (set(a['rows'][t]) | set(b['rows'][t])) - {'t'} - set(ignore):
            if a['rows'][t].get(key) != b['rows'][t].get(key):
                differing.setdefault(key, t)
                first = t if first is None else min(first, t)
    only = sorted(set(a['rows']) ^ set(b['rows']))
    def facts(end):
        m = re.search(r'phase=(\w+) elapsed=([\d.]+) racers=(\d+) laps=(\d+) finished=(\d+) pit_log=(\d+).* bus=\{(.*)\}', end or '')
        return m.groups() if m else None      # (..., the emits of every bus event: what audio, rivalry, damage and the effects were told)
    static_equal = (a['static'] or '').split('digest=')[-1] == (b['static'] or '').split('digest=')[-1]
    return dict(seconds=seconds, differing_keys=differing, first_difference=first, seconds_only_in_one=only[:5], same_facts=facts(a['end']) == facts(b['end']) and facts(a['end']) is not None,
                facts=facts(a['end'])[:6] if facts(a['end']) else None, bus_emits=(facts(a['end']) or [None] * 7)[6], static_equal=static_equal, ok=not differing and not only and static_equal and seconds > 0 and facts(a['end']) == facts(b['end']))


def compare(args):
    result = compare_logs(read_hash_log(args.a), read_hash_log(args.b))
    print(json.dumps(result, indent=1))
    return 0 if result['ok'] else 1


def run_lua(tree_root, track, scenario, seconds, vfx, out, level='warm_up', interval=1):
    cmd = [sys.executable, 'tools/validation/run_lua.py', 'tools/vfx_freeze_hash.lua', track, scenario, str(seconds), 'vfx=%d' % vfx, '731', level, str(interval)]
    started = time.time()
    with open(out, 'w') as handle:
        code = subprocess.run(cmd, cwd=tree_root, stdout=handle, stderr=subprocess.STDOUT).returncode
    return code, time.time() - started


def headless(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    if args.summarize_only:
        return summarize(out, args.tracks.split(',') if args.tracks else TRACKS, args.scenarios.split(','))
    base_tree = tree(args.base, ROOT / ('build/ap23/base-%s' % args.base))
    (base_tree / 'tools').mkdir(exist_ok=True)
    (base_tree / 'tools/vfx_freeze_hash.lua').write_text((ROOT / 'tools/vfx_freeze_hash.lua').read_text())
    tracks = args.tracks.split(',') if args.tracks else TRACKS
    scenarios = args.scenarios.split(',')
    jobs = []
    for track in tracks:
        for scenario in scenarios:
            seconds = args.finish_limit if scenario in ('finish', 'wfinish') else args.seconds
            for arm, root, vfx in (('base', base_tree, 0), ('head', ROOT, 0), ('head_vfx', ROOT, 1)):
                jobs.append((track, scenario, arm, root, seconds, vfx, out / ('%s__%s__%s.log' % (track, scenario, arm))))
    print('%d hash runs, %d at a time' % (len(jobs), args.jobs), flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(run_lua, j[3], j[0], j[1], j[4], j[5], j[6], args.level, args.interval): j for j in jobs}
        for future in concurrent.futures.as_completed(futures):
            j = futures[future]
            code, seconds = future.result()
            print('done %-17s %-8s %-8s exit=%d %.0f s' % (j[0], j[1], j[2], code, seconds), flush=True)
    return summarize(out, tracks, scenarios)


# the keys a pair may differ in: BASE against HEAD (the presentation stack is not bound in either) must not differ in anything, not even in the listeners of the bus; HEAD against HEAD with the whole
# stack on may differ only in what the sprint itself adds to a race session: the arena's swell and the listeners of its own
PAIRS = (('base vs head', 'base', 'head', {'all'}), ('head vs head+effects', 'head', 'head_vfx', OWNED_KEYS))


def summarize(out, tracks, scenarios):
    out = Path(out)
    summary, failed = [], 0
    for track in tracks:
        for scenario in scenarios:
            logs = {arm: read_hash_log(out / ('%s__%s__%s.log' % (track, scenario, arm))) for arm in ('base', 'head', 'head_vfx')}
            for label, a, b, ignore in PAIRS:
                result = compare_logs(logs[a], logs[b], ignore)
                result.update(track=track, scenario=scenario, pair=label)
                summary.append(result)
                failed += 0 if result['ok'] else 1
                print('%-17s %-8s %-22s %s  seconds=%d differing=%s facts=%s' % (track, scenario, label, 'PASS' if result['ok'] else 'FAIL', result['seconds'],
                                                                             sorted(result['differing_keys']) if result['differing_keys'] else '-', result['facts']))
    (out / 'freeze-headless.json').write_text(json.dumps(summary, indent=1) + '\n')
    print('headless freeze: %d comparisons, %d failed' % (len(summary), failed))
    return 0 if not failed else 1


# ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
CAP = re.compile(r'^(CAP|CAPEV) (\{.*\})\s*$')


def logged_names(tree):
    """The bus events the development logger (game/main/devcap.lua LOGGED) of a game tree writes as CAPEV: a newer build may log more (AP-07 added drift_start), and an event the OLDER logger does not write can not be compared."""
    text = (Path(tree) / 'game/main/devcap.lua').read_text()
    match = re.search(r'local LOGGED=\{(.*?)\}', text, re.S)
    return set(re.findall(r'"(\w+)"', match.group(1))) if match else None


def read_cap(log):
    """{race second (10 Hz grid) -> list of kart rows} and the bus events [(t, event, driver)] from an engine log; the wall clock and the frame counter are not part of the race."""
    samples, events = {}, []
    for line in log.splitlines():
        m = CAP.match(line.replace('DEBUG:SCRIPT: ', ''))
        if not m:
            continue
        try:
            data = json.loads(m.group(2))
        except ValueError:
            continue
        if m.group(1) == 'CAP' and data.get('ph') == 'racing':
            samples[round(data['t'], 1)] = data['k']
        elif m.group(1) == 'CAPEV':
            events.append((round(data['t'], 2), data.get('e'), data.get('driver_id') or data.get('d')))
    return samples, events


def event_shift(ea, eb):
    """(same events?, largest time shift in seconds): the events of two runs are the same when every (event, driver) happens equally often; the pairs in time order give the shift (the engine steps with the real frame time, so the same
    event comes a frame or two earlier or later in another run)."""
    groups_a, groups_b = {}, {}
    for t, name, driver in ea:
        groups_a.setdefault((name, driver), []).append(t)
    for t, name, driver in eb:
        groups_b.setdefault((name, driver), []).append(t)
    if {k: len(v) for k, v in groups_a.items()} != {k: len(v) for k, v in groups_b.items()}:
        return False, None
    shift = 0.0
    for key, times in groups_a.items():
        shift = max([shift] + [abs(x - y) for x, y in zip(sorted(times), sorted(groups_b[key]))])
    return True, round(shift, 3)


def compare_cap(a, b, until, columns=17, strict_until=3.0, names=None):
    """Kart rows of both runs at the same race second (first `columns` fields: place, laps, distance, lateral, speed, air/drift/boost flags, finished, x, z, y, finish time, pit state/service, tyre condition).
    Two runs of the SAME build are bit-equal only for the first seconds (the engine steps with the real frame time, the A/A control of this package: equal to 14.7 s, then below one metre apart), so the comparison
    reports (1) whether the rows are equal inside the strict window, (2) whether the bus events are the same in the same order at the same race second, and (3) how far the track distance of the karts drifts
    apart after the strict window (median and P95 of the absolute difference): the A/B drift is judged against the A/A drift (`judge_cap`)."""
    sa, ea = a
    sb, eb = b
    common = sorted(t for t in set(sa) & set(sb) if t <= until)
    diff_rows, first, strict_diff = 0, None, 0
    worst = 0.0
    drift = []
    for t in common:
        for ra, rb in zip(sa[t], sb[t]):
            n = min(columns, len(ra), len(rb))
            ra, rb = ra[:n], rb[:n]
            if ra != rb:
                diff_rows += 1
                first = t if first is None else first
                if t <= strict_until:
                    strict_diff += 1
                for x, y in zip(ra, rb):
                    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                        worst = max(worst, abs(x - y))
            if t > strict_until and n > 3:
                drift.append(abs(ra[3] - rb[3]))
    ea = [e for e in ea if e[0] <= until and (names is None or e[1] in names)]
    eb = [e for e in eb if e[0] <= until and (names is None or e[1] in names)]
    drift.sort()
    same_events, shift = event_shift(ea, eb)

    def quantile(q):
        return round(drift[min(len(drift) - 1, int(q * len(drift)))], 3) if drift else None
    return dict(seconds=len(common) / 10.0, rows_compared=len(common) * (len(sa[common[0]]) if common else 0), differing_rows=diff_rows, first_difference=first, max_abs_difference=round(worst, 3),
                strict_window=strict_until, strict_equal=bool(common) and strict_diff == 0, drift_median=quantile(.5), drift_p95=quantile(.95),
                events_a=len(ea), events_b=len(eb), events_equal=same_events, event_shift=shift, ok=bool(common) and diff_rows == 0 and ea == eb)


def judge_cap(ab, controls, floor=1.0, factor=2.0, shift_floor=0.5):
    """The A/B result against the A/A controls of the same track (one dict or a list of them, runs of the SAME build): the old and the new build must agree where two runs of one build agree (the first seconds of
    the race), have the same events (every event of every driver equally often) at the same race second within what two runs of ONE build differ, and drift apart by no more than `factor` times the WORST drift of
    the controls (at least `floor` track-distance units, the width of one kart). One control pair is a poor estimate of the noise (measured here: 0.8 to 2.1 for the same build), so every track has two."""
    aa = list(controls) if isinstance(controls, (list, tuple)) else [controls]
    aa_drift = max((c['drift_p95'] or 0.0) for c in aa)
    aa_shift = max((c['event_shift'] or 0.0) for c in aa)
    allowed = max(floor, factor * aa_drift)
    drift = ab['drift_p95'] or 0.0
    shift_allowed = max(shift_floor, factor * aa_shift)
    shift_ok = ab['event_shift'] is not None and ab['event_shift'] <= shift_allowed
    return dict(ok=bool(ab['strict_equal'] and ab['events_equal'] and shift_ok and drift <= allowed), strict_equal=ab['strict_equal'], events_equal=ab['events_equal'], event_shift_ab=ab['event_shift'],
                event_shift_aa=aa_shift, shift_allowed=round(shift_allowed, 3), drift_p95_ab=ab['drift_p95'], drift_p95_aa=aa_drift, allowed=round(allowed, 3), controls=len(aa),
                aa_strict_equal=all(c['strict_equal'] for c in aa), aa_events_equal=all(c['events_equal'] for c in aa))


def wait_unlocked(machine_state, limit=7200):
    """A locked screen throttles the nested display to 1 fps: wait (do not fail) until the desktop is unlocked again."""
    started = time.time()
    announced = False
    while not machine_state()['screen_ok']:
        if time.time() - started > limit:
            raise RuntimeError('screen stayed locked for %d s' % limit)
        if not announced:
            print('screen locked, waiting for the unlock ...', flush=True)
            announced = True
        time.sleep(15)


def engine(args):
    sys.path.insert(0, str(ROOT / 'tools'))
    from dev_lib.common import Blocked, Engine, ensure_private_netns   # noqa: E402
    from vfx_baseline import RADEON_ICD, machine_state          # noqa: E402
    ensure_private_netns([sys.executable, *sys.argv])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    base_tree = ROOT / 'build/ap22/before' if args.base_tree is None else Path(args.base_tree)
    tracks = args.tracks.split(',') if args.tracks else TRACKS
    summary = []
    for track in tracks:
        runs = {}
        projects = {'base': base_tree / 'build/default/game.projectc', 'head': ROOT / 'build/default/game.projectc', 'head2': ROOT / 'build/default/game.projectc', 'head3': ROOT / 'build/default/game.projectc'}
        for arm in args.arms.split(','):
            project = projects[arm]
            cached = out / ('%s_%s.cap.json' % (track, arm))
            if cached.exists() and args.reuse:
                data = json.loads(cached.read_text())
                runs[arm] = ({float(k): v for k, v in data['samples'].items()}, [tuple(e) for e in data['events']])
                print('reused', cached.name, flush=True)
                continue
            wait_unlocked(machine_state)
            configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=' + track, 'racing.race_seed=731', 'racing.difficulty=headliner', 'racing.cap_log=1', 'racing.weather=off',
                       'racing.music_enabled=0', 'racing.unlock_all=1', 'racing.preferences=dev-freeze-' + arm, 'display.fullscreen=0', 'sound.device=null']
            with Engine(out / ('%s_%s' % (track, arm)), configs=configs, size=(1280, 720), project=project, env={'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD}) as eng:
                deadline = time.time() + args.seconds * 4 + 120
                while eng.alive() and time.time() < deadline:
                    samples, _ = read_cap(eng.log())
                    if samples and max(samples) >= args.seconds:
                        break
                    time.sleep(2)
                log = eng.log()
            runs[arm] = read_cap(log)
            (out / ('%s_%s.cap.json' % (track, arm))).write_text(json.dumps(dict(samples={str(k): v for k, v in runs[arm][0].items()}, events=runs[arm][1])))
        names = logged_names(base_tree)
        ab = compare_cap(runs['base'], runs['head'], args.seconds, names=names)
        aa = [compare_cap(runs['head'], runs['head2'], args.seconds, names=names)]
        if 'head3' in runs:
            aa.append(compare_cap(runs['head2'], runs['head3'], args.seconds, names=names))
        result = judge_cap(ab, aa)
        result.update(track=track, ab=ab, aa=aa)
        summary.append(result)
        print('%-17s %s  strict(<=%.0f s) equal=%s events equal=%s shift A/B %s vs A/A %s (allowed %s)  drift P95 A/B %s vs A/A %s (allowed %s)  seconds %.1f/%.1f' % (
              track, 'PASS' if result['ok'] else 'FAIL', ab['strict_window'], result['strict_equal'], result['events_equal'], result['event_shift_ab'], result['event_shift_aa'], result['shift_allowed'],
              result['drift_p95_ab'], result['drift_p95_aa'], result['allowed'], ab['seconds'], min(c['seconds'] for c in aa)), flush=True)
    (out / 'freeze-engine.json').write_text(json.dumps(summary, indent=1) + '\n')
    return 0 if all(r['ok'] for r in summary) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    p = sub.add_parser('static');p.add_argument('--base', default=BASE_DEFAULT);p.add_argument('--out')
    p = sub.add_parser('headless');p.add_argument('--base', default=BASE_DEFAULT);p.add_argument('--out', required=True);p.add_argument('--tracks');p.add_argument('--scenarios', default='dry,weather,finish')
    p.add_argument('--seconds', type=int, default=120);p.add_argument('--finish-limit', type=int, default=700);p.add_argument('--jobs', type=int, default=6);p.add_argument('--summarize-only', action='store_true');p.add_argument('--level', default='warm_up');p.add_argument('--interval', type=int, default=1)
    p = sub.add_parser('compare');p.add_argument('--a', required=True);p.add_argument('--b', required=True)
    p = sub.add_parser('engine');p.add_argument('--base', default=BASE_DEFAULT);p.add_argument('--base-tree');p.add_argument('--out', required=True);p.add_argument('--tracks');p.add_argument('--seconds', type=int, default=100);p.add_argument('--arms', default='base,head,head2,head3');p.add_argument('--reuse', action='store_true')
    args = parser.parse_args()
    return {'static': static, 'headless': headless, 'compare': compare, 'engine': engine}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
