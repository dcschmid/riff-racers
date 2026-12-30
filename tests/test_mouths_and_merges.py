"""Sprint 6 C03-T15: where the two cuts of Cathedral Circuit leave and rejoin the road.

Twelve engine races of the state before: 31 collisions of a kart coming out of a cut with a kart on the road (27 heavy), because both cuts come back on the outside of a bend and ran straight to the
centre of the road; seven hard wall hits at the ends of the Crypt Passage walls and six at the fallen column, all three standing up to 1.1 m on the asphalt. Now both lines end on the outer lane
of the road, no wall collider but a ramp stands on the asphalt, the lane on the asphalt is painted instead of kerbed, and a guide barrier closes the dead end beside each mouth. The checks read the generated data (track.json, circuit.collection).
Thunderforge (T04-T15) had the same two mistakes at its two corridors; its tests stand at the end of this file (the lanes themselves: tests/thunderforge_circuit.lua, tests/thunderforge_cuts.lua)."""
import json
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/blender')]
import circuit_masonry  # noqa: E402  (no Blender needed: the drawing helpers are passed in)
from tracks.cathedral_dress import mouth_guides  # noqa: E402

WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
TRACK = json.loads((WORLD / 'track.json').read_text())
NODES = TRACK['points']


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


def heading(p, q):
    return math.atan2(q['x'] - p['x'], q['z'] - p['z'])


def beside(x, z, near=None, track=TRACK):
    """(node, lateral right +, half width, heading of the road) of the nearest place of the road centre; `near` = look only around this node."""
    best, nodes = None, track['points']
    for i in range(len(nodes)) if near is None else [(near - 1 + k) % len(nodes) for k in range(-8, 9)]:
        a = nodes[i]
        b = nodes[(i + 1) % len(nodes)]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        d = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
        if best is None or d < best[0]:
            half = (a.get('width', track['width']) * (1 - u) + b.get('width', track['width']) * u) / 2
            best = (d, i + 1, math.copysign(d, (x - a['x']) * dz - (z - a['z']) * dx), half, math.atan2(dx, dz))
    return best[1:]


def wall_boxes(world=WORLD):
    """[(id, [(x, z)] outline points, bottom, top)] of every wall collider of the engine scene."""
    out = []
    number = r'([-0-9.e]+)'
    for line in (world / 'circuit.collection').read_text().splitlines():
        name = re.match(r'embedded_instances \{ id: "([^"]+)"', line)
        if not name or r'group: \\\"wall' not in line:
            continue
        size = [float(v) for v in re.findall(r'data: ' + number, line)[:3]]
        at = re.search(r'" position \{ x: ' + number + ' y: ' + number + ' z: ' + number, line)
        turn = re.search(r'rotation \{ x: ' + number + ' y: ' + number + ' z: ' + number + ' w: ' + number + r' \} \}', line)
        if not at or not turn or len(size) < 3:
            continue
        x, y, z = (float(v) for v in at.groups())
        yaw = 2 * math.atan2(float(turn[2]), float(turn[4]))
        c, s = math.cos(yaw), math.sin(yaw)
        edge = [(u, v) for u in (-1, 1) for v in (-1, -.75, -.5, -.25, 0, .25, .5, .75, 1)] + [(u, v) for u in (-.5, 0, .5) for v in (-1, 1)]
        out.append((name[1], [(x + c * u * size[0] + s * v * size[2], z - s * u * size[0] + c * v * size[2]) for u, v in edge], y - size[1], y + size[1]))
    return out


