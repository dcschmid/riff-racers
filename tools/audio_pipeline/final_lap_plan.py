#!/usr/bin/env python3
"""S4-29: the final lap's transition, as numbers: what the shipped files do against each other, where a switch from the race song to the final-lap cue may happen, and what a switch costs.

  final_lap_plan.py plan [--write]      measure the shipped race songs and final-lap cues, derive the data the coordinator needs (docs/engineering/audio-sprint-4/final-lap/plan.json); with --write the
                                        derived keys go into game/content/audio/music.json (tracks.<id>.transition_markers, final_lap_entry, final_lap_trim_db), nothing else is touched
  final_lap_plan.py simulate            the switch at 40 random places of the race song with the OLD rule (a fixed 2 s wait, a cosine cross-fade of amplitudes, the cue from its start) and with the NEW one
                                        (the next marker, a cross-fade of equal power, the cue from its entry, the trim): loudness before and after, the dip inside the fade, the jump, the bass
  final_lap_plan.py check               the data in music.json is what `plan` derives (exit 1 otherwise)

What is measured, and what is not: tempo and the beat times come from the onset envelope of tools/audio_pipeline/music_measure.py (a dynamic-programming beat tracker on top: Ellis 2007); the downbeat is the
beat phase (of four) whose accents are strongest, with a confidence (it is a guess; a bar is never claimed). Levels are RMS in dB over 2 s (not K-weighted: a loudness curve of the file, not LUFS), the integrated
LUFS and true peak are ffmpeg's. What a human hears (a riff that does not fit, a key clash) is `NOT MEASURED`.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import music_measure as mm  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MUSIC = ROOT / 'game/content/audio/music.json'
OUT = ROOT / 'docs/engineering/audio-sprint-4/final-lap'

# the numbers of the plan (design values, each an EAR question except where it says otherwise)
STEP_DB = 1.5              # the final-lap cue is this much louder than the race song (integrated LUFS of the files, at the same cue gain): "stronger", not a jump
PEAK_CEILING_DB = -1.0     # the true peak of the cue after the trim and the +1 dB the energy lift of the final lap adds (music.lua: dynamic_music) stays under this
ENERGY_LIFT_DB = 1.0       # music.lua: final_energy 1 dB
BASE_GAIN = 0.8            # music.lua: play(cue, .8, ...)
LEVEL_WINDOW_S = 2.0
ENTRY_SUSTAIN_S = 8.0      # the entry: from there on the cue is DENSE for this long: at least ENTRY_DENSITY of its 100 ms frames are within ENTRY_DROP_DB of the cue's median frame level
ENTRY_DROP_DB = 9.0        # (the palm-muted riffs rest between hits; a quiet intro or a breakdown shows as many frames far under the median)
ENTRY_DENSITY = 0.85
FIT_BELOW_DB, FIT_ABOVE_DB = 5.0, 1.0    # a marker is a good place if the race song there is at most 5 dB under the cue's entry level (a rise of up to 5 dB) and at most 1 dB over it
MIN_WAIT_S = 1.0           # the earliest switch after the hook (the lap counter is a moment, the music answers a moment later)
MAX_WAIT_S = 6.0           # the latest: without a good marker by then, switch anyway (the old rule's behaviour, later)
FADE_S = 0.8
RETURN_AFTER_S = 15.0      # the way back to the race song when a final-lap cue ends before the lap does (the frostfire cue is 60 s, a lap there 104 s): not the song's start (a restart), a downbeat of the song at least this far in
RETURN_SUSTAIN_S = 20.0    # ... from which the song stays at its usual level for this long (the mean level of the next 20 s at least the song's median)


def read_music():
    return json.loads(MUSIC.read_text())


def cue_path(music, cue):
    return ROOT / music['cues'][cue]['asset'].lstrip('/')


def rms_db(x):
    return 10 * math.log10(float(np.mean(x ** 2)) + 1e-12)


def level_curve(mono, rate, window_s=LEVEL_WINDOW_S, hop_s=0.5):
    n, h = int(window_s * rate), int(hop_s * rate)
    times = np.arange(0, max(1, len(mono) - n), h) / rate
    return times, np.array([rms_db(mono[int(t * rate):int(t * rate) + n]) for t in times])


def band_db(x, rate, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / rate)
    p = np.abs(np.fft.rfft(x * np.hanning(len(x)))) ** 2
    return 10 * math.log10(float(p[(f >= lo) & (f < hi)].sum()) / len(x) + 1e-12)


# ---- the beats --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def track_beats(env, period_frames, tight=100.0):
    """Dynamic-programming beat tracker (Ellis 2007): the beat sequence that maximises the onset strength on the beats minus a penalty for deviating from the period."""
    n = len(env)
    window = np.arange(-int(round(2 * period_frames)), -int(round(period_frames / 2)) + 1)
    cost = -tight * np.log(-window / period_frames) ** 2
    score = np.zeros(n)
    back = -np.ones(n, dtype=int)
    for i in range(n):
        idx = i + window
        ok = idx >= 0
        if not ok.any():
            score[i] = env[i]
            continue
        cand = score[idx[ok]] + cost[ok]
        k = int(np.argmax(cand))
        score[i] = env[i] + cand[k]
        back[i] = idx[ok][k]
    last = int(np.argmax(score[-int(period_frames):])) + n - int(period_frames)
    beats = [last]
    while back[beats[-1]] >= 0:
        beats.append(int(back[beats[-1]]))
    return np.array(beats[::-1], dtype=float)


def downbeats(beats, env, search=3):
    """The beat phase (of four) with the strongest accents -> (indices into `beats`, confidence): the mean accent of the best phase against the others, in standard deviations of the beat accents."""
    acc = np.array([env[max(0, int(b) - search):int(b) + search + 1].max() for b in beats])
    means = [float(acc[m::4].mean()) for m in range(4)]
    best = int(np.argmax(means))
    sd = float(acc.std()) + 1e-9
    conf = (means[best] - float(np.mean(means))) / sd
    return np.arange(best, len(beats), 4), round(conf, 2)


def refine(env, beats, search=2):
    """Beat times (s) from frames: the envelope's peak within +-`search` frames (the tracker lands on the grid, the onset on the frame)."""
    out = []
    for b in beats:
        a = max(0, int(b) - search)
        z = int(b) + search + 1
        out.append((a + int(np.argmax(env[a:z]))) / mm.FPS)
    return np.array(out)


