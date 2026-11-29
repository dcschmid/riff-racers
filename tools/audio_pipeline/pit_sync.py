#!/usr/bin/env python3
"""S4-21: is the sound of a pit stop in step with what the crew's objects do on the screen? A frame-by-frame check from one engine log.

The log of a run of `pit_stop_run.py` (with the dev probe game/main/contact_probe.lua) carries two kinds of lines for one service of one kart:

  AUDIO_PIT  t,kart,marker,sound,gain,pan,service,state,duration[,granted]     every sound of the service: the race clock of the FIXED step that played it, the marker, the fraction of the service
  PIT_SYNC   t,kart,service,cursor,old_out,old_back,new_out,new_ahead,dev       one line per RENDERED frame of the service: the race clock of that frame, the fraction the frame is drawn at (the clip
             cursor of the first technician) and the positions of the objects of the crew (the old wheel, the spare wheel), and how far they are from what service_motion.sample says for that fraction

A sound is IN STEP when the first rendered frame that is drawn at or after its marker (`cursor >= marker`) is the frame of the sound or at most a few frames after it (the sound is never later than the
picture, and the picture is never more than TOLERANCE_FRAMES behind it). A positive `lag` is the picture behind the sound, in frames of 1/60 s. Because the fixed steps of the audio run before the rendered
frame of the same loop pass, a lag of 0 or 1 frame is the normal case.

  pit_sync.py check ENGINE_LOG [--kart N] [--tolerance 3]         prints the table and the verdict, exit 1 on a sound out of step or an object that disagrees with the picture's function
  pit_sync.py table ENGINE_LOG [--kart N]                         the same table as JSON on stdout
"""
import argparse
import json
import re
import sys
from pathlib import Path

MARKS = {'tool_on_1': .14, 'wheels_off': .28, 'old_down': .50, 'new_at_hub': .56, 'new_seated': .74, 'tool_on_2': .76}
TOLERANCE_FRAMES = 3             # my own limit: 50 ms
DEVIATION_LIMIT = .002           # m: the objects of the crew are where service_motion.sample puts them (to the rounding of the log, 0.1 mm, and a margin)
FRAME = 1 / 60


def parse(log):
    cues, sync = [], []
    for line in log.splitlines():
        m = re.search(r'AUDIO_PIT (\d[^ ]*)$', line)
        if m:
            f = m.group(1).split(',')
            if f[2] in ('request', 'cancel', 'pick'):
                continue
            cues.append({'t': float(f[0]), 'kart': int(f[1]), 'marker': f[2], 'sound': f[3], 'gain': float(f[4]), 'service': float(f[6]), 'duration': float(f[8]), 'granted': (f[9] == 'true') if len(f) > 9 else None})
        m = re.search(r'PIT_SYNC (\d[^ ]*)$', line)
        if m:
            f = [float(x) for x in m.group(1).split(',')]
            sync.append({'t': f[0], 'kart': int(f[1]), 'service': f[2], 'cursor': f[3], 'old_out': f[4], 'old_back': f[5], 'new_out': f[6], 'new_ahead': f[7], 'dev': f[8]})
    return cues, sync


def services(cues, sync, kart):
    """Cut the rows of one kart into services (a service restarts when the fraction falls)."""
    out, current, last = [], None, 0.0
    for row in sorted((r for r in sync if r['kart'] == kart), key=lambda r: r['t']):
        if current is None or row['service'] < last - .2:
            current = {'rows': [], 'cues': []}
            out.append(current)
        current['rows'].append(row)
        last = row['service']
    for service in out:
        a, b = service['rows'][0]['t'], service['rows'][-1]['t']
        service['cues'] = [c for c in cues if c['kart'] == kart and a - .5 <= c['t'] <= b + .5]
    return out


def table(cues, sync, kart):
    result = []
    for n, service in enumerate(services(cues, sync, kart), 1):
        rows = service['rows']
        entry = {'service': n, 'rows': len(rows), 'frames_per_row': round((rows[-1]['t'] - rows[0]['t']) / max(1, len(rows) - 1) / FRAME, 2), 'max_deviation_m': max(r['dev'] for r in rows), 'sounds': []}
        for cue in sorted(service['cues'], key=lambda c: c['t']):
            at = MARKS.get(cue['marker'])
            seen = next((r for r in rows if r['cursor'] >= at), None)
            entry['sounds'].append({'marker': cue['marker'], 'sound': cue['sound'], 'sound_t': cue['t'], 'picture_t': seen['t'] if seen else None, 'lag_frames': round((seen['t'] - cue['t']) / FRAME, 1) if seen else None,
                                    'service_at_sound': cue['service'], 'service_at_picture': seen['cursor'] if seen else None, 'granted': cue['granted']})
        result.append(entry)
    return result


def check(path, kart, tolerance):
    cues, sync = parse(Path(path).read_text(errors='replace'))
    tables = table(cues, sync, kart)
    problems = []
    if not tables:
        problems.append('no service of kart %d in the log (%d PIT_SYNC rows, %d sounds)' % (kart, len(sync), len(cues)))
    for entry in tables:
        print('service %d: %d rendered frames (one per %.2f fixed steps), the objects deviate from service_motion.sample by at most %.4f m' % (entry['service'], entry['rows'], entry['frames_per_row'], entry['max_deviation_m']))
        if entry['max_deviation_m'] > DEVIATION_LIMIT:
            problems.append('service %d: the crew objects deviate %.4f m from the function the markers are read from' % (entry['service'], entry['max_deviation_m']))
        if len(entry['sounds']) != 6:
            problems.append('service %d: %d sounds (six expected)' % (entry['service'], len(entry['sounds'])))
        for s in entry['sounds']:
            print('  %-11s %-18s sound at %8.4f s (service %.4f), picture at %8.4f s (drawn at %.4f): picture %+5.1f frames behind the sound%s' % (s['marker'], s['sound'], s['sound_t'], s['service_at_sound'], s['picture_t'] or 0,
                  s['service_at_picture'] or 0, s['lag_frames'] if s['lag_frames'] is not None else 0, '' if s['granted'] in (None, True) else '  NOT GRANTED'))
            if s['lag_frames'] is None:
                problems.append('service %d: the picture never reached %s' % (entry['service'], s['marker']))
            elif s['lag_frames'] < -.5:
                problems.append('service %d: %s is heard AFTER the picture (%.1f frames)' % (entry['service'], s['marker'], -s['lag_frames']))
            elif s['lag_frames'] > tolerance:
                problems.append('service %d: %s is heard %.1f frames BEFORE the picture (limit %d)' % (entry['service'], s['marker'], s['lag_frames'], tolerance))
            if s['granted'] is False:
                problems.append('service %d: %s was refused by the voice service' % (entry['service'], s['marker']))
    for p in problems:
        print('PROBLEM:', p)
    print('PIT SYNC %s' % ('FAIL' if problems else 'PASS'))
    return 1 if problems else 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('command', choices=['check', 'table'])
    parser.add_argument('log')
    parser.add_argument('--kart', type=int, default=1)
    parser.add_argument('--tolerance', type=int, default=TOLERANCE_FRAMES)
    args = parser.parse_args(argv)
    if args.command == 'table':
        cues, sync = parse(Path(args.log).read_text(errors='replace'))
        print(json.dumps(table(cues, sync, args.kart), indent=1))
        return 0
    return check(args.log, args.kart, args.tolerance)


if __name__ == '__main__':
    sys.exit(main())
