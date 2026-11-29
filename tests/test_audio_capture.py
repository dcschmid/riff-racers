"""S4-38: the safe audio smoke test, the capture route and the listening protocol.

Pure functions only here (no PipeWire, no engine, nothing plays): the guard that compares the owner's audio session before and after a run, the checks of a recording that went through the isolated sink (holes,
levels, balance, mono), the listening protocol (stimuli, the answer sheet that must start empty, the summary that refuses to invent an answer) and the wiring (no tool of this package changes the default audio
device; the isolated sink is always removed). The committed evidence (captures.json, route-log.csv) is held against its own acceptance numbers."""
import csv
import json
import math
import re
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import capture_check as cc  # noqa: E402
import listening_protocol as lp  # noqa: E402
import route  # noqa: E402

CAPTURES = ROOT / 'docs/engineering/audio-sprint-4/audio-captures'
RATE = 48000


def code_of(text):
    """The code without docstrings and comments (a docstring may name what the code must never do)."""
    text = re.sub(r'""".*?"""', '', text, flags=re.S)
    return re.sub(r'(?m)\s#[^\n\'"]*$', '', re.sub(r'(?m)^\s*#.*$', '', text))


def session(default='speakers', inputs=None, sinks=('speakers',), present=False):
    return {'default_sink': default, 'sinks': list(sinks), 'sink_inputs': inputs or {}, 'route_sink_present': present}


class Guard(unittest.TestCase):
    def test_an_untouched_session_passes(self):
        before = session(inputs={'1': [56, 'Firefox']})
        self.assertTrue(route.compare(before, session(inputs={'1': [56, 'Firefox']}))['ok'])

    def test_a_moved_default_sink_fails(self):
        guard = route.compare(session(), session(default='s438_test', sinks=('speakers', 's438_test'), present=True))
        self.assertFalse(guard['default_unchanged'])
        self.assertFalse(guard['ok'])

    def test_a_moved_stream_of_the_owner_fails(self):
        guard = route.compare(session(inputs={'7': [56, 'Firefox']}), session(inputs={'7': [95, 'Firefox']}))
        self.assertEqual(guard['streams_moved'], {'7': {'before': [56, 'Firefox'], 'after': [95, 'Firefox']}})
        self.assertFalse(guard['ok'])

    def test_a_stream_that_ended_meanwhile_is_not_a_move(self):
        self.assertTrue(route.compare(session(inputs={'7': [56, 'Firefox']}), session())['ok'])

    def test_a_sink_left_behind_fails(self):
        guard = route.compare(session(), session(sinks=('speakers', 's438_test'), present=True))
        self.assertFalse(guard['sink_removed'])
        self.assertFalse(guard['ok'])


class Holes(unittest.TestCase):
    def signal(self, seconds=6.0):
        t = np.arange(int(seconds * RATE)) / RATE
        s = 0.1 * np.sin(2 * np.pi * 220 * t)
        return np.stack([s, s], axis=1)

    def test_a_dropout_inside_continuous_sound_is_found(self):
        x = self.signal()
        a = int(3.0 * RATE)
        x[a:a + int(.05 * RATE)] = 0.0
        found = cc.holes(x, RATE)
        self.assertEqual(len(found), 1)
        self.assertAlmostEqual(found[0][0], 3.0, places=2)
        self.assertAlmostEqual(found[0][1], 50.0, places=0)

    def test_silence_at_the_start_and_between_one_shots_is_not_a_hole(self):
        x = self.signal(8.0)
        x[:int(2.0 * RATE)] = 0.0                                 # the engine booting
        x[int(2.4 * RATE):int(3.0 * RATE)] = 0.0                  # one-shots: 0.4 s of sound, 0.6 s of nothing, 0.4 s of sound, nothing around them
        x[int(3.4 * RATE):] = 0.0
        self.assertEqual(cc.holes(x, RATE), [])

    def test_a_run_shorter_than_20_ms_is_not_a_hole(self):
        x = self.signal()
        a = int(3.0 * RATE)
        x[a:a + int(.01 * RATE)] = 0.0
        self.assertEqual(cc.holes(x, RATE), [])


class Measure(unittest.TestCase):
    def test_a_left_only_tone_shows_in_balance_and_mono_loss(self):
        t = np.arange(RATE * 4) / RATE
        s = 0.2 * np.sin(2 * np.pi * 1000 * t)
        m = cc.measure(np.stack([s, np.zeros_like(s)], axis=1), RATE)
        self.assertGreater(m['balance_l_minus_r_db'], 60)
        self.assertAlmostEqual(m['mono_fold_down_loss_lu'], -6.02 + 3.01, delta=0.1)
        self.assertFalse(m['silent'])

    def test_out_of_phase_content_disappears_in_mono(self):
        t = np.arange(RATE * 4) / RATE
        s = 0.2 * np.sin(2 * np.pi * 440 * t)
        m = cc.measure(np.stack([s, -s], axis=1), RATE)
        self.assertLess(m['mono_fold_down_loss_lu'], -60)

    def test_digital_silence_is_reported_silent(self):
        m = cc.measure(np.zeros((RATE * 3, 2)), RATE)
        self.assertTrue(m['silent'])
        self.assertEqual(m['sound_seconds'], 0.0)

    def test_the_bass_share_of_a_low_tone(self):
        t = np.arange(RATE * 4) / RATE
        s = 0.2 * np.sin(2 * np.pi * 80 * t)
        shares = cc.measure(np.stack([s, s], axis=1), RATE)['band_share_pct']
        self.assertGreater(shares['below_150_hz'], 95)

    def test_tri_state_of_the_mute_field(self):
        self.assertIs(cc.tri('no'), True)
        self.assertIs(cc.tri('yes'), False)
        self.assertIsNone(cc.tri(None))


