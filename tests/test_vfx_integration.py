"""Sprint 3 / AP-24: the integration report (tools/vfx_integration_report.py), tested with repositories whose answer is known.
  * package_of: `Sprint 3 AP-07 ...` is AP-07, a follow-up counts to the package it names, anything else belongs to none;
  * classify: the rows of the conflict matrix of AP-01 (section 5) recognise the paths the sprint must not own, and the matrix has every row from 1 to 16 exactly once;
  * the rollback probe, run against a small repository built here (one overlap between two packages, one docs commit, one independent package): the full revert gives exactly the tree of the base,
    the merge revert too, a commit that a later one builds on conflicts alone and applies together with it, and the probe adds no branch and no worktree to the repository it reads."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import vfx_integration_report as ir  # noqa: E402

ENV = dict(os.environ, GIT_AUTHOR_NAME='t', GIT_AUTHOR_EMAIL='t@invalid', GIT_COMMITTER_NAME='t', GIT_COMMITTER_EMAIL='t@invalid')


def init(repo):
    sh(repo, 'init', '-q')
    sh(repo, 'config', 'commit.gpgsign', 'false')         # the test repositories are throw-away: the global configuration may ask for a signing key they do not have
    sh(repo, 'config', 'tag.gpgsign', 'false')


def sh(repo, *args):
    return subprocess.run(['git', *args], cwd=repo, env=ENV, check=True, capture_output=True, text=True).stdout.strip()


def commit(repo, subject, files):
    for name, text in files.items():
        path = Path(repo) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    sh(repo, 'add', '-A')
    sh(repo, 'commit', '-q', '-m', subject)
    return sh(repo, 'rev-parse', 'HEAD')


def sample_repo(tmp):
    repo = Path(tmp) / 'source'
    repo.mkdir()
    init(repo)
    commit(repo, 'the base', {'a.lua': 'one\ntwo\nthree\n', 'b.lua': 'alpha\nbeta\n'})
    sh(repo, 'tag', 'base')
    commit(repo, 'Sprint 3 AP-01 code', {'a.lua': 'ONE\ntwo\nthree\n'})                      # AP-01 changes line 1 of a.lua ...
    commit(repo, 'Sprint 3 AP-02 code', {'b.lua': 'alpha\nBETA\n'})                          # ... AP-02 is independent ...
    commit(repo, 'Sprint 3 AP-03 code', {'a.lua': 'Uno\ntwo\nthree\n'})                      # ... AP-03 builds on line 1 of AP-01
    commit(repo, 'Sprint 3 AP-03 docs', {'docs/engineering/x.md': 'notes\n'})
    return repo


class Packages(unittest.TestCase):
    def test_a_package_subject_and_a_follow_up_name_their_package(self):
        self.assertEqual(ir.package_of('Sprint 3 AP-07: code: the drift smoke'), 'AP-07')
        self.assertEqual(ir.package_of('Sprint 3 AP-23: documentation: x'), 'AP-23')
        self.assertEqual(ir.package_of('Sprint 3 follow-up to AP-16 (owner: "ja"): the pale steam puff'), 'AP-16-FU')
        self.assertEqual(ir.package_of('Sprint 3 follow-up 2 to AP-16: tests'), 'AP-16-FU')
        self.assertEqual(ir.package_of('Sprint 3 follow-up to AP-15/AP-16 (owner approval): softer steam jet'), 'AP-15-FU')
        self.assertIsNone(ir.package_of('UI sprint 2: audit'))
        self.assertIsNone(ir.package_of('Fix something'))

    def test_docs_only_needs_every_file_under_docs(self):
        self.assertTrue(ir.docs_only(['docs/a.md', 'docs/engineering/b.md']))
        self.assertFalse(ir.docs_only(['docs/a.md', 'game/x.lua']))
        self.assertFalse(ir.docs_only([]))


class Matrix(unittest.TestCase):
    def test_every_row_of_the_conflict_matrix_exists_exactly_once(self):
        self.assertEqual(sorted(row for row, *_ in ir.MATRIX), list(range(1, 17)))

    def test_paths_the_sprint_does_not_own_are_recognised(self):
        for path, owner, row in (('game.project', 'OWNER-READONLY', 12), ('tools/riff_capacity/limits.json', 'OWNER-READONLY', 12), ('tools/defold-version.json', 'OWNER-READONLY', 12),
                                 ('game/ui/hud/present.lua', 'S2', 10), ('game/core/preferences/schema.lua', 'S2', 11), ('assets/processed/metal/tf-steam-jet.glb', 'S1', 8),
                                 ('game/worlds/metal/iron_chorus/iron_chorus.model', 'S1', 8), ('game/main/race_iron_chorus.collection', 'S1', 9),
                                 ('game/core/track/material.lua', 'GAMEPLAY-FREEZE', 13), ('game/core/kart/body.script', 'GAMEPLAY-FREEZE', 13), ('game/core/audio/presentation.lua', 'GAMEPLAY-FREEZE', 13),
                                 ('game/main/runtime.lua', 'GAMEPLAY-FREEZE', 13), ('game/core/racers/tyres.lua', 'S3+S1', 5), ('game/main/bootstrap.script', 'SHARED', 6),
                                 ('game/worlds/metal/iron_chorus/life.json', 'S1+S3', 7), ('game/render/lighting.lua', 'SHARED', 4), ('tools/riff_capacity/spawn.py', 'SHARED', 14)):
            found_row, found_owner, _ = ir.classify(path)
            self.assertEqual((found_row, found_owner), (row, owner), path)

    def test_paths_of_the_sprint_are_its_own(self):
        for path, row in (('game/content/fx/spark.particlefx', 1), ('game/core/environment/fx.lua', 2), ('game/render/fx.material', 3), ('game/render/wx_smoke.vp', 3), ('docs/engineering/vfx-sprint-3/x.md', 15),
                          ('docs/weather.md', 16)):
            found_row, found_owner, _ = ir.classify(path)
            self.assertEqual((found_row, found_owner), (row, 'S3'), path)
        for path in ('tests/vfx_playback.lua', 'tools/vfx_freeze.py', 'game/core/environment/cheer.lua', 'game/content/foundation/vfx.json'):
            self.assertEqual(ir.classify(path)[:2], (None, 'S3-OTHER'), path)

    def test_the_narrower_row_wins_where_two_could_match(self):
        # fx.material is a material (row 4 would take every .material) but a particle material of the sprint (row 3); limits.json lies under tools/riff_capacity (row 14) but is the owner's (row 12)
        self.assertEqual(ir.classify('game/render/fx_smoke.material')[0], 3)
        self.assertEqual(ir.classify('game/render/other.material')[0], 4)
        self.assertEqual(ir.classify('tools/riff_capacity/limits.json')[0], 12)


class RollbackProbe(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = sample_repo(self.tmp.name)
        self.before = (sh(self.repo, 'branch', '--list'), sh(self.repo, 'worktree', 'list'))

    def tearDown(self):
        self.tmp.cleanup()

    def run_probe(self):
        scratch = Path(self.tmp.name) / 'scratch'
        scratch.mkdir()
        return ir.probe('base', 'HEAD', scratch, source=self.repo, runtime_paths=('a.lua', 'b.lua'))

    def test_the_full_revert_and_the_merge_revert_give_exactly_the_tree_of_the_base(self):
        result = self.run_probe()
        self.assertTrue(result['full']['applies'])
        self.assertTrue(result['full']['equals_base_tree'])
        self.assertTrue(result['merge']['merge_applies'])
        self.assertTrue(result['merge']['revert_applies'])
        self.assertTrue(result['merge']['equals_base_tree'])
        self.assertEqual(result['commits'], 4)

    def test_a_commit_that_a_later_one_builds_on_conflicts_alone_and_the_others_apply(self):
        singles = {s['short']: s for s in self.run_probe()['single']['commits']}
        by_subject = {}
        for line in sh(self.repo, 'log', '--format=%h %s', 'base..HEAD').splitlines():
            short, subject = line.split(' ', 1)
            by_subject[subject] = short
        ap1 = singles[by_subject['Sprint 3 AP-01 code'][:7]]
        self.assertFalse(ap1['applies'])
        self.assertEqual(ap1['conflicts'], ['a.lua'])
        for subject in ('Sprint 3 AP-02 code', 'Sprint 3 AP-03 code', 'Sprint 3 AP-03 docs'):
            self.assertTrue(singles[by_subject[subject][:7]]['applies'], subject)
        self.assertTrue(singles[by_subject['Sprint 3 AP-03 docs'][:7]]['docs_only'])

    def test_a_package_that_conflicts_takes_along_the_later_package_it_depends_on(self):
        packages = self.run_probe()['package']
        self.assertEqual(sorted(packages), ['AP-01', 'AP-02', 'AP-03'])
        self.assertFalse(packages['AP-01']['alone']['applies'])
        self.assertEqual(packages['AP-01']['alone']['conflicts'], ['a.lua'])
        self.assertTrue(packages['AP-01']['applies'])
        self.assertEqual(packages['AP-01']['takes_along'], ['AP-03'])
        self.assertTrue(packages['AP-02']['alone']['applies'])
        self.assertTrue(packages['AP-02']['applies'])
        self.assertEqual(packages['AP-02']['takes_along'], [])
        self.assertTrue(packages['AP-03']['applies'])
        self.assertEqual(packages['AP-03']['takes_along'], [])

    def test_the_runtime_part_of_a_package_is_tried_on_its_own(self):
        packages = self.run_probe()['package']
        ap1, ap2, ap3 = packages['AP-01']['runtime'], packages['AP-02']['runtime'], packages['AP-03']['runtime']
        self.assertFalse(ap1['applies'])                              # a later package rewrote the line it changed
        self.assertEqual(ap1['failed']['files'], ['a.lua'])
        self.assertEqual(ap1['patches'], 1)
        self.assertTrue(ap2['applies'])                               # b.lua is nobody else's
        self.assertEqual((ap2['patches'], ap2['failed']), (1, None))
        self.assertTrue(ap3['applies'])                               # the newest package always reverses cleanly

    def test_a_package_without_any_runtime_file_has_no_runtime_patch(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'source'
            repo.mkdir()
            init(repo)
            commit(repo, 'the base', {'game/a.lua': 'one\n'})
            sh(repo, 'tag', 'base')
            commit(repo, 'Sprint 3 AP-01 code', {'tests/t.lua': 'only a test\n'})
            scratch = Path(tmp) / 'scratch'
            scratch.mkdir()
            runtime = ir.probe('base', 'HEAD', scratch, source=repo)['package']['AP-01']['runtime']
        self.assertEqual((runtime['applies'], runtime['patches'], runtime['failed']), (True, 0, None))

    def test_a_binary_file_of_a_package_reverses_too(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'source'
            repo.mkdir()
            init(repo)
            (repo / 'assets').mkdir()
            (repo / 'assets' / 'm.bin').write_bytes(bytes(range(200)))
            commit(repo, 'the base', {})
            sh(repo, 'tag', 'base')
            (repo / 'assets' / 'm.bin').write_bytes(bytes(reversed(range(200))))
            sh(repo, 'add', '-A')
            sh(repo, 'commit', '-q', '-m', 'Sprint 3 AP-01 code')
            scratch = Path(tmp) / 'scratch'
            scratch.mkdir()
            runtime = ir.probe('base', 'HEAD', scratch, source=repo)['package']['AP-01']['runtime']
        self.assertEqual((runtime['applies'], runtime['patches']), (True, 1))

    def test_a_package_together_with_everything_after_it_gives_exactly_the_state_before_it(self):
        suffix = self.run_probe()['suffix']
        self.assertEqual(sorted(suffix), ['AP-01', 'AP-02', 'AP-03'])
        for package, expected_reverted in (('AP-01', 4), ('AP-02', 3), ('AP-03', 2)):
            self.assertTrue(suffix[package]['applies'], package)
            self.assertTrue(suffix[package]['equals_state_before'], package)
            self.assertEqual(suffix[package]['commits_reverted'], expected_reverted, package)

    def test_the_probe_adds_no_branch_and_no_worktree_to_the_repository_it_reads(self):
        self.run_probe()
        self.assertEqual((sh(self.repo, 'branch', '--list'), sh(self.repo, 'worktree', 'list')), self.before)

    def test_a_base_that_is_not_an_ancestor_does_not_pass_as_a_full_revert(self):
        # `side` has a file the head has not: reverting everything in `side..HEAD` gives the tree of the shared ancestor, which is NOT the tree of `side`
        other = Path(self.tmp.name) / 'other'
        other.mkdir()
        init(other)
        commit(other, 'the root', {'a.lua': 'one\n'})
        sh(other, 'checkout', '-q', '-b', 'side')
        commit(other, 'side only', {'s.lua': 'side\n'})
        sh(other, 'tag', 'side-tip')
        sh(other, 'checkout', '-q', '-')
        commit(other, 'Sprint 3 AP-01 code', {'a.lua': 'two\n'})
        scratch = Path(self.tmp.name) / 'scratch2'
        scratch.mkdir()
        result = ir.probe('side-tip', 'HEAD', scratch, source=other)
        self.assertTrue(result['full']['applies'])
        self.assertFalse(result['full']['equals_base_tree'])
        # the stack ladder compares with the state before the package, here the shared root and not `side-tip`: the revert applies, the trees differ
        self.assertTrue(result['suffix']['AP-01']['applies'])
        self.assertFalse(result['suffix']['AP-01']['equals_state_before'])

    def test_a_revert_that_gives_the_tree_of_the_base_is_recognised_as_equal(self):
        scratch = Path(self.tmp.name) / 'scratch3'
        scratch.mkdir()
        self.assertTrue(ir.probe('base', 'HEAD', scratch, source=self.repo)['full']['equals_base_tree'])


class Reports(unittest.TestCase):
    def report(self, repo, command, **extra):
        import argparse
        import json
        from unittest import mock
        out = Path(repo).parent / (command + '.json')
        fn = {'commits': ir.report_commits, 'ownership': ir.report_ownership}[command]
        with mock.patch.object(ir, 'ROOT', Path(repo)):
            fn(argparse.Namespace(base='base', head='HEAD', out=str(out), **extra))
        return json.loads(out.read_text())

    def test_the_ownership_report_lists_every_changed_file_and_names_the_ones_the_sprint_does_not_own(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'source'
            repo.mkdir()
            init(repo)
            commit(repo, 'the base', {'game.project': '[project]\n', 'game/ui/x.lua': 'ui\n'})
            sh(repo, 'tag', 'base')
            commit(repo, 'Sprint 3 AP-01 code', {'game.project': '[project]\ntitle\n', 'game/core/track/material.lua': 'm\n', 'tests/t.lua': 't\n', 'docs/engineering/vfx-sprint-3/x.md': 'd\n'})
            result = self.report(repo, 'ownership')
        self.assertEqual(result['files_changed'], 4)
        self.assertFalse(result['game_project_unchanged'])
        self.assertEqual({f['path']: f['owner'] for f in result['files']},
                         {'docs/engineering/vfx-sprint-3/x.md': 'S3', 'game.project': 'OWNER-READONLY', 'game/core/track/material.lua': 'GAMEPLAY-FREEZE', 'tests/t.lua': 'S3-OTHER'})
        self.assertEqual([f['path'] for f in result['not_owned']], ['game/core/track/material.lua', 'game.project'])      # sorted by owner first: GAMEPLAY-FREEZE, then OWNER-READONLY
        self.assertTrue(all(f['commits'] == 1 for f in result['files']))
        self.assertNotIn('game/ui/x.lua', [f['path'] for f in result['files']])           # unchanged: not listed

    def test_the_ownership_report_says_game_project_is_unchanged_when_it_is(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / 'source'
            repo.mkdir()
            init(repo)
            commit(repo, 'the base', {'game.project': '[project]\n'})
            sh(repo, 'tag', 'base')
            commit(repo, 'Sprint 3 AP-01 code', {'tests/t.lua': 't\n'})
            result = self.report(repo, 'ownership')
        self.assertTrue(result['game_project_unchanged'])
        self.assertEqual(result['not_owned'], [])

    def test_the_commit_report_counts_code_and_docs_commits_per_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = sample_repo(tmp)
            result = self.report(repo, 'commits')
        self.assertEqual(result['count'], 4)
        self.assertEqual(result['without_package'], [])
        self.assertEqual(result['packages']['AP-03'], dict(commits=2, code_commits=1, docs_commits=1, files=2))
        self.assertEqual(result['packages']['AP-01'], dict(commits=1, code_commits=1, docs_commits=0, files=1))

    def test_the_commit_report_counts_packages_and_marks_docs_only_commits(self):
        with tempfile.TemporaryDirectory() as tmp:
            repo = sample_repo(tmp)
            commits = ir.log_commits('base', 'HEAD', cwd=repo)
            self.assertEqual([c['package'] for c in commits], ['AP-01', 'AP-02', 'AP-03', 'AP-03'])
            self.assertEqual([c['docs_only'] for c in commits], [False, False, False, True])


if __name__ == '__main__':
    unittest.main()
