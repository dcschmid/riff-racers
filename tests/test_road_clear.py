"""No scenery lies on the driving surface: a ground plate, the rock under a terrace or any other landmark without a collision box that reaches over the asphalt is a wall the kart drives through
(Sprint 6 F05-T01: three plinths and three snow plates on Frostfire Run, up to 9 m inside the edge). Pieces that belong on or over the road are named here, per track.
"""
import json, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import collision_audit  # noqa: E402
import track_geometry  # noqa: E402
import track_paths  # noqa: E402

EDGE = -.5                    # a prop may touch the outer half metre: the edge line and the kerb
ON_THE_ROAD = {
    'iron_chorus': {'iron-flame-grate': 'floor plate of a flame jet', 'start-grid': 'grid paint', 'giant-guitar': 'the neck of the guitar is painted into the road, 15 cm at most'},
    'razorline_riot': {'iron-flame-grate': 'floor plate of a flame jet', 'razor-kick-plates': 'service plates before the container ramps',
                       'razor-core-chains': 'chains over the lane, the lowest link 2.3 m up'},
    'cathedral_of_ash': {'cath-landing-clean': 'landing paint', 'cath-landing-perfect': 'landing paint'},
    'machine_reign': {'tf-hop-landing': 'landing paint', 'tf-hop-landing-safe': 'landing paint', 'tf-vent-stack': 'floor plate of a steam vent'},
    'frostfire_run': {'ff-steam-grate': 'floor plate of a steam vent', 'ff-thermal-field': 'floor plate of a thermal field', 'ff-ice-field': 'floor plate of an icefall, 8 cm at most', 'ff-cinder-bed': 'painted bed of a Cinder Drift, 10 cm at most',
                      'ff-landing-frost': 'landing paint', 'ff-landing-safe': 'landing paint'},
}
# Real faults that are not repaired yet, by id: remove the line together with the fault.
KNOWN = {'cathedral_of_ash': {'gallery_pier_1'}}      # F05-T01: a ruined pier of the Choir Gallery stands 3 m inside the road at node 193 (side -1), without a collider

# The largest step (m) on the centre line from one road slab to the next. Frostfire Run has `true_slope`; on the others every slab of a bend on a slope still lies too flat: a value here may
# only go down.
STEP = {'iron_chorus': .19, 'razorline_riot': .075, 'cathedral_of_ash': .09, 'machine_reign': .175, 'frostfire_run': .035}


class RoadClear(unittest.TestCase):
    def test_no_scenery_lies_on_the_asphalt(self):
        for name, allowed in ON_THE_ROAD.items():
            track = json.loads((ROOT / track_paths.for_id(name).track_json).read_text())
            found = [hit for hit in collision_audit.road_intruders(track, margin=EDGE) if hit[1] not in allowed and hit[0] not in KNOWN.get(name, ())]
            self.assertEqual(found, [], '%s: (landmark, module, node, metres above the road)' % name)

    def test_the_check_sees_a_plate_whose_corners_lie_beside_the_road(self):
        track = json.loads((ROOT / track_paths.for_id('frostfire_run').track_json).read_text())
        node = track['points'][1]
        plate = dict(id='probe', asset='assets/processed/metal/ff-ground-snow-b.glb', position=dict(x=node['x'], y=.11, z=node['z']), yaw=.4)
        self.assertEqual([hit[0] for hit in collision_audit.road_intruders(track, [plate])], ['probe'])
        plate['position']['y'] = -4.0                                  # the same plate under the road is out of the way
        self.assertEqual(collision_audit.road_intruders(track, [plate]), [])

    def test_no_step_from_road_slab_to_road_slab(self):
        for name, limit in STEP.items():
            track = json.loads((ROOT / track_paths.for_id(name).track_json).read_text())
            self.assertLessEqual(collision_audit.road_steps(track)[0], (limit, 999), name)

    def test_true_slope_is_what_takes_the_steps_away(self):
        track = json.loads((ROOT / track_paths.for_id('frostfire_run').track_json).read_text())
        old = dict(track, true_slope=False)
        for lateral in (-5, 0, 5):
            self.assertLess(collision_audit.road_steps(track, lateral)[0][0], .5 * collision_audit.road_steps(old, lateral)[0][0], lateral)
        self.assertGreater(collision_audit.road_steps(old)[0][0], .12)

    def test_the_visible_deck_strips_cover_the_deck_slab(self):
        track = json.loads((ROOT / track_paths.for_id('frostfire_run').track_json).read_text())
        slabs, strips = track_geometry.deck_geometry(track), track_geometry.deck_strips(track)
        gaps, k = [bool(entry[1][0]['gap']) for entry in track_geometry.deck_slabs(track)], 0
        self.assertEqual(len(gaps), len(slabs))
        self.assertEqual(len(strips), 3 * len(slabs) - sum(gaps))                                       # beside the crevasse of the summit (F05-T08) there is a shoulder on one side only
        for slab, gap in zip(slabs, gaps):
            body, *sides = strips[k:k + (2 if gap else 3)]
            k += 1 + len(sides)
            self.assertAlmostEqual(body[3] + sum(s[3] for s in sides), slab[3])                          # as wide as the slab
            self.assertAlmostEqual(body[1] - body[4] / 2, slab[1] - slab[4] / 2)                         # the same underside
            self.assertAlmostEqual(body[1] + body[4] / 2, slab[1] + slab[4] / 2 - .2)                    # and nothing of it at the height of the asphalt


if __name__ == '__main__':
    unittest.main()
