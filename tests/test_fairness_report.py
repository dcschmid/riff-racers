"""The parser and the arithmetic of the S5-30 fairness audit tables (tools/validation/fairness_report.py), on made-up lines with known answers."""
from pathlib import Path
import contextlib
import io
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / 'tools/validation')]
import fairness_report as fr


def race(profile='headliner', track='iron_chorus', seed=731, scenario='-', mode='-', finishes=(100.0, 101.0, 102.0, 103.0), laps=3, digest='cafe', chase=0.0, lift=0.0,
         extra=(), wseed=11, order=None, jumps=0, peak=0.9):
    tag = f'{profile} {track} {seed} {wseed} {scenario} {mode}'
    n = len(finishes)
    lines = [f'FA RACE {tag} laps={laps} drivers={n} finished={n} elapsed={max(finishes)} ticks=1 phase=finished slot1=human']
    ranked = sorted(range(n), key=lambda i: finishes[i])
    for i, t in enumerate(finishes, 1):
        place = ranked.index(i - 1) + 1
        lines.append(f'FA TIME {tag} #{i} finished=true finish={t:.6f} lapsum={t:.6f} lastgate={t:.6f} tick_minus_finish=0.00500 order_place={place} expected_place={place} position={place}')
        lines.append(f'FA LAP {tag} #{i} ' + ','.join(f'{t / laps:.3f}' for _ in range(laps)))
        lines.append(f'FA PACE {tag} #{i} chased={chase * laps:.1f} lifted={lift * laps:.1f} laps=' + ','.join(f'{chase:.3f}/{lift:.3f}' for _ in range(laps)))
        lines.append(f'FA SPEED {tag} #{i} peak_ratio={peak:.4f} ticks_over_ceiling=0 peak=35.00 ceiling=38.00')
    lines.extend(extra)
    lead = ','.join(str(ranked[k] + 1) for k in range(min(3, n)))
    lines.append(f'FA ORDER {tag} lead_at_last_lap={order or lead} gap_m=12.0 winner={ranked[0] + 1} elapsed_bad=0 jumps={jumps} jump_max=0.00')
    lines.append(f'FA DIGEST {tag} {digest}')
    return lines


def write(lines):
    handle = tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False)
    handle.write('\n'.join(lines) + '\n')
    handle.close()
    return handle.name


