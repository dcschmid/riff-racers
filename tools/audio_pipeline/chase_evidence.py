#!/usr/bin/env python3
"""S4-30: the duel mix as the real engine played it, measured in the recording (tools/audio_pipeline/world_mix.py capture --mode music|musicfield --set racing.audio_music_only=1: the recording IS the soundtrack).

  chase_evidence.py natural                               how the race songs move by themselves (the yardstick of the duel mix's attack and release): docs/engineering/audio-sprint-4/chase-mix/natural-slope.json
  chase_evidence.py report DIR [--against DIR_A]          one run; with --against the run of the SAME script with `racing.music_chase=off` (A): the difference of the two recordings IS the duel mix
  chase_evidence.py fixture --run NAME=DIR[:A_DIR] ... --out FILE   several runs in one json (tests/fixtures/chase_mix_engine_1_14_1.json)

From the log (dev recorder `racing.audio_state=1`): MUSIC_DUEL (the raw duel the plan reads, every flip), MUSIC_STATE (the plan), MUSIC_CHASE (every change of the target of the mix), MUSIC_CHASE_G (the gain the
coordinator sets, every 0.1 s while it moves), MUSIC_SCRIPT (a scripted duel, pause, resume). From the recording (OpenAL Soft `wave`, music only): the K-weighted level (BS.1770, 400 ms windows every 100 ms) and the
10 ms steps. The two runs of a pair play the same music from the same start, so the K-weighted level of B minus that of A, aligned on the first seconds, is the gain the engine really applied; it is compared with the gain
the coordinator logged (the offset between the log's clock and the recording is the one that fits best, within 1.5 s).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kweight  # noqa: E402
import final_lap_evidence as fle  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
NATURAL = ROOT / 'docs/engineering/audio-sprint-4/chase-mix/natural-slope.json'
HOP = 0.1
WIN = 0.4


def measure_natural():
    """How fast the K-weighted level of every race song moves by itself (400 ms windows every 100 ms, the change over 0.5 s, in dB per second): the median and the 90th percentile."""
    import soundfile as sf
    music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
    out = {'method': 'K-weighted (BS.1770, ungated) level in 400 ms windows every 100 ms, |change over 0.5 s| / 0.5 s, over the whole file of the continuous race cue', 'tracks': {}}
    for tid, t in sorted(music['tracks'].items()):
        cue = music['cues'][t['continuous']]
        x, rate = sf.read(str(ROOT / cue['asset'].lstrip('/')))
        p = kweight.power(x, rate)
        win, hop = int(WIN * rate), int(HOP * rate)
        lv = np.array([kweight.lufs(p[a:a + win]) for a in range(0, len(p) - win, hop)])
        d = np.abs(lv[5:] - lv[:-5]) / 0.5
        out['tracks'][tid] = {'cue': t['continuous'], 'seconds': round(len(x) / rate, 1), 'lufs': round(float(kweight.lufs(p)), 1), 'median_db_s': round(float(np.median(d)), 2), 'p90_db_s': round(float(np.percentile(d, 90)), 2)}
    out['calmest_median_db_s'] = min(v['median_db_s'] for v in out['tracks'].values())
    out['calmest_p90_db_s'] = min(v['p90_db_s'] for v in out['tracks'].values())
    return out


def natural():
    out = measure_natural()
    NATURAL.parent.mkdir(parents=True, exist_ok=True)
    NATURAL.write_text(json.dumps(out, indent=1, sort_keys=True) + '\n')
    return out


def lines(log, tag):
    for line in log.splitlines():
        if (' ' + tag + ' ') in line or line.startswith(tag + ' '):
            yield line.split(tag + ' ', 1)[1].strip()


def parse_log(log):
    out = {'duel': [], 'plan': [], 'target': [], 'gain': [], 'script': []}
    for l in lines(log, 'MUSIC_DUEL'):
        w, r, v = l.split(',')
        out['duel'].append({'wall': float(w), 'race': float(r), 'duel': v == 'true'})
    for l in lines(log, 'MUSIC_STATE'):
        m = re.match(r'(\d+\.\d+),(\d+\.\d+),(\w+),(\w+),([\w ]+),(true|false),(\w+),(\w+)$', l)
        if m:
            out['plan'].append({'wall': float(m[1]), 'race': float(m[2]), 'from': m[3], 'to': m[4], 'why': m[5], 'chase': m[6] == 'true'})
    for l in lines(log, 'MUSIC_CHASE_G'):
        w, g = l.split(',')
        out['gain'].append((float(w), float(g)))
    for l in lines(log, 'MUSIC_CHASE'):
        if l.count(',') == 5:
            w, r, name, over, tgt, g = l.split(',')
            out['target'].append({'wall': float(w), 'race': float(r), 'plan': name, 'overlay': over == 'true', 'target_db': float(tgt), 'gain_db': float(g)})
    for l in lines(log, 'MUSIC_SCRIPT'):
        w, a, c = l.split(',')
        out['script'].append({'wall': float(w), 'action': a, 'clock': float(c)})
    return out


def blocks(x, rate, block_s=0.01):
    """The K-weighted power of the recording in 10 ms blocks (the mean over a block)."""
    p = kweight.power(x, rate)
    n = int(block_s * rate)
    m = len(p) // n
    return p[:m * n].reshape(m, n).mean(axis=1), p


def level_curve(b10):
    """K-weighted level (LUFS, ungated) of 400 ms windows every 100 ms from the 10 ms blocks; the time of a value is the START of its window."""
    k = int(round(WIN / 0.01))
    h = int(round(HOP / 0.01))
    out = []
    for a in range(0, len(b10) - k, h):
        out.append(-0.691 + 10 * math.log10(float(np.mean(b10[a:a + k])) + 1e-12))
    return np.array(out)


def align(b_a, b_b, seconds=25.0, search=6.0):
    """The lag (in 10 ms blocks) with which run B's recording lines up with run A's: the log envelopes of the first seconds, correlated."""
    n = int(seconds / 0.01)
    ea = 10 * np.log10(b_a[:n + int(search / 0.01)] + 1e-12)
    eb = 10 * np.log10(b_b[:n + int(search / 0.01)] + 1e-12)
    best, best_lag = -2.0, 0
    for lag in range(-int(search / 0.01), int(search / 0.01) + 1, 2):
        a0, b0 = max(0, lag), max(0, -lag)
        m = min(len(ea) - a0, len(eb) - b0, n)
        if m < n // 2:
            continue
        c = float(np.corrcoef(ea[a0:a0 + m], eb[b0:b0 + m])[0, 1])
        if c > best:
            best, best_lag = c, lag
    return best_lag, best


def fit_offset(times, gains, t_axis, diff, span=1.5, step=0.05):
    """The offset (s) of the log's clock against the recording's that makes the logged gain follow the recorded difference best: returns (offset, rms_dB). The gain is a piecewise-linear trace; the difference is the level of B minus A."""
    times = np.asarray(times)
    gains = np.asarray(gains)
    best = (None, 1e9)
    for off in np.arange(-span, span + 1e-9, step):
        model = np.interp(t_axis, times + off, gains, left=0.0, right=gains[-1])
        mask = np.isfinite(diff)
        rms = float(np.sqrt(np.mean((diff[mask] - model[mask]) ** 2)))
        if rms < best[1]:
            best = (float(off), rms)
    return best


def turns(values, min_db=0.5):
    """The turning points of a level curve with a prominence of `min_db` (a zigzag) and its legs down: (turns, legs_down)."""
    if len(values) < 2:
        return 0, 0
    direction, high, low = 0, values[0], values[0]
    n_turns = n_down = 0
    for v in values[1:]:
        high, low = max(high, v), min(low, v)
        if direction >= 0 and high - v >= min_db:
            n_turns += 1 if direction == 1 else 0
            n_down += 1
            direction, low = -1, v
        elif direction <= 0 and v - low >= min_db:
            n_turns += 1 if direction == -1 else 0
            direction, high = 1, v
    return n_turns, n_down


def raw_duel_study(ev, seconds):
    """What the raw duel did in the run and what the music would have done if it followed it at once (the event duck's 0.12 s, 3 dB) against what it did (the logged gain): the same race, two ways to follow the duel."""
    flips = ev['duel']
    if not flips:
        return None
    t0 = flips[0]['wall']
    grid = np.arange(t0, t0 + seconds, 0.01)
    raw = np.zeros(len(grid))
    state, k = False, 0
    for i, t in enumerate(grid):
        while k < len(flips) and flips[k]['wall'] <= t:
            state = flips[k]['duel']
            k += 1
        raw[i] = 1.0 if state else 0.0
    naive = np.zeros(len(grid))
    x = 0.0
    for i in range(len(grid)):
        x += ((-3.0 if raw[i] else 0.0) - x) * (1 - math.exp(-0.01 / 0.12))
        naive[i] = x
    out = {'raw_flips': len(flips), 'raw_on_s': round(float(raw.sum() * 0.01), 1), 'seconds': round(float(seconds), 1)}
    out['naive_turns'], out['naive_legs_down'] = turns(list(naive))
    if ev['gain']:
        tg = np.array([w for w, _ in ev['gain']])
        gv = np.array([g for _, g in ev['gain']])
        sampled = np.interp(grid, tg, gv, left=0.0, right=gv[-1])
        out['mix_turns'], out['mix_legs_down'] = turns(list(sampled))
    return out


def report(folder, against=None):
    import soundfile as sf
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    out = {'track': meta['track'], 'mode': meta['mode'], 'extra': meta.get('extra', []), 'finished': meta['finished'],
           'script_errors': sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l), 'music_voices_peak': max([int(m[1]) for m in re.finditer(r'peak_music=(\d+)', log)] or [0])}
    ev = parse_log(log)
    out['duel_flips'] = len(ev['duel'])
    out['plan'] = [{'race_s': round(p['race'], 2), 'to': p['to'], 'why': p['why'], 'chase': p['chase']} for p in ev['plan']]
    out['chase_phases'] = []
    start = None
    for p in ev['plan']:
        if p['to'] == 'CHASE':
            start = p['race']
        elif p['from'] == 'CHASE' and start is not None:
            out['chase_phases'].append({'start': round(start, 1), 'end': round(p['race'], 1), 'length': round(p['race'] - start, 1), 'ended_by': p['to']})
            start = None
    out['targets'] = [{'race_s': round(t['race'], 2), 'plan': t['plan'], 'overlay': t['overlay'], 'target_db': t['target_db']} for t in ev['target']]
    gains = np.array([g for _, g in ev['gain']]) if ev['gain'] else np.array([0.0])
    out['logged_gain'] = {'min_db': round(float(gains.min()), 2), 'max_db': round(float(gains.max()), 2), 'samples': len(ev['gain'])}
    if len(ev['gain']) > 3:
        t = np.array([w for w, _ in ev['gain']])
        g = gains
        # the steepest slope of the logged gain over 0.5 s
        grid = np.arange(t[0], t[-1] - 0.5, 0.05)
        vals = np.interp(grid, t, g)
        shift = np.interp(grid + 0.5, t, g)
        out['logged_gain']['steepest_db_s'] = round(float(np.max(np.abs(shift - vals)) / 0.5), 2)
    x, rate = sf.read(str(folder / 'output.wav'))
    out['recorded_s'] = round(len(x) / rate, 1)
    study = raw_duel_study(ev, len(x) / rate)
    if study:
        out['raw_duel_study'] = study
    b10, p = blocks(x, rate)
    out['_b10'] = b10
    t_rec0 = meta['ended'] - len(x) / rate
    if against is not None:
        xa, ra = sf.read(str(Path(against) / 'output.wav'))
        b10a, _ = blocks(xa, ra)
        lag, corr = align(b10a, b10)
        out['aligned'] = {'lag_s': round(lag * 0.01, 2), 'correlation': round(corr, 3)}
        out['_lag_s'] = lag * 0.01
        la_cs = np.concatenate([[0.0], np.cumsum(b10a)])
        lb_cs = np.concatenate([[0.0], np.cumsum(b10)])
        k = int(round(WIN / 0.01))
        h = int(round(HOP / 0.01))

        def level_at(cs, start):
            if start < 0 or start + k >= len(cs):
                return float('nan')
            return -0.691 + 10 * math.log10(float(cs[start + k] - cs[start]) / k + 1e-12)
        starts = list(range(0, len(b10) - k, h))
        t_axis = np.array(starts) * 0.01                      # the time of a window's start in B's recording

        def diff_with(lag_blocks):
            return np.array([level_at(lb_cs, i) - level_at(la_cs, i + lag_blocks) for i in starts])
        diff = diff_with(lag)
        # the stretches of a scripted pause (the music stands in both runs, but not at the same instant): left out, with a margin
        pause_rec = []
        begin_p = None
        for sc in ev['script']:
            if sc['action'] == 'pause':
                begin_p = sc['wall'] - t_rec0
            elif sc['action'] == 'resume' and begin_p is not None:
                pause_rec.append((begin_p - 0.8, sc['wall'] - t_rec0 + 0.8))
                begin_p = None
        out['_pause_rec'] = pause_rec
        # the final lap's cue starts at its own moment in each run (the lap fixture is not frame-exact): after it, A is lined up on the cue's start, not on the start of the race
        meta_a = json.loads((Path(against) / 'capture.json').read_text())
        log_a = (Path(against) / 'engine.log').read_text(errors='replace')

        def final_started(text):
            return next((float(l.split(',')[0]) for l in lines(text, 'MUSIC_FINAL_STARTED')), None)
        fb, fa = final_started(log), final_started(log_a)
        lag2, ts_b = None, None
        if fb and fa:
            ts_b = fb - t_rec0
            ts_a = fa - (meta_a['ended'] - len(xa) / ra)
            guess = int(round((ts_a - ts_b) / 0.01))
            ib = int((ts_b + 1.5) / 0.01)
            n = min(2000, len(b10) - ib - 1)
            eb = 10 * np.log10(b10[ib:ib + n] + 1e-12)
            best, lag2 = -2.0, guess
            for cand in range(guess - 60, guess + 61):
                if ib + cand < 0 or ib + cand + n > len(b10a):
                    continue
                c = float(np.corrcoef(eb, 10 * np.log10(b10a[ib + cand:ib + cand + n] + 1e-12))[0, 1])
                if c > best:
                    best, lag2 = c, cand
            out['aligned_final'] = {'lag_s': round(lag2 * 0.01, 2), 'correlation': round(best, 3), 'cue_started_apart_s': round(ts_a - ts_b, 2)}
            diff2 = diff_with(lag2)
            for j, ts in enumerate(t_axis):
                if ts + WIN < ts_b - 0.3:
                    continue                                      # before the cue: the alignment on the race's start
                diff[j] = diff2[j] if ts > ts_b + 1.0 else float('nan')          # the fade itself (0.8 s) is left out
        diff[t_axis < 3.0] = float('nan')                  # the fade-in of the music itself
        for lo, hi in pause_rec:
            diff[(t_axis + WIN > lo) & (t_axis < hi)] = float('nan')
        out['_t'] = t_axis
        out['_diff'] = diff
        if len(ev['gain']) > 3:
            # the log's wall clock against the recording: B's clock = wall - (end of the capture - recorded seconds); the fit refines it
            tw = np.array([w for w, _ in ev['gain']]) - t_rec0
            # a window's level belongs to its middle: shift the model by half a window
            off, rms = fit_offset(tw, gains, t_axis + WIN / 2, diff)
            model = np.interp(t_axis + WIN / 2, tw + off, gains, left=0.0, right=gains[-1])
            dev = np.abs(diff - model)[np.isfinite(diff)]
            out['fit'] = {'clock_offset_s': round(off, 2), 'rms_db': round(rms, 2), 'p95_abs_db': round(float(np.percentile(dev, 95)), 2), 'share_within_0_5_db': round(float(np.mean(dev <= 0.5)), 3), 'windows': int(len(dev))}
            out['_model'] = model
            # the plan's chase phases in the recording's own time (the wall clock of MUSIC_STATE, the fitted offset)
            phases, begin = [], None
            for p in ev['plan']:
                if p['to'] == 'CHASE' or (p['to'] == 'FINAL_LAP' and p['chase'] and begin is None):
                    begin = p['wall'] - t_rec0 + off
                elif begin is not None and (p['from'] == 'CHASE' and p['to'] != 'FINAL_LAP' or p['to'] in ('FINISH',) or (p['from'] == 'FINAL_LAP')):
                    phases.append([round(begin, 2), round(p['wall'] - t_rec0 + off, 2)])
                    begin = None
            out['_chase_rec'] = phases
            # how deep is the recorded difference where the log says the mix is at its depth
            depth = {}
            for name in sorted({round(t['target_db'], 2) for t in ev['target'] if t['target_db'] < 0}):
                mask = (np.abs(model - name) < 0.05) & np.isfinite(diff)
                if mask.sum() >= 10:
                    depth[str(name)] = {'recorded_median_db': round(float(np.median(diff[mask])), 2), 'recorded_p10_db': round(float(np.percentile(diff[mask], 10)), 2), 'recorded_p90_db': round(float(np.percentile(diff[mask], 90)), 2), 'windows': int(mask.sum())}
            out['depth'] = depth
            # the same where the mix is untouched: the recording of B against A is the same music (the noise of the method)
            mask0 = (np.abs(model) < 0.01) & np.isfinite(diff)
            if mask0.sum() >= 10:
                out['untouched'] = {'median_db': round(float(np.median(diff[mask0])), 2), 'p05_db': round(float(np.percentile(diff[mask0], 5)), 2), 'p95_db': round(float(np.percentile(diff[mask0], 95)), 2), 'windows': int(mask0.sum())}
            # the steepest slope of the recorded difference over 0.5 s, 1 s smoothing (a window of 400 ms smears an edge, so this is an upper bound of the true slope)
            # (the difference of two recordings is noisy at the windows' edges: median of 5 windows, change over 1 s)
            sm = np.array([np.nanmedian(diff[max(0, i - 2):i + 3]) if np.isfinite(diff[max(0, i - 2):i + 3]).any() else np.nan for i in range(len(diff))])
            out['recorded_steepest_db_s'] = round(float(np.nanmax(np.abs(sm[10:] - sm[:-10])) / 1.0), 2)
            # the click check: the biggest 10 ms level step (as a share of the level) in the minutes of the duel mix's edges, in B and in A at the same places
            edges = []                                        # runs of moving gain in the log's wall clock (gaps under 1.5 s are one run), then in the recording's time
            for (w, g), (w2, g2) in zip(ev['gain'], ev['gain'][1:]):
                if abs(g2 - g) > 0.001 and w2 - w < 0.35:        # neighbouring samples of one movement (the log is silent while the gain stands)
                    if edges and w - edges[-1][1] <= 1.5:
                        edges[-1][1] = w2
                    else:
                        edges.append([w, w2])
            edges = [[a_ - t_rec0 + off, z_ - t_rec0 + off] for a_, z_ in edges]
            clicks = []
            mono_b = x.mean(axis=1) if x.ndim > 1 else x
            mono_a = xa.mean(axis=1) if xa.ndim > 1 else xa
            for a_, z_ in edges:
                ref = math.sqrt(float(np.mean(mono_b[int(max(0, a_ - 0.5) * rate):int(max(0.1, a_) * rate)] ** 2))) or 1.0
                sb = fle.max_step_share(mono_b, rate, a_ - 0.1, z_ - a_ + 0.2, ref)
                ta = a_ + (lag2 if (lag2 is not None and a_ > ts_b + 1.0) else lag) * 0.01
                sa = fle.max_step_share(mono_a, ra, ta - 0.1, z_ - a_ + 0.2, ref)
                clicks.append({'from_s': round(a_, 1), 'to_s': round(z_, 1), 'step_share_b': round(sb, 3) if sb is not None else None, 'step_share_a': round(sa, 3) if sa is not None else None})
            out['edges'] = clicks
            ratios = [c['step_share_b'] / c['step_share_a'] for c in clicks if c['step_share_a'] and c['step_share_b']]
            if ratios:
                out['edge_step_ratio'] = {'max': round(max(ratios), 2), 'median': round(float(np.median(ratios)), 2), 'edges': len(ratios)}
    # the recorded level of the final lap's switch (S4-29's measure), when the run has one
    final = next((l for l in lines(log, 'MUSIC_FINAL')), None)
    out['final_switch'] = bool(final)
    # a scripted pause: silence while paused and the level after (the duel mix stands)
    pauses = []
    for s in ev['script']:
        if s['action'] in ('pause', 'resume'):
            pauses.append({'action': s['action'], 'wall': s['wall']})
    out['pauses'] = len(pauses)
    # the duel mix stands while the music is paused: no sample of a moving gain between a pause and its resume (the log is silent while the gain stands), and the gain on both sides of it
    held = []
    begin = None
    for sc in ev['script']:
        if sc['action'] == 'pause':
            begin = sc['wall']
        elif sc['action'] == 'resume' and begin is not None:
            during = [g for w, g in ev['gain'] if begin <= w <= sc['wall']]
            before = [g for w, g in ev['gain'] if w < begin]
            after = [g for w, g in ev['gain'] if w > sc['wall']]
            tgt = [t['target_db'] for t in ev['target'] if t['wall'] < begin]
            held.append({'paused_s': round(sc['wall'] - begin, 2), 'moving_samples_during': len(during), 'gain_before_db': round(before[-1], 2) if before else None, 'gain_after_db': round(after[0], 2) if after else None, 'target_db': tgt[-1] if tgt else None})
            begin = None
    out['pause_gain'] = held
    return out


