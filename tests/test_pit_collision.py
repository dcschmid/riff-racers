"""Collision matrix, boundary and respawn contract of the pit lane (Sprint 6 P08).

Static checks of the checked-in content (track.json, the generated circuit.collection, the prototypes of crew and props); the engine counterparts are
`./tools/defold collision-probe --track <id>` (barrier, openings, props), `./tools/defold pit-probe --track <id>` (lane runs, cut, reverse, recovery) and `./tools/defold smoke`.

  * the only solid things are the barrier ('wall' group, mask kart), the ramp bodies and the pit wall pieces; every slab of road and lane is 'ground' (a ray target, never a contact), and the
    kart (a sphere) collides with 'wall' alone: a crew figure, a tyre stack or a prop without a box cannot touch it;
  * every pit wall piece the lane's data describes has its box in the generated collection, every pit slab its ground slab;
  * decor and crew prototypes carry no collision component; a landmark box (nose piece, gantry pylon) keeps clear of the lane's middle;
  * the bay zone is closed towards the road, a respawn stands clear of every solid and faces along the lane.
"""
import copy, json, math, re, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import pitlane                                                                    # noqa: E402
import ghost_colliders                                                            # noqa: E402
from track_geometry import landmark_geometry, pit_road, pit_walls                                    # noqa: E402

TRACKS = {
    'iron_chorus': ('game/worlds/metal/track.json', 'game/worlds/metal/circuit.collection'),
    'razorline_riot': ('game/worlds/metal/razorline_riot/track.json', 'game/worlds/metal/razorline_riot/circuit.collection'),
    'cathedral_of_ash': ('game/worlds/metal/cathedral_of_ash/track.json', 'game/worlds/metal/cathedral_of_ash/circuit.collection'),
    'machine_reign': ('game/worlds/metal/machine_reign/track.json', 'game/worlds/metal/machine_reign/circuit.collection'),
    'frostfire_run': ('game/worlds/metal/frostfire_run/track.json', 'game/worlds/metal/frostfire_run/circuit.collection'),
}
MATRIX = {            # id prefix of an embedded collision object -> (group, masks)
    'deck': ('ground', {'kart', 'probe'}), 'pitroad': ('ground', {'kart', 'probe'}), 'ramp': ('ground', {'kart', 'probe'}), 'road': ('ground', {'kart', 'probe'}),
    'route': ('ground', {'kart', 'probe'}), 'terrain': ('ground', {'kart', 'probe'}), 'wall': ('wall', {'kart'}), 'rampbody': ('wall', {'kart'}),
}
INSTANCE = re.compile(r'embedded_instances \{ id: "(\w+?)\d*" data: "((?:[^"\\]|\\.)*)" position \{ x: ([-\d.e]+) y: ([-\d.e]+) z: ([-\d.e]+) \}')


def load(name):
    track = json.loads((ROOT / TRACKS[name][0]).read_text())
    return track


def objects(name):
    """(id prefix, group, masks, half extents, (x, y, z)) of every collision object embedded in the track's collection."""
    out = []
    for line in (ROOT / TRACKS[name][1]).read_text().splitlines():
        m = INSTANCE.match(line.strip())
        if not m or 'collisionobject' not in m.group(2):
            continue
        group = re.findall(r'group: \\\\\\"(\w+)', m.group(2))
        masks = set(re.findall(r'mask: \\\\\\"(\w+)', m.group(2)))
        half = tuple(float(v) for v in re.findall(r'data: ([-\d.e]+)', m.group(2)))
        out.append((m.group(1), group[0] if group else None, masks, half, tuple(float(m.group(i)) for i in (3, 4, 5))))
    return out


def errors_of(track):
    found = []
    pitlane.boundary_rules(track, lambda ok, message: ok or found.append(message))
    return found


