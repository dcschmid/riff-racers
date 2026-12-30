import copy, json, math, sys, unittest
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

    # Sprint 6 P01: the way into the lane.
    def test_reject_a_lane_that_does_not_start_on_the_racing_line(self):
        def moved(t):
            for p in t['pitlane']['points']: p['x'] += 6.0
        self.assertTrue(any('from the racing line' in e for e in self.errors(moved)))

    def test_reject_an_exit_that_pushes_across_the_racing_line(self):
        def swung(t):
            pts = t['pitlane']['points']
            pts[-1]['x'] += 6.0 * math.cos(math.pi / 3); pts[-1]['z'] += 6.0 * math.sin(math.pi / 3)
        self.assertTrue(any('pushed across' in e for e in self.errors(swung)))

    def test_reject_an_exit_that_ends_off_the_road(self):
        def far(t):
            for p in t['pitlane']['points'][-3:]: p['x'] += 14.0
        self.assertTrue(any('pit exit: the lane ends' in e for e in self.errors(far)))

    def test_reject_an_exit_walled_in_to_its_end(self):
        def walled(t):
            pit = t['pitlane']
            run = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pit['points'], pit['points'][1:]))
            wall = []
            for k in range(0, 46, 3):
                x, z = pitlane.lane_station(pit, run - 45 + k)
                n = t['points'][pitlane._nearest_node(t, x, z)]
                wall.append([x + .5 * (n['x'] - x), z + .5 * (n['z'] - z)])
            pit.setdefault('walls', []).append({'id': 'test_wall', 'points': wall})
        self.assertTrue(any('open towards the racing line' in e for e in self.errors(walled)))

    def test_reject_an_exit_that_drops_the_kart_in_at_a_crawl(self):
        def slow(t):
            for p in t['pitlane']['points'][-4:]: p['speed'] = 5.0
        self.assertTrue(any('below 70%' in e for e in self.errors(slow)))

    def test_reject_an_entry_that_needs_a_turn_round(self):
        def back(t):
            pts = t['pitlane']['points']
            pts[1]['x'], pts[1]['z'] = 2 * pts[0]['x'] - pts[1]['x'], 2 * pts[0]['z'] - pts[1]['z']
        self.assertTrue(any('turn round' in e for e in self.errors(back)))

    def test_reject_a_hairpin_in_the_lane(self):
        def hairpin(t):
            pts = t['pitlane']['points']
            pts[10]['x'], pts[10]['z'] = pts[8]['x'], pts[8]['z']
        self.assertTrue(any('hairpin' in e for e in self.errors(hairpin)))

    def test_reject_a_lane_that_enters_faster_than_the_road(self):
        def fast(t): t['pitlane']['points'][0]['speed'] = 60.0
        self.assertTrue(any('faster than the racing line' in e for e in self.errors(fast)))

    def test_reject_a_lane_without_a_limit(self):
        def free(t):
            for p in t['pitlane']['points']: p['speed'] = 19.0
        self.assertTrue(any('no limit' in e for e in self.errors(free)))

    def test_reject_a_limit_that_starts_long_before_its_gantry(self):
        def early(t):
            pit = t['pitlane']
            gate = next(m for m in pit['markers'] if m['kind'] == 'speed_start')
            gate['s'] += 30.0
        self.assertTrue(any('before the speed_start marker' in e for e in self.errors(early)))

    def test_reject_a_lane_that_speeds_up_before_the_bays(self):
        def faster(t): t['pitlane']['points'][14]['speed'] = 25.0
        self.assertTrue(any('speeds up again' in e for e in self.errors(faster)))

    def test_reject_a_missing_wall_between_lane_and_road(self):
        def open_side(t):
            t['pitlane']['walls'] = [w for w in t['pitlane']['walls'] if w.get('side') != 1]
        self.assertTrue(any('no wall between lane and racing road' in e for e in self.errors(open_side)))

    def test_reject_missing_or_moved_entry_signs(self):
        def no_sign(t): t['landmarks'] = [m for m in t['landmarks'] if not m['id'].startswith('pit_sign_entry')]
        def no_gantry(t): t['landmarks'] = [m for m in t['landmarks'] if 'pit_gantry_entry' not in m['id']]
        def moved(t):
            for m in t['landmarks']:
                if 'pit_gantry_entry' in m['id']: m['position']['x'] += 12.0
        self.assertTrue(any('pit_sign_entry' in e for e in self.errors(no_sign)))
        self.assertTrue(any('entry gantry landmark' in e for e in self.errors(no_gantry)))
        self.assertTrue(any('not on the speed_start marker' in e for e in self.errors(moved)))

    def test_reject_slots_that_break_the_twelve_slot_contract(self):
        def eleven(t): t['pitlane']['bays'].pop()
        def renamed(t): t['pitlane']['bays'][3]['id'] = 'pit_bay_99'
        def swapped(t): t['pitlane']['bays'][0]['id'], t['pitlane']['bays'][1]['id'] = t['pitlane']['bays'][1]['id'], t['pitlane']['bays'][0]['id']
        def uneven(t): t['pitlane']['bays'][5]['s'] += 1.5
        def shallow(t): t['pitlane']['bays'][2]['zone']['depth'] = 3.0
        def wide_garage(t): t['pitlane']['bays'][2]['garage']['width'] = 11.5
        def no_marker(t): t['pitlane']['markers'] = [m for m in t['pitlane']['markers'] if m['id'] != 'pit_bay_04']
        def narrow(t):
            for q in t['pitlane']['points']: q['right'] = 1.0
        def short_run_in(t):
            for m in t['pitlane']['markers']:
                if m['id'] == 'pit_speed_start': m['s'] = t['pitlane']['bays'][0]['s'] - 8.0
        self.assertTrue(any('expected 12 bays' in e for e in self.errors(eleven)))
        self.assertTrue(any('bay ids must be pit_bay_01' in e for e in self.errors(renamed)))
        self.assertTrue(any('bay ids must be pit_bay_01' in e for e in self.errors(swapped)))
        self.assertTrue(any('not evenly spaced' in e for e in self.errors(uneven)))
        self.assertTrue(any('service pocket is 3.0 m deep' in e for e in self.errors(shallow)))
        self.assertTrue(any('wider than the bay pitch' in e for e in self.errors(wide_garage)))
        self.assertTrue(any('exactly one marker of its name' in e for e in self.errors(no_marker)))
        self.assertTrue(any('stay free beside a stopped kart' in e for e in self.errors(narrow)))
        self.assertTrue(any('run-in to the first bay' in e for e in self.errors(short_run_in)))

    def test_reject_a_stop_pose_the_pocket_cannot_hold(self):
        base = json.loads((ROOT / 'game/content/foundation/pitstop.json').read_text())['pitstop']

        def pose_errors(mutate_track=None, **numbers):
            track = copy.deepcopy(self.track)
            if mutate_track: mutate_track(track)
            errors = []
            pitlane.pose_rules(track, lambda ok, message: ok or errors.append(message), dict(base, **numbers))
            return errors

        def shallow_garage(t): t['pitlane']['bays'][4]['garage']['depth'] = 3.6
        def near_wall(t):
            b = t['pitlane']['bays'][2]
            t['pitlane']['walls'].append({'id': 'stray', 'points': [[b['x'] + 1.0, b['z'] - 3], [b['x'] + 1.0, b['z'] + 3]]})
        def short_pocket(t): t['pitlane']['bays'][1]['zone']['width'] = 4.0
        self.assertEqual(pose_errors(), [])
        self.assertTrue(any('heading window' in e for e in pose_errors(stop_heading_deg=25.0)))
        self.assertTrue(any('into the lane' in e or 'garage wall' in e for e in pose_errors(stop_across=0.9)))
        self.assertTrue(any('along the lane' in e for e in pose_errors(stop_along=2.0)))
        self.assertTrue(any('neighbouring bays' in e for e in pose_errors(stop_along=4.5)))
        self.assertTrue(any('garage wall' in e for e in pose_errors(shallow_garage)))
        self.assertTrue(any('pit wall' in e for e in pose_errors(near_wall)))
        self.assertTrue(any('along the lane' in e for e in pose_errors(short_pocket)))
        self.assertTrue(any('dock pace floor' in e for e in pose_errors(dock_floor=1.2)))
        self.assertTrue(any('halt_speed' in e for e in pose_errors(halt_speed=0.9)))
        self.assertTrue(any('dock_hold' in e for e in pose_errors(dock_hold=3.0)))

    def test_reject_a_missing_or_misplaced_approach_board(self):
        def none(t): t['landmarks'] = [m for m in t['landmarks'] if not m['id'].startswith('pit_sign_approach')]
        def on_road(t):
            for m in t['landmarks']:
                if m['id'].startswith('pit_sign_approach'):
                    i = min(range(len(t['points'])), key=lambda k: (t['points'][k]['x'] - m['position']['x']) ** 2 + (t['points'][k]['z'] - m['position']['z']) ** 2)
                    m['position']['x'], m['position']['z'] = t['points'][i]['x'], t['points'][i]['z']
        def too_close(t):
            e = t['points'][t['pitlane']['entry_node'] - 1]
            for m in t['landmarks']:
                if m['id'].startswith('pit_sign_approach'): m['position']['x'], m['position']['z'] = e['x'] + 6.0, e['z'] + 6.0
        self.assertTrue(any('pit_sign_approach' in e for e in self.errors(none)))
        self.assertTrue(any('stands on the racing road' in e for e in self.errors(on_road)))
        self.assertTrue(any('approach board is' in e for e in self.errors(too_close)))


