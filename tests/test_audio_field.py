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


PROBE_START = 'DEBUG:SCRIPT: FIELD_PROBE START racers=12 w=1000.000'


def timed_log(with_w=True):
    """The probe's lines for five phases of 2 s each (the real ones are 8/15/8/8/5 s), phase p ends at 1000 + 2p."""
    lines = [PROBE_START if with_w else 'DEBUG:SCRIPT: FIELD_PROBE START racers=12']
    for n, name in enumerate(field_stress.PHASES, 1):
        w = ' w=%.3f' % (1000 + 2 * n) if with_w else ''
        lines.append('DEBUG:SCRIPT: FIELD_PROBE phase=%s seconds=2.0 steps=%d audio_ms_mean=%.3f near=0/0 refused=0%s' % (name, 100 * n, 0.1 * n, w))
    lines.append('DEBUG:SCRIPT: FIELD_PROBE TOTAL managed_peak=10 peak_sfx=5 refused=0 engine_failed=0 stale=0 unconfirmed=0 audit=ok')
    lines.append('DEBUG:SCRIPT: FIELD_PROBE UNLOAD voices_left=0')
    lines.append('DEBUG:SCRIPT: FIELD_PROBE_PASS')
    # real frame windows (RR_PERF, 5 s each) for the run from 1000 to 1010: one before it, one ending at 1005, one ending at 1010
    for w, fps, p50, p95 in ((995.0, 100.0, 10.0, 15.0), (1005.0, 80.0, 12.5, 18.0), (1010.0, 90.0, 11.1, 16.0)):
        lines.append('DEBUG:SCRIPT: RR_PERF {"window":1,"frames":%d,"span_s":5.00,"avg_ms":%.2f,"p50_ms":%.2f,"p95_ms":%.2f,"p99_ms":%.2f,"max_ms":%.2f,"fps":%.2f,"w":%.3f,"rec":"IDLE"}'
                     % (fps * 5, 1000 / fps, p50, p95, p95 + 5, p95 + 10, fps, w))
    return '\n'.join(lines)


def sample_rows(sound_per_second, main_per_second=100, seconds=11):
    """0.5 s samples from t=1000 on: the `sound` thread gains `sound_per_second` ticks per second, `Main` gains `main_per_second` (a tick = 1/CLK_TCK s)."""
    rows = []
    for i in range(int(seconds * 2) + 1):
        t = i / 2
        rows.append({'t': 1000 + t, 'rss_kib': 1000, 'hwm_kib': 1000, 'threads': 3, 'busy': int(t * 50), 'total': int(t * 1000), 'drm': None,
                     'ticks': {'sound#11': int(sound_per_second * t), 'Main#10': int(main_per_second * t)}})
    return rows


