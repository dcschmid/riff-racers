"""The plan and the judge of the real-engine collision probe (tools/validation/collision_probe.py), without the engine: what it drives, at which speed, and what it calls a failure.

The opening trials and the boost variant were added with the integration pass of Thunderforge (2026-10-14): a kart that bounced along the barrier into the pocket beside the Furnace Cut's mouth drove
off the plateau, and nothing in the probe could see it. The judge is tested with synthetic results: an end state 15 m off the road must fail, a plane crossing on the outside of a bend must be excused.
"""
import json, os, sys, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
sys.path.insert(0, str(ROOT / 'tools/validation'))
os.environ.setdefault('RIFF_TRACK', 'machine_reign')
import collision_probe as probe                                                   # noqa: E402


class CollisionProbePlanTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.track = json.loads((ROOT / 'game/worlds/metal/machine_reign/track.json').read_text())

    def test_every_opening_is_driven_into_and_driven_past(self):
        plan = probe.trials(self.track, jumps=False, shoulders=False)
        openings = [t for t in plan if t['kind'] == 'opening']
        gaps = sum(len(r.get('openings', [])) for r in self.track['shortcuts']) + len(self.track['pitlane']['openings'])
        self.assertEqual(gaps, 8, 'three routes and the pit lane have two openings each')
        straight = [t for t in openings if t['id'].startswith('opening_')]
        ends = [t for t in openings if t['id'].startswith('openingend_')]
        self.assertEqual(len(straight), gaps, 'one straight run along the barrier past every opening')
        self.assertEqual(len(ends), 2 * gaps, 'a hit near each end of every opening')
        for t in openings:
            self.assertTrue(t.get('debug'), t['id'] + ' records its whole trace: a recovery must not hide an escape')

    def test_the_boost_variant_is_faster_and_harder(self):
        normal = probe.trials(self.track)
        boost = probe.trials(self.track, boost=True)
        count = lambda plan, kind: sum(1 for t in plan if t['kind'] == kind)
        for kind in ('wall', 'prop', 'body', 'opening'):
            self.assertEqual(count(normal, kind), count(boost, kind), kind + ' trials are the same solids at another speed')
        self.assertEqual(count(normal, 'jump') - count(boost, 'jump'), 6, 'three boost speeds instead of six ordinary ones, for each of the two twin ramps')
        speed = lambda plan, kind: max(t['speed'] for t in plan if t['kind'] == kind)
        self.assertEqual((speed(normal, 'wall'), speed(boost, 'wall')), (24, 36))
        self.assertEqual((speed(normal, 'prop'), speed(boost, 'prop')), (18, 30))
        self.assertEqual({t['speed'] for t in boost if t['kind'] == 'jump' and not t.get('shoulder')}, {32, 36, 38})

    def result(self, trial, x, z, y, crossed=0, recov=0):
        return dict(id=trial['id'], crossed=str(crossed), max_s='1.0', final_s='1.0', inside='0', depth='-9', walls='3', recov=str(recov), speed='10', end_x=str(x), end_z=str(z), end_y=str(y), trace=[])

    def test_the_judge_fails_a_kart_that_left_the_track_and_excuses_a_plane_artefact(self):
        wall = next(t for t in probe.trials(self.track, jumps=False, shoulders=False) if t['kind'] == 'wall')
        node = min(self.track['points'], key=lambda p: (p['x'] - wall['x']) ** 2 + (p['z'] - wall['z']) ** 2)
        on_road = self.result(wall, node['x'], node['z'], node.get('y', 0) + .3, crossed=1)
        probe.EXCUSED.clear()
        self.assertTrue(probe.judge(self.track, wall, on_road)[0], 'a plane crossing that ends on the road is the plane artefact of a bend')
        self.assertEqual(probe.EXCUSED, [wall['id']])
        off = self.result(wall, node['x'] + 15, node['z'], node.get('y', 0) - 8, crossed=1)
        self.assertFalse(probe.judge(self.track, wall, off)[0], 'ended 15 m off the road and 8 m below it: the Furnace Cut escape')

    def test_the_judge_reads_the_trace_of_an_opening_trial(self):
        opening = next(t for t in probe.trials(self.track, jumps=False, shoulders=False) if t['kind'] == 'opening')
        node = min(self.track['points'], key=lambda p: (p['x'] - opening['x']) ** 2 + (p['z'] - opening['z']) ** 2)
        good = self.result(opening, node['x'], node['z'], node.get('y', 0) + .3)
        good['trace'] = [(node['x'], node.get('y', 0) + .3, node['z'])]
        self.assertTrue(probe.judge(self.track, opening, good)[0])
        escaped = dict(good, trace=good['trace'] + [(node['x'] + 15, node.get('y', 0) - 4, node['z'])])      # the recovery put the kart back, the trace remembers
        self.assertFalse(probe.judge(self.track, opening, escaped)[0], 'a recovery must not hide an escape')


if __name__ == '__main__':
    unittest.main()
