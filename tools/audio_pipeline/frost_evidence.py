#!/usr/bin/env python3
"""S4-26: the evidence of Frostfire Run (frostfire_run) from the real engine's logs and recordings (tools/audio_pipeline/world_mix.py capture), one json for the tests.

  frost_evidence.py fixture --run NAME=DIR ... [--loudness NAME ...] [--note TEXT] --out FILE

What it reads that the recording alone does not say:
  wind     for every zone the gain of the wind layers (the sum over the layers with `wind` in their id) once a second from AUDIO_BED, as the voices were set (under the gust since S4-26): minimum, maximum, mean, standard
           deviation, and the share of the seconds within 3 dB (x 0.708) of the zone's own maximum: a carpet is within 3 dB of itself all the time, a gust 24 % of it
  loudness for the runs named with --loudness (the ambience-only bed): the short-term loudness (EBU R128, 3 s windows, once a second) per zone, its minimum, median, maximum and the range from the 10th to the 95th percentile:
           how much a zone moves while the kart is in it
  ice      AUDIO_GROUND prints the gain of the swish loop (`swish=`) once a second: the seconds above 0.05, per zone (the zone of the last AUDIO_BED line), and the largest gain
  and the refusals, leaks, loop balance and loops per zone of forge_evidence.py.
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402
import forge_evidence as fe  # noqa: E402

NEAR_PEAK = 10 ** (-3 / 20)


def wind(log):
    by = collections.defaultdict(list)
    for b in wm.parse_beds(log):
        by[b['zone']].append(sum(gain for sid, (target, gain, running) in b['layers'].items() if 'wind' in sid and running))
    out = {}
    for zone, v in sorted(by.items()):
        v = np.array(v)
        peak = float(v.max())
        out[zone] = {'seconds': len(v), 'min': round(float(v.min()), 3), 'max': round(peak, 3), 'mean': round(float(v.mean()), 3), 'std': round(float(v.std()), 3),
                     'near_peak_share': round(float((v >= peak * NEAR_PEAK).mean()), 3) if peak > 0.02 else None}
    return out


def loudness(folder, log):
    meta = json.loads((Path(folder) / 'capture.json').read_text())
    wav = str(Path(folder) / 'output.wav')
    x, rate = sf.read(wav)
    t0 = meta['ended'] - len(x) / rate
    by = collections.defaultdict(list)
    for b in wm.parse_beds(log):
        start = b['epoch'] - t0
        if start < 0 or start + 3 > len(x) / rate:
            continue
        level, _ = wm.window_loudness(wav, start, 3.0)
        if level is not None and level > -70:
            by[b['zone']].append(level)
    out = {}
    for zone, v in sorted(by.items()):
        out[zone] = {'n': len(v), 'min': round(min(v), 1), 'median': round(float(np.median(v)), 1), 'max': round(max(v), 1), 'range_p10_p95': round(float(np.percentile(v, 95) - np.percentile(v, 10)), 1)}
    allv = [l for v in by.values() for l in v]
    out['_lap'] = {'n': len(allv), 'range_p10_p95': round(float(np.percentile(allv, 95) - np.percentile(allv, 10)), 1)}
    return out


def ice(log):
    zone = None
    seconds = collections.Counter()
    biggest = 0.0
    for line in log.splitlines():
        m = re.search(r'AUDIO_BED [\d.]+,[\d.]+,(\S+?),', line)
        if m:
            zone = m[1]
            continue
        m = re.search(r'AUDIO_GROUND .*? swish=([\d.]+)', line)
        if m:
            g = float(m[1])
            biggest = max(biggest, g)
            if g > .05:
                seconds[zone] += 1
    return {'swish_seconds_by_zone': dict(sorted(seconds.items())), 'swish_seconds': sum(seconds.values()), 'swish_max_gain': round(biggest, 2)}


def weather(log):
    """What weather the run really had: the scenario line of the game (`[WEATHER] scenario=...`) and the largest wet and snow value the ground line printed (global weather, the second number of `wet=` and `snow=`)."""
    line = next((l.split('] ', 1)[1] for l in log.splitlines() if '[WEATHER] scenario=' in l and 'seed=' in l), None)
    wet = snow = hiss = 0.0
    for l in log.splitlines():
        m = re.search(r'AUDIO_GROUND .*? wet=([\d.]+)/([\d.]+) snow=([\d.]+)/([\d.]+) .*?hiss=([\d.]+) swish=([\d.]+)', l)
        if m:
            wet, snow, hiss = max(wet, float(m[2])), max(snow, float(m[4])), max(hiss, float(m[5]))
    return {'scenario': line, 'global_wet_max': wet, 'global_snow_max': snow, 'hiss_max': hiss}


def report(folder, with_loudness=False):
    folder = Path(folder)
    log = (folder / 'engine.log').read_text(errors='replace')
    out = json.loads((folder / 'analysis.json').read_text()) if (folder / 'analysis.json').exists() else {}
    out['weather'] = weather(log)
    out['wind'] = wind(log)
    out['ice'] = ice(log)
    out['loops_per_zone'] = fe.loops_per_zone(log)
    out['leaks'] = fe.leaks(log)
    out['refusals'] = fe.refusals(log)
    out['loop_balance'] = fe.loop_balance(log)
    out['cues'] = fe.cues(log)
    if with_loudness:
        out['loudness'] = loudness(folder, log)
    return out


def build_fixture(runs, loud, out, note):
    doc = {'note': note, 'runs': {}}
    for spec in runs:
        name, folder = spec.split('=', 1)
        doc['runs'][name] = report(folder, name in loud)
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True)
    f.add_argument('--loudness', action='append', default=[])
    f.add_argument('--note', default='S4-26: runs of tools/audio_pipeline/world_mix.py capture on Defold 1.14.1, Frostfire Run')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    doc = build_fixture(args.run, set(args.loudness), args.out, args.note)
    print('%d runs -> %s' % (len(doc['runs']), args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
