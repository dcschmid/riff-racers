#!/usr/bin/env python3
"""S4-34: the checks of a recorded mix - peaks, jumping levels, mono compatibility and fatigue over a long race - as numbers, for a before/after pair of recordings of the same scenario.

Reads the recording of OpenAL Soft's own `wave` backend (`world_mix.py capture ...`: the exact device mix, nothing reaches the speakers). Nothing here is a limiter or a processor: it measures.

    mix_check.py analyze WAV [--log ENGINE_LOG] [--out FILE]     one recording
    mix_check.py compare BEFORE.json AFTER.json                  the two analyses side by side
    mix_check.py pit PIT_DIR MUSIC_DIR [--out FILE]              how the pit actions of a human service stand against the music: PIT_DIR and MUSIC_DIR are two captures of the same pit scenario
                                                                 (`world_mix.py capture --mode pit --set racing.audio_solo=pit` and `=music`)

What is measured (all K-weighted after ITU-R BS.1770, `kweight.py`, ungated unless it says gated):
  * PEAKS      the sample peak and the 4x oversampled true peak (dBFS), the number of clipped samples (|x| >= 0.999) and the crest factor (peak against the K-weighted mean level of the loud part)
  * JUMPS      the momentary loudness (0.4 s windows every 0.1 s); a JUMP is the change of it over 0.5 s; the largest rises and falls, and how many exceed 6 / 9 dB. A recording of a race has jumps that the race
               causes (a flag, a crash); the pair shows whether a CHANGE of the mix adds or removes some, and the log (`--log`) names what the game did near each of the largest
  * MONO       the loudness of the mono fold-down (L+R)/2 against the stereo mix (the loss in LU: 0 = nothing cancels, a mix that loses more than 3 LU has sources that are out of phase), the mean
               correlation of the channels and the share of windows with a negative one
  * FATIGUE    the loudness per 30 s block, its slope over the race (dB per minute), the loudness range (LRA: 10th to 95th percentile of the 3 s short-term loudness, gated at -70 LUFS) and the share of the
               time the short-term loudness is within 3 dB of its maximum (a mix that sits at its loudest all the time is tiring; one that has air is not)
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf
from scipy.signal import resample_poly

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import kweight  # noqa: E402

HOP, MOMENTARY, SHORT = .1, .4, 3.0


def db10(x):
    return kweight.OFFSET_DB + 10 * math.log10(max(float(x), 1e-12))


def windows(power, rate, length, hop=HOP):
    n, h = int(length * rate), int(hop * rate)
    csum = np.concatenate([[0.0], np.cumsum(power)])
    starts = np.arange(0, len(power) - n, h)
    return starts / rate, (csum[starts + n] - csum[starts]) / n


def true_peak(x):
    """The 4x oversampled peak of the loudest second-sized chunks (the whole file would be large): a chunk is oversampled only if its sample peak is within 3 dB of the file's."""
    peak = float(np.abs(x).max())
    chunk = 48000
    best = peak
    for i in range(0, len(x), chunk):
        part = x[i:i + chunk]
        if len(part) and np.abs(part).max() >= peak * .7:
            up = resample_poly(part, 4, 1, axis=0)
            best = max(best, float(np.abs(up).max()))
    return best


