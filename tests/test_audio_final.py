"""S4-40: the closing audit of Sprint 4 (tools/audio_pipeline/final_audit.py, final_ledger.py) and the records it produces.

Plain unittest: `python3 -m unittest tests.test_audio_final`. Some tests read git (the history of the sprint branch) and the committed reports; they do not start an engine.
"""
import csv
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
import final_audit as fa  # noqa: E402
import final_ledger as fl  # noqa: E402

# Sprint 4 reached `demo` as the squash commit 18fc682a (PR #3); the audits of the sprint look at the history up to it, not at whatever is committed later.
SPRINT_END = '18fc682a'
FINAL = ROOT / 'docs/engineering/audio-sprint-4/final'
DOCS = ROOT / 'docs/engineering/audio-sprint-4'


def history_present():
    """The audits of Sprint 4 read the old history 118b04c..18fc682a. `demo` now sits on the squash commit of origin/main, so a fresh clone does not have these commits
    (on origin only as refs/pull/2/head); a clone that fetched them, or this machine's object store, still does."""
    return all(subprocess.run(['git', 'cat-file', '-e', h + '^{commit}'], cwd=ROOT, capture_output=True).returncode == 0 for h in (fa.BASE, SPRINT_END))


needs_history = unittest.skipUnless(history_present(), 'Sprint 4 history %s..%s is not in this clone (git fetch origin refs/pull/2/head restores it)' % (fa.BASE, SPRINT_END))


def run(cmd, cwd):
    return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class Packages(unittest.TestCase):
    def test_package_of_reads_the_subject(self):
        self.assertEqual(fa.package_of('abcd1234', 'S4-39 audio cost optimization'), 'S4-39')
        self.assertEqual(fa.package_of('abcd1234', 'S4-07 follow-up: x'), 'S4-07')
        self.assertIsNone(fa.package_of('abcd1234', 'fix a thing'))
        self.assertIsNone(fa.package_of('abcd1234', 'A-18 (S4-E5): the second human'))

    def test_override_wins_over_the_subject(self):
        self.assertEqual(fa.package_of('202727e2', "A-18 (S4-E5): the second human's pit crew"), 'S4-21')
        self.assertEqual(fa.package_of('c22a0945', 'S4-E4: the Riff Rewind playback'), 'S4-18')

    @needs_history
    def test_every_commit_of_the_sprint_has_a_package(self):
        commits = fa.read_log(head=SPRINT_END)
        # Sprint 4 reached `demo` as ONE squash commit ("Sprint 4: ... (#3)"); its 125 per-package commits exist only on feat/sprint4-audio-forge.
        squashed = [c for c in commits if re.fullmatch(r'Sprint 4: .*\(#\d+\)', c[3])]
        commits = [c for c in commits if c not in squashed]
        if squashed and not commits:
            self.skipTest('Sprint 4 is squash-merged (%s); the per-package history is only on feat/sprint4-audio-forge' % squashed[0][1])
        by = fa.commits_by_package(commits)
        self.assertNotIn(None, by, 'a commit of the sprint belongs to no package: %s' % [c[1] for c in by.get(None, [])])
        self.assertEqual(sorted(k for k in by if k != 'S4-40'), ['S4-%02d' % n for n in range(1, 40)])      # S4-40 itself is committed last

    def test_commit_rows_count_what_they_say(self):
        commits = [('a' * 40, 'aaaaaaaa', '2026-11-22', 'S4-01 x', [(3, 1, 'docs/a.md'), (2, 0, 'game/core/audio/x.lua')]),
                   ('b' * 40, 'bbbbbbbb', '2026-11-23', 'S4-01 y', [(1, 1, 'docs/a.md'), (5, 0, 'assets/audio/y.ogg')])]
        rows = fa.commit_rows(commits)
        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual((r['commits'], r['files_touched'], r['lines_added'], r['lines_deleted']), (2, 3, 11, 2))
        self.assertEqual((r['game_or_tool_files'], r['audio_asset_files'], r['doc_files']), (1, 1, 1))
        self.assertEqual(r['hashes'], 'aaaaaaaa bbbbbbbb')

    def test_dependencies_name_only_earlier_or_later_packages_that_exist(self):
        for pkg, deps in fa.DEPENDS.items():
            for d in deps:
                self.assertIn(d, fa.DEPENDS, '%s depends on %s' % (pkg, d))
        self.assertEqual(sorted(fa.DEPENDS), ['S4-%02d' % n for n in range(1, 41)])


