#!/usr/bin/env python3
"""S4-29: the final lap's transition, as numbers: what the shipped files do against each other, where a switch from the race song to the final-lap cue may happen, and what a switch costs.

  final_lap_plan.py plan [--write]      measure the shipped race songs and final-lap cues, derive the data the coordinator needs (docs/engineering/audio-sprint-4/final-lap/plan.json); with --write the
                                        derived keys go into game/content/audio/music.json (tracks.<id>.transition_markers, final_lap_entry, final_lap_trim_db), nothing else is touched
  final_lap_plan.py simulate            the switch at 40 random places of the race song with the OLD rule (a fixed 2 s wait, a cosine cross-fade of amplitudes, the cue from its start) and with the NEW one
                                        (the next marker, a cross-fade of equal power, the cue from its entry, the trim): loudness before and after, the dip inside the fade, the jump, the bass
  final_lap_plan.py check               the data in music.json is what `plan` derives (exit 1 otherwise)

What is measured, and what is not: tempo and the beat times come from the onset envelope of tools/audio_pipeline/music_measure.py (a dynamic-programming beat tracker on top: Ellis 2007); the bar line is the
beat phase (of four) that three independent features agree on (the accent of the onsets, the accent of the bass onsets, the change of the harmony into the beat), with a margin and a consistency over eight parts
of the song: where they do not agree the song's bar line is NOT claimed and the markers are beats, not bars. Levels are K-weighted (ITU-R BS.1770, tools/audio_pipeline/kweight.py: windows of 0.1 to 2 s, ungated: a loudness curve of the file), the
integrated LUFS and true peak are ffmpeg's. What a human hears (a riff that does not fit, a key clash) is `NOT MEASURED`.
"""
import argparse
import hashlib
import json
import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

sys.path.insert(0, str(Path(__file__).resolve().parent))
import music_measure as mm  # noqa: E402
import kweight  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
MUSIC = ROOT / 'game/content/audio/music.json'
OUT = ROOT / 'docs/engineering/audio-sprint-4/final-lap'

# the numbers of the plan (design values, each an EAR question except where it says otherwise)
STEP_DB = 1.5              # the final-lap cue is this much louder than the race song (integrated LUFS of the files, at the same cue gain): "stronger", not a jump
PEAK_CEILING_DB = -1.0     # the true peak of the cue after the trim and the +1 dB the energy lift of the final lap adds (music.lua: dynamic_music) stays under this
ENERGY_LIFT_DB = 1.0       # music.lua: final_energy 1 dB
BASE_GAIN = 1.0            # music.lua: RACE_GAIN and FINAL_GAIN
LEVEL_WINDOW_S = 2.0
ENTRY_SUSTAIN_S = 8.0      # the entry: from there on the cue is DENSE for this long: at least ENTRY_DENSITY of its 100 ms frames are within ENTRY_DROP_DB of the cue's median frame level
ENTRY_DROP_DB = 9.0        # (the palm-muted riffs rest between hits; a quiet intro or a breakdown shows as many frames far under the median)
ENTRY_DENSITY = 0.85
FIT_BELOW_DB, FIT_ABOVE_DB = 5.0, 1.0    # a marker is a good place if the race song there is at most 5 dB under the cue's entry level (a rise of up to 5 dB) and at most 1 dB over it
ENTRY_SEARCH_S = 20.0      # the entry is one of the DENSE bar lines of the first 20 s of the cue: the first at which the simulated switch (the coordinator's own) dips at most ENTRY_DIP_MAX_DB in the median ...
ENTRY_DIP_MAX_DB = 1.0
ENTRY_TRIM_SLACK_DB = 1.5  # ... and the trim that makes the LOCAL step (the median jump at the switch) STEP_DB is within this of the trim the integrated loudness asks for (a soft opening would need a trim that is
                           # too loud for the rest of the cue, a hard one too quiet): else the one with the smallest dip + slack
PHASE_MARGIN, PHASE_CONSISTENCY = 0.4, 0.5      # the bar line of the race song is claimed if the three features' summed phase score leads by 0.4 SD and 4 of 8 parts of the song agree on it
MARKER_DIP_MAX_DB = 2.0    # a fitting marker is kept if the simulated switch there dips at most this much (400 ms windows, K-weighted) ...
MARKER_JUMP_MIN_DB = -1.0  # ... and does not drop more than this (the final lap is not quieter than the lap before)
MARKER_JUMP_MAX_DB = 4.5   # ... nor jumps up more than this (the final lap is stronger, not a step: Cathedral had markers at +7 dB where its race song is quiet)
MARKER_KEEP_MIN = 8        # (if fewer pass, the 8 with the smallest dips are kept)
LEAVE_JUMP_MAX_DB = 3.0    # the cue is left (back to the race song at its return marker) at the LATEST second at which the race song there is at most this much louder than the last 2 s of the cue (after the trim): files that
                           # fade out in their last seconds (F-19) are not played into the fade
