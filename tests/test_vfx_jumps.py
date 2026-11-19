"""Sprint 3 / AP-10: the take-off and touch-down puffs are decoration. These source guards pin what the Lua test (tests/vfx_jumps.lua) cannot see: where the events come from, that the audio never hears
a puff, that nothing of the race can read it back, that no object is created and that the flight is untouched."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_vfx_events import emit_sites  # noqa: E402


def read(path):
    return (ROOT / path).read_text()


class VfxJumps(unittest.TestCase):
    def test_the_events_the_puffs_listen_to_are_really_emitted(self):
        """jumps.lua listens to exactly `jump` and `land`; each has an emit site in the game (no invented source), and `jump` is emitted by the ramp trigger of the race runtime."""
        source = read('game/core/feedback/jumps.lua')
        listened = sorted(set(re.findall(r'events\.on\(session\.bus,"(\w+)"', source)))
        self.assertEqual(listened, ['jump', 'land'])
        sites = emit_sites()
        for name in listened:
            self.assertIn(name, sites, '%s is never emitted' % name)
        runtime = read('game/main/runtime.lua')
        self.assertRegex(runtime, r'events\.emit\(session\.bus,"jump",\{driver_id=i,ramp_id=ramp\.id\}\)')

    def test_the_audio_never_hears_a_puff(self):
        """The squeal of the tyres reads smoke_front / smoke_rear (game/core/audio/tyres.lua): a puff has its own envelopes, and nothing of the audio mentions them."""
        for path in (ROOT / 'game/core/audio').rglob('*.lua'):
            self.assertNotIn('puff', path.read_text(), str(path))
        tyres = read('game/core/racers/tyres.lua')
        for line in tyres.splitlines():
            if re.search(r't\.(smoke_front|smoke_rear|brake_rear|drift_smoke)\s*=', line) and 'puff' in line:
                self.fail('a puff writes into an envelope the audio reads: ' + line.strip())

    def test_nothing_of_the_race_reads_the_puffs_and_the_consumer_writes_only_through_tyres_puff(self):
        """jumps.lua writes nothing but the cosmetic tyre state through tyres.puff (no emit, no kart field, no race state); no module of the race reads a puff field."""
        source = read('game/core/feedback/jumps.lua')
        code = '\n'.join(line.split('--')[0] for line in source.splitlines())
        self.assertNotRegex(code, r'events\.emit')
        self.assertNotRegex(code, r'\bk\.\w+\s*=[^=]')
        self.assertNotRegex(code, r'(?m)(^|[\s;])session\.(race|karts|track)[\w\.\[\]]*\s*=(?!=)')
        self.assertEqual(code.count('tyres.puff('), 1)
        field = re.compile(r'puff_(front|rear|dust|hold|in|air)\b|tyres\.puff\b|\bM\.puff\b')
        readers = [p for p in (ROOT / 'game').rglob('*.lua') if field.search(p.read_text())]
        names = sorted(str(p.relative_to(ROOT)) for p in readers)
        self.assertEqual(names, ['game/core/feedback/jumps.lua', 'game/core/racers/tyres.lua', 'game/main/devcap.lua', 'game/render/tyre_smoke.lua'],
                         'only the tyre state, its renderer, the consumer and the development census (read only, tests/test_vfx_priority.py) know a puff field')
        smoke = read('game/render/tyre_smoke.lua')
        self.assertIn('puff_hold', smoke)

    def test_the_puffs_create_no_object_and_take_no_random_number_of_the_race(self):
        source = read('game/core/feedback/jumps.lua')
        self.assertNotIn('factory.create', source)
        self.assertNotRegex(source, r'math\.random|\brandom\(')
        feedback = ROOT / 'game/core/feedback'
        creates = {p.name: len(re.findall(r'factory\.create', p.read_text())) for p in feedback.glob('*.lua')}
        self.assertEqual({k: v for k, v in creates.items() if v}, {'effects.lua': 1}, 'the pool is still the only object source')

    def test_every_material_has_a_puff_class_and_the_profiles_exist(self):
        data = json.loads(read('game/content/foundation/vfx.json'))
        material = read('game/core/track/material.lua')
        classes = re.search(r'M\.ASPHALT,M\.PIT,M\.ROUTE,M\.METAL,M\.KERB,M\.DECK,M\.GROUND="([^"]+)","([^"]+)","([^"]+)","([^"]+)","([^"]+)","([^"]+)","([^"]+)"', material)
        self.assertIsNotNone(classes)
        self.assertEqual(sorted(data['jumps']['contact']), sorted(classes.groups()))
        for kind in ('jump_takeoff', 'landing'):
            self.assertIn(kind, data['profiles'])
            self.assertNotEqual(data['profiles'][kind]['source']['type'], 'none')
        for value in data['jumps']['contact'].values():
            self.assertIn(value, ('smoke', 'dust', 'none'))

    def test_the_jump_itself_is_untouched(self):
        """The flight: the controller's landing code and the ramp trigger are the same lines as ever (the puffs only listen)."""
        controller = read('game/core/kart/controller.lua')
        for line in ('emit("land", {airtime=k.airtime,impact_speed=impact_speed})',
                     'local impact_speed=math.max(0,-k.vy)',
                     'k.vy, k.grounded = t.jump_impulse, false'):
            self.assertIn(line, controller)
        runtime = read('game/main/runtime.lua')
        self.assertIn('kart.vy,kart.grounded,kart.ramp=ramp.impulse,false,ramp.id', runtime)


if __name__ == '__main__':
    unittest.main()
