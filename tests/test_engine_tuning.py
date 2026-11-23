"""S4-12: the engine curves measured on the offline model (tools/audio_pipeline/engine_tuning.py): the numbers the tuning notes quote must hold.
The model renders the two loop assets with the gain and pitch the real game/core/audio/engine.lua commands; it is not a recording of the game."""
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_tuning  # noqa: E402

ENGINE = ROOT / 'game/core/audio/engine.lua'
SYMMETRIC_GAS = 'tau=throttle>=state.throttle and p.throttle_response or (p.throttle_release or p.throttle_response)'


class EngineTuning(unittest.TestCase):
    def test_loudness_rises_with_speed_without_bumps(self):
        rows = engine_tuning.steady(ENGINE)
        for throttle in (0.0, .5, 1.0):
            levels = [r['level_dba'] for r in rows if r['throttle'] == throttle]
            self.assertEqual(13, len(levels))
            steps = [b - a for a, b in zip(levels, levels[1:])]
            self.assertGreaterEqual(min(steps), -.3, f'the level falls with a rising speed at gas {throttle}: {steps}')
            self.assertLessEqual(max(steps), 3.0, f'a level jump of more than 3 dB between neighbouring speeds at gas {throttle}: {steps}')
        full = {r['speed']: r for r in rows if r['throttle'] == 1.0}
        self.assertGreater(full[1.2]['level_dba'], full[1.0]['level_dba'], 'above the top speed the engine keeps getting louder (it used to stay flat)')
        self.assertGreater(full[1.2]['pitch'], full[1.0]['pitch'] + .06, 'and higher')
        # no extra modulation where the two layers overlap (they are uncorrelated loops, so they do not beat)
        overlap = [r['modulation_db'] for r in rows if r['throttle'] == 1.0 and .4 <= r['speed'] <= .9]
        ends = [r['modulation_db'] for r in rows if r['throttle'] == 1.0 and (r['speed'] <= .2 or r['speed'] >= 1.0)]
        self.assertLessEqual(max(overlap), max(ends) + .15, 'the overlap zone pumps more than the single-layer zones')

    def test_short_lifts_pump_less_than_with_a_symmetric_gas(self):
        source = ENGINE.read_text()
        self.assertIn(SYMMETRIC_GAS, source)
        control = Path(tempfile.mkdtemp()) / 'engine_symmetric.lua'
        control.write_text(source.replace(SYMMETRIC_GAS, 'tau=p.throttle_response'))
        now = engine_tuning.lap(ENGINE, ROOT / 'tests/fixtures/audio_drive_state_engine_iron_chorus.csv')
        before = engine_tuning.lap(control, ROOT / 'tests/fixtures/audio_drive_state_engine_iron_chorus.csv')
        self.assertGreaterEqual(before['flutter_events'], 10, 'the control must show the pumping the tuning removes')
        self.assertLessEqual(now['flutter_events'] * 3, before['flutter_events'], f'flutter events: now {now["flutter_events"]}, symmetric {before["flutter_events"]}')
        self.assertLess(now['peak_dbfs'], -3, 'the engine alone keeps its clipping headroom')

    def test_the_source_loops_do_not_alias_or_phase(self):
        info = engine_tuning.source()
        for layer in ('low', 'high'):
            self.assertLess(info[layer]['energy_above_12khz_db'], -50, f'{layer}: what a x1.8 pitch rise folds back at 44.1 kHz must be negligible')
        self.assertLess(info['layer_correlation_best_lag'], .1, 'the two layers must not be correlated (a correlated pair at a 4 % detune would beat)')


if __name__ == '__main__':
    unittest.main()