class CollisionMatrix(unittest.TestCase):
    def test_the_kart_collides_with_the_barrier_group_alone(self):
        text = (ROOT / 'game/core/kart/kart.collisionobject').read_text()
        self.assertEqual(re.findall(r'group: "(\w+)"', text), ['kart'])
        self.assertEqual(re.findall(r'mask: "(\w+)"', text), ['wall'], 'a kart that masks more than the barrier would touch road slabs, crew or props')
        self.assertIn('TYPE_SPHERE', text)

    def test_every_collision_object_of_every_track_follows_the_matrix(self):
        for name in TRACKS:
            seen = objects(name)
            self.assertGreater(len(seen), 500, name)
            for prefix, group, masks, _half, _pos in seen:
                if prefix.startswith('landmark_'):
                    prefix = 'wall'                 # a prop's authored box: solid like the barrier
                self.assertIn(prefix, MATRIX, f'{name}: collision object "{prefix}" is not in the matrix (a decor piece got a collider)')
                self.assertEqual((group, masks), MATRIX[prefix], f'{name}: {prefix}')

    def test_only_a_prop_with_an_authored_box_has_a_collider(self):
        """The collection holds exactly one collider per `collision_boxes` entry of the track data: decor without a box (crew, tyre stacks, banners, stands) is not solid."""
        for name in TRACKS:
            track = load(name)
            raw = (ROOT / TRACKS[name][1]).read_text()
            self.assertEqual(len(re.findall(r'id: "landmark_', raw)), len(landmark_geometry(track)), f'{name}: landmark colliders and authored boxes differ (rebuild with ./tools/assets data)')

    def test_the_lane_slabs_and_the_pit_walls_are_in_the_collection(self):
        for name in TRACKS:
            track, seen = load(name), objects(name)
            slabs = [o for o in seen if o[0] == 'pitroad']
            self.assertEqual(len(slabs), len(pit_road(track)), f'{name}: lane slabs of the collection and of the data differ (rebuild with ./tools/assets data)')
            for x, y, z, w, h, d, _yaw, _pitch in pit_road(track):
                self.assertTrue(any(abs(o[4][0] - x) < .01 and abs(o[4][2] - z) < .01 and abs(o[3][2] - d / 2) < .01 for o in slabs), f'{name}: no lane slab at {x:.1f}, {z:.1f}')
            walls = [o for o in seen if o[0] == 'wall']
            for x, y, z, w, h, d, _yaw, _pitch in pit_walls(track):
                self.assertTrue(any(abs(o[4][0] - x) < .01 and abs(o[4][1] - y) < .01 and abs(o[4][2] - z) < .01 and abs(o[3][2] - d / 2) < .01 for o in walls),
                                f'{name}: pit wall piece at {x:.1f}, {z:.1f} has no collision box')

    def test_the_lane_has_no_wall_inside_the_driving_corridor(self):
        """A wall box of the lane's data stands beside the corridor, never in it: the lane's centre line keeps nearly two kart radii from every wall piece (the closest is the mouth of Machine Reign, 2.4 m)."""
        for name in TRACKS:
            track = load(name)
            centre = pitlane.lane_samples(track['pitlane'])
            gap = min(pitlane._box_gap(b, x, z) for b in pit_walls(track) for x, z in centre)
            self.assertGreater(gap, 1.5, f'{name}: a pit wall piece is {gap:.2f} m from the lane centre line')

    def test_decor_and_crew_prototypes_carry_no_collision_component(self):
        for path in sorted((ROOT / 'game/content/environment').glob('*')):
            if path.suffix in ('.go', '.factory', '.collection'):
                self.assertNotIn('collisionobject', path.read_text(), f'{path.name}: decor must not be solid')
        for path in sorted((ROOT / 'game/content').rglob('*pit*')):
            if path.suffix in ('.go', '.factory', '.collection'):
                self.assertNotIn('collisionobject', path.read_text(), f'{path.name}: pit content must not be solid')
        service = (ROOT / 'game/core/racers/pit_service.lua').read_text()
        self.assertNotIn('collisionobject', service)
        self.assertNotIn('physics.', service, 'the service crew never takes part in physics')


