"""S4-15: twelve drivers. The relevance and voice-budget model of the rival engines (game/core/audio/field.lua, used by engine.lua), run through the project's Lua runner in both interpreter lanes,
the recorded field of a real race, the extractor that cut it, and the judgement of the real-engine stress test (game/main/field_probe.lua) against the numbers measured in Defold 1.14.1."""
import json
import os
import shutil
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import field_fixture  # noqa: E402
import field_stress  # noqa: E402
import lua_suite  # noqa: E402

FIXTURE = ROOT / 'tests/fixtures/audio_field_engine_iron_chorus.csv'
STRESS = ROOT / 'tests/fixtures/field_probe_engine_1_14_1.json'


def run_lane(prefix, interpreter=None):
    source = lua_suite.PRELUDE + prefix + "package.path='./?.lua;'..package.path\nrequire 'tests.audio_field_relevance'"
    saved = os.environ.get('RIFF_QA_LUA')
    if interpreter:
        os.environ['RIFF_QA_LUA'] = interpreter
    try:
        code, output, _ = lua_suite.run_source(source)
    finally:
        if interpreter:
            if saved is None:
                os.environ.pop('RIFF_QA_LUA', None)
            else:
                os.environ['RIFF_QA_LUA'] = saved
    return code, output


class FieldModel(unittest.TestCase):
    def test_rules_scripted_fields_overload_and_the_recorded_field(self):
        code, output = run_lane('')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FIELD RELEVANCE PASS', output)
        self.assertIn('incl. the recorded field of a real race', output)

    @unittest.skipUnless(shutil.which('luajit'), 'luajit is not installed')
    def test_under_the_engine_vm(self):
        code, output = run_lane('SKIP_REAL_LAP=true\n', 'luajit -joff')
        self.assertEqual(0, code, output[-2500:])
        self.assertIn('AUDIO FIELD RELEVANCE PASS', output)


class RecordedField(unittest.TestCase):
    def test_the_fixture_is_the_recording_of_a_real_race(self):
        lines = FIXTURE.read_text().splitlines()
        self.assertIn('S4-15 recorded field (real engine)', lines[0])
        expect = dict(part.split('=') for part in lines[1].replace('# expect ', '').split())
        rows = [line for line in lines if not line.startswith('#')]
        listeners = [line for line in rows if line.startswith('L,')]
        rivals = [line for line in rows if line.startswith('O,')]
        self.assertEqual(int(expect['listener_rows']), len(listeners))
        self.assertEqual(int(expect['rival_rows']), len(rivals))
        times = [float(line.split(',')[1]) for line in listeners]
        self.assertEqual(sorted(times), times, 'the ticks are in order')
        self.assertTrue(all(abs((b - a) - .05) < .002 for a, b in zip(times, times[1:])), 'the recorder ticks every 50 ms')
        ids = {int(line.split(',')[2]) for line in rivals}
        self.assertTrue(ids <= set(range(2, 13)), 'rivals are karts 2 to 12 of a twelve-driver field: %s' % sorted(ids))

    def test_the_extractor_copies_rows_as_they_were_logged(self):
        log = '\n'.join([
            'DEBUG:SCRIPT: AUDIO_LISTENER 1.000,1.0000,2.0000,0.50000,1.0000,5.0000,-8.0000,0.000000,0.000000,0.000000,1.000000',
            'DEBUG:SCRIPT: AUDIO_OPP 1.000,3,4.0000,5.0000,1.0000,0.0000',
            'DEBUG:SCRIPT: AUDIO_LISTENER 1.050,1.0000,2.5000,0.50000,1.0000,5.0000,-7.5000,0.000000,0.000000,0.000000,1.000000',
            'DEBUG:SCRIPT: AUDIO_OPP 1.050,3,4.0000,5.1000,1.0000,0.0000',
            'DEBUG:SCRIPT: AUDIO_OPP 1.050,4,9.0000,9.0000,0.0000,0.0000',
            'DEBUG:SCRIPT: AUDIO_LISTENER 9.000,1.0000,2.5000,0.50000,1.0000,5.0000,-7.5000,0.000000,0.000000,0.000000,1.000000',
        ])
        rows, listener_rows, rival_rows = field_fixture.cut(log, 1.0, 2.0)
        self.assertEqual(2, listener_rows)
        self.assertEqual(3, rival_rows)
        self.assertEqual('L,1.000,1.0000,2.0000,0.50000,1.0000,5.0000,-8.0000,0.000000,0.000000,0.000000,1.000000', rows[0])
        self.assertEqual('O,1.000,3,4.0000,5.0000,1.0000,0.0000', rows[1])
        self.assertEqual(['L', 'O', 'L', 'O', 'O'], [row[0] for row in rows], 'each rival row follows the listener row of its tick')


