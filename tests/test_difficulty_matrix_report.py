"""The parser and the arithmetic of the S5-27 difficulty matrix (tools/validation/difficulty_matrix_report.py), on made-up lines with known answers."""
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation')]
import difficulty_matrix_report as dm


def race_lines(profile, track, seed, scenario='-', human='-', times=(100.0, 101.0, 103.5), laps=3, slot=None):
    """A made-up race: len(times) drivers, driver i finishes at times[i] in `laps` equal laps."""
    tag = f'{profile} {track} {seed} 11 {scenario}'
    slot_field = f' slot={slot}' if slot else ''
    lines = [f'DM RACE {tag}{slot_field} human={human} laps={laps} drivers={len(times)} finished={len(times)} elapsed={max(times)} ticks=1 phase=finished']
    for i, t in enumerate(times, 1):
        place = i
        lines.append(f'DM D {tag} #{i} driver=d{i} kart=k{i} grid={i} pos={place} finish={t:.3f} best={t / laps:.3f} laps={laps} tyre=dry stops={1 if i == 2 else 0} stop_laps={"2" if i == 2 else "-"} '
                     f'walls=1 spins=0 recoveries=0 mistakes=2 severe=0 contacts=0 enter=1 done=1 failed=0 takeoffs=1 landings=1 perfect=0')
        lines.append(f'DM LAPS {tag} #{i} ' + ','.join(f'{t / laps:.3f}' for _ in range(laps)))
    lines.append(f'DM DIGEST {tag} deadbeef')
    return lines


def custom_race(profile, track, seed, drivers, pack='shipped', scenario='-', slot='autopilot', extra=()):
    """A made-up race with explicit lap times: drivers = [(laps, stops, stop_laps, tyre_end, vmax, best)], slot 1 first."""
    tag = f'{profile} {track} {seed} 11 {scenario}'
    n = len(drivers[0][0])
    lines = [f'DM RACE {tag} pack={pack} slot={slot} human=- laps={n} drivers={len(drivers)} finished={len(drivers)} elapsed=1 ticks=1 phase=finished']
    order = sorted(range(len(drivers)), key=lambda i: sum(drivers[i][0]))
    for i, (times, stops, stop_laps, tyre_end, vmax, best) in enumerate(drivers, 1):
        place = order.index(i - 1) + 1
        lines.append(f'DM D {tag} #{i} driver=d{i} kart=k{i} grid={i} pos={place} finish={sum(times):.3f} best={best:.3f} laps={n} tyre=dry stops={stops} stop_laps={stop_laps} '
                     f'walls=0 spins=0 recoveries=0 mistakes=0 severe=0 contacts=0 enter=1 done=1 failed=0 takeoffs=0 landings=0 perfect=0 tyre_end={tyre_end:.3f} set_end=1 vmax={vmax:.2f}')
        lines.append(f'DM LAPS {tag} #{i} ' + ','.join(f'{t:.3f}' for t in times))
    lines.extend(extra)
    lines.append(f'DM DIGEST {tag} cafe')
    return lines


def write(lines):
    f = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
    f.write('\n'.join(lines) + '\n')
    f.close()
    return f.name


