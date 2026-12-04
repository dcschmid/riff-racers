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


if __name__ == '__main__':
    unittest.main()
