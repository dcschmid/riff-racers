#!/usr/bin/env python3
"""S4-14: reads the log and the stereo recording of the native voice API protocol (game/main/voice_probe.lua, RIFF_VOICE_PROBE=1, mode fixture) and turns them into measured facts about the
Defold 1.14.1 sound API: what a per-voice call, a component property or a stop-by-id does, read off the level of the left and right channel in every phase of the protocol.

The two test voices are hard left and hard right, so the left channel is voice A and the right channel is voice B (until the protocol moves one on purpose).

usage: voice_protocol.py LOG WAV [--json OUT]
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

FLOOR = -120.0


def parse_marks(log):
    marks = {}
    for line in Path(log).read_text(errors='replace').splitlines():
        m = re.search(r'VOICE_MARK name=(\w+) t=([\d.]+)', line)
        if m:
            marks[m.group(1)] = float(m.group(2))
    return marks


def parse_api(log):
    return [line.split('VOICE_API ', 1)[1] for line in Path(log).read_text(errors='replace').splitlines() if 'VOICE_API ' in line]


def db(value):
    return FLOOR if value <= 1e-9 else float(20 * np.log10(value))


class Recording:
    def __init__(self, path):
        x, self.rate = sf.read(path, always_2d=True)
        self.left, self.right = x[:, 0], x[:, 1]

    def level(self, start, stop):
        a, b = int(start * self.rate), int(stop * self.rate)
        seg_l, seg_r = self.left[a:b], self.right[a:b]
        return (db(float(np.sqrt((seg_l ** 2).mean()))) if len(seg_l) else FLOOR, db(float(np.sqrt((seg_r ** 2).mean()))) if len(seg_r) else FLOOR)

    def onset(self, threshold=-60.0, sustained=3.5, hop=.05):
        """The first moment both test voices are audible for `sustained` seconds (they sound together for four; before them come short blips and, since the tracks have ambience of their own, up to 2.5 s of it)."""
        n = int(hop * self.rate)
        needed = int(sustained / hop)
        run = 0
        for i in range(0, len(self.left) - n, n):
            l = db(float(np.sqrt((self.left[i:i + n] ** 2).mean())))
            r = db(float(np.sqrt((self.right[i:i + n] ** 2).mean())))
            if l > threshold and r > threshold:
                run += 1
                if run >= needed:
                    return (i / self.rate) - (needed - 1) * hop
            else:
                run = 0
        return None


def analyse(log, wav):
    marks = parse_marks(log)
    rec = Recording(wav)
    onset = rec.onset()
    if onset is None or 'start' not in marks:
        raise RuntimeError('the protocol is not in the recording (no sustained onset)')
    offset = onset - marks['start']

    def window(first, last, lead=.45, tail=.15):
        return rec.level(marks[first] + offset + lead, marks[last] + offset - tail)

    phases = {}
    sequence = ['start', 'a_pervoice_gain', 'b_pervoice_pan', 'a_component_properties', 'stop_a_by_id', 'stop_b_by_id', 'stale_after_stop']
    names = ['p1_both_at_half', 'p2_a_pervoice_gain', 'p3_b_pervoice_pan_left', 'p4_a_component_properties', 'p5_a_stopped_by_id', 'p6_all_stopped']
    for name, (first, last) in zip(names, zip(sequence, sequence[1:])):
        phases[name] = window(first, last)
    ladder = {}
    steps = ['ladder_start', 'ladder_v1', 'ladder_v2', 'ladder_v3', 'ladder_v4', 'ladder_c1', 'ladder_c2', 'ladder_c3', 'ladder_c4', 'ladder_stop']
    labels = ['reference_voice1_component1', 'pervoice_.05', 'pervoice_.1', 'pervoice_.2', 'pervoice_.4', 'component_.05', 'component_.1', 'component_.2', 'component_.4']
    for label, (first, last) in zip(labels, zip(steps, steps[1:])):
        ladder[label] = window(first, last, lead=.4, tail=.1)
    phases['immediate_set_same_frame'] = window('immediate', 'immediate_stop')
    if 'service_a' in marks:
        phases['service_a_four_rivals'] = window('service_a', 'service_reload')
        phases['service_reloaded_silence'] = window('service_reload', 'service_b', lead=.5, tail=.15)
        phases['service_b_four_rivals_again'] = window('service_b', 'service_end')
        phases['service_end_silence'] = rec.level(marks['service_end'] + offset + .5, marks['finish'] + offset - .1)
    quiet_before = rec.level(marks['immediate_stop'] + offset + .5, marks['oneshot'] + offset - .05)
    return {'offset_seconds': round(offset, 3), 'marks': marks, 'phases': {k: [round(v[0], 2), round(v[1], 2)] for k, v in phases.items()},
            'ladder': {k: [round(v[0], 2), round(v[1], 2)] for k, v in ladder.items()}, 'silence_after_immediate': [round(quiet_before[0], 2), round(quiet_before[1], 2)]}


def judge(result):
    """The expectations the protocol stands for; each is a plain statement about the engine's behaviour."""
    p, lad = result['phases'], result['ladder']
    checks = []

    def check(name, ok, detail):
        checks.append({'check': name, 'ok': bool(ok), 'detail': detail})

    l1, r1 = p['p1_both_at_half']
    check('A (left) and B (right) start at about the same level', abs(l1 - r1) <= 3.0, f'L {l1:.1f} dBFS, R {r1:.1f} dBFS')
    l2, r2 = p['p2_a_pervoice_gain']
    check('a per-voice set_gain on A changes A', abs(l2 - l1) >= 3.0, f'L {l1:.1f} -> {l2:.1f} dB')
    check('and leaves B alone', abs(r2 - r1) <= 1.0, f'R {r1:.1f} -> {r2:.1f} dB')
    l3, r3 = p['p3_b_pervoice_pan_left']
    check('a per-voice set_pan(-1) on B moves B to the left speaker: the right channel is silent', r3 < -70, f'R {r3:.1f} dBFS')
    check('and the left channel now carries both voices', l3 > l2 + .3, f'L {l2:.1f} -> {l3:.1f} dB')
    l4, r4 = p['p4_a_component_properties']
    check('writing the component properties (go.set gain/pan) moves the RUNNING voice A to the right speaker (it was silent there)', r3 < -70 and r4 > -40, f'R {r3:.1f} -> {r4:.1f} dBFS')
    l5, r5 = p['p5_a_stopped_by_id']
    check('stop by play_id stops that voice only: the second voice on the same component keeps playing', r5 > -70 and r5 < r4 - 1.5, f'R {r4:.1f} -> {r5:.1f} dBFS')
    l6, r6 = p['p6_all_stopped']
    check('after stopping the others by id there is silence', l6 < -80 and r6 < -80, f'L {l6:.1f}, R {r6:.1f} dBFS')
    v = [lad[f'pervoice_{x}'][0] for x in ('.05', '.1', '.2', '.4')]
    c = [lad[f'component_{x}'][0] for x in ('.05', '.1', '.2', '.4')]
    steps = [b - a for a, b in zip(v, v[1:])]
    check('a per-voice gain is linear: every doubling is +6 dB', all(abs(s - 6.02) <= 1.0 for s in steps), 'steps ' + ', '.join(f'{s:+.2f}' for s in steps) + ' dB')
    check('a per-voice gain is absolute and equals the same value written to the component', all(abs(a - b) <= 1.0 for a, b in zip(v, c)),
          'per-voice ' + ', '.join(f'{x:.1f}' for x in v) + ' | component ' + ', '.join(f'{x:.1f}' for x in c))
    ref = lad['reference_voice1_component1'][0]
    check('gain 1 is 8 dB above gain .4 (linear gain)', abs((ref - v[3]) - 7.96) <= 1.2, f'reference {ref:.1f}, .4 -> {v[3]:.1f} dBFS')
    li, ri = p['immediate_set_same_frame']
    check('a gain and a pan set in the frame a voice starts apply from the start (right speaker, level of gain .2)', ri > -70 and abs(ri - v[2]) <= 2.0 and li < -70, f'R {ri:.1f} (ladder .2: {v[2]:.1f}), L {li:.1f} dBFS')
    if 'service_a_four_rivals' in p:
        la, ra = p['service_a_four_rivals']
        lb, rb = p['service_b_four_rivals_again']
        check('four rival loops through the service are audible (two left, two right)', la > -70 and ra > -70, f'L {la:.1f}, R {ra:.1f} dBFS')
        ls, rs = p['service_reloaded_silence']
        check('after a reload nothing hangs on: silence', ls < -80 and rs < -80, f'L {ls:.1f}, R {rs:.1f} dBFS')
        check('after the reload the same four loops are as loud as before: nothing is doubled', abs(lb - la) <= 1.5 and abs(rb - ra) <= 1.5, f'L {la:.1f} -> {lb:.1f}, R {ra:.1f} -> {rb:.1f} dBFS')
        le, re_ = p['service_end_silence']
        check('and the final reload leaves silence', le < -80 and re_ < -80, f'L {le:.1f}, R {re_:.1f} dBFS')
    facts = {}
    for line in result.get('api', []):
        for key, value in re.findall(r'(\w+)=(-?\d+)', line):
            if line.startswith('FLOOD_RESULT') or line.startswith('LEAK_RESULT'):
                facts[key] = int(value)
    if 'free_instances_before' in facts:
        before, after, released = facts['free_instances_before'], facts['free_instances_after'], facts['race_voices_released_while_paused']
        check('releasing a paused bank gives every sound instance back (free instances before -> after the release of the paused voices)', after == before + released,
              f'{before} -> {after}, {released} paused voices released')
    if 'free_after_stop_while_paused' in facts:
        base = facts['free_instances_after']
        check('a stop sent to a PAUSED component does not free the voice (the instances stay taken)', facts['free_after_stop_while_paused'] <= base - 5, f'{base} -> {facts["free_after_stop_while_paused"]} free')
        check('resuming the component carries the stops out', facts['free_after_resume'] >= base - 1, f'{facts["free_after_stop_while_paused"]} -> {facts["free_after_resume"]} free')
        check('a voice resumed before its stop gives its instance back and answers', facts['free_after_resume_then_stop'] >= base - 1 and facts['answers_to_the_resumed_stops'] == 6, f'{facts["free_after_resume_then_stop"]} free, {facts["answers_to_the_resumed_stops"]} answers')
    return checks


