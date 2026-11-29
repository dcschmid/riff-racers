"""S4-07: the candidate screen finds the defects it exists for, the ledger checks refuse what must not happen, and the committed ledger is consistent."""
import csv
import math
import struct
import sys
import tempfile
import unittest
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import gap_matrix as gm  # noqa: E402
import sfx_candidates as sc  # noqa: E402


def candidate_or_approved(row):
    """A ledger or a preset may point at a matrix row that is a candidate row (yes / conditional) or at a row whose use case the owner-approved recorded assets have since covered (S4-19: GM-CON-04, the
    wall sounds): the row is COVERED, needs no candidate, and at least one sound it names is a row of approved-assets.csv (the rest are registered sounds of the same use case)."""
    if row['candidate'] in ('yes', 'conditional'):
        return True
    approved = {r['asset_id'].rsplit('_r', 1)[0] for r in csv.DictReader(open(ROOT / 'docs/engineering/audio-sprint-4/approved-assets.csv', newline=''))}
    names = [x for x in row['existing_assets'].split(';') if x and not x.startswith('music:')]
    return row['coverage'] == 'COVERED' and row['candidate'] == 'no' and any(n in approved for n in names)

RATE = 48000


def write_wav(path, samples, stereo=True, invert_right=False):
    with wave.open(str(path), 'wb') as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        frames = bytearray()
        for v in samples:
            left = max(-32767, min(32767, int(v * 32767)))
            right = -left if invert_right else left
            frames += struct.pack('<hh', left, right) if stereo else struct.pack('<h', left)
        w.writeframes(bytes(frames))


def impact(seconds=0.4, decay=0.06, attack=0.0, cut=False):
    """A clean percussive hit: noise-like burst with an exponential decay (a hard cut when `cut`)."""
    n = int(RATE * seconds)
    out = []
    seed = 12345
    for i in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        noise = (seed / 0x7FFFFFFF) * 2 - 1
        t = i / RATE
        env = math.exp(-t / decay) if not attack else min(1.0, t / attack) * math.exp(-max(0, t - attack) / decay)
        out.append(0.6 * noise * (1.0 if cut else env) if not cut else 0.6 * noise * (env if t < seconds * 0.6 else 1.0))
    return out


def swell(seconds=2.0, impulse_at=None):
    n = int(RATE * seconds)
    out, seed = [], 777
    for i in range(n):
        seed = (seed * 1103515245 + 12345) & 0x7FFFFFFF
        t = i / RATE
        env = 0.01 + 0.3 * math.sin(math.pi * t / seconds) ** 2
        v = env * ((seed / 0x7FFFFFFF) * 2 - 1)
        if impulse_at is not None and abs(t - impulse_at) < 0.004:
            v = 0.9
        out.append(v)
    return out


