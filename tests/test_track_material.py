"""game/core/track/material.lua names the ground under a kart from rules the track builders already apply. The numbers must stay the builders' numbers, and the classes must stay the ones the data has."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TRACKS = ['game/worlds/metal/track.json'] + ['game/worlds/metal/%s/track.json' % t for t in ('razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run')]


class TrackMaterial(unittest.TestCase):
    def test_kerb_band_is_the_builders_ribbon(self):
        """tools/blender/build.py road_edges builds the kerb ribbon from width/2 + .075 to width/2 + .525: KERB_OUTER is its outer edge."""
        build = (ROOT / 'tools/blender/build.py').read_text()
        self.assertIn('(width/2+.075,.0075),(width/2+.525,.0075)', build)
        lua = (ROOT / 'game/core/track/material.lua').read_text()
        self.assertRegex(lua, r'M\.KERB_OUTER=\.525')

    def test_deck_rule_is_the_builders(self):
        """tools/asset_import/track_geometry.py: a segment is elevated when it has a height or a change of height; the deck lies under the shoulders of elevated runs only (+ 1.0 m in total)."""
        geometry = (ROOT / 'tools/asset_import/track_geometry.py').read_text()
        self.assertIn("return any(s.get('y', 0) or s.get('dy', 0) for s in group)", geometry)
        self.assertIn("g[0]['width'] + 2 * g[0]['shoulder'] + 1.0", geometry)
        self.assertIn('if not elevated(g):', geometry)
        self.assertIn("(p.y or 0)~=0 or ((q.y or 0)-(p.y or 0))~=0", (ROOT / 'game/core/track/material.lua').read_text())

    def test_walls_stand_at_the_shoulder(self):
        """The reachable ground beside the road ends at the wall, width/2 + shoulder: the bands of material.lua stop there."""
        geometry = (ROOT / 'tools/asset_import/track_geometry.py').read_text()
        self.assertIn("offset = sign * (g[0]['width'] / 2 + g[0]['shoulder'])", geometry)

    def test_no_gravel_grass_or_sand_in_the_track_data(self):
        """These classes do not exist: nothing in a track's data (palette keys, top-level keys) tells such a ground from the floor. If one appears, material.lua needs a class for it."""
        for path in TRACKS:
            data = json.loads((ROOT / path).read_text())
            names = list(data) + list(data.get('palette', {}))
            hits = [n for n in names if re.search(r'gravel|sand|grass|dirt|mud|snow_ground', n, re.I)]
            self.assertEqual(hits, [], '%s names a ground material the game layer does not know: %s' % (path, hits))

    def test_every_track_has_a_ground_colour_for_the_dust(self):
        for path in TRACKS:
            palette = json.loads((ROOT / path).read_text()).get('palette', {})
            self.assertIn('ground', palette, path)
            self.assertEqual(len(palette['ground']), 3, path)

    def test_query_surface_is_untouched(self):
        """The handling reads query.surface; the material is additive. Pin its two answers and its place."""
        query = (ROOT / 'game/core/track/query.lua').read_text()
        self.assertIn('then return "road" end', query)
        self.assertIn('return "offroad"', query)
        self.assertNotIn('material', query)


if __name__ == '__main__':
    unittest.main()
