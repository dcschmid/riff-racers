"""The camera of the race intro stays clear of the scenery on every track (tools/validation/intro_geometry.py).

Until 2027-01-01 that check needed extra Python packages and ran only by hand: Razorline Riot had its camera 0.36 m from a fence beside the pit wall without anybody noticing.
"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import intro_geometry  # noqa: E402


class Distance(unittest.TestCase):
    def test_against_known_distances(self):
        tri = np.array([[[0, 0, 0], [2, 0, 0], [0, 0, 2]]] * 4, float)
        eyes = np.array([[.5, 3, .5], [-3, 0, -4], [1, 0, -2], [3, 0, 3]], float)       # above the face, off a corner, off an edge, off the long edge
        np.testing.assert_allclose(intro_geometry.distance(eyes, tri), [3, 5, 2, 8 ** .5])

    def test_a_triangle_without_area_is_only_a_line(self):
        line = np.array([[[0, 0, 0], [1, 0, 0], [2, 0, 0]]], float)
        np.testing.assert_allclose(intro_geometry.distance(np.array([[1., 0, 4]]), line), [4])


class IntroCamera(unittest.TestCase):
    def test_every_track_keeps_the_distance(self):
        rows = intro_geometry.report()
        self.assertEqual({row['track'] for row in rows}, {entry['id'] for entry in json.loads((ROOT / 'game/content/tracks.json').read_text())})
        for row in rows:
            with self.subTest(track=row['track']):
                self.assertGreater(row['triangles'], 1000)
                self.assertGreater(row['samples'], 15000)
                self.assertGreater(row['continuous_lower_bound_m'], intro_geometry.LIMIT, 'the intro camera is too close to the scenery at %s: change intro.paths or intro.grid_side' % row['worst_pose'])


if __name__ == '__main__':
    unittest.main()
