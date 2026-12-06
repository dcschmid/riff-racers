"""Sprint 3 / AP-22: the before/after comparison of tools/vfx_baseline.py, tested with runs whose answer is known.
  * the warning thresholds of the package: a rise of the median frame time above 5 % is flagged, a rise of the P99 above 10 % is flagged, exactly at the limit is not, a fall is never flagged;
  * "reproducible" means the ranges of the two arms do not overlap (every run of the slower arm is slower than every run of the faster one), nothing else;
  * a spike counts as reproducible only when the same race second holds one of the slowest frames in at least two thirds (and at least two) of the runs of an arm;
  * memory: +5 % of the resident set, or +5 MiB/min more growth in the window, is flagged; RSS minus PSS is the shared part; VRAM/GTT are never added to RSS;
  * runs that were not accepted (no GPU proof, a contaminated machine, the RTX 5070 used by the engine) never enter a comparison;
  * the per-race-second report finds the seconds in which the after arm is slower in every run and leaves the others out;
  * the effect-variant report puts every arm against `after` and against `before`;
  * the proof of the Radeon 890M needs the Vulkan device in the engine log, a hardware renderer, the amdgpu fdinfo of the engine process, the requested size and (when probed) an engine that the RTX 5070's process lists do not show;
  * source guards: the tool writes below the directory it is given, never game.project, and the benchmark module changed only by ADDING result fields."""
import argparse
import contextlib
import io
import json
import re
import statistics
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import vfx_baseline as vb  # noqa: E402


def run_file(arm, rep, median, p99, rss=450.0, pss=390.0, slope=0.0, accepted=True, worst=None, scenario='BL-P01', per_second=None, extra=None):
    data = {
        'accepted': accepted, 'scenario_id': scenario, 'scenario_title': 'scene', 'track': 'iron_chorus', 'width': 1280, 'height': 800, 'rep': rep, 'frames': 5000, 'seconds': 60.0,
        'fps': 1000.0 / median, 'median_ms': median, 'p95_ms': p99 * .8, 'p99_ms': p99, 'max_ms': p99 * 1.5, 'p999_ms': p99 * 1.2, 'over_20_ms': 100, 'over_25_ms': 30, 'over_33_ms': 5, 'label': '%s_%s_r%d' % (scenario, arm, rep),
        'worst': worst or [], 'race_elapsed_start': 32.0, 'race_elapsed_end': 92.0,
        'host': {'rss_kb_mean': rss * 1024, 'rss_kb_max': (rss + 5) * 1024, 'pss_kb_mean': pss * 1024, 'rss_slope_kb_per_min': slope * 1024, 'proc_cpu_pct': 101.0, 'other_cpu_pct': 3.0,
                 'gpu_engine_gfx_busy_pct': 33.0, 'drm_vram_kib_max': 180 * 1024, 'drm_gtt_kib_max': 255 * 1024, 'cpu_mhz_mean': 1400, 'cpu_temp_c_max': 60, 'gpu_temp_c_max': 58, 'gpu_power_w_mean': 25},
        'gpu_proof': {'vulkan': True, 'radeon_890m': True, 'hardware': True, 'amdgpu_fdinfo': True, 'size_ok': True, 'nvidia_not_used_by_engine': True},
        'selected_device_log': ['INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)'],
    }
    if per_second:
        data['per_second'] = per_second
    data.update(extra or {})
    return data


