"""S4-08: the music measurements must recover known tempo, key, loop seam and ending from synthetic signals, because the prompt BPM is not the real tempo."""
import math
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import music_measure as mm  # noqa: E402

SR = 44100


def write_wav(path, x):
    x = np.clip(x, -1, 1)
    pcm = (x * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def drums(bpm, seconds, seed=1):
    """Kick on the quarters, snare (noise) on 2 and 4, hats on the eighths: a plain rock pattern."""
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    out = np.zeros(n)
    beat = 60.0 / bpm
    t_kick = np.arange(int(0.12 * SR)) / SR
    kick = np.sin(2 * np.pi * (60 + 120 * np.exp(-t_kick * 40)) * t_kick) * np.exp(-t_kick * 28)
    snare = rng.standard_normal(int(0.15 * SR)) * np.exp(-np.arange(int(0.15 * SR)) / SR * 30)
    hat = rng.standard_normal(int(0.04 * SR)) * np.exp(-np.arange(int(0.04 * SR)) / SR * 120)
    k = 0
    while k * beat / 2 < seconds - 0.2:
        pos = int(k * beat / 2 * SR)
        if k % 2 == 0:
            s = kick
            out[pos:pos + len(s)] += 0.8 * s
            if (k // 2) % 2 == 1:
                out[pos:pos + len(snare)] += 0.5 * snare
        h = hat
        out[pos:pos + len(h)] += 0.15 * h
        k += 1
    return out


def chord(freqs, seconds, detune_cents=0.0):
    t = np.arange(int(seconds * SR)) / SR
    out = np.zeros_like(t)
    for f in freqs:
        f = f * 2 ** (detune_cents / 1200)
        for h, a in ((1, 1.0), (2, 0.5), (3, 0.33), (4, 0.2)):
            out += a * np.sin(2 * np.pi * f * h * t)
    env = np.minimum(1, t / 0.02) * np.minimum(1, (seconds - t) / 0.05)
    return out * env


class Tempo(unittest.TestCase):
    def measure(self, x, loop=False):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'x.wav'
            write_wav(p, x)
            return mm.measure(p, loop=loop, with_loudness=False)

    def test_known_tempi_are_recovered(self):
        for bpm in (100.0, 128.0, 143.0, 174.0):
            m = self.measure(drums(bpm, 36) * 0.8)
            ok, dev, _ = mm.tempo_match(bpm, m['bpm'], tolerance_pct=1.5)
            self.assertTrue(ok, (bpm, m['bpm'], m['alternatives']))                           # within 1.5 %, half or double time allowed (reported, not hidden)
            self.assertGreater(m['bpm_conf'], 3.0, (bpm, m['bpm_conf']))                    # the best tempo stands out of the grid (z-score)

    def test_beat_grid_phase_is_found(self):
        m = self.measure(drums(120.0, 30) * 0.8)
        period = m['beat_grid']['period_s']
        self.assertAlmostEqual(60.0 / m['bpm'], period, places=2)                                # the grid is that of the pulse that was measured (half or double time)
        delayed = np.concatenate([np.zeros(int(0.2 * SR)), drums(120.0, 30) * 0.8])                # the same pattern 200 ms late
        m2 = self.measure(delayed)
        shift = (m2['beat_grid']['phase_s'] - m['beat_grid']['phase_s']) % period
        self.assertAlmostEqual(0.2, shift, delta=0.04)

    def test_half_and_double_time_are_reported_as_alternatives(self):
        m = self.measure(drums(120.0, 30) * 0.8)
        near = [m['bpm']] + [a['bpm'] for a in m['alternatives']]
        self.assertTrue(any(abs(b - 120.0) < 2 for b in near) and any(abs(b - 60.0) < 2 or abs(b - 240.0) < 4 for b in near), near)

    def test_tempo_match_and_octave_folding(self):
        self.assertEqual((True, 0.0, 'same pulse'), mm.tempo_match(140.0, 140.0))
        self.assertEqual('half time', mm.tempo_match(140.0, 70.0)[2])
        self.assertEqual('double time', mm.tempo_match(100.0, 200.0)[2])
        ok, dev, _ = mm.tempo_match(140.0, 150.0)
        self.assertFalse(ok)
        self.assertAlmostEqual(7.1, dev, places=1)


class Key(unittest.TestCase):
    def a_minor(self, detune=0.0):
        A2, C3, D3, E3, F3, G3, B3 = 110.0, 130.81, 146.83, 164.81, 174.61, 196.0, 246.94
        progression = [[A2, C3 * 2, E3 * 2], [D3, F3 * 2, A2 * 2], [E3, 207.65 * 1, B3], [A2, C3 * 2, E3 * 2]] * 3
        return np.concatenate([chord(c, 2.0, detune) for c in progression])

    def measure(self, x):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'k.wav'
            write_wav(p, x * 0.4)
            return mm.measure(p, loop=False, with_loudness=False)

    def test_a_minor_progression(self):
        m = self.measure(self.a_minor())
        self.assertIn(mm.key_relation(m, {'tonic': 9, 'mode': 'minor'}), ('same', 'relative'), m['top3'])

    def test_tuning_offset_is_found_and_does_not_change_the_key(self):
        m = self.measure(self.a_minor(detune=30.0))
        self.assertAlmostEqual(30.0, m['tuning_cents'], delta=12)
        self.assertIn(mm.key_relation(m, {'tonic': 9, 'mode': 'minor'}), ('same', 'relative'), m['top3'])

    def test_key_relations(self):
        a = {'tonic': 9, 'mode': 'minor'}
        self.assertEqual('same', mm.key_relation(a, a))
        self.assertEqual('parallel', mm.key_relation(a, {'tonic': 9, 'mode': 'major'}))
        self.assertEqual('relative', mm.key_relation(a, {'tonic': 0, 'mode': 'major'}))                       # A minor / C major
        self.assertEqual('close', mm.key_relation(a, {'tonic': 4, 'mode': 'minor'}))                          # A minor / E minor: six notes shared
        self.assertEqual('close', mm.key_relation({'tonic': 5, 'mode': 'minor'}, {'tonic': 1, 'mode': 'major'}))   # F minor / C# (Db) major: one accidental apart
        self.assertEqual('other', mm.key_relation(a, {'tonic': 1, 'mode': 'minor'}))                          # A minor / C# minor: three notes shared
        self.assertEqual('other', mm.key_relation(a, {'tonic': 2, 'mode': 'major'}))                          # A minor / D major: five notes shared, two accidentals apart
        self.assertEqual(7, mm.shared_notes(a, {'tonic': 0, 'mode': 'major'}))


class Seam(unittest.TestCase):
    def bars(self, repeats, trim_s=0.0, bpm=120.0):
        one = drums(bpm, 8.0)                                       # four bars at 120 BPM: exactly 8 s
        one[:len(one)] += 0.0
        x = np.tile(one[:int(8.0 * SR)], repeats)
        return x[:len(x) - int(trim_s * SR)] * 0.8

    def measure(self, x):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 's.wav'
            write_wav(p, x)
            return mm.measure(p, loop=True, with_loudness=False)

    def test_a_bar_aligned_loop_has_a_small_beat_error_and_a_cut_one_a_large_one(self):
        good = self.measure(self.bars(4))
        bad = self.measure(self.bars(4, trim_s=0.23))
        self.assertLess(good['loop_seam']['beat_error_ms'], 60, good['loop_seam'])
        self.assertGreater(bad['loop_seam']['beat_error_ms'], 120, bad['loop_seam'])

    def test_level_jump_and_ending_kinds(self):
        pad = chord([110.0, 164.8, 220.0], 12.0) * 0.4                                            # a sustained chord: dense enough that a falling level means a ring-out
        ring = pad.copy()
        k2 = int(1.2 * SR)
        ring[-k2:] *= np.linspace(1, 0.05, k2)
        self.assertEqual('ring-out', self.measure(ring)['ending']['kind'])
        self.assertEqual('open end', self.measure(chord([110.0, 164.8, 220.0], 12.0) * 0.4)['ending']['kind'])
        x = self.bars(4)
        faded = x.copy()
        k = int(3 * SR)
        faded[-k:] *= 10 ** (-60 * np.linspace(0, 1, k) / 20)                                   # 60 dB over 3 s
        cut = x.copy()
        self.assertEqual('faded to silence', self.measure(faded)['ending']['kind'])
        self.assertEqual('open end', self.measure(cut)['ending']['kind'])                         # a cut mid-pattern: the music is still going
        self.assertGreater(self.measure(faded)['loop_seam']['level_jump_db'], 20)                # ends silent, starts loud: at the seam the level jumps UP by tens of dB (positive = louder after the seam)
        self.assertLess(abs(self.measure(cut)['loop_seam']['level_jump_db']), 12)


if __name__ == '__main__':
    unittest.main()
