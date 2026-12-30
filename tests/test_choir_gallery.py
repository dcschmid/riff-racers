"""Sprint 6 C03-T06: the CHOIR GALLERY (route id `broken_gallery`, display name since this package) of Cathedral Circuit.

The route keeps its data and its risk (a 22 m gap that needs about 17 m/s at the lip, a fall into the flooded yard below that); this package gives it the name and a gothic frame: four pointed
stone arches (`cath-choir-arch`) astride the deck, three on the climb and one at the end of the landing platform. The checks read the generated track data (track.json), so they fail when the
generator and the data drift apart: the arches are scenery only, stand on the centre line, never over the lip run-up or the descent (the merge must stay in view) and keep their piers off the main road."""
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACK = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/track.json').read_text())


def project(pts, x, z):
    """(distance to the polyline, arc length of the closest point) of (x, z) on the route polyline."""
    best, arc, run = 1e9, 0.0, 0.0
    for p, q in zip(pts, pts[1:]):
        ex, ez = q['x'] - p['x'], q['z'] - p['z']
        length = math.hypot(ex, ez)
        u = max(0.0, min(1.0, ((x - p['x']) * ex + (z - p['z']) * ez) / (length * length)))
        d = math.hypot(x - p['x'] - ex * u, z - p['z'] - ez * u)
        if d < best:
            best, arc = d, run + length * u
        run += length
    return best, arc


class ChoirGalleryTest(unittest.TestCase):
    def setUp(self):
        self.route = next(r for r in TRACK['shortcuts'] if r['id'] == 'broken_gallery')
        self.pts = self.route['points']
        self.arches = [l for l in TRACK['landmarks'] if l['id'].startswith('choir_arch')]

    def test_name_and_risk_are_kept(self):
        r = self.route
        self.assertEqual((r['name'], r['label']), ('CHOIR GALLERY', 'CHOIR GALLERY'))
        self.assertEqual(r['kind'], 'bridge')
        self.assertGreaterEqual(r.get('ai_min_speed', 0), 15, 'the gap still needs speed: that is the route\'s own risk')
        self.assertEqual(sum(1 for p in self.pts if p.get('air')), 2, 'one airborne leg (ramp centre to lip)')

    def test_four_arches_scenery_only(self):
        self.assertEqual(len(self.arches), 4)
        self.assertEqual(len({a['id'] for a in self.arches}), 4)
        for a in self.arches:
            self.assertEqual(a['asset'].split('/')[-1], 'cath-choir-arch.glb')
            self.assertNotIn('collision_boxes', a, a['id'] + ': scenery, the deck and the gap are the only obstacles')

    def test_arches_stand_astride_the_deck_on_the_climb_and_the_platform(self):
        pts = self.pts
        arcs, run = [], 0.0
        for p, q in zip(pts, pts[1:]):
            arcs.append(run)
            run += math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        arcs.append(run)
        air = [i for i, p in enumerate(pts) if p.get('air')]
        ramp_foot, lip = arcs[air[0] - 1], arcs[air[-1]]            # the ramp starts at the point before its centre; the lip is the last airborne point
        platform_end = max(arcs[i] for i in range(len(pts)) if not pts[i].get('air') and pts[i]['y'] >= pts[air[-1]]['y'] - 2.0 and arcs[i] > lip)
        for a in self.arches:
            d, s = project(pts, a['position']['x'], a['position']['z'])
            self.assertLess(d, .1, a['id'] + ': on the centre line of the deck')
            on_climb = 30.0 <= s <= ramp_foot - 4.0
            on_platform = lip + 20.0 <= s <= platform_end
            self.assertTrue(on_climb or on_platform, '%s at %.1f m: on the climb (30 to %.1f) or on the platform (%.1f to %.1f), never over the ramp, the gap, the touch-down or the descent' % (a['id'], s, ramp_foot - 4.0, lip + 20.0, platform_end))
            y_deck = None
            for (p, q), s0, s1 in zip(zip(pts, pts[1:]), arcs, arcs[1:]):
                if s0 <= s <= s1 and s1 > s0:
                    y_deck = p['y'] + (q['y'] - p['y']) * (s - s0) / (s1 - s0)
            self.assertAlmostEqual(a['position']['y'], y_deck, delta=.05, msg=a['id'] + ': the piers stand on the deck surface')
        self.assertEqual(sum(1 for a in self.arches if project(pts, a['position']['x'], a['position']['z'])[1] < ramp_foot), 3, 'three arches on the climb')

    def test_arch_plinths_clear_the_deck_and_keep_off_the_main_road(self):
        """The plinth of the 1.0 model spans 2.5 to 4.0 m off the centre line; the placement scale across the deck moves the inner face past the kerbs (half width 2.9 m, the collision audit keeps 0.3 m more)
        and the outer face towards the road, which must stay more than 5 m from the asphalt (the barrier line is 4 m beyond it)."""
        road = TRACK['points']
        half = self.route['width'] / 2
        for a in self.arches:
            kx = (a.get('scale') or [1, 1, 1])[0]
            inner, outer = 2.5 * kx, 4.0 * kx
            self.assertGreaterEqual(inner, half + .3, a['id'] + ': the inner plinth face stands on the kerb band of the deck (scale %.2f)' % kx)
            x, z, yaw = a['position']['x'], a['position']['z'], a['yaw']
            for side in (-1, 1):
                px, pz = x + math.cos(yaw) * side * outer, z - math.sin(yaw) * side * outer     # the outer face of the plinth
                d = 1e9
                for p, q in zip(road, road[1:]):
                    ex, ez = q['x'] - p['x'], q['z'] - p['z']
                    u = max(0, min(1, ((px - p['x']) * ex + (pz - p['z']) * ez) / (ex * ex + ez * ez)))
                    d = min(d, math.hypot(px - p['x'] - ex * u, pz - p['z'] - ez * u) - p['width'] / 2)
                self.assertGreater(d, 5.0, a['id'] + ': a pier stands on or beside the main road (the barrier line is 4 m beyond the asphalt)')


if __name__ == '__main__':
    unittest.main()