def analyse(wav, log=None):
    x, rate = sf.read(str(wav), always_2d=True)
    if x.shape[1] == 1:
        x = np.repeat(x, 2, axis=1)
    x = x[:, :2]
    out = {'file': Path(wav).name, 'seconds': round(len(x) / rate, 1), 'rate': rate}
    sample_peak = float(np.abs(x).max())
    tp = true_peak(x)
    clipped = int((np.abs(x) >= .999).sum())
    power = kweight.power(x, rate)
    times, mom = windows(power, rate, MOMENTARY)
    _, short = windows(power, rate, SHORT)
    mom_db = np.array([db10(v) for v in mom])
    short_db = np.array([db10(v) for v in short])
    audible = mom_db > -70
    mean_db = db10(power.mean())
    loud_part = db10(power[power > 10 ** ((mean_db - kweight.OFFSET_DB - 20) / 10)].mean()) if (power > 0).any() else mean_db
    out['peaks'] = {'sample_peak_dbfs': round(20 * math.log10(max(sample_peak, 1e-9)), 2), 'true_peak_dbtp': round(20 * math.log10(max(tp, 1e-9)), 2), 'clipped_samples': clipped,
                    'mean_lufs': round(mean_db, 1), 'crest_db': round(20 * math.log10(max(sample_peak, 1e-9)) - loud_part, 1)}
    # jumps: the change of the momentary loudness over 0.5 s (5 hops)
    step = 5
    d = mom_db[step:] - mom_db[:-step]
    ok = audible[step:] & audible[:-step]
    d_ok = np.where(ok, d, 0.0)
    order = np.argsort(-np.abs(d_ok))
    top, taken = [], []
    for i in order:
        t = float(times[i + step])
        if abs(d_ok[i]) < 3 or any(abs(t - u) < 2.0 for u in taken):
            continue
        taken.append(t)
        top.append({'t': round(t, 1), 'delta_lu': round(float(d_ok[i]), 1), 'to_lufs': round(float(mom_db[i + step]), 1)})
        if len(top) >= 12:
            break
    out['jumps'] = {'rises_over_6': int(((d_ok > 6)).sum()), 'falls_over_6': int(((d_ok < -6)).sum()), 'rises_over_9': int(((d_ok > 9)).sum()), 'falls_over_9': int(((d_ok < -9)).sum()),
                    'max_rise_lu': round(float(d_ok.max()), 1), 'max_fall_lu': round(float(d_ok.min()), 1), 'largest': top}
    # mono compatibility
    mono = x.mean(axis=1)
    mono_power = kweight.power(mono, rate)
    st_power = power / 2.0           # kweight sums the channels; the fold-down is ONE channel: compare per-channel mean power
    loss = db10(mono_power.mean()) - db10(st_power.mean())
    left, right = x[:, 0], x[:, 1]
    n, h = int(.4 * rate), int(HOP * 4 * rate)
    corr = []
    for i in range(0, len(left) - n, h):
        a, b = left[i:i + n], right[i:i + n]
        e = math.sqrt(float((a * a).sum()) * float((b * b).sum()))
        if e > 1e-6:
            corr.append(float((a * b).sum()) / e)
    corr = np.array(corr) if corr else np.array([1.0])
    out['mono'] = {'fold_down_loss_lu': round(float(loss), 2), 'mean_correlation': round(float(corr.mean()), 3), 'share_negative_pct': round(100 * float((corr < 0).mean()), 1), 'min_correlation': round(float(corr.min()), 2)}
    # fatigue
    block = int(30 * rate)
    blocks = [db10(power[i:i + block].mean()) for i in range(0, len(power) - block // 2, block)]
    t_blocks = np.arange(len(blocks)) * .5
    slope = float(np.polyfit(t_blocks, blocks, 1)[0]) if len(blocks) >= 3 else 0.0
    gated = short_db[short_db > -70]
    lra = float(np.percentile(gated, 95) - np.percentile(gated, 10)) if len(gated) else 0.0
    near_max = float((gated >= gated.max() - 3).mean() * 100) if len(gated) else 0.0
    out['fatigue'] = {'blocks_30s_lufs': [round(b, 1) for b in blocks], 'slope_db_per_min': round(slope, 2), 'lra_lu': round(lra, 1), 'share_within_3db_of_max_pct': round(near_max, 1), 'short_term_max_lufs': round(float(gated.max()), 1) if len(gated) else None}
    if log:
        text = Path(log).read_text(errors='replace')
        out['events'] = events(text)
        out['duck'] = duck_stats(text)
    return out


def duck_stats(text):
    """What the soundtrack's ducks did in a race, from the dev recorder: the requests (MUSIC_DUCK) and the gain the duck made (MUSIC_MIX, every 0.5 s: its second field is the race clock, the third the duck in dB). A DIP is a fall of the
    duck through -1 dB; the numbers are per minute of the recording."""
    reqs = [(float(m[2]), m[3]) for m in re.finditer(r'MUSIC_DUCK ([\d.]+),([\d.]+),(\w+),([^,]+),', text) if m[3] != 'race_intro']
    mix = [(float(m[1]), float(m[2])) for m in re.finditer(r'MUSIC_MIX ([\d.]+),[\d.]+,(-?[\d.]+),', text)]
    if len(mix) < 4:
        return {'requests': len(reqs), 'samples': len(mix)}
    d = [x[1] for x in mix]
    minutes = (mix[-1][0] - mix[0][0]) / 60
    dips = sum(1 for a, b in zip(d, d[1:]) if a >= -1.0 and b < -1.0)
    times = [r[0] for r in reqs if r[0] > 1]
    gaps = [b - a for a, b in zip(times, times[1:])]
    return {'requests': len(reqs), 'requests_median_gap_s': round(float(np.median(gaps)), 2) if gaps else None, 'samples': len(mix), 'dips_per_min': round(dips / minutes, 1), 'share_under_1db_pct': round(100 * sum(x < -1.0 for x in d) / len(d), 1),
            'mean_db': round(sum(d) / len(d), 2), 'min_db': round(min(d), 2)}


def events(text):
    """What the game did, from the dev recorder lines (wall clock epoch -> the first epoch seen is time 0, an estimate good to a second or two): plan transitions and the duel mix."""
    rows = []
    t0 = None
    for line in text.splitlines():
        m = re.search(r'MUSIC_STATE (\d+\.\d+),([\d.]+),(\w+),(\w+),(.*)', line)
        if m:
            t0 = t0 or float(m[1]) - float(m[2])
            rows.append({'epoch': float(m[1]), 'race_s': float(m[2]), 'from': m[3], 'to': m[4], 'why': m[5].split(',')[0]})
        m = re.search(r'MUSIC_CHASE (\d+\.\d+),([\d.]+),(\w+),(\w+),(-?[\d.]+),(-?[\d.]+)', line)
        if m:
            rows.append({'epoch': float(m[1]), 'race_s': float(m[2]), 'chase_state': m[3], 'overlay': m[4], 'target_db': float(m[5])})
    return rows


PIT_LINE = re.compile(r'AUDIO_PIT ([\d.]+),(\d+),(\w+),(\w+),')


def pit_snr(pit_dir, music_dir):
    """Each pit action of the human service (AUDIO_PIT lines, the race clock of the sound's request) in the recording of the pit bus alone, against the music of the same moment in the recording of the music alone.
    The two recordings are of one deterministic scenario (the qa fixture `pitstop`); the offset between the race clock and the recording is read from the first action's onset. LU = K-weighted loudness over the
    sound's duration (the registry's `duration`), peak = sample peak in the same window; SNR = pit minus music. Positive: the action is above the music."""
    pit_dir, music_dir = Path(pit_dir), Path(music_dir)
    log = (pit_dir / 'engine.log').read_text(errors='replace')
    sounds = json.loads((ROOT / 'game/content/audio/sounds.json').read_text())
    manifest = json.loads((ROOT / 'assets/audio/processed/manifest.json').read_text())

    def duration(sound):
        entry = sounds[sound]
        return manifest[entry.get('variants', [entry['asset']])[0].lstrip('/')]['duration']
    actions = [(float(m[1]), m[4]) for m in PIT_LINE.finditer(log) if m[3] != 'request' and m[4] != 'confirm']
    actions = [a for a in actions if a[1] in sounds]
    xp, rate = sf.read(str(pit_dir / 'output.wav'), always_2d=True)
    xm, _ = sf.read(str(music_dir / 'output.wav'), always_2d=True)
    mono = np.abs(xp).max(axis=1)
    hop = int(.02 * rate)
    onset = next(i / rate for i in range(int(5 * rate), len(mono) - hop, hop) if mono[i:i + hop].max() > 10 ** (-45 / 20))
    offset = onset - actions[0][0]
    pp, pm = kweight.power(xp, rate), kweight.power(xm, rate)

    def lu(power, a, b):
        return db10(power[int(a * rate):int(b * rate)].mean())

    def pk(x, a, b):
        return 20 * math.log10(float(np.abs(x[int(a * rate):int(b * rate)]).max()) + 1e-9)
    rows = []
    for t, sound in actions:
        a, b = t + offset - .12, t + offset + duration(sound) + .05
        rows.append({'race_s': t, 'sound': sound, 'pit_lu': round(lu(pp, a, b), 1), 'music_lu': round(lu(pm, a, b), 1), 'snr_lu': round(lu(pp, a, b) - lu(pm, a, b), 1),
                     'pit_peak_dbfs': round(pk(xp, a, b), 1), 'music_peak_dbfs': round(pk(xm, a, b), 1), 'snr_peak_db': round(pk(xp, a, b) - pk(xm, a, b), 1)})
    snr = [r['snr_lu'] for r in rows]
    snrp = [r['snr_peak_db'] for r in rows]
    duck = [float(m[1]) for m in re.finditer(r'MUSIC_MIX [\d.]+,[\d.]+,(-?[\d.]+),', (music_dir / 'engine.log').read_text(errors='replace'))]
    return {'offset_s': round(offset, 2), 'actions': rows, 'snr_lu_median': round(float(np.median(snr)), 1), 'snr_lu_min': min(snr), 'snr_lu_max': max(snr), 'snr_peak_median_db': round(float(np.median(snrp)), 1),
            'snr_peak_min_db': min(snrp), 'music_duck_db_min': min(duck) if duck else None}


def compare(a, b):
    lines = ['%-34s %12s %12s' % ('', 'before', 'after')]

    def row(name, va, vb):
        lines.append('%-34s %12s %12s' % (name, va, vb))
    row('seconds', a['seconds'], b['seconds'])
    for k in ('sample_peak_dbfs', 'true_peak_dbtp', 'clipped_samples', 'mean_lufs', 'crest_db'):
        row('peaks.' + k, a['peaks'][k], b['peaks'][k])
    for k in ('rises_over_6', 'falls_over_6', 'rises_over_9', 'falls_over_9', 'max_rise_lu', 'max_fall_lu'):
        row('jumps.' + k, a['jumps'][k], b['jumps'][k])
    for k in ('fold_down_loss_lu', 'mean_correlation', 'share_negative_pct', 'min_correlation'):
        row('mono.' + k, a['mono'][k], b['mono'][k])
    for k in ('slope_db_per_min', 'lra_lu', 'share_within_3db_of_max_pct', 'short_term_max_lufs'):
        row('fatigue.' + k, a['fatigue'][k], b['fatigue'][k])
    return '\n'.join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('analyze')
    a.add_argument('wav')
    a.add_argument('--log')
    a.add_argument('--out')
    c = sub.add_parser('compare')
    c.add_argument('before')
    c.add_argument('after')
    p = sub.add_parser('pit')
    p.add_argument('pit_dir')
    p.add_argument('music_dir')
    p.add_argument('--out')
    args = ap.parse_args(argv)
    if args.cmd == 'pit':
        doc = pit_snr(args.pit_dir, args.music_dir)
        text = json.dumps(doc, indent=1)
        if args.out:
            Path(args.out).write_text(text + '\n')
        print(text)
        return 0
    if args.cmd == 'analyze':
        doc = analyse(args.wav, args.log)
        text = json.dumps(doc, indent=1)
        if args.out:
            Path(args.out).write_text(text + '\n')
        print(text)
        return 0
    print(compare(json.loads(Path(args.before).read_text()), json.loads(Path(args.after).read_text())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
