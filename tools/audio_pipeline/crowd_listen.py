#!/usr/bin/env python3
"""S4-27: the listening set of the crowd's answer: the start, the last lap and the flag of one recorded race per track, WITHOUT the answer (`racing.audio_crowd=0`) and WITH it, cut from the recordings of
tools/audio_pipeline/world_mix.py capture --mode race.

  crowd_listen.py --track NAME=AFTER_DIR:BEFORE_DIR ... --out DIR

A piece runs from 2.5 s before the race's own edge (the RR_EV lines of the engine log: the phase `racing`, the first human kart's lap before the last, its flag) to 8 s after it. Before and after of one
edge are cut at the same recording time of two runs of the same build and seed (the edges agree to 0.1 s). ONE gain is applied to every file of the set (the loudest peak lands on -3 dBFS), so the pair and the
five tracks keep their relative levels; the files are 16-bit WAV at the recording's rate. Nothing here touches the game: a listening aid, not an asset.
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
NAMES = {'go': '1_start', 'final_lap': '2_last_lap', 'finish': '3_flag'}


def pieces(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    t0 = meta['ended'] - len(x) / rate
    out = {}
    for kind, epoch in wm.race_edges(log).items():
        if kind in NAMES:
            a = int(max(0.0, epoch - t0 - PRE_S) * rate)
            b = min(len(x), int((epoch - t0 + POST_S) * rate))
            out[kind] = (x[a:b], rate)
    return out


def build(tracks, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    sets = {}
    for spec in tracks:
        name, _, runs = spec.partition('=')
        after, _, before = runs.partition(':')
        sets[name] = {'before': pieces(before), 'after': pieces(after)}
    peak = max(float(np.abs(piece[0]).max()) for per in sets.values() for which in per.values() for piece in which.values())
    gain = 10 ** (-3.0 / 20) / peak
    report = {'common_gain_db': round(20 * np.log10(gain), 1), 'pieces': []}
    for name, per in sets.items():
        for kind in NAMES:
            if kind not in per['before'] or kind not in per['after']:
                continue
            for which in ('before', 'after'):
                x, rate = per[which][kind]
                file = '%s_%s_%s.wav' % (name, NAMES[kind], 'without' if which == 'before' else 'with')
                sf.write(str(out / file), x * gain, rate, subtype='PCM_16')
                report['pieces'].append({'file': file, 'track': name, 'edge': kind, 'which': 'without the answer' if which == 'before' else 'with the answer', 'seconds': round(len(x) / rate, 1)})
    (out / 'listen_crowd.json').write_text(json.dumps(report, indent=1) + '\n')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--track', action='append', required=True, help='NAME=AFTER_DIR:BEFORE_DIR')
    ap.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    report = build(args.track, args.out)
    print('%d files, common gain %+.1f dB' % (len(report['pieces']), report['common_gain_db']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
