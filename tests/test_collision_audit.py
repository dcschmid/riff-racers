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

    def test_the_integration_kit_stands_out_of_reach(self):
        """The loading docks, the deck trestles and the SECTOR boards stand beyond the barrier line, the bay props behind the counter wall of the pit lane (the integration pass of 2026-10-14):
        nothing of it has a collider, so nothing of it may be in the drivable area."""
        import track_geometry as tg
        items = {i['id']: i for i in self.track['landmarks']}
        docks = [i for k, i in items.items() if k.startswith('loading_dock_')]
        self.assertEqual(len(docks), 2, 'one loading dock each side of the Hammer ramps')
        for k, item in items.items():
            if not k.startswith(('loading_dock_', 'dock_trestle_', 'deck_', 'sector_sign_')):
                continue
            p = item['position']
            beyond = tg.main_distance(self.track, p['x'], p['z'])
            self.assertGreater(beyond, self.track['shoulder'] - .25, k + ' stands inside the barrier line')
        trestles = [i for k, i in items.items() if k.startswith('dock_trestle_')]
        self.assertEqual(len(trestles), 4, 'two trestles under each dock: the Hammer plateau is a viaduct')
        for item in trestles:
            self.assertEqual(item['position']['y'], 0.0, 'a trestle reaches the ground')
        for item in docks:
            self.assertGreater(item['position']['y'], 10.0, 'the dock stands at the height of the plateau, on its trestles')
        self.assertEqual(len([k for k in items if k.startswith('sector_sign_')]), 8, 'a SECTOR board at the start of each of the eight sections')
        bays = [k for k in items if k.startswith(('pit_bay_cart_', 'pit_bay_tyres_', 'pit_bay_display_'))]
        self.assertEqual(len(bays), 36, 'a cart, a tyre stack and a timing board in each of the twelve bays')
        for k in bays:
            p = items[k]['position']
            self.assertGreater(tg.pit_clearance(self.track, p['x'], p['z']), 3.0, k + ' stands in the lane or on the apron, where a kart can reach it')

    def test_the_mouths_are_sealed(self):
        """An opening removes whole barrier segments, so a pocket of 2-4 m used to remain between the end of the barrier and the side wall of a corridor (or the narrow bridge deck, or the pit wall):
        the destructive collision probe of 2026-10-14 drove a kart off the Furnace Cut's mouth. Every piece `track_mouths` computes is a barrier landmark with a collision box now."""
        from track_mouths import mouth_walls, mouth_connectors
        seals = mouth_walls(self.track, True, ('corridor', 'bridge'))
        links = mouth_connectors(self.track, seals)                             # the seams between a seal and the barrier beside it (on the outside of a bend they are 2.4-3 m apart)
        self.assertGreaterEqual(len(seals), 12, 'three routes and the pit lane have two openings each')
        self.assertGreaterEqual(len(links), 10, 'most seals meet the barrier across a seam')
        for prefix, wanted in (('mouth_wall_', seals), ('mouth_link_', links)):
            placed = [i for i in self.track['landmarks'] if i['id'].startswith(prefix)]
            self.assertEqual(len(placed), len(wanted), prefix + ' piece was skipped for lack of room')
            for item in placed:
                self.assertEqual(len(item.get('collision_boxes', [])), 1, item['id'] + ' is a barrier and needs its box')
            for x, _y, z, _w, _h, length, yaw, _pitch in wanted:                  # and each of them sits where the generator put it
                near = [i for i in placed if math.hypot(i['position']['x'] - x, i['position']['z'] - z) < .05]
                self.assertEqual(len(near), 1, f'no {prefix} piece at ({x:.1f}, {z:.1f})')

    def test_the_observation_decks_carry_their_crowd(self):
        """A crowd life entry stands on every deck trestle (the terrace is 6 m up, on the slab) and reacts to the kart like the stand crowds of the Cathedral."""
        life = json.loads((ROOT / audit.track_paths.for_id('machine_reign').life_json).read_text())
        decks = [i for i in self.track['landmarks'] if i['id'].startswith('deck_') and i['id'].endswith('_trestle_1')]
        self.assertEqual(len(decks), 2)
        crowds = {e['id']: e for e in life if e['asset'].startswith('crowd-tf-')}
        for deck in decks:
            p = deck['position']
            near = [e for e in crowds.values() if math.hypot(e['position'][0] - p['x'], e['position'][2] - p['z']) < 1.0]
            self.assertEqual(len(near), 1, deck['id'] + ' carries one crowd')
            self.assertAlmostEqual(near[0]['position'][1], 6.0, places=2)
        for e in crowds.values():
            self.assertIn('cheer', e['environment_animation'])
            self.assertGreater(e['environment_animation']['cheer_gain'], 1.0)

    def test_the_pit_edge_follows_the_flare(self):
        """The orange edge of the pit lane runs unbroken through the flare of the mouth and the merge: its pieces meet corner to corner (it was a flight of steps: one straight piece per segment at its
        start extent). The mutation check: with the opt-in off the same data steps by the difference of the extents."""
        sys.path.insert(0, str(ROOT / 'tools/blender'))
        import circuit_features
        from track_geometry import pit_segments

        def joints(track):
            cubes = []
            circuit_features.pit_lane(track, lambda name, x, y, z, sx, sy, sz, color, yaw=0.0, *rest: cubes.append((name, x, z, sz, yaw)))
            edges = [c for c in cubes if c[0] == 'pit-edge']
            segs = pit_segments(track)
            self.assertEqual(len(edges), 2 * len(segs), 'one edge piece per side and segment')
            worst = 0.0
            flare = [i for i, s in enumerate(segs) if abs(s['p']['left'] - s['q']['left']) > 1e-6 or abs(s['p']['right'] - s['q']['right']) > 1e-6]
            self.assertGreater(len(flare), 8, 'the lane has a flared mouth and a flared merge')
            for i in flare:
                if i + 1 not in flare:
                    continue
                for side in (0, 1):
                    a, b = edges[2 * i + side], edges[2 * i + 2 + side]
                    tail = (a[1] + math.sin(a[4]) * a[3] / 2, a[2] + math.cos(a[4]) * a[3] / 2)
                    head = (b[1] - math.sin(b[4]) * b[3] / 2, b[2] - math.cos(b[4]) * b[3] / 2)
                    worst = max(worst, math.hypot(tail[0] - head[0], tail[1] - head[1]))
            return worst
        self.assertLess(joints(self.track), .25, 'the edge of the flare steps sideways between two pieces')
        old = dict(self.track, palette=dict(self.track['palette'], pit_edge_smooth=False))
        self.assertGreater(joints(old), .4, 'without the opt-in the flare steps (the test would be vacuous)')


