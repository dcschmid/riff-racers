"""Sprint 5 S5-03: tools/validation/telemetry_export.py turns the lines the game already prints (RIFF_BUILD, CAPINFO/CAPGRID/CAP/CAPEV, RIFF_TELEMETRY) into a
self-describing export. No engine is started; the log below is a hand-made fixture in the real line format (the real-run evidence is
docs/engineering/gameplay-sprint-5/07-telemetry.md)."""
import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/validation'))
import telemetry_export as te  # noqa: E402

ROW = lambda i, pos, lap, dist, speed, air, pit, cond: [i, pos, lap, dist, 0.5, speed, air, 0, 0, 0, 1.0, 2.0, 0.3, 0, pit, 0, cond, 'dry', 1.0, 0.0, 0.5]  # noqa: E731
OLD_ROW = lambda *a: ROW(*a)[:18]  # noqa: E731      # a log of a build before S5-05: no pedal columns
MID_ROW = lambda *a: ROW(*a)[:20]  # noqa: E731      # a log of a build of S5-05: pedals, no steering


def log(seed=True, wall=1.0, old=False, mid=False):
    row = OLD_ROW if old else MID_ROW if mid else ROW
    info = {'track': 'iron_chorus', 'difficulty': 'headliner', 'laps': 3, 'length': 1948.6, 'drivers': 2, 'w': wall}
    if seed:
        info['seed'] = 731
    lines = ['INFO:ENGINE: Defold Engine 1.14.1 (ee283d4)',
             'DEBUG:SCRIPT: RIFF_BUILD version=0.1.0-alpha.1 channel=dev platform=Linux architecture=x86_64 build=0.1.0-dev-abc dirty=false rc=- commit=0123456789ab',
             'DEBUG:SCRIPT: CAPINFO ' + json.dumps(info),
             'DEBUG:SCRIPT: CAPGRID ' + json.dumps([[1, 'mika_blaze', 'hard_rock_kart', 1, 'ai'], [2, 'daniel_stormforge', 'synthwave_kart', 2, 'ai']]),
             'DEBUG:SCRIPT: CAP ' + json.dumps({'t': 0.1, 'w': wall + 0.1, 'ph': 'racing', 'width': 1280, 'height': 720, 'frame': 5, 'k': [row(1, 1, 0, 3.0, 8.0, 0, 'RACING', 1), row(2, 2, 0, 1.0, 7.0, 0, 'RACING', 1)], 'a': []}),
             'DEBUG:SCRIPT: CAP ' + json.dumps({'t': 0.22, 'w': wall + 0.2, 'ph': 'racing', 'width': 1280, 'height': 720, 'frame': 12, 'k': [row(1, 1, 0, 5.0, 9.0, 1, 'PIT_ENTRY', 0.9), row(2, 2, 0, 3.0, 7.5, 0, 'RACING', 1)], 'a': []}),
             'DEBUG:SCRIPT: CAPEV ' + json.dumps({'e': 'jump', 't': 0.2, 'w': wall + 0.15, 'driver_id': 1, 'ramp_id': 'speaker_normal'}),
             'DEBUG:SCRIPT: RIFF_TELEMETRY id=1 driver=mika_blaze position=1 laps=3 time=240.500 contacts=0 profile=mika_blaze']
    return '\n'.join(lines) + '\n'


def args(out, **extra):
    base = dict(test_id='T-1', seed=None, input='AI bot', weather='dry', active_drivers=None, out=str(out))
    base.update(extra)
    return type('A', (), base)