LEAVE_MIN_AFTER_ENTRY_S = 20.0
LEAVE_WINDOW = LEVEL_WINDOW_S
MIN_WAIT_S = 1.0           # the earliest switch after the hook (the lap counter is a moment, the music answers a moment later)
MAX_WAIT_S = 6.0           # the latest: without a good marker by then, switch anyway (the old rule's behaviour, later)
FADE_S = 0.8
RETURN_AFTER_S = 15.0      # the way back to the race song when a final-lap cue ends before the lap does (the frostfire cue is 60 s, a lap there 104 s): not the song's start (a restart), a downbeat of the song at least this far in
RETURN_SUSTAIN_S = 20.0    # ... from which the song stays at its usual level for this long (the mean level of the next 20 s at least the song's median)


def read_music():
    return json.loads(MUSIC.read_text())


def cue_path(music, cue):
    return ROOT / music['cues'][cue]['asset'].lstrip('/')


def level_curve(power, rate, window_s=LEVEL_WINDOW_S, hop_s=0.5):
    """The K-weighted loudness (LUFS, ungated) of windows of `window_s` every `hop_s`; `power` is kweight.power of the file."""
    n, h = int(window_s * rate), int(hop_s * rate)
    times = np.arange(0, max(1, len(power) - n), h) / rate
    return times, np.array([kweight.lufs(power[int(t * rate):int(t * rate) + n]) for t in times])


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


def phase_scores(values):
    """Per beat phase (of four) the mean of the z-scored feature at that phase."""
    v = np.asarray(values, float)
    v = (v - v.mean()) / (v.std() + 1e-9)
    return np.array([v[m::4].mean() for m in range(4)])


def accent(env, beats, search=3):
    return np.array([env[max(0, int(b) - search):int(b) + search + 1].max() for b in beats])


def chroma_novelty(mono, rate, beat_times):
    """How much the harmony changes INTO each beat: 1 - the cosine of the pitch-class profiles of the beat interval before and of the one starting at it (profiles from a 4096-point STFT, 65 Hz to 2 kHz)."""
    nfft, hop = 4096, 1024
    frames = np.lib.stride_tricks.sliding_window_view(mono, nfft)[::hop]
    spec = np.abs(np.fft.rfft(frames * np.hanning(nfft), axis=1))
    f = np.fft.rfftfreq(nfft, 1 / rate)
    sel = (f > 65) & (f < 2000)
    pc = (np.round(12 * np.log2(f[sel] / 440.0)).astype(int) + 9) % 12
    chroma = np.stack([spec[:, sel][:, pc == k].sum(axis=1) for k in range(12)], axis=1)
    ft = (np.arange(len(spec)) * hop + nfft / 2) / rate
    prof = []
    for i in range(len(beat_times) - 1):
        m = (ft >= beat_times[i] + 0.05) & (ft < beat_times[i + 1] - 0.05)
        c = chroma[m].mean(axis=0) if m.any() else np.zeros(12)
        prof.append(c / (np.linalg.norm(c) + 1e-9))
    prof = np.array(prof)
    nov = np.zeros(len(beat_times))
    nov[1:len(prof)] = 1 - np.sum(prof[1:] * prof[:-1], axis=1)
    nov[len(prof):] = float(nov[1:len(prof)].mean()) if len(prof) > 2 else 0.0
    return nov