def parse_restart(log):
    """The restart-from-pause scenario (voice_probe.lua, RIFF_VOICE_PROBE=restart | restart_coop): after every restart the free sound instances are counted against the registry."""
    measures, summary = [], None
    for line in api_lines(log):
        m = re.match(r'RESTART_MEASURE k=(\d+) session_mode=(\w+) free_instances=(\d+) registry_voices=(\d+) unmanaged_instances=(-?\d+) stale_callbacks=(\d+) stop_unconfirmed=(\d+) play_failures=(\d+) stop_failures=(\d+) duplicates=(\d+)', line)
        if m:
            keys = ('k', 'mode', 'free', 'registry', 'unmanaged', 'stale', 'unconfirmed', 'play_failures', 'stop_failures', 'duplicates')
            measures.append({key: (value if key == 'mode' else int(value)) for key, value in zip(keys, m.groups())})
        m = re.match(r'RESTART_SUMMARY baseline_unmanaged=(-?\d+) after_1=(-?\d+) after_2=(-?\d+) after_3=(-?\d+) stranded=(\d+) session_mode_last=(\w+)', line)
        if m:
            summary = {'baseline': int(m.group(1)), 'after': [int(m.group(2)), int(m.group(3)), int(m.group(4))], 'stranded': int(m.group(5)), 'mode': m.group(6)}
    return {'measures': measures, 'summary': summary}


