"""Kit modules that stay models of their own instead of being baked into the track chunks (Sprint 6.5, package 6.5.09).

`SHARED_MODELS` of a track spec names the modules, track.json lists the copies (`shared_parts`), circuit.collection places them, the Blender build leaves them
out of the chunks and game/core/environment/scene.lua gives them the fog and the concert light. If one of these places forgets a part, it is there twice or not at all."""
import json
import math
import re
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/validation')]
import tracklayout  # noqa: E402
import track_paths  # noqa: E402
from glb import GLB  # noqa: E402
from tracks import iron_chorus, razorline_riot  # noqa: E402


def points(path):
    """All vertices of a model. Read as one block: a track has 1.5 million."""
    glb, out = GLB(ROOT / path), []
    for part in (p for m in glb.doc['meshes'] for p in m['primitives']):
        a = glb.doc['accessors'][part['attributes']['POSITION']]
        view = glb.doc['bufferViews'][a['bufferView']]
        assert a['componentType'] == 5126 and view.get('byteStride', 12) == 12
        out.append(np.frombuffer(glb.binary, '<f4', a['count'] * 3, view.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, 3).astype(float))
    return np.concatenate(out)


def placed(item, corners):
    c, s = math.cos(item['yaw']), math.sin(item['yaw'])
    turned = corners * np.array(item.get('scale', [1, 1, 1])) @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T
    return turned + np.array([item['position'][a] for a in 'xyz'])


class Rule(unittest.TestCase):
    def test_a_copy_that_would_be_lit_differently_stays_baked(self):
        asset = tracklayout.KIT_DIR + 'x.glb'
        copies = [dict(id='plain', asset=asset), dict(id='larger', asset=asset, scale=[2, 2, 2]), dict(id='stretched', asset=asset, scale=[1, 2, 1]), dict(id='tilted', asset=asset, pitch=.1)]
        self.assertEqual(tracklayout.shared_parts(copies, ('x',)), ['plain', 'larger'])
        with self.assertRaises(ValueError):
            tracklayout.shared_parts(copies, ('gone',))

    def test_no_other_track_carries_the_key(self):
        for track_id in ('cathedral_of_ash', 'machine_reign', 'frostfire_run'):
            self.assertNotIn('shared_parts', json.loads((ROOT / track_paths.for_id(track_id).track_json).read_text()), track_id)


class IronChorus(unittest.TestCase):
    track_id, spec, count, baked_module = 'iron_chorus', iron_chorus, 84, 'flame-brazier-tower'

    @classmethod
    def setUpClass(cls):
        cls.paths = track_paths.for_id(cls.track_id)
        cls.track = json.loads((ROOT / cls.paths.track_json).read_text())
        cls.landmarks = {i['id']: i for i in cls.track['landmarks']}

    def test_every_even_copy_of_the_named_modules_is_shared(self):
        self.assertEqual(self.track['shared_parts'], tracklayout.shared_parts(self.track['landmarks'], self.spec.SHARED_MODELS))
        self.assertEqual(len(self.track['shared_parts']), self.count)

    def test_the_scene_places_each_part_once_where_the_landmark_stands(self):
        found = {}
        for line in (ROOT / self.paths.collection).read_text().splitlines():
            if '/part_' in line:
                name, numbers = re.search(r'id: "visual_([\w-]+)"', line)[1], [float(v) for v in re.findall(r'[xyzw]: (-?[\d.e-]+)', line)]
                self.assertNotIn(name, found)
                found[name] = numbers
        self.assertEqual(set(found), set(self.track['shared_parts']))
        for name, v in found.items():
            item = self.landmarks[name]
            self.assertEqual(v[:3], [item['position'][a] for a in 'xyz'])
            self.assertAlmostEqual(math.sin(math.atan2(v[4], v[6]) - item['yaw'] / 2), 0, places=9)
            self.assertEqual(v[7:] or [1, 1, 1], list(item.get('scale', [1, 1, 1])))

    def test_the_chunks_hold_the_baked_parts_and_none_of_the_shared_ones(self):
        built = np.concatenate([points(self.paths.glb(c['id'])) for c in self.track['chunks']])
        key = lambda p, step: np.floor(p / .02 + step).astype('i8') @ np.array([1, 1 << 20, 1 << 40])
        cells = [np.unique(key(built, step)) for step in (0, .5)]                    # two grids, so a corner on the edge of a cell is found in one of them
        corners = {}

        def there(sorted_cells, wanted):                                             # np.isin would sort all cells again for each copy
            return sorted_cells[np.searchsorted(sorted_cells, wanted).clip(max=len(sorted_cells) - 1)] == wanted

        def baked(item):
            if item['asset'] not in corners:
                every = points(item['asset'])
                corners[item['asset']] = every[:: max(1, len(every) // 60)]
            p = placed(item, corners[item['asset']])
            return np.mean(there(cells[0], key(p, 0)) | there(cells[1], key(p, .5)))

        for name in self.track['shared_parts']:
            self.assertLess(baked(self.landmarks[name]), .5, f'{name} is in a chunk too: ./tools/assets build --track {self.track_id}')
        others = [i for i in self.track['landmarks'] if self.baked_module in i['asset'] and not i.get('pitch')]
        self.assertGreater(len(others), 20)
        for item in others:
            self.assertGreater(baked(item), .95, item['id'] + ' is in no chunk')


class RazorlineRiot(IronChorus):
    track_id, spec, count, baked_module = 'razorline_riot', razorline_riot, 64, 'riot-flame-pylon'


if __name__ == '__main__':
    unittest.main()
