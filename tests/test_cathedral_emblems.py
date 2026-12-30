"""Sprint 6 C03-T16: no real religious symbol on the Cathedral Circuit (rule of the package: "keine realen sakralen Symbole"). C03-T02 took the crosses off the banners and flags (three organ pipes instead,
`tools/asset_import/emblem_swap.py`); C03-T13 brought one back unnoticed as the glowing mullion and transom in the window of the two gable ends of the pit row. This file searches every module the track places or
animates for such a mark: an upright and a level bar of one colour, glowing (alpha 0) or woven (the cloth code), that cross each other. Stone and metal (posts with caps, chains, beams) are not marks."""
import json
import struct
import unittest
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORLD = ROOT / 'game/worlds/metal/cathedral_of_ash'
KIT = ROOT / 'assets/processed/metal'


def parts(path):
    """(low corner, high corner, colour) of every loose part of one colour in a GLB with COLOR_0 as 16-bit VEC4."""
    data = path.read_bytes()
    length = struct.unpack('<I', data[12:16])[0]
    doc, blob = json.loads(data[20:20 + length]), data[28 + length:]

    def read(index, count, fmt):
        acc = doc['accessors'][index]
        view = doc['bufferViews'][acc['bufferView']]
        start = view.get('byteOffset', 0) + acc.get('byteOffset', 0)
        stride = view.get('byteStride') or count * struct.calcsize(fmt)
        return [struct.unpack_from('<%d%s' % (count, fmt), blob, start + stride * k) for k in range(acc['count'])]
    for mesh in doc['meshes']:
        for prim in mesh['primitives']:
            if doc['accessors'][prim['attributes'].get('COLOR_0', 0)]['componentType'] != 5123:
                continue
            pos, col = read(prim['attributes']['POSITION'], 3, 'f'), read(prim['attributes']['COLOR_0'], 4, 'H')
            tri = [i[0] for i in read(prim['indices'], 1, {5123: 'H', 5125: 'I'}[doc['accessors'][prim['indices']]['componentType']])]
            parent, seen = list(range(len(pos))), {}

            def root(i):
                while parent[i] != i:
                    parent[i] = parent[parent[i]]
                    i = parent[i]
                return i
            for i, p in enumerate(pos):
                key = tuple(round(v, 4) for v in p) + col[i]
                parent[root(i)] = root(seen.setdefault(key, i))
            for t in range(0, len(tri), 3):
                for i in tri[t + 1:t + 3]:
                    parent[root(i)] = root(tri[t])
            groups = defaultdict(list)
            for i in range(len(pos)):
                groups[root(i)].append(i)
            for ids in groups.values():
                low, high = ([f(pos[i][a] for i in ids) for a in range(3)] for f in (min, max))
                yield low, high, col[ids[0]]


def crosses(items):
    """Pairs of an upright bar and a wider, level bar of the same glowing or woven colour that meet in one plane, centred, in the upper three quarters of the upright."""
    marks = [(low, high, colour) for low, high, colour in items if colour[3] < 8192 or 40960 < colour[3] < 57344]
    found = []
    for low, high, colour in marks:
        tall = high[1] - low[1]
        for across in (0, 2):
            wide = high[across] - low[across]
            if tall < .25 or tall < 2.2 * wide:
                continue
            for low2, high2, colour2 in marks:
                bar, thick, middle = high2[across] - low2[across], high2[1] - low2[1], (low2[1] + high2[1]) / 2
                deep = 2 - across
                if (colour2 == colour and bar > 1.6 * thick and 1.5 * wide < bar < 1.3 * tall and low[1] + .25 * tall < middle < high[1] - .08 * tall
                        and abs(low2[across] + high2[across] - low[across] - high[across]) < .24 * bar and min(high[deep], high2[deep]) - max(low[deep], low2[deep]) > -.06):
                    found.append((tuple(low), tuple(high), tuple(low2), tuple(high2)))
    return found


class CathedralEmblems(unittest.TestCase):
    GOLD = (65535, 49344, 23038, 0)

    def test_the_search_finds_the_two_crosses_the_track_once_had(self):
        window = [([.17, 1.45, -.14], [.21, 5.15, .14], self.GOLD), ([.17, 3.15, -.7], [.21, 3.33, .7], self.GOLD)]
        banner = [([-.17, 5.1, .1], [.17, 7.3, .2], self.GOLD), ([-.6, 6.45, .1], [.6, 6.75, .2], self.GOLD)]
        self.assertEqual((len(crosses(window)), len(crosses(banner))), (1, 1))
        stone = [(low, high, (32768, 32768, 32768, 65535)) for low, high, _ in window]
        self.assertEqual(crosses(stone), [], 'a stone post with a beam is not a mark')

    def test_no_module_of_the_track_carries_a_cross(self):
        used = {ROOT / l['asset'] for l in json.loads((WORLD / 'track.json').read_text())['landmarks']} | set(KIT.glob('cath-*.glb'))
        self.assertGreater(len(used), 100)
        found = {path.name: crosses(parts(path)) for path in sorted(used)}
        self.assertEqual({name: hit for name, hit in found.items() if hit}, {})

    def test_the_gable_window_shows_the_three_pipes_of_the_banner(self):
        pipes = sorted((low, high) for low, high, colour in parts(KIT / 'cath-pit-bay-end.glb') if colour == self.GOLD and high[1] - low[1] > 2)
        self.assertEqual(len(pipes), 3)
        heights = [high[1] - low[1] for low, high in pipes]
        self.assertGreater(heights[1], heights[0] + .5)
        self.assertAlmostEqual(heights[0], heights[2], 3)


if __name__ == '__main__':
    unittest.main()
