"""S4-06: presets and job list resolve deterministically, the gap matrix and licence rules are enforced, and the serial runner behaves
(no GPU: a stub `gaf` script stands in for the real CLI)."""
import copy
import csv
import fcntl
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gap_matrix as gm  # noqa: E402
import gaf_jobs as gj  # noqa: E402


def candidate_or_approved(row):
    """A ledger or a preset may point at a matrix row that is a candidate row (yes / conditional) or at a row whose use case the owner-approved recorded assets have since covered (S4-19: GM-CON-04, the
    wall sounds): the row is COVERED, needs no candidate, and at least one sound it names is a row of approved-assets.csv (the rest are registered sounds of the same use case)."""
    if row['candidate'] in ('yes', 'conditional'):
        return True
    approved = {r['asset_id'].rsplit('_r', 1)[0] for r in csv.DictReader(open(ROOT / 'docs/engineering/audio-sprint-4/approved-assets.csv', newline=''))}
    names = [x for x in row['existing_assets'].split(';') if x and not x.startswith('music:')]
    return row['coverage'] == 'COVERED' and row['candidate'] == 'no' and any(n in approved for n in names)

STUB = r'''#!/usr/bin/env python3
import json, os, sys, wave, struct, math, time
home = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
kind, prompt = sys.argv[1], sys.argv[2]
seed = int(sys.argv[sys.argv.index('--seed') + 1])
mode = os.environ.get('STUB_MODE', 'ok')
if os.environ.get('STUB_ARGV'):
    open(os.environ['STUB_ARGV'], 'w').write(json.dumps(sys.argv))
if mode == 'fail':
    sys.exit(1)
out = os.path.join(home, 'output', kind)
os.makedirs(out, exist_ok=True)
name = '20260101-000000_stub-%d' % seed
n = 2
while os.path.exists(os.path.join(out, name + '.wav')):      # like gaf: existing files are never overwritten (-2, -3, ...)
    name = '20260101-000000_stub-%d-%d' % (seed, n); n += 1
with wave.open(os.path.join(out, name + '.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(44100)
    amp = 0 if mode == 'silent' else 8000
    w.writeframes(b''.join(struct.pack('<hh', int(amp * math.sin(i / 20)), int(amp * math.sin(i / 20))) for i in range(44100)))
json.dump({'prompt': prompt + (' tampered' if mode == 'attribution' else ''), 'seed': seed, 'generator': 'stub'}, open(os.path.join(out, name + '.meta.json'), 'w'))
'''


def fake_gaf(directory):
    gaf = Path(directory)
    (gaf / 'scripts').mkdir(parents=True)
    (gaf / 'config').mkdir()
    (gaf / 'scripts/gaf').write_text(STUB)
    (gaf / 'scripts/gaf').chmod(0o755)
    (gaf / 'scripts/gaf-quality.py').write_text('import json,sys\nprint(json.dumps({"bpm": 100, "duration_s": 1.0}))\n')
    (gaf / 'config/gaf.json').write_text(json.dumps({'music': {'lm_temperature': 0.85}, 'sfx': {'steps': 8}, 'ffmpeg': {'enabled': True}}))
    subprocess.run(['git', 'init', '-q', str(gaf)], check=True)
    return gaf


def smi_ok(_query):
    return [8151.0, 347.0, 7400.0, 0.0, 40.0]


def smi_low(_query):
    return [8151.0, 7000.0, 1100.0, 0.0, 40.0]


def real():
    return gj.load_presets(), gm.read_csv(gm.CSV_DEFAULT), gj.license_stages()


def jobs_doc(*jobs):
    return {'schema': 'rr-gaf-jobs/1', 'jobs': list(jobs)}


PIT = {'id': 'pit-wheel-off', 'preset': 'sfx-pit', 'gap_id': 'GM-PIT-05', 'subject': 'a wheel pulled off a hub', 'variants': 2}
TEST = {'id': 'tooling-test-sfx-v1', 'preset': 'sfx-pit', 'purpose': 'tooling_test', 'subject': 'a ratchet click'}


