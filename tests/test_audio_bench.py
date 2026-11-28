"""S4-39: the before/after benchmark of the audio (tools/audio_pipeline/bench_ab.py).

Known-answer tests of the evaluation (what counts as a REAL difference, the alternation of the arms, the paired change, the table), the scenario of the longest race, and the committed result files
(benchmark-before-after.csv, the build hashes) against the acceptance of the package: three valid repetitions per arm and scenario, no change to a global sound limit without approval."""
import csv
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import baseline as bl  # noqa: E402
import bench_ab as ab  # noqa: E402

DOCS = ROOT / 'docs/engineering/audio-sprint-4'
CSV_PATH = DOCS / 'benchmark-before-after.csv'


def run_row(scenario, arm, rep, **values):
    row = {'scenario': scenario, 'arm': arm, 'rep': rep}
    row.update(values)
    return row


class Evaluation(unittest.TestCase):
    def test_the_arms_alternate_and_reverse_every_second_repetition(self):
        order = [ab.arm_order(rep, ['before', 'after']) for rep in (1, 2, 3, 4)]
        self.assertEqual(order, [['before', 'after'], ['after', 'before'], ['before', 'after'], ['after', 'before']])

    def test_an_arm_can_carry_extra_configs_after_plus_signs(self):
        items = ['after=build/a/game.projectc', 'after_nocrowd=build/a/game.projectc+racing.audio_crowd=0+racing.music_chase=off']
        self.assertEqual({k: v.name for k, v in ab.parse_arms(items).items()}, {'after': 'game.projectc', 'after_nocrowd': 'game.projectc'})
        self.assertEqual(ab.arm_configs(items), {'after': {}, 'after_nocrowd': {'racing.audio_crowd': '0', 'racing.music_chase': 'off'}})

    def test_labels_round_trip_including_arm_names_with_underscores(self):
        for sid, arm, rep in (('AB-01', 'before', 1), ('AB-11', 'before_s415', 3), ('AB-12', 'after', 2)):
            self.assertEqual(ab.split_label(ab.label_of(sid, arm, rep)), (sid, arm, rep))

    def test_a_difference_inside_the_spread_is_not_real(self):
        before = ab.stats([100.0, 110.0, 120.0])
        after = ab.stats([105.0, 115.0, 125.0])
        d, pct, verdict = ab.compare(before, after, 'higher')
        self.assertEqual((d, verdict), (5.0, 'within spread'))

    def test_a_difference_beyond_the_spread_is_named_in_the_right_direction(self):
        before = ab.stats([100.0, 101.0, 102.0])
        after = ab.stats([80.0, 81.0, 82.0])
        self.assertEqual(ab.compare(before, after, 'higher')[2], 'AFTER WORSE (beyond spread)')
        self.assertEqual(ab.compare(before, after, 'lower')[2], 'AFTER BETTER (beyond spread)')
        self.assertEqual(ab.compare(before, after, 'info')[2], 'info')

    def test_separated_ranges_below_three_percent_are_still_not_real(self):
        before = ab.stats([100.0, 100.1, 100.2])
        after = ab.stats([102.0, 102.1, 102.2])
        self.assertEqual(ab.compare(before, after, 'lower')[2], 'within spread')

    def test_fewer_than_three_runs_never_make_a_real_difference(self):
        self.assertEqual(ab.compare(ab.stats([100.0, 101.0]), ab.stats([50.0, 51.0, 52.0]), 'higher')[2], 'too few runs (<3)')
        self.assertEqual(ab.compare(ab.stats([100.0]), ab.stats([50.0]), 'lower')[2], 'too few runs (<3)')

    def test_a_missing_side_is_not_measured_and_never_zero(self):
        self.assertEqual(ab.compare(None, ab.stats([1.0]), 'lower'), (None, None, 'NOT MEASURED'))
        self.assertIsNone(ab.stats([None, None]))

    def test_the_paired_change_uses_only_repetitions_both_arms_have(self):
        rows = {'before': [run_row('A', 'before', 1, fps=100.0), run_row('A', 'before', 2, fps=100.0)], 'after': [run_row('A', 'after', 1, fps=90.0), run_row('A', 'after', 3, fps=50.0)]}
        self.assertEqual(ab.paired(rows, 'fps'), -10.0)

    def test_the_table_has_one_row_per_scenario_and_metric_with_the_hashes(self):
        runs = [run_row('AB-01', 'before', r, fps=100.0 + r, median_ms=10.0, p99_ms=20.0, rss_mib_max=400.0) for r in (1, 2, 3)] + \
               [run_row('AB-01', 'after', r, fps=70.0 + r, median_ms=14.0, p99_ms=21.0, rss_mib_max=401.0) for r in (1, 2, 3)]
        rows = ab.table_rows(runs, {'arms': {'before': {'game_arcd_sha256': 'a' * 64}, 'after': {'game_arcd_sha256': 'b' * 64}}})
        by_metric = {r['metric']: r for r in rows}
        self.assertEqual(set(by_metric), {'fps', 'median_ms', 'p99_ms', 'rss_mib_max'})
        self.assertEqual(by_metric['fps']['verdict'], 'AFTER WORSE (beyond spread)')
        self.assertEqual(by_metric['median_ms']['verdict'], 'AFTER WORSE (beyond spread)')
        self.assertEqual(by_metric['rss_mib_max']['verdict'], 'within spread')
        self.assertEqual(by_metric['fps']['before_archive_sha256'], 'a' * 16)
        self.assertEqual(by_metric['fps']['after_n'], 3)

    def test_the_aa_control_reports_how_far_identical_builds_differ(self):
        runs = [run_row('AB-01', 'before', r, fps=100.0, median_ms=10.0) for r in (1, 2, 3)] + [run_row('AB-01', 'before_b', r, fps=97.0, median_ms=10.3) for r in (1, 2, 3)]
        control = ab.aa_control(runs, 'AB-01')
        self.assertEqual(control['fps']['diff_pct'], -3.0)
        self.assertEqual(control['median_ms']['diff_pct'], 3.0)
        self.assertNotIn('p99_ms', control)
        later = runs + [run_row('AB-01', 'before', 4, fps=50.0, median_ms=20.0)]            # a repetition only one arm has (the drift of a later stage) never enters the control
        self.assertEqual(ab.aa_control(later, 'AB-01')['fps']['a_n'], 3)

    def test_another_arm_can_be_the_target_of_the_comparison(self):
        runs = [run_row('AB-01', 'after', r, audio_update_ms_mean=0.65) for r in (1, 2, 3)] + [run_row('AB-01', 'opt', r, audio_update_ms_mean=0.55) for r in (1, 2, 3)]
        rows = ab.table_rows(runs, {'arms': {'after': {'game_arcd_sha256': 'a' * 64}, 'opt': {'game_arcd_sha256': 'b' * 64}}}, target='opt')
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]['before_arm'], rows[0]['verdict'], rows[0]['before_archive_sha256'], rows[0]['after_archive_sha256']), ('after', 'AFTER BETTER (beyond spread)', 'a' * 16, 'b' * 16))
        self.assertEqual(ab.table_rows(runs, None, target='nothing'), [])

    def test_a_scenario_without_an_after_arm_makes_no_row(self):
        self.assertEqual(ab.table_rows([run_row('AB-01', 'before', 1, fps=1.0)]), [])

    def test_every_metric_is_a_column_of_the_baseline_row(self):
        run = {'label': 'AB-01_r1', 'scenario': 'AB-01', 'accepted': True, 'kind': 'bench', 'track': 'iron_chorus', 'wall_s': 1, 'checks': {}, 'host': {'gpu': 'x'}}
        row = bl.row_of(run)
        for metric in ab.METRICS:
            self.assertIn(metric, row, metric)

    def test_every_baseline_scenario_has_a_priority_and_a_reason(self):
        self.assertEqual(set(ab.PRIORITY), {s['id'] for s in bl.SCENARIOS})


