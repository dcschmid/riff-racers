"""The parser and the arithmetic of the S5-26 fairness comparison (tools/validation/fairness_compare.py), on made-up lines with known answers."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation')]
import fairness_compare as fc

ROUTE = 'TE CENSUS headliner iron_chorus seed=731 w=11 - ROUTE amp_cut enter=10 complete=9 failed=1 [failed:wall=1] drivers=12 passages=12 take_rate=83% split_road=9.00 (n=2) split_complete=7.00 (n=9) split_failed=13.00 (n=1) route_gain_s=2.00'
ROUTE_WORN = ROUTE.replace(' - ROUTE', ' - wear=0.15 ROUTE')
ORDER = 'TE CENSUS headliner iron_chorus seed=731 w=11 - ORDER finished=12 crossings=100 gate_order_viol=0 gate_multi_viol=0 place_viol=0 rank_viol=1 finish_viol=0 route_event_viol=0 routes_open_at_end=0 enters=10 enter_with_other_next_gate=0 gates_on_route=0(of_which_entry_gate=0) samples=5'
STEP = 'TE CENSUS headliner iron_chorus seed=731 w=11 - ORDER_STEP amp_cut enter n=10 mean_m=14.50 min_m=14.20 max_m=14.70 place_gain=3 place_loss=0'
ENGINE = ['ROUTE iron_chorus amp_cut pad       v=22 | outcome=complete gate_t=8.00 walls=0',
          'ROUTE iron_chorus amp_cut road      v=22 | outcome=open gate_t=11.00 walls=0',
          'ROUTE iron_chorus amp_cut fall14    v=14 | outcome=failed:deck gate_t=15.00 walls=0']


def write(lines):
    f = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
    f.write('\n'.join(lines) + '\n')
    f.close()
    return f.name


class FairnessCompare(unittest.TestCase):
    def test_conditions_are_told_apart(self):
        races = fc.parse_census([write([ROUTE, ROUTE_WORN])])
        self.assertEqual(sorted(fc.condition(k[4], k[5]) for k in races), ['dry', 'worn@0.15'])

    def test_route_numbers_and_gain(self):
        races = fc.parse_census([write([ROUTE])])
        lines, summary = fc.route_tables(races)
        row = summary[('iron_chorus', 'amp_cut', 'dry')]
        self.assertEqual((row['done'], row['failed']), (9, 1))
        self.assertAlmostEqual(row['gain'], 2.0)       # road 9.00 minus completed 7.00
        self.assertAlmostEqual(row['loss'], 4.0)       # failed 13.00 minus road 9.00
        self.assertTrue(any('90.0 %' in line for line in lines))

    def test_wilson_interval_is_inside_zero_and_one_and_contains_the_rate(self):
        lo, hi = fc.wilson(9, 10)
        self.assertTrue(0 < lo < 0.9 < hi < 1)
        lo, hi = fc.wilson(0, 0)
        self.assertTrue(lo != lo and hi != hi)          # nothing measured: nan, never a made-up interval

    def test_integrity_flags_a_race_with_a_violation(self):
        races = fc.parse_census([write([ROUTE, ORDER, STEP])])
        total, bad = fc.integrity(races)
        self.assertEqual(total['rank_viol'], 1)
        self.assertEqual(len(bad), 1)
        steps = '\n'.join(fc.step_tables(races))
        self.assertIn('+14.5', steps)

    def test_engine_gain_loss_and_break_even(self):
        _, out = fc.engine_table(fc.parse_engine([write(ENGINE)]))
        row = out[('iron_chorus', 'amp_cut', 'dry')]
        self.assertAlmostEqual(row['gain'], 3.0)        # road 11.00 minus pad 8.00
        self.assertAlmostEqual(row['loss'][0], 4.0)     # fall 15.00 against the 22 m/s road 11.00
        self.assertAlmostEqual(row['break_even'][0], 4.0 / 7.0)


if __name__ == '__main__':
    unittest.main()
