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


class KartTimbre(unittest.TestCase):
    """S4-12 (owner delegated the decision): three engine profiles; the same assets, the same mix. They were dealt out by the rear wheel radius of the karts of 2026-11; when the
    models were replaced on 2026-12-30 every roster slot kept the voice that had been approved by ear, whatever its new wheels measure (docs/forma-racers.md)."""

    VOICE = {'light': {'iron_valkyrie', 'indie_pop_kart', 'drum_bass_kart'},
             'standard': {'backroad_kart', 'latin_pop_kart', 'italo_disco_kart', 'punk_rock_kart', 'percussion_kart'},
             'heavy': {'dance_fusion_kart', 'hard_rock_kart', 'neo_soul_kart', 'lofi_kart'}}

    def setUp(self):
        import json
        self.profiles = json.loads((ROOT / 'game/content/audio/engines.json').read_text())
        self.karts = json.loads((ROOT / 'game/content/racers.json').read_text())['karts']

    def test_the_profiles_differ_only_in_pitch_and_by_a_small_amount(self):
        std, light, heavy = (self.profiles[n] for n in ('standard', 'light', 'heavy'))
        for name, profile in (('light', light), ('heavy', heavy)):
            for key in std:
                if key not in ('base_pitch', 'high_speed_pitch'):
                    self.assertEqual(std[key], profile[key], f'{name}: only the pitch curve may differ ({key})')
            self.assertAlmostEqual(profile['high_speed_pitch'] / profile['base_pitch'], std['high_speed_pitch'] / std['base_pitch'], delta=.002, msg=f'{name} keeps the pitch span ratio')
        self.assertGreater(light['base_pitch'], std['base_pitch'])
        self.assertLess(heavy['base_pitch'], std['base_pitch'])
        spread = light['base_pitch'] / heavy['base_pitch'] - 1
        self.assertTrue(.05 <= spread <= .10, f'light vs heavy {spread:.3f}: far enough to tell rivals apart, small enough to stay one engine voice')

    def test_every_kart_keeps_its_approved_voice(self):
        voice = {name: {kid for kid, kart in self.karts.items() if kart['audio_profile'] == name} for name in self.VOICE}
        self.assertEqual(self.VOICE, voice)
        self.assertEqual(len(self.karts), sum(map(len, voice.values())), 'no kart outside the three profiles')

    def test_the_mix_stays_identical(self):
        """Same assets, same registry gains: the A-weighted engine level of light and heavy stays within 0.6 dB of the standard profile on a grid of speeds and gas."""
        speeds, throttles = [0, .6, 1.2], [0.0, 1.0]
        base = {(r['speed'], r['throttle']): r['level_dba'] for r in engine_tuning.steady(ENGINE, 'standard', speeds, throttles)}
        for name in ('light', 'heavy'):
            for r in engine_tuning.steady(ENGINE, name, speeds, throttles):
                self.assertLessEqual(abs(r['level_dba'] - base[(r['speed'], r['throttle'])]), .6, f'{name} at speed {r["speed"]}, gas {r["throttle"]}')


if __name__ == '__main__':
    unittest.main()
