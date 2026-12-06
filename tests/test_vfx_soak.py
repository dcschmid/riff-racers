"""Sprint 3 / AP-23: the long-run and freeze tooling, tested with runs whose answer is known.
  * tools/vfx_freeze.py: two hash logs agree only when every second of every key (except the two keys the sprint owns: `cheer`, `bus`) agrees, the static digest agrees and the race ended the same way; a protected path
    is recognised, the three named exceptions are the only ones allowed; the engine A/B compares kart rows and bus events by race second and ignores the wall clock;
  * tools/vfx_soak_report.py: every rule (R1..R8, R8b) fails on a run built to break exactly that rule and passes on the good run;
  * tools/vfx_soak_run.py: problems of the engine log are classified (shader / factory / particle / script / graphics / other), harmless socket and gamepad lines are not problems;
  * source guards: the tools write below the directory they are given, never game.project; the soak line the engine prints (FX_BUS) is ADDED to the census, the census line itself is unchanged."""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import vfx_freeze as vf  # noqa: E402
import vfx_soak_report as sr  # noqa: E402
import vfx_soak_run as run  # noqa: E402


def hash_log(seconds=5, tweak=None, end='phase=racing elapsed=5.00 racers=12 laps=0 finished=0 pit_log=0', static='abc'):
    lines = ['FREEZE_STATIC track=iron_chorus scenario=dry vfx=false seed=731 digest=%s' % static]
    for t in range(seconds + 1):
        parts = dict(all='%016x' % (t * 7), karts='%016x' % (t * 3 + 1), race='%016x' % (t * 5 + 2), cheer='%016x' % t, bus='%016x' % 9)
        if tweak:
            tweak(t, parts)
        lines.append('FREEZE_T t=%d ' % t + ' '.join('%s=%s' % kv for kv in parts.items()))
    lines.append('FREEZE_END track=iron_chorus scenario=dry vfx=false ' + end + ' ticks=1 bus={}')
    return '\n'.join(lines) + '\n'


def read(text):
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / 'x.log'
        p.write_text(text)
        return vf.read_hash_log(p)


class FreezeCompare(unittest.TestCase):
    def test_identical_logs_agree(self):
        a = read(hash_log())
        self.assertTrue(vf.compare_logs(a, read(hash_log()))['ok'])

    def test_a_changed_key_is_found_with_its_second(self):
        def tweak(t, parts):
            if t >= 3:
                parts['karts'] = 'ffff'
        result = vf.compare_logs(read(hash_log()), read(hash_log(tweak=tweak)))
        self.assertFalse(result['ok'])
        self.assertEqual(result['differing_keys'], {'karts': 3})
        self.assertEqual(result['first_difference'], 3)

    def test_the_two_keys_of_the_sprint_are_not_a_difference(self):
        def tweak(t, parts):
            parts['cheer'] = 'beef%d' % t
            parts['bus'] = 'cafe'
            parts['all'] = 'x%d' % t
        self.assertTrue(vf.compare_logs(read(hash_log()), read(hash_log(tweak=tweak)))['ok'])

    def test_a_key_that_exists_in_one_log_only_is_a_difference(self):
        def tweak(t, parts):
            parts['claims'] = '1'
        self.assertEqual(sorted(vf.compare_logs(read(hash_log()), read(hash_log(tweak=tweak)))['differing_keys']), ['claims'])

    def test_a_missing_second_and_a_different_end_and_a_different_static_digest_all_fail(self):
        self.assertFalse(vf.compare_logs(read(hash_log(seconds=5)), read(hash_log(seconds=4)))['ok'])
        self.assertFalse(vf.compare_logs(read(hash_log()), read(hash_log(end='phase=racing elapsed=5.00 racers=12 laps=1 finished=0 pit_log=0')))['ok'])
        self.assertFalse(vf.compare_logs(read(hash_log()), read(hash_log(static='zzz')))['ok'])
        self.assertFalse(vf.compare_logs(read(hash_log()), read(hash_log().replace('bus={}', 'bus={land=3}')))['ok'], 'the emits of the bus events are part of what the race did')
        self.assertFalse(vf.compare_logs(read('no hash lines'), read('no hash lines'))['ok'])


class FreezeStatic(unittest.TestCase):
    def test_protected_areas_are_recognised(self):
        for path, area in (('game/core/kart/controller.lua', 'physics'), ('game/core/race/manager.lua', 'race flow'), ('game/core/ai/driver.lua', 'AI / rivalry'), ('game/core/pit/manager.lua', 'weather / tyres'),
                           ('game/core/weather/weather.lua', 'weather / tyres'), ('game/core/rewind/playback.lua', 'Riff Rewind'), ('game/core/audio/events.lua', 'audio / music'),
                           ('game.project', 'project settings'), ('game/ui/hud/present.lua', 'UI / HUD (Sprint 2)'), ('game/core/results/rewards.lua', 'race flow'),
                           ('game/content/foundation/difficulties.json', 'AI / rivalry'), ('game/content/foundation/pitstop.lua', 'weather / tyres'),
                           ('game/core/track/material.lua', 'physics'), ('game/core/track/pitlane.lua', 'physics'), ('game/core/track/routes.lua', 'physics')):
            self.assertEqual(vf.classify(path), area, path)
        for path in ('game/core/environment/fx.lua', 'game/core/feedback/hits.lua', 'game/render/fx.material', 'game/content/foundation/vfx.json', 'tools/vfx_baseline.py', 'docs/engineering/vfx-sprint-3/10-regression-tests.md'):
            self.assertIsNone(vf.classify(path), path)

    def test_only_three_named_exceptions_exist_and_each_one_gives_a_reason(self):
        self.assertEqual(sorted(vf.EXCEPTIONS), ['game/core/audio/presentation.lua', 'game/core/kart/body.script', 'game/core/track/material.lua'])
        self.assertTrue(all(len(reason) > 80 for reason in vf.EXCEPTIONS.values()))
        for path in vf.EXCEPTIONS:
            self.assertIsNotNone(vf.classify(path), 'an exception must lie in a protected area, else it is not one: ' + path)