class DifficultyMatrixReport(unittest.TestCase):
    def test_cell_numbers(self):
        lines = race_lines('warm_up', 'iron_chorus', 731) + race_lines('warm_up', 'iron_chorus', 741, times=(110.0, 112.0, 115.0))
        rows = dm.cell_rows(dm.parse([write(lines)]))
        row = rows[('iron_chorus', 'warm_up')]
        self.assertEqual(row['seeds'], [731, 741])
        self.assertEqual(row['winner'], [100.0, 110.0])
        self.assertAlmostEqual(row['winner_median'], 105.0)
        self.assertAlmostEqual(row['margin_median'], (1.0 + 2.0) / 2)          # 2nd minus 1st per race, median of two
        self.assertAlmostEqual(row['spread_median'], (3.5 + 5.0) / 2)          # last minus first
        self.assertTrue(row['laps_ok'])
        self.assertEqual(row['stops'], [1, 1])

    def test_unrun_cells_are_not_tested_never_filled(self):
        rows = dm.cell_rows(dm.parse([write(race_lines('warm_up', 'iron_chorus', 731))]))
        table = '\n'.join(dm.matrix_table(rows))
        self.assertEqual(table.count('NOT TESTED'), 24)           # 25 matrix rows, one measured
        self.assertIn('DM-01', table)
        self.assertIn('DM-25', table)

    def test_variants_are_kept_out_of_the_matrix(self):
        lines = race_lines('headliner', 'iron_chorus', 731, times=(200.0, 202.0, 206.0), laps=7) + race_lines('headliner', 'iron_chorus', 731, scenario='rain_front', times=(210.0, 213.0, 216.0), laps=7)
        races = dm.parse([write(lines)])
        rows = dm.cell_rows(races)
        self.assertEqual(rows[('iron_chorus', 'headliner')]['seeds'], [731])
        variant = '\n'.join(dm.variants(races))
        self.assertIn('rain_front', variant)
        self.assertIn('+11.0', variant)                             # field median 213 against 202: the rain costs 11 s

    def test_blocks_with_the_same_tag_stay_apart(self):
        # the same profile, track, seed: the default human race and the rotated human race are two races with their own drivers and times
        a = race_lines('headliner', 'iron_chorus', 731, times=(200.0, 202.0, 206.0), laps=7)
        b = race_lines('headliner', 'iron_chorus', 731, human='imani_reed', times=(190.0, 195.0, 199.0), laps=7)
        path = write(['### base'] + a + ['### rotated'] + b)
        races = dm.parse([path])
        self.assertEqual(len(races), 2)
        winners = sorted(r.finishers[0]['finish'] for r in races.values())
        self.assertEqual(winners, [190.0, 200.0])

    def test_slot_as_ai_is_compared_with_the_autopilot_slot_of_the_same_race(self):
        base = race_lines('encore', 'iron_chorus', 731, times=(100.0, 101.0, 130.0), laps=9)
        # the slot-as-AI race of the same track, profile and seed has another order
        ai = race_lines('encore', 'iron_chorus', 731, times=(105.0, 101.0, 108.0), laps=9, slot='ai')
        races = dm.parse([write(['### base'] + base + ['### slotai'] + ai)])
        self.assertEqual(len(dm.base_races(races)), 1)             # the slot-as-AI race is not a matrix race
        table = '\n'.join(dm.slot_table(races))
        self.assertIn('| encore | 1 |', table)
        self.assertIn('NOT TESTED', table)                         # profiles without a slot-as-AI race

    def test_integrity_flags_a_wrong_lap_count_and_a_missing_driver(self):
        lines = race_lines('encore', 'iron_chorus', 731, laps=8, times=(100.0, 101.0))
        races = dm.parse([write(lines)])
        bad = [why for _, why in dm.integrity(races)]
        self.assertTrue(any('Rundenzahl' in why for why in bad))
        self.assertTrue(any('zwölf' in why for why in bad))

    def test_rounds_lap_ladder_wear_and_stop_cost(self):
        # four drivers, 3 laps: three never stop, one stops in lap 2 (+10 s against its lap 1)
        drivers = [([90.0, 80.0, 70.0], 0, '-', 0.55, 30.0, 70.0), ([92.0, 82.0, 74.0], 0, '-', 0.50, 29.0, 74.0),
                   ([94.0, 84.0, 78.0], 0, '-', 0.40, 29.5, 78.0), ([90.0, 100.0, 70.0], 1, '2', 0.90, 29.0, 70.0)]
        races = dm.parse([write(custom_race('warm_up', 'iron_chorus', 731, drivers))])
        race = next(iter(races.values()))
        ladder = dm.ladder_of([race], 'warm_up')
        self.assertEqual([dm.median(x) for x in ladder], [92.0, 82.0, 74.0])                  # the stopper is left out of the stint ladder
        table = '\n'.join(dm.lap_ladder(races))
        self.assertIn('| warm_up | `iron_chorus` | 1 | 3 | 92.0 | 82.0 | 74.0 | - | - | - | - | -8.0 |', table)
        wear = '\n'.join(dm.wear_table(races))
        self.assertIn('| warm_up | 4 | 3 | 0.500 | 0.400 | 3 | 0 | 1 |', wear)               # three drivers without a stop, all below 0.70, none below 0.30
        cost = '\n'.join(dm.stop_cost_table(races))
        self.assertIn('| warm_up | `iron_chorus` | 4 | 1 | +10.0 |', cost)                    # the stop lap against the lap before it
        self.assertIn('| 8.0 | 0 von 3 |', cost)                                                  # the stay-out losses are 10, 8 and 6 s (median 8): none exceeds the +10 s of the stop

    def test_rounds_finish_speed_and_pack_zero(self):
        a = [([90.0, 80.0, 70.0], 0, '-', 0.6, 30.0, 70.0), ([91.0, 81.0, 71.0], 0, '-', 0.6, 31.0, 71.0), ([92.0, 82.0, 72.5], 0, '-', 0.6, 29.0, 72.5), ([93.0, 83.0, 73.0], 0, '-', 0.6, 28.0, 73.0)]
        shipped = custom_race('warm_up', 'razorline_riot', 731, a)
        free = custom_race('warm_up', 'razorline_riot', 731, [([90.0, 80.0, 79.0], 0, '-', 0.6, 30.0, 79.0), ([91.0, 81.0, 80.0], 0, '-', 0.6, 31.0, 80.0), ([92.0, 82.0, 81.0], 0, '-', 0.6, 29.0, 81.0), ([93.0, 83.0, 82.0], 0, '-', 0.6, 28.0, 82.0)], pack='0')
        races = dm.parse([write(['### a'] + shipped + ['### b'] + free)])
        self.assertEqual(len(dm.short_races(races, 'shipped')), 1)
        self.assertEqual(len(dm.short_races(races, '0')), 1)
        pack = '\n'.join(dm.pack_ladder(races))
        self.assertIn('-9.8 / -1.0', pack)                                                     # last lap against the one before: the coupling shows as a drop of about 10 s, none without it
        finish = '\n'.join(dm.finish_table(races))
        self.assertIn('| warm_up | 1 | 3.00 | 0 | 0 | 1 | 9.0 | - |', finish)                  # gap 3.0 s (third is 246.5 against 243), 9 s first to last; three AI drivers are too few for a rank correlation
        five = [([90.0 + i, 80.0 + i, 70.0 + i], 0, '-', 0.6, 30.0, 70.0 + i) for i in range(5)]
        five_race = next(iter(dm.parse([write(custom_race('warm_up', 'iron_chorus', 731, five))]).values()))
        self.assertAlmostEqual(dm.spearman(five_race), 1.0)                                    # the order of the finish is the order of the best laps
        five[1], five[2] = ([90.0, 80.0, 70.0], 0, '-', 0.6, 30.0, 75.0), ([91.0, 81.0, 71.0], 0, '-', 0.6, 30.0, 70.5)      # slower best lap in front of a faster one
        mixed = next(iter(dm.parse([write(custom_race('warm_up', 'iron_chorus', 731, five))]).values()))
        self.assertLess(dm.spearman(mixed), 1.0)
        speed = '\n'.join(dm.speed_table(races))
        self.assertIn('| warm_up | 1 | 31.00 | 31.00 | 30.00 | 30.00 |', speed)               # AI peak over slot 1 peak: here the AI is faster in this made-up race, the table only reports it
        self.assertIn('NOT TESTED', '\n'.join(dm.pack_ladder(races)))                        # opening act and the other tracks have no pack0 race

    def test_rounds_report_runs_and_has_no_violation(self):
        lines = race_lines('warm_up', 'iron_chorus', 731)
        path = write(lines)
        import io
        import contextlib
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = dm.main(['--rounds', path])
        self.assertEqual(code, 0)
        text = buffer.getvalue()
        self.assertIn('Rundenleiter', text)
        self.assertIn('NOT TESTED', text)                                                     # the cells without a race are never filled

    def test_route_entries_are_counted_per_lap_and_missing_lines_are_not_measured(self):
        lines = ['### a'] + ['DM ROUTE warm_up razorline_riot 731 11 - driver=3 route=catwalk_cut lap=3 t=215.2', 'DM ROUTE warm_up razorline_riot 731 11 - driver=2 route=catwalk_cut lap=2 t=134.1',
                           'DM ROUTE warm_up razorline_riot 731 11 - driver=5 route=catwalk_cut lap=3 t=216.0'] + race_lines('warm_up', 'razorline_riot', 731)
        races = dm.parse([write(lines)])
        race = next(iter(races.values()))
        self.assertEqual(sorted(x[2] for x in race.routes), [2, 3, 3])
        table = '\n'.join(dm.route_laps(races))
        self.assertIn('| warm_up | `razorline_riot` | ausgeliefert | 1 | 0 | 1 | 2 |', table)
        none = dm.parse([write(race_lines('warm_up', 'razorline_riot', 731))])
        self.assertIn('NOT MEASURED', '\n'.join(dm.route_laps(none)))

    def long_drivers(self, finish_offsets, stops, tyre_ends, laps=9):
        """Made-up Encore drivers: lap i of driver d costs 100 + offset s; stops[d] = lap of the stop or '-'."""
        out = []
        for off, st, te in zip(finish_offsets, stops, tyre_ends):
            out.append(([100.0 + off] * laps, 0 if st == '-' else 1, st, te, 30.0, 100.0 + off))
        return out

    def test_long_stop_timing_and_dominance(self):
        drivers = self.long_drivers([0.0, 0.5, 1.0, 1.5, 2.0], ['4', '4', '5', '-', '4'], [0.5, 0.5, 0.4, 0.1, 0.5])
        races = dm.parse([write(custom_race('encore', 'iron_chorus', 731, drivers, slot='ai'))])
        table = '\n'.join(dm.stop_timing_table(races))
        self.assertIn('| encore | 1 | 5 | 1 | 4 | 0 | 4:3 5:1 | 4 | 75 % |', table)           # one driver never stops; three of four stops are in lap 4
        self.assertIn('NOT TESTED', table)                                                    # legendary_set has no race
        timing = '\n'.join(dm.timing_matters(races))
        self.assertIn('| encore | 1 |', timing)

    def test_long_end_phase_counts_runs_below_the_plateau(self):
        extra = ['DM COND encore iron_chorus 731 11 - #1 0.9,0.5,0.1,0.1,0.1,0.1,0.1,0.1']
        drivers = self.long_drivers([0.0, 1.0, 2.0, 3.0, 4.0], ['-'] * 5, [0.10, 0.5, 0.5, 0.5, 0.5])
        races = dm.parse([write(custom_race('encore', 'iron_chorus', 731, drivers, slot='ai', extra=extra))])
        text = '\n'.join(dm.end_phase_table(races))
        self.assertIn('| encore | 5 | 0.500 | 1 | 1 | 7 | 1 von 1 |', text)                  # six lap ends and the finish below 0.15: a run of seven

    def test_long_reasons_ticks_and_sweep(self):
        stop = ['DM STOP encore iron_chorus 731 11 - compound_from=dry compound_to=dry condition=0.2 damage=0 id=2 lap=3 reason=UNDERCUT',
                'DM STOP encore iron_chorus 731 11 - aborted=true condition=0.9 id=3 lap=1 reason=PLAYER',
                'DM TICK encore iron_chorus 731 11 - n=100 p50_ms=10.000 p99_ms=12.000 p999_ms=15.000 max_ms=40.000']
        drivers = self.long_drivers([0.0, 1.0, 2.0, 3.0, 4.0], ['-', '4', '-', '-', '-'], [0.4] * 5)
        ref = custom_race('encore', 'iron_chorus', 731, drivers)
        sweep = custom_race('encore', 'iron_chorus', 731, [([100.0] * 8 + [115.0], 1, '5', 0.9, 30.0, 100.0)] + drivers[1:], slot='stop5', extra=stop[:1])
        races = dm.parse([write(['### a'] + custom_race('encore', 'iron_chorus', 731, drivers, slot='ai', extra=stop) + ['### b'] + ref + ['### c'] + sweep)])
        reasons = '\n'.join(dm.reason_table(races))
        self.assertIn('UNDERCUT 1', reasons)                                                  # the aborted visit is not a stop
        self.assertNotIn('PLAYER', reasons)
        ticks = '\n'.join(dm.tick_table(races))
        self.assertIn('| encore | 1 | 10.00 | 12.00 | 15.00 | 40.0 | 4.0-fach |', ticks)
        table = '\n'.join(dm.sweep_table(races))
        self.assertIn('| encore | `iron_chorus` | 5 | 1 | 5 |', table)
        self.assertIn('+15.0', table)                                                          # 15 s more than the same race without a stop (900 against 915)
        self.assertEqual(len(dm.long_races(races)), 1)                                         # sweeps and the autopilot race are not in the AI-slot set

    def test_long_report_runs(self):
        import io
        import contextlib
        path = write(race_lines('encore', 'iron_chorus', 731, laps=9, slot='ai'))
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = dm.main(['--long', path])
        self.assertEqual(code, 0)
        self.assertIn('Stoppzeitpunkte', buffer.getvalue())


if __name__ == '__main__':
    unittest.main()
