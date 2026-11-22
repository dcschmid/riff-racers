"""Sprint 3 / AP-20: the effects read the accessibility settings of Sprint 2 through ONE adapter and add no setting, no menu and no HUD of their own. These source guards pin what the Lua test (tests/vfx_comfort.lua)
cannot see: who reads the three settings, that no new preference exists, that the adapter only reads, that no signal profile reduces, and that nothing new is spawned."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERN = re.compile(r'reduced_flashing|reduced_motion|reduced_brightness')
# the files outside the UI, the preferences and the app shell that name a setting, and why (Sprint 3 does not own them, except comfort.lua and the data)
KNOWN_READERS = {
    'game/core/environment/comfort.lua': 'AP-20: the one adapter of the effects',
    'game/core/audio/presentation.lua': 'the beat pulse of the shader (Sprint 2/AP-12: 0 under reduced flashing)',
    'game/render/lighting.lua': 'light flicker (0 under reduced flashing)',
    'game/render/pipeline.lua': 'the bloom under reduced brightness (render path)',
    'game/render/preferences.lua': 'the shader constant `comfort` (render path)',
    'game/core/racers/view.lua': 'the wheel rev of the kart view (reduced motion)',
    'game/core/reactions/level.lua': 'the driver reactions (reduced motion)',
    'game/content/foundation/vfx.json': 'the `reduced` rules of the cue gate profiles (AP-06)',
    'game/content/foundation/vfx.lua': 'generated from vfx.json',
}


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxComfort(unittest.TestCase):
    def test_the_adapter_only_reads(self):
        source = code('game/core/environment/comfort.lua')
        for forbidden in ('factory.', 'go.', 'msg.', 'particlefx.', 'math.random', 'audio', 'beat', 'bpm', 'RR_EV'):
            self.assertNotIn(forbidden, source, forbidden)
        self.assertEqual(re.findall(r'\bschema\.[\w\.\[\]]+\s*=(?!=)', source), [], 'nothing of the schema is written')
        self.assertEqual(re.findall(r'\bprefs\.[\w\.\[\]]+\s*=(?!=)', source), [], 'nothing of the preferences is written')

    def test_no_new_setting_exists(self):
        schema = read('game/core/preferences/schema.lua')
        ids = re.findall(r'add\("accessibility","(\w+)"', schema)
        self.assertEqual(sorted(ids), sorted(['hud_scale', 'high_contrast', 'reduced_flashing', 'reduced_brightness', 'reduced_fog', 'reduced_motion', 'hud_detail']),
                         'AP-20 adds no preference: the three toggles of Sprint 2 are all the effects have (a master switch is only prepared in the adapter)')
        self.assertNotIn('reduced_visual_effects', schema)

    def test_only_known_files_read_a_setting(self):
        found = {}
        for path in sorted((ROOT / 'game').rglob('*')):
            rel = path.relative_to(ROOT).as_posix()
            if not path.is_file() or path.suffix not in ('.lua', '.json', '.script', '.gui_script'):
                continue
            if rel.startswith(('game/ui/', 'game/core/preferences/', 'game/app/')):
                continue
            if PATTERN.search(path.read_text(errors='replace')):
                found[rel] = True
        unexpected = sorted(set(found) - set(KNOWN_READERS))
        self.assertEqual(unexpected, [], 'a new file reads a reduced-effects setting directly: go through game/core/environment/comfort.lua')

    def test_the_effect_modules_go_through_the_adapter(self):
        for path in ('game/core/environment/cheer.lua', 'game/core/environment/crowd.lua', 'game/core/environment/fx.lua', 'game/core/environment/life.lua',
                     'game/core/environment/native_animation.lua', 'game/core/feedback/effects.lua'):
            source = code(path)
            self.assertNotIn('accessibility.', source, path + ' names a setting itself')
            self.assertNotIn('preferences.runtime', source, path + ' reads the preferences itself')
        for path in ('cheer', 'crowd', 'fx', 'life'):
            self.assertIn('require "game.core.environment.comfort"', read('game/core/environment/%s.lua' % path))
        self.assertIn('require "game.core.environment.comfort"', read('game/core/feedback/effects.lua'))

    def test_no_signal_is_reduced_and_every_rule_names_one_of_the_three_settings(self):
        profiles = json.loads(read('game/content/foundation/vfx.json'))['profiles']
        allowed = {'accessibility.reduced_flashing', 'accessibility.reduced_motion', 'accessibility.reduced_brightness'}
        for kind, profile in profiles.items():
            rule = profile.get('reduced')
            if profile.get('priority') == 'signal':
                self.assertIsNone(rule, kind + ': a signal is never reduced')
            if rule:
                self.assertTrue(set(rule['by']) <= allowed, kind)
                self.assertIn(rule['mode'], ('calm', 'off'), kind)
        gate = code('game/core/feedback/gate.lua').replace(' ', '')
        self.assertIn('ifreducedandprofile.priority~="signal"then', gate)
        self.assertIn('ifreduced.mode=="off"andprofile.priority~="feedback"then', gate)

    def test_nothing_new_is_spawned_and_the_dim_reaches_only_decoration(self):
        life = code('game/core/environment/life.lua')
        self.assertEqual(len(re.findall(r'factory\.create', life)), 3, 'life.lua keeps its three create calls')
        self.assertIn('localdecorative=item.class=="storm"oritem.class=="fire"andc.type=="pulse"', life.replace(' ', ''))
        native = code('game/core/environment/native_animation.lua')
        self.assertIn('a.dim', native)


if __name__ == '__main__':
    unittest.main()