class Freeze(unittest.TestCase):
    def test_regex_is_read_from_the_scope_document(self):
        rx = fa.scope_regex()
        self.assertTrue(rx.search('game/core/audio/service.lua'))
        self.assertTrue(rx.search('docs/engineering/audio-sprint-4/final/x.csv'))
        self.assertFalse(rx.search('game/ui/results/cues.lua'))
        self.assertFalse(rx.search('game/core/kart/body.lua'))

    def test_exceptions_cover_the_known_files_and_nothing_wide(self):
        self.assertEqual(fa.exception_of('game/core/rewind/audio.lua'), ['S4-E4'])
        self.assertEqual(sorted(fa.exception_of('game/ui/championship/finish.lua')), ['S4-31 hooks', 'S4-32 four lines'])
        self.assertEqual(fa.exception_of('game/main/race_frostfire_run.collection'), ['S4-E2'])
        self.assertEqual(fa.exception_of('game/core/kart/body.lua'), [])
        self.assertEqual(fa.exception_of('game/core/ai/driver.lua'), [])

    def test_an_unnamed_change_is_a_violation(self):
        rx = fa.scope_regex()
        report = fa.freeze_audit(['game/core/audio/a.lua', 'game/core/kart/body.lua', 'game/core/rewind/audio.lua'], rx, [], ['game/core/rewind/audio.lua'])
        self.assertEqual(report['violations'], ['game/core/kart/body.lua'])
        self.assertFalse(report['ok'])
        self.assertEqual(report['gameplay_paths_changed'], [{'path': 'game/core/rewind/audio.lua', 'allowed_by': 'S4-E4'}])

    def test_a_gameplay_change_without_a_named_exception_fails_even_inside_the_s4_paths(self):
        rx = fa.scope_regex()
        report = fa.freeze_audit(['game/core/audio/a.lua'], rx, [], ['game/core/race/x.lua'])
        self.assertEqual(report['protected_or_gameplay_violations'], ['game/core/race/x.lua'])
        self.assertFalse(report['ok'])

    @needs_history
    def test_the_real_sprint_keeps_the_freeze(self):
        names = [n for n in fa.git('diff', '--name-only', fa.BASE, SPRINT_END).stdout.split('\n') if n]
        prot = [n for n in fa.git('diff', '--name-only', fa.BASE, SPRINT_END, '--', *fa.PROTECTED).stdout.split('\n') if n]
        game = [n for n in fa.git('diff', '--name-only', fa.BASE, SPRINT_END, '--', *fa.GAMEPLAY).stdout.split('\n') if n]
        report = fa.freeze_audit(names, fa.scope_regex(), prot, game)
        self.assertEqual(report['violations'], [])
        self.assertEqual(report['protected_or_gameplay_violations'], [])
        self.assertEqual(fa.game_project_diff(SPRINT_END), ['+max_sound_data = 160'])      # Sprint 4 ended here; later approved changes (S5U-03 [windows] app_icon) belong to their own sprint