def five_tracks():
    for tid in ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'):
        yield tid, json.loads((Path(__file__).resolve().parents[1] / 'game/worlds/metal' / ('' if tid == 'iron_chorus' else tid) / 'track.json').read_text())


class FiveLanes(unittest.TestCase):
    def test_the_apron_opens_and_closes_in_a_funnel(self):
        """Room to steer into bay 01 and out of bay 12: the apron opens over at least 14 m and closes over at least 10 m. A 90-degree step 5 m before the first stop left a hand-steered kart 6 m
        (a 56-degree jink) and 8.5 m behind the last one; Iron Chorus lost the step in Sprint 6 I01-T16, the other four tracks in the rework package after C03-T16."""
        for tid, track in five_tracks():
            with self.subTest(track=tid):
                self.check_funnel(track['pitlane'])

    def check_funnel(self, pit):
        points = pit['points']
        half, wide = pit['width'] / 2, max(p['left'] for p in points[20:])
        s = [0.0]
        for a, b in zip(points, points[1:]):
            s.append(s[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
        row = [i for i, p in enumerate(points) if p['left'] == wide and s[i] > 40]
        first, last = row[0], row[-1]
        opens = max(i for i in range(first) if points[i]['left'] <= half + .01)
        closes = min(i for i in range(last, len(points)) if points[i]['left'] <= half + .01)
        self.assertGreaterEqual(pit['bays'][0]['s'] - 5 - s[opens], 14, 'metres of the entry funnel before the garage row')
        self.assertGreaterEqual(s[closes] - pit['bays'][-1]['s'] - 5, 10, 'metres of the exit funnel behind the garage row')
        for i in range(opens, closes):
            self.assertLessEqual(abs(points[i + 1]['left'] - points[i]['left']), pit['wall'], f'the apron steps at lane node {i + 1}: the slab edge would show behind the wall')

    def test_the_wall_modules_stand_on_the_wall_line(self):
        """The 6 m modules are only seen, the collision follows `pitlane.walls`: a module that is turned like the line at its middle sticks out where the line turns a corner (up to 0.87 m,
        into the lane, before `pit_dress.wall_modules`)."""
        def off(x, z, a, b):
            dx, dz = b[0] - a[0], b[1] - a[1]
            u = max(0, min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / max(1e-9, dx * dx + dz * dz)))
            return math.hypot(x - a[0] - dx * u, z - a[1] - dz * u)
        for tid, track in five_tracks():
            legs = [leg for wall in track['pitlane']['walls'] for leg in zip(wall['points'], wall['points'][1:])]
            modules = [i for i in track['landmarks'] if i['id'].startswith('pit_wall_')]
            self.assertGreater(len(modules), 30, tid)
            for item in modules:
                p = item['position']
                axes = [item['yaw'] + turn for turn in (0, math.pi / 2)]              # the long side is local x, on Machine Reign local z
                worst = min(max(min(off(p['x'] + k * math.cos(a), p['z'] - k * math.sin(a), *leg) for leg in legs) for k in (-3, 3)) for a in axes)
                self.assertLess(worst, .45, f"{tid}: {item['id']} ends {worst:.2f} m beside its wall")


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
