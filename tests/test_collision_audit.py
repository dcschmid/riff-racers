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


# The hand count of a race collection's model components (life entries + chunks + 12 karts x 6 + pit crews 18 + feedback 8). It is a planning budget below the
# engine limit, not the limit itself: game.project `[model] max_count` is 576 (416 until 2026-12-31) and ./tools/riff-capacity (in ./tools/validate) checks the real need against it
# (Iron Chorus 313 with pit crews on 2026-12-14). Raised 256 -> 320 on 2026-12-14 (owner, after Sprint 6 I01-T11 used all 256) to leave room for the next hazards.
# 320 -> 360 on 2026-12-23: the people of the baked stands are models of their own now, so every one of them can move (Razorline Riot 351; the engine limit stays 416).
# Not in this count: the 84 parts of Iron Chorus that are models of their own instead of being baked into the chunks (2026-12-31, tests/test_shared_parts.py).
MODEL_BUDGET = 360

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

    def test_the_mouths_are_sealed(self):
        """The Cloister Cut's mouths and the pit lane's tail left a pocket beside the end of the barrier (the end trials of the Thunderforge integration pass found 5 of 18, the probe of 2026-10-15 still 3:
        `openingend_cloister_cut_124_a`, `_142_a` and `openingend_pit_357_a`, a kart ended 4.3-4.5 m beside the road). Every piece `track_mouths` computes is a barrier landmark with a box now."""
        from track_mouths import mouth_walls, mouth_connectors
        seals = mouth_walls(self.track, True, ('corridor', 'bridge'))
        links = mouth_connectors(self.track, seals)
        self.assertGreaterEqual(len(seals), 8, 'two routes and the pit lane have two openings each')
        for prefix, wanted in (('mouth_wall_', seals), ('mouth_link_', links)):
            placed = [i for i in self.track['landmarks'] if i['id'].startswith(prefix)]
            self.assertEqual(len(placed), len(wanted), prefix + ' piece was skipped for lack of room')
            for item in placed:
                self.assertEqual(len(item.get('collision_boxes', [])), 1, item['id'] + ' is a barrier and needs its box')
            for x, _y, z, _w, _h, length, yaw, _pitch in wanted:
                near = [i for i in placed if math.hypot(i['position']['x'] - x, i['position']['z'] - z) < .05]
                self.assertEqual(len(near), 1, f'no {prefix} piece at ({x:.1f}, {z:.1f})')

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
        # no debris on the asphalt (C03-T15: the fallen column reached 1.1 m onto it and karts hit it at up to 33 m/s)
        for name, x, y, z, w, h, d, yaw, pitch in audit.landmark_geometry(self.track):
            if name.startswith('debris'):
                reach = min(audit.main_distance(self.track, x + math.cos(yaw) * a * w / 2 + math.sin(yaw) * b * d / 2, z - math.sin(yaw) * a * w / 2 + math.cos(yaw) * b * d / 2) for a in (-1, 0, 1) for b in (-1, 0, 1))
                self.assertGreaterEqual(reach, .3, name + ' stands too close to the asphalt')

    def test_every_ramp_has_cheeks_under_the_budget(self):
        cheeks = ramp_supports(self.track)
        self.assertEqual(len(cheeks), 4 * len(self.track['ramps']), 'per ramp: a cheek inside each plank edge and its oblique front')
        collection = (ROOT / audit.track_paths.for_id(TRACK).collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene (validate.py counts every instance of the collection)')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted(h['kind'] for h in self.track['timed_hazards'])
        self.assertEqual(kinds, ['gate', 'gate', 'grate', 'grate', 'grate', 'piston', 'piston', 'press', 'press', 'swing'])          # Sprint 6 C03-T10: the two Stage Fog fields are grates; C03-T11: the two Organ Shutters are gates; C03-T12: Stone Drips is a grate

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
        self.assertEqual(kinds, ['burst'] * 3 + ['grate'] * 3 + ['press'] * 4 + ['sweep'] * 2)          # sweep = the two Hammer Sweepers (T04-T11); burst = three Thunder Coils (Sprint 6 T04-T09); grate = the two Steam Vents (T04-T10) and the wind on the Stormwalk Connector (T04-T06)
        beat = 60 / 120
        for h in self.track['timed_hazards']:
            self.assertAlmostEqual(h['period'] / beat, round(h['period'] / beat), places=2, msg=h['id'] + ' is off the beat grid')
        gates = {g['node'] for g in self.track['checkpoints']}
        respawns = {r['node'] for r in self.track['respawns']}
        points = self.track['points']
        for h in self.track['timed_hazards']:
            if h.get('route'):          # it stands on the deck of a shortcut: its node is only the nearest one, what counts is the distance to a kart that is set back on the road
                for node in respawns:
                    p = points[node - 1]
                    self.assertGreater(math.hypot(p['x'] - h['x'], p['z'] - h['z']), h['length'] / 2 + 5, h['id'] + ' is close to a respawn')
                continue
            for node in range(h['node'] - 2, h['node'] + 3):
                self.assertNotIn(node, gates, h['id'] + ' is within two nodes of a gate')
                self.assertNotIn(node, respawns, h['id'] + ' is within two nodes of a respawn')

    def test_budgets(self):
        collection = (ROOT / audit.track_paths.for_id('machine_reign').collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene')
        life = json.loads((ROOT / audit.track_paths.for_id('machine_reign').life_json).read_text())
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, MODEL_BUDGET, 'the model component budget of the race collection')

    def test_the_shortcut_mouths_are_painted_not_pasted(self):
        """The steel architecture is on, so a corridor floor is not drawn on the main road and the ramps have cheeks."""
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 4 * len(self.track['ramps']))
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
        """A crowd life entry stands on every deck trestle (the terrace is 6 m up, on the slab)."""
        life = json.loads((ROOT / audit.track_paths.for_id('machine_reign').life_json).read_text())
        decks = [i for i in self.track['landmarks'] if i['id'].startswith('deck_') and i['id'].endswith('_trestle_1')]
        self.assertEqual(len(decks), 2)
        crowds = {e['id']: e for e in life if e['asset'].startswith('crowd-tf-')}
        for deck in decks:
            p = deck['position']
            near = [e for e in crowds.values() if math.hypot(e['position'][0] - p['x'], e['position'][2] - p['z']) < 1.0]
            self.assertEqual(len(near), 1, deck['id'] + ' carries one crowd')
            self.assertAlmostEqual(near[0]['position'][1], 6.0, places=2)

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