class Screen(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def check(self, samples, requested, playback='one_shot', swell_preset=False, max_length=None, **wav):
        path = Path(self.tmp.name) / 'x.wav'
        write_wav(path, samples, **wav)
        return sc.screen(path, requested, playback, swell=swell_preset, max_length_s=max_length)

    def test_clean_impact_passes(self):
        metrics, flags = self.check(impact(), 0.4, max_length=0.9)
        self.assertEqual([], flags, flags)
        self.assertGreater(metrics['onset_rise'], sc.ONSET_MIN)

    def test_defects_are_found(self):
        _, flags = self.check([0.0] * (RATE // 2), 0.5)
        self.assertTrue(any('almost silent' in f for f in flags))
        _, flags = self.check([max(-1.0, min(1.0, v * 4)) for v in impact()], 0.4)
        self.assertTrue(any('clipping' in f for f in flags))
        _, flags = self.check(impact(attack=0.25, decay=0.4, seconds=1.0), 1.0)
        self.assertTrue(any('no sharp onset' in f for f in flags))
        _, flags = self.check(impact(cut=True), 0.4)
        self.assertTrue(any('ends abruptly' in f for f in flags))
        _, flags = self.check(impact(), 0.4, invert_right=True)
        self.assertTrue(any('mono fold-down' in f for f in flags))
        _, flags = self.check(impact(), 0.9)
        self.assertTrue(any('duration' in f for f in flags))
        _, flags = self.check(impact(seconds=1.5, decay=0.5), 1.5, max_length=0.5)
        self.assertTrue(any('runtime budget' in f for f in flags))

    def test_swell_checks(self):
        _, flags = self.check(swell(), 2.0, swell_preset=True)
        self.assertEqual([], flags, flags)
        _, flags = self.check(swell(impulse_at=0.07), 2.0, swell_preset=True)
        self.assertTrue(any('impulse stands' in f for f in flags))
        late = [v * 0.1 for v in swell(seconds=2.0)]
        late[int(RATE * 1.85)] = 0.9
        _, flags = self.check(late, 2.0, swell_preset=True)
        self.assertTrue(any('last fifth' in f for f in flags))
        _, flags = self.check(swell(impulse_at=0.07), 2.0, swell_preset=False)
        self.assertFalse(any('impulse stands' in f for f in flags))                          # percussive pieces are impulses by nature

    def test_calibration_references_still_pass_the_percussive_screen(self):
        """The thresholds were set against the project's approved one-shots; they must not flag them."""
        for name in ('kart/collision/collision_medium_1', 'gameplay/pit_wrench', 'gameplay/pit_mount', 'kart/landing/landing_medium'):
            _, flags = sc.screen(ROOT / 'assets/audio/processed' / (name + '.wav'), 0.5, 'one_shot')
            self.assertFalse([f for f in flags if 'onset' in f or 'abruptly' in f or 'clipping' in f], (name, flags))


def ledger_row(**change):
    row = {'candidate_id': 'pit-wheel-off-t1', 'piece': 'pit-wheel-off', 'take': '1', 'gap_id': 'GM-PIT-05', 'sha256': '', 'file': 'candidates/pit/pit-wheel-off-t1/pit-wheel-off-t1.wav',
           'decision': 'candidate', 'decision_reason': '', 'listening': 'pending', 'approved': 'false', 'queue_status': 'DONE'}
    row.update(change)
    return row


class Verify(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.matrix = gm.read_csv(gm.CSV_DEFAULT)
        folder = self.root / 'candidates/pit/pit-wheel-off-t1'
        folder.mkdir(parents=True)
        self.wav = folder / 'pit-wheel-off-t1.wav'
        write_wav(self.wav, impact())
        self.digest = sc.gaf_preflight.sha256(self.wav)

    def errors(self, rows, hashes=None, root=None):
        plan = [{'id': r['candidate_id']} for r in rows]
        return sc.verify(rows, plan, root or self.root, self.matrix, runtime_hashes=hashes if hashes is not None else {})

    def good(self, **change):
        return ledger_row(sha256=self.digest, **change)

    def test_a_good_ledger_passes(self):
        self.assertEqual([], self.errors([self.good()]))

    def test_refusals(self):
        self.assertTrue(any('sha256 differs' in e for e in self.errors([ledger_row(sha256='0' * 64)])))
        self.assertTrue(any('file missing' in e for e in self.errors([self.good(file='candidates/pit/nope/nope.wav')])))
        self.assertTrue(any('only the quality gate' in e for e in self.errors([self.good(approved='true')])))
        self.assertTrue(any('only the quality gate' in e for e in self.errors([self.good(listening='passed')])))
        self.assertTrue(any('must reject the take' in e for e in self.errors([self.good(listening='failed')])))                          # a failed listening cannot stay a candidate
        self.assertTrue(any('must reject the take' in e for e in self.errors([self.good(listening='failed', decision='rejected', decision_reason='x', listening_note='')])))
        self.assertEqual([], self.errors([self.good(listening='failed', decision='rejected', decision_reason='robot filter', listening_note='owner heard it')]))
        self.assertTrue(any('needs its reason' in e for e in self.errors([self.good(decision='rejected')])))
        self.assertTrue(any('plans no candidate' in e for e in self.errors([self.good(gap_id='GM-ENG-01')])))
        self.assertTrue(any('queue status' in e for e in self.errors([self.good(queue_status='FAILED')])))
        self.assertTrue(any('no ledger row' in e for e in sc.verify([], [{'id': 'pit-wheel-off-t1'}], self.root, self.matrix, runtime_hashes={})))

    def test_budget_and_takes(self):
        extra = [self.good(candidate_id='pit-extra-%d' % i, piece='pit-extra-%d' % i, decision='candidate') for i in range(2)]
        too_many_pieces = [self.good()] + extra
        self.assertTrue(any('exceed the 2 planned' in e for e in self.errors(too_many_pieces)))
        takes = [self.good(candidate_id='pit-wheel-off-t%d' % i, take=str(i), decision='rejected', decision_reason='test') for i in range(1, 5)]
        self.assertTrue(any('exceed the limit of 3' in e for e in self.errors(takes)))
        twice = [self.good(), self.good(candidate_id='pit-wheel-off-t2', take='2')]
        self.assertTrue(any('more than one take is kept' in e for e in self.errors(twice)))

    def test_nothing_of_a_candidate_may_sit_in_the_game_tree(self):
        self.assertTrue(any('Defold project tree' in e for e in self.errors([self.good()], hashes={'assets/audio/processed/x/leaked.wav': self.digest})))
        self.assertEqual([], self.errors([self.good()], hashes={'assets/audio/processed/x/other.wav': '1' * 64}))
        inside = ROOT / 'build/not-a-real-store'
        self.assertTrue(any('inside the game repository' in e for e in sc.verify([], [], inside, self.matrix, runtime_hashes={})))


class CommittedLedger(unittest.TestCase):
    def rows(self):
        with open(sc.MANIFEST, newline='', encoding='utf-8') as f:
            return list(csv.DictReader(f))

    def test_schema_and_states(self):
        rows = self.rows()
        self.assertEqual(sc.COLUMNS, list(rows[0].keys()))
        matrix = {r['gap_id']: r for r in gm.read_csv(gm.CSV_DEFAULT)}
        for r in rows:
            self.assertEqual('false', r['approved'], r['candidate_id'])
            self.assertIn(r['listening'], ('pending', 'failed'), r['candidate_id'])                # never 'passed' before the quality gate S4-09
            if r['listening'] == 'failed':
                self.assertEqual('rejected', r['decision'], r['candidate_id'])
                self.assertTrue(r['listening_note'].startswith('owner'), r['candidate_id'])
            self.assertIn(r['decision'], ('candidate', 'rejected'))
            self.assertTrue(candidate_or_approved(matrix[r['gap_id']]), r['candidate_id'])
            self.assertEqual(64, len(r['sha256']))
            self.assertTrue(r['prompt'].strip() and r['seed'].isdigit() and r['visual_check'] != 'not done', r['candidate_id'])
            self.assertIn('REVIEW', r['license_stage'])                                         # Stable Audio 3 until the registration is recorded (A-10)
            self.assertNotIn('/home/', ' '.join(r.values()))
            self.assertTrue(r['file'].startswith('candidates/'))                                 # relative to the candidate store, never a path in the game tree

    def test_each_piece_keeps_at_most_one_take_and_every_planned_piece_is_there(self):
        rows = self.rows()
        kept = {}
        for r in rows:
            kept.setdefault(r['piece'], []).append(r['decision'])
        for piece, decisions in kept.items():
            self.assertLessEqual(decisions.count('candidate'), 1, piece)
        self.assertEqual({'pit-wheel-off', 'pit-wheel-laydown', 'pit-wheel-fit', 'con-stone-impact', 'con-ice-impact', 'crowd-start', 'crowd-last-lap', 'crowd-finish'}, set(kept))

    def test_no_committed_candidate_audio_and_no_candidate_in_the_runtime_tree(self):
        hashes = {r['sha256'] for r in self.rows()}
        leaked = [rel for rel, digest in sc.runtime_audio_hashes().items() if digest in hashes]
        self.assertEqual([], leaked)
        folder = ROOT / 'docs/engineering/audio-sprint-4'
        audio = [p for p in folder.rglob('*') if p.suffix.lower() in sc.AUDIO_EXT]
        self.assertEqual([], audio)                                                              # the ledger folders hold text and one image, no audio


if __name__ == '__main__':
    unittest.main()
