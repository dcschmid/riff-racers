"""Sprint 6 C03-T05: the CRYPT PASSAGE (route id `cloister_cut`, display name since this package) of Cathedral Circuit.

It was a free bonus: a nearly straight corridor 6 m wide in which a wall had to be hit from 6.5 m/s to count. It is now a narrow S with a wall touch counting from 4 m/s and a row of low
vault ribs between its two gates, and only a clean run earns the strong exit boost (a failed route forfeits it). The checks read the generated track data (track.json), so they fail when the generator and the data drift apart."""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/track.json').read_text())


def heading(p, q):
    return math.atan2(q['x'] - p['x'], q['z'] - p['z'])


def wrap(a):
    return math.atan2(math.sin(a), math.cos(a))


class CryptPassageTest(unittest.TestCase):
    def setUp(self):
        self.route = next(r for r in TRACK['shortcuts'] if r['id'] == 'cloister_cut')
        self.pts = self.route['points']

    def test_name_width_and_penalty(self):
        r = self.route
        self.assertEqual((r['name'], r['label']), ('CRYPT PASSAGE', 'CRYPT PASSAGE'))
        self.assertEqual(r['kind'], 'corridor')
        self.assertLessEqual(r['width'], 5.4)
        self.assertLessEqual(r['wall_penalty']['min_severity'], 4.5, 'a wall touch from about 4 m/s counts')
        self.assertGreaterEqual(r['wall_penalty']['speed_factor'], .4)
        self.assertGreater(r.get('ai_line_mistakes', 0), 0, 'the AI line slips reach the passage')
        self.assertGreaterEqual(r['exit_strength'] * r['exit_duration'], 9.0, 'the clean-run reward is a pad-sized boost (it was 5 m/s for 0.5 s)')

    def test_it_is_an_s_and_the_merge_is_straight(self):
        pts = self.pts
        heads = [heading(p, q) for p, q in zip(pts, pts[1:])]
        a, b = pts[0], pts[-1]
        chord = heading(a, b)
        rel = [math.degrees(wrap(h - chord)) for h in heads]
        self.assertGreater(max(rel), 12)
        self.assertLess(min(rel), -12)
        kinks = [abs(math.degrees(wrap(h1 - h0))) for h0, h1 in zip(heads, heads[1:])]
        self.assertLessEqual(max(kinks), 22, 'no kink sharper than 22 degrees (the engine bot hit the wall at 24)')
        # the mouth leg and the last 18 m run on the chord, so the fork gate and the merge keep their approach
        self.assertLess(abs(rel[0]), .5)
        tail = 0.0
        for p, q, r_ in reversed(list(zip(pts, pts[1:], rel))):
            if abs(r_) > 3.0:
                break
            tail += math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        self.assertGreaterEqual(tail, 18.0, 'a straight run before the merge')
        # the merge angle against the road is small (no oblique collision)
        n = self.route['exit_node']
        road = heading(TRACK['points'][n - 1], TRACK['points'][n])
        self.assertLess(abs(math.degrees(wrap(heads[-1] - road))), 8.0)

    def test_ribs_stand_between_the_gates_on_the_walls_and_are_scenery(self):
        ribs = [l for l in TRACK['landmarks'] if l['id'].startswith('crypt_rib')]
        self.assertGreaterEqual(len(ribs), 7)
        pts = self.pts
        half = self.route['width'] / 2 + .35
        for rib in ribs:
            self.assertEqual(rib['asset'].split('/')[-1], 'cath-crypt-rib.glb')
            self.assertEqual(rib['scale'][1:], [1, 1], 'the ridge beam is 2.5 m long: only the width follows the corridor')
            self.assertNotIn('collision_boxes', rib)
            x, z = rib['position']['x'], rib['position']['z']
            best, leg = 1e9, None
            for p, q in zip(pts, pts[1:]):
                ex, ez = q['x'] - p['x'], q['z'] - p['z']
                u = max(0, min(1, ((x - p['x']) * ex + (z - p['z']) * ez) / (ex * ex + ez * ez)))
                d = math.hypot(x - p['x'] - ex * u, z - p['z'] - ez * u)
                if d < best:
                    best, leg = d, math.atan2(ex, ez)
            self.assertLess(best, .05, rib['id'] + ': on the centre line of the passage')
            # the rib's X axis crosses the passage: its yaw is the heading of the leg
            self.assertLess(abs(math.degrees(wrap(rib['yaw'] - leg))), 1.0, rib['id'])
            self.assertAlmostEqual(rib['scale'][0] * 2.95, half, delta=.02, msg=rib['id'] + ': pilasters on the wall lines')
        ids = {r['id'] for r in ribs}
        self.assertEqual(len(ids), len(ribs))

    def test_ribs_keep_clear_of_the_main_road(self):
        ribs = [l for l in TRACK['landmarks'] if l['id'].startswith('crypt_rib')]
        road = TRACK['points']
        for rib in ribs:
            x, z = rib['position']['x'], rib['position']['z']
            yaw = rib['yaw']
            for side in (-1, 1):
                lx, lz = x + math.cos(yaw) * side * 3.0, z - math.sin(yaw) * side * 3.0
                d = 1e9
                for p, q in zip(road, road[1:]):
                    ex, ez = q['x'] - p['x'], q['z'] - p['z']
                    u = max(0, min(1, ((lx - p['x']) * ex + (lz - p['z']) * ez) / (ex * ex + ez * ez)))
                    d = min(d, math.hypot(lx - p['x'] - ex * u, lz - p['z'] - ez * u) - p['width'] / 2)
                self.assertGreater(d, 4.5, rib['id'] + ': a pilaster stands on or beside the main road')


if __name__ == '__main__':
    unittest.main()
