"""The Frostfire Run snowdrift layer (modelled in the live Blender session, placements in docs/reports/frostfire-snowdrift-plan.json) is visual only and has no collider, so it must never stand
where a kart can reach it: every vertex lies beyond the barrier line, clear of every route, the pit lane and the rest of the lap; the glTF is a sound static
mesh with the project's palette contract (one `Surface` material, COLOR_0 with alpha 1 = matte); and it is registered like every other environment asset.
"""
import json, math, struct, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/frostfire_run/track.json').read_text())
STRIPS = ('ff-snowdrift-fang', 'ff-snowdrift-split', 'ff-snowdrift-valhalla')
BARRIER_LINE = 4.2            # metres beyond the road edge where the barriers stand
CLEARANCE = 7.0               # a drift starts at least this far beyond the road edge (the existing snow banks reach 7.7 m but are low and behind the barrier too)
ROUTE_CLEARANCE = 8.0


def read_glb(path):
    data = path.read_bytes()
    magic, version, length = struct.unpack('<III', data[:12])
    assert magic == 0x46546C67 and version == 2 and length == len(data)
    jl, _ = struct.unpack('<II', data[12:20])
    doc = json.loads(data[20:20 + jl])
    bl, _ = struct.unpack('<II', data[20 + jl:28 + jl])
    return doc, data[28 + jl:28 + jl + bl]


def accessor(doc, blob, index):
    acc = doc['accessors'][index]
    view = doc['bufferViews'][acc['bufferView']]
    fmt = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[acc['type']]
    start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
    code = {5126: 'f', 5123: 'H', 5125: 'I'}[acc['componentType']]
    size = struct.calcsize('<' + code)
    stride = view.get('byteStride') or size * fmt
    scale = {'H': 65535.0, 'B': 255.0}.get(code, 1.0) if acc.get('normalized') else 1.0
    out = []
    for i in range(acc['count']):
        out.append(tuple(v / scale for v in struct.unpack_from('<%d%s' % (fmt, code), blob, start + i * stride)))
    return out


def segment_distance(px, pz, ax, az, bx, bz):
    dx, dz = bx - ax, bz - az
    length = dx * dx + dz * dz
    u = 0 if length == 0 else max(0, min(1, ((px - ax) * dx + (pz - az) * dz) / length))
    return math.hypot(px - ax - dx * u, pz - az - dz * u)


