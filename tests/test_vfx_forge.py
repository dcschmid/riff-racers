"""Sprint 3 / AP-15: Thunderforge's forge shows where it works (sparks where a hammer's steel head lands, one steam puff from a vent's stack) and it is visual and read-only. These source guards pin what the Lua
test cannot see: that the profile names no rhythm and no free-floating source, that the resolver only reads data, that the puff uses the existing dust factory and is tinted only on a playing effect, that it
is found on the hazard's own pure cycle, that it counts against the world's emitter budget, that the hammers' sparks take no object of their own and that the capacity model counts the puffs."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxForge(unittest.TestCase):
    def test_only_thunderforge_and_frostfire_have_the_steam_and_nothing_names_a_rhythm(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        # Thunderforge's steam vents (AP-15) and Frostfire Run's (AP-16); no other track has the pale puff
        self.assertEqual(sorted(k for k, v in tracks.items() if 'steam' in v.get('atmosphere', {})), ['frostfire_run', 'machine_reign'])
        profile = {k: v for k, v in tracks['machine_reign']['atmosphere'].items() if k != 'note'}
        self.assertEqual(sorted(profile), ['cheer', 'crowd', 'steam', 'strikes'])
        self.assertNotRegex(json.dumps(profile), r'bpm|beat|tempo|rhythm|music|pulse|flicker')
        self.assertEqual(profile['strikes']['ids'], ['hammer_1', 'hammer_2'], 'the steel hammers, not the falling rocks')
        self.assertIsNone(tracks['razorline_riot']['atmosphere']['strikes'].get('ids'), 'Razorline Riot keeps every press')

    def test_the_hazards_named_in_the_profile_are_the_tracks_own(self):
        track = json.loads(read('game/worlds/metal/machine_reign/track.json'))
        profile = json.loads(read('game/content/foundation/vfx.json'))['tracks']['machine_reign']['atmosphere']
        hazards = {h['id']: h for h in track['timed_hazards']}
        for hazard in profile['strikes']['ids']:
            self.assertEqual(hazards[hazard]['kind'], 'press')
        for hazard in profile['steam']['hazards']:
            self.assertEqual(hazards[hazard]['kind'], profile['steam']['kind'])
        for hazard in ('rockfall_1', 'rockfall_2'):
            self.assertEqual(hazards[hazard]['kind'], 'press', 'the rocks are presses too: the reason for `ids`')
            self.assertNotIn(hazard, profile['strikes']['ids'])
        stacks = [l for l in track['landmarks'] if profile['steam']['landmark'] in l['asset']]
        self.assertEqual(len(stacks), 2, 'one stack per vent')

    def test_steam_resolves_data_and_does_nothing_else(self):
        source = code('game/core/environment/steam.lua')
        self.assertNotRegex(source, r'events\.(on|emit)|\bbus\b|audio|music|bpm|beat|socket|os\.clock|os\.time')
        self.assertNotRegex(source, r'\b(factory|go|particlefx|msg)\.', 'it creates, moves and plays nothing')
        self.assertNotRegex(source, r'\b(track|session|profile|h|l)\.[\w\.\[\]]*\s*=(?!=)', 'it writes nothing into the track or the session')
        self.assertIn('depth.part(track,name)', source.replace(' ', ''), 'the same development switch as the other parts, once per part')
        self.assertIn('PARTS={"steam","ash"}', source.replace(' ', ''))
        self.assertIn('lateral*(h.sideor1)>0', source.replace(' ', ''), 'the stack stands on the hazard\'s side of the road')
        self.assertIn('if l then', source, 'a hazard without a stack beside it gets no source: no free-floating emitter')

    def test_the_puff_uses_the_existing_dust_factory_and_is_tinted_after_its_play(self):
        fx = code('game/core/environment/fx.lua')
        self.assertEqual(len(re.findall(r'factory\.create', fx)), 3, 'the life sources, the precipitation copies and the extra sources: still three spawn sites')
        self.assertIn('dust="#fx_dust"', fx.replace(' ', ''), 'the dust factory every race collection already has (life.lua falls)')
        for name in ('race_machine_reign', 'race_cathedral_of_ash', 'race_razorline_riot', 'race_frostfire_run'):
            self.assertIn('fx_dust', read('game/main/%s.collection' % name), name + ': the dust factory is in every race collection')
        new = fx[fx.index('function M.new('):fx.index('local function set(')]
        self.assertNotIn('set_constant', new, 'a constant can only be set on a playing effect: never at creation')
        puffs = fx[fx.index('local function puffs('):]
        puffs = puffs[:puffs.index('\nend')]
        self.assertLess(puffs.index('particlefx.play'), puffs.index('set_constant'), 'the tint is set right after the play')
        # the dust effect has ONE emitter whose sprites face along the object's +Z: the object is turned to face the kart BEFORE the play (edge-on lines from the side otherwise, measured on Frostfire Run)
        compact = puffs.replace(' ', '')
        self.assertIn('go.set_rotation(vmath.quat_rotation_y(atan2(k.x-puff.x,k.z-puff.z)),puff.id)', compact)
        self.assertLess(compact.index('go.set_rotation'), compact.index('particlefx.play'), 'turned before it plays')
        self.assertEqual(puffs.count('set_constant'), 1, 'the dust effect has one emitter')

    def test_the_puff_is_found_on_the_hazards_own_cycle_and_is_a_new_look_after_a_cut(self):
        fx = code('game/core/environment/fx.lua')
        puffs = fx[fx.index('local function puffs('):]
        puffs = puffs[:puffs.index('\nend')]
        self.assertIn('steam.cycle(h,t)', puffs, 'the hazard cycle of the jets and the collision, not a timer of its own')
        self.assertIn('n>before', puffs, 'the edge of the cycle count')
        self.assertIn('jumped', puffs, 'a clock that went back or jumped is a new look, not a burst')
        self.assertIn('comfort.motion', fx, 'reduced motion is read through the adapter (AP-20)')
        self.assertIn('not calm()', puffs, 'reduced motion leaves the puff out')
        self.assertIn('q.smoke', puffs, 'the lowest quality tier leaves the puffs out')
        self.assertIn('min_smoke', puffs)
        steam = code('game/core/environment/steam.lua')
        self.assertIn('h.period-h.strike-h.extended-h.retract', steam.replace(' ', ''), 'the end of the telegraph, as gimmicks.piston keeps it')

    def test_the_puff_counts_against_the_shared_emitter_budget(self):
        fx = code('game/core/environment/fx.lua')
        self.assertIn('EMITTER_BUDGET,EMITTERS_PER_EFFECT=52,2', fx.replace(' ', ''), 'the budget of the world is still 52 emitters of the 64')
        self.assertIn('emitters_in_use(state)+PUFF_EMITTERS<=budget_of(state)', fx.replace(' ', ''), 'a puff asks the same budget test as every source')
        step = fx[fx.index('function M.step('):]
        self.assertIn('puff.live_until>state.time', step, 'the sources that start later count the live puffs')

    def test_the_hammers_take_no_object_of_their_own(self):
        strikes = code('game/core/feedback/strikes.lua')
        self.assertNotRegex(strikes, r'factory\.create|particlefx|\bgo\.')
        self.assertIn('cfg.ids', strikes)

    def test_the_capacity_model_counts_the_puffs(self):
        spawn = read('tools/riff_capacity/spawn.py')
        self.assertIn('def profile_puffs', spawn)
        self.assertIn("'game/core/environment/fx.lua': 3", spawn)
        self.assertIn('spawn.profile_puffs(root, track_id)', read('tools/riff_capacity/demand.py'))

    def test_the_vfx_data_is_regenerated(self):
        lua = read('game/content/foundation/vfx.lua')
        self.assertIn('tf-vent-stack', lua)
        self.assertIn('hammer_1', lua)


if __name__ == '__main__':
    unittest.main()