# ---- one song --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def load_native(path):
    import soundfile as sf
    x, rate = sf.read(str(path))
    return x.astype(np.float64), rate


def analyse_race_song(path, bpm):
    stereo = mm.decode(path)
    mono = stereo.mean(axis=1)
    env = mm.onset_envelope(mono)
    period = 60.0 * mm.FPS / bpm
    beats = track_beats(env, period)
    t = refine(env, beats)
    down_idx, conf = downbeats(beats, env)
    return {'beats': t, 'downbeats': t[down_idx], 'downbeat_confidence': conf, 'beat_period_s': float(np.median(np.diff(t))), 'beat_jitter_ms': round(1000 * float(np.std(np.diff(t) - np.median(np.diff(t)))), 1)}


def entry_of(mono, rate, bar_s):
    """The first bar line of the cue from which it is dense (ENTRY_DENSITY of the 100 ms frames of the next ENTRY_SUSTAIN_S within ENTRY_DROP_DB of the cue's median frame): a cue that begins with a rest, a riser
    or a breakdown is entered after it; one that is dense from the start is entered at 0."""
    hop = int(0.1 * rate)
    frames = np.array([rms_db(mono[a:a + hop]) for a in range(0, len(mono) - hop, hop)])
    med = float(np.median(frames))
    need = int(ENTRY_SUSTAIN_S / 0.1)
    c = 0.0
    while int(c / 0.1) + need < len(frames):
        i = int(round(c / 0.1))
        if float(np.mean(frames[i:i + need] >= med - ENTRY_DROP_DB)) >= ENTRY_DENSITY:
            return round(c, 3), med
        c += bar_s
    return 0.0, med