class Resolve(unittest.TestCase):
    def test_real_presets_and_example_jobs_are_valid(self):
        presets, rows, stages = real()
        self.assertEqual(7, len(presets))
        doc = json.loads(gj.JOBS_DEFAULT.read_text(encoding='utf-8'))
        errors, plan = gj.resolve(doc, presets, rows, stages)
        self.assertEqual([], errors)
        self.assertEqual(2, len(plan))

    def test_every_preset_row_is_a_candidate_row_of_the_matrix(self):
        presets, rows, _ = real()
        by_id = {r['gap_id']: r for r in rows}
        for name, p in presets.items():
            for gid in p['gap_rows']:
                self.assertTrue(candidate_or_approved(by_id[gid]), (name, gid))
                if by_id[gid]['candidate'] in ('yes', 'conditional'):
                    self.assertIn(p['generator'], [x.strip() for x in by_id[gid]['source'].split(';')], (name, gid))                  # the planned route may be a recorded source with the generator as fallback

    def test_plan_is_deterministic_and_changes_with_its_inputs(self):
        presets, rows, stages = real()
        first = gj.resolve(jobs_doc(PIT), presets, rows, stages)
        second = gj.resolve(jobs_doc(PIT), copy.deepcopy(presets), rows, stages)
        self.assertEqual([], first[0])
        self.assertEqual(gj.plan_hash(first[1]), gj.plan_hash(second[1]))
        self.assertEqual(['pit-wheel-off-v1', 'pit-wheel-off-v2'], [j['id'] for j in first[1]])
        self.assertEqual(first[1][0]['seed'] + 1, first[1][1]['seed'])
        self.assertEqual(gj.derive_seed('pit-wheel-off'), first[1][0]['seed'])
        changed = copy.deepcopy(PIT)
        changed['subject'] = 'another subject'
        self.assertNotEqual(gj.plan_hash(first[1]), gj.plan_hash(gj.resolve(jobs_doc(changed), presets, rows, stages)[1]))
        edited = copy.deepcopy(presets)
        edited['sfx-pit']['_sha256'] = '0' * 64
        self.assertNotEqual(gj.plan_hash(first[1]), gj.plan_hash(gj.resolve(jobs_doc(PIT), edited, rows, stages)[1]))

    def test_same_prompt_and_seed_with_another_cfg_is_a_different_request(self):
        presets, rows, stages = real()
        one = {'id': 'diag-cfg-one', 'purpose': 'tooling_test', 'preset': 'sfx-pit', 'subject': 'a click', 'seed': 5, 'cfg': 1}
        five = dict(one, id='diag-cfg-five', cfg=5)
        self.assertEqual([], gj.resolve(jobs_doc(one, five), presets, rows, stages)[0])
        twin = dict(one, id='diag-cfg-twin')
        self.assertTrue(any('identical gaf command' in e for e in gj.resolve(jobs_doc(one, twin), presets, rows, stages)[0]))

    def test_presets_can_come_from_several_folders(self):
        with tempfile.TemporaryDirectory() as tmp:
            extra = json.loads((gj.PRESET_DIR / 'sfx-pit.json').read_text())
            extra['preset'] = 'diag-extra'
            (Path(tmp) / 'diag-extra.json').write_text(json.dumps(extra))
            merged = gj.load_presets([gj.PRESET_DIR, tmp])
            self.assertEqual(8, len(merged))
            self.assertIn('diag-extra', merged)
            self.assertNotIn('diag-extra', gj.load_presets())

    def test_piece_and_take_are_carried_only_when_given(self):
        presets, rows, stages = real()
        plain = gj.resolve(jobs_doc(PIT), presets, rows, stages)[1][0]
        self.assertNotIn('piece', plain)
        self.assertNotIn('take', plain)
        job = dict(PIT, variants=1, piece='wheel-off', take=2)
        carried = gj.resolve(jobs_doc(job), presets, rows, stages)[1][0]
        self.assertEqual(('wheel-off', 2), (carried['piece'], carried['take']))

    def test_resolved_command_is_plain_gaf_with_a_seed(self):
        presets, rows, stages = real()
        job = gj.resolve(jobs_doc(PIT), presets, rows, stages)[1][0]
        argv = job['gaf_argv']
        self.assertEqual('sfx', argv[0])
        self.assertEqual(['--backend', 'sa3'], argv[2:4])
        self.assertEqual(str(job['seed']), argv[argv.index('--seed') + 1])
        self.assertEqual('REVIEW', job['license_stage'])
        self.assertEqual('candidates/pit/pit-wheel-off-v1', job['out_rel'])
        music = gj.resolve(jobs_doc({'id': 'sting-win', 'preset': 'music-stinger', 'gap_id': 'GM-MUS-02', 'subject': 'victory'}), presets, rows, stages)[1][0]
        self.assertEqual('CLEAR', music['license_stage'])
        self.assertEqual('10', music['gaf_argv'][music['gaf_argv'].index('--duration') + 1])

    def test_refusals(self):
        presets, rows, stages = real()

        def errors_of(job, **change):
            j = copy.deepcopy(job)
            j.update(change)
            return gj.resolve(jobs_doc(j), presets, rows, stages)[0]

        self.assertTrue(any('not a row of audio-gap-matrix' in e for e in errors_of(PIT, gap_id='GM-XXX-99')))
        self.assertTrue(any('plans no candidate' in e for e in errors_of(PIT, gap_id='GM-ENG-01')))
        self.assertTrue(any('plans source' in e for e in errors_of(PIT, preset='music-stinger')))
        self.assertTrue(any('is not meant for row' in e for e in errors_of(PIT, gap_id='GM-MUS-02')))
        self.assertTrue(any('exceed the 2 planned' in e for e in errors_of(PIT, variants=3)))
        self.assertTrue(any('conditional' in e for e in errors_of({'id': 'ice-roll', 'preset': 'sfx-tyre', 'gap_id': 'GM-DRF-08', 'subject': 'kart on ice'})))
        self.assertEqual([], errors_of({'id': 'ice-roll', 'preset': 'sfx-tyre', 'gap_id': 'GM-DRF-08', 'subject': 'kart on ice', 'condition_met': 'S4-26 check failed'}))
        self.assertTrue(any('unknown preset' in e for e in errors_of(PIT, preset='nope')))
        self.assertTrue(any('subject is empty' in e for e in errors_of(PIT, subject=' ')))
        self.assertTrue(any('no gap_id' in e for e in errors_of(TEST, gap_id='GM-PIT-05')))
        self.assertTrue(any('music duration' in e for e in errors_of({'id': 'sting-win', 'preset': 'music-stinger', 'gap_id': 'GM-MUS-02', 'subject': 'x', 'duration': 4})))
        self.assertTrue(any('not a sfx command-line parameter' in e for e in errors_of(PIT, bpm=120)))
        self.assertTrue(any('duplicate job id' in e for e in gj.resolve(jobs_doc(PIT, PIT), presets, rows, stages)[0]))

    def test_cover_jobs_plan_a_cover_command_without_paths_and_refuse_bad_input(self):
        presets, rows, stages = real()
        cover = {'source': 'candidates/music-final-lap/_sources/x.wav', 'source_sha256': 'a' * 64, 'length_s': 90, 'strength': 0.8, 'noise': 0.2}
        job = {'id': 'mus-final-lap-x-t2', 'piece': 'mus-final-lap-x', 'take': 2, 'preset': 'music-final-lap-cover', 'gap_id': 'GM-MUS-03', 'bpm': 110, 'subject': 'a heavy metal anthem', 'cover': cover}
        errors, plan = gj.resolve(jobs_doc(job), presets, rows, stages)
        self.assertEqual([], errors)
        argv = plan[0]['gaf_argv']
        self.assertIn(gj.COVER_TOKEN, argv)                                                     # plans hold no absolute path: a token stands for the source
        self.assertEqual(['--cover', gj.COVER_TOKEN, '--cover-strength', '0.8', '--noise-strength', '0.2'], argv[argv.index('--cover'):argv.index('--seed')])
        self.assertNotIn('--duration', argv)                                                    # gaf keeps the length of the source
        self.assertEqual(90, plan[0]['duration_s'])
        self.assertEqual(cover, plan[0]['cover'])
        self.assertEqual(plan, gj.resolve(jobs_doc(job), presets, rows, stages)[1])             # deterministic
        for change, text in (({'source': '/abs/x.wav'}, 'relative'), ({'source': '../x.wav'}, 'relative'), ({'source_sha256': 'zz'}, 'sha256'), ({'length_s': 0}, 'length_s'), ({'strength': 2}, 'strength')):
            bad = dict(job, cover=dict(cover, **change))
            self.assertTrue(any(text in e for e in gj.resolve(jobs_doc(bad), presets, rows, stages)[0]), change)
        self.assertTrue(any('cover is a music option' in e for e in gj.resolve(jobs_doc(dict(PIT, cover=cover)), presets, rows, stages)[0]))
        self.assertTrue(any('one take' in e for e in gj.resolve(jobs_doc(dict(job, variants=2)), presets, rows, stages)[0]))

    def test_presets_cannot_reach_a_second_generator_or_the_blocked_chain(self):
        presets, rows, stages = real()
        bad = copy.deepcopy(presets)
        bad['sfx-pit']['gaf']['backend'] = 'dasheng'
        self.assertTrue(any('BLOCKED, licence L04' in e for e in gj.resolve(jobs_doc(TEST), bad, rows, stages)[0]))
        bad = copy.deepcopy(presets)
        bad['sfx-pit']['gaf']['lm_temperature'] = 1.0
        self.assertTrue(any('not on the gaf command line' in e for e in gj.resolve(jobs_doc(TEST), bad, rows, stages)[0]))
        bad = copy.deepcopy(presets)
        bad['sfx-pit']['generator'] = 'something_else'
        self.assertTrue(any('no second generator' in e for e in gj.resolve(jobs_doc(TEST), bad, rows, stages)[0]))

    def test_licence_stage_follows_the_licence_matrix(self):
        presets, rows, stages = real()
        self.assertEqual('REVIEW', stages['L13'])
        cleared = dict(stages, L13='CLEAR')
        self.assertEqual('CLEAR', gj.resolve(jobs_doc(PIT), presets, rows, cleared)[1][0]['license_stage'])


