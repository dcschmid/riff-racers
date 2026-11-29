#!/usr/bin/env python3
"""S4-29: the final lap's transition as the real engine played it, measured in the recording (tools/audio_pipeline/world_mix.py capture --mode music --set racing.audio_music_only=1: the recording is the soundtrack).

  final_lap_evidence.py report DIR                      one run
  final_lap_evidence.py fixture --run NAME=DIR ... --out FILE   several runs in one json (tests/fixtures/final_lap_engine_1_14_1.json)

From the log (dev recorder `racing.audio_state=1`): MUSIC_FINAL (the moment the coordinator asked for the cue, the marker it switched on, the wait, the race song's clock, whether the bank was resident), MUSIC_FINAL_STARTED
(the voice exists), MUSIC_SCRIPT (a scripted restart, pause or resume), MUSIC_STATE (the plan). From the recording (OpenAL Soft `wave`, music only): the level (RMS, 400 ms windows every 100 ms) before and after the
switch, the deepest window inside the fade, the bass (20-200 Hz) before and after, the biggest level step between two 10 ms windows inside the fade and after a restart (a voice that is cut at once falls by 20 dB or
more in one step, a voice that fades out by a few dB), and where in its file the cue plays (the envelope of the recording against the envelope of the file: `start_time` honoured or not).
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402
import kweight  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def rms_db(x):
    return 10 * math.log10(float(np.mean(x ** 2)) + 1e-12)


def band_db(x, rate, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / rate)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    return 10 * math.log10(float(p[(f >= lo) & (f < hi)].sum()) / len(x) + 1e-12)


def lines(log, tag):
    for line in log.splitlines():
        if (' ' + tag + ' ') in line:
            yield line.split(tag + ' ', 1)[1].strip()


def envelope(mono, rate, hop_s=0.1):
    h = int(hop_s * rate)
    return np.array([rms_db(mono[a:a + h]) for a in range(0, len(mono) - h, h)])


def max_step_db(mono, rate, start, length, window_s=0.01):
    """The biggest level change between two neighbouring 10 ms windows in [start, start+length] (s)."""
    h = int(window_s * rate)
    a = int(max(0, start) * rate)
    seg = mono[a:a + int(length * rate)]
    lv = np.array([rms_db(seg[i:i + h]) for i in range(0, len(seg) - h, h)])
    return float(np.max(np.abs(np.diff(lv)))) if len(lv) > 1 else None


def max_step_share(mono, rate, start, length, reference, window_s=0.01):
    """The biggest change of the linear level between two neighbouring 10 ms windows in [start, start+length], as a share of the level `reference` (RMS, linear): a voice that is cut at once falls by about 1.0 in one step,
    one that fades out over 0.2 s by about 0.08 (10 ms of 200 ms of a half cosine). In dB the end of every fade looks like a cliff; as a share of the level it does not."""
    h = int(window_s * rate)
    a = int(max(0, start) * rate)
    seg = mono[a:a + int(length * rate)]
    lv = np.array([math.sqrt(float(np.mean(seg[i:i + h] ** 2))) for i in range(0, len(seg) - h, h)])
    return float(np.max(np.abs(np.diff(lv))) / reference) if len(lv) > 1 else None


def where_in_file(mono, rate, t_start, file_env, expected, seconds=8.0, wait=1.2):
    """Which second of a file the recording plays from: the envelope of `seconds` of the recording (from `wait` s after the start, the fade is over) against the file's, by correlation. Looped music repeats itself, so the
    best match anywhere can be a repeat: the answer is the correlation AT the expected second (the best within +-0.3 s of it) next to the best anywhere; the claim 'plays from the expected second' holds if the first is as good as the second."""
    rec = envelope(mono[int((t_start + wait) * rate):int((t_start + wait + seconds) * rate)], rate)
    n = len(rec)

    def corr_at(lag):
        ref = file_env[lag:lag + n]
        if lag < 0 or len(ref) < n or np.std(ref) < 1e-6 or np.std(rec) < 1e-6:
            return -2.0
        return float(np.corrcoef(rec, ref)[0, 1])
    best, best_lag = -2.0, None
    for lag in range(0, len(file_env) - n):
        c = corr_at(lag)
        if c > best:
            best, best_lag = c, lag
    centre = int(round((expected + wait) * 10))
    near = max(((corr_at(l), l) for l in range(centre - 3, centre + 4)), default=(-2.0, centre))
    return {'best_s': None if best_lag is None else round(best_lag * 0.1 - wait, 1), 'best_corr': round(best, 2), 'expected_s': expected, 'expected_corr': round(near[0], 2), 'expected_found_s': round(near[1] * 0.1 - wait, 1)}


def music_cues(track):
    music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
    t = music['tracks'][track]
    return {'main_asset': music['cues'][t['main']]['asset'].lstrip('/')}


def report(folder):
    import soundfile as sf
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    x, rate = sf.read(str(folder / 'output.wav'))
    mono = x.mean(axis=1) if x.ndim > 1 else x
    kp = kweight.power(x, rate)                                    # K-weighted (BS.1770) power: every level in this report is a loudness (LUFS, ungated), only the 10 ms steps (clicks) are on the plain samples

    def L(a, b):
        return kweight.lufs(kp[int(a * rate):int(b * rate)])
    t0 = meta['ended'] - len(mono) / rate
    out = {'track': meta['track'], 'mode': meta['mode'], 'extra': meta.get('extra', []), 'finished': meta['finished'], 'script_errors': sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l), 'recorded_s': round(len(mono) / rate, 1)}
    final = next((l for l in lines(log, 'MUSIC_FINAL')), None)
    started = next((l for l in lines(log, 'MUSIC_FINAL_STARTED')), None)
    out['events'] = {'final': final, 'started': started, 'script': list(lines(log, 'MUSIC_SCRIPT'))}
    if final:
        m = re.match(r'(\d+\.\d+),(\w+),(\w+),marker=(\S+),age=([\d.]+),time=([\d.]+),resident=(.+?),entry=([\d.]+),trim=(-?[\d.]+)', final)
        out['switch'] = {'wall': float(m[1]), 'cue': m[3], 'marker': None if m[4] == 'nil' else float(m[4]), 'age_s': float(m[5]), 'song_clock_s': float(m[6]), 'resident': m[7] != 'nil' and m[7] != 'false', 'entry_s': float(m[8]), 'trim_db': float(m[9])}
        if out['switch']['marker'] is not None:
            out['switch']['past_marker_ms'] = round(1000 * (out['switch']['song_clock_s'] - out['switch']['marker']), 1)
    if started:
        s = re.match(r'(\d+\.\d+),(\w+),entry=([\d.]+)', started)
        ts = float(s[1]) - t0                                         # the cue's start in the recording's own time
        fade = 0.8
        pre = mono[int((ts - 2.0) * rate):int(ts * rate)]
        post = mono[int((ts + 1.0) * rate):int((ts + 3.0) * rate)]
        hop = int(0.1 * rate)
        win = [kweight.lufs(kp[a:a + 4 * hop]) for a in range(int((ts - 0.2) * rate), int((ts + fade + 0.2) * rate), hop)]
        before, after = L(ts - 2.0, ts), L(ts + 1.0, ts + 3.0)
        out['transition'] = {'before_db': round(before, 1), 'after_db': round(after, 1), 'jump_db': round(after - before, 1), 'dip_db': round(min(before, after) - min(win), 1),
                             'bass_jump_db': round(band_db(post, rate, 20, 200) - band_db(pre, rate, 20, 200), 1), 'biggest_step_share': round(max_step_share(mono, rate, ts - 0.1, fade + 0.3, math.sqrt(float(np.mean(pre ** 2)))), 2)}
        music = json.loads((ROOT / 'game/content/audio/music.json').read_text())
        cue = music['cues'].get(s[2])
        if cue:
            data, frate = sf.read(str(ROOT / cue['asset'].lstrip('/')))
            fenv = envelope(data.mean(axis=1) if data.ndim > 1 else data, frate)
            w = where_in_file(mono, rate, ts, fenv, float(s[3]))
            out['transition']['plays_from'] = w
            out['transition']['plays_from_s'] = w['best_s']
            out['transition']['plays_from_correlation'] = w['best_corr']
    # the way back to the race song when the cue ends before the lap does
    back = next((l for l in lines(log, 'MUSIC_FINAL_BACK')), None)
    if back:
        m = re.match(r'(\d+\.\d+),(\w+),entry=([\d.]+),cue_time=([\d.]+)', back)
        tb = float(m[1]) - t0
        track = music_cues(meta['track'])
        data, frate = sf.read(str(ROOT / track['main_asset']))
        # the race song plays only until the flag (then the results music): the windows end there
        flag = next((float(l.split(',')[0]) - t0 for l in lines(log, 'MUSIC_STATE') if ',FINISH,' in l), None)
        room = 2.0 if flag is None else min(2.0, flag - tb - 1.0)
        pre_l, post_l = L(tb - 2.0, tb), (L(tb + 1.0, tb + 1.0 + room) if room >= 1.0 else None)
        until = None if flag is None else flag - (tb + 1.4)
        w = where_in_file(mono, rate, tb, envelope(data.mean(axis=1) if data.ndim > 1 else data, frate), float(m[3]), seconds=min(8.0, until) if until is not None else 8.0, wait=1.4) if (until is None or until >= 3.0) else None
        out['way_back'] = {'wall': float(m[1]), 'entry_s': float(m[3]), 'cue_clock_s': float(m[4]), 'before_db': round(pre_l, 1), 'after_db': None if post_l is None else round(post_l, 1), 'jump_db': None if post_l is None else round(post_l - pre_l, 1),
                           'plays_from': w, 'plays_from_s': w and w['best_s'], 'plays_from_correlation': w and w['best_corr'], 'seconds_before_the_flag': None if flag is None else round(flag - tb, 1)}
    # a scripted restart / pause: the biggest 10 ms level step around it
    scripts = []
    for line in lines(log, 'MUSIC_SCRIPT'):
        m = re.match(r'(\d+\.\d+),(\w+),([\d.]+)', line)
        ts = float(m[1]) - t0
        entry = {'action': m[2], 'at_s': round(ts, 2)}
        if m[2] == 'restart':
            ref = math.sqrt(float(np.mean(mono[int((ts - .5) * rate):int(ts * rate)] ** 2)))
            entry['biggest_step_share'] = round(max_step_share(mono, rate, ts - 0.05, 0.6, ref), 2)
            entry['level_before_db'] = round(L(ts - .5, ts), 1)
            # the level 20 ms windows after the restart against the level before it: a voice that is cut at once leaves silence within 20 ms (the new one fades in from nothing), one that fades out over 0.2 s is still there
            entry['level_vs_before_db'] = {str(d): round(L(ts + d, ts + d + .02) - entry['level_before_db'], 1) for d in (0.0, 0.03, 0.06, 0.1, 0.15, 0.2, 0.3, 0.5, 1.0)}
        if m[2] == 'pause':
            entry['silent_after_ms'] = None
            seg = mono[int(ts * rate):int((ts + 1.0) * rate)]
            lv = [rms_db(seg[i:i + int(.01 * rate)]) for i in range(0, len(seg) - int(.01 * rate), int(.01 * rate))]
            below = [i for i, v in enumerate(lv) if v < -70]
            entry['silent_after_ms'] = (below[0] * 10) if below else None
            entry['level_in_pause_db'] = round(L(ts + .5, ts + 1.0), 1)
            entry['level_before_db'] = round(L(ts - .5, ts), 1)
        if m[2] == 'resume':
            # the music comes back where it stopped: the level in the second after the resume against the second before the pause, and the biggest 10 ms step in the first 400 ms (a click would be a step of the whole level)
            before = next((e for e in reversed(scripts) if e['action'] == 'pause'), None)
            seg = mono[int(ts * rate):int((ts + 1.0) * rate)]
            entry['level_after_db'] = round(L(ts, ts + 1.0), 1)
            if before is not None:
                entry['level_vs_before_pause_db'] = round(entry['level_after_db'] - before['level_before_db'], 1)
            ref = math.sqrt(float(np.mean(seg ** 2))) or 1.0
            entry['biggest_step_share'] = round(max_step_share(mono, rate, ts - 0.02, 0.4, ref), 2)
            # the same measure in 60 windows of the unscripted race part of the music (20 s .. 70 s after the start): what the music itself does; the resume is a click only if it is above all of them
            t_race = 20.0
            ctrl = [max_step_share(mono, rate, t_race + k * 0.8, 0.4, ref) for k in range(60)]
            entry['control_step_share'] = {'median': round(float(np.median(ctrl)), 2), 'max': round(float(np.max(ctrl)), 2)}
        scripts.append(entry)
    out['scripted'] = scripts
    out['music_voices_peak'] = max([int(m[1]) for m in re.finditer(r'peak_music=(\d+)', log)] or [0])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('report')
    r.add_argument('folder')
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True)
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'report':
        print(json.dumps(report(args.folder), indent=1, sort_keys=True))
        return 0
    doc = {'schema': 'rr-final-lap-engine/1', 'engine': 'Defold 1.14.1 (debug), Vulkan Radeon 890M, OpenAL Soft wave backend, music only', 'runs': {}}
    for spec in args.run:
        name, _, folder = spec.partition('=')
        doc['runs'][name] = report(folder)
    Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return 0


if __name__ == '__main__':
    sys.exit(main())
