#!/usr/bin/env python3
"""The race as the person at the controls would feel it: tables from ai_matrix runs made with a ghost (tests/ai_race.lua `ghost`).

Not part of ./tools/validate. Read-only over build/evidence/calibration/<tag>/races.jsonl.

  python3 tools/validation/ai_feel.py base_fast base_h0 base_h14 base_h27 [--difficulty headliner,legendary_set] [--by-track]
  python3 tools/validation/ai_feel.py --compare base_h14 new_h14

The ghost is a mistake-free reference driver (`ghost_scale` > 1 is a player FASTER than the reference, for example on a fast kart, < 1 slower), not a recording of a
human. Columns (means over the races of the row):
  pos / win / podium  the ghost's finish
  tail 1.5 s          share of the race time with a kart within 1.5 s behind the ghost ("somebody on my bumper")
  tail 0.6 s          the same within 0.6 s (a real attack is coming)
  lead tail           the same 1.5 s share, only while the ghost leads the race
  mean gap            mean time gap to the nearest kart behind (s, capped at 10)
  chances /race       errors (a driver's slip) made by a kart that is 4..60 m ahead of the ghost: what a player can use
  lost / gained       places the ghost loses / gains per race (sampled every 0.25 s)
  AI tight            share of cars with another car within 0.8 s ahead at the gates (the AI's own pack density)
"""
import argparse, collections, json, os, statistics as st, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(os.environ.get('CAL_OUT') or ROOT / 'build' / 'evidence' / 'calibration')
LEVELS = ['warm_up', 'opening_act', 'headliner', 'encore', 'legendary_set']


def load(tag):
    path = OUT / tag / 'races.jsonl'
    return [json.loads(l) for l in path.read_text().splitlines() if l.strip()] if path.exists() else []


def mean(xs):
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else float('nan')


def row_of(races):
    ok = [r for r in races if r.get('finished') and r.get('ghost_feel')]
    if not ok:
        return None
    f = [r['ghost_feel'] for r in ok]
    return dict(n=len(ok), pos=mean([r['ghost_position'] for r in ok]), win=mean([1.0 if r['ghost_position'] == 1 else 0.0 for r in ok]),
                podium=mean([1.0 if r['ghost_position'] <= 3 else 0.0 for r in ok]),
                tail15=mean([x['tail15'] for x in f]), tail06=mean([x['tail06'] for x in f]), lead_tail=mean([x['lead_tail15'] for x in f if x['lead_share'] > 0.02]),
                gap=mean([x['mean_gap'] for x in f]), chances=mean([x['chances'] for x in f]), lost=mean([x['lost'] for x in f]), gained=mean([x['gained'] for x in f]),
                tight=mean([r['metrics'].get('tight_share') for r in ok]), mistakes=mean([r['metrics']['mistakes'] / (r['laps'] * 12) for r in ok]),
                lead=mean([r['ghost_lead'] for r in ok if r.get('ghost_lead') is not None]), gap_finish=mean([r['ghost_gap'] for r in ok]))


def fmt_row(label, d):
    if not d:
        return [label, '-'] + [''] * 11
    return [label, d['n'], '%.1f' % d['pos'], '%.0f%%' % (d['win'] * 100), '%.0f%%' % (d['podium'] * 100), '%.0f%%' % (d['tail15'] * 100), '%.0f%%' % (d['tail06'] * 100),
            '%.0f%%' % (d['lead_tail'] * 100) if d['lead_tail'] == d['lead_tail'] else '-', '%.1f' % d['gap'], '%.1f' % d['chances'], '%.1f / %.1f' % (d['lost'], d['gained']),
            '%.0f%%' % (d['tight'] * 100), '%.2f' % d['mistakes']]


HEAD = ['row', 'n', 'pos', 'win', 'podium', 'tail 1.5 s', 'tail 0.6 s', 'lead tail', 'mean gap', 'chances/race', 'lost / gained', 'AI tight', 'mistakes/lap']


def table(rows, header):
    widths = [max(len(str(h)), *(len(str(r[i])) for r in rows)) if rows else len(str(h)) for i, h in enumerate(header)]
    line = lambda r: '| ' + ' | '.join(str(c).ljust(w) for c, w in zip(r, widths)) + ' |'
    return '\n'.join([line(header), '|' + '|'.join('-' * (w + 2) for w in widths) + '|'] + [line(r) for r in rows])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('tags', nargs='+')
    p.add_argument('--difficulty', default='')
    p.add_argument('--by-track', action='store_true')
    p.add_argument('--compare', action='store_true', help='two tags: print the change of every row')
    a = p.parse_args()
    levels = a.difficulty.split(',') if a.difficulty else LEVELS
    out = []
    data = {t: load(t) for t in a.tags}
    if a.compare and len(a.tags) == 2:
        rows = []
        for lv in levels:
            x, y = (row_of([r for r in data[t] if r['difficulty'] == lv]) for t in a.tags)
            if x and y:
                rows.append([lv] + ['%.1f -> %.1f' % (x['pos'], y['pos']), '%.0f%% -> %.0f%%' % (x['win'] * 100, y['win'] * 100), '%.0f%% -> %.0f%%' % (x['tail15'] * 100, y['tail15'] * 100),
                                   '%.0f%% -> %.0f%%' % (x['tail06'] * 100, y['tail06'] * 100), '%.1f -> %.1f' % (x['chances'], y['chances']),
                                   '%.1f -> %.1f' % (x['lost'], y['lost']), '%.1f -> %.1f' % (x['lead'], y['lead']) if x['lead'] == x['lead'] and y['lead'] == y['lead'] else '-'])
        print(table(rows, ['difficulty', 'pos', 'win', 'tail 1.5 s', 'tail 0.6 s', 'chances', 'places lost', 'win lead (s)']))
        return
    for lv in levels:
        rows = []
        for t in a.tags:
            rows.append(fmt_row(t, row_of([r for r in data[t] if r['difficulty'] == lv])))
        out.append('### %s\n%s' % (lv, table(rows, HEAD)))
        if a.by_track:
            for t in a.tags:
                tr = collections.defaultdict(list)
                for r in data[t]:
                    if r['difficulty'] == lv:
                        tr[r['track']].append(r)
                rows = [fmt_row(k, row_of(v)) for k, v in sorted(tr.items())]
                out.append('%s per track\n%s' % (t, table(rows, HEAD)))
    print('\n\n'.join(out))


if __name__ == '__main__':
    main()