class LongestRace(unittest.TestCase):
    def test_ab_12_is_the_eleven_lap_race_of_the_top_difficulty(self):
        difficulties = json.loads((ROOT / 'game/content/foundation/difficulties.json').read_text())
        items = difficulties if isinstance(difficulties, list) else difficulties.get('difficulties', difficulties)
        by_id = {d['id']: d for d in (items if isinstance(items, list) else items.values())}
        scenario = bl.BY_ID['AB-12']
        self.assertEqual(by_id[scenario['config']['racing.difficulty']]['lap_count'], 11)
        self.assertEqual(max(d['lap_count'] for d in by_id.values()), 11)
        self.assertEqual(scenario['tier'], 3)
        self.assertEqual(scenario['kind'], 'bench')                                        # the race smoke would build its own five-driver three-lap race: not the field, not eleven laps
        self.assertNotIn('racing.smoke', {**bl.COMMON, **bl.BENCH, **scenario['config']})
        window = int(scenario['config']['racing.benchmark_seconds']) - int(bl.BENCH['racing.benchmark_warmup'])
        self.assertGreaterEqual(window, 600)                                                # a long window, not the 60 s of AB-01
        self.assertGreater(scenario['timeout'], int(scenario['config']['racing.benchmark_seconds']) + 120)

    def test_the_standard_sets_do_not_include_it(self):
        self.assertNotIn('AB-12', [s['id'] for s in bl.SCENARIOS if s['tier'] <= 2])


