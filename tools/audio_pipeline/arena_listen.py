#!/usr/bin/env python3
"""S4-22: the listening set of the arena: the start, a pass, the last lap and the flag of one recorded race, before and after the change, cut from the recordings of tools/audio_pipeline/world_mix.py.

  arena_listen.py --before DIR --after DIR --out DIR [--label mix|bed]

Both folders are captures (output.wav + engine.log + capture.json). The events are the ones of the arena's swell (world_mix.swell_events, named by the race's own RR_EV lines); a piece runs from 2.5 s before the
rise of the swell to 8 s after it. Before and after of one event are cut at the same race time. ONE gain is applied to every file of the set (the loudest peak of the set lands on -3 dBFS), so the pairs keep their
relative levels; the files are 16-bit WAV at the recording's rate. Nothing here touches the game: a listening aid, not an asset.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402

PRE_S, POST_S = 2.5, 8.0
NAMES = {'go': '1_start', 'pass': '2_pass', 'final_lap': '3_last_lap', 'finish': '4_flag'}


def events_of(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    t0 = meta['ended'] - len(x) / rate
    events = wm.swell_events(wm.parse_cheer(log), wm.race_edges(log))
    return x, rate, t0, events


def pieces(folder):
    """kind -> (start in the recording in seconds, samples) for the first event of every kind found."""
    x, rate, t0, events = events_of(folder)
    out = {}
    for e in events:
        if e['kind'] in out:
            continue
        a = int(max(0.0, e['start_epoch'] - t0 - PRE_S) * rate)
        b = min(len(x), int((e['start_epoch'] - t0 + POST_S) * rate))
        out[e['kind']] = (e['race'], x[a:b], rate)
    return out


def build(before, after, out, label):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sets = {'before': pieces(before), 'after': pieces(after)}
    kinds = sorted(set(sets['before']) & set(sets['after']), key=lambda k: list(NAMES).index(k))
    peak = max(float(np.abs(sets[w][k][1]).max()) for w in sets for k in kinds)
    gain = 10 ** (-3.0 / 20) / peak
    report = {'label': label, 'common_gain_db': round(20 * np.log10(gain), 1), 'pieces': []}
    for k in kinds:
        for which in ('before', 'after'):
            race_s, x, rate = sets[which][k]
            name = '%s_%s_%s.wav' % (NAMES[k], label, which)
            sf.write(str(out / name), x * gain, rate, subtype='PCM_16')
            report['pieces'].append({'file': name, 'event': k, 'race_s': round(race_s, 1), 'seconds': round(len(x) / rate, 1), 'which': which})
    (out / ('listen_%s.json' % label)).write_text(json.dumps(report, indent=1) + '\n')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--label', default='mix')
    args = ap.parse_args(argv)
    report = build(args.before, args.after, args.out, args.label)
    print('%d files, common gain %+.1f dB: %s' % (len(report['pieces']), report['common_gain_db'], ', '.join(sorted({p['event'] for p in report['pieces']}))))
    return 0


if __name__ == '__main__':
    sys.exit(main())