def cap_run(speed=30.0, t_end=5.0, events=None, extra_column=None, wall=0):
    samples = {}
    for i in range(int(t_end * 10) + 1):
        t = round(i / 10.0, 1)
        row = [1, 1, 0, round(i * 3.1, 1), 0.5, speed, 0, 0, 0, 0, 10.0, 20.0, 0.0, 0.0, '', 0, 1.0]
        if extra_column is not None:
            row.append(extra_column)
        samples[t] = [row, [2, 2] + row[2:]]
    return samples, list(events or [(1.5, 'boost_pad', 3)])


class FreezeEngine(unittest.TestCase):
    def test_equal_runs_agree_and_extra_columns_of_the_newer_build_do_not_count(self):
        self.assertTrue(vf.compare_cap(cap_run(), cap_run(extra_column='new field'), 5)['ok'])

    def test_a_different_speed_is_found_and_measured(self):
        result = vf.compare_cap(cap_run(), cap_run(speed=30.5), 5)
        self.assertFalse(result['ok'])
        self.assertEqual(result['first_difference'], 0.0)
        self.assertEqual(result['max_abs_difference'], 0.5)

    def test_events_are_compared_in_order_and_only_up_to_the_horizon(self):
        self.assertFalse(vf.compare_cap(cap_run(), cap_run(events=[(1.5, 'jump', 3)]), 5)['ok'])
        self.assertTrue(vf.compare_cap(cap_run(), cap_run(events=[(1.5, 'boost_pad', 3), (99.0, 'land', 3)]), 5)['ok'])

    def test_the_engine_log_reader_takes_the_race_rows_and_not_the_wall_clock(self):
        row = [[1, 1, 0, 5.0, 0.5, 30.0]]
        log = 'DEBUG:SCRIPT: CAP %s\nCAP %s\nCAPEV %s\nnoise\n' % (json.dumps(dict(ph='racing', k=row, t=1.0, w=111.5, frame=3)), json.dumps(dict(ph='countdown', k=row, t=0.5, w=1)),
                                                                 json.dumps(dict(e='land', driver_id=4, t=1.234, w=9)))
        samples, events = vf.read_cap(log)
        self.assertEqual(samples, {1.0: row})
        self.assertEqual(events, [(1.23, 'land', 4)])


def snap(label, cycle, track, fx=10, go=2000, models=300, factory=140, listeners=12, mem=1000000, pss=900000, lua=5000, scene=None, phase='racing', pits=0, census=True):
    return dict(label=label, cycle=cycle, track=track, wall=1.0, alive=True, new_problems=[], mem=dict(rss=pss + 1000, pss=pss), scene=scene or dict(goc=2100, modelc=300, factoryc=140, particlefxc=90, collisionobjectc=1100),
                census=None if not census else dict(phase=phase, elapsed=3.0, rmtp_ParticleFx=fx, rmtp_GOInstances=go, rmtp_Model=models, rmtp_Factory=factory, rmtp_Memory=mem, lua_kb=lua, listeners=listeners, pits=pits,
                            by_event=dict(land=2, jump=2, drift_start=1)))


def good_run():
    menu = dict(goc=300, modelc=10, factoryc=2, particlefxc=0, collisionobjectc=0)
    snaps = [snap('start (track select)', 0, None, census=False, pss=800000, scene=dict(menu, goc=299))]
    for cycle, track in enumerate(['iron_chorus', 'cathedral_of_ash'] * 3, 1):
        first = cycle <= 2
        pss = 900000 + (200000 if first else 0)         # the first visit of a track pays for loading it, later visits are equal
        snaps += [snap('racing +0', cycle, track, pss=pss), snap('paused 1', cycle, track, fx=11), snap('restart 1 racing +3', cycle, track, fx=12),
                  snap('menu after cycle', cycle, track, census=False, scene=dict(menu), pss=pss, mem=1000000)]
    return dict(plan='standard', driver=None, errors=[], alive_at_end=True, exit_code=None, wall_seconds=100, log_problems=[], snapshots=snaps)


def verdicts(run_data):
    return {(f['rule'], f['severity']) for f in sr.analyse(run_data)['findings']}


