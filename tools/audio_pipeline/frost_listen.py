#!/usr/bin/env python3
"""S4-26: the listening set of Frostfire Run, before and after, cut from the recordings of tools/audio_pipeline/world_mix.py.

  frost_listen.py --before-bed DIR --after-bed DIR --before-lap DIR --after-lap DIR [--before-snow-bed DIR --after-snow-bed DIR] --out DIR

Two groups, each with ONE gain for all its files (the loudest peak of the group lands on -3 dBFS), so the pairs keep their levels:
  wind_*   the ambience alone (mode `bed`, the bed is the only thing audible): the wind of three icy zones, 25 s in the fang, 25 s in the split, 20 s in the descent of Valhalla, cut at the same RACE time from both
           runs (the lap probe is the same lap every time, to about a tenth of a second). Before the wind was one level (a carpet), after it rises and falls (gusts)
  snow_*   the ambience alone in HEAVY SNOW (the weather forced from the start; the wind the weather lifts): 25 s of the fang and 25 s of the split, before (the carpet lifted 2.2 times) and after (gusts, lifted 1.42 times)
  ice_*    the whole mix of one flying lap (mode `lap`): from 3 s before the swish of the frozen lake starts to 9 s after it (before there was no ice sound: the road rolled on)
16-bit WAV. Nothing here touches the game.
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

WIND = (('1_fang', 'fang', 3.0, 25.0), ('2_split', 'split', 3.0, 25.0), ('3_valhalla', 'valhalla', 4.0, 20.0))


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    return {'log': log, 'x': x, 'rate': rate, 't0': meta['ended'] - len(x) / rate, 'beds': wm.parse_beds(log)}


def epoch_of(run, race):
    near = min(run['beds'], key=lambda b: abs(b['race'] - race))
    return near['epoch'] + (race - near['race'])


def zone_entry(run, zone):
    row = next((b for b in run['beds'] if b['zone'] == zone), None)
    return None if row is None else row['race']


def first_swish(run, floor=.05):
    """The race time of the first AUDIO_GROUND line whose swish loop is above the floor (the line follows the AUDIO_BED line of the same second)."""
    last = None
    for line in run['log'].splitlines():
        m = re.match(r'.*AUDIO_BED ([\d.]+),([\d.]+),', line)
        if m:
            last = float(m[2])
            continue
        m = re.search(r'AUDIO_GROUND .*? swish=([\d.]+)', line)
        if m and last is not None and float(m[1]) > floor:
            return last
    return None


def cut(run, race, pre, post):
    epoch = epoch_of(run, race)
    a = int(max(0.0, epoch - run['t0'] - pre) * run['rate'])
    b = min(len(run['x']), int((epoch - run['t0'] + post) * run['rate']))
    return run['x'][a:b]


def build(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    runs = {k: load(getattr(args, k)) for k in ('before_bed', 'after_bed', 'before_lap', 'after_lap')}
    if args.before_snow_bed and args.after_snow_bed:
        runs['before_snow'], runs['after_snow'] = load(args.before_snow_bed), load(args.after_snow_bed)
    groups = {'wind': [], 'snow': [], 'ice': []}
    for stem, zone, skip, length in WIND:
        race = zone_entry(runs['after_bed'], zone)
        if race is None:
            continue
        groups['wind'].append((stem, race + skip, cut(runs['before_bed'], race + skip, 0, length), cut(runs['after_bed'], race + skip, 0, length), runs['after_bed']['rate'], zone))
    if 'after_snow' in runs:
        for stem, zone, skip, length in (('4_fang_blizzard', 'fang', 3.0, 25.0), ('5_split_blizzard', 'split', 3.0, 25.0)):
            race = zone_entry(runs['after_snow'], zone)
            if race is not None:
                groups['snow'].append((stem, race + skip, cut(runs['before_snow'], race + skip, 0, length), cut(runs['after_snow'], race + skip, 0, length), runs['after_snow']['rate'], zone))
    race = first_swish(runs['after_lap'])
    if race is not None:
        groups['ice'].append(('6_ice_lake', race, cut(runs['before_lap'], race, 3.0, 9.0), cut(runs['after_lap'], race, 3.0, 9.0), runs['after_lap']['rate'], 'fang (the frozen lake)'))
    report = {'groups': {}}
    for name, items in groups.items():
        if not items:
            continue
        peak = max(float(np.abs(c).max()) for _, _, b, a, _, _ in items for c in (b, a) if len(c))
        gain = 10 ** (-3.0 / 20) / peak
        report['groups'][name] = {'common_gain_db': round(20 * np.log10(gain), 1), 'pieces': []}
        for stem, race, b, a, rate, zone in items:
            for which, clip in (('before', b), ('after', a)):
                fname = '%s_%s.wav' % (stem, which)
                sf.write(str(out / fname), clip * gain, rate, subtype='PCM_16')
            report['groups'][name]['pieces'].append({'name': stem, 'zone': zone, 'race_s': round(race, 1), 'seconds': round(len(a) / rate, 1), 'files': [stem + '_before.wav', stem + '_after.wav']})
    (out / 'listen_frost.json').write_text(json.dumps(report, indent=1) + '\n')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    for k in ('before-bed', 'after-bed', 'before-lap', 'after-lap', 'out'):
        ap.add_argument('--' + k, required=True)
    ap.add_argument('--before-snow-bed')
    ap.add_argument('--after-snow-bed')
    report = build(ap.parse_args(argv))
    for name, g in report['groups'].items():
        print('%s: %d pieces, common gain %+.1f dB: %s' % (name, len(g['pieces']), g['common_gain_db'], ', '.join('%s at %.1f s' % (p['name'], p['race_s']) for p in g['pieces'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