def downbeats(beats, env, low_env=None, novelty=None):
    """The beat phase (of four) the features agree on -> (indices into `beats`, info). The features: the accent of the onsets, the accent of the bass onsets (`low_env`), the change of the harmony into the beat
    (`novelty`, per beat); the phase is the argmax of the sum of their z-scored phase scores. info: `margin` (the lead of the best phase over the second, in the units of the summed scores), `consistency`
    (the share of eight parts of the song in which the best phase of that part is the same), `features` (how many were used), `agree` (how many features alone point at it), `grid` ('bar' if margin and
    consistency pass PHASE_MARGIN / PHASE_CONSISTENCY, else 'beat': the song's bar line is not claimed)."""
    feats = [accent(env, beats)]
    if low_env is not None:
        feats.append(accent(low_env, beats))
    if novelty is not None:
        feats.append(np.asarray(novelty, float))
    scores = [phase_scores(f) for f in feats]
    total = sum(scores)
    best = int(np.argmax(total))
    order = np.sort(total)
    part = len(beats) // 8
    parts = []
    for k in range(8):
        seg = sum(phase_scores(f[k * part:(k + 1) * part]) for f in feats) if part >= 8 else total
        parts.append((int(np.argmax(seg)) + k * part) % 4)
    consistency = float(np.mean([q == best for q in parts]))
    margin = float(order[-1] - order[-2])
    info = {'margin': round(margin, 2), 'consistency': round(consistency, 2), 'features': len(feats), 'agree': int(sum(int(np.argmax(sc)) == best for sc in scores)),
            'grid': 'bar' if (margin >= PHASE_MARGIN and consistency >= PHASE_CONSISTENCY) else 'beat'}
    return np.arange(best, len(beats), 4), info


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


def analyse_race_song(path, bpm, native_mono=None, native_rate=None):
    stereo = mm.decode(path)
    mono = stereo.mean(axis=1)
    env = mm.onset_envelope(mono)
    low_env = mm.onset_envelope(sosfilt(butter(4, 200, btype='low', fs=mm.RATE, output='sos'), mono))
    period = 60.0 * mm.FPS / bpm
    beats = track_beats(env, period)
    t = refine(env, beats)
    novelty = chroma_novelty(native_mono, native_rate, t) if native_mono is not None else None
    down_idx, info = downbeats(beats, env, low_env, novelty)
    return {'beats': t, 'downbeats': t[down_idx], 'bar_phase': info, 'beat_period_s': float(np.median(np.diff(t))), 'beat_jitter_ms': round(1000 * float(np.std(np.diff(t) - np.median(np.diff(t)))), 1)}


def entry_candidates(power, rate, bar_s):
    """The bar lines of the cue the final lap may enter at: those of the first ENTRY_SEARCH_S from which the cue is DENSE (ENTRY_DENSITY of the 100 ms frames of the next ENTRY_SUSTAIN_S within ENTRY_DROP_DB of the
    cue's median frame: a cue that begins with a rest, a riser or a breakdown is entered after it). A cue that is dense from the start has 0 among them. -> ([seconds], median frame level)."""
    hop = int(0.1 * rate)
    frames = np.array([kweight.lufs(power[a:a + hop]) for a in range(0, len(power) - hop, hop)])
    med = float(np.median(frames))
    need = int(ENTRY_SUSTAIN_S / 0.1)
    out, c = [], 0.0
    while c <= ENTRY_SEARCH_S and int(round(c / 0.1)) + need < len(frames):
        i = int(round(c / 0.1))
        if float(np.mean(frames[i:i + need] >= med - ENTRY_DROP_DB)) >= ENTRY_DENSITY:
            out.append(round(c, 3))
        c += bar_s
    return out or [0.0], med


def choose_entry(candidates, main_x, fin_x, rate, trim, ceiling, places):
    """The entry and the trim. For every candidate the switch is simulated at `places` of the race song: its median dip and median jump. The trim that makes the median jump STEP_DB (never over `ceiling`, the peak
    limit, nor outside +-6 dB) is that candidate's final trim. The first candidate with a dip of at most ENTRY_DIP_MAX_DB whose final trim is within ENTRY_TRIM_SLACK_DB of `trim` (the one the integrated loudness
    asks for) wins; else the one with the smallest dip + slack. -> (entry, trim, median dip, median jump at that trim)."""
    best = None
    for c in candidates:
        rows = [switch_metrics(*(lambda r: (r[0], rate, r[1], r[2]))(render_switch(main_x, fin_x, rate, p, c, trim, 'power'))) for p in places]
        dip, jump = float(np.median([r['dip_db'] for r in rows])), float(np.median([r['jump_db'] for r in rows]))
        final = round(max(-6.0, min(trim + (STEP_DB - jump), ceiling, 6.0)), 1)
        slack = abs(final - trim)
        if dip <= ENTRY_DIP_MAX_DB and slack <= ENTRY_TRIM_SLACK_DB:
            return c, final, dip, jump + (final - trim)
        if best is None or dip + slack < best[0]:
            best = (dip + slack, c, final, dip, jump + (final - trim))
    return best[1:]


