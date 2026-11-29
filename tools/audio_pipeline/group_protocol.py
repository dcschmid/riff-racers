#!/usr/bin/env python3
"""S4-33: reads the log and the recording of the mixer-group protocol (game/main/group_probe.lua; `world_mix.py capture --mode group`) and turns them into measured facts about the groups of Defold 1.14.1.

What the probe does: every voice of the game runs at gain 0 (`racing.audio_solo=none`); the probe plays ONE reference sound per group on the real components (their `.sound` files name the group) and moves the
five sliders with the settings' own function. Per phase (1.6 s) this tool reads the peak of the recording (OpenAL Soft `wave` backend: the exact device mix) and what the engine's own group meter said.

    group_protocol.py analyze DIR [--out FILE]     DIR holds engine.log and output.wav of the capture (the json is the fixture tests/fixtures/audio_groups_engine_1_14_1.json)

The expected levels are the contract of docs/engineering/audio-sprint-4/audio-bus-map.md, not a fit to the measurement: `sound.use_linear_gain=1` makes the chain linear, so a halved group is -6.02 dB, the master
multiplies, a group at 0 is silent, a reset returns to the first level.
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
TOLERANCE_DB = 0.3
SILENCE_DB = -80.0          # a phase that must be silent is below this (the file's own noise floor is far lower)
AUDIBLE_DB = -50.0
GROUPS = ('sfx', 'ambience', 'ui', 'music')
LOOP_GROUPS = ('sfx', 'ambience')
# (suffix, expected change against the group's `_g100` phase in dB; None = silence)
LADDER = (('g050', 20 * math.log10(.5)), ('g025', 20 * math.log10(.25)), ('g000', None), ('m050', 20 * math.log10(.5)), ('m050_g050', 20 * math.log10(.25)))
SAME = (('storm', 'g050'), ('reset', 'g100'))


def db(value):
    return FLOOR if value <= 1e-9 else float(20 * np.log10(value))


def parse_log(text):
    marks, phases, meters, storms, api, groups, sounds = {}, {}, {}, {}, None, None, {}
    for line in text.splitlines():
        m = re.search(r'GROUP_MARK name=(\w+) t=([\d.]+)', line)
        if m:
            marks[m[1]] = float(m[2])
        m = re.search(r'GROUP_API PHASE name=(\w+) gains (.*?) \| stored (.*)', line)
        if m:
            phases[m[1]] = {'engine_gains': {k: (None if v == 'nil' else float(v)) for k, v in re.findall(r'(\w+)=([\d.]+|nil)', m[2])}, 'stored': {k: float(v) for k, v in re.findall(r'(\w+)=([\d.]+)', m[3])}, 'focused': 'focused=true' in m[3]}
        m = re.search(r'GROUP_API METER name=(\w+) (.*)', line)
        if m:
            meters[m[1]] = {g: {'rms': float(a), 'peak': float(c)} for g, a, c in re.findall(r'(\w+):rms=([\d.]+)/[\d.]+,peak=([\d.]+)/', m[2])}
        m = re.search(r'GROUP_API STORM name=(\w+) calls=(\d+) us_per_call=([\d.]+)', line)
        if m:
            storms[m[1]] = {'calls': int(m[2]), 'us_per_call': float(m[3])}
        m = re.search(r'GROUP_API API (.*)', line)
        if m:
            api = m[1].split(',')
        m = re.search(r'GROUP_API GROUPS (\d+) (.*)', line)
        if m:
            groups = {'count': int(m[1]), 'names': m[2].split(',')}
        m = re.search(r'GROUP_API SOUND (\w+) bus=(\w+) group=(\w+) category=(\w+) bank=(\w+)', line)
        if m:
            sounds[m[1]] = {'bus': m[2], 'group': m[3], 'category': m[4], 'bank': m[5]}
    return marks, phases, meters, storms, api, groups, sounds


def onset(x, rate, threshold=-60.0, sustained=.3, hop=.05, after=1.5):
    """The first moment the recording is sustainedly audible after `after` seconds: the engine's own start-up blip (about the first second of every capture) is not the protocol."""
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