class IronChorusAuditTest(unittest.TestCase):
    """Iron Chorus (the gameplay pass of 2026-10-13): the audit found 134 barrier gaps (up to 1.5 m), 40 nodes with holes in the raised road and 37 ghost solids on the old data (tool carts, case
    stacks and crew on the pit apron without a collider, a nose of the pit wall lying across the lane tail, a flame tower of the guitar monolith standing under the edge of the descent)."""
    @classmethod
    def setUpClass(cls):
        cls.track = audit.load('iron_chorus')

    def test_barrier_road_and_props_are_solid(self):
        self.assertTrue(self.track.get('corner_miter'), 'Iron Chorus opts in to the corner mitre')
        self.assertEqual(audit.wall_gaps(self.track), [], 'barrier pieces leave a gap a kart can slip through')
        holes, samples = audit.road_holes(self.track)
        self.assertGreater(samples, 30000)
        self.assertEqual(holes, [], 'a slab of the raised road leaves a wedge-shaped hole on the outside of a bend')
        self.assertEqual(audit.ghost_solids(self.track), [], 'a solid prop stands where a kart can drive and has no collider')

    def test_the_audit_finds_the_old_defects(self):
        old = dict(self.track, corner_miter=False)
        self.assertGreater(len(audit.wall_gaps(old)), 100, 'without the mitre the barrier of the bends has gaps')
        self.assertGreater(len(audit.road_holes(old)[0]), 25, 'without the mitre the slabs of the bends leave holes')
        bare = json.loads(json.dumps(self.track))
        for item in bare['landmarks']:
            if item['id'].startswith('pit_apron_prop'):
                item.pop('collision_boxes', None)
        self.assertGreaterEqual(len(audit.ghost_solids(bare)), 6, 'without their boxes the apron props are ghosts')

    def test_pit_apron_props_are_solid_and_the_noses_lie_on_the_wall(self):
        props = [i for i in self.track['landmarks'] if i['id'].startswith('pit_apron_prop')]
        self.assertGreaterEqual(len(props), 8)
        for item in props:
            self.assertTrue(item.get('collision_boxes'), item['id'] + ' is solid equipment and needs a collision box')
        noses = [i for i in self.track['landmarks'] if i['id'].startswith('pit_nose')]
        self.assertEqual(len(noses), 4)
        for item in noses:
            x, z, yaw = item['position']['x'], item['position']['z'], item['yaw']
            best = None
            for run in self.track['pitlane']['walls']:
                for a, b in zip(run['points'], run['points'][1:]):
                    dx, dz = b[0] - a[0], b[1] - a[1]
                    if math.hypot(dx, dz) < 1.0:
                        continue                         # the 2 m connector to the barrier
                    u = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
                    d = math.hypot(x - a[0] - dx * u, z - a[1] - dz * u)
                    if best is None or d < best[0]:
                        best = (d, math.atan2(dx, dz))
            self.assertLess(best[0], 1.0, item['id'] + ' does not stand on its wall')
            along = abs(math.cos(yaw) * math.sin(best[1]) - math.sin(yaw) * math.cos(best[1]))      # |cos| of the angle between the module's long X axis and the wall
            self.assertGreater(along, .8, item['id'] + ' lies across its wall')

    def test_the_guitar_monolith_flame_towers_stand_clear_of_every_road(self):
        for item in self.track['landmarks']:
            if item['id'].startswith('monolith_torch'):
                self.assertGreaterEqual(audit.main_distance(self.track, item['position']['x'], item['position']['z']), 13.9, item['id'] + ' stands under or beside the deck')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted(h['kind'] for h in self.track['timed_hazards'])
        self.assertEqual(kinds, ['burst'] * 2 + ['press'] * 7)
        beat = 60 / 148
        for h in self.track['timed_hazards']:
            self.assertAlmostEqual(h['period'] / beat, round(h['period'] / beat), delta=.02, msg=h['id'] + ' is off the beat grid')
        gates = {g['node'] for g in self.track['checkpoints']}
        respawns = {r['node'] for r in self.track['respawns']}
        for h in self.track['timed_hazards']:
            for node in range(h['node'] - 2, h['node'] + 3):
                self.assertNotIn(node, gates, h['id'] + ' is within two nodes of a gate')
                self.assertNotIn(node, respawns, h['id'] + ' is within two nodes of a respawn')

    def test_the_new_hazards_have_their_hardware(self):
        ids = [i['id'] for i in self.track['landmarks']]
        for prefix, count in (('jet_grate', 2), ('jet_rack', 2), ('lift_pump', 2)):
            self.assertEqual(len([i for i in ids if i.startswith(prefix)]), count, prefix)
        life = json.loads((ROOT / audit.track_paths.for_id('iron_chorus').life_json).read_text())
        by_id = {e['id']: e for e in life}
        for h in self.track['timed_hazards']:
            if h['id'].startswith(('stage_jet', 'canyon_lift')):
                self.assertIn(h['id'] + '_beacon', by_id, h['id'] + ' is announced by a beacon')
                self.assertTrue(any(e['environment_animation'].get('hazard') == h['id'] and not e['environment_animation'].get('lamp') for e in life if e.get('environment_animation')), h['id'] + ' moves')

    def test_respawns_are_clear_of_every_collider(self):
        """No recovery point stands inside or against a collider box on its own level (barrier, wall, ramp cheek, crate, rack), and none in a hazard footprint (tests/iron_chorus.lua has the clock side of it)."""
        pieces = (audit.geometry(self.track)[1] + audit.route_walls(self.track) + audit.pit_walls(self.track) + audit.ramp_supports(self.track)
                  + [piece[1:] for piece in audit.landmark_geometry(self.track)])
        pts = self.track['points']

        def against(x, y, z):
            near = [audit.corners(piece) for piece in pieces if abs(piece[1] - (y + .65)) < 2.2 or piece[4] > 8]       # the pieces of this level (a deck over the canyon exit has its own walls)
            return audit.near_collider(near, x, z, within=1.3)
        for r in self.track['respawns']:
            p = pts[r['node'] - 1]
            self.assertFalse(against(p['x'], p.get('y', 0), p['z']), f"respawn {r['id']} stands against a collider")
        for r in self.track['pitlane']['respawns']:
            self.assertFalse(against(r['x'], 0, r['z']), f"pit respawn {r['id']} stands against a collider")
            self.assertLess(audit.pit_clearance(self.track, r['x'], r['z']), .3, 'a pit respawn lies inside the lane')

    def test_budgets(self):
        collection = (ROOT / audit.track_paths.for_id('iron_chorus').collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene')
        life = json.loads((ROOT / audit.track_paths.for_id('iron_chorus').life_json).read_text())
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, 256, 'the model component budget of the race collection')

    def test_the_shortcut_mouths_and_the_ramps_are_built_in_steel(self):
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 2 * len(self.track['ramps']))
        for key in ('ramp_safe', 'ramp_risk', 'route_mark', 'kerb_a', 'corridor_floor', 'hazard_gold'):
            self.assertIn(key, self.track['palette'])
        widths = [p['width'] for p in self.track['points']]
        steps = [abs(b - a) for a, b in zip(widths, widths[1:] + widths[:1])]
        self.assertLess(max(steps), 2.6, 'the road never changes its width in one step (a step leaves a gap in the barrier)')