def listen(a_dir, b_dir, out_dir, before=6.0, after=24.0):
    """The A/B listening set: for every chase phase the same stretch of the music without (A) and with (B) the duel mix, and both after each other (A, a second of silence, B). The recordings are the engine's own."""
    import soundfile as sf
    rb = report(b_dir, a_dir)
    xa, ra = sf.read(str(Path(a_dir) / 'output.wav'))
    xb, rb_rate = sf.read(str(Path(b_dir) / 'output.wav'))
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lag = rb['_lag_s']
    written = []
    for i, (start, _end) in enumerate(rb.get('_chase_rec', [])):
        tb = max(0.0, start - before)
        seg_b = xb[int(tb * rb_rate):int((tb + before + after) * rb_rate)]
        ta = max(0.0, tb + lag)
        seg_a = xa[int(ta * ra):int(ta * ra) + len(seg_b)]
        gap = np.zeros((int(rb_rate), seg_b.shape[1] if seg_b.ndim > 1 else 1))
        if seg_b.ndim == 1:
            gap = gap[:, 0]
        for name, seg in (('A_without_%d' % (i + 1), seg_a), ('B_with_%d' % (i + 1), seg_b), ('AB_%d' % (i + 1), np.concatenate([seg_a, gap, seg_b]))):
            sf.write(str(out / (name + '.wav')), seg, rb_rate, subtype='PCM_16')
            written.append(name)
    (out / 'README.txt').write_text('A = the music without the duel mix (racing.music_chase=off), B = with it, same script, same music, the engine\'s own recording (music only).\n'
                                    'AB_n = A, one second of silence, B. Each excerpt starts %.0f s before the plan says CHASE and runs %.0f s. Nobody has listened to these yet.\n' % (before, before + after))
    return written


