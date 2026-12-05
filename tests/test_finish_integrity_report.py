"""Sprint 5 S5-32: the evaluation of the finish-integrity probe lines (tools/validation/finish_integrity_report.py)."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'tools', 'validation'))
import finish_integrity_report as fr  # noqa: E402

TAG = 'warm_up iron_chorus 901 11 - slotai'


def lines(times, emits=(), call=None, clips=(), rows_swap=False, place_override=None):
    """A synthetic race: times[i-1] is the finishing time of driver i; emits are (kind, focus, other) tuples."""
    n = len(times)
    order = sorted(range(1, n + 1), key=lambda i: (times[i - 1], i))
    out = [f'FI RACE {TAG} laps=3 drivers={n} finished={n} elapsed=1 phase=finished slot1=ai']
    for i in range(1, n + 1):
        place = order.index(i) + 1
        if place_override and i in place_override:
            place = place_override[i]
        out.append(f'FI FIN {TAG} #{i} place={place} finish={times[i - 1]:.9f} laps=3 finished=true order={place}')
    for kind, a, b in emits:
        out.append(f'FI EMIT {TAG} kind={kind} focus={a} other={b} t=1.0 accepted=true human=false')
    for place, i in enumerate(order, 1):
        out.append(f'FI ROW {TAG} d{i} place={place} status=finished total={times[i - 1]:.9f}')
    if call:
        out.append(f'FI CALL {TAG} ' + call)
    else:
        out.append(f'FI CALL {TAG} none')
    for c in clips:
        out.append(f'FI CLIP {TAG} kind={c} driver=1 other=2 time=1.0 score=70')
    out.append(f'FI DIGEST {TAG} abcd1234')
    return out


def load(rows):
    with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False) as f:
        f.write('\n'.join(rows) + '\n')
    try:
        races, conflicts = fr.parse([f.name])
    finally:
        os.unlink(f.name)
    return list(races.values())[0], conflicts


class FinishIntegrityReport(unittest.TestCase):
    def test_a_clean_race_has_no_problem(self):
        r, _ = load(lines([100.0, 101.0, 102.5, 104.0]))
        self.assertEqual(fr.check_race(r), [])

    def test_photo_pair_needs_its_call_and_clip_rules(self):
        t = [100.0, 100.03, 103.0, 106.0]
        good = lines(t, emits=[('photo', 2, 1)], call='kind=photo place=1 gap=0.030000000 winner=d1 other=d2 detail=WIN BY 0.030 S', clips=['photo'])
        self.assertEqual(fr.check_race(load(good)[0]), [])
        missing = lines(t, emits=[], call='kind=photo place=1 gap=0.030000000 winner=d1 other=d2 detail=x')
        self.assertTrue(any('no photo call' in b for b in fr.check_race(load(missing)[0])))
        wrong = lines(t, emits=[('finish', 2, 1)], call='kind=photo place=1 gap=0.030000000 winner=d1 other=d2 detail=x')
        self.assertTrue(any('wrong kind' in b for b in fr.check_race(load(wrong)[0])))
        silent = lines(t, emits=[('photo', 2, 1)], call=None)
        self.assertTrue(any('result screen names no photo' in b for b in fr.check_race(load(silent)[0])))

    def test_strict_limits(self):
        for gap, kind in ((0.0499, "photo"), (0.0501, "finish"), (0.3999, "finish"), (0.4001, None)):
            r, _ = load(lines([100.0, 100.0 + gap, 110.0, 120.0], emits=([(kind, 2, 1)] if kind else []),
                              call=(f'kind={"photo" if kind == "photo" else "close"} place=1 gap={gap:.9f} winner=d1 other=d2 detail=x' if kind else None)))
            self.assertEqual(fr.check_race(r), [], (gap, kind))

    def test_unneeded_call_and_wrong_place_are_found(self):
        r, _ = load(lines([100.0, 105.0, 110.0], emits=[('finish', 1, 2)]))
        self.assertTrue(any('a call for a gap' in b for b in fr.check_race(r)))
        r, _ = load(lines([100.0, 105.0, 110.0], place_override={1: 2}))
        self.assertTrue(any('place of #1' in b for b in fr.check_race(r)))

    def test_equal_times_take_the_lower_id_and_digest_conflict_is_reported(self):
        r, _ = load(lines([100.0, 100.0, 120.0], emits=[('photo', 2, 1)], call='kind=photo place=1 gap=0.000000000 winner=d1 other=d2 detail=SAME FINISHING TIME'))
        self.assertEqual(fr.check_race(r), [])
        rows = lines([100.0, 105.0]) + [f'FI DIGEST {TAG} ffff0000']
        _, conflicts = load(rows)
        self.assertEqual(conflicts, [TAG])

    def test_retention_table_tells_own_merged_and_lost(self):
        t = [100.0, 100.03, 103.0, 106.0]
        base = lines(t, emits=[('photo', 2, 1)], call='kind=photo place=1 gap=0.030000000 winner=d1 other=d2 detail=x')
        own = base[:-1] + [f'FI CLIP {TAG} kind=photo driver=2 other=1 time=1.0 score=80 start=-2.0 stop=5.0', base[-1]]
        merged = base[:-1] + [f'FI CLIP {TAG} kind=collision driver=7 other=8 time=1.0 score=85 start=-2.0 stop=5.0', base[-1]]
        lost = base[:-1] + [f'FI CLIP {TAG} kind=collision driver=7 other=8 time=50.0 score=85 start=47.0 stop=54.0', base[-1]]
        for rows, col in ((own, 1), (merged, 2), (lost, 3)):
            r, _ = load(rows)
            text = '\n'.join(fr.tables({TAG: r}))
            row = next(x for x in text.splitlines() if x.startswith('| Fotofinish, Podiumskampf |'))
            cells = [c.strip() for c in row.strip('|').split('|')]
            self.assertEqual(cells[1], '1')
            self.assertEqual(cells[col + 1] if col else cells[1], '1', (col, row))

    def test_tables_run_on_a_synthetic_set(self):
        r, _ = load(lines([100.0, 100.03, 103.0, 106.0], emits=[('photo', 2, 1), ('photo', 1, 2)],
                          call='kind=photo place=1 gap=0.030000000 winner=d1 other=d2 detail=x', clips=['photo']))
        text = '\n'.join(fr.tables({TAG: r}))
        self.assertIn('Paare mit mehr als einem Aufruf', text)
        self.assertIn('keine', text.split('### Widersprüche')[1])


if __name__ == '__main__':
    unittest.main()
