"""Geometry and navigation contract (tools/validation/track_contract.py): the shipped tracks pass, and each rule catches a broken copy of real track data."""
import copy, json, sys, unittest
from unittest import mock
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import track_contract as contract           # noqa: E402
import track_geometry                       # noqa: E402
import track_paths                          # noqa: E402


def load(track_id):
    return json.loads((ROOT / track_paths.for_id(track_id).track_json).read_text())


def kinds(found, line=None):
    return {f['kind'] for f in found if line is None or f['line'] == line}


class Shipped(unittest.TestCase):
    def test_every_registered_track_keeps_the_contract(self):
        for paths in track_paths.tracks(ROOT):
            errors, _ = contract.check(load(paths.id), paths.id)
            self.assertEqual(errors, [], paths.id)

    def test_limits_come_from_the_kart_tuning(self):
        self.assertEqual(contract.tuning(), dict(radius=.85, ride_height=.28, ground_snap=.65))


class Broken(unittest.TestCase):
    """Razorline Riot has no known finding, so every finding below is the injected defect."""

    def setUp(self):
        self.track = load('razorline_riot')

    def test_a_lap_that_does_not_close(self):
        self.track['points'].append(copy.deepcopy(self.track['points'][0]))          # last node on top of node 1
        self.assertEqual(kinds(contract.centreline(self.track)), {'segment'})
        self.setUp()
        del self.track['points'][-5:]                                                 # a hole before the line
        self.assertIn('segment', kinds(contract.centreline(self.track)))

    def test_a_kink(self):
        self.track['points'][50]['x'] += 4.0
        self.assertIn('turn', kinds(contract.centreline(self.track)))

    def test_width_and_shoulder(self):
        self.track['points'][40]['width'] += 6.0
        self.assertEqual(kinds(contract.widths(self.track)), {'width'})
        self.setUp()
        self.track['points'][40]['shoulder'] = float('nan')
        self.assertEqual(kinds(contract.widths(self.track)), {'width'})

    def test_barrier_gaps(self):
        self.assertIn('wall_gap', kinds(contract.contacts(dict(self.track, corner_miter=False))))

    def raise_the_road_over_the_pit_exit(self):
        exit_node = self.track['pitlane']['exit_node']
        for point in self.track['points'][exit_node - 12:exit_node + 6]:          # the defect found on Cathedral Circuit: the road rises, the lane stays flat
            point['y'] = .5

    def test_a_raised_road_over_the_pit_exit(self):
        self.raise_the_road_over_the_pit_exit()
        with mock.patch.object(track_geometry, 'pit_merge_ramps', return_value=[]):      # no ramp: the contract still sees the step (C03-T13 added the ramp, this keeps the rule proven)
            self.assertIn('step', kinds(contract.navigation(self.track), 'pit'))

    def test_the_pit_exit_ramp_closes_that_step(self):
        self.raise_the_road_over_the_pit_exit()
        self.assertNotIn('step', kinds(contract.navigation(self.track), 'pit'))           # the same raised road, with the ramp track_geometry.pit_merge_ramps lays in front of the deck edge

    def test_a_wall_on_the_racing_line(self):
        node = self.track['points'][60]
        self.track['landmarks'].append(dict(id='stray', asset='x.glb', yaw=0, position=dict(x=node['x'], y=node.get('y', 0), z=node['z']),
                                            collision_boxes=[dict(id='box', position=dict(x=0, y=.8, z=0), size=[1, 1.6, 1])]))
        self.assertEqual(kinds(contract.navigation(self.track)), {'blocked'})

    def test_a_pit_lane_that_ends_beside_the_road(self):
        self.track['pitlane']['points'][-1]['x'] += 25.0
        self.assertIn('joint', kinds(contract.pit_joints(self.track)))


class Known(unittest.TestCase):
    known = [dict(track='t', kind='step', line='pit', x=0, z=0, value=.32), dict(track='t', kind='blocked', line='main', x=50, z=0, value=.7)]

    def found(self, step=.32, gap=.7):
        return [contract.finding('step', 'pit', step, 0, 0, 'step'), contract.finding('blocked', 'main', gap, 50, 0, 'wall')]

    def test_known_findings_are_notes(self):
        errors, notes = contract.compare('t', self.found(), self.known)
        self.assertEqual((errors, len(notes)), ([], 2))

    def test_worse_values_fail(self):
        self.assertTrue(contract.compare('t', self.found(step=.4), self.known)[0])
        self.assertTrue(contract.compare('t', self.found(gap=.5), self.known)[0])

    def test_a_vanished_known_finding_must_be_removed(self):
        errors, _ = contract.compare('t', self.found()[:1], self.known)
        self.assertEqual(len(errors), 1)
        self.assertIn('no longer occurs', errors[0])


if __name__ == '__main__':
    unittest.main()