class FairnessReport(unittest.TestCase):
    def test_integrity_counts_every_check(self):
        bad = race(seed=741, extra=['FA JUMP headliner iron_chorus 741 11 - - #2 t=10.00 moved=20.00 allowed=1.80', 'FA JUMP headliner iron_chorus 741 11 - - #3 t=11.00 moved=20.00 allowed=1.80'])
        bad[1] = bad[1].replace('lapsum=100.000000', 'lapsum=100.500000')          # one driver whose laps do not add up
        races = fr.parse_all([write(race() + bad)])
        table = '\n'.join(fr.integrity_table(races))
        self.assertIn('| headliner | 2 | 2 von 2 | 2 | 0 | 7 von 8 | 8 von 8 | 8 von 8 | 8 von 8 | 0.900 | 0 |', table)

    def test_integrity_flags_a_finish_outside_its_step(self):
        lines = race()
        lines[1] = lines[1].replace('tick_minus_finish=0.00500', 'tick_minus_finish=0.05000')
        table = '\n'.join(fr.integrity_table(fr.parse_all([write(lines)])))
        self.assertIn('| headliner | 1 | 1 von 1 | 0 | 0 | 4 von 4 | 4 von 4 | 3 von 4 | 4 von 4 | 0.900 | 0 |', table)

    def test_runaway_table_compares_the_field_with_and_without_pack_pace(self):
        f1 = [100.0, 100.0, 110.0, 120.0, 130.0]
        files = [write(race(finishes=[90.0, 100.0, 110.0, 120.0, 130.0])),                       # base: field of four (slot 1 is the first), median 115
                 write(race(mode='fast1=1.08', finishes=[80.0, 90.0, 100.0, 110.0, 120.0])),       # field median 105: -10
                 write(race(mode='pack0', finishes=[90.0, 100.0, 110.0, 120.0, 130.0])),
                 write(race(mode='pack0+fast1=1.08', finishes=[80.0, 98.0, 108.0, 118.0, 128.0]))]  # median 113: -2
        table = '\n'.join(fr.runaway_table(fr.parse_all(files)))
        self.assertIn('| `iron_chorus` | 731 | 115.0 | 105.0 | -10.0 | 115.0 | 113.0 | -2.0 | 1 / 1 |', table)
        self.assertIn('Alle 1 Rennen mit Pack-Pace: Median -10.0 s, Spanne -10.0 bis -10.0 s. Die 1 Rennen mit Gegenprobe: mit Pack-Pace Median -10.0 s, ohne Pack-Pace Median -2.0 s', table)

    def test_a_jump_at_a_respawn_is_not_unexplained(self):
        extra = ['FA JUMP headliner iron_chorus 731 11 - - #3 t=40.00 moved=43.25 allowed=1.87',
                 'FA JUMP headliner iron_chorus 731 11 - - #4 t=70.00 moved=30.00 allowed=1.87',
                 'FA RECOVERY headliner iron_chorus 731 11 - - #3 reason=offtrack type=ai t=40.00 gain_m=-12.50 dpassed=0 dlaps=0 dlapstart=0.000000 dgates=0 finished=false']
        races = fr.parse_all([write(race(extra=extra))])
        self.assertEqual(fr.unexplained_jumps(next(iter(races.values()))), 1)          # the jump of driver 4 has no respawn

    def test_recoveries_group_by_reason_and_type(self):
        extra = ['FA RECOVERY headliner iron_chorus 731 11 - - #3 reason=offtrack type=ai t=40.00 gain_m=-12.50 dpassed=0 dlaps=0 dlapstart=0.000000 dgates=0 finished=false',
                 'FA RECOVERY headliner iron_chorus 731 11 - - #4 reason=offtrack type=ai t=50.00 gain_m=4.00 dpassed=0 dlaps=0 dlapstart=0.000000 dgates=0 finished=false',
                 'FA RECOVERY headliner iron_chorus 731 11 - - #1 reason=stationary type=human t=60.00 gain_m=-3.00 dpassed=1 dlaps=0 dlapstart=0.000000 dgates=0 finished=false']
        table = '\n'.join(fr.recovery_table(fr.parse_all([write(race(extra=extra))])))
        self.assertIn('| offtrack | ai | 2 | 0 | 0 | -4.2 | +4.0 | 1 |', table)
        self.assertIn('| stationary | human | 1 | 1 | 0 |', table)                       # the gate state of this one changed
        self.assertIn('NOT MEASURED', '\n'.join(fr.recovery_table(fr.parse_all([write(race())]))))

    def test_pace_effect_compares_laps_with_and_without_the_coupling(self):
        lines = race(chase=0.9, finishes=(300.0, 291.0, 294.0, 297.0))
        lines += race(seed=741, chase=0.0, finishes=(300.0, 303.0, 303.0, 303.0))
        table = '\n'.join(fr.effect_table(fr.parse_all([write(lines)])))
        self.assertIn('Verfolgung', table)
        self.assertIn('(', table)

    def test_head_table_counts_swaps_of_the_last_lap(self):
        extra = ['FA SWAP headliner iron_chorus 731 11 - - lap=3 frac=0.980 head=1->2 second=2->1 gap_m=0.5 dist_m=3.0',
                 'FA SWAP headliner iron_chorus 731 11 - - lap=3 frac=0.500 head=2->1 second=1->2 gap_m=40.0 dist_m=60.0',
                 'FA SWAP headliner iron_chorus 731 11 - - lap=1 frac=0.500 head=1->2 second=2->1 gap_m=1.0 dist_m=2.0',
                 'FA SWAP headliner iron_chorus 731 11 - - lap=3 frac=0.600 head=1->1 second=2->3 gap_m=20.0 dist_m=30.0',          # only the second place: not a change at the head
                 'FA SWAP headliner iron_chorus 731 11 - - lap=2 frac=0.100 head=2->3 second=1->2 gap_m=0.1 dist_m=12.0']
        table = '\n'.join(fr.head_table(fr.parse_all([write(race(extra=extra))])))
        self.assertIn('| headliner | 1 | 1 von 1 | 1 von 1 | 12.0 | 4 | 2 | 1 | 1 | 2 | 1 |', table)

    def test_type_table_compares_fingerprints_and_times(self):
        same = race(digest='aaaa') + race(mode='slotai', digest='aaaa')
        diff = race(seed=741, digest='aaaa') + race(seed=741, mode='slotai', digest='bbbb', finishes=(100.0, 101.0, 102.0, 103.5))
        table = '\n'.join(fr.type_table(fr.parse_all([write(same + diff)])))
        self.assertIn('| headliner | `iron_chorus` | 731 | - | aaaa | aaaa | ja | ja |', table)
        self.assertIn('| headliner | `iron_chorus` | 741 | - | aaaa | bbbb | NEIN | NEIN |', table)

    def test_slot_table_and_weather_table(self):
        lines = race() + race(mode='slow1=0.85', finishes=(130.0, 101.0, 102.0, 103.0)) + race(seed=731, scenario='wet_day', wseed=21, finishes=(120.0, 111.0, 112.0, 113.0))
        races = fr.parse_all([write(lines)])
        slot = '\n'.join(fr.slot_table(races))
        self.assertIn('| `iron_chorus` | 15 % langsamer | 4 | +28.0 |', slot)
        weather = '\n'.join(fr.weather_table(races))
        self.assertIn('| `iron_chorus` | wet_day | Autopilot (Mensch-Slot) | +10.0 | +20.0 | +10.0 |', weather)

    def test_main_runs(self):
        path = write(race())
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = fr.main([path])
        self.assertEqual(code, 0)
        self.assertIn('Integrität', buffer.getvalue())


if __name__ == '__main__':
    unittest.main()
