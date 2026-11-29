#!/usr/bin/env python3
"""S4-25 follow-up: the listening set of the hazards' cues that the cooldown used to swallow, before and after, cut from the recordings of tools/audio_pipeline/world_mix.py (mode `lap`).

  cue_listen.py --before DIR --after DIR --out DIR --label iron [--sounds steam_vent,spark_zap] [--max 3]

The development line `AUDIO_CUE race,hazard,stage,sound,gain,started` (session.lua, racing.audio_state=1) names every REQUEST of a hazard's cue and whether a voice came of it. A moment is a request that the
BEFORE run did not start (the sound's cooldown swallowed it) and the AFTER run started, for the same hazard and stage within 0.3 s of the same race time (the lap probe is the same lap every time). Per sound the
first such moment is taken (`--max` of them in all); a piece runs from 2 s before it to 5 s after it, cut at the same RACE time from both recordings. ONE gain is applied to every file of the set (the loudest
peak lands on -3 dBFS), so the pairs keep their relative levels. 16-bit WAV. Nothing here touches the game.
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

PRE, POST, SAME_S = 2.0, 5.0, 0.3


def requests(log):
    out = []
    for m in re.finditer(r'AUDIO_CUE (\S+)$', log, re.M):
        f = m[1].split(',')
        if len(f) >= 6:
            out.append({'race': float(f[0]), 'hazard': f[1], 'stage': f[2], 'sound': f[3], 'started': f[5] == '1'})
    return out


def race_to_epoch(beds, race):
    near = min(beds, key=lambda b: abs(b['race'] - race))
    return near['epoch'] + (race - near['race'])


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    return {'log': log, 'x': x, 'rate': rate, 't0': meta['ended'] - len(x) / rate, 'beds': wm.parse_beds(log), 'requests': requests(log)}


def swallowed_then_heard(before, after, sounds=None, limit=3):
    """[(sound, hazard, stage, race time in the after run)]: the first moment of each sound that only the after run played."""
    found, seen = [], set()
    for a in after['requests']:
        bare = a['sound'].replace('mw_', '')
        if not a['started'] or (sounds and bare not in sounds) or a['sound'] in seen:
            continue
        near = [b for b in before['requests'] if b['hazard'] == a['hazard'] and b['stage'] == a['stage'] and abs(b['race'] - a['race']) <= SAME_S]
        if near and not any(b['started'] for b in near):
            found.append((a['sound'], a['hazard'], a['stage'], a['race']))
            seen.add(a['sound'])
        if len(found) >= limit:
            break
    return found


def cut(run, race):
    epoch = race_to_epoch(run['beds'], race)
    a = int(max(0.0, epoch - run['t0'] - PRE) * run['rate'])
    b = min(len(run['x']), int((epoch - run['t0'] + POST) * run['rate']))
    return run['x'][a:b]


def build(before_dir, after_dir, out, label, sounds=None, limit=3):
    before, after = load(before_dir), load(after_dir)
    moments = swallowed_then_heard(before, after, sounds, limit)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    pieces = [(m, cut(before, m[3]), cut(after, m[3])) for m in moments]
    report = {'label': label, 'moments': []}
    if not pieces:
        (out / ('listen_%s.json' % label)).write_text(json.dumps(report, indent=1) + '\n')
        return report
    peak = max(float(np.abs(c).max()) for _, b, a in pieces for c in (b, a) if len(c))
    gain = 10 ** (-3.0 / 20) / peak
    report['common_gain_db'] = round(20 * np.log10(gain), 1)
    for i, ((sound, hazard, stage, race), b, a) in enumerate(pieces, 1):
        stem = '%d_%s_%s_%s' % (i, label, sound.replace('mw_', ''), hazard)
        for which, clip in (('before', b), ('after', a)):
            sf.write(str(out / ('%s_%s.wav' % (stem, which))), clip * gain, before['rate'] if which == 'before' else after['rate'], subtype='PCM_16')
        report['moments'].append({'sound': sound, 'hazard': hazard, 'stage': stage, 'race_s': round(race, 1), 'files': [stem + '_before.wav', stem + '_after.wav']})
    (out / ('listen_%s.json' % label)).write_text(json.dumps(report, indent=1) + '\n')
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--before', required=True)
    ap.add_argument('--after', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--label', required=True)
    ap.add_argument('--sounds', default='')
    ap.add_argument('--max', type=int, default=3)
    args = ap.parse_args(argv)
    report = build(args.before, args.after, args.out, args.label, set(s for s in args.sounds.split(',') if s) or None, args.max)
    print('%s: %d moments%s' % (args.label, len(report['moments']), (', common gain %+.1f dB' % report['common_gain_db']) if report['moments'] else ''))
    for m in report['moments']:
        print('  %s %s %s at race %.1f s' % (m['sound'], m['hazard'], m['stage'], m['race_s']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