class FreezeEngineJudgement(unittest.TestCase):
    """The engine steps with the real frame time, so two runs of ONE build are equal only for the first seconds and then drift (measured in this package: equal to 14.7 s, P95 of the track distance 2.1).
    The old and the new build are judged against that control, not against zero."""

    def drifting(self, shift, from_t=12.0, t_end=30.0):
        samples = {}
        for i in range(int(t_end * 10) + 1):
            t = round(i / 10.0, 1)
            row = [1, 1, 0, round(i * 3.1 + (shift if t >= from_t else 0), 1), 0.5, 30.0, 0, 0, 0, 0, 10.0, 20.0, 0.0, 0.0, '', 0, 1.0]
            samples[t] = [row]
        return samples, [(1.5, 'boost_pad', 3)]

    def test_equal_in_the_strict_window_and_a_small_drift_after_it_passes(self):
        aa = vf.compare_cap(self.drifting(0), self.drifting(1.5), 30)
        ab = vf.compare_cap(self.drifting(0), self.drifting(2.0), 30)
        self.assertTrue(aa['strict_equal'])
        self.assertEqual(aa['drift_p95'], 1.5)
        verdict = vf.judge_cap(ab, aa)
        self.assertTrue(verdict['ok'], verdict)
        self.assertEqual(verdict['allowed'], 3.0)

    def test_a_drift_beyond_twice_the_control_fails(self):
        aa = vf.compare_cap(self.drifting(0), self.drifting(1.5), 30)
        ab = vf.compare_cap(self.drifting(0), self.drifting(3.5), 30)
        self.assertFalse(vf.judge_cap(ab, aa)['ok'])

    def test_the_floor_is_one_unit_when_the_control_is_perfect(self):
        aa = vf.compare_cap(self.drifting(0), self.drifting(0), 30)
        self.assertTrue(vf.judge_cap(vf.compare_cap(self.drifting(0), self.drifting(0.9), 30), aa)['ok'])
        self.assertFalse(vf.judge_cap(vf.compare_cap(self.drifting(0), self.drifting(1.2), 30), aa)['ok'])

    def test_a_difference_inside_the_strict_window_fails_even_when_small(self):
        aa = vf.compare_cap(self.drifting(0), self.drifting(0), 30)
        ab = vf.compare_cap(self.drifting(0), self.drifting(0.1, from_t=2.0), 30)
        self.assertFalse(ab['strict_equal'])
        self.assertFalse(vf.judge_cap(ab, aa)['ok'])

    def test_different_events_fail_whatever_the_drift(self):
        other = self.drifting(0)
        other = (other[0], [(1.5, 'jump', 3)])
        aa = vf.compare_cap(self.drifting(0), self.drifting(0), 30)
        self.assertFalse(vf.judge_cap(vf.compare_cap(self.drifting(0), other, 30), aa)['ok'])

    def test_events_may_come_a_frame_apart_but_not_seconds_and_not_for_another_driver(self):
        base = self.drifting(0)
        aa = vf.compare_cap(base, base, 30)
        near = vf.compare_cap(base, (base[0], [(1.51, 'boost_pad', 3)]), 30)
        self.assertTrue(near['events_equal'])
        self.assertEqual(near['event_shift'], 0.01)
        self.assertTrue(vf.judge_cap(near, aa)['ok'])
        late = vf.compare_cap(base, (base[0], [(3.5, 'boost_pad', 3)]), 30)
        self.assertEqual(late['event_shift'], 2.0)
        self.assertFalse(vf.judge_cap(late, aa)['ok'])
        other_driver = vf.compare_cap(base, (base[0], [(1.5, 'boost_pad', 4)]), 30)
        self.assertFalse(other_driver['events_equal'])
        self.assertFalse(vf.judge_cap(other_driver, aa)['ok'])
        extra = vf.compare_cap(base, (base[0], [(1.5, 'boost_pad', 3), (2.0, 'boost_pad', 3)]), 30)
        self.assertFalse(vf.judge_cap(extra, aa)['ok'])

    def test_the_allowed_shift_follows_the_control_run(self):
        base = self.drifting(0)
        slow = vf.compare_cap(base, (base[0], [(1.9, 'boost_pad', 3)]), 30)           # the control run itself shifts events by 0.4 s
        ab = vf.compare_cap(base, (base[0], [(2.2, 'boost_pad', 3)]), 30)             # 0.7 s: above the 0.5 floor, below 2 x 0.4 = 0.8
        verdict = vf.judge_cap(ab, slow)
        self.assertEqual(verdict['shift_allowed'], 0.8)
        self.assertTrue(verdict['ok'])
        self.assertFalse(vf.judge_cap(vf.compare_cap(base, (base[0], [(2.4, 'boost_pad', 3)]), 30), slow)['ok'])

    def test_with_two_controls_the_worse_one_sets_the_limit(self):
        base = self.drifting(0)
        small = vf.compare_cap(base, self.drifting(0.8), 30)       # a lucky control pair
        large = vf.compare_cap(base, self.drifting(2.1), 30)       # another pair of the SAME build
        ab = vf.compare_cap(base, self.drifting(3.9), 30)
        self.assertFalse(vf.judge_cap(ab, small)['ok'])
        verdict = vf.judge_cap(ab, [small, large])
        self.assertTrue(verdict['ok'], verdict)
        self.assertEqual((verdict['allowed'], verdict['controls']), (4.2, 2))
        self.assertFalse(vf.judge_cap(vf.compare_cap(base, self.drifting(4.4), 30), [small, large])['ok'])

    def test_the_drift_is_measured_after_the_strict_window_only(self):
        early = vf.compare_cap(self.drifting(0), self.drifting(50.0, from_t=1.0, t_end=30.0), 30)
        # (a shift from second 1 on is a shift after the window too; the point is the window itself: a run that differs ONLY inside it has no drift to report)
        only_early = vf.compare_cap(({t: r for t, r in self.drifting(0)[0].items() if t <= 2.5}, []), ({t: [[*r[0][:3], r[0][3] + 7.0, *r[0][4:]]] for t, r in self.drifting(0)[0].items() if t <= 2.5}, []), 30)
        self.assertIsNone(only_early['drift_p95'])
        self.assertFalse(only_early['strict_equal'])
        self.assertGreater(early['drift_p95'], 40)


