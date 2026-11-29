#!/usr/bin/env python3
"""S4-19: the contact streams of real engine runs (collisions, wall presses, scrapes), cut into the fixtures of the contact test.

With `racing.audio_state=1` (the dev switch of the recorder, never in a release) game/core/audio/session.lua prints one AUDIO_CONTACT line for EVERY contact event the bus carries, of every kart:

    AUDIO_CONTACT <race clock>,<event>,<driver>,<kind>,<contact id>,<impact speed>,<tangent speed>,<other kart>,<driver's speed>,<road node>,<normal x>,<normal z>

`surface_trials.py run <track> <out> --contacts` produces them from scripted drives (a wall press, a graze, a weave), `RIFF_AUDIO_STATE=1 ./tools/defold audio-smoke` from a whole race.
`cut` turns such a log into a compact CSV the Lua test replays (tests/audio_contact.lua):

    t,event,driver,kind,contact,impact,tangent,other,speed,node

`event` is `w` (wall_contact), `s` (significant_collision) or `h` (hazard_hit), `kind` is `b` (barrier), `k` (kart) or `h` (hazard; the contact column is the hazard's id); the contact id is shortened to what a sound needs: `wall123`, `landmark_cut_crate_1_body`,
`kart:1:3`. The normal is not kept (no sound reads it). `stats` prints what a stream holds (the numbers of the doc: events, episodes, ids).

    contact_stream.py cut <engine.log> <out.csv> [--from SECONDS --to SECONDS]
    contact_stream.py stats <file.csv|engine.log> ...
"""
import argparse
import csv
import re
import sys
from collections import Counter
from pathlib import Path

HEAD = ['t', 'event', 'driver', 'kind', 'contact', 'impact', 'tangent', 'other', 'speed', 'node']
LINE = re.compile(r'AUDIO_CONTACT (.+)$')


def short(contact):
    match = re.search(r'/circuit/([^\]]+)\]', contact)
    return match.group(1) if match else contact


def parse_log(path):
    return parse_log_text(Path(path).read_text(errors='replace'))


def parse_log_text(log):
    rows = []
    for text in log.splitlines():
        match = LINE.search(text)
        if not match:
            continue
        p = match.group(1).strip().split(',')
        if len(p) != 12:
            continue
        rows.append({'t': float(p[0]), 'event': {'wall_contact': 'w', 'hazard_hit': 'h'}.get(p[1], 's'), 'driver': int(p[2]), 'kind': {'kart': 'k', 'hazard': 'h'}.get(p[3], 'b'), 'contact': short(p[4]),
                     'impact': float(p[5]), 'tangent': float(p[6]), 'other': p[7], 'speed': float(p[8]), 'node': p[9]})
    return rows


def read_csv(path):
    with open(path, newline='') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        for key in ('t', 'impact', 'tangent', 'speed'):
            row[key] = float(row[key])
        row['driver'] = int(row['driver'])
    return rows


def episodes(rows, gap=.12):
    """Presses of one driver against walls: runs of wall_contact events with no silence of `gap` s."""
    out, last = {}, {}
    for row in rows:
        if row['event'] != 'w' or row['kind'] != 'b':
            continue
        d = row['driver']
        if d not in last or row['t'] - last[d] > gap:
            out.setdefault(d, []).append({'t0': row['t'], 'n': 0, 'ids': Counter(), 'first': row['impact'], 'tangent': 0.0})
        e = out[d][-1]
        e['n'] += 1
        e['ids'][row['contact']] += 1
        e['t1'] = row['t']
        e['tangent'] = max(e['tangent'], row['tangent'])
        last[d] = row['t']
    return out


def stats(rows):
    kinds = Counter((r['event'], r['kind'], 'own' if r['driver'] == 1 else 'rival') for r in rows)
    print('  events %d: %s' % (len(rows), dict(kinds)))
    for d, eps in sorted(episodes(rows).items()):
        print('  driver %d: %d wall presses, %d events, first impacts %s' % (d, len(eps), sum(e['n'] for e in eps), ' '.join('%.1f' % e['first'] for e in eps[:12])))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='cmd', required=True)
    cut = sub.add_parser('cut')
    cut.add_argument('log')
    cut.add_argument('out')
    cut.add_argument('--from', dest='lo', type=float, default=0)
    cut.add_argument('--to', dest='hi', type=float, default=1e9)
    show = sub.add_parser('stats')
    show.add_argument('files', nargs='+')
    args = parser.parse_args(argv)
    if args.cmd == 'cut':
        rows = [r for r in parse_log(args.log) if args.lo <= r['t'] <= args.hi]
        with open(args.out, 'w', newline='') as handle:
            writer = csv.writer(handle, lineterminator='\n')
            writer.writerow(HEAD)
            for r in rows:
                writer.writerow(['%.3f' % r['t'], r['event'], r['driver'], r['kind'], r['contact'], '%.3f' % r['impact'], '%.2f' % r['tangent'], r['other'], '%.1f' % r['speed'], r['node']])
        print('%s: %d events' % (args.out, len(rows)))
    else:
        for path in args.files:
            print(path)
            stats(parse_log(path) if path.endswith('.log') else read_csv(path))
    return 0


if __name__ == '__main__':
    sys.exit(main())
