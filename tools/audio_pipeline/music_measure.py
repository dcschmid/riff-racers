"""S4-08: what a music file really does, measured. Never what the prompt asked for.

ACE-Step does not execute a requested BPM or key (GAF docs/PROMPTING.md), so every candidate and every existing race track is measured here:

  tempo      onset-strength envelope (log-band spectral flux) -> autocorrelation -> comb score over the first K multiples of the beat period on a 0.1 BPM grid.
             Octave ambiguity is reported, not hidden: `bpm` is the best score, `alternatives` lists half/double with their scores. `bpm_window_spread` is the
             spread of the best tempo over 12 s windows (live-drum feel drifts; a metronomic loop does not).
  key        pitch-class energy of the whole file (tuning-corrected) against the 24 Krumhansl-Kessler profiles. Distorted power-chord metal is ambiguous
             between a minor key and its relative or parallel major: the top three are reported, `key` is only the best.
  loop seam  for a file that loops from its end to its start: level jump in dB (positive = louder after the seam), spectral similarity of the last and first second,
             and the beat-grid error at the seam in ms.
  ending     how the last 250 ms relate to the body: faded to silence, ring-out (the envelope falls over the last second) or open end (music still going at the end:
             a cut or a loop point; the level cannot tell a cut from a pause between two hits).
  loudness   integrated LUFS and true peak (ffmpeg ebur128), clipping fraction.

What it cannot do: tell a singer from a guitar, or music from noise. Vocals, natural sound and fatigue are heard, never measured (NOT MEASURED here).
Dependencies: numpy and ffmpeg only.
"""
import argparse
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

RATE = 22050
N_FFT = 1024
HOP = 256
FPS = RATE / HOP
BPM_MIN, BPM_MAX = 60.0, 240.0
K_COMB = 12
KK_MAJOR = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
KK_MINOR = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
NOTES = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']