def plan_track(music, name, track):
    cont, fin = cue_path(music, track['continuous']), cue_path(music, track['final_lap'])
    mmain, mfin = mm.measure(cont, loop=True), mm.measure(fin, loop=False)
    main_x, rate = load_native(cont)
    fin_x, _ = load_native(fin)
    main_m, fin_m = main_x.mean(axis=1), fin_x.mean(axis=1)
    _, lm = level_curve(main_m, rate)
    tf, lf = level_curve(fin_m, rate)
    bar = 4 * 60.0 / mfin['bpm']                                                  # a bar of the cue's own pulse: the entry is a bar line of the cue (it begins on the beat: grid at 0)
    entry, _ = entry_of(fin_m, rate, bar)
    entry_level = float(np.mean(lf[int(entry / 0.5):int(entry / 0.5) + int(ENTRY_SUSTAIN_S / 0.5)]))
    # the pulse of the race song: its measured tempo, the final cue's tempo in the same octave
    bpm = mmain['bpm']
    _, deviation, how = mm.tempo_match(mmain['bpm'], mfin['bpm'])
    key_rel = mm.key_relation(parse_key(mmain), parse_key(mfin))
    beat = analyse_race_song(cont, bpm)
    # the trim: the integrated loudness of the cue, at the same gain, STEP_DB above the race song; never so loud that the true peak (with the energy lift) passes the ceiling
    step_now = mfin['integrated_lufs'] - mmain['integrated_lufs']
    want = STEP_DB - step_now                                                   # dB to add to the cue
    ceiling = PEAK_CEILING_DB - (mfin['true_peak_dbtp'] + 20 * math.log10(BASE_GAIN) + ENERGY_LIFT_DB)      # dB the cue may still rise (negative: it must come down)
    trim = round(min(want, ceiling), 1)
    # the markers: the race song's downbeats where the song is at a fitting level for the cue's entry (after the trim)
    entry_after = entry_level + trim
    fit = []
    for d in beat['downbeats']:
        i = int(d / 0.5)
        if i < 4 or i + 4 >= len(lm):
            continue
        here = float(np.mean(lm[i:i + 4]))                                        # the race song over the 2 s after the marker
        before = float(np.mean(lm[max(0, i - 4):i]))                               # ... and over the 2 s before it
        if entry_after - FIT_BELOW_DB <= before and here <= entry_after + FIT_ABOVE_DB:
            fit.append(round(float(d), 3))
    # the way back: the first downbeat after RETURN_AFTER_S from which the race song is loud (the mean 2 s level over the next RETURN_SUSTAIN_S at least its median), not a restart at the song's start
    back = None
    med_main = float(np.median(lm))
    for d in beat['downbeats']:
        i = int(d / 0.5)
        if d >= RETURN_AFTER_S and i + int(RETURN_SUSTAIN_S / 0.5) < len(lm) and float(np.mean(lm[i:i + int(RETURN_SUSTAIN_S / 0.5)])) >= med_main:
            back = round(float(d), 3)
            break
    return {'track': name, 'continuous': track['continuous'], 'final_lap': track['final_lap'], 'sha256': {'continuous': mm_sha(cont), 'final_lap': mm_sha(fin)},
            'main': {'bpm': mmain['bpm'], 'key': mmain['key'], 'lufs': mmain['integrated_lufs'], 'true_peak': mmain['true_peak_dbtp'], 'duration_s': mmain['duration_s'], 'bass_db': round(band_db(main_m, rate, 20, 200), 1), 'high_db': round(band_db(main_m, rate, 2000, 16000), 1)},
            'final': {'bpm': mfin['bpm'], 'key': mfin['key'], 'lufs': mfin['integrated_lufs'], 'true_peak': mfin['true_peak_dbtp'], 'duration_s': mfin['duration_s'], 'bass_db': round(band_db(fin_m, rate, 20, 200), 1), 'high_db': round(band_db(fin_m, rate, 2000, 16000), 1)},
            'tempo': {'deviation_pct': deviation, 'how': how}, 'key_relation': key_rel,
            'step_lufs_now': round(step_now, 1), 'trim_db': trim, 'step_lufs_after': round(step_now + trim, 1),
            'entry_s': entry, 'return_s': back, 'entry_level_db': round(entry_level, 1), 'level_main_median_db': round(float(np.median(lm)), 1),
            'beat': {k: (round(v, 3) if isinstance(v, float) else v) for k, v in beat.items() if k not in ('beats', 'downbeats')},
            'downbeats_total': int(len(beat['downbeats'])), 'markers': fit, 'markers_share': round(len(fit) / max(1, len(beat['downbeats'])), 2)}


