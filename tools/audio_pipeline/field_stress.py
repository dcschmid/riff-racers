#!/usr/bin/env python3
"""S4-15: read and judge the twelve-driver stress test of the REAL engine (game/main/field_probe.lua, RIFF_FIELD_PROBE=1 ./tools/defold audio-smoke --mode fixture).

The probe parks the eleven rivals and moves them by a script around the player; it prints one `FIELD_PROBE phase=...` line per phase, a TOTAL line and an UNLOAD line. This tool turns the
log into numbers and judges them against the budgets (docs/engineering/audio-sprint-4/10-mixing.md): the judgement is code, so a change of the budgets or a regression shows in the tests
(tests/test_audio_field.py) against the numbers MEASURED in the real engine (tests/fixtures/field_probe_engine_1_14_1.json).

usage: field_stress.py LOG [--json OUT] [--maximum N]
"""
import argparse
import json
import re
import sys
from pathlib import Path

PHASES = ['grid', 'streams', 'weave', 'burst', 'empty']
PAIR = re.compile(r'(\w+)=(\S+)')
BUDGET = {
    'managed_peak': 33,        # voices.lua hard cap of managed voices (28 sound instances of 48 stay free for the direct callers and the engine's own reserve)
    'peak_sfx': 20,            # the sfx category cap
}
NEAR_MIN = .95                 # the immediate opponent has a voice in at least this share of the frames in which it is near (phases where it can be near at all)


def number(text):
    try:
        return int(text)
    except ValueError:
        try:
            return float(text)
        except ValueError:
            return text


def parse(log_text):
    """{'phases': {name: {...}}, 'total': {...}, 'unload': {...}, 'passed': bool, 'failures': [...]} from the FIELD_PROBE lines of an engine log."""
    result = {'phases': {}, 'total': {}, 'unload': {}, 'passed': 'FIELD_PROBE_PASS' in log_text, 'failures': []}
    for line in log_text.splitlines():
        index = line.find('FIELD_PROBE ')
        if index < 0:
            continue
        body = line[index + len('FIELD_PROBE '):]
        values = {key: number(value) for key, value in PAIR.findall(body)}
        if body.startswith('FAIL'):
            result['failures'].append(body)
        elif body.startswith('phase='):
            name = values.pop('phase')
            if 'near' in values and '/' in str(values['near']):
                covered, frames = str(values['near']).split('/')
                values['near_covered'], values['near_frames'] = int(covered), int(frames)
                del values['near']
            result['phases'][name] = values
        elif body.startswith('TOTAL'):
            result['total'] = values
        elif body.startswith('UNLOAD'):
            result['unload'] = values
    return result


def judge(result, maximum):
    """The list of what is wrong with a run (empty = within the budgets)."""
    wrong = list(result['failures'])
    if not result['passed']:
        wrong.append('the probe did not print FIELD_PROBE_PASS')
    for name in PHASES:
        if name not in result['phases']:
            wrong.append('phase %s is missing' % name)
    for name, phase in result['phases'].items():
        if phase.get('rival_voices_peak', 0) > maximum:
            wrong.append('%s: %d rival voices alive, maximum %d' % (name, phase['rival_voices_peak'], maximum))
        if phase.get('refused', 0) != 0:
            wrong.append('%s: %d refused starts' % (name, phase['refused']))
        frames = phase.get('near_frames', 0)
        if frames >= 30 and phase['near_covered'] < NEAR_MIN * frames:
            wrong.append('%s: the nearest rival had a voice in %.1f %% of %d frames (minimum %d %%)' % (name, 100 * phase['near_covered'] / frames, frames, 100 * NEAR_MIN))
    total = result['total']
    if total.get('managed_peak', 99) > BUDGET['managed_peak']:
        wrong.append('managed voices peaked at %s (cap %d)' % (total.get('managed_peak'), BUDGET['managed_peak']))
    if total.get('peak_sfx', 99) > BUDGET['peak_sfx']:
        wrong.append('sfx voices peaked at %s (cap %d)' % (total.get('peak_sfx'), BUDGET['peak_sfx']))
    for key in ('engine_failed', 'stale', 'unconfirmed', 'refused'):
        if total.get(key, 1) != 0:
            wrong.append('%s = %s (must be 0)' % (key, total.get(key)))
    if total.get('audit') != 'ok':
        wrong.append('the voice registry is not consistent (%s)' % total.get('audit'))
    if result['unload'].get('voices_left', 1) != 0:
        wrong.append('%s voices survived the unload' % result['unload'].get('voices_left'))
    return wrong


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('log')
    parser.add_argument('--json')
    parser.add_argument('--maximum', type=int, default=6)
    args = parser.parse_args(argv)
    result = parse(Path(args.log).read_text(errors='replace'))
    wrong = judge(result, args.maximum)
    if args.json:
        Path(args.json).write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    for name in PHASES:
        if name in result['phases']:
            print(name, json.dumps(result['phases'][name], sort_keys=True))
    print('total', json.dumps(result['total'], sort_keys=True))
    print('unload', json.dumps(result['unload'], sort_keys=True))
    print('JUDGEMENT:', 'within the budgets' if not wrong else '; '.join(wrong))
    return 1 if wrong else 0


if __name__ == '__main__':
    sys.exit(main())
