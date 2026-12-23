"""Final track polish: road wear, crowd terraces, flags, marshal posts and the pit lane floor.

These are generated-content checks on the checked-in track.json / life.json of every registry track (no Blender, no engine):
- the wear decals (tools/blender/circuit_wear.py) are deterministic, stay on the road and off pads, ramps, route mouths, the pit lane and painted zones;
- every crowd terrace and flag stands clear of the road, the shortcut routes and the pit lane (spectators never stand where a kart can drive);
- every new life asset is registered, scoped to its own track and within the model-component budget;
- the pit lane floor is painted in the racing asphalt (no seam at the mouth).
"""
import json, math, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
sys.path.insert(0, str(ROOT / 'tools/blender'))
import track_paths                                                            # noqa: E402
import circuit_wear                                                           # noqa: E402
import ghost_colliders                                                        # noqa: E402
from track_geometry import main_distance, pit_clearance                       # noqa: E402

CROWD_ASSETS = ('crowd-cath-', 'crowd-tf-', 'crowd-ff-')
FLAG_ASSETS = ('cath-flag-', 'ff-flag-', 'tf-windsock')
BARRIER_CLEARANCE = 2.5       # a terrace centre lies at least this far beyond the barrier line (plus half its depth)


def tracks():
    out = []
    for entry in track_paths.registry():
        paths = track_paths.TrackPaths(entry)
        out.append((entry['id'], json.loads((ROOT / paths.track_json).read_text()), json.loads((ROOT / paths.life_json).read_text())))
    return out


class Recorder:
    def __init__(self):
        self.calls = []

    def __call__(self, name, x, y, z, w, h, d, color, yaw=0, pitch=0):
        self.calls.append((name, x, y, z, w, h, d, color, yaw))


class WearTests(unittest.TestCase):
    def test_wear_is_deterministic_and_present(self):
        for tid, track, _ in tracks():
            a, b = Recorder(), Recorder()
            circuit_wear.wear(track, a)
            circuit_wear.wear(track, b)
            self.assertEqual(a.calls, b.calls, tid + ': wear must be deterministic')
            kinds = {c[0] for c in a.calls}
            self.assertIn('tyre-apex', kinds, tid + ': a lap with bends gets tyre marks')
            self.assertGreater(len(a.calls), 100, tid)
            self.assertLess(len(a.calls), 1500, tid + ': wear must stay a light touch')

    def test_decals_lie_on_the_road(self):
        for tid, track, _ in tracks():
            rec = Recorder()
            circuit_wear.wear(track, rec)
            half = track['width'] / 2
            for name, x, y, z, w, h, d, color, yaw in rec.calls:
                if name in ('gravel', 'dirt-spill'):
                    continue                                           # these reach over the road edge on purpose
                self.assertLess(main_distance(track, x, z), 1.5, f'{tid}: {name} at {x:.1f},{z:.1f} is off the asphalt')

    def test_blocked_nodes_stay_clean(self):
        for tid, track, _ in tracks():
            blocked = circuit_wear.blocked_nodes(track)
            self.assertTrue(blocked, tid)
            for pad in track.get('boost_pads', []):
                self.assertIn(pad['node'], blocked, tid + ': boost pads keep their own markings')
            for route in track.get('shortcuts', []):
                self.assertIn(route['node'], blocked, tid + ': route mouths stay clean')
            for ramp in track.get('ramps', []):
                if 'node' in ramp:
                    self.assertIn(ramp['node'], blocked, tid + ': ramps stay clean')
            pit = track.get('pitlane')
            if pit:
                self.assertIn(pit['entry_node'], blocked, tid + ': the pit lane mouth stays clean')

    def test_pit_lane_is_painted_in_racing_asphalt(self):
        source = (ROOT / 'tools/blender/circuit_features.py').read_text()
        self.assertIn("color('asphalt'", source)
        self.assertNotIn('pit_asphalt', source, 'the pit lane floor must not use its own asphalt colour (a seam at the mouth)')
        for _, track, _ in tracks():
            self.assertNotIn('pit_asphalt', track['palette'])

    def test_wear_skip_zones_exist(self):
        for tid, track, _ in tracks():
            zones = {z['id'] for z in track['art_zones']}
            for zone in track['palette'].get('wear_skip', []):
                self.assertIn(zone, zones, tid)