def decode(path, seconds=None):
    """-> float array (frames, 2) at 22.05 kHz; ffmpeg only decodes and resamples (mono sources are doubled)."""
    cmd = ['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ar', str(RATE), '-ac', '2', '-f', 'f32le', '-acodec', 'pcm_f32le']
    if seconds:
        cmd += ['-t', str(seconds)]
    raw = subprocess.run(cmd + ['-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def stft_mag(x, n_fft, hop):
    n = 1 + (len(x) - n_fft) // hop
    idx = np.arange(n_fft)[None, :] + hop * np.arange(n)[:, None]
    return np.abs(np.fft.rfft(x[idx] * np.hanning(n_fft), axis=1))


def onset_envelope(mono):
    mag = stft_mag(mono, N_FFT, HOP)
    fq = np.fft.rfftfreq(N_FFT, 1 / RATE)
    edges = np.geomspace(60, 8000, 33)
    bands = np.stack([mag[:, (fq >= a) & (fq < b)].sum(axis=1) for a, b in zip(edges[:-1], edges[1:])], axis=1)
    logb = np.log1p(30 * bands / (bands.max() + 1e-12))
    flux = np.maximum(0.0, np.diff(logb, axis=0)).sum(axis=1)
    k = int(0.5 * FPS) | 1
    env = flux - np.convolve(flux, np.ones(k) / k, mode='same')
    return np.maximum(env, 0.0)


def autocorr(env):
    n = len(env)
    spec = np.fft.rfft(env - env.mean(), 2 * n)
    ac = np.fft.irfft(spec * np.conj(spec))[:n]
    ac = ac / (np.arange(n, 0, -1))                          # unbiased: fewer overlapping samples at long lags
    return ac / (ac[0] + 1e-12)


def comb(ac, lag):
    s = w = 0.0
    for k in range(1, K_COMB + 1):
        pos = lag * k
        if pos >= len(ac) - 1:
            break
        i = int(pos)
        f = pos - i
        weight = 1 / math.sqrt(k)
        s += (ac[i] * (1 - f) + ac[i + 1] * f) * weight
        w += weight
    return s / w if w else 0.0


def tempo_scores(env, lo=BPM_MIN, hi=BPM_MAX, step=0.1):
    ac = autocorr(env)
    grid = np.arange(lo, hi + step, step)
    scores = np.array([comb(ac, 60.0 * FPS / b) for b in grid])
    return grid, scores


def pick_tempo(grid, scores):
    """Best tempo plus distinct runners-up (half/double and the like) with their scores relative to the best."""
    order = np.argsort(scores)[::-1]
    peaks = []
    for i in order:
        if all(abs(grid[i] - p[0]) / p[0] > 0.06 for p in peaks):
            peaks.append((float(grid[i]), float(scores[i])))
        if len(peaks) == 4:
            break
    best = peaks[0]
    z = (best[1] - float(np.mean(scores))) / (float(np.std(scores)) + 1e-12)           # how far the best tempo stands out of all the tempi tried (z-score)
    return {'bpm': round(best[0], 1), 'bpm_conf': round(z, 1),
            'alternatives': [{'bpm': round(b, 1), 'rel_score': round(s / best[1], 2)} for b, s in peaks[1:]]}


def window_spread(env, bpm, window_s=12.0, hop_s=6.0):
    """Best tempo inside +-8 % of the global one per window: how steady the tempo is (std in BPM)."""
    w, h = int(window_s * FPS), int(hop_s * FPS)
    found = []
    for a in range(0, max(1, len(env) - w), h):
        grid, scores = tempo_scores(env[a:a + w], bpm * 0.92, bpm * 1.08, 0.2)
        found.append(float(grid[int(np.argmax(scores))]))
    return round(float(np.std(found)), 2) if len(found) > 1 else None


def beat_phase(env, bpm, start_frame, end_frame):
    """Position (frames, 0..period) of the beat grid in a window, by maximising the onset energy on the grid."""
    period = 60.0 * FPS / bpm
    seg = env[start_frame:end_frame]
    best, best_score = 0.0, -1.0
    for ph in np.arange(0, period, 0.25):
        pos = ph + period * np.arange(int((len(seg) - ph) / period))
        i = pos.astype(int)
        score = float((seg[i] * (1 - (pos - i)) + seg[np.minimum(i + 1, len(seg) - 1)] * (pos - i)).mean()) if len(i) else 0.0
        if score > best_score:
            best, best_score = ph, score
    return (start_frame + best) % period, period


def loop_seam(mono, env, bpm, seconds=8.0):
    """Metrics for `end -> start` playback of the same file."""
    n = len(mono)
    one = int(RATE * 1.0)
    rms = lambda a: float(np.sqrt(np.mean(a * a)) + 1e-12)
    head, tail = mono[:one], mono[-one:]                      # one second each: a quarter second can sit on a drum hit at one end and in a gap at the other
    jump = 20 * math.log10(rms(head) / rms(tail))
    fq = np.fft.rfftfreq(one, 1 / RATE)
    edges = np.geomspace(60, 8000, 25)

    def bands(seg):
        s = np.abs(np.fft.rfft(seg * np.hanning(len(seg)))) ** 2
        return np.log1p(np.array([s[(fq >= a) & (fq < b)].sum() for a, b in zip(edges[:-1], edges[1:])]))
    a, b = bands(mono[-one:]), bands(mono[:one])
    similarity = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
    w = int(seconds * FPS)
    ph_start, period = beat_phase(env, bpm, 0, w)
    ph_end, _ = beat_phase(env, bpm, len(env) - w, len(env))
    to_end = (len(env) - ph_end) % period                     # frames from the last grid point to the end of the file
    gap = (to_end + ph_start) % period                        # continuing the grid across the seam: 0 or `period` = seamless
    error_frames = min(gap, period - gap)
    return {'level_jump_db': round(jump, 1), 'spectral_similarity': round(similarity, 3), 'beat_error_ms': round(error_frames / FPS * 1000, 0),
            'beat_error_pct_of_beat': round(100 * error_frames / period, 1)}


def ending(mono):
    """The last 250 ms against the body, and how long the file stays silent at its end. Blocks of 0.5 s are counted from the end (a beat of drums fits in one)."""
    rms = lambda a: float(np.sqrt(np.mean(a * a)) + 1e-12)
    n = int(0.5 * RATE)
    backwards = [rms(mono[len(mono) - (i + 1) * n:len(mono) - i * n]) for i in range(len(mono) // n)]     # last block first
    chrono = backwards[::-1]
    body = float(np.median(chrono[int(len(chrono) * 0.2):int(len(chrono) * 0.8)] or chrono))
    last = rms(mono[-int(0.25 * RATE):])
    last_50 = rms(mono[-int(0.05 * RATE):])
    pre_500 = rms(mono[-int(0.55 * RATE):-int(0.05 * RATE)])
    below = 0.0
    for r in backwards:
        if 20 * math.log10(r / body) < -30:
            below += 0.5
        else:
            break
    end_db = 20 * math.log10(last / body)
    eighth = int(0.125 * RATE)
    tail = [rms(mono[len(mono) - (i + 1) * eighth:len(mono) - i * eighth]) for i in range(8)][::-1]      # the last second in 125 ms blocks, oldest first
    peaks = [max(tail[i:i + 2]) for i in range(0, 8, 2)]                                                    # the loudest block of each quarter second
    falling = all(20 * math.log10(b / a) <= 1 for a, b in zip(peaks, peaks[1:])) and 20 * math.log10(peaks[-1] / peaks[0]) < -10
    # Level alone cannot tell a cut from a pause between two drum hits, so only what is measurable is named:
    kind = 'faded to silence' if below >= 1.0 else ('ring-out' if falling else 'open end')
    return {'end_vs_body_db': round(end_db, 1), 'last_50ms_vs_previous_db': round(20 * math.log10(last_50 / pre_500), 1), 'silent_tail_s': below, 'kind': kind}


def key_estimate(mono):
    mag = stft_mag(mono, 8192, 4096)
    fq = np.fft.rfftfreq(8192, 1 / RATE)
    sel = (fq >= 70) & (fq <= 2500)
    f = fq[sel]
    m = mag[:, sel]
    m = m / (m.max(axis=1, keepdims=True) + 1e-12)           # every frame counts the same, loud or quiet
    mean = m.mean(axis=0)
    peaks = np.nonzero((mean[1:-1] > mean[:-2]) & (mean[1:-1] > mean[2:]) & (mean[1:-1] > 0.2 * mean.max()))[0] + 1
    dev = 12 * np.log2(f[peaks] / 440.0)
    dev = dev - np.round(dev)
    angle = np.angle(np.sum(mean[peaks] * np.exp(2j * np.pi * dev))) / (2 * np.pi)
    tuning = float(angle) * 100                               # cents the file sits above A=440 (a circular mean: never beyond +-50)
    pos = 12 * np.log2(f / 440.0) - angle
    pc = (np.round(pos).astype(int) + 9) % 12
    chroma = np.zeros(12)
    np.add.at(chroma, pc, mean)
    scores = []
    for t in range(12):
        for name, prof in (('major', KK_MAJOR), ('minor', KK_MINOR)):
            r = float(np.corrcoef(chroma, np.roll(prof, t))[0, 1])
            scores.append((r, t, name))
    scores.sort(reverse=True)
    top = [{'key': '%s %s' % (NOTES[t], mode), 'tonic': t, 'mode': mode, 'corr': round(r, 3)} for r, t, mode in scores[:3]]
    return {'key': top[0]['key'], 'tonic': top[0]['tonic'], 'mode': top[0]['mode'], 'corr': top[0]['corr'], 'top3': top, 'tuning_cents': round(tuning, 0)}


def intensity(mono, block_s=4.0):
    n = int(block_s * RATE)
    return [round(20 * math.log10(float(np.sqrt(np.mean(mono[i:i + n] ** 2))) + 1e-9), 1) for i in range(0, len(mono) - n // 2, n)]


def loudness(path):
    text = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    import re
    lufs = re.search(r'Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+) LUFS', text)
    lra = re.search(r'Loudness range:\s*\n\s*LRA:\s*(-?[\d.]+) LU', text)
    peak = re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+) dBFS', text)
    return {'integrated_lufs': float(lufs[1]) if lufs else None, 'lra_lu': float(lra[1]) if lra else None, 'true_peak_dbtp': float(peak[1]) if peak else None}


def measure(path, loop=True, with_loudness=True):
    stereo = decode(path)
    mono = stereo.mean(axis=1)
    env = onset_envelope(mono)
    grid, scores = tempo_scores(env)
    out = {'duration_s': round(len(mono) / RATE, 2), 'sample_peak_db': round(20 * math.log10(float(np.max(np.abs(stereo))) + 1e-9), 1),
           'clip_fraction': float(np.mean(np.abs(stereo) >= 0.999))}
    out.update(pick_tempo(grid, scores))
    out['bpm_window_spread'] = window_spread(env, out['bpm'])
    phase, period = beat_phase(env, out['bpm'], 0, len(env))
    out['beat_grid'] = {'phase_s': round(float(phase / FPS), 3), 'period_s': round(float(period / FPS), 4)}      # where the first beat of the grid lies in the file
    out['stereo_corr'] = round(float(np.corrcoef(stereo[:, 0], stereo[:, 1])[0, 1]), 3) if np.std(stereo[:, 0]) > 0 and np.std(stereo[:, 1]) > 0 else None
    out.update(key_estimate(mono))
    out['ending'] = ending(mono)
    if loop:
        out['loop_seam'] = loop_seam(mono, env, out['bpm'])
    out['intensity_db_per_4s'] = intensity(mono)
    if with_loudness:
        out.update(loudness(path))
    return out


def fold_ratio(r):
    """A tempo ratio folded into 0.75..1.5, so half and double time count as the same pulse."""
    while r < 0.75:
        r *= 2
    while r > 1.5:
        r /= 2
    return r


def tempo_match(base_bpm, cand_bpm, tolerance_pct=3.0):
    """-> (matches, deviation_pct, how). The match may be through half/double time; `how` says which."""
    direct = cand_bpm / base_bpm
    folded = fold_ratio(direct)
    dev = (folded - 1) * 100
    how = 'same pulse' if abs(direct - folded) < 1e-9 else ('double time' if direct > 1.4 else 'half time')
    return abs(dev) <= tolerance_pct, round(dev, 1), how


MAJOR_STEPS = (0, 2, 4, 5, 7, 9, 11)
MINOR_STEPS = (0, 2, 3, 5, 7, 8, 10)


def scale_notes(key):
    """The seven pitch classes of a major or natural-minor key (dict with tonic and mode)."""
    return {(key['tonic'] + step) % 12 for step in (MAJOR_STEPS if key['mode'] == 'major' else MINOR_STEPS)}


def shared_notes(a, b):
    return len(scale_notes(a) & scale_notes(b))


def key_relation(a, b):
    """Musical relation of two keys (dicts with tonic and mode), by the notes their scales share:
    same, parallel (same tonic, other mode), relative (the same seven notes), close (six notes: one accidental apart, e.g. a fifth away or the relative of a neighbour),
    other (five or fewer: two or more accidentals apart, an audible clash if the two play together)."""
    if a['tonic'] == b['tonic'] and a['mode'] == b['mode']:
        return 'same'
    if a['tonic'] == b['tonic']:
        return 'parallel'
    shared = shared_notes(a, b)
    return 'relative' if shared == 7 else ('close' if shared == 6 else 'other')


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('files', nargs='+')
    ap.add_argument('--no-loop', action='store_true')
    args = ap.parse_args(argv)
    for f in args.files:
        m = measure(f, loop=not args.no_loop)
        print(json.dumps({'file': Path(f).name, **m}, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    sys.exit(main())