class Assets(unittest.TestCase):
    def test_a_pass_needs_a_clear_licence_a_hearing_a_known_origin_and_the_right_hash(self):
        self.assertEqual(fa.asset_verdict('CLEAR', 'owner approved 2026-11-23: "x"', True, True), 'PASS')
        self.assertEqual(fa.asset_verdict('CLEAR', 'released before Sprint 4 (human comparison at conversion)', True, True), 'PASS')
        self.assertTrue(fa.asset_verdict('REVIEW', 'owner approved x', True, True).startswith('PARTIAL: licence REVIEW'))
        self.assertTrue(fa.asset_verdict('BLOCKED', 'owner approved x', True, True).startswith('PARTIAL: licence BLOCKED'))
        self.assertIn('origin unknown', fa.asset_verdict('UNKNOWN', 'owner approved x', True, False))
        self.assertIn('hash differs', fa.asset_verdict('CLEAR', 'owner approved x', False, True))
        self.assertIn('not heard', fa.asset_verdict('CLEAR', 'provisional: x', True, True))
        self.assertIn('no review record', fa.asset_verdict('CLEAR', 'no review record', True, True))
        self.assertIn('licence text', fa.asset_verdict('CLEAR', 'owner approved x', True, True, text_ok=False))
        self.assertIn('listening provisional', fa.asset_verdict('REVIEW', 'owner approved, provisional (kerb)', True, True))

    def test_licence_rules(self):
        inv = {'a.ogg': {'creator_pack': 'GAF SA3 (generated)', 'generator': 'sa3.cpp@4259362521; take=x', 'review_status': 'provisional'},
               'b.ogg': {'creator_pack': 'Racing car engine sound loops', 'generator': '', 'review_status': 'converted'},
               'c.ogg': {'creator_pack': 'Mechanical Sounds / rattle1.wav', 'generator': '', 'review_status': 'converted'},
               'd.ogg': {'creator_pack': 'something new', 'generator': '', 'review_status': ''}}
        approved = {'e.ogg': {'license_ref': 'L32', 'generator_or_recording': ''}}
        self.assertEqual(fa.license_rule('a.ogg', inv, approved)[0], 'L21')
        self.assertEqual(fa.license_rule('b.ogg', inv, approved)[0], 'L30')
        self.assertEqual(fa.license_rule('c.ogg', inv, approved)[0], 'L31')
        self.assertEqual(fa.license_rule('e.ogg', inv, approved)[0], 'L32')
        self.assertIsNone(fa.license_rule('d.ogg', inv, approved)[0])          # a pack no rule knows is UNKNOWN, never guessed
        self.assertIsNone(fa.license_rule('zz.ogg', inv, approved)[0])

    @needs_history
    def test_the_real_runtime_has_no_unknown_origin_no_drift_and_no_released_sound_changed(self):
        rows = fa.audit_assets()
        self.assertEqual(len(rows), 136)                  # + the two gust sounds (Sprint 6 F05-T10, L39), + the three hot grate sounds (Sprint 6 I01-T10, L38), - the fallback final-lap piece of Thunderforge (SOUND-01)
        self.assertEqual([r['source_path'] for r in rows if r['licence_row'] == 'UNKNOWN'], [])
        self.assertEqual([r['source_path'] for r in rows if r['hash_matches_manifest'] != 'yes'], [])
        self.assertEqual([r['source_path'] for r in rows if r['licence_text_in_repo'] != 'yes'], [])
        _, released_changed = fa.sprint_changes_to_audio()
        # ALPHA-08 (owner decision 2026-11-30): the five Stable Audio ambience beds and their masters were replaced on purpose (CC0-based beds, same names); nothing else may change
        swapped = {'assets/audio/processed/gaf/ambient_%s.ogg' % n for n in ('arena', 'cathedral', 'forge', 'frostfire', 'scrapyard')} | {'assets/audio/source/gaf/ambient_%s_phrase-v2.wav' % n for n in ('arena', 'cathedral', 'forge', 'frostfire', 'scrapyard')}
        # SOUND-01 (owner's choice 2026-12-23): the sounds of riff_voices.py and the five race songs replaced the ones before under the same names; the final-lap pieces of the songs before are gone
        riff = {r['output'][:-4] for r in json.loads((fa.ROOT / 'assets/audio/recipes.json').read_text()) if r.get('synth') == 'riff'}
        self.assertEqual(47, len(riff))          # 45 of SOUND-01 + the two of the Ice Bridge Winds (F05-T10)
        songs = {'assets/audio/processed/music/gaf/%s.ogg' % n for n in ('w01_01_iron_chorus', 'w01_02_razorline_riot', 'w01_03_into_the_cathedral', 'w01_04_thunderforge', 'w01_05_frostfire_run')}
        self.assertEqual([p for p in released_changed if p not in swapped and p not in songs and p[:-4] not in riff], [])

    @needs_history
    def test_a_review_licence_is_never_called_pass(self):
        for r in fa.audit_assets():
            if r['licence_stage'] != 'CLEAR':
                self.assertTrue(r['verdict'].startswith('PARTIAL'), r['source_path'])

    @needs_history
    def test_what_the_matrix_says_is_review_is_review_in_the_audit(self):
        matrix = {r['id']: r['status'] for r in fa.read_csv(fa.LICENSE_MATRIX)}
        for r in fa.audit_assets():
            self.assertEqual(r['licence_stage'], matrix[r['licence_row']] if r['licence_row'] in matrix else None, r['source_path'])