def sample_places(grid, lm, duration, count=10):
    """Evenly spread places of the race song's grid where the song is at its usual level (within 3 dB of its median) and far enough from both ends for a rendered switch."""
    med = float(np.median(lm))
    ok = [float(d) for d in grid if 20.0 <= d <= duration - 20.0 and int(d / 0.5) + 4 < len(lm) and abs(float(np.mean(lm[int(d / 0.5):int(d / 0.5) + 4])) - med) <= 3.0]
    return [ok[int(k * len(ok) / count)] for k in range(count)] if len(ok) >= count else ok


def leave_of(power, rate, entry, target_db, trim=0.0):
    """Where the cue is left (seconds of the file) when it ends before the lap: the LATEST second L from which the race song at its return marker (`target_db`, its K-weighted loudness over 2 s there) is at most
    LEAVE_JUMP_MAX_DB louder than the last 2 s of the cue before L (with the trim): a file that fades out in its last seconds is not played into the fade. At the earliest LEAVE_MIN_AFTER_ENTRY_S after the entry,
    at the latest 2 s before the end of the file (what the coordinator did before)."""
    duration = len(power) / rate
    latest = duration - 2.0
    earliest = min(latest, entry + LEAVE_MIN_AFTER_ENTRY_S)
    at = latest
    while at > earliest:
        if target_db - (kweight.lufs(power[int((at - 2.0) * rate):int(at * rate)]) + trim) <= LEAVE_JUMP_MAX_DB:
            return round(float(at), 1)
        at -= 0.5
    return round(float(earliest), 1)


def filter_markers(fit, main_x, fin_x, rate, entry, trim):
    """The fitting markers whose simulated switch (the coordinator's: equal-power fade, the entry, the trim) dips at most MARKER_DIP_MAX_DB and jumps between MARKER_JUMP_MIN_DB and MARKER_JUMP_MAX_DB; at least MARKER_KEEP_MIN
    of them (the smallest dips) are kept."""
    duration = len(main_x) / rate
    scored = []
    for p in fit:
        if not 3.0 < p < duration - 8.0:
            continue
        mix, start, n = render_switch(main_x, fin_x, rate, p, entry, trim, 'power')
        m = switch_metrics(mix, rate, start, n)
        scored.append((p, m['dip_db'], m['jump_db']))
    good = [x for x in scored if x[1] <= MARKER_DIP_MAX_DB and MARKER_JUMP_MIN_DB <= x[2] <= MARKER_JUMP_MAX_DB]
    if len(good) < MARKER_KEEP_MIN:
        good = sorted(scored, key=lambda x: x[1])[:MARKER_KEEP_MIN]
    return sorted(round(x[0], 3) for x in good)


