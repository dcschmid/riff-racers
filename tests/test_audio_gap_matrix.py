"""S4-05: the sound-gap matrix is proven against the project, and the check refuses the mistakes it exists to catch."""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gap_matrix as gm  # noqa: E402


def rows():
    return gm.read_csv(gm.CSV_DEFAULT)


def by_id(data, gap_id):
    return next(r for r in data if r['gap_id'] == gap_id)


class GapMatrix(unittest.TestCase):
    def test_real_matrix_passes_and_covers_the_inventory(self):
        errors, report = gm.check(rows(), ROOT)
        self.assertEqual([], errors)
        summary = report['summary']
        self.assertEqual(103, summary["registry_ids"])                      # + the 2 gust sounds (Sprint 6 F05-T10); 87 + the 3 hot grate sounds (Sprint 6 I01-T10) + the 8 sound ids registered by S4-09 + the 3 hazard sounds of the Iron Chorus bank (S4-14 follow-up) + surface_kerb (S4-16 follow-up) - mw_factory_hum and industrial_hum (no caller, unregistered in the follow-up of S4-25) + crowd_podium_cheer (S4-31: the finish line's crowd cuts in the shell's bank)
        self.assertEqual([], summary['registry_ids_unmapped'])
        self.assertEqual([], summary['bus_events_missing'])
        self.assertTrue(all(r['trigger_verified'] for r in report['rows']))

    def test_report_is_identical_between_runs(self):
        first = gm.check(rows(), ROOT)[1]
        second = gm.check(rows(), ROOT)[1]
        self.assertEqual(first, second)

    def test_candidate_without_a_use_case_is_refused(self):
        data = rows()
        by_id(data, 'GM-PIT-05')['trigger_check'] = 'none'
        self.assertTrue(any('no candidate without a concrete use case' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-ENG-01')['candidate'] = 'yes'
        self.assertTrue(any('COVERED rows produce no candidate' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-PIT-05')['target_pkg'] = ''
        self.assertTrue(any('target_pkg is empty' in e for e in gm.check(data, ROOT)[0]))

    def test_generator_source_rules(self):
        data = rows()
        by_id(data, 'GM-PIT-05')['dependency'] = 'S4-20'
        self.assertTrue(any('licence gate L13' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-PIT-05')['source'] = 'dasheng'
        self.assertTrue(any('source "dasheng"' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-ENG-04')['source'] = 'gaf_sa3'
        self.assertTrue(any('source gaf_sa3 without a candidate' in e for e in gm.check(data, ROOT)[0]))

    def test_recorded_source_route_with_generator_fallback(self):
        data = rows()
        self.assertEqual('recorded_cc0;gaf_sa3', by_id(data, 'GM-PIT-05')['source'])                       # S4-07: cut from CC0 recordings, the model stays the fallback
        self.assertEqual([], gm.check(data, ROOT)[0])
        by_id(data, 'GM-PIT-05')['dependency'] = 'S4-20'                                                       # a fallback to Stable Audio 3 still names the licence gate
        self.assertTrue(any('licence gate L13' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-PIT-05')['source'] = 'recorded_cc0'
        by_id(data, 'GM-PIT-05')['dependency'] = 'S4-20; S4-09'                                                # recorded only: no generator licence involved
        self.assertEqual([], gm.check(data, ROOT)[0])
        data = rows()
        by_id(data, 'GM-ENG-04')['source'] = 'recorded_cc0'
        self.assertTrue(any('source recorded_cc0 without a candidate' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-PIT-05')['source'] = 'recorded_cc0;dasheng'
        self.assertTrue(any('source "dasheng"' in e for e in gm.check(data, ROOT)[0]))

    def test_unknown_sound_trigger_and_asset_are_found(self):
        data = rows()
        by_id(data, 'GM-DRF-01')['existing_assets'] = 'drift_start;no_such_sound'
        self.assertTrue(any('"no_such_sound" not in sounds.json' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-DRF-01')['trigger_check'] = 'bus:no_such_event'
        self.assertTrue(any('trigger not verified' in e and 'no_such_event' in e for e in gm.check(data, ROOT)[0]))
        data = rows()
        by_id(data, 'GM-PIT-05')['trigger_check'] = 'src:game/core/audio/pit.lua::text_that_is_not_there'
        self.assertTrue(any('trigger not verified' in e for e in gm.check(data, ROOT)[0]))

    def test_inventory_gap_is_found_both_ways(self):
        data = [r for r in rows() if r['gap_id'] != 'GM-JMP-02']
        errors = gm.check(data, ROOT)[0]
        self.assertTrue(any('"airtime"' in e and 'no matrix row' in e for e in errors))
        original = gm.emit_sites

        def with_new_event(root):
            sites = original(root)
            sites['brand_new_event'] = ['game/core/fake.lua:1']
            return sites
        gm.emit_sites = with_new_event
        try:
            errors = gm.check(rows(), ROOT)[0]
        finally:
            gm.emit_sites = original
        self.assertTrue(any('"brand_new_event"' in e for e in errors))

    def test_p0_rows_name_dependency_and_integration(self):
        data = rows()
        p0 = [r for r in data if r['priority'] == 'P0']
        self.assertGreaterEqual(len(p0), 1)
        broken = copy.deepcopy(data)
        by_id(broken, p0[0]['gap_id'])['dependency'] = ''
        self.assertTrue(any('names its dependency' in e for e in gm.check(broken, ROOT)[0]))

    def test_blocked_rows_are_marked_as_integration_blockades(self):
        data = rows()
        blocked = [r for r in data if r['coverage'] == 'BLOCKED']
        self.assertTrue(blocked)
        self.assertTrue(all(r['integration'] == 'BLOCKED' and r['candidate'] == 'no' for r in blocked))
        by_id(data, blocked[0]['gap_id'])['integration'] = 'READY'
        self.assertTrue(any('coverage BLOCKED needs integration BLOCKED' in e for e in gm.check(data, ROOT)[0]))


if __name__ == '__main__':
    unittest.main()