class FrostfireAuditTest(unittest.TestCase):
    """Frostfire Run (the rescue pass of 2026-10-14): the audit found 80 barrier gaps (up to 2.0 m), 184 nodes with holes in the raised road and 84 ghost solids on the old data, and the
    destructive collision probe 11 of 24 opening trials that ended below the road. The forks start in a lane of a widened road, the Hellfire ramp stands on the take-off abutment of a destroyed bridge,
    three hazards were built."""
    @classmethod
    def setUpClass(cls):
        cls.track = audit.load('frostfire_run')

    def test_barrier_road_and_props_are_solid(self):
        self.assertTrue(self.track.get('corner_miter'), 'Frostfire Run opts in to the corner mitre')
        self.assertEqual(audit.wall_gaps(self.track), [], 'barrier pieces leave a gap a kart can slip through')
        holes, samples = audit.road_holes(self.track)
        self.assertGreater(samples, 50000)
        self.assertEqual(holes, [], 'a slab of the raised road leaves a wedge-shaped hole on the outside of a bend')
        self.assertEqual(audit.ghost_solids(self.track), [], 'a solid prop stands where a kart can drive and has no collider')

    def test_no_mesh_reaches_into_a_route(self):
        """The three forks start in the lane on the outside of the bend they cut off: a lava fall, an ice slab or a peak that stood beside the old line stood in the new one. The audit looks at every vertex of every
        landmark: none lies in the kart volume (the width of the deck, from its surface to 4 m above it) of a shortcut."""
        self.assertEqual(audit.route_intruders(self.track), [], 'a prop stands in the way of a shortcut')
        moved = json.loads(json.dumps(self.track))
        for route in moved['shortcuts']:
            for p in route['points']:
                p['x'] += 6.0                      # the same routes six metres to the side: the audit finds what it was written for
        self.assertGreater(len(audit.route_intruders(moved)), 0)

    def test_routes_start_on_the_outside_and_never_cross_the_road(self):
        """The Low Road bulges to one side of each chord; the route's deck stays on the other side of the road's centre line for as long as it lies on the road (a deck that crosses the road is a ceiling or a lane
        that cuts across the Low Road's lane marks), and where it lies over the road it is level with it."""
        pts = self.track['points']
        for route in self.track['shortcuts']:
            lo, hi = route['node'], route['exit_node']
            sides = set()
            for a, b in zip(route['points'], route['points'][1:]):
                if a.get('air'):
                    continue
                best = min(range(max(0, lo - 3), min(len(pts) - 1, hi + 3)), key=lambda i: (pts[i]['x'] - a['x']) ** 2 + (pts[i]['z'] - a['z']) ** 2)
                n, m = pts[best], pts[best + 1]
                dx, dz = m['x'] - n['x'], m['z'] - n['z']
                u = max(0, min(1, ((a['x'] - n['x']) * dx + (a['z'] - n['z']) * dz) / (dx * dx + dz * dz)))
                px, pz = n['x'] + dx * u, n['z'] + dz * u
                if math.hypot(a['x'] - px, a['z'] - pz) < n.get('width', self.track['width']) / 2 - 1.0:      # the deck's centre lies on the road
                    sides.add(((a['x'] - px) * dz - (a['z'] - pz) * dx) > 0)
                    self.assertLess(abs(a['y'] - (n.get('y', 0) + (m.get('y', 0) - n.get('y', 0)) * u)), .45, route['id'] + ' lies on the road but not level with it')
            self.assertLessEqual(len(sides), 1, route['id'] + ' crosses the centre line of the Low Road')

    def test_no_mountain_stands_over_the_pit_lane(self):
        """The pit lane lay under the snow: the ground plates (80 x 80 m, up to 3 m high) and a peak were placed by their centre, 40 m from the lane, and their bodies reached over it (the kart drove through a
        mountain, found by the pit-lane review captures of 2026-10-15). The audit looks at every vertex of every landmark against the lane's footprint (lane plus apron) up to 4.5 m above it."""
        own = ('ff-pit-', 'tf-pit-', 'ff-garage', 'ff-barrier-a')
        self.assertEqual(audit.pit_intruders(self.track, own=own), [], 'a prop of the world stands over the pit lane')
        moved = json.loads(json.dumps(self.track))
        plate = next(i for i in moved['landmarks'] if i['asset'].endswith('ff-ground-snow-a.glb'))
        bay = moved['pitlane']['bays'][3]
        plate['position'].update(x=bay['lane']['x'], z=bay['lane']['z'], y=0.05)
        self.assertEqual([hit[0] for hit in audit.pit_intruders(moved, own=own)], [plate['id']], 'the audit finds a plate laid over the lane')

    def test_the_audit_finds_the_old_defects(self):
        old = dict(self.track, corner_miter=False)
        self.assertGreater(len(audit.wall_gaps(old)), 60, 'without the mitre the barrier of the bends has gaps')
        self.assertGreater(len(audit.road_holes(old)[0]), 100, 'without the mitre the slabs of the bends leave holes')

    def test_hazards_pass_the_fairness_gate(self):
        self.assertEqual(expanded.check(self.track), [])
        kinds = sorted((h['kind'], h.get('cue', '')) for h in self.track['timed_hazards'])
        self.assertEqual(kinds, [('burst', 'steam')] * 2 + [('grate', 'cinder')] * 2 + [('grate', 'heat')] * 2 + [('grate', 'icefall')] * 3 + [('grate', 'icewind')] + [('grate', 'thermal')] * 8)          # icefall: the Icefall Signals (Sprint 6 F05-T11), cinder: the Cinder Drifts (F05-T12)
        beat = 60 / 140
        for h in self.track['timed_hazards']:
            self.assertAlmostEqual(h['period'] / beat, round(h['period'] / beat), places=2, msg=h['id'] + ' is off the beat grid')
        gates = {g['node'] for g in self.track['checkpoints']}
        respawns = {r['node'] for r in self.track['respawns']}
        points = self.track['points']
        for h in self.track['timed_hazards']:
            if h.get('route'):                       # it stands beside the road in its own frame, so its node says nothing: the metres between the field and the place a kart is set back to count (Sprint 6 F05-T10)
                for node in gates | respawns:
                    p = points[node - 1]
                    self.assertGreater(math.dist((p['x'], p['z']), (h['x'], h['z'])), max(h['length'], h['width']) / 2 + 10, '%s is too near to the gate or respawn at node %d' % (h['id'], node))
                continue
            for node in range(h['node'] - 1, h['node'] + 2):
                self.assertNotIn(node, gates, h['id'] + ' is within a node of a gate')
                self.assertNotIn(node, respawns, h['id'] + ' is within a node of a respawn')

    def test_budgets(self):
        collection = (ROOT / audit.track_paths.for_id('frostfire_run').collection).read_text()
        self.assertLessEqual(collection.count('embedded_instances'), 1400, 'the collider budget of the generated scene')
        life = json.loads((ROOT / audit.track_paths.for_id('frostfire_run').life_json).read_text())
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, MODEL_BUDGET, 'the model component budget of the race collection')

    def test_the_forks_are_painted_not_pasted(self):
        """The steel (plate) architecture is on: a deck is not drawn on the main road, the fork is painted, the ramps have cheeks, and a deck that overlaps the road is lifted off it."""
        pal = self.track['palette']
        self.assertEqual(pal.get('masonry'), 'steel')
        self.assertGreater(pal.get('deck_lift', 0), .015)
        self.assertTrue(pal.get('frost_blend'))
        self.assertEqual(len(ramp_supports(self.track)), 4 * len(self.track['ramps']))
        for key in ('ramp_safe', 'ramp_risk', 'route_mark', 'kerb_a', 'corridor_floor'):
            self.assertIn(key, pal)
        for route in self.track['shortcuts']:
            node = self.track['points'][route['node'] - 1]
            self.assertGreater(node['width'], route['width'] * 2.4, route['id'] + ': the road is not wide enough at the fork to hold the lane')

    def test_the_hellfire_ramp_stands_on_the_destroyed_bridge(self):
        leap = next(r for r in self.track['ramps'] if r['id'] == 'leap_kicker')
        self.assertIs(leap.get('body'), False)
        items = {i['id']: i for i in self.track['landmarks']}
        for key in ('leap_ruin_1', 'leap_ruin_2'):
            self.assertIn(key, items)
        self.assertTrue(items['leap_ruin_1']['asset'].endswith('ff-leap-takeoff.glb'))
        self.assertTrue(items['leap_ruin_2']['asset'].endswith('ff-leap-landing.glb'))
        route = next(r for r in self.track['shortcuts'] if r['id'] == 'hellfire_leap')
        for key, wanted in (('leap_ruin_1', 'the foot of the ramp'), ('leap_ruin_2', 'the far edge of the gap')):
            p = items[key]['position']
            near = min(math.hypot(p['x'] - q['x'], p['z'] - q['z']) for q in route['points'])
            self.assertLess(near, 40.0, key + ' stands at ' + wanted)
            self.assertAlmostEqual(p['y'], route['points'][0]['y'], delta=2.7, msg=key + ' stands at the level of the deck')

    def test_the_mouths_are_sealed(self):
        from track_mouths import mouth_walls, mouth_connectors
        seals = mouth_walls(self.track, True, ('corridor', 'bridge'))
        links = mouth_connectors(self.track, seals)
        self.assertGreaterEqual(len(seals), 12, 'three routes and the pit lane have two openings each')
        for prefix, wanted in (('mouth_wall_', seals), ('mouth_link_', links)):
            placed = [i for i in self.track['landmarks'] if i['id'].startswith(prefix)]
            self.assertEqual(len(placed), len(wanted), prefix + ' piece was skipped for lack of room')
            for item in placed:
                self.assertEqual(len(item.get('collision_boxes', [])), 1, item['id'] + ' is a barrier and needs its box')

    def test_the_gates_of_valhalla_stand_beyond_the_barrier(self):
        import track_geometry as tg
        arches = [i for i in self.track['landmarks'] if i['id'].startswith('valhalla_arch_')]
        self.assertGreaterEqual(len(arches), 2, 'the finale is announced by at least two arches')
        for item in arches:
            self.assertEqual(len(item['collision_boxes']), 2, item['id'] + ' has a solid tower either side')
            p, yaw = item['position'], item['yaw']
            for box in item['collision_boxes']:
                bx, bz = box['position']['x'] * item['scale'][0], box['position']['z']
                x, z = p['x'] + math.cos(yaw) * bx + math.sin(yaw) * bz, p['z'] - math.sin(yaw) * bx + math.cos(yaw) * bz
                inner = tg.main_distance(self.track, x, z) - box['size'][0] * item['scale'][0] / 2
                self.assertGreater(inner, self.track['shoulder'] - .25, item['id'] + ' has a tower inside the barrier line')

    def test_the_hazard_hardware_stands_behind_the_barrier(self):
        import track_geometry as tg
        items = [i for i in self.track['landmarks'] if i['id'].startswith(('ice_ledge_', *(f'lava_vent_{k}_stack' for k in range(1, 9)), 'steam_vent_1_stack', 'steam_vent_2_stack'))]
        self.assertGreaterEqual(len(items), 13, 'three ledges and ten stacks')
        for item in items:
            p = item['position']
            self.assertGreater(tg.main_distance(self.track, p['x'], p['z']), self.track['shoulder'] - .25, item['id'] + ' stands inside the barrier line')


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
        self.assertEqual(kinds, ['burst'] * 2 + ['grate'] * 3 + ['press'] * 7 + ['sweep'] * 2 + ['swing'] * 2)          # Sprint 6 I01-T09: the two Resonance Hammers; I01-T10: the two Hot Grates; I01-T11: the two Scaffold Sweeps; I01-T12: the Forge Grate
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
        for prefix, count in (('jet_grate', 2), ('jet_rack', 2), ('lift_pump', 2), ('hammer_boom', 2)):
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
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, MODEL_BUDGET, 'the model component budget of the race collection')

    def test_the_shortcut_mouths_and_the_ramps_are_built_in_steel(self):
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 4 * len(self.track['ramps']))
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

    def test_the_mouths_of_the_catwalk_cut_are_sealed(self):
        """The Catwalk Cut is a bridge route; the seal helper of Iron Chorus that Razorline calls sealed corridors only, and the end trials of the Thunderforge integration pass (`openingend_*`) found two kart
        escapes at its mouths (2 of 12), re-measured on 2026-10-15 (a kart ended 3.5-4.3 m outside the road edge). Every piece `track_mouths` computes is a barrier landmark with a box now (the pit lane stays as it
        was: its data is frozen)."""
        from track_mouths import mouth_walls, mouth_connectors
        seals = mouth_walls(self.track, False, ('corridor', 'bridge'))
        links = mouth_connectors(self.track, seals)
        self.assertGreaterEqual(len(seals), 4, 'the Catwalk Cut has two openings')
        for prefix, wanted in (('mouth_wall_', seals), ('mouth_link_', links)):
            placed = [i for i in self.track['landmarks'] if i['id'].startswith(prefix)]
            self.assertEqual(len(placed), len(wanted), prefix + ' piece was skipped for lack of room')
            for item in placed:
                self.assertEqual(len(item.get('collision_boxes', [])), 1, item['id'] + ' is a barrier and needs its box')
            for x, _y, z, _w, _h, length, yaw, _pitch in wanted:
                near = [i for i in placed if math.hypot(i['position']['x'] - x, i['position']['z'] - z) < .05]
                self.assertEqual(len(near), 1, f'no {prefix} piece at ({x:.1f}, {z:.1f})')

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
        self.assertEqual(kinds, ['burst'] * 2 + ['gate'] * 4 + ['grate'] * 4 + ['press'] * 6)       # R02-T12: the two Deck Rivets are `grate` hazards (cue rivets); R02-T09: the two Razorline Shutters are `gate` hazards; R02-T11: the two Cargo Sliders are `gate` hazards too; R02-T10: the two Gravel & Dust fields are `grate` hazards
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
        self.assertLessEqual(len(life) + len(self.track['chunks']) + 12 * 6 + 18 + 8, MODEL_BUDGET, 'the model component budget of the race collection')

    def test_the_fork_and_the_ramps_are_built_in_steel(self):
        self.assertEqual(self.track['palette'].get('masonry'), 'steel')
        self.assertEqual(len(ramp_supports(self.track)), 4 * len(self.track['ramps']))
        for key in ('ramp_safe', 'ramp_risk', 'route_mark', 'kerb_a', 'hazard_gold'):
            self.assertIn(key, self.track['palette'])
        route = self.track['shortcuts'][0]
        flush = [p['y'] for p in route['points'] if not p.get('air') and p['y'] < .1]
        self.assertTrue(all(y in (0.0, .025) for y in flush), 'the flush deck lies 2.5 cm above the asphalt (no z-fighting with the painted fork)')


if __name__ == '__main__':
    unittest.main()