def plan_track(music, name, track):
    cont, fin = cue_path(music, track['continuous']), cue_path(music, track['final_lap'])
    mmain, mfin = mm.measure(cont, loop=True), mm.measure(fin, loop=False)
    main_x, rate = load_native(cont)
    fin_x, fin_rate = load_native(fin)
    if fin_rate != rate:
        raise ValueError('the race song (%d Hz) and the final-lap cue (%d Hz) must be at the same sample rate: the plan counts seconds in samples' % (rate, fin_rate))
    main_m, fin_m = main_x.mean(axis=1), fin_x.mean(axis=1)
    main_p, fin_p = kweight.power(main_x, rate), kweight.power(fin_x, rate)
    _, lm = level_curve(main_p, rate)
    tf, lf = level_curve(fin_p, rate)
    bar = 4 * 60.0 / mfin['bpm']                                                  # a bar of the cue's own pulse: the entry is a bar line of the cue (it begins on the beat: grid at 0)
    # the pulse of the race song: its measured tempo, the final cue's tempo in the same octave
    bpm = mmain['bpm']
    _, deviation, how = mm.tempo_match(mmain['bpm'], mfin['bpm'])
    key_rel = mm.key_relation(parse_key(mmain), parse_key(mfin))
    beat = analyse_race_song(cont, bpm, main_m, rate)
    cut = known_bars(name, track)
    if cut:                                                                     # both files are cut from one take on its bar lines (race_songs.py): the bars are known, not estimated
        bar = cut['bar_s']
        beat['downbeats'] = np.arange(cut['loop_bars']) * bar
        beat['bar_phase'] = dict(beat['bar_phase'], grid='bar', source='cut')
        same = (cut['final_first_bar'] - cut['start_bar']) % cut['loop_bars']      # the bar at which song and cue would play the same notes on top of each other (a comb filter)
        beat['downbeats'] = np.delete(beat['downbeats'], same)
    grid = beat['downbeats'] if beat['bar_phase']['grid'] == 'bar' else beat['beats']          # where the song's bar line is not claimed, every beat is a candidate
    # the trim, first from the integrated loudness of the cue: STEP_DB above the race song at the same gain, never so loud that the true peak (with the energy lift) passes the ceiling; then settled at the entry
    # (choose_entry): the trim that makes the step AT THE SWITCH STEP_DB
    step_now = mfin['integrated_lufs'] - mmain['integrated_lufs']
    want = STEP_DB - step_now                                                   # dB to add to the cue
    ceiling = PEAK_CEILING_DB - (mfin['true_peak_dbtp'] + 20 * math.log10(BASE_GAIN) + ENERGY_LIFT_DB)      # dB the cue may still rise (negative: it must come down)
    trim = round(min(want, ceiling), 1)
    candidates, _ = entry_candidates(fin_p, rate, bar)
    entry, trim, entry_dip, entry_jump = choose_entry(candidates, main_x, fin_x, rate, trim, ceiling, sample_places(grid, lm, len(main_x) / rate))
    entry_level = float(np.mean(lf[int(entry / 0.5):int(entry / 0.5) + int(ENTRY_SUSTAIN_S / 0.5)]))
    # the markers: the race song's downbeats where the song is at a fitting level for the cue's entry (after the trim)
    entry_after = entry_level + trim
    fit = []
    for d in grid:
        i = int(d / 0.5)
        if i < 4 or i + 4 >= len(lm):
            continue
        here = float(np.mean(lm[i:i + 4]))                                        # the race song over the 2 s after the marker
        before = float(np.mean(lm[max(0, i - 4):i]))                               # ... and over the 2 s before it
        if entry_after - FIT_BELOW_DB <= before and here <= entry_after + FIT_ABOVE_DB:
            fit.append(round(float(d), 3))
    kept = filter_markers(fit, main_x, fin_x, rate, entry, trim)
    # the way back: the first downbeat after RETURN_AFTER_S from which the race song is loud (the mean 2 s level over the next RETURN_SUSTAIN_S at least its median), not a restart at the song's start
    back = None
    med_main = float(np.median(lm))
    for d in beat['downbeats']:
        i = int(d / 0.5)
        if d >= RETURN_AFTER_S and i + int(RETURN_SUSTAIN_S / 0.5) < len(lm) and float(np.mean(lm[i:i + int(RETURN_SUSTAIN_S / 0.5)])) >= med_main:
            back = round(float(d), 3)
            break
    leave = leave_of(fin_p, rate, entry, float(np.mean(lm[int(back / 0.5):int(back / 0.5) + 4])) if back is not None else med_main, trim)
    if cut:
        leave = round(math.floor(min(leave, len(fin_x) / rate - 2.0) / bar) * bar, 3)      # a bar line of the cue: the pulse goes on through the way back
    return {'track': name, 'continuous': track['continuous'], 'final_lap': track['final_lap'], 'sha256': {'continuous': mm_sha(cont), 'final_lap': mm_sha(fin)},
            'main': {'bpm': mmain['bpm'], 'key': mmain['key'], 'lufs': mmain['integrated_lufs'], 'true_peak': mmain['true_peak_dbtp'], 'duration_s': mmain['duration_s'], 'bass_db': round(band_db(main_m, rate, 20, 200), 1), 'high_db': round(band_db(main_m, rate, 2000, 16000), 1)},
            'final': {'bpm': mfin['bpm'], 'key': mfin['key'], 'lufs': mfin['integrated_lufs'], 'true_peak': mfin['true_peak_dbtp'], 'duration_s': mfin['duration_s'], 'bass_db': round(band_db(fin_m, rate, 20, 200), 1), 'high_db': round(band_db(fin_m, rate, 2000, 16000), 1)},
            'tempo': {'deviation_pct': deviation, 'how': how}, 'key_relation': key_rel,
            'step_lufs_now': round(step_now, 1), 'trim_db': trim, 'step_lufs_after': round(step_now + trim, 1),
            'entry_s': entry, 'entry_candidates': candidates, 'entry_dip_db': round(entry_dip, 1), 'entry_jump_db': round(entry_jump, 1), 'return_s': back, 'leave_s': leave, 'entry_level_db': round(entry_level, 1), 'level_main_median_db': round(float(np.median(lm)), 1),
            'beat': {k: (round(v, 3) if isinstance(v, float) else v) for k, v in beat.items() if k not in ('beats', 'downbeats')},
            'downbeats_total': int(len(beat['downbeats'])), 'grid_total': int(len(grid)), 'markers_fit': len(fit), 'markers': kept, 'markers_share': round(len(kept) / max(1, len(grid)), 2)}


