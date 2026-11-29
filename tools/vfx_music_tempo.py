#!/usr/bin/env python3
"""Sprint 3 / AP-12: the tempo of the shipped music of a track, measured, against the visual beat clock of the game.

The game has a visual beat clock (game/worlds/metal/world.lua `music.bpm`, 148, for all five metal tracks: game/core/audio/clock.lua, game/core/audio/presentation.lua). The audible music is a separate loop that
starts at its first play. Before any effect is tied to a beat, this measures what the music really does: the onset envelope (log spectral flux of a mono 22.05 kHz decode), its autocorrelation, the
periodicity at the clock's tempo, at the music's best tempo and at their multiples, and the best tempo of every 20 s window (is it stable?). Phase is NOT measured: the music is not restarted at GO.

  python3 tools/vfx_music_tempo.py [OGG] [--clock-bpm 148] [--json OUT]       default OGG: the Iron Chorus race loop (game/content/audio/music.json)
Needs ffmpeg and numpy. Read only.
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT = ROOT / 'assets/audio/processed/music/gaf/w01_01_iron_chorus.ogg'


def envelope(path, sr=22050, n=1024, hop=256):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32)
    window = np.hanning(n)
    frames = 1 + (len(x) - n) // hop
    spectrum = np.empty((frames, n // 2 + 1), dtype=np.float32)
    for i in range(frames):
        spectrum[i] = np.abs(np.fft.rfft(x[i * hop:i * hop + n] * window))
    flux = np.maximum(0, np.diff(np.log1p(spectrum * 10), axis=0)).sum(axis=1)
    return (flux - flux.mean()) / (flux.std() + 1e-9), sr / hop, len(x) / sr


def periodicity(flux, fps, bpm):
    ac = np.correlate(flux, flux, 'full')[len(flux) - 1:]
    ac = ac / ac[0]
    lag = fps * 60 / bpm
    i = int(lag)
    f = lag - i
    return float(ac[i] * (1 - f) + ac[i + 1] * f), ac


def best_tempo(seg, fps, low=80, high=200):
    ac = np.correlate(seg, seg, 'full')[len(seg) - 1:]
    ac = ac / ac[0]
    best = max(((ac[int(fps * 60 / b)] * (1 - ((fps * 60 / b) % 1)) + ac[int(fps * 60 / b) + 1] * ((fps * 60 / b) % 1), b) for b in np.arange(low, high, .5)))
    return best[1]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('ogg', nargs='?', default=str(DEFAULT))
    ap.add_argument('--clock-bpm', type=float, default=148.0)
    ap.add_argument('--json')
    args = ap.parse_args()
    flux, fps, seconds = envelope(args.ogg)
    result = {'file': args.ogg, 'seconds': round(seconds, 2), 'clock_bpm': args.clock_bpm}
    values = [periodicity(flux, fps, b)[0] for b in np.arange(60, 221, .5)]
    result['noise_floor_median'] = round(float(np.median(values)), 3)
    best_value, best_bpm = max(zip(values, np.arange(60, 221, .5)))
    result['best_bpm'] = float(best_bpm)
    result['periodicity'] = {str(b): round(periodicity(flux, fps, b)[0], 3) for b in (best_bpm / 2, best_bpm, args.clock_bpm, best_bpm * 2, args.clock_bpm * 2)}
    result['windows_20s_best_bpm'] = [float(best_tempo(flux[int(t0 * fps):int((t0 + 20) * fps)], fps)) for t0 in range(0, int(seconds) - 20, 10)]
    result['clock_to_music_ratio'] = round(args.clock_bpm / float(best_bpm), 3)
    result['verdict'] = ('NO periodicity at the clock tempo: the visual beat clock is not the music tempo' if periodicity(flux, fps, args.clock_bpm)[0] < result['noise_floor_median'] + .1
                         else 'the music has a periodicity at the clock tempo (phase still unmeasured)')
    print(json.dumps(result, indent=1))
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=1) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
