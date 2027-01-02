"""Sprint 3 / AP-16: Frostfire Run's three effects (chips of ice where a falling shelf of ice lands, a pale steam puff and a hot ash puff from the stacks of its vents) are visual, read-only and cost no new
limit. These source guards pin what the Lua test cannot see: that the profile names no rhythm and no free-floating source, that the chips use the existing spark pool (no object, no factory), that the capacity
model counts the four puffs, and that game.project still holds the limits this package was measured against (it is read, never written)."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxFrost(unittest.TestCase):
    def test_the_profile_has_three_parts_and_names_no_rhythm(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        profile = {k: v for k, v in tracks['frostfire_run']['atmosphere'].items() if k != 'note'}
        self.assertEqual(sorted(profile), ['ash', 'cheer', 'crowd', 'steam', 'strikes'], 'the steam puff was first judged invisible and removed; the cause was the sprite orientation: it is back')
        self.assertNotRegex(json.dumps(profile), r'bpm|beat|tempo|rhythm|music|pulse|flicker')
        self.assertEqual(sorted(k for k, v in tracks.items() if 'ash' in v.get('atmosphere', {})), ['frostfire_run'])
        self.assertTrue(profile['strikes']['debris'])
        self.assertEqual(profile['strikes']['ids'], ['ice_fall_v', 'ice_fall_1', 'ice_fall_2'])
        self.assertNotIn('debris', tracks['razorline_riot']['atmosphere']['strikes'])
        self.assertNotIn('debris', tracks['machine_reign']['atmosphere']['strikes'])

    def test_the_hazards_and_stacks_named_in_the_profile_are_the_tracks_own(self):
        track = json.loads(read('game/worlds/metal/frostfire_run/track.json'))
        profile = json.loads(read('game/content/foundation/vfx.json'))['tracks']['frostfire_run']['atmosphere']
        hazards = {h['id']: h for h in track['timed_hazards']}
        for hazard in profile['strikes']['ids']:
            self.assertEqual((hazards[hazard]['kind'], hazards[hazard]['cue']), ('grate', 'icefall'))          # Sprint 6 F05-T11
        for hazard in profile['steam']['hazards']:
            self.assertEqual((hazards[hazard]['kind'], hazards[hazard]['cue']), ('burst', 'steam'))
        for hazard in profile['ash']['hazards']:
            self.assertEqual((hazards[hazard]['kind'], hazards[hazard]['cue']), ('grate', 'thermal'))
        stacks = [l for l in track['landmarks'] if profile['ash']['landmark'] in l['asset']]
        self.assertEqual(len(stacks), 10, 'a stack at each of the eight thermal fields and the two steam vents; the first row of the fields carries the puff')

    def test_the_chips_use_the_existing_spark_pool_and_take_no_object(self):
        strikes = code('game/core/feedback/strikes.lua')
        self.assertNotRegex(strikes, r'factory\.create|particlefx|\bgo\.')
        self.assertIn('cfg.debris==true', strikes.replace(' ', ''))
        self.assertIn('debris=chips', strikes.replace(' ', ''))
        self.assertIn('accent=chips', strikes.replace(' ', ''))

    def test_the_two_puff_parts_share_one_resolver_and_one_switch(self):
        steam = code('game/core/environment/steam.lua').replace(' ', '')
        self.assertIn('PARTS={"steam","ash"}', steam)
        self.assertIn('depth.part(track,name)', steam)
        self.assertIn('lateral*(h.sideor1)>0', steam, 'a stack across the road is another vent\'s')

    def test_the_capacity_model_counts_the_four_puffs_and_no_new_model(self):
        sys.path.insert(0, str(ROOT / 'tools'))
        from riff_capacity import spawn
        self.assertEqual(spawn.profile_puffs(ROOT, 'frostfire_run'), 4)
        self.assertEqual(spawn.profile_puffs(ROOT, 'machine_reign'), 2)
        self.assertEqual(spawn.profile_puffs(ROOT, 'iron_chorus'), 0)
        self.assertIn("'game/core/environment/fx.lua': 3", read('tools/riff_capacity/spawn.py'), 'the puffs add no spawn site')

    def test_game_project_still_holds_the_limits_this_package_was_measured_against(self):
        """Read only: no component limit was raised and no override was added (AP-16)."""
        text = read('game.project')
        def value(section, key):
            block = re.search(r'\[%s\]\n(.*?)(?:\n\[|\Z)' % re.escape(section), text, re.S).group(1)
            return int(re.search(r'^%s = (\d+)' % re.escape(key), block, re.M).group(1))
        self.assertEqual(value('collection', 'max_instances'), 4096)
        self.assertEqual(value('particle_fx', 'max_count'), 256)
        self.assertEqual(value('model', 'max_count'), 576)          # 416 -> 512 -> 576 on 2026-12-31 with the owner's approval (riff-capacity apply, package 6.5.09)
        self.assertEqual(value('factory', 'max_count'), 256)
        self.assertEqual(value('physics', 'max_collision_object_count'), 1600)
        self.assertNotIn('max_emitter_count', text, 'the 64-emitter engine default is not overridden')


if __name__ == '__main__':
    unittest.main()