class SoakRules(unittest.TestCase):
    def test_the_good_run_has_no_failure_and_no_warning(self):
        result = sr.analyse(good_run())
        self.assertEqual(sr.verdict(result['findings']), 'PASS', [f for f in result['findings'] if f['severity'] in ('FAIL', 'WARN')])
        rules = {f['rule'] for f in result['findings']}
        self.assertTrue({'R1', 'R2', 'R3', 'R4', 'R5', 'R6', 'R7', 'R8', 'R9'} <= rules, 'every rule must have looked at something: ' + str(rules))

    def test_r1_a_stopped_driver_or_a_dead_engine_fails(self):
        data = good_run();data['errors'] = ['TimeoutError']
        self.assertIn(('R1', 'FAIL'), verdicts(data))
        data = good_run();data['alive_at_end'] = False;data['exit_code'] = 139
        self.assertIn(('R1', 'FAIL'), verdicts(data))

    def test_r2_hard_kinds_fail_and_other_lines_warn(self):
        data = good_run();data['log_problems'] = [dict(kind='shader', line='WARNING: shader x')]
        self.assertIn(('R2', 'FAIL'), verdicts(data))
        data = good_run();data['log_problems'] = [dict(kind='other', line='WARNING: something')]
        found = verdicts(data)
        self.assertIn(('R2', 'WARN'), found)
        self.assertNotIn(('R2', 'FAIL'), found)

    def test_r3_stacked_listeners_fail(self):
        data = good_run()
        last = [s for s in data['snapshots'] if s['label'] == 'racing +0'][-1]
        last['census']['listeners'] = 24
        last['census']['by_event'] = dict(land=4, jump=4, drift_start=2)
        self.assertIn(('R3', 'FAIL'), verdicts(data))

    def test_r4_an_effect_or_object_that_lives_on_in_a_menu_fails(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'menu after cycle'][-1]['scene']['particlefxc'] = 3
        self.assertIn(('R4', 'FAIL'), verdicts(data))
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'menu after cycle'][1]['scene']['goc'] = 301
        self.assertIn(('R4', 'FAIL'), verdicts(data))
        # the menu before the first race has one object less (the showcase loads on the way back): that is information, not growth
        found = [f for f in sr.analyse(good_run())['findings'] if f['rule'] == 'R4']
        self.assertEqual({f['severity'] for f in found}, {'PASS', 'INFO'})

    def test_r5_a_different_scene_at_the_same_start_fails(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'racing +0' and s['track'] == 'iron_chorus'][-1]['scene']['particlefxc'] = 95
        self.assertIn(('R5', 'FAIL'), verdicts(data))
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'racing +0' and s['track'] == 'iron_chorus'][-1]['census']['rmtp_GOInstances'] = 2100
        self.assertIn(('R5', 'FAIL'), verdicts(data))
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'racing +0' and s['track'] == 'iron_chorus'][-1]['census']['rmtp_Factory'] = 141
        self.assertIn(('R5', 'FAIL'), verdicts(data))
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'racing +0' and s['track'] == 'iron_chorus'][-1]['census']['rmtp_Model'] = 330
        self.assertIn(('R5', 'FAIL'), verdicts(data))

    def r6(self, data, track='iron_chorus', name='process PSS (menu)'):
        return [f for f in sr.analyse(data)['findings'] if f['rule'] == 'R6' and f['text'].startswith(track + ' ' + name)]

    def test_r6_the_first_visit_pays_for_loading_and_is_only_information(self):
        found = self.r6(good_run())
        self.assertEqual([f['severity'] for f in found], ['INFO', 'PASS'])      # visit 1 -> 2 (the load, INFO), visit 2 -> 3 (equal, PASS)
        self.assertIn('first load included', found[0]['text'])

    def test_r6_growth_from_the_second_to_the_third_visit_has_two_limits(self):
        for factor, expected in ((1.03, 'PASS'), (1.07, 'WARN'), (1.15, 'FAIL')):
            data = good_run()
            last = [s for s in data['snapshots'] if s['label'] == 'menu after cycle' and s['track'] == 'iron_chorus'][-1]
            last['mem']['pss'] = int(700000 * factor)
            for s in data['snapshots']:
                if s['label'] == 'menu after cycle' and s['track'] == 'iron_chorus' and s is not last:
                    s['mem']['pss'] = 700000
            self.assertEqual(self.r6(data)[-1]['severity'], expected, (factor, self.r6(data)))

    def test_r6_a_rise_from_the_first_to_the_second_visit_alone_never_fails(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'menu after cycle' and s['track'] == 'iron_chorus'][1]['mem']['pss'] = 5000000
        self.assertNotIn(('R6', 'FAIL'), {(f['rule'], f['severity']) for f in sr.analyse(data)['findings'] if f['text'].startswith('iron_chorus process PSS (menu): visit 1')})

    def test_r6_the_lua_heap_is_shown_pair_by_pair_but_never_judged_there(self):
        data = good_run()
        for s in data['snapshots']:
            if s.get('cycle') == 5 and s.get('census'):
                s['census']['lua_kb'] = 90000                    # +1700 % against the visit before
        found = self.r6(data, name='Lua heap')
        self.assertEqual({f['severity'] for f in found}, {'INFO'})
        self.assertIn('garbage collected', found[-1]['text'])

    def test_r6_the_engine_counter_and_the_gpu_memory_are_judged_too(self):
        data = good_run()
        [s for s in data['snapshots'] if s.get('cycle') == 5 and s['label'] == 'racing +0'][0]['census']['rmtp_Memory'] = 1200000
        self.assertEqual(self.r6(data, name='engine memory counter')[-1]['severity'], 'FAIL')
        data = good_run()
        for s in data['snapshots']:
            if s['label'] == 'menu after cycle':
                s['mem']['vram'] = 130000
                s['mem']['gtt'] = 16000
        self.assertEqual(self.r6(data, name='GPU memory')[-1]['severity'], 'PASS')
        [s for s in data['snapshots'] if s.get('cycle') == 5 and s['label'] == 'menu after cycle'][0]['mem']['vram'] = 400000
        self.assertEqual(self.r6(data, name='GPU memory')[-1]['severity'], 'FAIL')

    def test_r6_with_fewer_than_three_visits_nothing_can_be_judged(self):
        data = good_run()
        data['snapshots'] = [s for s in data['snapshots'] if s.get('cycle') in (None, 0, 1, 2, 3, 4)]
        found = {f['severity'] for f in sr.analyse(data)['findings'] if f['rule'] == 'R6'}
        self.assertEqual(found, {'INFO'})

    def test_r6_the_pss_at_the_race_start_is_judged_like_the_one_in_the_menu(self):
        data = good_run()
        [s for s in data['snapshots'] if s.get('cycle') == 5 and s['label'] == 'racing +0'][0]['mem']['pss'] = 1000000
        found = self.r6(data, name='process PSS (race start)')
        self.assertEqual([f['severity'] for f in found], ['INFO', 'FAIL'])

    def r10(self, data):
        return [f for f in sr.analyse(data)['findings'] if f['rule'] == 'R10']

    def same_track_run(self, series):
        snaps = [snap('start (track select)', 0, None, census=False, scene=dict(goc=299, modelc=10, factoryc=2, particlefxc=0, collisionobjectc=0))]
        for cycle, pss in enumerate(series, 1):
            snaps += [snap('racing +0', cycle, 'cathedral_of_ash', pss=int(pss * 1024)), snap('menu after cycle', cycle, 'cathedral_of_ash', census=False, scene=dict(goc=300, modelc=10, factoryc=2, particlefxc=0, collisionobjectc=0))]
        return dict(plan='same', driver=None, errors=[], alive_at_end=True, exit_code=None, wall_seconds=1, log_problems=[], snapshots=snaps)

    def test_r10_a_flat_series_passes_whatever_the_first_visit_cost(self):
        found = self.r10(self.same_track_run([300, 480, 481, 479, 480, 481, 480, 480]))
        self.assertEqual([f['severity'] for f in found], ['PASS', 'PASS'])          # the process memory and the Lua heap

    def test_r10_a_steady_climb_has_two_limits(self):
        for per_visit, expected in ((0.5, "PASS"), (2.4, "PASS"), (4.0, "WARN"), (7.0, "FAIL")):
            series = [300] + [480 + per_visit * i for i in range(9)]
            self.assertEqual(self.r10(self.same_track_run(series))[0]['severity'], expected, per_visit)

    def test_r10_the_lua_heap_is_judged_by_its_trend_and_has_twice_the_limit(self):
        def run_with(per_visit):
            data = self.same_track_run([300] + [480] * 9)
            for i, s in enumerate([s for s in data['snapshots'] if s['label'] == 'racing +0'], 1):
                s['census']['lua_kb'] = 16000 + per_visit * i
            return [f for f in sr.analyse(data)['findings'] if f['rule'] == 'R10' and 'Lua heap' in f['text']]
        self.assertEqual(run_with(0)[0]['severity'], 'PASS')
        self.assertEqual(run_with(150)[0]['severity'], 'PASS')            # +7 % over eight visits: above the plain limit of 5 %, inside twice of it (10 %)
        self.assertEqual(run_with(300)[0]['severity'], 'WARN')            # +13.5 %
        self.assertEqual(run_with(600)[0]['severity'], 'FAIL')            # +24.5 %, above twice the FAIL limit (20 %)
        self.assertEqual(sr.slope([0, 1, 2, 3], [1, 1, 1, 1]), 0.0)

    def test_r10_a_noisy_series_without_a_trend_passes(self):
        data = self.same_track_run([300] + [480] * 9)
        for s, v in zip([s for s in data['snapshots'] if s['label'] == 'racing +0'], [13, 17, 16, 16, 17, 14, 15, 22, 16, 16]):
            s['census']['lua_kb'] = v * 1024
        self.assertEqual([f['severity'] for f in sr.analyse(data)['findings'] if f['rule'] == 'R10' and 'Lua heap' in f['text']], ['PASS'])

    def test_r10_needs_five_visits_of_one_track(self):
        self.assertEqual(self.r10(self.same_track_run([300, 480, 481, 482])), [])

    def test_r7_a_restart_that_does_not_start_like_the_first_start_fails(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'].startswith('restart')][-1]['census']['rmtp_ParticleFx'] = 40
        self.assertIn(('R7', 'FAIL'), verdicts(data))

    def test_r8_effects_that_grow_during_a_pause_fail(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'paused 1'][-1]['census']['rmtp_ParticleFx'] = 40
        self.assertIn(('R8', 'FAIL'), verdicts(data))

    def test_r9_effects_over_the_budget_or_a_changing_scene_inside_one_race_fail(self):
        data = good_run()
        [s for s in data['snapshots'] if s['label'] == 'racing +0'][0]['census']['rmtp_ParticleFx'] = 65
        self.assertIn(('R9', 'FAIL'), verdicts(data))
        data = good_run()
        for i, label in enumerate(['racing +0', 'racing +20 s', 'racing check 1', 'racing check 2']):
            data['snapshots'].append(snap(label, 9, 'iron_chorus', go=2000 + (i == 3) * 90))
        self.assertIn(('R9', 'FAIL'), verdicts(data))
        data = good_run()
        for label in ['racing +0', 'racing +20 s', 'racing check 1', 'racing check 2']:
            data['snapshots'].append(snap(label, 9, 'iron_chorus'))
        self.assertIn(('R9', 'PASS'), verdicts(data))

    def test_the_slope_of_a_line_is_exact(self):
        self.assertAlmostEqual(sr.slope([1, 2, 3, 4], [10, 12, 14, 16]), 2.0)
        self.assertIsNone(sr.slope([1, 2], [1, 2]))


def census_text(rows):
    """an engine log as the census writes it: rows of (elapsed, paused, effects) -> the FX_CENSUS line and, after it, the profiler line with the engine's effect count."""
    lines = []
    for i, (elapsed, paused, fx) in enumerate(rows, 1):
        lines += ['DEBUG:SCRIPT: FX_CENSUS %d wall=1795325893.30 phase=racing elapsed=%.2f paused=%s' % (i, elapsed, 'true' if paused else 'false'), 'INFO:PROFILER:         \'rmtp_Camera\': 1',
                  'INFO:PROFILER:         \'rmtp_ParticleFx\': %d' % fx]
    return '\n'.join(lines)


class SoakPauseSamples(unittest.TestCase):
    """R8b: inside one pause (same race second) the effects of two census samples never grow. R8 compares a sample from BEFORE the pause with one from inside it and found a false failure in the driver session of
    Rhythm Kaur (5 before, 14 in the pause, 14 five seconds later: the kart had driven on for 0.73 s into a section of fire jets); R8b looks only inside the pause."""

    def test_the_session_that_failed_r8_passes_r8b(self):
        text = census_text([(32.17, False, 2), (37.17, False, 5), (37.90, True, 14), (37.90, True, 14), (42.32, False, 14)])
        found = sr.pause_findings(text)
        self.assertEqual([(f['rule'], f['severity']) for f in found], [('R8b', 'PASS')])
        self.assertEqual(sr.pause_series(text), [[14, 14]])

    def test_effects_that_grow_inside_one_pause_fail(self):
        found = sr.pause_findings(census_text([(37.17, False, 5), (37.90, True, 14), (37.90, True, 20), (42.32, False, 14)]))
        self.assertEqual([(f['rule'], f['severity']) for f in found], [('R8b', 'FAIL')])

    def test_effects_that_shrink_inside_a_pause_are_not_a_growth(self):
        self.assertEqual(sr.pause_findings(census_text([(37.90, True, 14), (37.90, True, 9)]))[0]['severity'], 'PASS')

    def test_two_pauses_are_two_series_and_one_sample_alone_proves_nothing(self):
        text = census_text([(32.0, True, 2), (32.0, True, 2), (40.0, False, 6), (47.9, True, 12), (60.0, True, 30)])
        self.assertEqual(sr.pause_series(text), [[2, 2], [12], [30]])
        self.assertEqual(sr.pause_findings(census_text([(32.0, True, 2)]))[0]['severity'], 'INFO')
        self.assertEqual(sr.pause_findings('')[0]['severity'], 'INFO')

    def test_a_census_takes_the_first_effect_count_after_its_own_line_and_a_later_dump_does_not_overwrite_it(self):
        text = census_text([(37.9, True, 14), (37.9, True, 14)]).replace("'rmtp_ParticleFx': 14\nDEBUG", "'rmtp_ParticleFx': 14\nINFO:PROFILER:         'rmtp_ParticleFx': 99\nDEBUG", 1)
        self.assertIn('99', text)
        self.assertEqual(sr.pause_series(text), [[14, 14]])

    def test_a_sample_after_the_pause_or_in_another_pause_does_not_count_as_inside(self):
        # same effect count 5 -> 20 between two DIFFERENT pauses (race seconds 32 and 47: the race went on) is not a growth inside a pause
        text = census_text([(32.0, True, 5), (40.0, False, 8), (47.0, True, 20)])
        self.assertEqual(sr.pause_findings(text)[0]['severity'], 'INFO')

    def test_the_report_reads_the_engine_log_of_the_run_directory_and_fails_the_run_on_a_growth(self):
        import argparse
        import contextlib
        import io
        for rows, code in (([(37.9, True, 14), (37.9, True, 14)], 0), ([(37.9, True, 14), (37.9, True, 21)], 1)):
            with tempfile.TemporaryDirectory() as tmp:
                (Path(tmp) / 'soak-run.json').write_text(json.dumps(good_run()))
                (Path(tmp) / 'engine.log').write_text(census_text(rows))
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    status = sr.report(argparse.Namespace(runs=[tmp], md=None, json=None))
                self.assertEqual(status, code, out.getvalue())
                self.assertIn('R8b', out.getvalue())

    def test_a_run_without_an_engine_log_says_not_measured_and_does_not_fail(self):
        import argparse
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / 'soak-run.json').write_text(json.dumps(good_run()))
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(sr.report(argparse.Namespace(runs=[tmp], md=None, json=None)), 0)
            self.assertIn('NOT MEASURED', out.getvalue())


