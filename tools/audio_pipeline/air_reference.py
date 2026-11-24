#!/usr/bin/env python3
"""S4-18: listening files for jumps, flights and landings, before and after, from real series.

`tests/audio_air.lua` writes, with `AIR_DUMP=<folder>`, two series:
  ramp.csv        one row per frame of a real AI lap (Cathedral of Ash, from 40 s on): airtime, grounded, speed, the flight loop's level as the NEW emitter set it and as the OLD one would (its own formula:
                  `min(0.7, airtime x 0.3)` once airtime > 0.4, switched on and off at once), the take-off cue and the landing cue the new emitter played (sample and gain)
  washboard.csv   the landing cues the OLD rule (every touch-down above the old floor, at 0.5 / 0.75 / 1.0 by class) and the NEW rule played on the real kart physics on a washboard (the ground steps down
                  0.8 m every 0.1 s): the contact flutter of section 4 of the test
This tool plays the registered sounds (`jump`, `landing_*`, `airtime`) through them:
  ramp-old.wav / ramp-new.wav            one ramp jump: take-off, flight, touch-down (old: the take-off at 1.0, the flight switched on and cut, the landing at its class gain)
  washboard-old.wav / washboard-new.wav  8 s over the washboard
A MODEL, not a game recording: the engine, the tyres, the mixer and the group levels are missing. The sound gain of each is the registry's; both files of a pair are brought up by the SAME amount
(the louder at -3 dBFS), which keeps the difference. Also printed: the number of cues and the biggest step of the flight level between two frames.

    air_reference.py build/audio-evidence-s418 [--from 68.5 --to 73.5]
"""
import argparse
import csv
import json
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[2]
RATE = 44100
OLD_CLASS_GAIN = {'landing_light': .5, 'landing_medium': .75, 'landing_heavy': 1.0}


def read(path):
    with open(path, newline='') as handle:
        return list(csv.DictReader(handle))


def sample(sounds, name):
    return np.asarray(sf.read(ROOT / sounds[name]['asset'].lstrip('/'))[0], dtype=float)


def put(out, at, wave, gain):
    i = int(at * RATE)
    end = min(len(out), i + len(wave))
    if i < len(out):
        out[i:end] += wave[:end - i] * gain


def loop_gain(out, loop, times, levels, gain):
    """The flight loop through a level per frame (60 Hz, a linear ramp between frames)."""
    axis = np.arange(len(out)) / RATE
    level = np.interp(axis, times, levels)
    position = (np.arange(len(out)) % len(loop))
    out += loop[position] * level * gain


def ramp(rows, lo, hi, sounds):
    t = np.array([float(r['t']) for r in rows])
    keep = (t >= lo) & (t <= hi)
    rows = [r for r, k in zip(rows, keep) if k]
    t = np.array([float(r['t']) for r in rows]) - lo
    n = int((hi - lo) * RATE)
    result, report = {}, {}
    for which in ('old', 'new'):
        out = np.zeros(n)
        flight = np.array([float(r['new_flight' if which == 'new' else 'old_flight']) for r in rows])
        loop_gain(out, sample(sounds, 'airtime'), t, flight, sounds['airtime']['gain'])
        cues = 0
        for r in rows:
            jump, landing = float(r['jump_new']), float(r['landing_new'])
            at = float(r['t']) - lo
            if jump > 0:
                put(out, at, sample(sounds, 'jump'), sounds['jump']['gain'] * (jump if which == 'new' else 1.0));cues += 1
            if landing > 0:
                name = r['landing_sound_new']
                put(out, at, sample(sounds, name), sounds[name]['gain'] * (landing if which == 'new' else OLD_CLASS_GAIN[name]));cues += 1
        result[which] = out
        report[which] = {'cues': cues, 'biggest_flight_step_between_frames': round(float(np.abs(np.diff(flight)).max()), 3), 'flight_level_peak': round(float(flight.max()), 3)}
    return result, report


def washboard(rows, sounds, seconds=8.0):
    first = min(float(r['t']) for r in rows)
    n = int((seconds + 1.0) * RATE)
    result, report = {}, {}
    for which in ('old', 'new'):
        out = np.zeros(n)
        cues = 0
        for r in rows:
            if r['which'] == which:
                put(out, float(r['t']) - first + .1, sample(sounds, r['sound']), sounds[r['sound']]['gain'] * float(r['gain']));cues += 1
        result[which] = out
        report[which] = {'cues': cues}
    return result, report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder')
    parser.add_argument('--from', dest='lo', type=float, default=68.5)
    parser.add_argument('--to', dest='hi', type=float, default=73.5)
    args = parser.parse_args(argv)
    folder = Path(args.folder)
    sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
    report = {}
    for name, (waves, part) in {'ramp': ramp(read(folder / 'ramp.csv'), args.lo, args.hi, sounds), 'washboard': washboard(read(folder / 'washboard.csv'), sounds)}.items():
        loudest = max(float(np.abs(w).max()) for w in waves.values())
        scale = 10 ** (-3 / 20) / loudest
        part['common_gain_over_game_level_db'] = round(20 * np.log10(scale), 1)
        for which, wave in waves.items():
            sf.write(folder / ('%s-%s.wav' % (name, which)), wave * scale, RATE, subtype='PCM_16')
            part[which]['peak_dbfs'] = round(20 * np.log10(float(np.abs(wave * scale).max())), 1)
        report[name] = part
    print(json.dumps(report, indent=1))
    (folder / 'air-reference.json').write_text(json.dumps(report, indent=1) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