class TelemetryExport(unittest.TestCase):
    def export(self, text, **extra):
        directory = tempfile.mkdtemp()
        path = Path(directory) / 'engine.log'
        path.write_text(text)
        return te.export(path, args(Path(directory) / 'out', **extra)), Path(directory) / 'out'

    def test_complete_run_has_every_required_field(self):
        manifest, _ = self.export(log())
        self.assertEqual(manifest['missing_required'], [])
        c, b = manifest['conditions'], manifest['build']
        self.assertEqual((c['track'], c['difficulty'], c['laps'], c['seed'], c['seed_source'], c['active_drivers'], c['resolution']),
                         ('iron_chorus', 'headliner', 3, 731, 'MEASURED (CAPINFO)', 2, '1280x720'))
        self.assertEqual((b['commit'], b['engine_version'], b['platform']), ('0123456789ab', '1.14.1', 'Linux'))
        self.assertEqual(manifest['grid'][0]['driver'], 'mika_blaze')
        self.assertEqual(manifest['ai_telemetry'][0]['time'], 240.5)

    def test_columns_have_units_and_csv_matches(self):
        manifest, out = self.export(log())
        names = [c['name'] for c in manifest['columns']]
        self.assertEqual(len(names), 21)
        self.assertTrue(all(c['unit'] for c in manifest['columns']))
        rows = list(csv.reader((out / 'T-1_samples.csv').open()))
        self.assertEqual(len(rows), 1 + 2 * 2)                      # header + two samples of two karts
        self.assertEqual(len(rows[0]), 2 + 21)
        self.assertIn('speed_m_s [m/s]', rows[0])

    def test_pit_transition_is_derived_from_the_samples(self):
        manifest, _ = self.export(log())
        self.assertEqual([(t['driver_id'], t['from'], t['to']) for t in manifest['pit_transitions']], [(1, 'RACING', 'PIT_ENTRY')])
        self.assertIn('derived', manifest['pit_transitions'][0]['source'])

    def test_missing_seed_is_reported_not_invented(self):
        manifest, _ = self.export(log(seed=False))
        self.assertEqual(manifest['missing_required'], ['seed'])
        self.assertEqual(manifest['conditions']['seed_source'], 'NOT MEASURED')
        declared, _ = self.export(log(seed=False), seed=42)
        self.assertEqual((declared['missing_required'], declared['conditions']['seed_source']), ([], 'DECLARED (runner)'))

    def test_fields_without_a_source_are_not_measured(self):
        manifest, _ = self.export(log())
        status = {k: v['status'] for k, v in manifest['field_status'].items()}
        self.assertEqual(status['steering_value'], 'MEASURED')
        self.assertEqual((status['speed'], status['weather'], status['pit_events']), ('MEASURED', 'DECLARED', 'DERIVED'))

    def test_pedal_columns_are_exported_and_an_older_log_says_not_measured(self):
        manifest, out = self.export(log())
        self.assertEqual(manifest['field_status']['throttle_brake']['status'], 'MEASURED')
        rows = list(csv.reader((out / 'T-1_samples.csv').open()))
        self.assertIn('throttle [0..1]', rows[0]); self.assertEqual(rows[1][-3:-1], ['1.0', '0.0'])
        old, old_out = self.export(log(old=True))
        self.assertEqual(old['field_status']['throttle_brake']['status'], 'NOT MEASURED')
        old_rows = list(csv.reader((old_out / 'T-1_samples.csv').open()))
        self.assertEqual((len(old_rows[1]), old_rows[1][-3:]), (2 + 21, ['', '', '']))
        self.assertEqual(old['missing_required'], [])

    def test_steering_column_is_exported_and_older_logs_say_not_measured(self):
        manifest, out = self.export(log())
        self.assertEqual(manifest['field_status']['steering_value']['status'], 'MEASURED')
        rows = list(csv.reader((out / 'T-1_samples.csv').open()))
        self.assertIn('steer [-1..1 (+ = left)]', rows[0]); self.assertEqual(rows[1][-1], '0.5')
        for kind in ({'old': True}, {'mid': True}):
            older, older_out = self.export(log(**kind))
            self.assertEqual(older['field_status']['steering_value']['status'], 'NOT MEASURED')
            older_rows = list(csv.reader((older_out / 'T-1_samples.csv').open()))
            self.assertEqual((len(older_rows[1]), older_rows[1][-1]), (2 + 21, ''))
        mid, _ = self.export(log(mid=True))
        self.assertEqual(mid['field_status']['throttle_brake']['status'], 'MEASURED')

    def test_the_game_writes_the_pedal_and_steering_columns_last(self):
        source = (ROOT / 'game/main/devcap.lua').read_text()
        row = source[source.index('rows[i]={'):source.index('local ai=session.ai[i]')]
        self.assertTrue(row.rstrip().split('--')[0].rstrip().endswith('round(k.throttle or 0,2),round(k.brake or 0,2),round(k.visual_steer or 0,2)}'), 'devcap CAP rows end with throttle, brake and steer')
        self.assertEqual([c[0] for c in te.COLUMNS][-3:], ['throttle', 'brake', 'steer'])

    def test_two_runs_differing_only_in_the_wall_clock_compare_identical(self):
        _, out_a = self.export(log(wall=1.0))
        _, out_b = self.export(log(wall=900.0))
        self.assertEqual(te.main(['--compare', str(out_a / 'T-1.json'), str(out_b / 'T-1.json')]), 0)
        _, out_c = self.export(log().replace('8.0', '8.4'))        # one kart's speed in one sample differs
        self.assertEqual(te.main(['--compare', str(out_a / 'T-1.json'), str(out_c / 'T-1.json')]), 1)


if __name__ == '__main__':
    unittest.main()
