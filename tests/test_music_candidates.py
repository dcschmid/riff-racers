"""S4-08: the music candidate ledger refuses what must not happen, tempo and key are compared as measured, and the committed ledger is consistent."""
import csv
import json
import sys
import tempfile
import unittest
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gap_matrix as gm  # noqa: E402
import music_candidates as mc  # noqa: E402
import music_measure as mm  # noqa: E402
import sfx_candidates as sc  # noqa: E402

SR = 48000


def write_wav(path, seconds=1.0):
    t = np.arange(int(SR * seconds)) / SR
    pcm = (0.3 * np.sin(2 * np.pi * 220 * t) * 32767).astype('<i2')
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def row(**change):
    r = {'candidate_id': 'mus-final-lap-x-t1', 'piece': 'mus-final-lap-x', 'take': '1', 'gap_id': 'GM-MUS-03', 'game_state': 'final lap of x', 'track_ref': 'x', 'base_cue': 'x_main',
         'sha256': '', 'file': 'candidates/music-final-lap/mus-final-lap-x-t1/mus-final-lap-x-t1.wav', 'decision': 'candidate', 'decision_reason': '', 'listening': 'pending',
         'approved': 'false', 'queue_status': 'DONE'}
    r.update(change)
    return r


class Compare(unittest.TestCase):
    def base(self, bpm=110.0, tonic=11, mode='minor'):
        return {'x': {'measured': {'bpm': bpm, 'key': 'B minor', 'tonic': tonic, 'mode': mode, 'tuning_cents': 2.0}}}

    def cand(self, bpm, tonic, mode, alts=()):
        return {'bpm': bpm, 'alternatives': [{'bpm': a, 'rel_score': 0.9} for a in alts], 'key': 'k', 'tonic': tonic, 'mode': mode, 'top3': [], 'tuning_cents': 3.0}

    def test_tempo_is_compared_through_half_and_double_time_and_flagged_otherwise(self):
        job = {'base_cue': 'x_main'}
        cmp_, flags = mc.compare(job, self.cand(220.0, 11, 'minor'), self.base())
        self.assertTrue(cmp_['tempo_compatible'])
        self.assertEqual([], flags)
        cmp_, flags = mc.compare(job, self.cand(150.0, 11, 'minor', alts=(75.0,)), self.base())
        self.assertFalse(cmp_['tempo_compatible'])
        self.assertTrue(any('off the base' in f for f in flags))

    def test_the_best_reported_pulse_may_carry_the_match(self):
        job = {'base_cue': 'x_main'}
        cmp_, _ = mc.compare(job, self.cand(147.0, 11, 'minor', alts=(110.5,)), self.base())
        self.assertTrue(cmp_['tempo_compatible'])
        self.assertIn('pulse 110.5', cmp_['tempo_via'])

    def test_key_relations_decide_compatibility(self):
        job = {'base_cue': 'x_main'}
        for tonic, mode, ok in ((11, 'minor', True), (11, 'major', True), (2, 'major', True), (6, 'minor', True), (1, 'minor', False)):      # same, parallel, relative, close (a fifth away), other
            cmp_, flags = mc.compare(job, self.cand(110.0, tonic, mode), self.base())
            self.assertEqual(ok, cmp_['key_compatible'], (tonic, mode, cmp_['key_relation']))
            self.assertEqual(ok, not any('not related' in f for f in flags))

    def test_a_sting_needs_only_the_key_and_a_tuning_drift_is_flagged(self):
        sting = {'base_cue': 'x_main', 'playback': 'one_shot'}
        cmp_, flags = mc.compare(sting, self.cand(150.0, 11, 'minor'), self.base())
        self.assertFalse(cmp_['tempo_compatible'])                                                # recorded ...
        self.assertFalse(any('off the base' in f for f in flags))                                  # ... but not a reason to flag: a sting starts at an arbitrary phase of the results loop
        off = self.cand(110.0, 11, 'minor')
        off['tuning_cents'] = 25.0
        self.assertTrue(any('tuning +23 cents' in f for f in mc.compare(sting, off, self.base())[1]))

    def test_a_bar_aligned_sting_excerpt(self):
        self.assertEqual(2.4, mc.proposed_excerpt(100.0))                 # one bar of four beats at 100 BPM is 2.4 s: the shortest whole bar inside the 2.4 to 4.8 s window
        self.assertEqual(4.0, mc.proposed_excerpt(120.0))                 # a bar is 2.0 s, two bars reach the window
        for bpm in (60.0, 95.0, 120.0, 158.0, 200.0):
            self.assertLessEqual(mc.proposed_excerpt(bpm), 6.5, bpm)


