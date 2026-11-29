#!/usr/bin/env python3
"""S4-25: the evidence of Thunderforge (machine_reign), and since its follow-up of the other metal worlds, from the real engine's logs and recordings (tools/audio_pipeline/world_mix.py capture), one json for the tests.

  forge_evidence.py fixture --run NAME=DIR ... [--before-profile FILE] --out FILE

What the log says that the recording cannot:
  loops_per_zone  for every zone the most loops (running layers plus running emitter voices) of any second after the fade, and the median
  leaks           rows where a layer whose target is 0 still runs, 6 s after the player entered a zone (a fade of 1.1 s needs 5.3 s to fall under the threshold): a loop that stays behind
  refusals        the voice registry's counters at the end of the run (no_bank / paused / same_sound / category_full / no_component) and the sounds refused most; and per zone the category_full refusals between two debug lines
  cues            the requests of the hazard cues by hazard and stage and, when the build says it (the sixth field of AUDIO_CUE), how many of them really started
  loop_balance    loops started minus loops ended against the loops the registry counts: equal means nothing leaked
  restart         for the restart run: the voices in the registry before every retry (arena_evidence.restart)
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402
import arena_evidence  # noqa: E402

LEAK_AFTER_S = 6.0
REASONS = ('no_bank', 'paused', 'same_sound', 'category_full', 'no_component')


def zone_runs(rows):
    runs = []
    for r in rows:
        if runs and runs[-1][0] == r['zone'] and r['epoch'] - runs[-1][1][-1]['epoch'] < 3:
            runs[-1][1].append(r)
        else:
            runs.append((r['zone'], [r]))
    return runs


def loops_per_zone(log):
    out = collections.defaultdict(list)
    for zone, rows in zone_runs(wm.parse_beds(log)):
        for r in rows:
            if r['epoch'] - rows[0]['epoch'] < wm.SETTLE_S:
                continue
            n = sum(1 for _, (_, gain, running) in r['layers'].items() if running and gain > .008) + sum(1 for _, _, running in r['emitters'] if running)
            out[zone].append(n)
    return {z: {'max': max(v), 'median': sorted(v)[len(v) // 2], 'seconds': len(v)} for z, v in sorted(out.items())}


def leaks(log):
    checked = leaked = 0
    examples = []
    for zone, rows in zone_runs(wm.parse_beds(log)):
        for r in rows:
            if r['epoch'] - rows[0]['epoch'] < LEAK_AFTER_S:
                continue
            checked += 1
            stray = sorted(sid for sid, (target, gain, running) in r['layers'].items() if target == 0 and running and gain > .008)
            if stray:
                leaked += 1
                if len(examples) < 5:
                    examples.append({'zone': zone, 'layers': stray})
    return {'rows_checked': checked, 'rows_with_a_leak': leaked, 'examples': examples}


def debug_rows(log):
    rows = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_DEBUG .*?zone=(\S+) voices=(\d+) loops=(\d+) .*?loop_started=(\d+) loop_ended=(\d+) .*?denied=(\d+(?:/\d+){4})(?: denied_top=(.*))?$', line)
        if m:
            rows.append({'zone': m[1], 'voices': int(m[2]), 'loops': int(m[3]), 'loop_started': int(m[4]), 'loop_ended': int(m[5]),
                         'denied': dict(zip(REASONS, (int(v) for v in m[6].split('/')))), 'top': (m[7] or '').strip()})
    return rows


def refusals(log):
    rows = debug_rows(log)
    if not rows:
        return {}
    by_zone = collections.Counter()
    for a, b in zip(rows, rows[1:]):
        by_zone[b['zone']] += b['denied']['category_full'] - a['denied']['category_full']
    return {'final': rows[-1]['denied'], 'top': rows[-1]['top'], 'category_full_by_zone': {z: n for z, n in sorted(by_zone.items()) if n}, 'voices_peak_sampled': max(r['voices'] for r in rows),
            'loops_peak_sampled': max(r['loops'] for r in rows)}


def loop_balance(log):
    rows = debug_rows(log)
    return {'samples': len(rows), 'unbalanced': sum(1 for r in rows if r['loop_started'] - r['loop_ended'] != r['loops']),
            'final': {'started': rows[-1]['loop_started'], 'ended': rows[-1]['loop_ended'], 'loops': rows[-1]['loops']} if rows else None}


def cues(log):
    by = collections.Counter()
    started = collections.Counter()
    for m in re.finditer(r'AUDIO_CUE (\S+)$', log, re.M):
        f = m[1].split(',')
        key = '%s:%s' % (f[1], f[2])
        by[key] += 1
        if len(f) > 5 and f[5] == '1':
            started[key] += 1
    measured = any(len(m[1].split(',')) > 5 for m in re.finditer(r'AUDIO_CUE (\S+)$', log, re.M))
    by_sound = collections.defaultdict(lambda: [0, 0])      # sound (without the bank prefix) -> [requested, started]: the cooldown of a sound swallows by sound, not by hazard
    for m in re.finditer(r'AUDIO_CUE (\S+)$', log, re.M):
        f = m[1].split(',')
        if len(f) > 5:
            by_sound[f[3].replace('mw_', '')][0] += 1
            by_sound[f[3].replace('mw_', '')][1] += f[5] == '1'
    return {'requested': dict(sorted(by.items())), 'requested_total': sum(by.values()), 'started': dict(sorted(started.items())) if measured else None, 'started_total': sum(started.values()) if measured else None,
            'by_sound': {k: v for k, v in sorted(by_sound.items())} if measured else None}


def accents(log):
    by = collections.Counter()
    for m in re.finditer(r'AUDIO_ACCENT \d+\.\d+,\d+\.\d+,(\S+),(\S+),\S+,\S+$', log, re.M):
        by['%s:%s' % (m[1], m[2])] += 1
    return dict(sorted(by.items()))


def build_fixture(runs, out, before_profile=None, note=None):
    doc = {'note': note or 'S4-25: runs of tools/audio_pipeline/world_mix.py capture + analyze (and forge_evidence.py) on Defold 1.14.1, Thunderforge (machine_reign; debug engine, Radeon 890M, seed 731, racing.audio_state=1, OpenAL Soft wave backend, music off). '
                   'before_* = the profile and the code of HEAD b5b25e8, after_* = this package. *_bed = racing.audio_bed_only=1 (only the ambience audible, one flying lap); *_lap = one kart, two laps; *_race = the full race '
                   '(twelve karts, three laps, the AI drives the player); *_restart = three restarts from the pause menu (voice_probe.lua).', 'runs': {}}
    for spec in runs:
        name, folder = spec.split('=', 1)
        folder = Path(folder)
        report = json.loads((folder / 'analysis.json').read_text()) if (folder / 'analysis.json').exists() else {}
        log = (folder / 'engine.log').read_text(errors='replace')
        report['loops_per_zone'] = loops_per_zone(log)
        report['leaks'] = leaks(log)
        report['refusals'] = refusals(log)
        report['loop_balance'] = loop_balance(log)
        report['cues'] = cues(log)
        report['accent_requests'] = accents(log)
        if 'restart' in name:
            report['restart'] = arena_evidence.restart(log)
        doc['runs'][name] = report
    if before_profile:
        doc['before_profile'] = json.loads(Path(before_profile).read_text())
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True)
    f.add_argument('--before-profile', default=None)
    f.add_argument('--out', required=True)
    f.add_argument('--note', default=None, help='the note of the fixture (default: the note of S4-25 on Thunderforge)')
    args = ap.parse_args(argv)
    doc = build_fixture(args.run, args.out, args.before_profile, args.note)
    print('%d runs -> %s' % (len(doc['runs']), args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
