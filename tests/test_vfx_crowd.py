"""Sprint 3 / AP-17: the group reactions of the crowd are visual and read-only. These source guards pin what the Lua test cannot see: that crowd.lua only reads the race and writes one number per block (and the clock
of the spectators), that it spawns and animates nothing, that life.lua runs it only on a running race and applies it only to the crowd class, that the swell of AP-12/13 no longer lifts the crowd (one reaction, not two), and that
the profiles name no rhythm and exist on all five tracks."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
from glb import GLB                                                # noqa: E402

TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


class VfxCrowd(unittest.TestCase):
    def test_crowd_reads_the_race_and_writes_only_its_own_numbers(self):
        source = code('game/core/environment/crowd.lua')
        self.assertNotRegex(source, r'events\.(on|emit)|\bbus\b|audio|socket|os\.clock|os\.time|math\.random')
        reactions = source[:source.index('function M.move(')] + source[source.index('local function trigger('):]
        self.assertNotRegex(reactions, r'music|bpm|beat', 'an event is not a beat: only the clock the people move by (M.move) is given the tempo')
        self.assertNotIn('.bpm', source, 'life.lua hands it over (docs/av-contract.md)')
        self.assertNotRegex(source, r'\b(factory|go|particlefx|msg)\.', 'it creates, moves and plays nothing')
        self.assertEqual(source.count('session.stands='), 1, 'the one thing it writes into the session: what the shader of the spectators reads')
        self.assertNotRegex(source.replace('session.stands=s', ''), r'\b(race|session|d|k|drivers)\.[\w\.\[\]]*\s*=(?!=)', 'it writes nothing into the race, the session, the drivers or the karts')
        self.assertIn('depth.part(session.track,"crowd")', source.replace(' ', ''), 'the same development switch as the other parts')
        self.assertIn('rewind_playback', source, 'a Riff Rewind playback has no group reactions')

    def test_life_runs_it_only_on_a_running_race_and_applies_it_only_to_the_crowd(self):
        life = code('game/core/environment/life.lua').replace(' ', '')
        self.assertIn('crowd.new(state.objects)', life)
        self.assertIn('crowd.reset(state.crowd)', life)
        self.assertIn('ifnotpausedthencrowd.step(state.crowd,session,dt,state.time)end', life, 'not while the race is paused')
        self.assertIn('elseifitem.class=="crowd"then', life, 'the crowd has its own branch: nothing else moves, turns or lifts a stand')
        self.assertIn('go.set(item.model,"crowd_react"', life, 'its reaction is one number for the shader')
        self.assertIn('crowd.move(session,pausedand0ordt,', life, 'the clock of the people stands still in a pause')
        self.assertIn('presentation.values(session,true)', life, 'the crowd takes the energy WITHOUT the swell')
        self.assertEqual(len(re.findall(r'factory\.create', life)), 3, 'life.lua keeps its three create calls (the object, the pivot of a rotating prop and the dust helper); the crowd adds none')

    def test_the_swell_no_longer_lifts_the_crowd(self):
        cheer = code('game/core/environment/cheer.lua')
        self.assertNotIn('p.crowd', cheer)
        self.assertIn('class~="fire"', cheer.replace(' ', ''))
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        for track in ('iron_chorus', 'razorline_riot'):
            self.assertNotIn('crowd', tracks[track]['atmosphere']['cheer'], track)
        presentation = code('game/core/audio/presentation.lua')
        self.assertIn('functionM.values(session,plain)', presentation.replace(' ', ''))
        self.assertIn('ifnotplainthen', presentation.replace(' ', ''))

    def test_every_track_has_a_profile_and_none_names_a_rhythm(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        for track in TRACKS:
            crowd = tracks[track]['atmosphere']['crowd']
            self.assertEqual(sorted(crowd['events']), ['final_lap', 'finish', 'go', 'landing', 'pass'], track)
            self.assertNotRegex(json.dumps(crowd), r'bpm|beat|tempo|rhythm|music|pulse|flicker')
        self.assertNotIn('crowd', tracks['default'].get('atmosphere', {}))

    def test_the_blocks_come_from_the_life_data_and_nothing_new_is_spawned(self):
        """The group reaction adds no model, no animation asset and no spawn site: the blocks are the `crowd-*` entries that life.lua already creates."""
        spawn = read('tools/riff_capacity/spawn.py')
        self.assertNotIn('crowd.lua', spawn)
        self.assertNotIn('factory.create', code('game/core/environment/crowd.lua'))

    def test_the_people_have_a_shader_of_their_own(self):
        """Every `crowd-*` model of a track carries the person of every vertex (TEXCOORD_0, tools/asset_import/crowd_build.py) and is drawn with game/render/crowd.material, which leaves the stand still."""
        presentation = json.loads(read('assets/presentation.json'))
        shader = read('game/render/crowd.vp')
        for name in ('crowd_clock', 'crowd_kart', 'crowd_react', 'crowd_share', 'texcoord0'):
            self.assertIn(name, shader)
        used = set()
        for path in ('', 'razorline_riot/', 'cathedral_of_ash/', 'machine_reign/', 'frostfire_run/'):
            used |= {e['asset'] for e in json.loads(read(f'game/worlds/metal/{path}life.json')) if e['asset'].startswith('crowd-')}
        for name in sorted(used):
            self.assertEqual(presentation[name].get('material'), '/game/render/crowd.material', name)
            primitive = GLB(ROOT / presentation[name]['model']).doc['meshes'][0]['primitives'][0]
            self.assertIn('TEXCOORD_0', primitive['attributes'], name)
        for track, path in (('iron_chorus', 'game/worlds/metal/life.json'), ('razorline_riot', 'game/worlds/metal/razorline_riot/life.json'), ('cathedral_of_ash', 'game/worlds/metal/cathedral_of_ash/life.json'),
                            ('machine_reign', 'game/worlds/metal/machine_reign/life.json'), ('frostfire_run', 'game/worlds/metal/frostfire_run/life.json')):
            life = json.loads(read(path))
            self.assertGreaterEqual(sum(1 for e in life if str(e.get('asset', '')).startswith('crowd-')), 4, track)


if __name__ == '__main__':
    unittest.main()