class Boundary(unittest.TestCase):
    def test_every_lane_passes(self):
        for name in TRACKS:
            self.assertEqual(errors_of(load(name)), [], name)

    def test_the_bay_zone_is_walled_and_only_the_two_ends_are_open(self):
        for name in TRACKS:
            track = load(name)
            pit = track['pitlane']
            run = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pit['points'], pit['points'][1:]))
            open_ = pitlane.unwalled(track, pit, 0, run, 1.0)
            first, last = pit['bays'][0]['s'], pit['bays'][-1]['s']
            self.assertTrue(open_ and all(s < first or s > last for s in open_), name)
            inner = [s for s in open_ if 60 < s < run - 60]
            self.assertEqual(inner, [], f'{name}: the lane is open towards the road at {inner[:3]}')

    def test_reject_a_cut_through_the_bay_zone(self):
        for name in TRACKS:
            track = load(name)
            before = len(track['pitlane']['walls'])
            for wall in track['pitlane']['walls']:
                if wall.get('side') == 1 or wall is track['pitlane']['walls'][0]:
                    wall['points'] = wall['points'][:len(wall['points']) // 3]
            self.assertTrue(any('bay zone is open' in e for e in errors_of(track)), name)
            self.assertEqual(before, len(track['pitlane']['walls']))

    def test_reject_decor_with_a_box_in_the_middle_of_the_lane(self):
        for name in TRACKS:
            track = load(name)
            p = track['pitlane']['points'][len(track['pitlane']['points']) // 2]
            track['landmarks'].append({'id': 'tyre_stack', 'asset': 'x.glb', 'position': {'x': p['x'], 'y': 0, 'z': p['z']}, 'yaw': 0.0,
                                       'collision_boxes': [{'id': 'solid0', 'position': {'x': 0, 'y': 1.65, 'z': 0}, 'size': [1.0, 3.3, 1.0]}]})
            self.assertTrue(any('scrape decor' in e for e in errors_of(track)), name)

    def test_reject_a_respawn_beside_a_solid_or_turned_across_the_lane(self):
        for name in TRACKS:
            track = load(name)
            track['pitlane']['respawns'][2]['yaw'] += 0.6
            self.assertTrue(any('off the lane' in e for e in errors_of(track)), name)
            track = load(name)
            r = track['pitlane']['respawns'][3]
            track['landmarks'].append({'id': 'cone', 'asset': 'x.glb', 'position': {'x': r['x'] + 1.3, 'y': 0, 'z': r['z']}, 'yaw': 0.0,
                                       'collision_boxes': [{'id': 'solid0', 'position': {'x': 0, 'y': 1.65, 'z': 0}, 'size': [0.5, 3.3, 0.5]}]})
            self.assertTrue(any('respawn' in e and 'from a solid' in e for e in errors_of(track)), name)

    def test_the_old_cathedral_nose_box_is_found(self):
        """Before P08 the nose piece at lane station 369 carried a 0.5 m wide box 0.78 m from the lane's middle (a kart's sphere reaches 0.85 m): the audit must find it again."""
        track = load('cathedral_of_ash')
        nose = next(m for m in track['landmarks'] if m['id'] == 'pit_nose_2')
        box = next(b for b in nose['collision_boxes'] if b['id'] == 'solid3')
        self.assertEqual(box['size'][0], 0.25, 'the generator trims the nose tip to the clear distance')
        box['size'][0], box['position']['x'] = 0.5, -1.75
        self.assertTrue(any('pit_nose_2_solid3' in e and 'scrape decor' in e for e in errors_of(track)))


class Trim(unittest.TestCase):
    def test_a_box_that_reaches_the_lane_is_shortened_on_the_side_that_faces_it(self):
        lane = [(0.0, z * 0.5) for z in range(0, 80)]
        wx, wz, w, d = ghost_colliders.keep_off_lane(lane, 1.2, 20.0, 1.0, 2.0, 0.0)
        self.assertGreaterEqual(wx - w / 2, ghost_colliders.LANE_KEEP)
        self.assertLess(wx - w / 2, ghost_colliders.LANE_KEEP + 0.06)
        self.assertAlmostEqual(wx + w / 2, 1.7, delta=0.001, msg='the far edge of the box stays where it was')
        self.assertEqual((wz, d), (20.0, 2.0))

    def test_a_box_that_cannot_be_trimmed_is_dropped_and_a_clear_box_is_kept(self):
        lane = [(0.0, z * 0.5) for z in range(0, 80)]
        self.assertIsNone(ghost_colliders.keep_off_lane(lane, 0.8, 20.0, 0.5, 2.0, 0.0), 'a thin box that would stay inside the clear distance is dropped')
        self.assertEqual(ghost_colliders.keep_off_lane(lane, 3.0, 20.0, 0.5, 2.0, 0.0), (3.0, 20.0, 0.5, 2.0))


if __name__ == '__main__':
    unittest.main()
