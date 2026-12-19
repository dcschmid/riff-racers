"""Sprint 6 I01-T14: a puddle is aquaplaning above 17 m/s (docs/weather.md section 6), so no puddle may lie where the puddle planner keeps the
road clear (hazards, ramps, landings, boost pads, route mouths, the pit, the grid and the finish). A hazard or ramp added after the plan must not
land on an old puddle; `tools/validation/weather_content.py` reports it in `./tools/validate`."""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation'), str(ROOT / 'tools/asset_import')]
import weather_content  # noqa: E402

TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']


def puddle_errors(root):
    return [e for e in weather_content.validate(root, TRACKS) if 'puddle planner' in e]


class PuddlePlaces(unittest.TestCase):
    def test_no_shipped_puddle_lies_on_a_kept_clear_node(self):
        self.assertEqual(puddle_errors(ROOT), [])

    def test_a_puddle_moved_onto_a_hazard_is_reported(self):
        weather = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
        track = json.loads((ROOT / 'game/worlds/metal/track.json').read_text())
        hammer = next(h for h in track['timed_hazards'] if h['id'] == 'resonance_hammer_2')
        weather['puddles']['iron_chorus'][-1]['node'] = hammer['node']
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'game/content/foundation').mkdir(parents=True)
            (root / 'game/content/foundation/weather.json').write_text(json.dumps(weather))
            shutil.copytree(ROOT / 'game/worlds', root / 'game/worlds')
            errors = puddle_errors(root)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn('node %d' % hammer['node'], errors[0])


if __name__ == '__main__':
    unittest.main()