def mm_sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_key(measured):
    text = measured['key'] if isinstance(measured, dict) else measured
    tonic, mode = text.split()
    return {'tonic': mm.NOTES.index(tonic), 'mode': 'major' if mode == 'major' else 'minor'}


def plan():
    music = read_music()
    out = {'schema': 'rr-final-lap-plan/1', 'constants': {k: globals()[k] for k in ('STEP_DB', 'PEAK_CEILING_DB', 'ENERGY_LIFT_DB', 'BASE_GAIN', 'ENTRY_SUSTAIN_S', 'ENTRY_DROP_DB', 'FIT_BELOW_DB', 'FIT_ABOVE_DB', 'MIN_WAIT_S', 'MAX_WAIT_S', 'FADE_S')}, 'tracks': {}}
    for name, track in music['tracks'].items():
        if track.get('final_lap') and track['final_lap'] != track['main']:
            out['tracks'][name] = plan_track(music, name, track)
        else:
            out['tracks'][name] = {'track': name, 'final_lap': None, 'gap': 'no final-lap cue: the song goes on (route `keep`)'}
    return out


# ---- the simulation ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def render_switch(main_x, fin_x, rate, p, entry, trim_db, law, fade_s=FADE_S):
    """The mix around a switch at second `p` of the race song, as the coordinator would play it: 3 s of the song, the cross-fade (the cue from `entry`, `trim_db` louder), then 3 s of the cue."""
    i0, e0, n = int(p * rate), int(entry * rate), int(fade_s * rate)
    g = 10 ** (trim_db / 20)
    u = np.arange(n) / n
    k = 0.5 - 0.5 * np.cos(np.pi * u)
    w_in, w_out = (np.sqrt(k), np.sqrt(1 - k)) if law == 'power' else (k, 1 - k)
    pre = main_x[i0 - 3 * rate:i0]
    fade = main_x[i0:i0 + n] * w_out[:, None] + fin_x[e0:e0 + n] * (g * w_in)[:, None]
    post = fin_x[e0 + n:e0 + n + 3 * rate] * g
    return np.concatenate([pre, fade, post]), 3 * rate, n


def switch_metrics(mix, rate, start, n):
    """Level before (the 2 s up to the switch) and after (1 to 3 s after it), the deepest 100 ms inside the fade against the lower of the two (the dip), the bass (20-200 Hz) before and after."""
    mono = mix.mean(axis=1)
    hop = int(0.1 * rate)
    lv = [rms_db(mono[a:a + 4 * hop]) for a in range(0, len(mono) - 4 * hop, hop)]            # 400 ms windows: a rest between two chugs is music, not a dip
    s0 = start // hop
    before = float(np.mean(lv[s0 - 20:s0 - 2]))
    after = float(np.mean(lv[s0 + 10:s0 + 30]))
    inside = min(lv[s0 - 1:s0 + int(n / hop) + 1])
    return {'before_db': before, 'after_db': after, 'jump_db': after - before, 'dip_db': min(before, after) - inside,
            'bass_jump_db': band_db(mono[start + int(1.0 * rate):start + int(3.0 * rate)], rate, 20, 200) - band_db(mono[start - int(2.0 * rate):start], rate, 20, 200)}


def stored_plan():
    return json.loads((OUT / 'plan.json').read_text())


