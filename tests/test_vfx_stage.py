"""Sprint 3 / AP-18: stage light and banners are visual and answer the race, never the music. These source guards pin what the Lua test (tests/vfx_stage.lua) cannot see: that the swell and the pass detection
read no audio, no beat, no tempo and no clock, write nothing into the race, that the tribunes and the swell use the ONE definition of a pass, that only banners get the flutter, that no object is spawned,
and that the cloth lengths the clearance test assumes are the models' own."""
import json
import re
import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']


def read(path):
    return (ROOT / path).read_text()


def code(path):
    return '\n'.join(line.split('--')[0] for line in read(path).splitlines())


def glb_extent_x(path):
    data = (ROOT / path).read_bytes()
    n = struct.unpack('<I', data[12:16])[0]
    doc = json.loads(data[20:20 + n])
    return max(doc['accessors'][p['attributes']['POSITION']]['max'][0] for m in doc['meshes'] for p in m['primitives'])


class VfxStage(unittest.TestCase):
    def test_nothing_reads_audio_a_beat_a_tempo_or_a_clock(self):
        for path in ('game/core/environment/cheer.lua', 'game/core/environment/passes.lua'):
            source = code(path)
            for forbidden in ('audio', 'beat', 'bpm', 'music', 'clock', 'events.', 'math.random', 'RR_EV'):
                self.assertNotIn(forbidden, source, '%s: %s' % (path, forbidden))
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        for track in TRACKS:
            text = json.dumps(tracks[track]['atmosphere']['cheer'])
            self.assertNotRegex(text, r'bpm|beat|tempo|rhythm|music|audio', track)

    def test_passes_reads_the_race_and_writes_only_its_own_tables(self):
        source = code('game/core/environment/passes.lua')
        self.assertEqual(re.findall(r'\b(?:session|race|k|kj|d|dj)\.[\w\.\[\]]+\s*=(?!=)', source), [], 'nothing of the race or a kart is written')
        self.assertNotIn('factory.', source)
        self.assertNotIn('go.', source)

    def test_the_tribunes_and_the_swell_use_one_definition_of_a_pass(self):
        crowd = code('game/core/environment/crowd.lua')
        cheer = code('game/core/environment/cheer.lua')
        self.assertIn('passes.step(', crowd)
        self.assertIn('passes.step(', cheer)
        for name in ('local function pass', 'local function snapshot', 'local function in_pit'):
            self.assertNotIn(name, crowd, 'the crowd no longer carries its own copy: ' + name)
        self.assertEqual(len(re.findall(r'local function (?:pass|snapshot|in_pit)', read('game/core/environment/passes.lua'))), 2, 'snapshot and in_pit live in passes.lua (the pass itself is M.step)')

    def test_only_banners_get_the_flutter_and_nothing_new_is_spawned(self):
        life = code('game/core/environment/life.lua').replace(' ', '')
        self.assertIn('native.step(item,paused,e,session.world.music.bpm,decorativeandflashor1)', life)
        self.assertIn('ifitem.banneranditem.pivotthenflutter_sway(item,flutter,state.time)end', life)
        self.assertIn('functionM.banner(asset)returnasset~=nilandasset:find("%-flag%-")~=nilend', life)
        self.assertIn('banner=M.banner(entry.asset)', life)
        self.assertIn('elseifitem.class=="crowd"then', life, 'a crowd terrace has its own branch: its people move in the shader, the terrace itself never does')
        self.assertIn('light(item,entry.group=="solo"andcrowd_soloorcrowd_energy,', life, 'and it never takes the swell')
        self.assertIn('locale=entry.group=="solo"andsoloorenergy', life, 'everything else does')
        self.assertEqual(len(re.findall(r'factory\.create', life)), 3, 'life.lua keeps its three create calls: the banners are existing objects')
        native = code('game/core/environment/native_animation.lua')
        self.assertNotIn('flutter', native, 'the native sweep is not touched by the flutter: the banner sways on its pivot')
        self.assertIn('follows_energy', native, 'an entry without a music gain is not restarted by the energy')
        # the dev probe is the only reader of `go.get` in life.lua and it is not called unless devcap sets it
        self.assertIn('ifM.sway_probethenM.sway_probe(state,session)end', life)

    def test_the_swell_is_not_a_banner_only_thing_and_the_profile_has_the_new_keys_where_they_belong(self):
        tracks = json.loads(read('game/content/foundation/vfx.json'))['tracks']
        with_banner = sorted(t for t in TRACKS if 'banner' in tracks[t]['atmosphere']['cheer'])
        self.assertEqual(with_banner, ['cathedral_of_ash', 'frostfire_run', 'razorline_riot'], 'Iron Chorus and Thunderforge have no banners')
        for track in TRACKS:
            self.assertIn('pass', tracks[track]['atmosphere']['cheer'], track)
            self.assertIn('pass_cooldown', tracks[track]['atmosphere']['cheer'], track)

    def test_the_cloth_lengths_of_the_clearance_test_are_the_models_own(self):
        self.assertAlmostEqual(glb_extent_x('assets/processed/metal/cath-flag-a.glb'), 2.62, delta=.01)
        self.assertAlmostEqual(glb_extent_x('assets/processed/metal/cath-flag-b.glb'), 2.62, delta=.01)
        self.assertAlmostEqual(glb_extent_x('assets/processed/metal/ff-flag-a.glb'), 3.72, delta=.01)
        self.assertAlmostEqual(glb_extent_x('assets/processed/metal/ff-flag-b.glb'), 3.72, delta=.01)
        generator = read('tools/asset_import/tracks/razorline_dress_life.py')
        self.assertIn("'riot-flag-a': (3.0, .4)", generator)
        self.assertIn("'riot-flag-b': (3.0, .4)", generator)
        lua = read('tests/vfx_stage.lua')
        for asset, length in (('cath-flag-a', '2.62'), ('ff-flag-b', '3.72'), ('riot-flag-a', '3.0')):
            self.assertIn('["%s"]=%s' % (asset, length), lua)


if __name__ == '__main__':
    unittest.main()