class Snowdrifts(unittest.TestCase):
    def meshes(self):
        for name in STRIPS:
            doc, blob = read_glb(ROOT / 'assets/processed/metal' / (name + '.glb'))
            prim = doc['meshes'][0]['primitives'][0]
            yield name, doc, blob, accessor(doc, blob, prim['attributes']['POSITION']), accessor(doc, blob, prim['attributes']['COLOR_0']), accessor(doc, blob, prim['indices'])

    def test_structure_and_palette(self):
        for name, doc, blob, positions, colors, indices in self.meshes():
            self.assertEqual(len(doc['meshes']), 1, name)
            self.assertEqual([m['name'] for m in doc['materials']], ['Surface'], name + ': exactly one material called Surface')
            self.assertEqual(len(indices) % 3, 0)
            self.assertLess(max(i[0] for i in indices), len(positions), name + ': valid indices')
            self.assertTrue(all(math.isfinite(c) for p in positions for c in p), name + ': finite positions')
            self.assertTrue(all(abs(c[3] - 1.0) < 1e-6 for c in colors), name + ': alpha 1 is the matte surface code, never transparency')
            self.assertTrue(all(0.3 <= min(c[:3]) and max(c[:3]) <= 1.0 for c in colors), name + ': a cool snow palette')
            self.assertGreater(len(indices) // 3, 200, name)
            self.assertLess(len(indices) // 3, 6000, name + ': a static strip, not a scene')
            self.assertEqual(doc.get('skins'), None)
            self.assertEqual(doc.get('animations'), None)

    def test_nothing_reaches_a_kart(self):
        points = TRACK['points']
        n = len(points)
        routes = [(r['width'] / 2, [(q['x'], q['z']) for q in r['points']]) for r in TRACK.get('shortcuts', [])]
        pit = [(q['x'], q['z']) for q in (TRACK.get('pitlane') or {}).get('points', [])]
        for name, doc, blob, positions, colors, indices in self.meshes():
            worst_road, worst_route, worst_pit = 1e9, 1e9, 1e9
            for (x, y, z) in positions:
                best = 1e9
                for i, p in enumerate(points):
                    q = points[(i + 1) % n]
                    d = segment_distance(x, z, p['x'], p['z'], q['x'], q['z']) - p['width'] / 2
                    best = min(best, d)
                worst_road = min(worst_road, best)
                for width, poly in routes:
                    for a, b in zip(poly, poly[1:]):
                        worst_route = min(worst_route, segment_distance(x, z, a[0], a[1], b[0], b[1]) - width / 2)
                for a, b in zip(pit, pit[1:]):
                    worst_pit = min(worst_pit, segment_distance(x, z, a[0], a[1], b[0], b[1]))
            self.assertGreaterEqual(worst_road, CLEARANCE, '%s: a drift reaches %.1f m from the road edge (barriers stand at %.1f)' % (name, worst_road, BARRIER_LINE))
            self.assertGreaterEqual(worst_route, ROUTE_CLEARANCE, '%s: a drift reaches %.1f m from a route' % (name, worst_route))
            self.assertGreaterEqual(worst_pit, 12.0, '%s: a drift reaches %.1f m from the pit lane' % (name, worst_pit))

    def test_the_height_follows_the_road(self):
        points = TRACK['points']
        for name, doc, blob, positions, colors, indices in self.meshes():
            for (x, y, z) in positions[::7]:
                near = min(points, key=lambda p: (p['x'] - x) ** 2 + (p['z'] - z) ** 2)
                self.assertLess(y - near.get('y', 0), 4.0, '%s: nothing towers above the road beside it' % name)
                self.assertGreater(y - near.get('y', 0), -2.0, '%s: buried below the ground only by the burial depth and the grade along the drift' % name)

    def test_every_drift_stands_at_the_height_of_its_road_node(self):
        plan = json.loads((ROOT / 'docs/reports/frostfire-snowdrift-plan.json').read_text())
        for name, doc, blob, positions, colors, indices in self.meshes():
            foot = {}
            for (x, y, z) in positions:
                k = min(range(len(plan[name])), key=lambda j: (x - plan[name][j]['x']) ** 2 + (z - plan[name][j]['z']) ** 2)
                foot[k] = min(foot.get(k, 1e9), y)
            for k, drift in enumerate(plan[name]):
                road = TRACK['points'][drift['node'] - 1].get('y', 0)
                message = '%s node %d: run tools/asset_import/snowdrift_plan.py --follow-road after a change of the road heights' % (name, drift['node'])
                self.assertAlmostEqual(drift['y'], road, delta=.02, msg=message)
                self.assertAlmostEqual(foot[k], road - .55, delta=.1, msg=message)          # every drift is sunk 55 cm into the ground

    def test_registered_and_placed(self):
        registry = json.loads((ROOT / 'assets/presentation.json').read_text())
        life = json.loads((ROOT / 'game/worlds/metal/frostfire_run/life.json').read_text())
        placed = {e['asset']: e for e in life}
        for name in STRIPS:
            self.assertEqual(registry[name]['track'], 'frostfire_run')
            self.assertEqual(registry[name]['model'], 'assets/processed/metal/%s.glb' % name)
            self.assertIn(name, placed)
            self.assertEqual(placed[name]['position'], [0, 0, 0], 'a strip is modelled in world coordinates')
            self.assertNotIn('environment_animation', placed[name], 'static scenery')
            self.assertTrue((ROOT / 'game/content/environment' / (name + '.model')).is_file())

    def test_plan_exists(self):
        plan = json.loads((ROOT / 'docs/reports/frostfire-snowdrift-plan.json').read_text())
        self.assertEqual(set(plan), set(STRIPS))


if __name__ == '__main__':
    unittest.main()