class SoakFirstView(unittest.TestCase):
    """The soak driver gets to the track view of the track stage without losing its first key (a Return pressed before the first view was taken as `back`: the baseline repeat run of 2026-11-22 ended 43 s in)."""

    class Fake:
        def __init__(self, log, results):
            self.log, self.results, self.taps, self.waits = log, list(results), [], []

        def text(self, since=0):
            return self.log

        def tap(self, name, settle=.35):
            self.taps.append(name)

        def wait(self, pattern, since=0, limit=60, what=None):
            self.waits.append(pattern)
            if pattern.endswith('track') and self.results:
                outcome = self.results.pop(0)
                if outcome == 'timeout':
                    raise TimeoutError('timeout waiting for ' + pattern)

    def go(self, log, results=()):
        import unittest.mock
        fake = self.Fake(log, results)
        with unittest.mock.patch.object(run.time, 'sleep') as slept:
            try:
                run.Soak.to_track_view(fake, 0)
                error = None
            except Exception as exc:  # noqa: BLE001
                error = exc
        return fake, slept, error

    def test_a_track_view_that_is_already_up_needs_no_key(self):
        fake, slept, error = self.go('SHELL_VIEW TRACK_SELECT world\nSHELL_VIEW TRACK_SELECT track\n')
        self.assertIsNone(error)
        self.assertEqual((fake.taps, fake.waits), ([], []))

    def test_without_any_view_it_waits_for_the_first_view_and_lets_it_settle_before_the_first_key(self):
        fake, slept, error = self.go('SHELL_STATE TRACK_SELECT\n')
        self.assertIsNone(error)
        self.assertEqual(fake.waits[0], r'SHELL_VIEW TRACK_SELECT')
        self.assertEqual(fake.taps, ['Return'])
        slept.assert_any_call(2.0)

    def test_a_lost_first_key_is_pressed_again(self):
        fake, slept, error = self.go('SHELL_VIEW TRACK_SELECT world\n', ['timeout', 'ok'])
        self.assertIsNone(error)
        self.assertEqual(fake.taps, ['Return', 'Return'])

    def test_a_shell_that_went_to_the_main_menu_is_named_and_not_pressed_into_again(self):
        fake, slept, error = self.go('SHELL_VIEW TRACK_SELECT world\nSHELL_STATE MAIN_MENU\n', ['timeout', 'ok'])
        self.assertIsInstance(error, RuntimeError)
        self.assertIn('main menu', str(error))
        self.assertEqual(fake.taps, ['Return'])

    def test_the_route_to_a_race_goes_through_the_track_view_first(self):
        import unittest.mock
        calls = []

        class Route:
            def mark(self):
                return 7

            def text(self, since=0):
                return ''

            def to_track_view(self, s):
                calls.append(('to_track_view', s))

            def select_track(self, track):
                calls.append(('select_track', track))

            def tap(self, name, settle=.35):
                calls.append(('tap', name))

            def wait(self, pattern, since=0, limit=60, what=None):
                calls.append(('wait', pattern))

        with unittest.mock.patch.object(run.time, 'sleep'):
            self.assertEqual(run.Soak.route(Route(), 'iron_chorus'), 7)
        self.assertEqual(calls[0], ('to_track_view', 7))
        self.assertEqual(calls[1], ('select_track', 'iron_chorus'))
        self.assertEqual(calls[-1], ('wait', r'RACE_INTRO phase=fly'))

    def test_three_presses_without_a_view_end_in_a_timeout(self):
        fake, slept, error = self.go('SHELL_VIEW TRACK_SELECT world\n', ['timeout', 'timeout', 'timeout', 'ok'])
        self.assertIsInstance(error, TimeoutError)
        self.assertEqual(fake.taps, ['Return'] * 3)


