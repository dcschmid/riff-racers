"""Sprint 6 F05-T02: no cross and no letter-like rune as an ornament on the Frostfire Run. The snow barrier, the towers and cloths of the start gate, the rune stones and the pillars of the Frostfire Leap carried
glowing double crosses, the rune of two banners read as a Nordic cross. The marks of the track are the snowflake (frost) and the flame (fire) of the stands and the split of both. This file searches every
module the track places or animates with the cross search of the Cathedral Circuit, and looks at the three new modules: size, colour codes, a bell that faces the oncoming driver over its own barrier."""
import json
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from test_cathedral_emblems import crosses, parts                       # noqa: E402

WORLD = ROOT / 'game/worlds/metal/frostfire_run'
KIT = ROOT / 'assets/processed/metal'
ICE, EMBER = (.451, .823, 1.0), (1.0, .462, .159)


def glowing(path):
    """(low corner, high corner, colour 0..1) of the glowing parts of a module."""
    return [(low, high, tuple(c / 65535 for c in colour[:3])) for low, high, colour in parts(path) if colour[3] == 0]


def near(a, b):
    return all(abs(x - y) < .02 for x, y in zip(a, b))


class FrostfireEmblems(unittest.TestCase):
    def test_no_module_of_the_track_carries_a_cross(self):
        life = {ROOT / 'assets/processed/metal' / (e['asset'] + '.glb') for e in json.loads((WORLD / 'life.json').read_text())}
        used = {ROOT / l['asset'] for l in json.loads((WORLD / 'track.json').read_text())['landmarks']} | {p for p in life if p.exists()} | set(KIT.glob('ff-*.glb'))
        self.assertGreater(len(used), 130)
        found = {path.name: len(crosses(parts(path))) for path in sorted(used)}
        self.assertEqual({name: hit for name, hit in found.items() if hit}, {})

    def test_the_pennants_carry_lozenges_inside_the_cloth_and_no_bars(self):
        """F05-T16: a long and a short pale bar on red cloth read as a national flag, and the long one hung in the air in the notch of the swallowtail."""
        for name in ('ff-flag-a', 'ff-flag-b'):
            data = (KIT / (name + '.glb')).read_bytes()
            size = struct.unpack('<I', data[12:16])[0]
            j = json.loads(data[20:20 + size])
            prim = j['meshes'][0]['primitives'][0]

            def read(index, fmt):
                acc = j['accessors'][index]
                start = 28 + size + j['bufferViews'][acc['bufferView']].get('byteOffset', 0) + acc.get('byteOffset', 0)
                return list(struct.iter_unpack(fmt, data[start:start + acc['count'] * struct.calcsize(fmt)]))
            points, colours = read(prim['attributes']['POSITION'], '<3f'), read(prim['attributes']['COLOR_0'], '<4H')
            marks = [p for p, c in zip(points, colours) if c == (58982, 57671, 52428, 49151)]
            self.assertEqual(len(marks), 48)
            for box in (marks[:24], marks[24:]):
                left, right, low, high = min(p[0] for p in box), max(p[0] for p in box), min(p[1] for p in box), max(p[1] for p in box)
                corners = {(round(p[0], 3), round(p[1], 3)) for p in box}
                self.assertEqual(corners, {(round(x, 3), round(y, 3)) for x, y in ((left, (low + high) / 2), (right, (low + high) / 2), ((left + right) / 2, low), ((left + right) / 2, high))})
                self.assertTrue(left > .12 and right < 2.82 and low > 6.05 and high < 7.75, name)     # the cloth without its two tails

    def test_the_name_on_the_back_of_the_gate_stays_on_the_wall_beside_the_emblem(self):
        """F05-T16: it hung into the opening under the arch and showed as pale splinters, mirrored, to every driver on the grid. The wall is closed from y 30, the ring of the emblem ends at 6.6 m."""
        data = (KIT / 'ff-start-gate.glb').read_bytes()
        size = struct.unpack('<I', data[12:16])[0]
        j = json.loads(data[20:20 + size])
        prim = j['meshes'][0]['primitives'][0]

        def read(index, fmt):
            acc = j['accessors'][index]
            start = 28 + size + j['bufferViews'][acc['bufferView']].get('byteOffset', 0) + acc.get('byteOffset', 0)
            return list(struct.iter_unpack(fmt, data[start:start + acc['count'] * struct.calcsize(fmt)]))
        name = [p for p, c in zip(read(prim['attributes']['POSITION'], '<3f'), read(prim['attributes']['COLOR_0'], '<4H')) if min(c[:3]) > 45000 and c[3] == 0 and p[2] < -3.3 and 27.7 < p[1] < 38.3]
        self.assertGreater(len(name), 1000)
        self.assertTrue(all(p[1] > 30.5 and abs(p[0]) > 10.4 for p in name))

    def test_the_gate_keeps_frost_on_the_left_and_fire_on_the_right(self):
        gate = glowing(KIT / 'ff-start-gate.glb')                       # the gate faces the driver: model -x is the driver's left
        ice = [low for low, high, colour in gate if near(colour, ICE) and high[1] < 24]
        fire = [low for low, high, colour in gate if near(colour, EMBER) and high[1] < 24]
        self.assertTrue(len(ice) >= 24 and len(fire) >= 4)              # four snowflakes of six rays, four flames
        self.assertTrue(all(low[0] < 0 for low in ice) and all(low[0] > 0 for low in fire))

    def test_the_barrier_shows_the_split_of_ice_and_ember(self):
        marks = glowing(KIT / 'ff-barrier-b.glb')
        self.assertEqual((sum(near(c, ICE) for _, _, c in marks), sum(near(c, EMBER) for _, _, c in marks)), (6, 6))

    def test_the_horns_stand_on_their_plinth_and_open_toward_the_road(self):
        for name, side in (('ff-horn-frost', 1), ('ff-horn-fire', -1)):
            boxes = [(low, high) for low, high, _ in parts(KIT / f'{name}.glb')]
            low, high = [min(b[0][a] for b in boxes) for a in range(3)], [max(b[1][a] for b in boxes) for a in range(3)]
            self.assertAlmostEqual(low[1], 0, 2, f'{name} stands on the ground')
            self.assertTrue(16 < high[1] < 17)
            reach = high[0] if side > 0 else -low[0]
            self.assertTrue(6.5 < reach < 7.5, f'{name}: the bell reaches toward the road')
            bell = [b for b in boxes if (b[1][0] if side > 0 else -b[0][0]) > 4.0]
            self.assertTrue(bell and min(b[0][1] for b in bell) > 5, f'{name}: nothing hangs over the barrier below 5 m')

    def test_the_stage_is_split_like_the_track(self):
        found = list(parts(KIT / 'ff-dragon-stage.glb'))                 # F05-T03, seen from the front: model -x is the driver's left
        low, high = [min(b[0][a] for b in found) for a in range(3)], [max(b[1][a] for b in found) for a in range(3)]
        for got, want in zip(low + high, (-28.09, 0.0, -7.2, 28.09, 37.32, 9.62)):
            self.assertAlmostEqual(got, want, 1)                         # the footprint the clearance test in tests/frostfire_circuit.lua relies on
        glow = glowing(KIT / 'ff-dragon-stage.glb')
        ice, ember = [g for g in glow if g[2][2] > g[2][0]], [g for g in glow if g[2][0] > g[2][2]]
        self.assertTrue(len(ice) >= 20 and len(ember) >= 20)
        self.assertTrue(all(g[1][0] <= .01 for g in ice) and all(g[0][0] >= -.01 for g in ember))
        self.assertEqual([g for g in ember if g[0][0] > 14 and g[1][1] < 7], [])     # the outer basalt columns stay dark: from nodes 14 to 18 the red ice sign of the Fang bend stands right in front of them

    def test_the_hall_is_cold_outside_and_warm_inside(self):
        for name in ('ff-hall-a', 'ff-hall-b'):                          # F05-T04: the Thermal Hall on the driver's left. Toward the road only cold light, the radiators glow under the vault behind the seats
            glow = glowing(KIT / f'{name}.glb')
            front = [g for g in glow if g[1][2] > 4.3]
            self.assertTrue(len(front) >= 20 and all(c[2] > c[0] for _, _, c in front), name)
            warm = [g for g in glow if g[2][0] > g[2][2]]
            self.assertTrue(len(warm) >= 6 and all(g[1][2] < 3 for g in warm), name)
            found = [(low, high) for low, high, _ in parts(KIT / f'{name}.glb')]
            self.assertAlmostEqual(max(b[1][0] for b in found), 10.5, 1)     # the vaults meet at 21 m, the pitch of the row (tools/asset_import/tracks/frostfire_run_dress_stands.py)
            self.assertLess(max(b[1][2] for b in found), 5.8)
        self.assertTrue(all(c[0] > c[2] for _, _, c in glowing(KIT / 'ff-lookout.glb')))      # the lookouts stand on the right: fire
        self.assertTrue(all(c[2] > c[0] for _, _, c in glowing(KIT / 'ff-ice-crown.glb')))

    def test_new_modules_have_one_surface_and_colour_codes(self):
        for name in ('ff-horn-frost', 'ff-horn-fire', 'ff-ember-wave', 'ff-dragon-stage', 'ff-hall-a', 'ff-hall-b', 'ff-hall-end', 'ff-ice-crown', 'ff-lookout'):
            data = (KIT / f'{name}.glb').read_bytes()
            doc = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
            self.assertFalse(doc.get('images') or doc.get('textures') or doc.get('animations'))


if __name__ == '__main__':
    unittest.main()
