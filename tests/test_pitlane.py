import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import pitlane


class PitLaneValidation(unittest.TestCase):
    """The pit lane is a second way through the same checkpoints; each case below is an exploit or a data error the validator must reject."""

    def setUp(self):
        self.track = json.loads((ROOT / 'game/worlds/metal/razorline_riot/track.json').read_text())

    def errors(self, mutate):
        track = copy.deepcopy(self.track)
        mutate(track)
        return pitlane_errors(track)

    def test_razorline_pit_lane_is_valid(self):
        self.assertEqual(pitlane_errors(self.track), [])

    def test_lane_crosses_exactly_the_gates_between_entry_and_exit_once(self):
        pit = self.track['pitlane']
        gates = [c[0] for c in pitlane.lane_crossings(self.track, pit)]
        self.assertEqual(gates, [22, 23, 24, 1, 2])
        self.assertEqual(len(gates), len(set(gates)), 'a gate crossed twice would count twice')

    def test_reject_a_lane_that_is_a_shortcut(self):
        def shortcut(t): t['pitlane']['entry_node'] = 300           # the racing line it replaces is now far longer than the lane
        self.assertTrue(any('shortcut' in e for e in self.errors(shortcut)))

    def test_reject_a_gate_the_lane_does_not_reach(self):
        def unreached(t): del next(g for g in t['checkpoints'] if g['id'] == 'gate_24')['span']
        self.assertTrue(any('outside the gate span' in e for e in self.errors(unreached)))

    def test_reject_a_skipped_gate(self):
        def skipped(t): t['pitlane']['exit_node'] = 40               # gates 3 and 4 lie between the entry and this exit, the lane does not cross them
        self.assertTrue(any('crosses gates' in e for e in self.errors(skipped)))

    def test_reject_a_span_on_a_gate_the_lane_never_touches(self):
        def stray(t): t['checkpoints'][4]['span'] = [-30.0, 10.0]
        self.assertTrue(any('does not cross' in e for e in self.errors(stray)))

    def test_reject_a_span_without_a_pit_lane(self):
        def orphan(t): del t['pitlane']
        self.assertTrue(any('without a pit lane' in e for e in self.errors(orphan)))

    def test_reject_a_respawn_for_the_wrong_gate_or_outside_the_lane(self):
        def gate(t): t['pitlane']['respawns'][3]['gate'] = 2
        def outside(t): t['pitlane']['respawns'][3]['x'] = 500.0
        self.assertTrue(any('belongs to gate' in e for e in self.errors(gate)))
        self.assertTrue(any('outside the lane' in e for e in self.errors(outside)))

    def test_reject_a_lane_too_narrow_for_a_kart(self):
        def narrow(t):
            for p in t['pitlane']['points']: p['left'] = p['right'] = 2.0
        self.assertTrue(any('both sides' in e for e in self.errors(narrow)))

    def test_reject_missing_bays_and_hooks(self):
        def bays(t): t['pitlane']['bays'] = t['pitlane']['bays'][:2]
        def hook(t): t['pitlane']['markers'] = [m for m in t['pitlane']['markers'] if m['id'] != 'pit_speed_end']
        self.assertTrue(any('bays' in e for e in self.errors(bays)))
        self.assertTrue(any('marker' in e for e in self.errors(hook)))


def pitlane_errors(track):
    errors = []
    pitlane.check(track, lambda ok, message: ok or errors.append(message))
    return errors


if __name__ == '__main__':
    unittest.main()
