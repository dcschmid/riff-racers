#!/usr/bin/env python3
"""S4-35: reads the log and the recording of the audio-options protocol (game/main/access_probe.lua; `world_mix.py capture --mode access`) and turns them into measured facts about the player's options in
Defold 1.14.1: what a width, an engine level and a reduced-dynamics setting do to the sound that really leaves the engine, and how they blend.

The probe starts its own voices through the real audio service (every other voice of the game runs at a gain of 0): a loop of the player's engine at pan -0.8, and in the middle of every phase three
one-shots, the loudest accent that REDUCED DYNAMICS turns down (`wall_ice_hit`), a mid one (`collision_heavy`) and a race cue it never touches (`go`).

    access_protocol.py analyze DIR [--out FILE]     DIR holds engine.log and output.wav of the capture (the json is the fixture tests/fixtures/audio_access_engine_1_14_1.json)

The expected values are the contract of docs/engineering/audio-sprint-4/sprint2-audio-settings-handoff.md: a width of 0 puts the two channels at one level, an engine level of 60 % is -4.44 dB, a trim of 0.5 is
-6.02 dB, STRONG puts the ice wall's hit at -18 dBFS (8.6 dB down), MODERATE halves that in dB, the cue is never touched, and every change is a ramp with a time constant of 0.25 s.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

FLOOR = -120.0
LOOP_WINDOW = (1.3, 3.02)          # seconds after a phase's mark: the blend (5 x 0.25 s) is over; one period of the engine file (1.72 s), so that the level does not depend on where in the loop the window lies
MARKER_BEFORE = .8                 # the marker (the cue `go`) is played this long before the NEXT phase's mark; the analysis anchors that phase on it
MARKER_THRESHOLD = -24.0           # dBFS peak: the marker is at -18 to -21, the engine loop (gain 0.15) peaks under -32
ACCENT_THRESHOLD = -30.0           # dBFS peak: every accent and marker of the protocol is above it except the quietest variant under strong reduction
TAU = .25
SPREAD_DB = 2.0                    # a play of an accent is within this of what its variant, its factor and the room say


def db(value):
    return FLOOR if value <= 1e-9 else float(20 * np.log10(value))


def parse_log(text):
    marks, accents, phases, sounds = {}, [], {}, {}
    for line in text.splitlines():
        m = re.search(r'ACCESS_MARK name=(\w+) t=([\d.]+)', line)
        if m:
            marks[m[1]] = float(m[2])
        m = re.search(r'ACCESS_API ACCENT name=(\w+) t=([\d.]+) started=(\w+) access=(-?[\d.]+) variant=(-?\d+)', line)
        if m:
            accents.append({'name': m[1], 't': float(m[2]), 'started': m[3] == 'true', 'factor': float(m[4]), 'variant': int(m[5])})
        m = re.search(r'ACCESS_API PHASE name=(\w+) target dynamics=([\d.]+) width=([\d.]+) engine=([\d.]+) \| state at the mark dynamics=([\d.]+) width=([\d.]+) engine=([\d.]+)', line)
        if m:
            phases[m[1]] = {'target': {'dynamics': float(m[2]), 'width': float(m[3]), 'engine': float(m[4])}, 'state_at_mark': {'dynamics': float(m[5]), 'width': float(m[6]), 'engine': float(m[7])}}
        m = re.search(r'ACCESS_API SOUND wall_ice_hit peak=(-?[\d.]+) bus=(\w+) \| collision_heavy peak=(-?[\d.]+) \| go peak=(-?[\d.]+) bus=(\w+) \| engine_low bus=(\w+)', line)
        if m:
            sounds = {'wall_ice_hit': {'peak': float(m[1]), 'bus': m[2]}, 'collision_heavy': {'peak': float(m[3])}, 'go': {'peak': float(m[4]), 'bus': m[5]}, 'engine_low': {'bus': m[6]}}
    return marks, accents, phases, sounds


def clock_offset(mono, rate, first, times, reach=8.0, near=.08):
    """recording time minus probe time: the shift at which the most sounds of the protocol begin where the log says. Not the first sound alone: the clock of the probe can lose a second against the recording in the first
    moments of a race, and every later window would be a second off (Sprint 6.5)"""
    hop = int(.01 * rate)
    peaks = mono[:len(mono) // hop * hop].reshape(-1, hop).max(axis=1)
    loud = peaks > 10 ** (ACCENT_THRESHOLD / 20)
    begins = np.array([i * .01 for i in np.nonzero(loud)[0] if i >= 10 and not loud[i - 10:i].any()])
    if not len(begins) or not times:
        return first
    times = np.array(times)
    shifts = np.arange(first - 1, first + reach, .01)
    score = [int((np.abs(begins[None, :] - (times + s)[:, None]).min(axis=1) < near).sum()) for s in shifts]
    best = np.nonzero(np.array(score) == max(score))[0]
    return float(shifts[best[len(best) // 2]])


def engine_version(text):
    m = re.search(r'ACCESS_API ENGINE version=([\w.]+)', text)
    return 'Defold %s (debug)' % m[1] if m else 'unknown'


def onset(x, rate, threshold=-60.0, sustained=.3, hop=.05, after=1.5):
    n = int(hop * rate)
    need = int(sustained / hop)
    run = 0
    for i in range(int(after * rate), len(x) - n, n):
        if db(float(np.sqrt((x[i:i + n] ** 2).mean()))) > threshold:
            run += 1
            if run >= need:
                return i / rate - (need - 1) * hop
        else:
            run = 0
    return None


def loop_turn(x, rate, at, length):
    """how long one turn of the loop is in the recording, in seconds: the engine plays the file a few milliseconds longer than it is"""
    a = int(at * rate)
    piece = x[a:a + rate]
    return max(range(int((length - .01) * rate), int((length + .01) * rate)), key=lambda k: float(np.dot(piece, x[a - k:a - k + len(piece)]))) / rate


def variant_peaks(sound):
    """the static peak of every variant of a registry sound at gain 1 pan 0 (file peak + registry gain): the list, in the order of the variant numbers of the components"""
    root = Path(__file__).resolve().parents[2]
    entry = json.loads((root / 'game/content/audio/sounds.json').read_text())[sound]
    manifest = json.loads((root / 'assets/audio/processed/manifest.json').read_text())
    return [manifest[a.lstrip('/')]['peak_db'] + 20 * math.log10(entry['gain']) for a in entry.get('variants', [entry['asset']])], [manifest[a.lstrip('/')]['duration'] for a in entry.get('variants', [entry['asset']])]


def analyse(directory):
    directory = Path(directory)
    marks, accents, phases, sounds = parse_log((directory / 'engine.log').read_text(errors='replace'))
    x, rate = sf.read(str(directory / 'output.wav'), always_2d=True)
    mono = np.abs(x).max(axis=1)
    first = onset(mono, rate)
    if first is None or 'base' not in marks:
        raise RuntimeError('the protocol is not in the recording')
    offset = clock_offset(mono, rate, first, [a['t'] for a in accents if a['started']])

    def rms(channel, a, b):
        seg = x[int(a * rate):int(b * rate), channel]
        return db(float(np.sqrt((seg ** 2).mean()))) if len(seg) else FLOOR

    def marker(name):
        """the wav time of the marker before this phase's mark: the probe's clock drifts against the recording's by a fraction of a second over 90 s, so every phase is anchored on its own marker (the first sound above
        MARKER_THRESHOLD near where the clock says it is)"""
        expected = marks[name] + offset - MARKER_BEFORE
        a, b = int((expected - .5) * rate), int((expected + .5) * rate)
        seg = np.abs(x[a:b]).max(axis=1)
        above = np.nonzero(seg > 10 ** (MARKER_THRESHOLD / 20))[0]
        return (a + int(above[0])) / rate if len(above) else expected

    anchors = {name: marker(name) + MARKER_BEFORE for name in marks}
    order = sorted(marks, key=lambda n: marks[n])
    out = {'schema': 'rr-audio-access-engine/1', 'engine': engine_version((directory / 'engine.log').read_text(errors='replace')), 'offset_s': round(offset, 3), 'sounds': sounds, 'phases': {}, 'checks': {}, 'plays': []}
    for k, name in enumerate(order):
        t0 = anchors[name]
        left, right = rms(0, t0 + LOOP_WINDOW[0], t0 + LOOP_WINDOW[1]), rms(1, t0 + LOOP_WINDOW[0], t0 + LOOP_WINDOW[1])
        end_marker = anchors[order[k + 1]] - MARKER_BEFORE if k + 1 < len(order) else t0 + 8.7
        seg = np.abs(x[int((end_marker - .02) * rate):int((end_marker + .45) * rate)])
        out['phases'][name] = {'loop_left_dbfs': round(left, 2), 'loop_right_dbfs': round(right, 2), 'balance_db': round(left - right, 2),
                               'loop_db': round(10 * math.log10((10 ** (left / 10) + 10 ** (right / 10)) / 2), 2), 'marker_after_dbfs': round(db(float(seg.max())), 2), 'phase': phases.get(name)}
    ph = out['phases']
    c = out['checks']
    base = ph['base']
    # width
    c['width'] = {'full_balance_db': base['balance_db'], 'narrow_balance_db': ph['width_narrow']['balance_db'], 'centre_balance_db': ph['width_centre']['balance_db'], 'restored_balance_db': ph['width_full']['balance_db'],
                  'centre_equal': abs(ph['width_centre']['balance_db']) <= .3, 'full_unequal': base['balance_db'] >= 3.0,
                  'narrow_between': abs(ph['width_centre']['balance_db']) < ph['width_narrow']['balance_db'] < base['balance_db'], 'restored': abs(ph['width_full']['balance_db'] - base['balance_db']) <= .4,
                  'loop_level_change_centre_db': round(ph['width_centre']['loop_db'] - base['loop_db'], 2)}
    # engine level
    def loop_delta(name, ref='base'):
        return round(ph[name]['loop_db'] - ph[ref]['loop_db'], 2)
    c['engine'] = {'level_60_db': loop_delta('engine_60'), 'expected_60_db': round(20 * math.log10(.6), 2), 'level_20_db': loop_delta('engine_20'), 'expected_20_db': round(20 * math.log10(.2), 2),
                   'restored_100_db': loop_delta('engine_100'), 'trim_api_db': loop_delta('trim_api'), 'expected_trim_db': round(20 * math.log10(.5), 2), 'trim_api_off_db': loop_delta('trim_api_off')}
    e = c['engine']
    e['ok'] = (abs(e['level_60_db'] - e['expected_60_db']) <= .4 and abs(e['level_20_db'] - e['expected_20_db']) <= .5 and abs(e['restored_100_db']) <= .4
               and abs(e['trim_api_db'] - e['expected_trim_db']) <= .4 and abs(e['trim_api_off_db']) <= .4)
    # the accents: every play against ITS variant and the factor the options gave it
    peaks = {sound: variant_peaks(sound) for sound in ('wall_ice_hit', 'collision_heavy')}
    by_phase = {name: {'wall_ice_hit': [], 'collision_heavy': []} for name in order}
    for a in accents:
        if a['name'] not in peaks or not a['started'] or a['variant'] < 0:
            continue
        name = [n for n in order if marks[n] <= a['t']][-1]
        # the first phase is measured back from the marker at its end: the first seconds of a race are where the clock of the probe loses time against the recording
        near = order[1] if name == order[0] and len(order) > 1 else name
        wav = anchors[near] + (a['t'] - marks[near])
        variant_peak, durations = peaks[a['name']][0][a['variant']], peaks[a['name']][1][a['variant']]
        # The right channel: a hit is equal on both sides, the loop that runs under it stands to the left and is 16 dB weaker here. On the left its peak adds up to 3 dB to the quietest hit, by chance (Sprint 6.5).
        seg = np.abs(x[int((wav - .15) * rate):int((wav + .55) * rate), 1])          # the play sounds somewhere in this window: the clock of the probe and the recording differ by up to 0.1 s, the plays are 0.75 s apart
        measured = db(float(seg.max()))
        expected = variant_peak + 20 * math.log10(a['factor'])
        play = {'phase': name, 'sound': a['name'], 'variant': a['variant'], 'factor_db': round(20 * math.log10(a['factor']), 2), 'variant_peak_dbfs': round(variant_peak, 2), 'measured_dbfs': round(measured, 2), 'expected_dbfs': round(expected, 2), 'error_db': round(measured - expected, 2)}
        out['plays'].append(play)
        by_phase[name][a['name']].append(play)
    spreads = {}
    for sound in peaks:
        errors = [p['error_db'] for p in out['plays'] if p['sound'] == sound]
        med = float(np.median(errors)) if errors else 0.0
        spreads[sound] = {'plays': len(errors), 'median_error_db': round(med, 2), 'max_deviation_db': round(max((abs(v - med) for v in errors), default=0.0), 2)}
    c['plays'] = spreads
    c['dynamics'] = {'factor_strong_ice_db': next((p['factor_db'] for p in out['plays'] if p['sound'] == 'wall_ice_hit' and p['phase'] == 'dyn_strong'), None),
                     'factor_moderate_ice_db': next((p['factor_db'] for p in out['plays'] if p['sound'] == 'wall_ice_hit' and p['phase'] == 'dyn_moderate'), None),
                     'factor_strong_heavy_db': next((p['factor_db'] for p in out['plays'] if p['sound'] == 'collision_heavy' and p['phase'] == 'dyn_strong'), None),
                     'expected_strong_ice_db': round(-18 - sounds['wall_ice_hit']['peak'], 2), 'expected_strong_heavy_db': round(-18 - sounds['collision_heavy']['peak'], 2)}
    d = c['dynamics']
    # the loudest play of the three, per phase (what a listener would call "the hit")
    d['loudest_ice_by_phase'] = {n: max((p['measured_dbfs'] for p in by_phase[n]['wall_ice_hit']), default=None) for n in order}
    marker_levels = [ph[n]['marker_after_dbfs'] for n in order]
    d['cue_levels_dbfs'] = {n: ph[n]['marker_after_dbfs'] for n in order}
    d['cue_spread_db'] = round(max(marker_levels) - min(marker_levels), 2)
    d['ok'] = (all(sp['plays'] >= 3 * 12 and sp['max_deviation_db'] <= SPREAD_DB for sp in spreads.values()) and abs(d['factor_strong_ice_db'] - d['expected_strong_ice_db']) <= .05
               and abs(d['factor_moderate_ice_db'] - d['expected_strong_ice_db'] / 2) <= .05 and d['cue_spread_db'] <= 1.5)
    # the measured level of the STRONG plays against the same variants played untouched: the engine really plays them that much lower
    strong = [p for p in out['plays'] if p['sound'] == 'wall_ice_hit' and p['phase'] == 'dyn_strong']
    off = [p for p in out['plays'] if p['sound'] == 'wall_ice_hit' and p['phase'] in ('dyn_off', 'base', 'width_full', 'engine_100', 'trim_api_off', 'all_off')]
    d['strong_vs_untouched_db'] = round(float(np.mean([p['measured_dbfs'] - p['variant_peak_dbfs'] for p in strong]) - np.mean([p['measured_dbfs'] - p['variant_peak_dbfs'] for p in off])), 2) if strong and off else None
    # restored and all together
    c['restored'] = {'loop_db': round(ph['all_off']['loop_db'] - base['loop_db'], 2), 'balance_db': round(ph['all_off']['balance_db'] - base['balance_db'], 2)}
    c['restored']['ok'] = abs(c['restored']['loop_db']) <= .4 and abs(c['restored']['balance_db']) <= .4
    c['all_on'] = {'loop_db': loop_delta('all_on'), 'balance_db': ph['all_on']['balance_db']}
    c['all_on']['ok'] = abs(c['all_on']['loop_db'] - 20 * math.log10(.6)) <= .5 and abs(c['all_on']['balance_db']) <= .3
    # the blend: the envelope of the loop around the mark of `engine_20` (0.6 -> 0.2) in 50 ms windows. Left minus right, because the marker before it (1.6 s long since 2026-12-23) still rings there and is equal on both
    # sides: the difference holds the loop alone, which is placed to the left. Every window is divided by the same place of the loop two turns earlier, where the level stood still: the engine file itself swells by a tenth
    # from window to window, and that is not the blend (Sprint 6.5).
    turn = 2 * loop_turn(x[:, 0] - x[:, 1], rate, anchors['engine_20'] - 4, variant_peaks('engine_low')[1][0])
    t0 = anchors['engine_20']

    def side(a):
        seg = x[int(a * rate):int((a + .05) * rate), 0] - x[int(a * rate):int((a + .05) * rate), 1]
        return float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0

    env = []
    for k in range(-2, 30):
        a = t0 + k * .05
        env.append(side(a) / max(side(a - turn), 1e-9))
    env = np.array(env)
    start, end = float(env[:2].mean()), float(env[-8:].mean())
    norm = (env - end) / (start - end)
    half = next((i for i, v in enumerate(norm) if i >= 2 and v <= .5), None)
    steps = np.abs(np.diff(norm))
    c['blend'] = {'half_time_s': round((half - 2) * .05, 2) if half is not None else None, 'expected_half_time_s': round(TAU * math.log(2), 2), 'largest_step_share': round(float(steps.max()), 2),
                  'overshoot_share': round(float(max(0.0, -norm.min())), 3), 'windows': [round(float(v), 2) for v in norm[:16]]}
    b = c['blend']
    b['ok'] = b['half_time_s'] is not None and abs(b['half_time_s'] - b['expected_half_time_s']) <= .1 and b['largest_step_share'] <= .35 and b['overshoot_share'] <= .2
    out['all_ok'] = bool(c['width']['centre_equal'] and c['width']['full_unequal'] and c['width']['narrow_between'] and c['width']['restored'] and e['ok'] and d['ok'] and c['restored']['ok'] and c['all_on']['ok'] and b['ok'])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('analyze')
    a.add_argument('dir')
    a.add_argument('--out')
    args = ap.parse_args(argv)
    result = analyse(args.dir)
    text = json.dumps(result, indent=1, sort_keys=True) + '\n'
    if args.out:
        Path(args.out).write_text(text)
    print(json.dumps({k: result[k] for k in ('offset_s', 'all_ok')}))
    for name, entry in result['phases'].items():
        print('%-14s balance %6.2f dB  loop %6.2f dBFS  cue after %6.1f' % (name, entry['balance_db'], entry['loop_db'], entry['marker_after_dbfs']))
    for k, v in result['checks'].items():
        print(k, v)
    return 0 if result['all_ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
