"""Sprint 3 / AP-12: the Iron Chorus arena atmosphere is visual and answers EVENTS. These source guards pin what the Lua test cannot see: that nothing in it reads a beat or a tempo, that it
writes only `session.cheer`, that no other track has the profile, and that the music and the race are not touched."""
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


class VfxArena(unittest.TestCase):
    def test_every_race_track_has_a_swell_profile_and_none_names_a_tempo(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        self.assertEqual(sorted(k for k, v in tracks.items() if 'cheer' in v.get('atmosphere', {})), ['cathedral_of_ash', 'frostfire_run', 'iron_chorus', 'machine_reign', 'razorline_riot'])      # AP-18: the three other tracks got their own smaller profile (tests/vfx_stage.lua); Razorline Riot: AP-13 (tests/test_vfx_razor.py); the rest of this line is the old comment (AP-14)
        razor = {k: v for k, v in tracks['razorline_riot']['atmosphere'].items() if k != 'note'}
        self.assertNotRegex(json.dumps(razor), r'bpm|beat|tempo|rhythm')
        profile = tracks['iron_chorus']['atmosphere']
        text = json.dumps({k: v for k, v in profile.items() if k != 'note'})
        self.assertNotRegex(text, r'bpm|beat|tempo|rhythm')
        self.assertEqual(sorted(profile['cheer']), ['attack', 'calm', 'cap', 'decay', 'final_lap', 'finish', 'flame', 'go', 'pass', 'pass_cooldown'])

    def test_the_swell_reads_no_clock_and_no_beat_and_writes_only_session_cheer(self):
        source = code('game/core/environment/cheer.lua')
        for forbidden in ('clock', 'bpm', 'beat', 'music', 'events.', 'math.random'):
            self.assertNotIn(forbidden, source, forbidden)
        writes = re.findall(r'\b(session|race|state|d|h)\.([\w\[\]\.]+)\s*=(?!=)', source)
        assigned = sorted({'%s.%s' % w for w in writes})
        self.assertEqual([a for a in assigned if a.startswith(('session.', 'race.', 'd.', 'h.'))], ['session.cheer'], 'the only thing written outside its own state is session.cheer')

    def test_the_presentation_only_adds_the_swell_and_leaves_the_beat_pulse_alone(self):
        source = read('game/core/audio/presentation.lua')
        self.assertIn('energy,solo=cheer.energy(session,energy),cheer.energy(session,solo)', source)
        self.assertIn('math.exp(-(beat%1)*7)', source, 'the existing pulse is untouched')
        self.assertNotIn('cheer', re.sub(r'.*cheer\.energy.*', '', source.split('function M.step')[1]), 'M.step does not know the swell')

    def test_the_confetti_is_a_burst_of_the_existing_pool_and_not_a_new_object(self):
        effects = read('game/core/feedback/effects.lua')
        self.assertEqual(len(re.findall(r'factory\.create', effects)), 1)
        body = effects[effects.index('function M.celebrate('):]
        self.assertNotRegex(body, r'events\.emit|session\.race\.\w+\s*=(?!=)|\bd\.\w+\s*=(?!=)')
        self.assertIn('session.rewind_playback', body)
        self.assertNotIn('clock', body)

    def test_the_music_and_the_race_are_untouched(self):
        """No audio service, no music player and no race module is involved."""
        for path in ('game/core/environment/cheer.lua', 'game/core/feedback/effects.lua'):
            text = read(path)
            self.assertNotIn('audio.service', text)
            self.assertNotIn('music_player', text)
        life = read('game/core/environment/life.lua')
        self.assertIn('cheer.step(state.cheer,session,dt)', life)
        self.assertIn('cheer.reset(state.cheer)', life)


if __name__ == '__main__':
    unittest.main()