def known_bars(name, track):
    """The bar grid of a song cut by race_songs.py (docs/engineering/sound-01/race-songs.json), if this track plays that song and its own final-lap piece."""
    path = ROOT / 'docs/engineering/sound-01/race-songs.json'
    songs = json.loads(path.read_text()).get('songs', {}) if path.exists() else {}
    return songs.get(name) if track['final_lap'] == name + '_final_lap' else None


def mm_sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def parse_key(measured):
    text = measured['key'] if isinstance(measured, dict) else measured
    tonic, mode = text.split()
    return {'tonic': mm.NOTES.index(tonic), 'mode': 'major' if mode == 'major' else 'minor'}


def plan():
    music = read_music()
    out = {'schema': 'rr-final-lap-plan/1', 'constants': {k: globals()[k] for k in ('STEP_DB', 'PEAK_CEILING_DB', 'ENERGY_LIFT_DB', 'BASE_GAIN', 'ENTRY_SUSTAIN_S', 'ENTRY_DROP_DB', 'FIT_BELOW_DB', 'FIT_ABOVE_DB', 'ENTRY_SEARCH_S', 'ENTRY_DIP_MAX_DB', 'ENTRY_TRIM_SLACK_DB', 'PHASE_MARGIN', 'PHASE_CONSISTENCY', 'MARKER_DIP_MAX_DB', 'MARKER_JUMP_MIN_DB', 'MARKER_JUMP_MAX_DB', 'MARKER_KEEP_MIN', 'LEAVE_JUMP_MAX_DB', 'LEAVE_MIN_AFTER_ENTRY_S', 'MIN_WAIT_S', 'MAX_WAIT_S', 'FADE_S')}, 'tracks': {}}
    with_cue = {n: t for n, t in music['tracks'].items() if t.get('final_lap') and t['final_lap'] != t['main']}
    with ProcessPoolExecutor(min(4, max(1, len(with_cue)))) as pool:                          # one track per process: the same numbers, a quarter of the time
        jobs = {n: pool.submit(plan_track, music, n, t) for n, t in with_cue.items()}
        measured = {n: j.result() for n, j in jobs.items()}
    for name, track in music['tracks'].items():
        if name in measured:
            out['tracks'][name] = measured[name]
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
    p = kweight.power(mix, rate)
    hop = int(0.1 * rate)
    lv = [kweight.lufs(p[a:a + 4 * hop]) for a in range(0, len(p) - 4 * hop, hop)]            # 400 ms windows: a rest between two chugs is music, not a dip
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
    out = {'schema': 'rr-final-lap-simulation/1', 'count': count, 'seed': seed, 'tracks': {}}
    for name, t in plan_data['tracks'].items():
        if not t.get('final_lap'):
            continue
        rng = np.random.default_rng([seed, int(hashlib.sha256(name.encode()).hexdigest()[:8], 16)])        # one stream per track: a track added to the registry does not move the places of the others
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
    return {'transition_markers': entry['markers'], 'final_lap_entry': entry['entry_s'], 'final_lap_trim_db': entry['trim_db'], 'final_lap_return': entry['return_s'], 'final_lap_leave': entry['leave_s']}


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
                print('%-17s tempo %s %s | key %s | step %+.1f -> %+.1f dB (trim %+.1f) | entry %.1f s, leave %.1f s | %s grid %d, fitting %d, kept %d | bar phase margin %.2f consistency %.2f agree %d/%d' % (
                    name, t['tempo']['deviation_pct'], t['tempo']['how'], t['key_relation'], t['step_lufs_now'], t['step_lufs_after'], t['trim_db'], t['entry_s'], t['leave_s'], t['beat']['bar_phase']['grid'], t['grid_total'], t['markers_fit'], len(t['markers']),
                    t['beat']['bar_phase']['margin'], t['beat']['bar_phase']['consistency'], t['beat']['bar_phase']['agree'], t['beat']['bar_phase']['features']))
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