def stress_log(phases=None, total=None, unload=None, passed=True):
    """A log in the shape game/main/field_probe.lua prints, for the judge."""
    lines = ['DEBUG:SCRIPT: FIELD_PROBE START racers=12']
    for name, values in (phases or {}).items():
        lines.append('DEBUG:SCRIPT: FIELD_PROBE phase=%s seconds=8.0 frames=480 %s' % (name, ' '.join('%s=%s' % kv for kv in values.items())))
    lines.append('DEBUG:SCRIPT: FIELD_PROBE TOTAL ' + ' '.join('%s=%s' % kv for kv in (total or {}).items()))
    lines.append('DEBUG:SCRIPT: FIELD_PROBE UNLOAD ' + ' '.join('%s=%s' % kv for kv in (unload or {'voices_left': 0}).items()))
    if passed:
        lines.append('DEBUG:SCRIPT: FIELD_PROBE_PASS')
    return '\n'.join(lines)


GOOD_PHASE = {'rival_voices_peak': 4, 'starts': 4, 'swaps': 0, 'leaves': 0, 'near': '480/480', 'refused': 0}
GOOD_TOTAL = {'managed_peak': 24, 'peak_sfx': 15, 'engine_failed': 0, 'stale': 0, 'unconfirmed': 0, 'refused': 0, 'audit': 'ok'}


class StressJudgement(unittest.TestCase):
    def good(self):
        return {name: dict(GOOD_PHASE) for name in field_stress.PHASES}

    def test_a_run_within_the_budgets_is_accepted(self):
        result = field_stress.parse(stress_log(self.good(), GOOD_TOTAL))
        self.assertEqual([], field_stress.judge(result, 6))

    def test_every_budget_is_enforced(self):
        def wrong(phases=None, total=None, unload=None, passed=True):
            p = self.good()
            for name, patch in (phases or {}).items():
                p[name].update(patch)
            t = dict(GOOD_TOTAL);t.update(total or {})
            return field_stress.judge(field_stress.parse(stress_log(p, t, unload, passed)), 6)
        self.assertTrue(any('7 rival voices' in w for w in wrong({'burst': {'rival_voices_peak': 7}})))
        self.assertTrue(any('refused starts' in w for w in wrong({'grid': {'refused': 3}})))
        self.assertTrue(any('nearest rival' in w for w in wrong({'streams': {'near': '300/480'}})))
        self.assertTrue(any('managed voices peaked' in w for w in wrong(total={'managed_peak': 34})))
        self.assertTrue(any('sfx voices peaked' in w for w in wrong(total={'peak_sfx': 21})))
        self.assertTrue(any('engine_failed' in w for w in wrong(total={'engine_failed': 1})))
        self.assertTrue(any('stale' in w for w in wrong(total={'stale': 2})))
        self.assertTrue(any('not consistent' in w for w in wrong(total={'audit': 'BAD(no_id=1)'})))
        self.assertTrue(any('survived the unload' in w for w in wrong(unload={'voices_left': 2})))
        self.assertTrue(any('did not print' in w for w in wrong(passed=False)))
        p = self.good();del p['weave']
        self.assertTrue(any('weave is missing' in w for w in field_stress.judge(field_stress.parse(stress_log(p, GOOD_TOTAL)), 6)))

    def test_a_failure_line_of_the_probe_is_reported(self):
        log = stress_log(self.good(), GOOD_TOTAL) + '\nDEBUG:SCRIPT: FIELD_PROBE FAIL 7 rival voices alive (maximum 6)'
        self.assertTrue(any('FAIL' in w for w in field_stress.judge(field_stress.parse(log), 6)))

    @unittest.skipUnless(STRESS.exists(), 'the real-engine result is not recorded yet')
    def test_the_numbers_measured_in_the_real_engine_are_within_the_budgets(self):
        result = json.loads(STRESS.read_text())
        self.assertEqual([], field_stress.judge(result, 6))
        self.assertEqual(field_stress.PHASES, [name for name in field_stress.PHASES if name in result['phases']])


if __name__ == '__main__':
    unittest.main()
