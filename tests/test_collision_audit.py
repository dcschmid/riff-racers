"""Collision audit of the Cathedral Circuit (the gameplay pass of 2026-10-12): no gap in the barrier, no hole in the raised road, no solid prop a kart can drive through, and the
gameplay data that depends on it (hazards, obstacles, ramp cheeks, barrier zones) is what the pass built.

Generated-content checks on the checked-in track.json (no Blender, no engine); the actual-engine counterpart is `./tools/defold collision-probe --track cathedral_of_ash`.
The audit has a mutation check of its own: without the corner mitre it must find the gaps and holes the pass fixed, or it would be a vacuous green.
"""
import json, math, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
import collision_audit as audit                                                   # noqa: E402
import expanded                                                                   # noqa: E402
from track_geometry import ramp_supports                                          # noqa: E402

TRACK = 'cathedral_of_ash'


class CollisionAuditTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.track = audit.load(TRACK)

    def test_barrier_has_no_gap(self):
        self.assertTrue(self.track.get('corner_miter'), 'the Cathedral opts in to the corner mitre')
        self.assertEqual(audit.wall_gaps(self.track), [], 'barrier pieces leave a gap a kart can slip through')

    def test_raised_road_has_no_hole(self):
        holes, samples = audit.road_holes(self.track)
        self.assertGreater(samples, 50000)
        self.assertEqual(holes, [], 'a slab of the raised road leaves a wedge-shaped hole on the outside of a bend')

    def test_no_ghost_solid_in_the_drivable_area(self):
        self.assertEqual(audit.ghost_solids(self.track), [], 'a solid prop stands where a kart can drive and has no collider')

    def test_the_audit_finds_the_old_defects(self):
        old = dict(self.track, corner_miter=False)
        self.assertGreater(len(audit.wall_gaps(old)), 40, 'without the mitre the barrier of the bends has gaps')
        self.assertGreater(len(audit.road_holes(old)[0]), 100, 'without the mitre the slabs of the bends leave holes')
        bare = json.loads(json.dumps(self.track))
        for item in bare['landmarks']:
            if item['id'].startswith('debris'):
                item.pop('collision_boxes', None)
        self.assertGreaterEqual(len(audit.ghost_solids(bare)), 4, 'without the obstacle boxes the debris is a ghost')

    def test_obstacles_are_solid_and_off_the_racing_line(self):
        debris = [i for i in self.track['landmarks'] if i['id'].startswith('debris')]
        self.assertEqual(len(debris), 4)
        for item in debris:
            self.assertTrue(item.get('collision_boxes'), item['id'] + ' needs a collision box')
            x, z = item['position']['x'], item['position']['z']
            self.assertGreater(audit.main_distance(self.track, x, z), -9.0, item['id'] + ' stands in the middle of the road')
        # the debris reaches at most 1.5 m onto the asphalt (nothing in the racing line: the AI keeps 3 m off the edge)
        for name, x, y, z, w, h, d, yaw, pitch in audit.landmark_geometry(self.track):
            if name.startswith('debris'):
                reach = min(audit.main_distance(self.track, x + math.cos(yaw) * a * w / 2 + math.sin(yaw) * b * d / 2, z - math.sin(yaw) * a * w / 2 + math.cos(yaw) * b * d / 2) for a in (-1, 0, 1) for b in (-1, 0, 1))
                self.assertGreater(reach, -1.5, name + ' reaches too far onto the asphalt')

    def test_every_ramp_has_cheeks_under_the_budget(self):
        cheeks = ramp_supports(self.track)
        self.assertEqual(len(cheeks), 2 * len(self.track['ramps']), 'one cheek wall inside each plank edge of every ramp')
        collection = (ROOT / audit.track_paths.for_id(TRACK).collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene (validate.py counts every instance of the collection)')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted(h['kind'] for h in self.track['timed_hazards'])
        self.assertEqual(kinds, ['piston', 'piston', 'press', 'press', 'swing'])

    def test_barrier_zones_name_kit_entries(self):
        kit = self.track['visual_kit']
        for zone in self.track['barrier_zones']:
            self.assertIn('barrier-' + zone['style'], kit)
            self.assertLessEqual(zone['nodes'][0], zone['nodes'][1])
        for entry in kit.values():
            self.assertTrue((ROOT / entry).is_file(), entry)


class ThunderforgeAuditTest(unittest.TestCase):
    """Thunderforge (the gameplay pass of 2026-10-13): the audit found 142 barrier gaps (up to 2.35 m), 199 nodes with holes in the raised road and 145 ghost solids on the old data. The pit wall
    pieces and the forge wall panels stood across their wall lines (fins that reached into the lane and the shoulder, with the collision in an invisible wall behind them)."""
    @classmethod
    def setUpClass(cls):
        cls.track = audit.load('machine_reign')

    def test_barrier_road_and_props_are_solid(self):
        self.assertTrue(self.track.get('corner_miter'), 'Thunderforge opts in to the corner mitre')
        self.assertEqual(audit.wall_gaps(self.track), [], 'barrier pieces leave a gap a kart can slip through')
        holes, samples = audit.road_holes(self.track)
        self.assertGreater(samples, 50000)
        self.assertEqual(holes, [], 'a slab of the raised road leaves a wedge-shaped hole on the outside of a bend')
        self.assertEqual(audit.ghost_solids(self.track), [], 'a solid prop stands where a kart can drive and has no collider')

    def test_the_audit_finds_the_old_defects(self):
        old = dict(self.track, corner_miter=False)
        self.assertGreater(len(audit.wall_gaps(old)), 100, 'without the mitre the barrier of the bends has gaps')
        self.assertGreater(len(audit.road_holes(old)[0]), 100, 'without the mitre the slabs of the bends leave holes')

    def test_wall_pieces_run_along_their_wall(self):
        """The long axis of a pit wall piece and of a forge wall panel runs along the wall line, not across it (the fins of the first version)."""
        import track_geometry as tg
        pit = self.track['pitlane']
        segments = [(a, b) for run in pit['walls'] for a, b in zip(run['points'], run['points'][1:]) if math.hypot(b[0] - a[0], b[1] - a[1]) > 1.0]
        checked = 0
        for item in self.track['landmarks']:
            if not item['id'].startswith('pit_wall_'):
                continue
            x, z, yaw = item['position']['x'], item['position']['z'], item['yaw']
            a, b = min(segments, key=lambda s: math.hypot(x - (s[0][0] + s[1][0]) / 2, z - (s[0][1] + s[1][1]) / 2))
            wall = math.atan2(b[0] - a[0], b[1] - a[1])
            turn = abs((yaw - wall + math.pi / 2) % math.pi - math.pi / 2)             # 0 when the module's Z axis lies along the wall (either direction)
            self.assertLess(turn, .35, item['id'] + ' stands across its wall line')
            checked += 1
        self.assertGreater(checked, 40)
        nodes = self.track['points']
        for item in self.track['landmarks']:
            if not item['id'].startswith('forge_wall_'):
                continue
            x, z, yaw = item['position']['x'], item['position']['z'], item['yaw']
            i = min(range(len(nodes)), key=lambda k: math.hypot(nodes[k]['x'] - x, nodes[k]['z'] - z))
            q = nodes[(i + 1) % len(nodes)]
            road = math.atan2(q['x'] - nodes[i]['x'], q['z'] - nodes[i]['z'])
            turn = abs((yaw - road + math.pi / 2) % math.pi - math.pi / 2)
            self.assertLess(turn, .6, item['id'] + ' stands across the road')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted(h['kind'] for h in self.track['timed_hazards'])
        self.assertEqual(kinds, ['burst'] * 3 + ['press'] * 4)
        beat = 60 / 120
        for h in self.track['timed_hazards']:
            self.assertAlmostEqual(h['period'] / beat, round(h['period'] / beat), places=2, msg=h['id'] + ' is off the beat grid')
        gates = {g['node'] for g in self.track['checkpoints']}
        respawns = {r['node'] for r in self.track['respawns']}
        for h in self.track['timed_hazards']:
            for node in range(h['node'] - 2, h['node'] + 3):
                self.assertNotIn(node, gates, h['id'] + ' is within two nodes of a gate')
                self.assertNotIn(node, respawns, h['id'] + ' is within two nodes of a respawn')

    def test_budgets(self):
        collection = (ROOT / audit.track_paths.for_id('machine_reign').collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene')
        life = json.loads((ROOT / audit.track_paths.for_id('machine_reign').life_json).read_text())
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, 256, 'the model component budget of the race collection')

    def test_the_shortcut_mouths_are_painted_not_pasted(self):
        """The steel architecture is on, so a corridor floor is not drawn on the main road and the ramps have cheeks."""
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 2 * len(self.track['ramps']))
        for key in ('ramp_safe', 'ramp_risk', 'route_mark', 'kerb_a', 'corridor_floor'):
            self.assertIn(key, self.track['palette'])


if __name__ == '__main__':
    unittest.main()