class Wiring(unittest.TestCase):
    def test_the_two_arms_use_one_engine_and_the_protocol_conditions(self):
        text = (ROOT / 'tools/audio_pipeline/bench_ab.py').read_text()
        self.assertIn("bl.run_once(scenario, label, out, None, args.max_wait_h * 3600, 'wave')", text)       # the baseline's own run: same gate, same checks, wave capture
        self.assertRegex(text, r"scenario = \{\*\*bl\.BY_ID\[sid\], 'project': str\(arms\[arm\]\)\}")          # only the archive differs between the arms

    def test_game_project_is_unchanged_by_this_package(self):
        import subprocess
        base = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-38', '-n', '1'], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        if not base:
            self.skipTest('no S4-38 commit in this checkout')
        first = subprocess.run(['git', 'log', '--format=%H', '--grep=^S4-39'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        if not first:
            self.skipTest('no S4-39 commit yet')
        changed = subprocess.run(['git', 'diff', '--name-only', base, first[0], '--', 'game.project', 'game/render', 'native'], cwd=ROOT, capture_output=True, text=True).stdout.split()
        self.assertEqual(changed, [], 'S4-39 must not change global sound limits or the renderer without approval')


class Optimization(unittest.TestCase):
    """S4-39, A-22: the optimization of the audio step (service.lua, pit.lua, ambience.lua) is behaviour-neutral and measured: the recorded mix is the same, the audio update is cheaper, the frame time does not move."""

    @classmethod
    def setUpClass(cls):
        path = DOCS / 'benchmark-optimization.csv'
        cls.rows = list(csv.DictReader(path.open())) if path.is_file() else None

    def pick(self, scenario, metric, before='after'):
        return next(r for r in self.rows if r['scenario'] == scenario and r['before_arm'] == before and r['metric'] == metric)

    def test_the_audio_update_is_cheaper_in_every_measured_scenario(self):
        self.assertIsNotNone(self.rows, 'benchmark-optimization.csv is missing')
        for sid in ('AB-01', 'AB-07', 'AB-10', 'AB-11'):
            r = self.pick(sid, 'audio_update_ms_mean')
            self.assertLess(float(r['after_median']), float(r['before_median']), sid)             # 'after' columns are the optimized build here
            self.assertGreaterEqual(int(r['before_n']), 3)
            self.assertGreaterEqual(int(r['after_n']), 3)

    def test_the_recorded_mix_is_the_same_loudness_before_and_after(self):
        for sid in ('AB-01', 'AB-07', 'AB-10', 'AB-11'):
            r = self.pick(sid, 'rec_window_lufs')
            self.assertAlmostEqual(float(r['before_median']), float(r['after_median']), delta=0.05, msg=sid)

    def test_the_frame_time_does_not_move_beyond_the_spread_except_by_noise_that_more_runs_resolved(self):
        for sid in ('AB-01', 'AB-07', 'AB-10', 'AB-11'):
            for metric in ('median_ms', 'fps'):
                self.assertIn(self.pick(sid, metric)['verdict'], ('within spread', 'equal'), sid + ' ' + metric)

    def test_no_run_has_an_error_and_the_hashes_match_the_facts(self):
        facts = json.loads((DOCS / 'benchmark/optimization/facts.json').read_text())
        for r in self.rows:
            self.assertEqual(r['after_archive_sha256'], facts['arms']['opt']['game_arcd_sha256'][:16])
            self.assertEqual(r['before_archive_sha256'], facts['arms'][r['before_arm']]['game_arcd_sha256'][:16])
        for r in csv.DictReader((DOCS / 'benchmark/optimization/runs.csv').open()):
            self.assertEqual((r['audio_problem_lines'], r['script_errors'], r['rec_clipped_samples']), ('0', '0', '0'), r['run'])

    def test_the_profile_shows_the_saving_where_the_code_changed(self):
        profile = json.loads((DOCS / 'benchmark/optimization/profile/profile.json').read_text())
        delta = profile['delta_ms']
        self.assertLess(delta['ambience'], -0.03)
        self.assertLess(delta['pit'], -0.01)
        self.assertLess(delta['total_ms'], -0.05)
        for module in ('drive', 'plan', 'listener', 'feedback', 'crash', 'crowd', 'weather', 'tyres'):
            self.assertLess(abs(delta[module]), 0.005, module + ' was not touched')


class Evidence(unittest.TestCase):
    """The committed result: reproducible numbers with their build hashes, at least three valid runs per arm and scenario that is reported as measured."""

    @classmethod
    def setUpClass(cls):
        cls.rows = list(csv.DictReader(CSV_PATH.open())) if CSV_PATH.is_file() else None

    def test_the_csv_exists_and_carries_the_build_hashes(self):
        self.assertIsNotNone(self.rows, 'benchmark-before-after.csv is missing')
        for r in self.rows:
            self.assertRegex(r['before_archive_sha256'], r'^[0-9a-f]{16}$')
            self.assertRegex(r['after_archive_sha256'], r'^[0-9a-f]{16}$')
        self.assertEqual(len({r['after_archive_sha256'] for r in self.rows}), 1, 'one after build in the whole table')

    def test_every_measured_row_rests_on_at_least_three_valid_runs(self):
        for r in self.rows:
            if r['verdict'] == 'NOT MEASURED':
                continue
            self.assertGreaterEqual(int(r['before_n'] or 0), 3, '%s %s' % (r['scenario'], r['metric']))
            self.assertGreaterEqual(int(r['after_n'] or 0), 3, '%s %s' % (r['scenario'], r['metric']))

    def test_the_hashes_in_the_csv_are_the_ones_of_facts_json(self):
        facts = json.loads((DOCS / 'benchmark/facts.json').read_text())
        for r in self.rows:
            self.assertEqual(r['after_archive_sha256'], facts['arms']['after']['game_arcd_sha256'][:16])
            self.assertEqual(r['before_archive_sha256'], facts['arms'][r['before_arm']]['game_arcd_sha256'][:16])
        self.assertNotEqual(facts['arms']['before']['game_arcd_sha256'], facts['arms']['after']['game_arcd_sha256'])
        self.assertEqual(facts['arms']['before']['game_arcd_sha256'], facts['arms']['before_b']['game_arcd_sha256'])        # the A/A control is the same build

    def test_the_run_table_has_three_valid_runs_per_arm_and_scenario_and_no_errors(self):
        runs = list(csv.DictReader((DOCS / 'benchmark/runs.csv').open()))
        counts = {}
        for r in runs:
            self.assertEqual(r['accepted'], 'True')
            for key in ('audio_problem_lines', 'script_errors', 'rec_clipped_samples'):
                self.assertEqual(r[key], '0', '%s %s' % (r['run'], key))
            counts[(r['scenario'], r['arm'])] = counts.get((r['scenario'], r['arm']), 0) + 1
        for sid in ab.PRIORITY:
            arms = {a for (s, a) in counts if s == sid}
            self.assertIn('after', arms, sid)
            self.assertTrue(arms & {'before', 'old'}, sid)
            for arm in arms:
                self.assertGreaterEqual(counts[(sid, arm)], 3, '%s %s' % (sid, arm))
        self.assertEqual(len(runs), 100)

    def test_every_run_kept_its_raw_data(self):
        for r in csv.DictReader((DOCS / 'benchmark/runs.csv').open()):
            folder = DOCS / 'benchmark/raw' / r['run']
            for name in ('run.json', 'engine.log.gz', 'samples.csv.gz'):
                self.assertTrue((folder / name).is_file(), '%s/%s' % (r['run'], name))

    def test_the_profile_sums_are_the_sums_of_its_modules(self):
        profile = json.loads((DOCS / 'benchmark/profile/profile.json').read_text())
        for arm, values in profile['mean'].items():
            modules = ['drive', 'plan', 'listener', 'engine', 'feedback', 'crash', 'ambience', 'crowd', 'weather', 'tyres', 'pit']
            self.assertAlmostEqual(sum(values[k] for k in modules), values['total_ms'], delta=0.002, msg=arm)
        self.assertGreater(profile['delta_ms']['total_ms'], 0.2)          # the cost the document names: about 0.3 ms a frame more audio work

    def test_a_difference_named_real_is_beyond_the_spread_and_three_percent(self):
        for r in self.rows:
            if 'beyond spread' in r['verdict']:
                self.assertGreater(abs(float(r['delta_pct'])), ab.REAL_PCT)
                lo_a, hi_a, lo_b, hi_b = float(r['after_min']), float(r['after_max']), float(r['before_min']), float(r['before_max'])
                self.assertTrue(lo_a > hi_b or hi_a < lo_b, 'ranges overlap: %s %s' % (r['scenario'], r['metric']))


if __name__ == '__main__':
    unittest.main()