class SoakProblems(unittest.TestCase):
    def test_kinds(self):
        for line, kind in (('WARNING:GRAPHICS: shader compile', 'shader'), ('ERROR:GAMESYS: Factory max_count reached', 'factory'), ('WARNING:PARTICLE: Out of particles', 'particle'),
                           ('ERROR:SCRIPT: x.lua:3: attempt to index nil', 'script'), ('WARNING: Vulkan swapchain', 'graphics'), ('WARNING: something odd', 'other')):
            self.assertEqual(run.classify_problem(line), kind, line)

    def test_only_error_and_warning_lines_count_and_the_known_noise_does_not(self):
        text = 'INFO: fine\nWARNING:SOCKET: Unknown result code 19\nWARNING: gamepad x\nDEBUG:SCRIPT: ERROR in text\nERROR:RESOURCE: broken\nWARNING: odd\n'
        self.assertEqual([p['line'] for p in run.log_problems(text)], ['ERROR:RESOURCE: broken', 'WARNING: odd'])


class FreezeHashScript(unittest.TestCase):
    """The hash script itself, run for a few race seconds on the real race runtime: deterministic, sensitive, and the whole presentation stack on top does not change the race."""

    @classmethod
    def lua(cls, *args):
        import subprocess
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / 'run.log'
            with out.open('w') as handle:
                code = subprocess.run([sys.executable, 'tools/validation/run_lua.py', 'tools/vfx_freeze_hash.lua', *args], cwd=ROOT, stdout=handle, stderr=subprocess.STDOUT).returncode
            return code, vf.read_hash_log(out), out.read_text()

    def test_a_race_gives_the_same_digests_twice_a_different_seed_gives_other_ones_and_the_effects_leave_the_race_alone(self):
        code, a, text = self.lua('iron_chorus', 'dry', '3', 'vfx=0')
        self.assertEqual(code, 0, text[-400:])
        self.assertGreaterEqual(len(a['rows']), 3)
        self.assertIsNotNone(a['end'])
        code, b, _ = self.lua('iron_chorus', 'dry', '3', 'vfx=0')
        self.assertEqual(vf.compare_logs(a, b, {'all'})['ok'], True)
        code, other, _ = self.lua('iron_chorus', 'dry', '3', 'vfx=0', '999')
        self.assertFalse(vf.compare_logs(a, other, {'all'})['ok'], 'another seed must change the digests, else the hash sees nothing')
        code, effects, text = self.lua('iron_chorus', 'dry', '3', 'vfx=1')
        self.assertEqual(code, 0, text[-400:])
        result = vf.compare_logs(a, effects)
        self.assertTrue(result['ok'], result)
        # the stack adds its listeners and its swell, and nothing else: with them counted, the two runs differ
        self.assertFalse(vf.compare_logs(a, effects, {'all'})['ok'])


