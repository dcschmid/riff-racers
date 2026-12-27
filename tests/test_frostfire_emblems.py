"""Sprint 6 F05-T02: no cross and no letter-like rune as an ornament on the Frostfire Run. The snow barrier, the towers and cloths of the start gate, the rune stones and the pillars of the Hellfire Leap carried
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

    def test_new_modules_have_one_surface_and_colour_codes(self):
        for name in ('ff-horn-frost', 'ff-horn-fire', 'ff-ember-wave'):
            data = (KIT / f'{name}.glb').read_bytes()
            doc = json.loads(data[20:20 + struct.unpack('<I', data[12:16])[0]])
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'])
            self.assertFalse(doc.get('images') or doc.get('textures') or doc.get('animations'))


if __name__ == '__main__':
    unittest.main()