class Rollback(unittest.TestCase):
    """revert_tree on a small repository whose history we control."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        for c in (['init', '-q'], ['config', 'user.email', 't@example.invalid'], ['config', 'user.name', 't'], ['config', 'commit.gpgsign', 'false']):
            run(['git', *c], self.dir)
        self.shas = []
        (self.dir / 'root.txt').write_text('root\n')
        run(['git', 'add', 'root.txt'], self.dir)
        run(['git', 'commit', '-q', '-m', 'root'], self.dir)
        for name, content in (('a.txt', 'one\n'), ('b.txt', 'two\n'), ('a.txt', 'one\nthree\n'), ('b.txt', 'two\nfour\n')):
            (self.dir / name).write_text(content)
            run(['git', 'add', name], self.dir)
            run(['git', 'commit', '-q', '-m', 'c%d' % len(self.shas)], self.dir)
            self.shas.append(run(['git', 'rev-parse', 'HEAD'], self.dir))

    def tearDown(self):
        self.tmp.cleanup()

    def test_reverting_an_independent_commit_is_clean_and_changes_only_its_file(self):
        tree, conflicts = fa.revert_tree(self.dir, self.shas[3], [self.shas[3]])
        self.assertEqual(conflicts, [])
        head_tree = run(['git', 'rev-parse', self.shas[3] + '^{tree}'], self.dir)
        self.assertEqual(run(['git', 'diff', '--name-only', head_tree, tree], self.dir), 'b.txt')

    def test_reverting_a_commit_that_a_later_one_builds_on_conflicts(self):
        tree, conflicts = fa.revert_tree(self.dir, self.shas[3], [self.shas[2], self.shas[0]])
        # c2 reverts cleanly (it only appended a line); c0 created a.txt which c2 reverted back to 'one': also clean. Reverting c0 first in the order given is the newest-first order of the caller.
        self.assertIsNotNone(tree)
        tree, conflicts = fa.revert_tree(self.dir, self.shas[3], [self.shas[0]])
        self.assertIsNone(tree)
        self.assertEqual(len(conflicts), 1)

    def test_carry_goes_on_after_a_conflict_and_names_the_conflicted_file(self):
        tree, conflicts = fa.revert_tree(self.dir, self.shas[3], [self.shas[0]], carry=True)
        self.assertIsNotNone(tree)
        self.assertEqual(len(conflicts), 1)
        self.assertEqual(conflicts[0][1], ['a.txt'])

    def test_conflicted_paths_reads_only_the_list_before_the_first_blank_line(self):
        out = 'abc123\ndocs/x.md\ngame/y.lua\n\nAuto-merging docs/x.md\nCONFLICT (content): Merge conflict in docs/x.md\n'
        self.assertEqual(fa.conflicted_paths(out), ['docs/x.md', 'game/y.lua'])

    def test_the_whole_history_reverted_newest_first_is_the_first_tree(self):
        tree, conflicts = fa.revert_tree(self.dir, self.shas[3], list(reversed(self.shas[1:])))
        self.assertEqual(conflicts, [])
        self.assertEqual(tree, run(['git', 'rev-parse', self.shas[0] + '^{tree}'], self.dir))


class Ledger(unittest.TestCase):
    def test_the_ledger_keeps_its_own_rules(self):
        self.assertEqual(fl.problems(), [])

    def test_there_is_one_row_per_criterion_of_the_forty_packages(self):
        rs = fl.rows()
        self.assertEqual(len(rs), 80)
        self.assertEqual(rs[0]['id'], 'S4-01.1')
        self.assertEqual(rs[-1]['id'], 'S4-40.2')

    def test_the_missing_masterplan_is_one_blocked_row_and_not_twenty_two_invented_ones(self):
        by = {r['id']: r for r in fl.rows()}
        self.assertEqual(by['S4-40.1']['status'], 'BLOCKED')
        self.assertIn('22', by['S4-40.1']['criterion'])
        self.assertEqual(len([r for r in fl.rows() if r['status'] == 'BLOCKED']), 1)

    def test_a_judgment_without_the_owners_ear_is_never_pass(self):
        bad = dict(fl.rows()[0], judgment='yes', status='PASS', hearing='not heard')
        self.assertTrue(any('judgment criterion' in p for p in fl.problems([bad])))
        bad = dict(fl.rows()[0], judgment='yes', status='PASS', hearing='provisional')
        self.assertTrue(fl.problems([bad]))
        ok = dict(fl.rows()[0], judgment='yes', status='PASS', hearing='owner heard', open='')
        self.assertFalse([p for p in fl.problems([ok]) if 'judgment' in p or 'PASS' in p])

    def test_a_package_is_as_good_as_its_weakest_criterion(self):
        base = fl.rows()[0]
        rs = [dict(base, id='S4-01.1', status='PASS'), dict(base, id='S4-01.2', status='PARTIAL'), dict(base, id='S4-02.1', status='PASS'), dict(base, id='S4-02.2', status='PASS'),
              dict(base, id='S4-03.1', status='PARTIAL'), dict(base, id='S4-03.2', status='BLOCKED')]
        got = {k: v[0] for k, v in fl.package_status(rs).items()}
        self.assertEqual(got, {'S4-01': 'PARTIAL', 'S4-02': 'PASS', 'S4-03': 'BLOCKED'})
        self.assertEqual(len(fl.package_status()), 40)

    def test_unknown_status_and_missing_evidence_are_caught(self):
        self.assertTrue(fl.problems([dict(fl.rows()[0], status='PASSED')]))
        self.assertTrue(fl.problems([dict(fl.rows()[0], evidence='')]))

    def test_the_committed_csv_is_the_ledger(self):
        path = FINAL / 'criteria-ledger.csv'
        if not path.exists():
            self.skipTest('final/criteria-ledger.csv is written by `final_ledger.py write`')
        with open(path, newline='') as f:
            self.assertEqual(list(csv.DictReader(f)), fl.rows())

    def test_every_file_the_ledger_names_exists(self):
        import re
        bases = [ROOT, ROOT / 'tests', ROOT / 'tools/audio_pipeline', ROOT / 'docs/engineering/audio-sprint-4', FINAL.parent / 'final', ROOT / 'docs/audio-production', ROOT / 'tests/fixtures']
        missing = []
        for r in fl.rows():
            for tok in re.findall(r'`([^`]+)`', r['evidence'] + ' ' + r['open']):
                name = tok.split()[0].rstrip('.,;:')
                if not re.search(r'\.(lua|py|csv|md|json|jsonl|txt|collection)$|/$', name) or name.startswith('./tools'):
                    continue
                if not any((b / name).exists() for b in bases):
                    missing.append((r['id'], name))
        self.assertEqual(missing, [])

    def test_the_owner_heard_count_matches_the_records(self):
        heard = [r for r in fl.rows() if r['hearing'] == 'owner heard']
        approvals = json.loads((ROOT / 'docs/engineering/audio-sprint-4/listening-approvals.json').read_text())
        self.assertTrue(heard and approvals['approvals'])
        for r in heard:                                                          # a row that says the owner heard it names the record of his words
            self.assertTrue(any(k in r['evidence'] for k in ('Hörurteil', 'Hörproben', 'Hörwortlaut', 'freigegeben')), r['id'])


class Reports(unittest.TestCase):
    def need(self, name):
        path = FINAL / name
        if not path.exists():
            self.skipTest('%s is written by the S4-40 runs' % name)
        return path

    @needs_history
    def test_commit_table_names_commits_that_exist(self):
        with open(self.need('commits-by-package.csv'), newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertIn(len(rows), (39, 40))                                      # S4-40's own commits exist only after this table was made
        for r in rows:
            for h in r['hashes'].split():
                self.assertEqual(subprocess.run(['git', 'cat-file', '-t', h], cwd=ROOT, capture_output=True, text=True).stdout.strip(), 'commit', h)

    def test_the_freeze_report_is_ok(self):
        d = json.loads(self.need('freeze-audit.json').read_text())
        self.assertTrue(d['ok'])
        self.assertEqual(d['violations'], [])

    def test_the_licence_summary_counts_every_runtime_sound(self):
        d = json.loads(self.need('license-audit.json').read_text())
        self.assertEqual(d['files'], 132)
        self.assertEqual(sum(d['by_stage'].values()), 132)
        self.assertEqual(d['hash_mismatch'], [])

    def test_the_rollback_report_knows_every_package_and_the_whole_sprint(self):
        d = json.loads(self.need('rollback-check.json').read_text())
        self.assertIn(len(d['packages']), (39, 40))
        self.assertIn(d['whole_sprint']['textual_revert'], ('clean', 'CONFLICT'))
        if d['whole_sprint']['textual_revert'] == 'clean':
            self.assertTrue(d['whole_sprint']['tree_equals_base'])

    def test_every_package_can_be_rolled_back_to_the_state_before_it_exactly(self):
        d = json.loads(self.need('rollback-check.json').read_text())
        for r in d['packages']:
            self.assertTrue(r['rollback_to_before_this_package']['exact'], r['package'])
            self.assertIn(r['textual_revert'], ('clean', 'conflict_documents_only', 'conflict_code_or_assets'))

    def test_the_final_documents_have_no_placeholder_left(self):
        for name in ('16-rollback.md', 'sprint-4-final-report.md', '15-open-issues.md'):
            path = DOCS / name
            if not path.exists():
                self.skipTest(name)
            self.assertNotIn('\u27e6', path.read_text(), name)


if __name__ == '__main__':
    unittest.main()