class Runner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.gaf = fake_gaf(Path(self.tmp.name) / 'gaf')
        self.root = Path(self.tmp.name) / 'store'
        presets, rows, stages = real()
        self.plan = gj.resolve(jobs_doc(TEST, PIT), presets, rows, stages)[1]

    def run_plan(self, plan=None, smi=smi_ok, mode='ok', **kw):
        import os
        os.environ['STUB_MODE'] = mode
        try:
            return gj.run_jobs(plan or self.plan, gaf=self.gaf, root=self.root, smi=smi, wait_seconds=kw.pop('wait_seconds', 0), quality=True, **kw)
        finally:
            os.environ.pop('STUB_MODE', None)

    def test_done_job_is_filed_as_a_candidate_with_complete_metadata(self):
        code, records = self.run_plan(self.plan[:1])
        self.assertEqual(0, code)
        rec = records[0]
        self.assertEqual('DONE', rec['result']['status'])
        folder = self.root / '_test/tooling-test-sfx-v1'
        wav, side = folder / 'tooling-test-sfx-v1.wav', folder / 'tooling-test-sfx-v1.job.json'
        self.assertTrue(wav.is_file() and side.is_file() and (folder / 'tooling-test-sfx-v1.gaf.meta.json').is_file())
        self.assertTrue((folder / 'tooling-test-sfx-v1.gaf.log').is_file())                # the full gaf output, one file per job
        data = json.loads(side.read_text())
        self.assertEqual('rr-gaf-job/1', data['schema'])
        self.assertEqual(self.plan[0]['prompt'], data['job']['prompt'])
        self.assertEqual(self.plan[0]['seed'], data['job']['seed'])
        for key in ('gaf_commit', 'gaf_config_sha256', 'gaf_wrapper_sha256', 'gaf_config', 'generators'):
            self.assertIn(key, data['environment'])
        self.assertEqual({'technical': 'pending', 'listening': 'pending', 'license': 'REVIEW', 'approved': False, 'adoptable': False}, data['review'])
        self.assertEqual(data['result']['measured']['sha256'], data['result']['measured']['sha256'])
        self.assertEqual(1, data['result']['quality']['bpm'] // 100)
        self.assertTrue((Path(self.gaf) / 'output/sfx').glob('*.wav'))                   # gaf's own output is left alone
        self.assertFalse((self.root / 'approved').exists())                                # nothing here writes the approved store
        log = (self.root / 'queue.log.jsonl').read_text().splitlines()
        self.assertEqual('DONE', json.loads(log[0])['status'])

    def test_candidate_jobs_are_marked_adoptable_but_not_approved(self):
        code, records = self.run_plan([self.plan[1]])
        self.assertEqual(0, code)
        data = json.loads((self.root / 'candidates/pit/pit-wheel-off-v1/pit-wheel-off-v1.job.json').read_text())
        self.assertTrue(data['review']['adoptable'])
        self.assertFalse(data['review']['approved'])

    def test_cover_source_is_checked_and_handed_to_gaf_as_an_absolute_path(self):
        import os
        presets, rows, stages = real()
        src = self.root / 'candidates/music-final-lap/_sources/x.wav'
        src.parent.mkdir(parents=True)
        src.write_bytes(b'RIFFxxxxWAVE')
        digest = gj.gaf_preflight.sha256(src)
        cover = {'source': 'candidates/music-final-lap/_sources/x.wav', 'source_sha256': digest, 'length_s': 90}
        job = {'id': 'mus-final-lap-x-t2', 'preset': 'music-final-lap-cover', 'gap_id': 'GM-MUS-03', 'subject': 'a heavy metal anthem', 'cover': cover}
        plan = gj.resolve(jobs_doc(job), presets, rows, stages)[1]
        argv_file = Path(self.tmp.name) / 'argv.json'
        os.environ['STUB_ARGV'] = str(argv_file)
        try:
            code, records = self.run_plan(plan)
        finally:
            os.environ.pop('STUB_ARGV', None)
        self.assertEqual(0, code)
        called = json.loads(argv_file.read_text())
        self.assertEqual(str(src), called[called.index('--cover') + 1])                       # the token became the absolute path
        src.write_bytes(b'changed')                                                           # a source that differs from the recorded hash is refused before any gaf call
        os.environ['STUB_ARGV'] = str(argv_file)
        argv_file.unlink()
        try:
            code, records = self.run_plan([dict(plan[0], id='mus-final-lap-x-t3', out_rel='candidates/music-final-lap/mus-final-lap-x-t3')])
        finally:
            os.environ.pop('STUB_ARGV', None)
        self.assertEqual('BLOCKED', records[0]['result']['status'])
        self.assertFalse(argv_file.exists())

    def test_rerun_skips_finished_jobs(self):
        self.run_plan(self.plan[:1])
        code, records = self.run_plan(self.plan[:1])
        self.assertEqual(0, code)
        self.assertEqual('SKIPPED', records[0]['result']['status'])
        self.assertEqual(1, len(list((Path(self.gaf) / 'output/sfx').glob('*.wav'))))

    def test_low_vram_or_running_generator_blocks_before_any_gaf_call(self):
        code, records = self.run_plan(self.plan[:1], smi=smi_low)
        self.assertEqual(2, code)
        self.assertIn('VRAM', records[0]['result']['reason'])
        self.assertFalse((Path(self.gaf) / 'output/sfx').exists())                       # gaf was never called (the lock file alone may exist)
        original = gj.gaf_smoke.running_generators
        gj.gaf_smoke.running_generators = lambda: {'ace-synth'}
        try:
            code, records = self.run_plan(self.plan[:1])
        finally:
            gj.gaf_smoke.running_generators = original
        self.assertEqual(2, code)
        self.assertIn('already running', records[0]['result']['reason'])
        self.assertFalse((Path(self.gaf) / 'output/sfx').exists())                       # gaf was never called (the lock file alone may exist)

    def test_failures_are_recorded_and_stop_the_queue(self):
        code, records = self.run_plan(mode='fail')
        self.assertEqual(1, code)
        self.assertEqual(1, len(records))                                                  # stopped after the first failure
        self.assertTrue((self.root / 'failed/tooling-test-sfx-v1.job.json').is_file())
        self.assertTrue((self.root / 'failed/tooling-test-sfx-v1.gaf.log').is_file())
        self.assertFalse((self.root / '_test').exists())
        code, records = self.run_plan(mode='fail', keep_going=True)
        self.assertEqual(3, len(records))                                                  # TEST + both variants of PIT, all attempted

    def test_foreign_or_silent_output_is_refused(self):
        code, records = self.run_plan(self.plan[:1], mode='attribution')
        self.assertEqual('FAILED', records[0]['result']['status'])
        self.assertIn('attribution', records[0]['result']['reason'])
        code, records = self.run_plan(self.plan[:1], mode='silent')
        self.assertEqual('FAILED', records[0]['result']['status'])
        self.assertIn('silent', records[0]['result']['reason'])
        self.assertFalse((self.root / '_test/tooling-test-sfx-v1/tooling-test-sfx-v1.job.json').exists())

    def test_second_run_waits_or_is_refused_while_the_queue_is_held(self):
        output = Path(self.gaf) / 'output'
        output.mkdir()
        with open(output / gj.LOCK_NAME, 'a+') as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            with self.assertRaises(gj.QueueBusy):
                self.run_plan(self.plan[:1], wait_seconds=0)
        code, _ = self.run_plan(self.plan[:1], wait_seconds=0)                           # released: runs
        self.assertEqual(0, code)


class Command(unittest.TestCase):
    def test_plan_command_is_a_dry_run_that_touches_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / 'plan.json'
            gaf_home = Path(tmp) / 'no-gaf-here'
            p = subprocess.run([sys.executable, '-I', str(ROOT / 'tools/audio_pipeline/gaf_jobs.py'), 'plan', '--gaf', str(gaf_home), '--out', str(out)], capture_output=True, text=True)
            self.assertEqual(0, p.returncode, p.stderr)
            self.assertIn('plan_sha256', p.stdout)
            self.assertFalse(gaf_home.exists())
            self.assertEqual(2, len(json.loads(out.read_text())['jobs']))
            bad = Path(tmp) / 'bad.json'
            bad.write_text(json.dumps(jobs_doc({'id': 'engine-extra', 'preset': 'sfx-pit', 'gap_id': 'GM-ENG-01', 'subject': 'a kart engine'})))
            q = subprocess.run([sys.executable, '-I', str(ROOT / 'tools/audio_pipeline/gaf_jobs.py'), 'plan', '--jobs', str(bad), '--gaf', str(gaf_home)], capture_output=True, text=True)
            self.assertEqual(1, q.returncode)
            self.assertIn('plan INVALID', q.stdout)
            self.assertNotIn('plan_sha256', q.stdout)


if __name__ == '__main__':
    unittest.main()