def strip(o):
    return {k: v for k, v in o.items() if not k.startswith('_')}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('natural')
    r = sub.add_parser('report')
    r.add_argument('folder')
    r.add_argument('--against')
    li = sub.add_parser('listen')
    li.add_argument('--a', required=True)
    li.add_argument('--b', required=True)
    li.add_argument('--out', required=True)
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True, help='NAME=DIR or NAME=DIR:A_DIR')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'natural':
        print(json.dumps(natural(), indent=1, sort_keys=True))
        return 0
    if args.cmd == 'listen':
        print(listen(args.a, args.b, args.out))
        return 0
    if args.cmd == 'report':
        print(json.dumps(strip(report(args.folder, args.against)), indent=1, sort_keys=True))
        return 0
    doc = {'schema': 'rr-chase-mix-engine/1', 'engine': 'Defold 1.14.1 (debug), Vulkan Radeon 890M', 'method': 'world_mix.py capture --mode music|musicfield --set racing.audio_music_only=1 (OpenAL Soft wave backend); the pair: the same racing.music_script with and without racing.music_chase=off', 'runs': {}}
    for spec in args.run:
        name, _, rest = spec.partition('=')
        folder, _, against = rest.partition(':')
        doc['runs'][name] = strip(report(folder, against or None))
    Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    print('wrote', args.out, list(doc['runs']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
