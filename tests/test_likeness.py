"""Corrections towards the reference sheets (tools/asset_import/likeness.py, the braid in gestures.py): the cutting itself, and what the shipped models show."""
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import')]
import likeness  # noqa: E402
from forma_racers import Source  # noqa: E402
from reaction_clips import Clip  # noqa: E402

BLACK, GOLD = (0, 0, 0, 65535), (65535, 65535, 0, 65535)


def sheet(cells=4):
    """A bent sheet over the unit square: (x, height, z) with a fold at x = .5."""
    line = np.linspace(0, 1, cells + 1)
    pos = np.array([(x, .3 * abs(x - .5), z) for x in line for z in line])
    tri = [t for a in range(cells) for b in range(cells) for i in [a * (cells + 1) + b] for t in ((i, i + 1, i + cells + 2), (i, i + cells + 2, i + cells + 1))]
    return {'pos': pos, 'nor': np.tile([0., 1., 0.], (len(pos), 1)), 'col': np.tile(np.array(BLACK, dtype='<u2'), (len(pos), 1)), 'tri': np.array(tri)}


def flat_area(p):
    a, b = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    return np.abs(a[:, 0] * b[:, 2] - a[:, 2] * b[:, 0]).sum() / 2


def loose_corners(p):
    """Corners that lie on the edge of another triangle instead of at its end."""
    point = np.unique(np.round(p.reshape(-1, 3), 6), axis=0)
    found = 0
    for a, b in ((p[:, k], p[:, (k + 1) % 3]) for k in range(3)):
        along = b - a
        length = np.linalg.norm(along, axis=1)
        for q in point:
            f = np.sum((q - a) * along, axis=1) / np.maximum(length, 1e-12) ** 2
            found += int(((f * length > 3e-5) & ((1 - f) * length > 3e-5) & (np.linalg.norm(q - a - f[:, None] * along, axis=1) < 2e-6)).sum())
    return found


def kart(name):
    """Triangles (n, 3, 3), flat normals and colours 0..255 of a kart body."""
    src = Source(ROOT / 'assets/processed/karts' / (name + '.glb'))
    p = next(n for n in src.nodes if 'mesh' in n)
    place, part = src.world(src.nodes.index(p)), src.doc['meshes'][p['mesh']]['primitives'][0]
    v, tri = src.read(part['attributes']['POSITION']).astype(np.float64) @ place[:3, :3].T + place[:3, 3], src.read(part['indices']).reshape(-1, 3).astype(int)
    c = src.read(part['attributes']['COLOR_0']).astype(np.float64)[tri[:, 0]]
    t = v[tri]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
    return t, n / 2, np.round(c[:, :3] / 257), c[:, 3] / 65535


def near(colour, wanted, off=3):
    return np.abs(colour - np.array(wanted)).max(1) <= off


class Cutting(unittest.TestCase):
    STAR = ((.12, .2), (.45, .3), (.81, .11), (.66, .52), (.88, .83), (.52, .68), (.2, .9), (.33, .5))

    def area(self, outline):
        return abs(sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(outline, outline[1:] + outline[:1]))) / 2

    def test_a_painted_outline_keeps_the_surface_closed(self):
        soup = likeness.Soup(sheet())
        likeness.paint(soup, soup.facing((0, 1, 0)) | True, ((1, 0, 0), (0, 0, 1)), self.STAR, np.array(GOLD, dtype='<u2'))
        gold = np.all(soup.c == GOLD, 1)
        self.assertAlmostEqual(flat_area(soup.p), 1, places=6)
        self.assertAlmostEqual(flat_area(soup.p[gold]), self.area(self.STAR), places=6)
        self.assertGreater(loose_corners(soup.p), 0)
        likeness.stitch(soup)
        self.assertEqual(loose_corners(soup.p), 0)
        self.assertAlmostEqual(flat_area(soup.p), 1, places=6)
        self.assertLess(np.abs(soup.p[:, :, 1] - .3 * np.abs(soup.p[:, :, 0] - .5)).max(), 1e-6)      # nothing stands off the sheet
        self.assertAlmostEqual(float(np.abs(np.linalg.norm(soup.n, axis=2) - 1).max()), 0, places=6)

    def test_what_is_outside_keeps_its_triangles(self):
        soup = likeness.Soup(sheet())
        likeness.paint(soup, np.ones(len(soup.p), bool), ((1, 0, 0), (0, 0, 1)), ((.05, .05), (.2, .05), (.2, .2)), np.array(GOLD, dtype='<u2'))
        self.assertLess(len(soup.p), 32 + 10)

    def test_a_crossed_outline_is_refused(self):
        with self.assertRaises(ValueError):
            likeness.ears(((0, 0), (1, 1), (1, 0), (0, 1)))

    def test_only_listed_karts_are_changed(self):
        patches = [{'node': 'x'}]
        self.assertFalse(likeness.correct('tex_rivers', patches))
        self.assertEqual(patches, [{'node': 'x'}])