def analyse(directory):
    directory = Path(directory)
    marks, phases, meters, storms, api, groups, sounds = parse_log((directory / 'engine.log').read_text(errors='replace'))
    x, rate = sf.read(str(directory / 'output.wav'), always_2d=True)
    mono = np.abs(x).max(axis=1)
    first = onset(mono, rate)
    if first is None or 'sfx_g100' not in marks:
        raise RuntimeError('the protocol is not in the recording')
    offset = first - marks['sfx_g100']

    def local_onset(around, threshold=-55.0, hop=.01, before=.25, after=.7):
        """The real start of a reference sound: the first hop above `threshold` between `before` seconds before and `after` seconds after where the offset expects it. The probe's clock is the game's (the
        sum of its frame times), the recording's is the device's: over a minute they drift apart by a fraction of a second, so every group block is anchored on its own first sound, and every phase on its own start."""
        n = int(hop * rate)
        a = max(0, int((around - before) * rate))
        for i in range(a, min(len(mono) - n, int((around + after) * rate)), n):
            if db(float(mono[i:i + n].max())) > threshold:
                return i / rate
        return None

    anchors = {}
    for g in GROUPS:
        t = local_onset(marks[g + '_g100'] + offset)
        anchors[g] = (t - marks[g + '_g100']) if t is not None else offset
    # the phases after the four blocks (focus, routing, the last silence) are anchored like the last block
    block_of = {}
    for name in marks:
        block_of[name] = name.split('_')[0] if name.split('_')[0] in GROUPS else GROUPS[-1]
    block_of['sfx_nofocus'] = block_of['sfx_refocus'] = GROUPS[-1]

    def peak(name, length=1.4):
        """The peak of the phase: from the real start of its sound (a one-shot's peak is in its first 100 ms, so the window must not start late), or, when nothing sounds near the expected start
        (a group at 0, no focus), from 0.2 s after the mark (the engine acts on a group change about 70 ms after it)."""
        expected = marks[name] + anchors[block_of[name]]
        t = local_onset(expected, threshold=-70.0, before=.1)
        start = (t - .01) if t is not None else expected + .2
        a, b = int(start * rate), int((start + length) * rate)
        return db(float(mono[a:b].max())) if b > a else FLOOR

    def settled(name, length=1.2):
        """The peak of a phase that must be SILENT, from 0.2 s after the mark: the engine acts on a group change about 70 ms after it, and the tail of the sound of the phase before (which began while
        the group was still open) belongs to that earlier phase, not to this one."""
        a = int((marks[name] + anchors[block_of[name]] + .2) * rate)
        b = int((marks[name] + anchors[block_of[name]] + .2 + length) * rate)
        return db(float(mono[a:b].max())) if b > a else FLOOR

    out = {'schema': 'rr-audio-groups-engine/1', 'engine': 'Defold 1.14.1 (debug)', 'offset_s': round(offset, 3), 'anchors_s': {g: round(v, 3) for g, v in anchors.items()}, 'sound_api': api, 'groups': groups, 'sounds': sounds, 'storms': storms,
           'phases': {}, 'checks': {}}
    must_be_silent = {n for n in marks if n.endswith('_g000')} | {'sfx_nofocus', 'swell_sfx_only', 'cheer_ambience_zero'}
    for name in marks:
        meter = meters.get(name, {})
        out['phases'][name] = {'peak_dbfs': round(settled(name) if name in must_be_silent else peak(name), 2), 'engine_gains': phases.get(name, {}).get('engine_gains'), 'stored': phases.get(name, {}).get('stored'), 'meter_peak': {g: v['peak'] for g, v in meter.items()}}
    ph = out['phases']
    checks = out['checks']
    for g in GROUPS:
        base = ph[g + '_g100']['peak_dbfs']
        row = {'baseline_dbfs': base}
        for suffix, expected in LADDER:
            got = ph['%s_%s' % (g, suffix)]['peak_dbfs']
            if expected is None:
                row[suffix] = {'dbfs': got, 'silent': got <= SILENCE_DB}
            else:
                row[suffix] = {'delta_db': round(got - base, 2), 'expected_db': round(expected, 2), 'ok': abs(got - base - expected) <= TOLERANCE_DB}
        for suffix, reference in SAME:
            got, want = ph['%s_%s' % (g, suffix)]['peak_dbfs'], ph['%s_%s' % (g, reference)]['peak_dbfs']
            row[suffix] = {'delta_db': round(got - want, 2), 'against': reference, 'ok': abs(got - want) <= TOLERANCE_DB}
        # the engine's own group meter says the same: its peak halves with the group, and the other groups stay silent
        # (the meter is read 0.8 s into the phase: a loop is still playing, a one-shot (ui 0.4 s, the music pulse 0.75 s) has ended, so only the loops of sfx and ambience have a meter reading)
        meter_base = ph[g + '_g100']['meter_peak'][g]
        meter_half = ph[g + '_g050']['meter_peak'][g]
        if g in LOOP_GROUPS and meter_base:
            row['meter'] = {'peak_g100': meter_base, 'peak_g050': meter_half, 'ratio': round(meter_half / meter_base, 4), 'master_in_meter': round(ph[g + '_m050']['meter_peak'][g] / meter_base, 4),
                            'others_silent': all(v <= 1e-6 for other, v in ph[g + '_g100']['meter_peak'].items() if other != g)}
        else:
            row['meter'] = {'ratio': None, 'master_in_meter': None, 'others_silent': True, 'note': 'a one-shot: it has ended when the meter is read'}
        checks[g] = row
    checks['focus'] = {'nofocus_dbfs': ph['sfx_nofocus']['peak_dbfs'], 'silent': ph['sfx_nofocus']['peak_dbfs'] <= SILENCE_DB,
                       'refocus_delta_db': round(ph['sfx_refocus']['peak_dbfs'] - checks['sfx']['baseline_dbfs'], 2), 'restored': abs(ph['sfx_refocus']['peak_dbfs'] - checks['sfx']['baseline_dbfs']) <= TOLERANCE_DB}
    routing = {}
    for name, audible in (('swell_ambience_only', True), ('swell_sfx_only', False), ('cheer_ui_zero', True), ('cheer_ambience_zero', False)):
        got = ph[name]['peak_dbfs']
        routing[name] = {'dbfs': got, 'expected': 'audible' if audible else 'silent', 'ok': (got >= AUDIBLE_DB) if audible else (got <= SILENCE_DB)}
    checks['routing'] = routing
    # the last phase plays nothing, but the crowd one-shot of the phase before it (3 to 4 s long) was started while its group was at 0: a group at 0 does NOT stop a voice, so when the slider comes back
    # the rest of the sound is heard. Documented behaviour of a mute (the voice runs on silently), not a defect.
    checks['muted_voice_runs_on'] = {'dbfs': ph['silence_end']['peak_dbfs'], 'audible_after_unmute': ph['silence_end']['peak_dbfs'] >= AUDIBLE_DB}
    # the engine's gain table after each phase equals the stored sliders (the focus gate on master)
    mismatch = []
    for name, p in ph.items():
        eg, st = p['engine_gains'], p['stored']
        if not eg or not st:
            continue
        for g in ('master', 'music', 'sfx', 'ambience', 'ui'):
            want = 0.0 if g == 'master' and name == 'sfx_nofocus' else st[g]
            if eg.get(g) is None or abs(eg[g] - want) > 1e-3:
                mismatch.append('%s %s engine %s stored %s' % (name, g, eg.get(g), st[g]))
    checks['engine_table_matches_sliders'] = {'mismatches': mismatch, 'ok': not mismatch}
    out['all_ok'] = (all(v['ok'] for g in GROUPS for v in checks[g].values() if isinstance(v, dict) and 'ok' in v)
                     and all(checks[g][s]['silent'] for g in GROUPS for s in ('g000',)) and checks['focus']['silent'] and checks['focus']['restored']
                     and all(v['ok'] for v in routing.values()) and not mismatch
                     and all(checks[g]['meter']['others_silent'] for g in GROUPS))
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
    for g in GROUPS:
        row = result['checks'][g]
        print(g, 'base %.1f dBFS' % row['baseline_dbfs'], ' '.join('%s %s' % (s, (('%+.2f' % row[s]['delta_db']) if 'delta_db' in row[s] else ('silent' if row[s]['silent'] else '%.1f' % row[s]['dbfs']))) for s in ('g050', 'g025', 'g000', 'm050', 'm050_g050', 'storm', 'reset')),
              'meter ratio', row['meter']['ratio'], 'master in meter', row['meter']['master_in_meter'])
    print('focus', result['checks']['focus'])
    print('routing', {k: (v['dbfs'], v['ok']) for k, v in result['checks']['routing'].items()})
    print('engine table', result['checks']['engine_table_matches_sliders'])
    return 0 if result['all_ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
