"""Negative cases keep fog profiles and safety zones honest."""
import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation'), str(ROOT / 'tools/asset_import')]
import atmosphere_content
import track_paths


class AtmosphereContent(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
        cls.tracks = {tid: json.loads((ROOT / track_paths.for_id(tid).track_json).read_text()) for tid in cls.data['profiles']}

    def test_valid_profiles_and_zones(self):
        self.assertEqual(atmosphere_content.validate(self.data, self.tracks), [])

    def invalid(self, edit, message):
        data = copy.deepcopy(self.data)
        edit(data)
        self.assertTrue(any(message in e for e in atmosphere_content.validate(data, self.tracks)))

    def test_reaction_distance(self):
        self.invalid(lambda d: d['atmosphere']['safety'].update(minimum_contrast=.02), 'reaction distance')

    def test_clear_near_field(self):
        self.invalid(lambda d: d['atmosphere']['scenarios']['dense_fog'].update(start=5), 'clear near-field')

    def test_dense_fog_reaches_the_visible_race_scene(self):
        fog = self.data['atmosphere']['scenarios']['dense_fog']
        self.assertLessEqual(fog['start'], 30, 'Dense fog cannot start beyond the visible scene')
        self.assertLessEqual(fog['finish'], 150, 'Distant-only haze is not dense fog')
        self.assertGreaterEqual(fog['density'], .85, 'Dense fog must remain stronger than haze')

    def test_jump_exclusion(self):
        node = self.tracks['iron_chorus']['ramps'][0]['node']
        self.invalid(lambda d: d['profiles']['iron_chorus']['atmosphere']['zones'][0].update(node=node, lateral=0), 'safety area')

    def test_wrong_precipitation_family(self):
        self.invalid(lambda d: d['profiles']['iron_chorus']['atmosphere']['scenarios']['dry'].update(snow_with_fog=.1), 'incompatible precipitation')

    def test_clear_probability(self):
        self.invalid(lambda d: d['profiles']['frostfire_run']['atmosphere']['scenarios']['snow'].update(no_fog=0), 'clear races')

    def test_unknown_scenario(self):
        self.invalid(lambda d: d['profiles']['iron_chorus']['atmosphere']['scenarios']['dry'].update(unknown=.1), 'scenario weights')

    def test_bad_wind(self):
        self.invalid(lambda d: d['profiles']['iron_chorus']['atmosphere'].update(wind=[3, 1]), 'wind range')

    def test_colour(self):
        self.invalid(lambda d: d['profiles']['iron_chorus']['atmosphere'].update(color=[float('nan'), 1, 1]), 'fog colour')


class AtmosphereShaderContracts(unittest.TestCase):
    def test_all_participating_materials_bind_the_shared_uniforms(self):
        from test_weather_assets import uniform_names, material_constants
        render = ROOT / 'game/render'
        expected = uniform_names((render / 'atmosphere.glsl').read_text())
        found = set()
        for material in render.glob('*.material'):
            text = material.read_text()
            import re
            fragment = re.search(r'fragment_program: "(/[^\"]+)"', text)
            if not fragment:
                continue
            source = (ROOT / fragment[1].lstrip('/')).read_text()
            if '"/game/render/atmosphere.glsl"' not in source:
                continue
            found.add(material.stem)
            declared = material_constants(text, 'fragment_constants')
            for name, count in expected.items():
                self.assertIn(name, declared, material.name + ': missing ' + name)
                self.assertEqual(declared[name][1], count, material.name + ': wrong array size for ' + name)
        self.assertEqual(found, {'lowpoly', 'crowd', 'riff_stylized', 'hero', 'mika', 'mika_skinned', 'driver_face', 'sky',
                                 'fx', 'fx_smoke', 'wx_rain', 'wx_snow', 'wx_spray', 'wx_burst', 'wx_smoke', 'steam', 'spindrift', 'cinders'})


if __name__ == '__main__':
    unittest.main()