class SoakPicture(unittest.TestCase):
    """The checked screenshot of the soak driver: the display sometimes hands back an old buffer; a picture of a later visit that is far from the first picture of its track is taken again."""

    def setUp(self):
        import shutil
        if not shutil.which('convert') or not shutil.which('compare'):
            self.skipTest('ImageMagick is not installed')
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.shots = []
        self.old = run.screenshot
        run.screenshot = self.fake_screenshot
        self.addCleanup(lambda: setattr(run, 'screenshot', self.old))
        self.time_sleep = run.time.sleep
        run.time.sleep = lambda _s: None
        self.addCleanup(lambda: setattr(run.time, 'sleep', self.time_sleep))
        self.soak = object.__new__(run.Soak)
        self.soak.engine = None
        self.soak.first_picture = {}

    def fake_screenshot(self, _engine, path, _size):
        import subprocess
        colour = self.shots.pop(0)
        subprocess.run(['convert', '-size', '64x36', 'xc:' + colour, str(path)], check=True)

    def take(self, name, *colours):
        self.shots[:] = list(colours)
        return self.soak.picture(Path(self.dir.name) / name, 'iron_chorus')

    def test_the_first_picture_of_a_track_is_the_reference(self):
        facts = self.take('a.png', 'red')
        self.assertEqual((facts['attempts'], facts['verified'], facts['rmse']), (1, True, None))
        self.assertTrue((Path(self.dir.name) / 'a_ref.png').exists())

    def test_a_similar_later_picture_is_accepted_at_once(self):
        self.take('a.png', 'red')
        facts = self.take('b.png', '#f01010')
        self.assertEqual((facts['attempts'], facts['verified']), (1, True))
        self.assertLess(facts['rmse'], run.STALE_RMSE)

    def test_an_old_buffer_is_taken_again_until_the_picture_fits(self):
        self.take('a.png', 'red')
        facts = self.take('b.png', 'blue', 'blue', 'red')
        self.assertEqual((facts['attempts'], facts['verified']), (3, True))

    def test_a_display_that_never_returns_the_right_picture_is_reported_unverified(self):
        self.take('a.png', 'red')
        facts = self.take('b.png', 'blue', 'blue', 'blue', 'blue')
        self.assertEqual((facts['attempts'], facts['verified']), (4, False))
        self.assertGreater(facts['rmse'], run.STALE_RMSE)


