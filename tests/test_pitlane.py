import copy, json, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import pitlane


class PitLaneValidation:
    """The pit lane is a second way through the same checkpoints; each case below is an exploit or a data error the validator must reject.

    A track's case supplies its data file and the numbers of its own lane (the gates it crosses, a gate that carries a span, ...)."""
    TRACK = None
    GATES = None             # gate orders the lane crosses, in lane order
    SPAN_GATE = None         # id of a gate that carries a span
    BAYS = None
    SHORTCUT_ENTRY = 300     # an entry node that makes the racing line it replaces far longer than the lane
    SKIPPED_EXIT = 40        # an exit node that leaves gates between entry and exit uncrossed
    STRAY_GATE = 4           # index of a gate the lane never touches

    def setUp(self):
        self.track = json.loads((ROOT / self.TRACK).read_text())

    def errors(self, mutate):
        track = copy.deepcopy(self.track)
        mutate(track)
        return pitlane_errors(track)

    def test_pit_lane_is_valid(self):
        self.assertEqual(pitlane_errors(self.track), [])

    def test_lane_crosses_exactly_the_gates_between_entry_and_exit_once(self):
        pit = self.track['pitlane']
        gates = [c[0] for c in pitlane.lane_crossings(self.track, pit)]
        self.assertEqual(gates, self.GATES)
        self.assertEqual(len(gates), len(set(gates)), 'a gate crossed twice would count twice')

    def test_bays_and_hooks(self):
        pit = self.track['pitlane']
        self.assertEqual(len(pit['bays']), self.BAYS)
        ids = {m['id'] for m in pit['markers']}
        self.assertTrue({'pit_entry', 'pit_speed_start', 'pit_speed_end', 'pit_exit', 'pit_timing'} <= ids)

    def test_reject_a_lane_that_is_a_shortcut(self):
        def shortcut(t): t['pitlane']['entry_node'] = self.SHORTCUT_ENTRY
        self.assertTrue(any('shortcut' in e for e in self.errors(shortcut)))

    def test_reject_a_gate_the_lane_does_not_reach(self):
        def unreached(t): del next(g for g in t['checkpoints'] if g['id'] == self.SPAN_GATE)['span']
        self.assertTrue(any('outside the gate span' in e for e in self.errors(unreached)))

    def test_reject_a_skipped_gate(self):
        def skipped(t): t['pitlane']['exit_node'] = self.SKIPPED_EXIT
        self.assertTrue(any('crosses gates' in e for e in self.errors(skipped)))

    def test_reject_a_span_on_a_gate_the_lane_never_touches(self):
        def stray(t): t['checkpoints'][self.STRAY_GATE]['span'] = [-30.0, 10.0]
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


class RazorlinePitLane(PitLaneValidation, unittest.TestCase):
    TRACK = 'game/worlds/metal/razorline_riot/track.json'
    GATES = [22, 23, 24, 1, 2]
    SPAN_GATE = 'gate_24'
    BAYS = 12


class IronChorusPitLane(PitLaneValidation, unittest.TestCase):
    TRACK = 'game/worlds/metal/track.json'
    GATES = [18, 1, 2]
    SPAN_GATE = 'gate_18'
    BAYS = 12
    SHORTCUT_ENTRY = 200

    def test_extended_markers_for_the_pit_stop_task(self):
        ids = [m['id'] for m in self.track['pitlane']['markers']]
        for name in ('pit_lane_begin', 'pit_lane_end', 'pit_merge') + tuple(f'pit_bay_{k:02d}' for k in range(1, 13)):
            self.assertIn(name, ids)
        order = {m['id']: m['s'] for m in self.track['pitlane']['markers']}
        self.assertTrue(order['pit_entry'] < order['pit_lane_begin'] < order['pit_bay_01'] < order['pit_bay_10'] < order['pit_lane_end'] <= order['pit_merge'] < order['pit_exit'])

    def test_lane_is_clearly_longer_than_the_racing_line_and_narrower_than_the_straight(self):
        pit, pts = self.track['pitlane'], self.track['points']
        self.assertGreaterEqual(pit['length'], 1.2 * self.main_length())
        self.assertLessEqual(pit['width'], .5 * pts[0]['width'])

    def main_length(self):
        pts, n = self.track['points'], len(self.track['points'])
        i, total = self.track['pitlane']['entry_node'], 0.0
        while i != self.track['pitlane']['exit_node']:
            a, b = pts[i - 1], pts[i % n]
            total += ((a['x'] - b['x']) ** 2 + (a['z'] - b['z']) ** 2) ** .5
            i = i % n + 1
        return total


def pitlane_errors(track):
    errors = []
    pitlane.check(track, lambda ok, message: ok or errors.append(message))
    return errors


if __name__ == '__main__':
    unittest.main()