class RoadMarkTests(unittest.TestCase):
    """Boost pads and landing zones are painted on the road. Until the rework package after Sprint 6 C03-T16 they were drawn at a fixed height of 2-9 cm: on a raised road the landing zones of
    Iron Chorus, Machine Reign and Frostfire Run and 13 plain boost pads of four tracks lay up to 30 m below the asphalt, where no driver ever saw them."""
    @staticmethod
    def marks(draw, *args):
        import types
        out = []

        def cube(name, x, y, z, w, h, d, color, yaw=0, pitch=0):
            item = types.SimpleNamespace(name=name, x=x, y=y, z=z, w=w, h=h, d=d, rotation_euler=(pitch, 0, yaw))
            out.append(item)
            return item
        draw(*args, cube)
        return out

    def road_under(self, track, x, z, near):
        """Height of the road below a point: the segment around node `near` whose axis passes closest."""
        points, best = track['points'], (math.inf, 0)
        for k in range(near - 3, near + 16):
            a, b = points[k % len(points)], points[(k + 1) % len(points)]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
            best = min(best, (math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u), a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u))
        return best[1]

    def check_on_the_road(self, tid, track, item, near):
        """The top of every mark is above the asphalt at its four corners and in its middle, and nowhere more than 16 cm over it. Blender axes: x east, y south, z up."""
        rx, ry, rz = item.rotation_euler
        cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
        for side, ahead in ((0, 0), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            px, py, pz = side * item.w / 2, -ahead * item.d / 2, item.h / 2       # the cube's local depth runs along -y
            py, pz = cx * py - sx * pz, sx * py + cx * pz
            px, pz = cy * px + sy * pz, -sy * px + cy * pz
            px, py = cz * px - sz * py, sz * px + cz * py
            x, z = item.x + px, item.z - py
            over = item.y + pz - self.road_under(track, x, z, near)
            self.assertTrue(.005 < over < .16, f'{tid}: {item.name} lies {over:.3f} m over the road at node {near} (corner {side}, {ahead})')

    def test_boost_pads_lie_on_the_road(self):
        import circuit_features
        for tid, track, _ in tracks():
            for pad in track['boost_pads']:
                items = self.marks(circuit_features.boost_pad, track, pad)
                self.assertGreaterEqual(len(items), 5, tid)
                for item in items:
                    self.check_on_the_road(tid, track, item, pad['node'])

    def test_no_plate_lies_in_another(self):
        """A plain pad next to an ember pad or a perfect landing zone is painted narrower instead of through it, and stays inside the radius in which it boosts."""
        import circuit_features
        narrow = set()
        for tid, track, _ in tracks():
            plates = []
            for pad in track['boost_pads']:
                plate = self.marks(circuit_features.boost_pad, track, pad)[0]
                plates.append((pad['id'], plate.x, plate.z, plate.w, plate.d, plate.rotation_euler[2]))
                if not (pad.get('kind') or pad.get('length')):
                    x, z, _ = circuit_features.node_frame(track, pad['node'], 0, pad.get('offset', 0))
                    self.assertLessEqual(math.hypot(plate.x - x, plate.z - z) + plate.w / 2, pad['radius'], tid + ' ' + pad['id'])
                    self.assertGreater(plate.w, 4.5, tid + ' ' + pad['id'])
                    narrow |= {pad['id']} if plate.w < 6.99 else set()
            for zone in track['landing_zones']:
                if zone['boost_strength'] > 0:
                    x, z, yaw = circuit_features.node_frame(track, zone['node'], (zone['start'] + zone['finish']) / 2, zone['offset'])
                    plates.append((zone['id'], x, z, zone['width'], zone['finish'] - zone['start'], yaw))
            for i, (a, ax, az, aw, ad, yaw) in enumerate(plates):
                for b, bx, bz, bw, bd, _ in plates[i + 1:]:
                    dx, dz = bx - ax, bz - az
                    ahead, side = abs(dx * math.sin(yaw) + dz * math.cos(yaw)), abs(dx * math.cos(yaw) - dz * math.sin(yaw))
                    self.assertFalse(ahead < (ad + bd) / 2 and side < (aw + bw) / 2 - .02, f'{tid}: {a} is painted through {b}')
        self.assertEqual(narrow, {'flank_boost', 'maw_boost', 'leap_boost'})

    def test_landing_zones_lie_on_the_road(self):
        import circuit_features
        for tid, track, _ in tracks():
            items = self.marks(circuit_features.landing_strips, track)
            if any(l['id'].startswith('landing_mark') for l in track['landmarks']):
                self.assertEqual(items, [], tid + ': landing models of its own, no second paint below them')
                continue
            self.assertGreaterEqual(len(items), 11, tid + ': a plate, eight chevron bars and two bounds')
            node = track['landing_zones'][0]['node']
            for item in items:
                self.check_on_the_road(tid, track, item, node)


class SolidPropTests(unittest.TestCase):
    def test_no_solid_prop_stands_in_the_way_without_collision(self):
        """The ghost-object rule: a big solid prop (flame tower, press frame, gate leg, crystal) that reaches a metre inside the barrier line has collision boxes."""
        for tid, track, _ in tracks():
            for item in track['landmarks']:
                name = Path(item.get('asset', '')).stem
                if name not in ghost_colliders.SOLID or item.get('collision_boxes'):
                    continue
                p, yaw = item['position'], item['yaw']
                s, c = math.sin(yaw), math.cos(yaw)
                for _, bx, bz, w, d in ghost_colliders.local_boxes(item):
                    wx, wz = p['x'] + c * bx + s * bz, p['z'] - s * bx + c * bz
                    if ghost_colliders.on_asphalt(track, wx, wz, w, d, yaw):
                        continue                                   # a prop on the asphalt is a placement defect, listed by test_no_solid_prop_on_the_road
                    self.assertFalse(ghost_colliders.in_the_way(track, wx, wz, w, d, yaw), f"{tid}: {item['id']} ({name}) stands in the way and has no collision")

    def test_no_solid_prop_on_the_road(self):
        """The other half of the rule: a big solid prop must not stand ON the asphalt (it would be a ghost in the racing line or, with collision, an obstacle)."""
        for tid, track, _ in tracks():
            for item in track['landmarks']:
                name = Path(item.get('asset', '')).stem
                if name not in ghost_colliders.SOLID or name in ('forge-press-frame', 'razor-press-frame', 'cath-arch-gate-a', 'cath-arch-gate-b', 'cath-start-gantry'):
                    continue                                       # frames and gates span the road: only their legs matter, and those are the boxes
                p, yaw = item['position'], item['yaw']
                s, c = math.sin(yaw), math.cos(yaw)
                for _, bx, bz, w, d in ghost_colliders.local_boxes(item):
                    wx, wz = p['x'] + c * bx + s * bz, p['z'] - s * bx + c * bz
                    self.assertFalse(ghost_colliders.on_asphalt(track, wx, wz, w, d, yaw), f"{tid}: {item['id']} ({name}) stands on the asphalt")

    def test_collision_boxes_are_sane(self):
        for tid, track, _ in tracks():
            total = 0
            for item in track['landmarks']:
                for box in item.get('collision_boxes', []):
                    self.assertTrue(all(v > 0 for v in box['size']), f"{tid}: {item['id']} box {box['id']}")
                    self.assertLessEqual(box['size'][0], 14.0, f"{tid}: {item['id']} box {box['id']} is wider than any prop")
                    total += 1
            self.assertLess(total, 400, tid)


class PeopleTests(unittest.TestCase):
    def test_registered_and_scoped(self):
        catalog = json.loads((ROOT / 'assets/presentation.json').read_text())
        for name, item in catalog.items():
            if name.startswith(CROWD_ASSETS + FLAG_ASSETS):
                self.assertTrue(item.get('track'), name + ' must be scoped to its own race collection')
                self.assertTrue((ROOT / item['model']).is_file(), name)

    def test_terraces_and_flags_stand_clear(self):
        for tid, track, life in tracks():
            for e in life:
                if not e['asset'].startswith(CROWD_ASSETS + FLAG_ASSETS):
                    continue
                x, _, z = e['position']
                ahead = main_distance(track, x, z)
                self.assertGreater(ahead, track['shoulder'] - .5, f"{tid}: {e['id']} stands inside the barrier line ({ahead:.1f} m from the road edge)")
                self.assertGreater(pit_clearance(track, x, z), 1.5, f"{tid}: {e['id']} stands in the pit lane footprint")
                for route in track.get('shortcuts', []):
                    for a, b in zip(route['points'], route['points'][1:]):
                        dx, dz = b['x'] - a['x'], b['z'] - a['z']
                        u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
                        self.assertGreater(math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u), route['width'] / 2 + .5, f"{tid}: {e['id']} stands on route {route['id']}")

    def test_crowd_animation_is_bounded(self):
        """A terrace bobs (a vertical oscillation); the Cathedral's terraces also jump (a taller oscillation) and rock from side to side (a small sweep about the vertical axis):
        every kind is bounded, nothing else moves a crowd."""
        for tid, _, life in tracks():
            for e in life:
                if e['asset'].startswith(CROWD_ASSETS):
                    c = e['environment_animation']
                    if (c['type'], c['axis']) == ('oscillate', 'y'):
                        self.assertLessEqual(c['amplitude'], .2, e['id'] + ': a terrace jumps at most 20 cm')
                    else:
                        self.assertEqual((c['type'], c['axis']), ('sweep', 'z'), e['id'] + ': a terrace bobs, jumps or rocks')
                        self.assertLessEqual(c['amplitude'], .06, e['id'] + ': a terrace rocks at most 3.4 degrees')

    def test_component_budget(self):
        limit = 320      # planning budget below game.project [model] max_count 416 (riff-capacity checks the real need); 256 -> 320 on 2026-12-14, see test_collision_audit MODEL_BUDGET
        for tid, track, life in tracks():
            self.assertLessEqual(len(life) + len(track['chunks']) + 12 * 6 + 18 + 8, limit, tid + ': model component budget')


if __name__ == '__main__':
    unittest.main()