class Protocol(unittest.TestCase):
    def manifest(self):
        return {'stimuli': [{'id': i, 'what': 'x', 'seconds': 1, 'sample_peak_dbfs': -6} for i in ('LT-00', 'LT-01', 'LT-02', 'LT-03', 'LT-04', 'LT-05', 'LT-07')]}

    def test_the_answer_sheet_starts_empty_and_says_subjective(self):
        sheet = lp.answer_sheet(self.manifest())
        self.assertIn('SUBJECTIVE', sheet['note'])
        for cond in sheet['conditions']:
            for row in cond['ratings']:
                self.assertEqual(row['kind'], 'SUBJECTIVE')
                for key, _ in lp.QUESTIONS + lp.OBSERVATIONS:
                    self.assertIsNone(row[key], 'a rating of the sheet must start as null: %s' % key)

    def test_the_summary_refuses_to_invent_an_answer(self):
        sheet = lp.answer_sheet(self.manifest())
        summary = lp.summary(sheet)
        self.assertEqual(summary['answered'], 0)
        self.assertFalse(summary['complete'])
        self.assertEqual(summary['conditions']['C1'], {})

    def test_the_summary_counts_what_the_owner_rated_and_rejects_a_wrong_scale(self):
        sheet = lp.answer_sheet(self.manifest())
        row = sheet['conditions'][0]['ratings'][0]
        row['balance'] = 4
        row['harshness'] = 2
        out = lp.summary(sheet)
        self.assertEqual(out['conditions']['C1']['balance'], {'n': 1, 'min': 4, 'median': 4.0, 'max': 4})
        self.assertEqual(out['answered'], 2)
        row['clarity'] = 7
        with self.assertRaises(ValueError):
            lp.summary(sheet)

    def test_the_boot_burst_is_not_chosen_as_the_largest_step_or_the_quietest_part(self):
        t = np.arange(RATE * 60) / RATE
        music = 0.1 * np.sin(2 * np.pi * 330 * t)
        music[int(30 * RATE):] *= 3.0                                     # a real step of about 9.5 LU at 30 s
        music[int(2 * RATE):int(5 * RATE)] = 0.0                          # the boot: a burst, then nothing
        music[:int(1 * RATE)] = 0.0
        music[int(1 * RATE):int(1.4 * RATE)] = 0.5 * np.sin(2 * np.pi * 1000 * t[:int(.4 * RATE)])
        x = np.stack([music, music], axis=1)
        self.assertAlmostEqual(lp.largest_step(x, RATE), 30.0, delta=1.0)
        quiet = lp.quietest_window(x, RATE, 10.0)
        self.assertIsNotNone(quiet)
        self.assertGreaterEqual(quiet, lp.BOOT_S)
        self.assertLess(quiet, 20.0)                                      # the quiet half, not the loud one

    def test_every_condition_uses_stimuli_that_exist(self):
        ids = {s['id'] for s in self.manifest()['stimuli']}
        for c in lp.CONDITIONS:
            self.assertTrue(set(c['stimuli']) <= ids, c['id'])

    def test_the_level_reference_is_minus_20_dbfs_and_left_then_right(self):
        x = lp.level_reference()
        peak_l = 20 * math.log10(np.abs(x[:, 0]).max())
        self.assertAlmostEqual(peak_l, -20.0, delta=0.05)
        left_part = x[int(5.5 * RATE):int(8.5 * RATE)]
        right_part = x[int(9.0 * RATE):int(12.0 * RATE)]
        self.assertGreater(np.abs(left_part[:, 0]).max(), 100 * np.abs(left_part[:, 1]).max())
        self.assertGreater(np.abs(right_part[:, 1]).max(), 100 * np.abs(right_part[:, 0]).max())

    def test_a_cut_has_edge_fades_and_nothing_else(self):
        x = np.ones((RATE * 3, 2)) * .5
        y = lp.cut(x, RATE, 1.0, 1.0)
        self.assertEqual(len(y), RATE)
        self.assertEqual(float(y[0, 0]), 0.0)
        self.assertEqual(float(y[-1, 0]), 0.0)
        self.assertEqual(float(y[RATE // 2, 0]), .5)

    def test_play_builds_a_paplay_command_and_a_dry_run_plays_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / 'LT-01.flac').write_bytes(b'x')
            self.assertEqual(lp.play('LT-01', d, device='s438_test', dry=True), 0)
            with self.assertRaises(SystemExit):
                lp.play('LT-09', d, dry=True)

    def test_build_cuts_the_stimuli_from_two_recordings(self):
        import soundfile as sf
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            t = np.arange(RATE * 60) / RATE
            music = 0.2 * np.sin(2 * np.pi * 330 * t) * (1 + .5 * np.sin(2 * np.pi * t / 20))
            for name in ('field', 'race'):
                (d / name).mkdir()
                sf.write(str(d / name / 'output.wav'), np.stack([music, music], axis=1), RATE, subtype='FLOAT')
            manifest = lp.build(d / 'field', d / 'race', d / 'out')
            ids = [s['id'] for s in manifest['stimuli']]
            self.assertEqual(ids[:4], ['LT-00', 'LT-01', 'LT-02', 'LT-03'])
            self.assertIn('LT-05', ids)
            self.assertEqual(ids[-1], 'LT-07')
            for s in manifest['stimuli']:
                self.assertTrue((d / 'out' / s['file']).is_file())
                self.assertEqual(len(s['sha256']), 64)
            mono, _ = sf.read(str(d / 'out' / 'LT-05.flac'))
            self.assertTrue(np.allclose(mono[:, 0], mono[:, 1]))


class Wiring(unittest.TestCase):
    def test_no_tool_of_this_package_sets_a_default_audio_device(self):
        for name in ('route.py', 'capture_check.py', 'listening_protocol.py'):
            text = code_of((ROOT / 'tools/audio_pipeline' / name).read_text())
            for forbidden in ('set-default-sink', 'set-default-source', 'wpctl set-default', 'set-sink-input-mute', 'set-sink-mute', 'move-sink-input', 'set-sink-volume'):
                self.assertNotIn(forbidden, text, '%s must not call %s' % (name, forbidden))

    def test_the_sink_is_unloaded_in_every_case(self):
        text = (ROOT / 'tools/audio_pipeline/route.py').read_text()
        self.assertIn('unload-module', text)
        self.assertIn('signal.SIGTERM', text)
        capture = (ROOT / 'tools/audio_pipeline/world_mix.py').read_text()
        self.assertRegex(capture, r'finally:\s+if route:[\s\S]{0,200}guard\.__exit__')

    def test_the_isolated_sink_is_never_the_default_and_has_the_lowest_priority(self):
        text = (ROOT / 'tools/audio_pipeline/route.py').read_text()
        self.assertIn('priority.session=1', text)

    def test_the_listening_stimuli_never_play_by_themselves(self):
        text = code_of((ROOT / 'tools/audio_pipeline/listening_protocol.py').read_text())
        self.assertEqual(len(re.findall(r'subprocess\.call', text)), 1)
        self.assertNotIn('paplay', code_of((ROOT / 'tools/audio_pipeline/capture_check.py').read_text()))


class Evidence(unittest.TestCase):
    """The committed numbers: they are what the package's report says, and the acceptance holds."""

    @classmethod
    def setUpClass(cls):
        cls.captures = json.loads((CAPTURES / 'captures.json').read_text()) if (CAPTURES / 'captures.json').is_file() else None

    def test_every_route_capture_kept_the_owners_session_untouched(self):
        self.assertIsNotNone(self.captures, 'captures.json is missing')
        for c in self.captures['route_captures']:
            self.assertTrue(c['checks']['guard_ok'], c['directory'])
            self.assertTrue(c['checks']['default_sink_unchanged'], c['directory'])
            self.assertTrue(c['checks']['owner_streams_unmoved'], c['directory'])
            self.assertTrue(c['checks']['sink_removed'], c['directory'])

    def test_every_route_capture_carries_sound_without_holes_or_clipping(self):
        for c in self.captures['route_captures']:
            self.assertTrue(c['checks']['recording_not_silent'], c['directory'])
            self.assertTrue(c['checks']['no_holes'], c['directory'])
            self.assertTrue(c['checks']['no_clipping'], c['directory'])

    def test_the_route_log_is_one_row_per_run_and_agrees_with_the_json(self):
        rows = list(csv.DictReader((CAPTURES / 'route-log.csv').open()))
        self.assertGreaterEqual(len(rows), len(self.captures['route_captures']))
        self.assertEqual(sum(1 for r in rows if r['default_sink_unchanged'] == 'yes'), len(rows))

    def test_the_pulse_route_agrees_with_the_wave_driver_on_the_option_protocol(self):
        twin = self.captures['access_vs_wave_fixture']
        self.assertLess(twin['max_abs_difference_db'], 0.5)
        self.assertTrue(twin['all_ok'])

    def test_the_manual_half_is_open_and_says_so(self):
        text = (CAPTURES / 'README.md').read_text()
        self.assertIn('NOT HEARD', text)
        sheet = json.loads((CAPTURES / 'listening-answers.template.json').read_text())
        for cond in sheet['conditions']:
            for row in cond['ratings']:
                for key, _ in lp.QUESTIONS:
                    self.assertIsNone(row[key])


if __name__ == '__main__':
    unittest.main()