class SourceGuards(unittest.TestCase):
    def test_the_tools_never_write_game_project(self):
        for name in ('tools/vfx_freeze.py', 'tools/vfx_soak_run.py', 'tools/vfx_soak_report.py'):
            text = (ROOT / name).read_text()
            self.assertFalse(re.search(r'write_text\([^)]*game\.project|open\([^)]*game\.project[^)]*[\'"]w', text), name)

    def test_the_census_line_is_unchanged_and_the_soak_line_is_added_after_it(self):
        text = (ROOT / 'game/main/render_benchmark.lua').read_text()
        census = text.index('print(string.format("FX_CENSUS %d wall=%.2f phase=%s elapsed=%.2f paused=%s"')
        bus = text.index('print(string.format("FX_BUS %d lua_kb=%.0f total=%d pits=%d %s"')
        dump = text.index('profiler.dump_frame()', census)
        self.assertLess(census, bus)
        self.assertLess(bus, dump)

    def test_every_engine_tool_of_the_package_restricts_the_vulkan_loader_to_the_radeon_driver(self):
        # a wedged NVIDIA kernel driver (kernel log: NVRM assertions, 2026-11-22 05:51) leaves every process that opens it in an uninterruptible sleep; the engine of the Riff Rewind run sat there for 28 minutes
        # at its very start because the default Vulkan loader opens every driver it finds. The three tools that start the engine for this package name the Radeon's driver and nothing else.
        for name in ('tools/vfx_freeze.py', 'tools/vfx_soak_run.py', 'tools/vfx_rewind_capture.py'):
            text = (ROOT / name).read_text()
            self.assertIn("'VK_DRIVER_FILES': RADEON_ICD", text, name)
            self.assertIn("'VK_ICD_FILENAMES': RADEON_ICD", text, name)
            self.assertRegex(text, r"RADEON_ICD[^\n]*import|import[^\n]*RADEON_ICD|RADEON_ICD\s*=", name)

    def test_the_restart_snapshot_takes_the_engine_counters_before_the_picture(self):
        # the picture can be taken again up to three times (an old display buffer: ten seconds of race time), and R7 compares the restart with the first start at the same race moment
        text = (ROOT / 'tools/vfx_soak_run.py').read_text()
        block = text[text.index('self.skip_to_race(s2)'):text.index('self.hold_racing(8)')]
        self.assertIn("self.snapshot('restart %d racing +3'", block)
        self.assertIn('self.picture(shot, track)', block)
        self.assertLess(block.index("self.snapshot('restart %d racing +3'"), block.index('self.picture(shot, track)'))
        self.assertIn("taken['picture_facts']", block)

    def test_the_s5_36_plans_and_the_lane_wait_never_pause_the_race(self):
        # Sprint 5 / S5-36: a RETRY while a kart is in the pit lane, and the long race with RETRY from the results. The wait for a busy lane only reads the log and sleeps, never presses a key,
        # so the lane is what the race left it; the plans are in the plan table and use the weather set-up of the other long plans
        self.assertEqual(run.PLANS['s536_pit_restart'][0]['retry_in_pit'], 2)
        self.assertTrue(all(c['difficulty'] == 'legendary_set' for c in run.PLANS['s536_pit_restart']))
        self.assertTrue(run.PLANS['s536_long'][0]['finish'] and run.PLANS['s536_long'][0]['after'] == 'retry')
        text = (ROOT / 'tools/vfx_soak_run.py').read_text()
        body = text[text.index('def wait_lane_busy'):text.index('    def leave(self, how):')]
        self.assertNotIn('self.tap(', body)
        self.assertNotIn('pause_open', body)
        self.assertIn("'s536_long', 's536_pit_restart'", text)

    def test_the_freeze_script_is_read_only_towards_the_race(self):
        text = (ROOT / 'tools/vfx_freeze_hash.lua').read_text()
        self.assertNotRegex(text, r'session\.(race|karts|ai|weather|pit)[\w\.\[\]]*\s*=[^=]')


if __name__ == '__main__':
    unittest.main()