class RazorlineAuditTest(unittest.TestCase):
    """Razorline Riot (the corrective gameplay pass of 2026-10-13): the same audit as the other tracks, plus what this pass built."""

    @classmethod
    def setUpClass(cls):
        cls.track = audit.load('razorline_riot')

    def test_audit_is_clean(self):
        self.assertTrue(self.track.get('corner_miter'))
        self.assertEqual(audit.wall_gaps(self.track), [], 'barrier pieces leave a gap a kart can slip through')
        holes, samples = audit.road_holes(self.track)
        self.assertGreater(samples, 15000)
        self.assertEqual(holes, [], 'a slab of the raised road leaves a hole')
        self.assertEqual(audit.ghost_solids(self.track), [], 'a solid prop stands where a kart can drive and has no collider')

    def test_the_audit_finds_the_old_defects(self):
        old = dict(self.track, corner_miter=False)
        self.assertGreater(len(audit.wall_gaps(old)), 15, 'without the mitre the barrier of the bends has gaps')
        self.assertGreater(len(audit.road_holes(old)[0]), 5, 'without the mitre the slabs of the bends leave holes')
        bare = json.loads(json.dumps(self.track))
        for item in bare['landmarks']:
            if item['id'].startswith(('pit_apron_prop', 'bridge_arch')):
                item.pop('collision_boxes', None)
        self.assertGreaterEqual(len(audit.ghost_solids(bare)), 3, 'without their boxes the apron props and the bridge arches are ghosts')

    def test_the_barrier_line_never_jumps(self):
        pts = self.track['points']
        edge = [p['width'] / 2 + p['shoulder'] for p in pts]
        steps = [abs(b - a) for a, b in zip(edge, edge[1:])]
        self.assertLessEqual(max(steps), .6 + 1e-6, 'a step of the barrier line leaves a jog and a gap between two pieces')

    def test_arches_apron_props_and_noses_are_solid_and_on_their_lines(self):
        arches = [i for i in self.track['landmarks'] if i['id'].startswith('bridge_arch')]
        self.assertEqual(len(arches), 3)
        for item in arches:
            self.assertTrue(item.get('collision_boxes'), item['id'] + ' stands on the deck shoulder and needs collision boxes')
        props = [i for i in self.track['landmarks'] if i['id'].startswith('pit_apron_prop')]
        self.assertGreaterEqual(len(props), 6)
        for item in props:
            self.assertTrue(item.get('collision_boxes'), item['id'] + ' is solid equipment and needs a collision box')
        noses = [i for i in self.track['landmarks'] if i['id'].startswith('pit_nose')]
        self.assertEqual(len(noses), 4)
        for item in noses:
            x, z, yaw = item['position']['x'], item['position']['z'], item['yaw']
            best = None
            for run in self.track['pitlane']['walls']:
                for a, b in zip(run['points'], run['points'][1:]):
                    dx, dz = b[0] - a[0], b[1] - a[1]
                    if math.hypot(dx, dz) < 1.0:
                        continue
                    u = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / (dx * dx + dz * dz)))
                    d = math.hypot(x - a[0] - dx * u, z - a[1] - dz * u)
                    if best is None or d < best[0]:
                        best = (d, math.atan2(dx, dz))
            self.assertLess(best[0], 1.0, item['id'] + ' does not stand on its wall')
            self.assertGreater(abs(math.cos(yaw) * math.sin(best[1]) - math.sin(yaw) * math.cos(best[1])), .8, item['id'] + ' lies across its wall')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted(h['kind'] for h in self.track['timed_hazards'])
        self.assertEqual(kinds, ['burst'] * 2 + ['press'] * 6)
        beat = 60 / 176
        for h in self.track['timed_hazards']:
            self.assertAlmostEqual(h['period'] / beat, round(h['period'] / beat), delta=.02, msg=h['id'] + ' is off the beat grid')
        gates = {g['node'] for g in self.track['checkpoints']}
        respawns = {r['node'] for r in self.track['respawns']}
        for h in self.track['timed_hazards']:
            for node in range(h['node'] - 2, h['node'] + 3):
                self.assertNotIn(node, gates, h['id'] + ' is within two nodes of a gate')
                self.assertNotIn(node, respawns, h['id'] + ' is within two nodes of a respawn')

    def test_the_jets_have_their_hardware(self):
        ids = [i['id'] for i in self.track['landmarks']]
        for prefix in ('alley_jet_1_grate', 'alley_jet_1_rack', 'alley_jet_2_grate', 'alley_jet_2_rack'):
            self.assertEqual(len([i for i in ids if i.startswith(prefix)]), 1, prefix)
        life = json.loads((ROOT / audit.track_paths.for_id('razorline_riot').life_json).read_text())
        by_id = {e['id']: e for e in life}
        for h in self.track['timed_hazards']:
            if h['id'].startswith('alley_jet'):
                self.assertIn(h['id'] + '_beacon', by_id, h['id'] + ' is announced by a beacon')
                self.assertTrue(any(e['environment_animation'].get('hazard') == h['id'] and not e['environment_animation'].get('lamp') for e in life if e.get('environment_animation')), h['id'] + ' moves')

    def test_respawns_are_clear_of_every_collider(self):
        pieces = (audit.geometry(self.track)[1] + audit.route_walls(self.track) + audit.pit_walls(self.track) + audit.ramp_supports(self.track)
                  + [piece[1:] for piece in audit.landmark_geometry(self.track)])
        pts = self.track['points']

        def against(x, y, z):
            near = [audit.corners(piece) for piece in pieces if abs(piece[1] - (y + .65)) < 2.2 or piece[4] > 8]
            return audit.near_collider(near, x, z, within=1.3)
        for r in self.track['respawns']:
            p = pts[r['node'] - 1]
            self.assertFalse(against(p['x'], p.get('y', 0), p['z']), f"respawn {r['id']} stands against a collider")
        for r in self.track['pitlane']['respawns']:
            self.assertFalse(against(r['x'], 0, r['z']), f"pit respawn {r['id']} stands against a collider")

    def test_budgets(self):
        collection = (ROOT / audit.track_paths.for_id('razorline_riot').collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene')
        life = json.loads((ROOT / audit.track_paths.for_id('razorline_riot').life_json).read_text())
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, 256, 'the model component budget of the race collection')

    def test_the_fork_and_the_ramps_are_built_in_steel(self):
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 2 * len(self.track['ramps']))
        for key in ('ramp_safe', 'ramp_risk', 'route_mark', 'kerb_a', 'hazard_gold'):
            self.assertIn(key, self.track['palette'])
        route = self.track['shortcuts'][0]
        flush = [p['y'] for p in route['points'] if not p.get('air') and p['y'] < .1]
        self.assertTrue(all(y in (0.0, .025) for y in flush), 'the flush deck lies 2.5 cm above the asphalt (no z-fighting with the painted fork)')


if __name__ == '__main__':
    unittest.main()
