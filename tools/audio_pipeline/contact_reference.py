#!/usr/bin/env python3
"""S4-19: listening files for collisions and wall contacts, before and after, from real streams.

`tests/audio_contact.lua` writes, with `CONTACT_DUMP=<folder>`, one CSV per real engine stream (cathedral_stone, frostfire_cross, iron_graze, iron_race ...) and `demo.csv`:

  <stream>.csv   t, which (old|new), kind (clank|scrape), sound, gain, pitch, level: every clank the OLD rule (an episode per contact id, class gains 0.5 / 0.78 / 1.0, a flat scrape switched by a
                 0.12 s tail) would have made AUDIBLE, and the NEW model's own (gain and pitch by the impact, the sample by the wall); the scrape level of both, frame by frame
  demo.csv       the same impacts (3, 6, 11 m/s) on a metal wall, a stone wall, an ice wall and between two karts, 1.2 s apart (which = <style>_<kind>_<impact>)

This tool plays the registered sounds through them (the variants take turns like the voice service's):
  <stream>-old.wav / <stream>-new.wav   the whole stream
  demo.wav                              the twelve clanks of demo.csv
A MODEL, not a game recording: the engine, the mixer and the group levels are missing; the clanks are placed at the second they happened, the scrape loop follows its level frame by frame. The sound
gain of each is the registry's; both files of a pair are brought up by the SAME amount (the louder at -3 dBFS), which keeps the difference. Also printed and written to contact-reference.json: the number
of clanks, the biggest step of the scrape level between two frames and the peak of each file.

    contact_reference.py <folder from CONTACT_DUMP> [--out <folder>]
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
TAIL = 1.5


def read(path):
    with open(path, newline='') as handle:
        return list(csv.DictReader(handle))


def registry():
    return json.loads((ROOT / 'game/content/audio/sounds.json').read_text())


def load(sounds, name):
    """The variants of a registered sound as mono arrays (a sound without variants has its one asset)."""
    entry = sounds[name]
    waves = []
    for p in entry.get('variants') or [entry['asset']]:
        data = np.asarray(sf.read(ROOT / p.lstrip('/'))[0], dtype=float)
        waves.append(data.mean(axis=1) if data.ndim > 1 else data)
    return waves


def resample(wave, pitch):
    """Play `wave` at `pitch` times its speed (a higher pitch is shorter)."""
    if abs(pitch - 1) < 1e-6:
        return wave
    n = int(len(wave) / pitch)
    return np.interp(np.arange(n) * pitch, np.arange(len(wave)), wave)


def put(out, at, wave, gain):
    i = int(at * RATE)
    end = min(len(out), i + len(wave))
    if 0 <= i < len(out):
        out[i:end] += wave[:end - i] * gain


def scrape_track(out, loop, times, levels, pitches, gain):
    """The scrape loop at a level and a pitch per frame (variable-rate playback, a linear ramp between frames)."""
    axis = np.arange(len(out)) / RATE
    level = np.interp(axis, times, levels)
    pitch = np.interp(axis, times, pitches)
    phase = np.cumsum(pitch) % len(loop)
    low = phase.astype(int)
    frac = phase - low
    out += (loop[low] * (1 - frac) + loop[(low + 1) % len(loop)] * frac) * level * gain


def render(rows, which, sounds, length):
    out = np.zeros(int((length + TAIL) * RATE))
    cache, turn = {}, {}
    for r in rows:
        if r['which'] != which or r['kind'] != 'clank':
            continue
        name = r['sound']
        cache.setdefault(name, load(sounds, name))
        n = turn.get(name, 0)
        turn[name] = n + 1
        put(out, float(r['t']), resample(cache[name][n % len(cache[name])], float(r['pitch'])), sounds[name]['gain'] * float(r['gain']))
    scr = [r for r in rows if r['which'] == which and r['kind'] == 'scrape']
    biggest = 0.0
    if scr:
        loop = load(sounds, 'scrape')[0]
        times = np.array([float(r['t']) for r in scr])
        levels = np.array([float(r['level']) for r in scr])
        pitches = np.array([float(r['pitch']) if r['pitch'] else 1.0 for r in scr])
        scrape_track(out, loop, times, levels, pitches, sounds['scrape']['gain'])
        biggest = float(np.abs(np.diff(levels)).max())
    return out, biggest


def peak_db(wave):
    p = float(np.abs(wave).max())
    return 20 * np.log10(p) if p > 0 else -120.0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('folder')
    parser.add_argument('--out', default=None)
    args = parser.parse_args(argv)
    folder = Path(args.folder)
    out_dir = Path(args.out) if args.out else folder
    out_dir.mkdir(parents=True, exist_ok=True)
    sounds = registry()
    report = {}
    for path in sorted(folder.glob('*.csv')):
        rows = read(path)
        name = path.stem
        if name == 'demo':
            length = max(float(r['t']) for r in rows) + 1
            wave = np.zeros(int((length + TAIL) * RATE))
            turn, cache = {}, {}
            for r in rows:
                cache.setdefault(r['sound'], load(sounds, r['sound']))
                n = turn.get(r['sound'], 0)
                turn[r['sound']] = n + 1
                put(wave, float(r['t']), resample(cache[r['sound']][n % len(cache[r['sound']])], float(r['pitch'])), sounds[r['sound']]['gain'] * float(r['gain']))
            wave *= 10 ** (-3 / 20) / max(np.abs(wave).max(), 1e-9)
            sf.write(out_dir / 'demo.wav', wave, RATE)
            report['demo'] = {'clanks': len(rows), 'peak_dbfs': round(peak_db(wave), 2)}
            continue
        length = max(float(r['t']) for r in rows)
        old, old_step = render(rows, 'old', sounds, length)
        new, new_step = render(rows, 'new', sounds, length)
        gain = 10 ** (-3 / 20) / max(np.abs(old).max(), np.abs(new).max(), 1e-9)
        sf.write(out_dir / ('%s-old.wav' % name), old * gain, RATE)
        sf.write(out_dir / ('%s-new.wav' % name), new * gain, RATE)
        report[name] = {'old': {'clanks': sum(1 for r in rows if r['which'] == 'old' and r['kind'] == 'clank'), 'biggest_scrape_step_between_frames': round(old_step, 4), 'peak_dbfs': round(peak_db(old * gain), 2)},
                        'new': {'clanks': sum(1 for r in rows if r['which'] == 'new' and r['kind'] == 'clank'), 'biggest_scrape_step_between_frames': round(new_step, 4), 'peak_dbfs': round(peak_db(new * gain), 2)}}
    (out_dir / 'contact-reference.json').write_text(json.dumps(report, indent=1))
    for name, row in report.items():
        print(name, json.dumps(row))
    return 0


if __name__ == '__main__':
    sys.exit(main())
