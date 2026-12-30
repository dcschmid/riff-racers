"""The arithmetic and the parsers of the S5-31 variation tables (tools/validation/variation_report.py), on made-up lines with known answers."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation')]
import difficulty_matrix_report as dm
import variation_report as vr

DRIVERS = ['mika_blaze', 'nia_solara', 'daniel_stormforge', 'tex_rivers']


def race(seed, order, profile='headliner', track='iron_chorus', scenario='-', wseed=11, stops=None, base=100.0, digest=None):
    """One DM race: `order` is the list of driver names from the winner down; finish times grow by one second per place."""
    tag = f'{profile} {track} {seed} {wseed} {scenario}'
    lines = [f'DM RACE {tag} pack=shipped slot=ai human=- laps=3 drivers={len(order)} finished={len(order)} elapsed=1 ticks=1 phase=finished']
    for name_index, name in enumerate(DRIVERS, 1):
        place = order.index(name) + 1
        s = (stops or {}).get(name, 0)
        lines.append(f'DM D {tag} #{name_index} driver={name} kart=k grid={name_index} pos={place} finish={base + place:.3f} best=30.000 laps=3 tyre=dry stops={s} stop_laps={"2" if s else "-"} '
                     f'walls=0 spins=0 recoveries=0 mistakes=0 severe=0 contacts={place % 2}')
    lines.append(f'DM DIGEST {tag} {digest or "d%d" % seed}')
    return lines


def write(*races_):
    handle = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
    for i, lines in enumerate(races_):
        handle.write(f'### r{i}\n' + '\n'.join(lines) + '\n')
    handle.close()
    return handle.name


def parsed(*races_):
    return dm.parse([write(*races_)])


class VariationReport(unittest.TestCase):
    def test_spearman_of_equal_and_reversed_orders(self):
        self.assertAlmostEqual(vr.spearman([1, 2, 3, 4], [1, 2, 3, 4]), 1.0)
        self.assertAlmostEqual(vr.spearman([1, 2, 3, 4], [4, 3, 2, 1]), -1.0)
        self.assertIsNone(vr.spearman([1, 1, 1], [1, 2, 3]))

    def test_eta_squared_is_the_between_group_share(self):
        self.assertAlmostEqual(vr.eta_squared({'a': [1, 1], 'b': [3, 3]}), 1.0)
        self.assertAlmostEqual(vr.eta_squared({'a': [1, 3], 'b': [1, 3]}), 0.0)

    def test_r_squared_of_a_line(self):
        self.assertAlmostEqual(vr.r_squared([1, 2, 3, 4], [2, 4, 6, 8]), 1.0)
        self.assertIsNone(vr.r_squared([1, 1, 1], [1, 2, 3]))

    def test_spread_counts_winners_and_identical_orders(self):
        a = ['mika_blaze', 'nia_solara', 'daniel_stormforge', 'tex_rivers']
        b = ['nia_solara', 'mika_blaze', 'daniel_stormforge', 'tex_rivers']
        c = ['daniel_stormforge', 'tex_rivers', 'mika_blaze', 'nia_solara']
        races = parsed(race(1, a), race(2, b), race(3, c), race(4, a))
        table = '\n'.join(vr.spread_table(races))
        self.assertIn('| headliner | dry | `iron_chorus` | 4 | 3 | 2 von 4 (mika_blaze) | 3 |', table)
        self.assertTrue(table.rstrip().endswith('| 1 |'), table)          # seeds 1 and 4 have the same finishing order

    def test_identical_results_are_found_and_distinct_ones_are_not(self):
        a = ['mika_blaze', 'nia_solara', 'daniel_stormforge', 'tex_rivers']
        b = ['nia_solara', 'mika_blaze', 'daniel_stormforge', 'tex_rivers']
        pairs, flagged, _ = vr.identical_table(parsed(race(1, a), race(2, b, base=200.0), race(3, ['daniel_stormforge', 'tex_rivers', 'mika_blaze', 'nia_solara'], base=300.0)))
        self.assertEqual((pairs, flagged), (3, 0))
        pairs, flagged, table = vr.identical_table(parsed(race(1, a), race(2, a)))
        self.assertEqual((pairs, flagged), (1, 1))
        self.assertIn('gleiche Zielreihenfolge', '\n'.join(table))

    def test_strategy_table_counts_stop_patterns(self):
        a = ['mika_blaze', 'nia_solara', 'daniel_stormforge', 'tex_rivers']
        races = parsed(race(1, a, stops={'mika_blaze': 1}), race(2, a, stops={'mika_blaze': 1}), race(3, a))
        table = '\n'.join(vr.strategy_table(races))
        self.assertIn('| headliner | dry | 12 | 10 | 2 | 0 |', table)
        self.assertTrue(table.rstrip().split('|')[-3].strip() == '1', table)          # one race repeats the stop pattern of another

    def test_digest_conflict_between_files_is_found(self):
        a = ['mika_blaze', 'nia_solara', 'daniel_stormforge', 'tex_rivers']
        one, two = write(race(1, a, digest='aaaa')), write(race(1, a, digest='bbbb'))
        repeated, differing = vr.repeat_table([one, two])
        self.assertEqual((len(repeated), len(differing)), (1, 1))
        three = write(race(1, a, digest='aaaa'))
        repeated, differing = vr.repeat_table([one, three])
        self.assertEqual((len(repeated), len(differing)), (1, 0))

    def test_binomial_tails_and_the_driver_test(self):
        self.assertAlmostEqual(vr.binom_tail_low(0, 40), (11 / 12) ** 40)
        self.assertAlmostEqual(vr.binom_tail_low(40, 40), 1.0)
        self.assertAlmostEqual(vr.binom_tail_high(0, 10), 1.0)
        # ten races, the first driver always wins and always leads: flagged; the table names it
        order = list(DRIVERS)
        races = parsed(*[race(seed, order) for seed in range(1, 11)])
        lines, flagged = vr.driver_test_table(races)
        self.assertGreaterEqual(flagged, 1)
        row = next(x for x in lines if '| mika_blaze |' in x)
        self.assertIn('| 10 (0.8) |', row)
        self.assertTrue(row.rstrip().endswith('| JA |'), row)

    def test_grid_table_finds_a_start_position_effect(self):
        # the driver on grid slot k always finishes k-th: correlation +1, slope +1
        order = list(DRIVERS)
        races = parsed(*[race(seed, order) for seed in range(1, 8)])
        table = '\n'.join(vr.grid_table(races))
        self.assertIn('+1.000', table)

    def test_event_probe_lines_are_parsed_and_grouped_by_cause(self):
        raw = tempfile.NamedTemporaryFile('w', suffix='-variation-events.txt', delete=False)
        raw.write('\n'.join([
            'VE OVT headliner iron_chorus 801 11 - t=5 passer=1 passed=2 rank=3 cause=start',
            'VE OVT headliner iron_chorus 801 11 - t=50 passer=2 passed=3 rank=2 cause=pace',
            'VE OVT headliner iron_chorus 801 11 - t=90 passer=3 passed=1 rank=2 cause=pit',
            'VE RACE headliner iron_chorus 801 11 - laps=7 drivers=12 finished=12 elapsed=500 overtakes=3',
            'VE EVT headliner iron_chorus 801 11 - significant_collision=10 recovery=1 hazard_hit=0 tyre_damage=2 special_route_enter=4 special_route_complete=4 special_route_failed=0 pit_stop_done=1 pit_release=1 weather_change=0 rivalry_change=2 rivalry_resolved=1 boost_pad=5 jump_landing=3',
            'VE RIV headliner iron_chorus 801 11 - change=2 up=2 down=0 resolved=1 pairs=2',
            'VE LAPPOS headliner iron_chorus 801 11 - #1 finish_pos=2 1,3,2', '']))
        raw.close()
        ev = vr.parse_events([raw.name])
        self.assertEqual(len(ev), 1)
        table = '\n'.join(vr.cause_table(ev))
        self.assertIn('| headliner | dry | 1 | 3 | 1 (33 %) | 1 (33 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 0 (0 %) | 1 (33 %) |', table)
        self.assertIn('| 2 | 1 | 2 | 1 von 1 |', '\n'.join(vr.event_table(ev)))

    def test_near_table_compares_with_the_chance_of_an_event_in_the_window(self):
        raw = tempfile.NamedTemporaryFile('w', suffix='-variation-events.txt', delete=False)
        raw.write('\n'.join([
            'VE OVT headliner iron_chorus 801 11 - t=50 passer=2 passed=3 rank=2 cause=contact near=contact+route',
            'VE OVT headliner iron_chorus 801 11 - t=60 passer=2 passed=3 rank=2 cause=pace near=-',
            'VE OVT headliner iron_chorus 801 11 - t=5 passer=2 passed=3 rank=2 cause=start near=-',
            'VE RACE headliner iron_chorus 801 11 - laps=7 drivers=12 finished=12 elapsed=600 overtakes=3',
            'VE EVT headliner iron_chorus 801 11 - significant_collision=72 recovery=0 hazard_hit=0 tyre_damage=0 special_route_enter=0 special_route_complete=0 special_route_failed=0 pit_stop_done=0 pit_release=0 weather_change=0 rivalry_change=0 rivalry_resolved=0 boost_pad=0 jump_landing=0',
            '']))
        raw.close()
        table = '\n'.join(vr.near_table(vr.parse_events([raw.name])))
        # 2 overtakes outside the start; contact observed in 1 of 2 (50 %); chance: rate 72 / (12 * 600) = 0.01 per kart and second, window 5 s: 1 - exp(-0.1) = 9.5 %
        self.assertIn('| headliner | dry | 2 | 50 % / 10 % | 0 % / 0 % | 50 % / 0 % | 0 % / 0 % |', table)


if __name__ == '__main__':
    unittest.main()