class FieldCost(unittest.TestCase):
    """tools/audio_pipeline/field_cost.py: the per-phase CPU and frame numbers of the old/new cost series, on logs and samples whose answer is known."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'tools'))
        import baseline  # noqa: E402
        import field_cost  # noqa: E402
        cls.bl, cls.fc = baseline, field_cost

    def test_the_phase_windows_come_from_the_wall_clock_of_the_probe(self):
        windows, result = self.fc.windows_of(timed_log())
        self.assertEqual([('grid', 1000.0, 1002.0), ('streams', 1002.0, 1004.0), ('weave', 1004.0, 1006.0), ('burst', 1006.0, 1008.0), ('empty', 1008.0, 1010.0)], windows)
        self.assertTrue(result['passed'])
        self.assertIsNone(self.fc.windows_of(timed_log(with_w=False))[0], 'a build without w= cannot be cut into phases: NOT MEASURED, never guessed')

    def test_the_cpu_of_a_window_is_the_growth_of_the_ticks(self):
        hz = self.bl.HZ
        rows = sample_rows(sound_per_second=hz * 0.04, main_per_second=hz * 0.9)
        cpu = self.fc.cpu(rows, 1002, 1008)
        self.assertAlmostEqual(0.04, cpu['sound_cores'], places=2)
        self.assertAlmostEqual(0.9, cpu['main_cores'], places=2)
        self.assertAlmostEqual(0.94, cpu['engine_cores'], places=2)
        self.assertEqual({}, self.fc.cpu(rows, 5000, 5001), 'a window without samples is empty, not zero')

    def test_a_run_folder_is_measured_per_phase_and_in_total(self):
        import tempfile
        hz = self.bl.HZ
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / 'new_r1'
            folder.mkdir()
            (folder / 'engine.log').write_text(timed_log())
            self.bl.save_samples(sample_rows(sound_per_second=hz * 0.05), folder / 'samples.csv.gz')
            (folder / 'run.json').write_text(json.dumps({'label': 'new_r1', 'accepted': True, 'gate': {'busy_pct': 3.0}, 'screen_before': {'load1': 0.4}, 'exit_code': 0}))
            run = self.fc.measure(folder)
        self.assertEqual(['grid', 'streams', 'weave', 'burst', 'empty'], list(run['phases']))
        self.assertAlmostEqual(0.05, run['phases']['weave']['sound_cores'], places=2)
        self.assertEqual(1500, run['total']['steps'])
        self.assertEqual(round(sum(0.1 * n * 100 * n for n in range(1, 6)) / 1500, 4), run['total']['audio_ms_mean'], 'weighted by the steps of each phase')
        # the real frame times: only the windows completely inside the run count (1000..1010): the one ending at 1005 and the one ending at 1010, not the one before
        self.assertEqual(2, run['total']['perf_windows'])
        self.assertEqual(85.0, run['total']['fps'])
        self.assertEqual(28.0, run['total']['frame_ms_max'], 'the worst frame of the windows inside (p95 18 + 10)')
        self.assertEqual(0, run['phases']['streams']['perf_windows'], 'a phase of 2 s holds no 5 s window: NOT MEASURED, not borrowed from its neighbour')
        self.assertNotIn('fps', run['phases']['streams'])
        self.assertTrue(run['conditions']['probe_passed'])

    def test_two_states_are_called_different_only_when_their_ranges_do_not_overlap(self):
        def run(sound, frame):
            phases = {name: {'sound_cores': sound, 'frame_ms_p50': frame} for name in field_stress.PHASES}
            return {'accepted': True, 'phases': phases, 'total': {'sound_cores': sound, 'frame_ms_p50': frame}}
        summary = self.fc.summarize({'old': [run(.04, 10), run(.05, 10.2), run(.045, 9.9)], 'new': [run(.08, 10.1), run(.09, 10.0), run(.085, 10.3)]})
        self.assertEqual('new higher (separable)', self.fc.compare(summary, 'sound_cores', 'total'))
        self.assertEqual('inside the scatter', self.fc.compare(summary, 'frame_ms_p50', 'total'))
        self.assertEqual('NOT MEASURED', self.fc.compare(summary, 'fps', 'total'))
        rejected = self.fc.summarize({'old': [run(.04, 10), {'accepted': False, 'phases': {}, 'total': {}}], 'new': [run(.04, 10)]})
        self.assertEqual(1, rejected['old']['runs'], 'a rejected run is not part of the numbers')
        self.assertIn('| total | sound thread (cores) |', self.fc.table(summary))


COST = ROOT / 'tests/fixtures/field_cost_engine_1_14_1.json'


@unittest.skipUnless(COST.exists(), 'the cost series is not recorded yet')
class RecordedCost(unittest.TestCase):
    """The series measured in the real engine (field_cost.py run: old against new, alternating, vsync off, quiet gate): what the numbers must satisfy to count as a measurement at all."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'tools'))
        import field_cost  # noqa: E402
        cls.fc = field_cost
        cls.data = json.loads(COST.read_text())

    def test_four_accepted_runs_per_state_on_a_quiet_machine(self):
        for state in ('old', 'new'):
            runs = self.data['runs'][state]
            self.assertEqual(4, len(runs), state)
            for run in runs:
                self.assertTrue(run['accepted'], run['label'])
                self.assertTrue(run['conditions']['probe_passed'], run['label'])
                self.assertLessEqual(run['conditions']['other_cpu_pct'], 12, 'the gate of the baseline tool: foreign load of the machine in the window, in percent (%s)' % run['label'])
                self.assertEqual(0, run['conditions']['exit_code'])
        self.assertNotEqual(self.data['manifest']['builds']['old']['game_arcd_sha256'], self.data['manifest']['builds']['new']['game_arcd_sha256'], 'two different builds')

    def test_the_vsync_off_runs_really_ran_faster_than_the_display(self):
        for state in ('old', 'new'):
            for run in self.data['runs'][state]:
                self.assertGreater(run['total']['fps'], 75, 'a run at the display rate would measure vsync, not the game (%s)' % run['label'])

    def test_what_the_series_found(self):
        summary = self.fc.summarize(self.data['runs'])
        total = lambda key: self.fc.compare(summary, key, 'total')
        # the cost of the new rule is not separable from the run-to-run scatter in the sound thread, the main thread, the frame rate or the frame times ...
        for key in ('sound_cores', 'main_cores', 'engine_cores', 'fps', 'frame_ms_p50', 'frame_ms_p95', 'frame_ms_p99', 'frame_ms_max'):
            self.assertEqual('inside the scatter', total(key), key)
        # ... and the audio step per physics step is higher by a small amount: smaller than a tenth of a millisecond
        old, new = summary['old']['total']['audio_ms_mean'], summary['new']['total']['audio_ms_mean']
        self.assertGreaterEqual(new['median'], old['median'])
        self.assertLess(new['median'] - old['median'], 0.1)
        self.assertLess(new['median'], 1.0, 'the audio step is far below a millisecond of the 16.7 ms physics step')


if __name__ == '__main__':
    unittest.main()
