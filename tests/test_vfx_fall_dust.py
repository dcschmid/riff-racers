"""Sprint 3 / AP-16 follow-up: the dust of the falling blocks (life.lua) is turned to face the followed kart before it plays, because the dust effect has ONE emitter whose sprites face the object's +Z. These source
guards pin what the Lua test cannot see: the turn comes before the play for both dust objects, it is the only change to the spawn sites, the development switch is inert in a release build, and the puff gate's
relation to the AUTO quality pressure step."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxFallDust(unittest.TestCase):
    def test_the_dust_effect_has_one_emitter_facing_plus_z(self):
        """The reason for the turn, from the effect file itself: one emitter, identity rotation, default orientation (the smoke effect has a second emitter turned by 90 degrees)."""
        dust = read('game/content/fx/dust.particlefx')
        self.assertEqual(dust.count('emitters {'), 1)
        self.assertIn('particle_orientation: PARTICLE_ORIENTATION_DEFAULT', dust)
        self.assertIn('rotation { x: 0.0 y: 0.0 z: 0.0 w: 1.0 }', dust)
        smoke = read('game/content/fx/smoke.particlefx')
        self.assertEqual(smoke.count('emitters {'), 2)
        self.assertIn('rotation { x: 0.0 y: 0.707107 z: 0.0 w: 0.707107 }', smoke)

    def test_both_dust_objects_are_turned_before_they_play(self):
        life = code('game/core/environment/life.lua').replace(' ', '')
        for obj in ('dust_high', 'dust_low'):
            turn = 'go.set_rotation(yaw,item.%s_id)' % obj
            play = 'particlefx.play(item.%s)' % obj
            self.assertIn(turn, life)
            self.assertLess(life.index(turn), life.index(play), obj + ': turned before it plays')
        self.assertIn('atan2(focus.x-p[1],focus.z-p[3])', life, 'towards the followed kart')

    def test_no_new_spawn_site_and_the_switch_is_development_only(self):
        life = code('game/core/environment/life.lua')
        self.assertEqual(len(re.findall(r'factory\.create\("#fx_dust"', life)), 1, 'still the one emitter() helper makes the dust objects')
        self.assertIn('racing.cap_dust_face', life)
        self.assertIn('dev_config("racing.cap_dust_face","1")', life.replace(' ', ''), 'build_info.dev_config: inert in a release build')
        spawn = read('tools/riff_capacity/spawn.py')
        self.assertIn("'game/core/environment/life.lua'", spawn)

    def test_a_decoration_puff_is_shed_first_under_auto_pressure(self):
        """AUTO's first pressure step scales the smoke share by .6 (MEDIUM .65 -> .39), below the puffs' `min_smoke` .4: measured in a heavy-snow run with AUTO quality, no puff played."""
        presets = code('game/render/quality_presets.lua').replace(' ', '')
        self.assertIn('p.smoke=p.smoke*.6', presets)
        self.assertIn('smoke=.65', presets)
        import json
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        for track, parts in (('machine_reign', ('steam',)), ('frostfire_run', ('steam', 'ash'))):
            for part in parts:
                self.assertGreater(tracks[track]['atmosphere'][part]['min_smoke'], .65 * .6, track + ' ' + part)
                self.assertLess(tracks[track]['atmosphere'][part]['min_smoke'], .45, 'LOW (.45) still shows the puffs')


if __name__ == '__main__':
    unittest.main()