def simulate(count=40, seed=731):
    music = read_music()
    plan_data = stored_plan()
    rng = np.random.default_rng(seed)
    out = {'schema': 'rr-final-lap-simulation/1', 'count': count, 'seed': seed, 'tracks': {}}
    for name, t in plan_data['tracks'].items():
        if not t.get('final_lap'):
            continue
        main_x, rate = load_native(cue_path(music, t['continuous']))
        fin_x, _ = load_native(cue_path(music, t['final_lap']))
        dur = len(main_x) / rate
        res = {}
        random_places = [float(p) for p in rng.uniform(4, dur - 8, count)]
        marker_places = [float(rng.choice(t['markers'])) for _ in range(count)] if t['markers'] else []
        # four steps from the old rule to the new one, so that each change is measured on its own: the law of the fade, then the entry and the trim, then the places (the markers)
        for label, law, entry, trim, places in (
                ('old', 'amplitude', 0.0, 0.0, random_places),
                ('power', 'power', 0.0, 0.0, random_places),
                ('power+entry+trim', 'power', t['entry_s'], t['trim_db'], random_places),
                ('new', 'power', t['entry_s'], t['trim_db'], marker_places)):
            rows = [switch_metrics(*(lambda r: (r[0], rate, r[1], r[2]))(render_switch(main_x, fin_x, rate, p, entry, trim, law))) for p in places if 3 < p < dur - 8]
            if rows:
                res[label] = {k: {'median': round(float(np.median([r[k] for r in rows])), 1), 'worst': round(float(max(r[k] for r in rows) if k == 'dip_db' else max(rows, key=lambda r: abs(r[k]))[k]), 1)} for k in ('jump_db', 'dip_db', 'bass_jump_db')}
                res[label]['places'] = len(rows)
        out['tracks'][name] = res
    return out


# ---- music.json ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
def derived_keys(entry):
    return {'transition_markers': entry['markers'], 'final_lap_entry': entry['entry_s'], 'final_lap_trim_db': entry['trim_db'], 'final_lap_return': entry['return_s']}


def write_music(plan_data):
    music = read_music()
    for name, entry in plan_data['tracks'].items():
        if entry.get('final_lap'):
            music['tracks'][name].update(derived_keys(entry))
    MUSIC.write_text(json.dumps(music, indent=2, ensure_ascii=False) + '\n')


def check():
    """The data in music.json is what the stored plan derives, and the stored plan was made from the files that ship (their hashes). A new plan is `plan` (minutes); this is seconds."""
    music, plan_data = read_music(), stored_plan()
    problems = []
    for name, entry in plan_data['tracks'].items():
        if not entry.get('final_lap'):
            continue
        for key, sha in entry['sha256'].items():
            if mm_sha(cue_path(music, music['tracks'][name][key])) != sha:
                problems.append('%s %s: the file changed since the plan was made (run `plan`)' % (name, key))
        for k, v in derived_keys(entry).items():
            if music['tracks'][name].get(k) != v:
                problems.append('%s %s: music.json has %r, the plan derives %r' % (name, k, music['tracks'][name].get(k), v))
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('plan')
    p.add_argument('--write', action='store_true')
    sub.add_parser('simulate')
    sub.add_parser('check')
    args = ap.parse_args(argv)
    if args.cmd == 'plan':
        data = plan()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'plan.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
        if args.write:
            write_music(data)
        for name, t in data['tracks'].items():
            if t.get('final_lap'):
                print('%-17s tempo %s %s | key %s | step %+.1f -> %+.1f dB (trim %+.1f) | entry %.1f s | downbeats %d, fitting %d (%.0f %%), confidence %.1f' % (
                    name, t['tempo']['deviation_pct'], t['tempo']['how'], t['key_relation'], t['step_lufs_now'], t['step_lufs_after'], t['trim_db'], t['entry_s'], t['downbeats_total'], len(t['markers']), 100 * t['markers_share'], t['beat']['downbeat_confidence']))
            else:
                print('%-17s %s' % (name, t['gap']))
        return 0
    if args.cmd == 'simulate':
        data = simulate()
        OUT.mkdir(parents=True, exist_ok=True)
        (OUT / 'simulation.json').write_text(json.dumps(data, indent=1, sort_keys=True) + '\n')
        for name, res in data['tracks'].items():
            for label, r in res.items():
                print('%-17s %-16s jump %+.1f (worst %+.1f) | dip %.1f (worst %.1f) | bass jump %+.1f (worst %+.1f) | %d places' % (name, label, r['jump_db']['median'], r['jump_db']['worst'], r['dip_db']['median'], r['dip_db']['worst'], r['bass_jump_db']['median'], r['bass_jump_db']['worst'], r['places']))
        return 0
    problems = check()
    for line in problems:
        print('PROBLEM:', line)
    print('FINAL LAP DATA %s' % ('FAIL' if problems else 'PASS'))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main())