class Series:
    """A temporary `ab` directory with files named like the tool names them: <scenario>_<arm>_r<rep>.json."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        (self.root / 'ab').mkdir()

    def __del__(self):
        self.tmp.cleanup()

    def add(self, scenario, arm, rep, **kw):
        data = run_file(arm, rep, scenario=scenario.replace('VFX-', 'BL-P'), **kw)
        (self.root / 'ab' / ('%s_%s_r%d.json' % (scenario, arm, rep))).write_text(json.dumps(data))

    def compare(self):
        args = argparse.Namespace(out=str(self.root), csv=str(self.root / 'summary.csv'), json=str(self.root / 'summary.json'), runs_csv=str(self.root / 'runs.csv'))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vb.compare(args)
        return {row['scenario']: row for row in json.loads((self.root / 'summary.json').read_text())}, out.getvalue()


class ThresholdTest(unittest.TestCase):
    def build(self, **arms):
        s = Series()
        for scenario, (before, after) in arms.items():
            for rep, (m, p) in enumerate(before, 1):
                s.add(scenario, 'before', rep, median=m, p99=p)
            for rep, (m, p) in enumerate(after, 1):
                s.add(scenario, 'after', rep, median=m, p99=p)
        return s

    def test_median_over_five_percent_is_flagged_p99_over_ten_is_flagged(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0)] * 3, [(10.6, 20.5)] * 3),         # +6 % median, +2.5 % P99
                          'VFX-02': ([(10.0, 20.0)] * 3, [(10.2, 22.4)] * 3),         # +2 % median, +12 % P99
                          'VFX-03': ([(10.0, 20.0)] * 3, [(10.4, 21.8)] * 3)})        # +4 % and +9 %: neither
        rows, _ = s.compare()
        self.assertTrue(rows['VFX-01']['flag_median'] and not rows['VFX-01']['flag_p99'])
        self.assertTrue(rows['VFX-02']['flag_p99'] and not rows['VFX-02']['flag_median'])
        self.assertFalse(rows['VFX-03']['flag_median'] or rows['VFX-03']['flag_p99'])

    def test_exactly_at_the_limit_and_a_fall_are_not_flagged(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0)] * 3, [(10.5, 22.0)] * 3), 'VFX-02': ([(10.0, 20.0)] * 3, [(8.0, 15.0)] * 3)})
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['delta_median_pct'], 5.0)
        self.assertEqual(rows['VFX-01']['delta_p99_pct'], 10.0)
        self.assertFalse(rows['VFX-01']['flag_median'] or rows['VFX-01']['flag_p99'])
        self.assertFalse(rows['VFX-02']['flag_median'] or rows['VFX-02']['flag_p99'])
        self.assertLess(rows['VFX-02']['delta_median_pct'], 0)

    def test_the_comparison_uses_the_median_of_the_runs_not_the_mean_or_one_outlier(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0), (10.0, 20.0), (10.0, 20.0)], [(10.0, 20.0), (10.1, 20.0), (14.0, 20.0)])})      # one slow run in the after arm: the median stays at 10.1
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['median_ms_after'], 10.1)
        self.assertFalse(rows['VFX-01']['flag_median'])

    def test_reproducible_means_the_ranges_do_not_overlap(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0), (10.2, 20.0), (10.4, 20.0)], [(10.6, 20.0), (10.8, 20.0), (11.0, 20.0)]),       # every after run slower than every before run
                          'VFX-02': ([(10.0, 20.0), (10.2, 20.0), (10.8, 20.0)], [(10.6, 20.0), (10.8, 20.0), (11.0, 20.0)]),      # overlap
                          'VFX-03': ([(10.6, 20.0), (10.8, 20.0), (11.0, 20.0)], [(10.0, 20.0), (10.2, 20.0), (10.4, 20.0)])})     # after faster in every run
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['median_separated'], 'after slower')
        self.assertEqual(rows['VFX-02']['median_separated'], 'overlap')
        self.assertEqual(rows['VFX-03']['median_separated'], 'after faster')

    def test_a_warning_is_confirmed_only_when_four_fifths_of_the_pairs_agree(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0)] * 5, [(11.0, 22.0)] * 4 + [(9.0, 18.0)]),                       # +10 %, 4 of 5 pairs slower: confirmed
                          'VFX-02': ([(10.0, 20.0)] * 5, [(11.0, 22.0)] * 3 + [(9.0, 18.0)] * 2)})                  # +10 % in the median, 3 of 5 slower: a warning, not confirmed
        rows, text = s.compare()
        self.assertTrue(rows['VFX-01']['flag_median'] and rows['VFX-01']['confirmed_median'])
        self.assertTrue(rows['VFX-02']['flag_median'] and not rows['VFX-02']['confirmed_median'])
        self.assertEqual((rows['VFX-01']['after_slower_pairs'], rows['VFX-01']['pairs']), (4, 5))
        self.assertEqual((rows['VFX-02']['after_slower_pairs'], rows['VFX-02']['pairs']), (3, 5))
        line = [l for l in text.splitlines() if l.startswith('VFX-02')][0]
        self.assertRegex(line, r'overlap\s+overlap\s+W-', 'the table marks the warning W (not C)')
        self.assertRegex([l for l in text.splitlines() if l.startswith('VFX-01')][0], r'\s+C-', 'and the confirmed one C')
        # no warning, nothing to confirm
        t = self.build(**{'VFX-03': ([(10.0, 20.0)] * 5, [(10.2, 20.5)] * 5)})
        rows3, _ = t.compare()
        self.assertFalse(rows3['VFX-03']['flag_median'] or rows3['VFX-03']['confirmed_median'])

    def test_runs_that_were_not_accepted_never_enter(self):
        s = self.build(**{'VFX-01': ([(10.0, 20.0)] * 3, [(10.0, 20.0)] * 3)})
        s.add('VFX-01', 'after', 4, median=30.0, p99=60.0, accepted=False)
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['n_after'], 3)
        self.assertEqual(rows['VFX-01']['median_ms_after'], 10.0)

    def test_a_scenario_with_one_arm_is_reported_not_compared(self):
        s = Series()
        s.add('VFX-01', 'before', 1, median=10.0, p99=20.0)
        rows, text = s.compare()
        self.assertIn('one arm only', text)
        self.assertEqual(rows['VFX-01']['n_after'], 0)


class MemoryTest(unittest.TestCase):
    def test_memory_flags_and_the_shared_part(self):
        s = Series()
        for rep in (1, 2, 3):
            s.add('VFX-01', 'before', rep, median=10.0, p99=20.0, rss=450.0, pss=390.0, slope=1.0)
            s.add('VFX-01', 'after', rep, median=10.0, p99=20.0, rss=480.0, pss=410.0, slope=1.0)         # +30 MiB = +6.7 % of the resident set
            s.add('VFX-02', 'before', rep, median=10.0, p99=20.0, rss=450.0, pss=390.0, slope=1.0)
            s.add('VFX-02', 'after', rep, median=10.0, p99=20.0, rss=455.0, pss=395.0, slope=7.5)         # +1 % but 6.5 MiB/min more growth
            s.add('VFX-03', 'before', rep, median=10.0, p99=20.0, rss=450.0, pss=390.0, slope=1.0)
            s.add('VFX-03', 'after', rep, median=10.0, p99=20.0, rss=460.0, pss=400.0, slope=2.0)         # +2.2 %, +1 MiB/min: fine
        rows, _ = s.compare()
        self.assertTrue(rows['VFX-01']['flag_memory'])
        self.assertTrue(rows['VFX-02']['flag_memory'])
        self.assertFalse(rows['VFX-03']['flag_memory'])
        self.assertEqual(rows['VFX-01']['delta_rss_mib'], 30.0)
        self.assertEqual(rows['VFX-01']['delta_pss_mib'], 20.0)
        self.assertEqual(rows['VFX-01']['shared_mib_before'], 60.0)                    # RSS - PSS
        self.assertEqual(rows['VFX-01']['shared_mib_after'], 70.0)
        self.assertEqual(rows['VFX-01']['gtt_mib_after'], 255.0)                       # reported on its own, never added to the resident set


class SpikeTest(unittest.TestCase):
    def worst(self, seconds):
        return [{'ms': 40.0 - i, 'race_t': sec + .3} for i, sec in enumerate(seconds)]

    def test_a_spike_second_that_comes_back_is_reproducible_one_that_does_not_is_not(self):
        s = Series()
        for rep in (1, 2, 3):
            s.add('VFX-01', 'before', rep, median=10.0, p99=20.0, worst=self.worst([40 + rep, 55 + rep]))                  # different seconds in every run: noise
            s.add('VFX-01', 'after', rep, median=10.0, p99=20.0, worst=self.worst([61, 70 + rep]))                         # second 61 in every run
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['spike_seconds_before'], [])
        self.assertEqual(rows['VFX-01']['spike_seconds_after'], [61])

    def test_two_of_three_runs_are_enough_one_of_three_is_not(self):
        s = Series()
        for rep, seconds in enumerate(([61], [61], [75]), 1):
            s.add('VFX-01', 'after', rep, median=10.0, p99=20.0, worst=self.worst(seconds))
            s.add('VFX-01', 'before', rep, median=10.0, p99=20.0, worst=self.worst([80 + rep]))
        rows, _ = s.compare()
        self.assertEqual(rows['VFX-01']['spike_seconds_after'], [61])


class SecondsAndArmsTest(unittest.TestCase):
    def test_per_second_from_log_reads_the_parts_of_a_long_window_and_the_single_line_of_a_short_one(self):
        # S5-35, O-146: the engine log cuts a line at about 3.9 kB; a window of more than 100 seconds is printed in parts of 60 seconds
        short = 'x\nRENDER_BENCHMARK_SECONDS {"first":30,"median":[8.5,8.6],"max":[9.0,12.5]}\ny'
        self.assertEqual(vb.per_second_from_log(short), [{'t': 30, 'median': 8.5, 'max': 9.0}, {'t': 31, 'median': 8.6, 'max': 12.5}])
        cut = 'RENDER_BENCHMARK_SECONDS {"first":30,"median":[8.5,8.6,8.'          # the cut line does not parse and is not used
        self.assertEqual(vb.per_second_from_log(cut), [])
        long = cut + '\n' + '\n'.join('RENDER_BENCHMARK_SECONDS_PART {"first":%d,"median":[%s],"max":[%s]}' % (first, ','.join(['8.0'] * n), ','.join(['9.0'] * n))
                                      for first, n in ((30, 60), (90, 60), (150, 5)))
        rows = vb.per_second_from_log(long)
        self.assertEqual([r['t'] for r in rows], list(range(30, 155)))
        self.assertEqual(vb.per_second_from_log('nothing printed'), [])

    def test_per_second_report_finds_the_seconds_where_every_after_run_is_slower(self):
        s = Series()
        for rep in (1, 2, 3):
            before = [{'t': t, 'median': 9.0 + .05 * rep, 'max': 12.0} for t in range(30, 36)]
            # second 33: every after run is far slower; second 34: after runs [9.12, 9.2, 9.3] against before [9.05, 9.10, 9.15]: two of three are slower than the SLOWEST before run (not three: the one in
            # the middle of the before runs is not)
            after = [{'t': t, 'median': (11.0 if t == 33 else 9.0) + .05 * rep if t != 34 else (9.12, 9.2, 9.3)[rep - 1], 'max': 12.0} for t in range(30, 36)]
            s.add('VFX-01', 'before', rep, median=10.0, p99=20.0, per_second=before)
            s.add('VFX-01', 'after', rep, median=10.0, p99=20.0, per_second=after)
        args = argparse.Namespace(out=str(s.root), scenario='VFX-01', min_ms=0.8)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vb.seconds_report(args)
        rows = json.loads((s.root / 'seconds-VFX-01.json').read_text())
        by = {r['t']: r for r in rows}
        self.assertEqual(len(rows), 6)
        self.assertAlmostEqual(by[33]['delta_ms'], 2.0, places=3)
        self.assertEqual(by[33]['after_slower_runs'], 3)
        self.assertEqual(by[31]['delta_ms'], 0.0)
        self.assertEqual(by[34]['after_slower_runs'], 2, 'slower than the slowest before run: 9.2 and 9.3, not 9.12')
        printed = [line for line in out.getvalue().splitlines() if re.match(r'\s*\d+ ', line)]
        self.assertEqual(len(printed), 1, 'only the second above the limit is printed')

    def test_arms_report_puts_every_arm_against_after_and_before(self):
        s = Series()
        (s.root / 'arms').mkdir()
        for arm, median in (('before', 10.0), ('after', 11.0), ('no_arena', 10.45), ('no_fx', 11.0)):
            for rep in (1, 2, 3):
                data = run_file(arm, rep, median=median + .01 * rep, p99=20.0 + (2.0 if arm == 'after' else 0))
                (s.root / 'arms' / ('VFX-01_%s_r%d.json' % (arm, rep))).write_text(json.dumps(data))
        args = argparse.Namespace(out=str(s.root), scenario='VFX-01')
        with contextlib.redirect_stdout(io.StringIO()):
            vb.arms_report(args)
        rows = {r['arm']: r for r in json.loads((s.root / 'arms-VFX-01.json').read_text())}
        self.assertAlmostEqual(rows['after']['delta_vs_before_pct'], 10.0, delta=.2)
        self.assertAlmostEqual(rows['no_arena']['delta_vs_after_pct'], -5.0, delta=.2)          # switching the arena parts off gives back half of the cost
        self.assertAlmostEqual(rows['no_fx']['delta_vs_after_pct'], 0.0, delta=.2)
        self.assertEqual(rows['no_arena']['n'], 3)


class PoolTest(unittest.TestCase):
    """The pooled paired analysis over several series: pairs only inside one series and one repetition, the median of the relative differences, a bootstrap interval that is the same for the same data."""

    def series(self, spec):
        folders = []
        for name, runs in spec.items():
            s = Series()
            s.name = name
            for arm, rep, median in runs:
                s.add('VFX-01', arm, rep, median=median, p99=median * 2)
            folders.append(s)
        return folders

    def test_pairs_are_formed_inside_a_series_and_a_repetition(self):
        a, b = self.series({'one': [('before', 1, 10.0), ('after', 1, 11.0), ('before', 2, 20.0), ('after', 2, 20.0)], 'two': [('before', 1, 30.0), ('after', 1, 33.0)]})
        pairs = vb.pool_pairs([a.root, b.root], 'VFX-01', 'before', 'after')
        self.assertEqual(len(pairs), 3)
        self.assertEqual(sorted(round(p['pct'], 1) for p in pairs), [0.0, 10.0, 10.0])
        # a before run of one series is never paired with an after run of another
        c, d = self.series({'x': [('before', 1, 10.0)], 'y': [('after', 1, 99.0)]})
        self.assertEqual(vb.pool_pairs([c.root, d.root], 'VFX-01', 'before', 'after'), [])

    def test_the_interval_is_reproducible_and_holds_the_median(self):
        values = [4.0, 6.0, 7.0, 8.0, 8.5, 9.0, 11.0, 14.0]
        first = vb.bootstrap_median(values)
        again = vb.bootstrap_median(values)
        self.assertEqual(first, again)
        med, lo, hi = first
        self.assertEqual(med, statistics.median(values))
        self.assertLessEqual(lo, med)
        self.assertGreaterEqual(hi, med)
        self.assertGreaterEqual(lo, min(values))
        self.assertLessEqual(hi, max(values))
        import inspect
        self.assertEqual(inspect.signature(vb.bootstrap_median).parameters['seed'].default, 20261121, 'a fixed seed: the same data always give the same interval')
        self.assertEqual(inspect.signature(vb.bootstrap_median).parameters['alpha'].default, .05)
        self.assertLessEqual(lo, 7.0)               # the 95 % interval of these eight values reaches below 7 and above 10 (a 20 % interval would not)
        self.assertGreaterEqual(hi, 10.0)
        # more spread, wider interval
        wide = vb.bootstrap_median([-20.0, -5.0, 0.0, 8.0, 20.0, 35.0, 50.0, 60.0])
        self.assertGreater(wide[2] - wide[1], hi - lo)

    def test_pool_prints_the_median_the_interval_and_the_count_of_slower_pairs(self):
        spec = {'s%d' % i: [('before', 1, 10.0), ('after', 1, 11.0 + .1 * i), ('before', 2, 10.0), ('after', 2, 10.8)] for i in range(4)}
        folders = self.series(spec)
        args = argparse.Namespace(scenario='VFX-01', series=','.join(str(f.root) for f in folders), a='before', b='after', json=str(folders[0].root / 'pool.json'))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            vb.pool(args)
        data = json.loads((folders[0].root / 'pool.json').read_text())
        row = next(r for r in data if r['metric'] == 'median_ms')
        self.assertEqual(row['pairs'], 8)
        self.assertEqual(row['b_slower'], 8)
        self.assertTrue(row['lo_pct'] <= row['median_pct'] <= row['hi_pct'])
        self.assertIn('slower in 8 of 8', out.getvalue())


class ProofTest(unittest.TestCase):
    def data(self):
        return {'backend': 'vulkan', 'selected_device_log': ['INFO:GRAPHICS: Vulkan device selected: AMD Radeon 890M Graphics (RADV STRIX1)'], 'hardware': 'hardware',
                'host': {'gpu_engine_gfx_busy_pct': 31.0}, 'width': 1280, 'height': 800, 'requested_resolution': '1280x800'}

    def test_the_radeon_proof_needs_every_part(self):
        self.assertTrue(all(vb.gpu_proof(self.data()).values()))
        for key, value in (('backend', 'opengl'), ('hardware', 'software'), ('requested_resolution', '1280x720')):
            d = self.data()
            d[key] = value
            self.assertFalse(all(vb.gpu_proof(d).values()), key)
        d = self.data()
        d['selected_device_log'] = ['INFO:GRAPHICS: Vulkan device selected: NVIDIA GeForce RTX 5070 Laptop GPU']
        self.assertFalse(vb.gpu_proof(d)['radeon_890m'])
        d = self.data()
        d['host'] = {}
        self.assertFalse(vb.gpu_proof(d)['amdgpu_fdinfo'])

    def test_the_nvidia_probe_reads_the_card_and_the_engine_process(self):
        calls = []

        def fake_run(cmd, **kw):
            calls.append(cmd)
            result = argparse.Namespace(returncode=0, stderr='')
            if 'pmon' in cmd:
                result.stdout = '# gpu pid type sm mem\n    0   %d    G    0    0\n' % 4242
            elif '--query-compute-apps=pid' in cmd:
                result.stdout = '777\n'
            else:
                result.stdout = '12, 6784, P4, 13.6\n'
            return result
        saved = vb.run
        vb.run = fake_run
        try:
            probe = vb.nvidia_probe(4242)
            other = vb.nvidia_probe(9999)
        finally:
            vb.run = saved
        self.assertEqual(probe['nvidia_smi'], '12, 6784, P4, 13.6')
        self.assertTrue(probe['engine_in_pmon'], 'the engine appears in the card\'s process monitor: it would not be accepted')
        self.assertFalse(probe['engine_in_compute_list'])
        self.assertFalse(other['engine_in_pmon'] or other['engine_in_compute_list'], 'another process is not the engine')
        self.assertTrue(any('pmon' in c for c in calls))


class SafeProbeTest(unittest.TestCase):
    """AP-22 (2026-11-21): the NVIDIA driver wedged during a measurement series (kernel `NVRM` assertions, `nvidia-smi` and the engine stuck in os_acquire_rwlock_write, the machine had to be restarted). The probe that
    replaces `nvidia-smi` reads files only."""

    def test_the_safe_probe_never_runs_a_program(self):
        import ast
        import inspect
        import textwrap
        for function in (vb.nvidia_probe_safe, vb.nvidia_pci):
            tree = ast.parse(textwrap.dedent(inspect.getsource(function)))
            # the code of the function without its docstring: no call of a program, no `nvidia-smi` string
            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    name = ast.unparse(node.func)
                    self.assertNotIn(name, ('run', 'subprocess.run', 'subprocess.Popen', 'os.system', 'Popen', 'subprocess.check_output'), name)
                if isinstance(node, ast.Constant) and isinstance(node.value, str) and node is not tree.body[0].body[0].value:
                    self.assertNotIn('nvidia-smi', node.value)

    def test_the_probe_finds_open_nvidia_files_of_a_process(self):
        import os
        probe = vb.nvidia_probe_safe(os.getpid())                   # this process holds no /dev/nvidia* file
        self.assertEqual(probe['engine_holds_nvidia_files'], [])
        self.assertIn('nvidia_pci', probe)
        # a fake /proc entry: a symlink to /dev/nvidia0 is seen, anything else is not
        with tempfile.TemporaryDirectory() as tmp:
            fd = Path(tmp) / 'fd'
            fd.mkdir()
            (fd / '3').symlink_to('/dev/nvidia0')
            (fd / '4').symlink_to('/dev/dri/renderD128')
            real_path = vb.Path

            class FakePath(type(Path())):
                def __new__(cls, *a, **k):
                    text = str(a[0]) if a else ''
                    if text.startswith('/proc/') and text.endswith('/fd'):
                        return real_path(str(fd))
                    return real_path(*a, **k)
            vb.Path = FakePath
            try:
                probe = vb.nvidia_probe_safe(4242)
            finally:
                vb.Path = real_path
        self.assertEqual(probe['engine_holds_nvidia_files'], ['/dev/nvidia0'])

    def test_radeon_only_restricts_the_loader_and_decides_acceptance_by_open_files(self):
        source = (ROOT / 'tools' / 'vfx_baseline.py').read_text()
        self.assertIn("env['VK_DRIVER_FILES'] = env['VK_ICD_FILENAMES'] = RADEON_ICD", source)
        self.assertIn("proof['nvidia_not_used_by_engine'] = all(not p['engine_holds_nvidia_files'] for p in probes)", source)
        self.assertTrue((Path(vb.RADEON_ICD)).is_file() or not Path('/usr/share/vulkan/icd.d').exists(), 'the Radeon ICD file named by the tool exists')
        self.assertIn('radeon', vb.RADEON_ICD)


class SourceGuardTest(unittest.TestCase):
    def test_the_tool_never_writes_game_project_and_passes_no_override_of_it(self):
        source = (ROOT / 'tools' / 'vfx_baseline.py').read_text()
        for line in source.splitlines():
            if 'game.project' in line and re.search(r'write_text|write_bytes|open\(.*[\'"]w|shutil\.(copy|move)', line):
                self.fail('writes game.project: ' + line.strip())
        self.assertNotIn("'--config', 'display.", source.replace(' ', ''), 'no display override of game.project is passed by the A/B runner')

    def test_the_benchmark_module_only_gained_result_fields(self):
        import subprocess
        old = subprocess.run(['git', 'show', 'f4e953f:game/main/render_benchmark.lua'], capture_output=True, text=True, cwd=ROOT)
        if old.returncode:
            self.skipTest('the baseline commit is not available in this checkout')
        new = (ROOT / 'game' / 'main' / 'render_benchmark.lua').read_text()
        # every sample line, every field of the AP-03 result and the way the percentiles are taken is still there, character for character
        for needle in ("state.samples[#state.samples+1]=(now-state.last)*1000",
                       "median_ms=s[math.ceil(#s*.5)],p95_ms=s[math.ceil(#s*.95)],p99_ms=s[math.ceil(#s*.99)],max_ms=s[#s],",
                       "frames=#s,seconds=sum/1000,fps=#s*1000/sum,", "assert(#s>10,'Too few benchmark frames')"):
            self.assertIn(needle, old.stdout, needle)
            self.assertIn(needle, new, needle)
        for field in ('p999_ms', 'over_20_ms', 'over_25_ms', 'over_33_ms', 'worst', 'RENDER_BENCHMARK_SECONDS'):
            self.assertIn(field, new)
            self.assertNotIn(field, old.stdout)


if __name__ == '__main__':
    unittest.main()
