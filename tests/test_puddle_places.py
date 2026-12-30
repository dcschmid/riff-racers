"""Sprint 6 I01-T14: a puddle is aquaplaning above 17 m/s (docs/weather.md section 6), so no puddle may lie where the puddle planner keeps the
road clear (hazards, ramps, landings, boost pads, route mouths, the pit, the grid and the finish). A hazard or ramp added after the plan must not
land on an old puddle, and no puddle may stand on a slope steeper than the planner allows (T04-T01); `tools/validation/weather_content.py` reports both in `./tools/validate`."""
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

    def test_no_puddle_on_the_places_that_threw_karts_into_the_wall(self):
        """T04-T01 follow-up, rain races in the real engine (twelve karts, four laps), hard wall hits behind the puddle with it and without it:
        Thunderforge 50 (bend on the climb), 242 (bend of the Thunder Run) and 257 (last bend, six nodes behind `thunder_boost`): 81 in nine races, then 1; 62 (bend of the bridge plateau): 8 in 18 races, then 1 in nine.
        Iron Chorus 153 (bend on a 7.9 % climb): 13 and four recoveries in nine races, then 0; moved to node 166 it still cost a hit and a recovery.
        Iron Chorus 72 (Sprint 6 F02, bend after the Hot Stage, full in heavy rain only): 61 hits at nodes 72-76 in fifteen races, then 0."""
        puddles = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']
        for track, gone in (('machine_reign', {50, 62, 161, 219, 242, 257}), ('iron_chorus', {72, 153, 166})):
            self.assertFalse(gone & {p['node'] for p in puddles[track]}, track)

    def test_the_puddle_at_the_end_of_the_forge_drop_stays_on_the_edge(self):
        """T04-T03 follow-up, rain races in the real engine (twelve karts, four laps), hard wall hits at nodes 134-160: puddle 154 at 4.64 m (radius 2.8) 6 in nine races, at 6.2 m (2.3) 21 in nine, at 7.0 m (1.8) 3 in eighteen,
        at 8.2 m (1.2) none in eighteen. Most karts that graze it at 35 m/s end in the wall and the line reaches 6.2 m from the middle, so its inner edge stays at least 6.9 m out (18 m road)."""
        puddle = next(p for p in json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['machine_reign'] if p['node'] == 154)
        self.assertGreaterEqual(puddle['lateral'] - puddle['radius'], 6.9)

    def test_the_thunderforge_puddles_in_the_fast_bends_stay_off_the_line(self):
        """T04-T14, races in the real engine (twelve karts, four laps, the same thirteen seeds) in heavy rain: 159 hard wall hits with puddles 87, 105, 229 and 237 at 5.0 to 5.5 m from the middle (radius 2.7 to 3.7), 20 with 87, 105 and 229 on
        the edge and 237 half way in. A puddle pulls a kart to its wetter side: a kart that runs wide grazes the INNER edge and is pulled out into the wall. 87 did that to nine of ten karts that aquaplaned there."""
        puddles = {p['node']: p for p in json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['machine_reign']}
        for node, side, edge in ((87, -1, 6.5), (105, 1, 6.9), (229, -1, 5.6), (237, -1, 4.2)):
            self.assertGreaterEqual(round(side * puddles[node]['lateral'] - puddles[node]['radius'], 3), edge, node)

    def test_a_puddle_on_a_slope_is_reported(self):
        weather = json.loads((ROOT / 'game/content/foundation/weather.json').read_text())
        weather['puddles']['iron_chorus'][-1]['node'] = 153
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'game/content/foundation').mkdir(parents=True)
            (root / 'game/content/foundation/weather.json').write_text(json.dumps(weather))
            shutil.copytree(ROOT / 'game/worlds', root / 'game/worlds')
            errors = puddle_errors(root)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn('node 153) stands on a 7.9 % slope', errors[0])


if __name__ == '__main__':
    unittest.main()
