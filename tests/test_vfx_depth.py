"""Sprint 3 / AP-14: Into the Cathedral's depth (embers high over the road, light pools for the glazed bays) is visual and read-only. These source guards pin what the Lua test cannot see: that the
profile names no rhythm, that depth.lua only resolves data, that the extra embers use the existing ember factory and are tinted only on a playing effect, that the pools carry no music entry,
that the particle pass keeps its depth test (the occlusion behind the cathedral's geometry) and that the capacity model knows the new spawn site."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxDepth(unittest.TestCase):
    def test_only_the_cathedral_has_the_parts_and_nothing_names_a_rhythm(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        self.assertEqual(sorted(k for k, v in tracks.items() if 'motes' in v.get('atmosphere', {}) or 'accents' in v.get('atmosphere', {})), ['cathedral_of_ash'])
        profile = {k: v for k, v in tracks['cathedral_of_ash']['atmosphere'].items() if k != 'note'}
        self.assertEqual(sorted(profile), ['accents', 'cheer', 'crowd', 'motes'])
        self.assertNotRegex(json.dumps(profile), r'bpm|beat|tempo|rhythm|music|pulse|flicker')
        for pool in profile['accents']['pools']:
            self.assertNotIn('music', pool)

    def test_depth_resolves_data_and_does_nothing_else(self):
        source = code('game/core/environment/depth.lua')
        self.assertNotRegex(source, r'events\.(on|emit)|\bbus\b|audio|music|bpm|beat|socket|os\.clock|os\.time')
        self.assertNotRegex(source, r'\b(factory|go|particlefx|msg)\.', 'it creates, moves and plays nothing')
        self.assertNotRegex(source, r'\b(track|session|p|profile)\.[\w\.\[\]]*\s*=(?!=)', 'it writes nothing into the track or the session')
        self.assertIn('racing.cap_fx_arena_off', source, 'the development switch for the same-build A/B')

    def test_the_extra_embers_use_the_existing_factory_and_are_tinted_on_a_playing_effect(self):
        fx = code('game/core/environment/fx.lua')
        self.assertEqual(len(re.findall(r'factory\.create', fx)), 3, 'the life sources, the precipitation copies and the extra embers: three spawn sites')
        self.assertEqual(fx.count('FACTORY[puff and "dust" or "embers"]'), 1, 'the extra sources use the ember factory (AP-14) and the dust factory (AP-15) that every race collection already has: one create call')
        self.assertEqual(fx.count('FACTORY.embers'), 0, 'no second create call for the embers')
        new = fx[fx.index('function M.new('):fx.index('local function set(')]
        self.assertNotIn('set_constant', new, 'a constant can only be set on a playing effect: never at creation')
        setter = fx[fx.index('local function set('):]
        setter = setter[:setter.index('\nend')]
        self.assertLess(setter.index('particlefx.play'), setter.index('set_constant'), 'the tint is set right after the play')
        self.assertEqual(setter.count('set_constant'), 2, 'both emitters of the ember effect')
        self.assertIn('comfort.motion', fx, 'reduced motion (read through the adapter, AP-20) leaves the extra embers out')
        self.assertIn('not (source.extra and calm)', fx)

    def test_the_budget_is_untouched_and_shared(self):
        fx = code('game/core/environment/fx.lua')
        self.assertIn('EMITTER_BUDGET,EMITTERS_PER_EFFECT=52,2', fx.replace(' ', ''), 'the budget of the world\'s embers is still 52 emitters of the 64')
        self.assertIn('used+EMITTERS_PER_EFFECT<=budget', fx, 'the same budget test for every source, the extras included')

    def test_the_pools_are_ranked_with_the_others_and_carry_no_music(self):
        lighting = code('game/render/lighting.lua')
        self.assertIn('depth.accents(session.track)', lighting)
        block = lighting[lighting.index('depth.accents'):]
        block = block[:block.index('end')]
        self.assertIn('rule=pool', block)
        self.assertNotRegex(block, r'music|pulse')
        self.assertEqual(lighting.count('local POOLS,KARTS=6,12'), 1, 'still six pools at most per frame')

    def test_the_particle_pass_is_depth_tested_so_motes_stay_behind_the_geometry_that_hides_them(self):
        """Opaque world first, then the additive particles with the depth test ON and no depth writes: an ember behind a pier or a wall is not drawn."""
        text = code('game/render/world_pass.lua')
        start = text.index('render.draw(self.model,pass.draw_options)')
        end = text.index('render.draw(self.fx_add,')
        between = text[start:end]
        self.assertIn('render.set_depth_mask(false)', between, 'particles write no depth')
        self.assertNotIn('STATE_DEPTH_TEST', between.split('render.draw(self.model,pass.draw_options)', 1)[1], 'the depth test stays on from the opaque pass to the additive particles')
        before = text[:start]
        self.assertIn('render.enable_state(graphics.STATE_DEPTH_TEST)', before)
        self.assertIn('COMPARE_FUNC_LEQUAL', before)

    def test_the_capacity_model_knows_the_new_spawn_site_and_counts_the_sources(self):
        spawn = read('tools/riff_capacity/spawn.py')
        self.assertIn("'game/core/environment/fx.lua': 3", spawn)
        self.assertIn('def profile_motes', spawn)
        self.assertIn('spawn.profile_motes(root, track_id)', read('tools/riff_capacity/demand.py'))


if __name__ == '__main__':
    unittest.main()
