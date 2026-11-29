#!/usr/bin/env python3
"""S4-25: the listening set of Thunderforge: four moments of one recorded flying lap, before and after the change, cut from the recordings of tools/audio_pipeline/world_mix.py (mode `lap`).

  forge_listen.py --before DIR --after DIR --out DIR [--label lap]

  1_arc          the first warning of the arc in the Lightning Climb (a zap, then the strike 1.5 s later: before, only the warning every other cycle)
  2_steam        the first warning of the first steam jet in the forge (warning and strike 1.0 s apart: before, the strike never sounded)
  3_hammer       the first warning of the first hammer (the creak, then the thud: before, every other creak was missing)
  4_forge_entry  the kart enters the forge (fire, furnace steam and the drone: before, the fire and the drone waited for a voice)

A piece runs from 2 s before the moment to 6 s after it (the entry: 3 s before to 8 s after); before and after of one moment are cut at the same RACE time (the lap probe is the same lap every time, to
about a tenth of a second). ONE gain is applied to every file of the set (the loudest peak lands on -3 dBFS), so the pairs keep their relative levels. 16-bit WAV. Nothing here touches the game.
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402

MOMENTS = (('1_arc', 'arc_climb', 'telegraph'), ('2_steam', 'steam_vent_1', 'telegraph'), ('3_hammer', 'hammer_1', 'telegraph'), ('4_forge_entry', None, None))


def cue_requests(log):
    out = []
    for m in re.finditer(r'AUDIO_CUE (\S+)$', log, re.M):
        f = m[1].split(',')
        out.append({'race': float(f[0]), 'hazard': f[1], 'stage': f[2]})
    return out


def race_to_epoch(beds, race):
    """The wall-clock time of a race time, from the once-a-second AUDIO_BED rows (race clock and wall clock in the same row)."""
    near = min(beds, key=lambda b: abs(b['race'] - race))
    return near['epoch'] + (race - near['race'])


def moments(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    t0 = meta['ended'] - len(x) / rate
    beds = wm.parse_beds(log)
    requests = cue_requests(log)
    out = {}
    for name, hazard, stage in MOMENTS:
        if hazard:
            first = next((r for r in requests if r['hazard'] == hazard and r['stage'] == stage), None)
            race = first['race'] if first else None
            pre, post = 2.0, 6.0
        else:
            entry = next((b for b in beds if b['zone'] == 'forge'), None)
            race = entry['race'] if entry else None
            pre, post = 3.0, 8.0
        if race is None:
            continue
        epoch = race_to_epoch(beds, race)
        a = int(max(0.0, epoch - t0 - pre) * rate)
        b = min(len(x), int((epoch - t0 + post) * rate))
        out[name] = (race, x[a:b], rate)
    return out


def build(before, after, out, label):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sets = {'before': moments(before), 'after': moments(after)}
    names = [n for n, _, _ in MOMENTS if n in sets['before'] and n in sets['after']]
    peak = max(float(np.abs(sets[w][n][1]).max()) for w in sets for n in names)
    gain = 10 ** (-3.0 / 20) / peak
    report = {'label': label, 'common_gain_db': round(20 * np.log10(gain), 1), 'pieces': []}
    for n in names:
        for which in ('before', 'after'):
            race, x, rate = sets[which][n]
            fname = '%s_%s_%s.wav' % (n, label, which)
            sf.write(str(out / fname), x * gain, rate, subtype='PCM_16')
            report['pieces'].append({'file': fname, 'moment': n, 'race_s': round(race, 1), 'seconds': round(len(x) / rate, 1), 'which': which})
    (out / ('listen_%s.json' % label)).write_text(json.dumps(report, indent=1) + '\n')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--label', default='lap')
    args = ap.parse_args(argv)
    report = build(args.before, args.after, args.out, args.label)
    print('%d files, common gain %+.1f dB: %s' % (len(report['pieces']), report['common_gain_db'], ', '.join(sorted({p['moment'] for p in report['pieces']}))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
