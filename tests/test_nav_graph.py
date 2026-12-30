"""Sprint 6 G07: the navigation graph checker catches what it claims to catch, and only the named code puts a kart somewhere (docs/nav-contract.md)."""
import copy
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import nav_graph                                               # noqa: E402

TRACK = json.loads((ROOT / 'game/worlds/metal/cathedral_of_ash/track.json').read_text())


class NavGraph(unittest.TestCase):
    def broken(self, change, expected):
        track = copy.deepcopy(TRACK)
        change(track)
        errors = nav_graph.check(track, 'cathedral_of_ash')
        self.assertTrue(any(expected in e for e in errors), f'no error with "{expected}": {errors}')

    def test_the_shipped_track_passes(self):
        self.assertEqual(nav_graph.check(TRACK, 'cathedral_of_ash'), [])

    def test_a_rejoin_beside_the_road(self):
        self.broken(lambda t: t['shortcuts'][0]['points'][-1].update(x=t['shortcuts'][0]['points'][-1]['x'] + 30), 'off the road')

    def test_a_rejoin_behind_the_branch(self):
        self.broken(lambda t: t['shortcuts'][0].update(exit_node=t['shortcuts'][0]['node'] - 10), 'further on')

    def test_a_hole_in_a_route(self):
        self.broken(lambda t: t['shortcuts'][0]['points'].__delitem__(slice(1, -1)), 'm long')

    def test_a_corridor_that_leaves_the_ground(self):
        self.broken(lambda t: t['shortcuts'][0]['points'][2].update(air=True), 'leave the ground')

    def test_pit_markers_out_of_order(self):
        self.broken(lambda t: next(m for m in t['pitlane']['markers'] if m['kind'] == 'speed_end').update(s=1), 'driving order')

    def test_an_inserted_waypoint(self):
        self.broken(lambda t: t['points'].insert(5, dict(t['points'][5])), 'waypoint ids changed')

    def test_a_renamed_route(self):
        self.broken(lambda t: t['shortcuts'][0].update(id='other_cut'), 'waypoint ids changed (routes)')


class KartPlacement(unittest.TestCase):
    """A kart changes place by driving (controller), by a belt (zones) or by the announced recovery (runtime.recover). Development probes are opt-in and not listed."""

    def sources(self):
        files = [p for p in (ROOT / 'game/core').rglob('*') if p.suffix in ('.lua', '.script')] + [ROOT / 'game/main/runtime.lua']
        return {str(p.relative_to(ROOT)): re.sub(r'--.*', '', p.read_text()) for p in files}

    def test_only_these_write_a_kart_position(self):
        write = re.compile(r'\b(?:k|kart|session\.karts\[\w+\])\.[xyz]\s*(?:,\s*(?:k|kart|session\.karts\[\w+\])\.\w+\s*)*=(?!=)')
        self.assertEqual({name for name, code in self.sources().items() if write.search(code)}, {'game/core/kart/controller.lua', 'game/core/track/zones.lua'})

    def test_only_recovery_resets_a_kart(self):
        sources = self.sources()
        self.assertEqual({name for name, code in sources.items() if 'controller.reset(' in code}, {'game/main/runtime.lua'})
        runtime = sources['game/main/runtime.lua']
        self.assertEqual(runtime.count('controller.reset('), 1)
        self.assertIn('"recovery"', runtime)


if __name__ == '__main__':
    unittest.main()
