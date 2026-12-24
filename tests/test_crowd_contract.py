"""Sprint 6 G09: the spectator checker sees a terrace in a drive corridor and leaves one above it alone (docs/crowd-lod.md). The five tracks themselves are checked by
tools/validation/validate.py."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import crowd_contract                                              # noqa: E402

BASE = ROOT / 'game/worlds/metal/razorline_riot'
TRACK = json.loads((BASE / 'track.json').read_text())
LIFE = json.loads((BASE / 'life.json').read_text())
BLOCK = next(e for e in LIFE if e['id'] == 'crowd_4')


def placed(x, y, z):
    """The track without its stands, and one terrace at the given place."""
    track = dict(TRACK, landmarks=[])
    block = copy.deepcopy(BLOCK)
    block['position'] = [x, y, z]
    return crowd_contract.check(track, [block], 'razorline_riot')


class CrowdContract(unittest.TestCase):
    def test_the_two_places_that_were_wrong_are_clear(self):
        track = dict(TRACK, landmarks=[i for i in TRACK['landmarks'] if i['id'] == 'finale_stand_4'])
        self.assertEqual(crowd_contract.check(track, [BLOCK], 'razorline_riot'), [])

    def test_a_terrace_on_the_road(self):
        node = TRACK['points'][220]
        self.assertTrue(any('reaches into the road' in e for e in placed(node['x'], node.get('y', 0), node['z'])))

    def test_a_terrace_in_the_pit_lane(self):
        point = TRACK['pitlane']['points'][len(TRACK['pitlane']['points']) // 2]
        self.assertTrue(any('the pit lane' in e for e in placed(point['x'], 0, point['z'])))

    def test_a_terrace_high_above_the_road(self):
        node = TRACK['points'][220]
        self.assertEqual(placed(node['x'], node.get('y', 0) + 8, node['z']), [])

    def test_only_the_end_of_a_terrace_in_the_corridor(self):
        """The case the generator missed: the centre is clear of the barrier, an end is not."""
        old = placed(462.199, 0.0, 216.871)
        self.assertTrue(any('reaches into the road' in e for e in old), old)

    def test_more_blocks_than_the_budget(self):
        track = dict(TRACK, landmarks=[])
        self.assertEqual(crowd_contract.budgets(track, [BLOCK] * crowd_contract.BLOCKS), [])
        over = crowd_contract.budgets(track, [BLOCK] * (crowd_contract.BLOCKS + 12))          # 68 terraces of 19291 triangles: over both limits
        self.assertTrue(any('crowd blocks, budget' in e for e in over), over)
        self.assertTrue(any('crowd block triangles, budget' in e for e in over), over)

    def test_a_terrace_that_swings_as_one_block(self):
        track = dict(TRACK, landmarks=[])
        self.assertFalse(any('as one block' in e for e in crowd_contract.budgets(track, [BLOCK])))
        moved = dict(BLOCK, environment_animation={'type': 'oscillate', 'amplitude': .2, 'speed': 2})
        self.assertTrue(any('as one block' in e for e in crowd_contract.budgets(track, [moved])))


if __name__ == '__main__':
    unittest.main()