class ShippedKarts(unittest.TestCase):
    def test_mika_has_the_panel_the_bolt_and_grey_exhausts(self):
        t, n, c, _ = kart('hard-rock-kart')
        size, mid, up = np.linalg.norm(n, axis=1), t.mean(1), n[:, 1] > .5 * np.linalg.norm(n, axis=1)
        nose = up & (mid[:, 2] > .47) & (mid[:, 2] < 1.24) & (np.abs(mid[:, 0]) < .25) & (mid[:, 1] > .4)
        black, gold = nose & near(c, (47, 45, 51)), nose & near(c, (246, 177, 54), 8)
        self.assertGreater(size[black].sum(), .12)
        self.assertGreater(size[gold].sum(), .03)
        pipe = (mid[:, 1] > .8) & (mid[:, 2] < -.8)
        self.assertTrue(near(c[pipe], (246, 177, 54), 8).any() and near(c[pipe], (133, 130, 138), 8).any())

    def test_daniel_has_two_equal_wings_and_a_guitar(self):
        t, n, c, _ = kart('iron-valkyrie')
        size, mid = np.linalg.norm(n, axis=1), t.mean(1)
        slope = (n @ np.array([0, .86, .51]) > .9 * size) & (mid[:, 2] > .75) & (np.abs(mid[:, 0]) < .3) & (mid[:, 1] > .25)
        gold = slope & near(c, (247, 183, 51), 6)
        left, right = (size[gold & (side * mid[:, 0] > .118)].sum() for side in (1, -1))
        self.assertGreater(left, .008)
        self.assertAlmostEqual(left, right, delta=.02 * left)
        self.assertGreater(size[gold].sum(), .05)
        self.assertGreater(size[slope & near(c, (243, 244, 250), 3)].sum(), .01)
        height = np.abs(t[gold] @ np.array([0, .86, .51]) - (.208 * .86 + 1.474 * .51))
        self.assertLess(height.max(), .025)                 # painted into the nose, no plate on top of it

    def test_luca_shows_his_headlights_to_the_front(self):
        t, n, c, code = kart('italo-disco-kart')
        ahead = n[:, 2]
        lamp = (code < .1) & (t.mean(1)[:, 2] > 1) & (ahead > 0)
        for side in (1, -1):
            self.assertGreater(ahead[lamp & (side * t.mean(1)[:, 0] > 0)].sum(), .012)      # square metres as seen from the front; the package had .005

    def test_imani_has_a_purple_nose_with_a_coral_edge(self):
        t, n, c, _ = kart('neo-soul-kart')
        mid = t.mean(1)
        nose = (n[:, 1] > 0) & (mid[:, 2] > .55) & (mid[:, 1] > .35) & (np.abs(mid[:, 0]) < .37)
        seen = lambda k: n[nose & k, 1].sum()
        coral, all_ = seen(near(c, (221, 90, 69))), seen(np.ones(len(c), bool))
        self.assertGreater(coral / all_, .02)
        self.assertLess(coral / all_, .12)


class Braid(unittest.TestCase):
    FOLDER = ROOT / 'assets/processed/drivers/rhythm-kaur-animations'
    BONES = ['braid_0%d' % k for k in (1, 2, 3, 4)]

    def way(self, name):
        clip = Clip(self.FOLDER / (name + '.glb'))
        return clip, np.stack([clip.world_pos(b) for b in self.BONES], 1)

    def test_it_flies_in_the_wind_and_hangs_on_the_grid(self):
        for name in ('drive_idle', 'steer_left', 'steer_right', 'drift_left', 'drift_right', 'boost', 'accelerate', 'react_nod', 'react_gaze_left'):
            _, at = self.way(name)
            self.assertLess((at[:, 3] - at[:, 0])[:, 2].max(), -.3, name)
        for name in ('seated_pre_race', 'reverse', 'standing_idle'):
            _, at = self.way(name)
            self.assertLess((at[:, 3] - at[:, 0])[:, 1].max(), -.35, name)

    def test_it_swings_to_the_outside_of_the_bend(self):
        left, right = (self.way(n)[1][-1] for n in ('steer_left', 'steer_right'))
        self.assertLess(left[3, 0] - left[0, 0], right[3, 0] - right[0, 0] - .12)            # the left of the driver is +x

    def test_loops_close_and_single_clips_begin_and_end_like_the_idle(self):
        _, idle = self.way('drive_idle')
        for name in ('drive_idle', 'drift_left', 'drift_right', 'boost'):
            _, at = self.way(name)
            self.assertLess(np.linalg.norm(at[0] - at[-1], axis=1).max(), .002, name)
        for name in ('accelerate', 'brake', 'bump_left', 'bump_right', 'seated_victory', 'seated_defeat', 'seated_frustration'):
            _, at = self.way(name)
            self.assertLess(max(np.linalg.norm(at[k] - idle[0], axis=1).max() for k in (0, -1)), .02, name)


if __name__ == '__main__':
    unittest.main()