def api_lines(log):
    lines = log if isinstance(log, list) else parse_api(log)
    return lines


def judge_restart(result, expect_mode):
    checks = []

    def check(name, ok, detail):
        checks.append({'check': name, 'ok': bool(ok), 'detail': detail})
    measures, summary = result['measures'], result['summary']
    check('four measurements (the start and after each of three restarts from the pause menu)', len(measures) == 4 and summary is not None, f'{len(measures)} measurements')
    if len(measures) == 4 and summary:
        check(f'the restarted races are {expect_mode} races', all(m['mode'] == expect_mode for m in measures), ', '.join(m['mode'] for m in measures))
        check('no sound instance is stranded by a restart from the pause menu (instances in use beyond the registry stay at the start value)', summary['stranded'] == 0 and all(m['unmanaged'] == summary['baseline'] for m in measures),
              'unmanaged instances ' + ', '.join(str(m['unmanaged']) for m in measures))
        check('every stop is answered, nothing arrives unannounced', all(m['unconfirmed'] == 0 and m['stale'] == 0 for m in measures), 'unconfirmed ' + ', '.join(str(m['unconfirmed']) for m in measures) + ' | stale ' + ', '.join(str(m['stale']) for m in measures))
        check('no play or stop failed and no component is used twice', all(m['play_failures'] == 0 and m['stop_failures'] == 0 and m['duplicates'] == 0 for m in measures), 'ok')
    return checks


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('log')
    parser.add_argument('wav')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    result = analyse(args.log, args.wav)
    result['api'] = parse_api(args.log)
    result['checks'] = judge(result)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2) + '\n')
    for c in result['checks']:
        print(('PASS ' if c['ok'] else 'FAIL ') + c['check'] + ' -- ' + c['detail'])
    return 0 if all(c['ok'] for c in result['checks']) else 1


if __name__ == '__main__':
    sys.exit(main())
