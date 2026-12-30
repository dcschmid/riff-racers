"""Sprint 3 / AP-13: Razorline Riot's controlled intensity is visual and read-only. These source guards pin what the Lua test cannot see: that the press strikes read the hazard's own cycle and the race
clock and nothing else, that they never listen, never write to the race, the karts or the hazard and never create an object, that the playback and the music are not involved, that only this track asks
for them and that no number in the profile names a rhythm."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxRazor(unittest.TestCase):
    def test_only_razorline_asks_for_strikes_and_nothing_names_a_tempo(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        # Razorline Riot's six presses, (AP-15) Thunderforge's two steel hammers and (AP-16) Frostfire Run's two falling shelves of ice, named by `ids`; no other track asks for strikes
        self.assertEqual(sorted(k for k, v in tracks.items() if 'strikes' in v.get('atmosphere', {})), ['frostfire_run', 'machine_reign', 'razorline_riot'])
        self.assertIn('ids', tracks['machine_reign']['atmosphere']['strikes'])
        self.assertIn('ids', tracks['frostfire_run']['atmosphere']['strikes'])
        profile = {k: v for k, v in tracks['razorline_riot']['atmosphere'].items() if k != 'note'}
        self.assertNotRegex(json.dumps(profile), r'bpm|beat|tempo|rhythm')
        self.assertEqual(sorted(profile), ['cheer', 'crowd', 'strikes'], 'no confetti and nothing else on Razorline Riot (AP-17: the crowd profile on every track)')
        self.assertEqual(profile['strikes']['kinds'], ['press'])
        self.assertEqual(sorted(profile['cheer']), ['attack', 'banner', 'calm', 'cap', 'decay', 'energy', 'final_lap', 'finish', 'flame', 'go', 'pass', 'pass_cooldown', 'route_landing'])

    def test_the_gate_profile_is_a_polled_signal_that_the_quality_and_reduced_flashing_thin(self):
        p = json.loads(read('game/content/foundation/vfx.json'))['profiles']['press_strike']
        self.assertEqual(p['source']['type'], 'polled')
        self.assertEqual(p['priority'], 'signal')
        self.assertEqual(p['quality'], 'sparks')
        self.assertNotIn('reduced', p, 'a hazard cue is a signal: AP-20 never reduces it (the press telegraph is the warning, the sparks are its feedback)')
        self.assertGreaterEqual(p['max_active'], 2)

    def test_the_strikes_use_the_cycle_of_the_hazard_and_nothing_else_of_the_race(self):
        strikes = code('game/core/feedback/strikes.lua')
        gimmicks = code('game/core/track/gimmicks.lua')
        idle = 'h.period-h.telegraph-h.strike-h.extended-h.retract'
        self.assertEqual(gimmicks.count('local idle=' + idle), 2, 'the hazard cycle is written once for piston and once for stage')
        self.assertIn(idle + '+h.telegraph+h.strike', strikes.replace(' ', ''), 'the strike moment is the end of the strike stage, the same bookkeeping')
        self.assertNotRegex(strikes, r'events\.(on|emit)|bus')
        self.assertNotRegex(strikes, r'audio|music|bpm|beat|socket|os\.clock|os\.time')
        self.assertNotRegex(strikes, r'\b(factory|go)\.', 'no object is made or moved: the sparks are the pool of effects.lua')
        reads = sorted(set(re.findall(r'session\.(\w+(?:\.\w+)?)', strikes)))
        self.assertEqual(reads, ['clock', 'clock.time', 'hazard_breaks', 'track', 'track.id'],
                         'it reads the clock, the track data and which icefalls are smashed (F05-T11, on the race clock too), nothing of the karts or the race (the distance to the human kart is hits.relevance)')
        # nothing is assigned to anything but its own state
        writes = re.findall(r'^\s*([\w\.]+)\s*=(?!=)', strikes, flags=re.M)
        for target in writes:
            self.assertFalse(target.startswith(('session', 'race', 'track', 'h.', 'k.')), 'writes ' + target)
        self.assertNotRegex(strikes, r'\b(session|race|track|h)\.[\w\.]*\s*=(?!=)')

    def test_effects_creates_the_strike_state_with_the_bus_and_skips_playback_and_pause(self):
        effects = code('game/core/feedback/effects.lua')
        self.assertEqual(len(re.findall(r'factory\.create', effects)), 1, 'the pool is still the only object maker')
        self.assertEqual(effects.count('strikes.step('), 1)
        step = effects[effects.index('function M.step('):]
        self.assertIn('if session.race.paused then return end', step.split('M.celebrate')[0], 'a paused race strikes nothing')
        self.assertRegex(step, r'if state\.strikes and not session\.rewind_playback then strikes\.step\(state\.strikes,session,state\.strike_emit\) end')
        self.assertIn('state.strikes=strikes.new(session)', effects)
        self.assertEqual(effects.count('strikes.reset('), 1)

    def test_the_route_landing_swell_reads_the_kart_and_the_route_state_only(self):
        cheer = code('game/core/environment/cheer.lua')
        block = cheer[cheer.index('if p.route_landing'):]
        block = block[:block.index('state.target=state.target')]
        self.assertIn('not session.rewind_playback', block)
        self.assertIn('k.grounded==false', block)
        self.assertIn('routes.active', block)
        self.assertNotRegex(block, r'events\.|clock|bpm|beat')
        self.assertNotRegex(block, r'\b(k|routes|race|session)\.\w+\s*=(?!=)')

    def test_the_press_hazards_of_razorline_are_the_ones_the_strikes_follow(self):
        track = json.loads(read('game/worlds/metal/razorline_riot/track.json'))
        presses = [h for h in track['timed_hazards'] if h['kind'] == 'press']
        self.assertEqual(len(presses), 6)
        for h in presses:
            for key in ('period', 'telegraph', 'strike', 'extended', 'retract', 'reach', 'side', 'node'):
                self.assertIn(key, h)
            self.assertGreater(h['period'], h['telegraph'] + h['strike'] + h['extended'] + h['retract'])


if __name__ == '__main__':
    unittest.main()
