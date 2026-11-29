"""Sprint 3 / AP-09: the contact sparks are decoration. These source guards pin what the Lua test cannot see: where the events come from, that the pool is the only object source, and that nothing of the
race can read the sparks back."""
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_vfx_events import emit_sites  # noqa: E402


class VfxSparks(unittest.TestCase):
    def test_the_events_the_sparks_listen_to_are_really_emitted(self):
        """hits.lua listens to exactly these three events; each has an emit site in the game (no invented source)."""
        source = (ROOT / 'game/core/feedback/hits.lua').read_text()
        listened = sorted(set(re.findall(r'events\.on\(session\.bus,"(\w+)"', source)))
        self.assertEqual(listened, ['land', 'significant_collision', 'wall_contact'])
        sites = emit_sites()
        for name in listened:
            self.assertIn(name, sites, '%s is never emitted' % name)

    def test_every_spark_kind_has_a_gate_profile_and_a_threshold(self):
        data = json.loads((ROOT / 'game/content/foundation/vfx.json').read_text())
        for kind, spec in data['sparks']['kinds'].items():
            self.assertIn(kind, data['profiles'], kind)
            self.assertGreater(spec['min'], 0)
            self.assertLessEqual(spec['max_count'], 16)
        self.assertLessEqual(data['sparks']['life'][1], 0.5)

    def test_the_pool_is_the_only_object_source(self):
        """No new model component (the tightest capacity of the game): the feedback modules create objects only in effects.new, 18 by default, and hits.lua creates none."""
        feedback = ROOT / 'game/core/feedback'
        creates = {p.name: len(re.findall(r'factory\.create', p.read_text())) for p in feedback.glob('*.lua')}
        self.assertEqual({k: v for k, v in creates.items() if v}, {'effects.lua': 1})
        self.assertIn('size or 18', (feedback / 'effects.lua').read_text())

    def test_sparks_are_deterministic_and_never_touch_the_races_random_numbers(self):
        for name in ('hits.lua', 'effects.lua', 'gate.lua'):
            self.assertNotIn('math.random', (ROOT / 'game/core/feedback' / name).read_text(), name)
        self.assertNotIn('math.random', (ROOT / 'game/core/track/material.lua').read_text())

    def test_nothing_of_the_race_reads_the_sparks(self):
        """The simulation (kart, race, ai, pit, weather, rewind) never requires the spark modules: no way to feed a spark back into a rule."""
        for folder in ('kart', 'race', 'ai', 'pit', 'weather', 'rewind', 'track'):
            for path in sorted((ROOT / 'game/core' / folder).rglob('*')):
                if path.suffix not in ('.lua', '.script'):
                    continue
                text = path.read_text(errors='replace')
                self.assertNotIn('core.feedback', text, '%s reads the feedback modules' % path.relative_to(ROOT))

    def test_the_physics_script_only_gained_payload_fields(self):
        """game/core/kart/body.script (the Bullet response) carries the contact point and normal on its events for the sparks: the response itself is untouched. Every use of the new values is inside an
        emit payload, and the lines of the response are still there word for word."""
        source = (ROOT / 'game/core/kart/body.script').read_text()
        for line in ('local projection=vmath.dot(self.correction or vmath.vector3(),message.normal)',
                     'local depth=math.max(0,message.distance-projection)',
                     'local impact=math.max(0,-kart.vx*message.normal.x-kart.vz*message.normal.z)',
                     'local correction=message.normal*depth',
                     'self.correction=(self.correction or vmath.vector3())+correction',
                     'controller.contact(kart,message.normal.x,message.normal.z,depth,tuning)',
                     'go.set_position(vmath.vector3(kart.x,kart.y,kart.z))'):
            self.assertIn(line, source)
        uses = [n for n, line in enumerate(source.splitlines(), 1) if re.search(r'\bat\.[xyz]|\bn\.[xz]', line)]
        emits = [n for n, line in enumerate(source.splitlines(), 1) if 'px=at.x' in line]
        self.assertEqual(len(emits), 2, 'exactly the two wall events carry the contact data')
        self.assertEqual(sorted(set(uses) - set(emits)), [], 'the contact data is used nowhere else')
        self.assertIn('message.position or kart', source, 'a missing position can never break the response')

    def test_the_spark_load_for_the_cost_measurement_is_development_only(self):
        """racing.spark_load (game/main/devcap.lua) keeps the pool full for tools/vfx_spark_cost.py: it exists only behind a development switch, is nil in normal play, and only calls effects.burst."""
        devcap = (ROOT / 'game/main/devcap.lua').read_text()
        self.assertIn('cfg("spark_load","")', devcap)
        self.assertIn('if mode~="sparks" and mode~="chips" then return nil end', devcap)
        body = devcap[devcap.index('function M.spark_load('):devcap.index('local function sample(')]
        self.assertEqual(re.findall(r'feedback\.effects"\)\.(\w+)\(', body), ['burst'], 'the load only draws bursts, it reads and writes no race state')
        self.assertNotRegex(body, r'\b(step|bind|advance|spawn)\(')
        for forbidden in ('session.race.', 'karts[1].x=', 'events.emit', 'session.karts[1].v'):
            self.assertNotIn(forbidden + '=', body.replace(' ', ''), forbidden)
        boot = (ROOT / 'game/main/bootstrap.script').read_text()
        self.assertIn('self.spark_load=require("game.main.devcap").spark_load_new()', boot)
        self.assertIn('if self.spark_load then', boot)

    def test_the_barrier_rule_is_the_builders(self):
        """wall_hit stands the wall at width/2 + shoulder, minus half its 0.5 m: the builder's numbers."""
        geometry = (ROOT / 'tools/asset_import/track_geometry.py').read_text()
        self.assertIn("offset = sign * (g[0]['width'] / 2 + g[0]['shoulder'])", geometry)
        self.assertIn(".5, 1.5, length + .5", geometry)
        lua = (ROOT / 'game/core/track/material.lua').read_text()
        self.assertIn("(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25", lua)
        metal_props = (ROOT / 'tools/blender/metal_props.py').read_text()
        self.assertIn("'barrier-'+zone['style'] in kit", metal_props)


if __name__ == '__main__':
    unittest.main()
