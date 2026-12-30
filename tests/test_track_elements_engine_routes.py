"""Sprint 6 I01-T15: the engine trials of tools/validation/track_elements_engine.py cover every shortcut of the five tracks. Iron Chorus' Backstage Step (I01-T08)
was missing from the list, so the twelve-route engine run skipped it without a word."""
import ast
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def engine_lists():
    tree = ast.parse((ROOT / 'tools/validation/track_elements_engine.py').read_text())
    found = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ('ROUTES', 'JUMPS'):
            found[node.targets[0].id] = ast.literal_eval(node.value)
    return found['ROUTES'], found['JUMPS']


def shortcuts():
    out = {}
    for path in sorted((ROOT / 'game/worlds/metal').glob('**/track.json')):
        track = json.loads(path.read_text())
        for route in track.get('shortcuts', []):
            out[(track['id'], route['id'])] = route
    return out


class EngineRoutes(unittest.TestCase):
    def test_every_shortcut_has_engine_trials(self):
        routes, _ = engine_lists()
        self.assertEqual(sorted(shortcuts()), sorted(routes))

    def test_every_route_with_a_kicker_is_a_jump_trial(self):
        _, jumps = engine_lists()
        kicked = set()
        for path in sorted((ROOT / 'game/worlds/metal').glob('**/track.json')):
            kicked |= {ramp['route'] for ramp in json.loads(path.read_text()).get('ramps', []) if ramp.get('route')}
        self.assertEqual(sorted(kicked), sorted(jumps))


if __name__ == '__main__':
    unittest.main()
