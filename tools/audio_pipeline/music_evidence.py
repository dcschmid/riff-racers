#!/usr/bin/env python3
"""S4-28: the evidence of the music state plan, read from the real engine's logs (tools/audio_pipeline/world_mix.py capture --mode music|musicfield).

  music_evidence.py report DIR                       one run
  music_evidence.py fixture --run NAME=DIR ... --out FILE   the reports of several runs in one json (tests/fixtures/music_state_engine_1_14_1.json)

The lines (dev recorder `racing.audio_state=1`, and the app's own soundtrack probe `racing.music_probe=1`, game/app/music_probe.lua):
  MUSIC_STATE <wall>,<race clock>,<from>,<to>,<reason>,<chase>,<coordinator mode>,<cue>    every change of the plan (game/core/audio/music.lua)
  MUSIC_PROBE_CUE <cue> at=<probe clock>                                                     the cue the coordinator plays changed
  MUSIC_RESPONSE mode=<mode> ... at=<probe clock>                                           the coordinator's mode or its amplify/groove response changed
The plan's lines carry the wall clock, the probe's lines the probe's own clock (the sum of the coordinator's updates): inside one family the differences are exact, across them only the order is.
"""
import argparse
import json
import re
import sys
from pathlib import Path

PRIORITY = {'PRE_RACE': 1, 'RACE': 2, 'CHASE': 3, 'FINAL_LAP': 4, 'FINISH': 5, 'RESULTS': 6, 'VICTORY': 7}


def parse(log):
    plan, cues, modes = [], [], []
    for line in log.splitlines():
        m = re.search(r'MUSIC_STATE (\d+\.\d+),(\d+\.\d+),(\w+),(\w+),([\w ]+),(true|false),(\w+),(\w+)$', line)
        if m:
            plan.append({'wall': float(m[1]), 'race': float(m[2]), 'from': m[3], 'to': m[4], 'why': m[5], 'chase': m[6] == 'true', 'mode': m[7], 'cue': m[8]})
        m = re.search(r'MUSIC_PROBE_CUE (\w+) at=(\d+\.\d+)', line)
        if m:
            cues.append({'cue': m[1], 'at': float(m[2])})
        m = re.search(r'MUSIC_RESPONSE mode=(\w+) amplify=(\w+) groove=(\w+) at=(\d+\.\d+)', line)
        if m:
            modes.append({'mode': m[1], 'at': float(m[4])})
    return plan, cues, modes


def report(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    plan, cues, modes = parse(log)
    out = {'track': meta['track'], 'mode': meta['mode'], 'extra': meta.get('extra', []), 'finished': meta['finished'], 'script_errors': sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l)}
    out['transitions'] = [{'race_s': round(p['race'], 3), 'from': p['from'], 'to': p['to'], 'why': p['why'], 'chase': p['chase'], 'mode': p['mode'], 'cue': p['cue']} for p in plan]
    out['states_seen'] = sorted({p['to'] for p in plan} | {p['from'] for p in plan[:1]}, key=lambda n: PRIORITY.get(n, 0))
    # the chase episodes: length and the gap between two
    episodes, start = [], None
    for p in plan:
        if p['to'] == 'CHASE':
            start = p
        elif p['from'] == 'CHASE' and start:
            episodes.append({'start': start['race'], 'end': p['race'], 'length': round(p['race'] - start['race'], 1), 'ended_by': p['to']})
            start = None
    if start:
        episodes.append({'start': start['race'], 'end': None, 'length': None, 'ended_by': None})
    out['chase_episodes'] = episodes
    ends = [(e['end'], episodes[i + 1]['start']) for i, e in enumerate(episodes[:-1]) if e['end'] is not None]
    out['chase_gaps_s'] = [round(b - a, 1) for a, b in ends]
    # the duel overlay of the last lap: the plan said FINAL_LAP with chase true
    out['chase_into_last_lap'] = any(p['to'] == 'FINAL_LAP' and p['chase'] for p in plan)
    # the hold of the results: wall clock from the flag to VICTORY / RESULTS
    flag = next((p for p in plan if p['to'] == 'FINISH'), None)
    end = next((p for p in plan if p['to'] in ('VICTORY', 'RESULTS')), None)
    out['finish_hold_s'] = round(end['wall'] - flag['wall'], 3) if flag and end else None
    out['results_state'] = end['to'] if end else None
    # the coordinator against the plan: the final-lap cue starts 2 s after the coordinator's mode changed (probe clock), the results music with the flag
    final_mode = next((m for m in modes if m['mode'] == 'final'), None)
    final_cue = next((c for c in cues if c['cue'].endswith('_final_lap')), None)
    out['final_lap_cue'] = final_cue['cue'] if final_cue else None
    out['final_lap_cue_lag_s'] = round(final_cue['at'] - final_mode['at'], 2) if final_cue and final_mode else None
    results_mode = next((m for m in modes if m['mode'] == 'results'), None)
    results_cue = next((c for c in cues if c['cue'] == 'results_main'), None)
    out['results_cue_lag_s'] = round(results_cue['at'] - results_mode['at'], 2) if results_cue and results_mode else None
    out['cue_sequence'] = [c['cue'] for c in cues]
    out['mode_sequence'] = [m['mode'] for i, m in enumerate(modes) if i == 0 or m['mode'] != modes[i - 1]['mode']]
    # the modes the coordinator was in at each state change (the plan prints it): the plan's state against the coordinator's mode at the instant of the change
    out['mode_at_change'] = sorted({(p['to'], p['mode']) for p in plan})
    peaks = [int(m[1]) for m in re.finditer(r'peak_music=(\d+)', log)]
    out['music_voices_peak'] = max(peaks) if peaks else None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('report')
    r.add_argument('folder')
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True, help='NAME=DIR')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'report':
        print(json.dumps(report(args.folder), indent=1, sort_keys=True))
        return 0
    doc = {'schema': 'rr-music-state-engine/1', 'engine': 'Defold 1.14.1 (debug), Vulkan Radeon 890M', 'method': 'world_mix.py capture --mode music (the lap fixture: one moving kart, two laps) and --mode musicfield (twelve karts, the AI drives the player, seven laps, rivalries seeded with racing.rivalry_preset)', 'runs': {}}
    for spec in args.run:
        name, _, folder = spec.partition('=')
        doc['runs'][name] = report(folder)
    Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