class Verify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.matrix = gm.read_csv(gm.CSV_DEFAULT)
        folder = self.root / 'candidates/music-final-lap/mus-final-lap-x-t1'
        folder.mkdir(parents=True)
        self.wav = folder / 'mus-final-lap-x-t1.wav'
        write_wav(self.wav)
        self.digest = mc.gaf_jobs.gaf_smoke.measure_wav(self.wav)['sha256']

    def errors(self, rows, hashes=None):
        plan = [{'id': r['candidate_id']} for r in rows]
        return mc.verify(rows, plan, self.root, self.matrix, runtime_hashes=hashes if hashes is not None else {})

    def good(self, **change):
        return row(sha256=self.digest, **change)

    def test_a_good_row_passes_and_refusals_hold(self):
        self.assertEqual([], self.errors([self.good()]))
        self.assertTrue(any('sha256 differs' in e for e in self.errors([row(sha256='0' * 64)])))
        self.assertTrue(any('only the quality gate S4-09 may approve' in e for e in self.errors([self.good(approved='true')])))
        self.assertTrue(any('may pass a listening' in e for e in self.errors([self.good(listening='passed')])))
        self.assertTrue(any('game state and its track reference' in e for e in self.errors([self.good(game_state='')])))
        self.assertTrue(any('game state and its track reference' in e for e in self.errors([self.good(track_ref='')])))
        self.assertTrue(any('needs its reason' in e for e in self.errors([self.good(decision='rejected')])))
        self.assertTrue(any('needs its reason' in e for e in self.errors([self.good(decision='reserve')])))
        self.assertEqual([], self.errors([self.good(decision='reserve', decision_reason='compatible, not chosen')]))
        self.assertTrue(any('decision must be' in e for e in self.errors([self.good(decision='maybe')])))
        self.assertTrue(any('plans no candidate' in e for e in self.errors([self.good(gap_id='GM-MUS-04')])))
        self.assertTrue(any('Defold project tree' in e for e in self.errors([self.good()], hashes={'assets/audio/processed/music/gaf/leak.ogg': self.digest})))

    def test_budget_and_takes(self):
        takes = [self.good(candidate_id='mus-final-lap-x-t%d' % i, take=str(i), decision='rejected', decision_reason='test') for i in range(1, 5)]
        self.assertTrue(any('exceed the limit of 3' in e for e in self.errors(takes)))
        pieces = [self.good(candidate_id='mus-final-lap-p%d-t1' % i, piece='mus-final-lap-p%d' % i) for i in range(6)]
        self.assertTrue(any('exceed the 5 planned' in e for e in self.errors(pieces)))
        twice = [self.good(), self.good(candidate_id='mus-final-lap-x-t2', take='2')]
        self.assertTrue(any('more than one take is kept' in e for e in self.errors(twice)))


class CommittedLedger(unittest.TestCase):
    def rows(self):
        with open(mc.MANIFEST, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def test_schema_and_states(self):
        rows = self.rows()
        self.assertEqual(mc.COLUMNS, list(rows[0].keys()))
        for r in rows:
            self.assertEqual('false', r['approved'], r['candidate_id'])
            self.assertIn(r['listening'], ('pending', 'failed'), r['candidate_id'])
            self.assertTrue(r['game_state'].strip() and r['track_ref'].strip() and r['base_cue'].strip(), r['candidate_id'])
            self.assertEqual('CLEAR', r['license_stage'])
            self.assertEqual(64, len(r['sha256']))
            self.assertNotIn('/home/', ' '.join(r.values()))
            self.assertTrue(r['file'].startswith('candidates/'))
            self.assertTrue(r['vocals'].startswith('NOT MEASURED'), r['candidate_id'])

    def test_measurements_are_stored_for_every_row_and_decisions_have_reasons(self):
        measures = json.loads(mc.MEASURES.read_text(encoding='utf-8'))
        decisions = json.loads(mc.DECISIONS_DEFAULT.read_text(encoding='utf-8'))['decisions']
        for r in self.rows():
            self.assertIn(r['candidate_id'], measures)
            if r['decision'] == 'rejected':
                self.assertTrue(decisions[r['candidate_id']]['reason'].strip(), r['candidate_id'])

    def test_every_planned_piece_is_there_and_no_candidate_is_in_the_runtime_tree(self):
        pieces = {r['piece'] for r in self.rows()}
        self.assertEqual({'mus-final-lap-%s' % t for t in ('iron-chorus', 'razorline-riot', 'cathedral-of-ash', 'machine-reign', 'frostfire-run')} | {'mus-sting-victory', 'mus-sting-new-record', 'mus-sting-reward-unlock'}, pieces)
        hashes = {r['sha256'] for r in self.rows()}
        self.assertEqual([], [rel for rel, d in sc.runtime_audio_hashes().items() if d in hashes])
        audio = [p for p in (ROOT / 'docs/engineering/audio-sprint-4').rglob('*') if p.suffix.lower() in sc.AUDIO_EXT]
        self.assertEqual([], audio)

    def test_base_measurements_name_the_songs_the_candidates_were_compared_with(self):
        base = mc.load_base()
        self.assertEqual({'iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run', 'global_results', 'global_main_menu'}, set(base))
        for name, e in base.items():
            if name.startswith('global_'):
                self.assertEqual(mc.gaf_jobs.gaf_preflight.sha256(ROOT / e['file']), e['sha256'], name)
            else:                                                       # SOUND-01 (2026-12-23) replaced the five race songs: these rows are the songs the S4-08 pieces were compared with
                self.assertNotEqual(mc.gaf_jobs.gaf_preflight.sha256(ROOT / e['file']), e['sha256'], name)
            self.assertTrue(e['measured']['alternatives'])


if __name__ == '__main__':
    unittest.main()