class MouthsAndMergesTest(unittest.TestCase):
    def test_the_cuts_rejoin_on_the_outer_lane(self):
        for name, side in (('cloister_cut', 1), ('broken_gallery', -1)):
            route = next(r for r in TRACK['shortcuts'] if r['id'] == name)
            points = route['points']
            for p in points[len(points) // 2:]:
                self.assertGreaterEqual(side * beside(p['x'], p['z'])[1], 4.2, name + ': behind its middle the line stays outside the lane of the road karts')
            node, lateral, half, road = beside(points[-1]['x'], points[-1]['z'])
            self.assertLessEqual(side * lateral, half - 1.2, name + ': ends with the whole kart on the asphalt')
            self.assertAlmostEqual(route['end_lane'], lateral, delta=.3, msg=name + ': the declared lane (validate.py) is where it ends')
            self.assertLess(abs(math.degrees(wrap(heading(points[-2], points[-1]) - road))), 20.0, name + ': no oblique merge')
            self.assertLessEqual(abs(node - route['exit_node']), 1, name + ': the exit node is the node the line ends beside (the AI compares the cut with the road up to it)')

    def test_no_wall_but_a_ramp_stands_on_the_asphalt(self):
        boxes = wall_boxes()
        self.assertGreater(len(boxes), 600, 'the wall colliders were found')
        for name, outline, bottom, top in boxes:
            middle, lateral, half, _road = beside(*(sum(v) / len(outline) for v in zip(*outline)))
            if name.startswith('ramp') or abs(lateral) > half + 12:
                continue
            for x, z in outline:
                node, lateral, half, _road = beside(x, z, middle)
                y = NODES[node - 1].get('y', 0)
                if bottom < y + 1.5 and top > y + .2:
                    self.assertGreaterEqual(abs(lateral), half, '%s stands on the asphalt at node %d' % (name, node))

    def test_nothing_raised_is_drawn_on_the_asphalt_where_a_cut_crosses_it(self):
        drawn = []

        def cube(name, x, y, z, w, h, d, *_rest):
            drawn.append((name, x, y + h / 2, z))
            return {}
        palette = TRACK['palette']
        circuit_masonry.corridor_floor(TRACK, cube, lambda name, default: palette.get(name, default))
        circuit_masonry.gallery(TRACK, cube, lambda name, default: palette.get(name, default))
        raised = [p for p in drawn if p[0] in ('corridor-kerb', 'gallery-kerb')]
        self.assertGreater(len(raised), 60)
        for name, x, _top, z in raised:
            node, lateral, half, _road = beside(x, z)
            self.assertGreater(abs(lateral), half, '%s on the asphalt at node %d' % (name, node))
        lines = [p for p in drawn if p[0] == 'route-line']
        for lo, hi in ((121, 126), (142, 146), (187, 191), (223, 227)):
            self.assertGreaterEqual(sum(lo <= beside(p[1], p[3])[0] <= hi for p in lines), 3, 'the lane is painted at nodes %d to %d' % (lo, hi))
        for name, x, top, z in lines:
            node, _lateral, _half, _road = beside(x, z)
            self.assertLess(top - NODES[node - 1].get('y', 0), .12, 'a painted line, node %d' % node)

    def test_a_guide_barrier_closes_the_dead_end_beside_each_mouth_of_the_passage(self):
        guides = mouth_guides(TRACK)
        placed = [l for l in TRACK['landmarks'] if l['id'].startswith('mouth_guide')]
        self.assertEqual(len(guides), 6)
        self.assertEqual(len(placed), len(guides))
        for landmark in placed:
            self.assertTrue(landmark.get('collision_boxes') or landmark.get('collision_box'), landmark['id'] + ': solid')
        for x, z, yaw, _length in guides:
            _node, lateral, half, road = beside(x, z)
            self.assertGreater(abs(lateral), half, 'beside the asphalt')
            self.assertLess(abs(math.degrees(wrap(yaw - road))), 25.0, 'a kart slides along it')


class ThunderforgeMergesTest(unittest.TestCase):
    WORLD = ROOT / 'game/worlds/metal/machine_reign'
    TRACK = json.loads((WORLD / 'track.json').read_text())

    def test_the_walls_of_the_corridors_end_at_the_edge_of_the_asphalt(self):
        """Until T04-T15 three wall pieces of the Anvil Passage and the Maintenance Tunnel stood up to .9 m on the road, on the side where the road karts run wide."""
        nodes, checked = self.TRACK['points'], 0
        boxes = wall_boxes(self.WORLD)
        self.assertGreater(len(boxes), 400, 'the wall colliders were found')
        for name, outline, bottom, top in boxes:
            middle, lateral, half, _road = beside(*(sum(v) / len(outline) for v in zip(*outline)), track=self.TRACK)
            if name.startswith('ramp') or abs(lateral) > half + 12:
                continue
            checked += 1
            for x, z in outline:
                node, lateral, half, _road = beside(x, z, middle, self.TRACK)
                y = nodes[node - 1].get('y', 0)
                if bottom < y + 1.5 and top > y + .2:
                    self.assertGreaterEqual(abs(lateral), half - .1, '%s stands on the asphalt at node %d' % (name, node))
        self.assertGreater(checked, 300)

    def test_nothing_raised_lies_on_the_asphalt(self):
        """The steel floor and its raised kerbs end at the edge of the asphalt, from there the lane is painted (`palette.merge_paint`). Before, they reached up to 21 m along the road and looked like an obstacle."""
        for name in ('furnace_cut', 'maintenance_cut'):
            route = next(r for r in self.TRACK['shortcuts'] if r['id'] == name)
            pieces, painted = [], []
            circuit_masonry.steel_corridor_floor(dict(self.TRACK, shortcuts=[route]), lambda part, x, y, z, w, h, d, *_: pieces.append((part, x, z, d)) or {}, lambda key, default: default)
            circuit_masonry.fork_marks(dict(self.TRACK, shortcuts=[route]), lambda part, x, y, z, *_: painted.append((x, z)) or {}, lambda key, default: default)
            self.assertGreater(len(pieces), 50, 'the floor was drawn')
            for part, x, z, length in pieces:
                if part in ('corridor-kerb', 'corridor-floor'):
                    self.assertGreaterEqual(circuit_masonry.main_distance(self.TRACK, x, z), 0, '%s of %s on the asphalt at %.1f %.1f' % (part, name, x, z))
            for end in (route['points'][0], route['points'][-1]):
                self.assertGreater(sum(math.hypot(x - end['x'], z - end['z']) < 14 for x, z in painted), 6, name + ': the lane is painted where it lies on the road')

    def test_the_corridors_rejoin_on_the_outer_lane(self):
        for name in ('furnace_cut', 'maintenance_cut'):
            route = next(r for r in self.TRACK['shortcuts'] if r['id'] == name)
            a, b = route['points'][-2:]
            node, lateral, half, road = beside(b['x'], b['z'], track=self.TRACK)
            self.assertAlmostEqual(route['end_lane'], lateral, delta=.3, msg=name)
            self.assertGreaterEqual(lateral, 3.4, name + ': outside the lane of the road karts')
            self.assertLessEqual(lateral + route['width'] / 2, half, name + ': on the asphalt')
            self.assertLess(abs(math.degrees(wrap(heading(a, b) - road))), 12.0, name + ': no oblique merge')
            self.assertLessEqual(abs(node - route['exit_node']), 1, name + ': the exit node is where the line ends')


if __name__ == '__main__':
    unittest.main()
