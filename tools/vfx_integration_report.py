#!/usr/bin/env python3
"""Sprint 3 / AP-24: the integration report of the sprint branch, read from git and nothing else.

  tools/vfx_integration_report.py commits   --out FILE [--base main] [--head HEAD]
  tools/vfx_integration_report.py ownership --out FILE [--base main] [--head HEAD]
  tools/vfx_integration_report.py rollback  --out FILE [--base main] [--head HEAD] [--scratch DIR]

commits    every commit of `base..head` with its package (the subject prefix `Sprint 3 AP-NN`, a follow-up counts to the package it names), its files and whether it only touches docs.
ownership  every file changed between base and head, sorted into the rows of the conflict matrix of AP-01 (docs/engineering/vfx-sprint-3/01-repository-guardrails.md, section 5): the list of ALL files
           (`files`, with owner, matrix row and the number of commits that touched each) and, apart, the ones in an area the sprint does not own (Sprint 1 assets, Sprint 2 UI, the owner's
           read-only files, the gameplay freeze, shared files) with the commits that touched them.
rollback   whether the sprint can be taken back, TRIED in a scratch clone (a separate repository in a temporary directory: no branch and no worktree is added to this one):
             full      revert of every commit, newest first, must give exactly the tree of `base`;
             merge     `--no-ff` merge into `base` and `git revert -m 1` of that merge must give exactly the tree of `base`;
             single    each commit reverted alone on the final tree: applies cleanly, or conflicts (with the files);
             package   the NON-docs commits of each package reverted together (newest first): `alone` says whether that applies cleanly (or which files conflict), `runtime` says whether the parts of
                       them in game/, assets/ and game.project (what the running game is made of) reverse-apply alone, tests and tools left as they are; then the later commits that touch the
                       conflicting files are added (the closure) until it applies, the packages it had to take along are named.
           suffix    a package together with everything built after it (newest first, docs included) must give exactly the tree of the commit just before the package: the stack ladder.
           Whether the game still passes its tests after a partial revert is NOT tested here; only that the revert applies.
Nothing in this repository is written except the output file."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

AP_SUBJECT = re.compile(r'^Sprint 3 AP-(\d+)\b')
FOLLOW_SUBJECT = re.compile(r'^Sprint 3 follow-up(?: \d+)? to AP-(\d+)(?:/AP-(\d+))?')

RUNTIME_PATHS = ('game', 'assets', 'game.project')      # what the running game is made of: the part of a package a player would notice (tests, tools and documents are not)

# the conflict matrix of AP-01 (section 5): (row, owner, area, patterns). The first row that matches a path wins, so the narrower rows come first.
MATRIX = [
    (1, 'S3', 'particle content', [r'^game/content/fx/']),
    (2, 'S3', 'life and fx modules', [r'^game/core/environment/(fx|life)\.lua$']),
    (3, 'S3', 'render: particle and weather passes', [r'^game/render/(fx\.|fx_smoke\.material|wx_|weather_|tyre_smoke|marks_pass|world_pass)']),
    (12, 'OWNER-READONLY', 'game.project, appmanifests, native, tools/defold*, limits', [r'^game\.project$', r'^game/render/[^/]*\.appmanifest$', r'^native/', r'^tools/defold', r'^tools/riff_capacity/limits\.json$']),
    (10, 'S2', 'UI, HUD, menus, controller', [r'^game/ui/', r'^game/app/', r'^native/riff_window/', r'^game/main/(controls\.input_binding|gamepads\.gamepads)$']),
    (11, 'S2', 'preferences schema and runtime', [r'^game/core/preferences/(schema|runtime)\.lua$']),
    (9, 'S1', 'race collections and their generator', [r'^game/main/(main|race_[^/]*)\.collection$', r'^tools/asset_import/presentation_assets\.py$']),
    (8, 'S1', 'models, collections, drivers, karts, assets, Blender tools', [r'^game/worlds/.*\.(model|collection)$', r'^game/content/(drivers|karts|wheels|environment|pit)/', r'^assets/', r'^tools/blender',
                                                                          r'^docs/3d-', r'^docs/blender-mcp\.md$', r'^\.claude/skills/riff-racers-3d']),
    (13, 'GAMEPLAY-FREEZE', 'physics, AI, pit, weather, rewind, audio, race, results ...', [r'^game/core/(ai|kart|pit|weather|championship|rewind|audio|race|scoring|progression|groove|remix|track|camera|input|coop|results|reactions)/',
                                                                                          r'^game/main/runtime\.lua$', r'^game/content/audio/']),
    (5, 'S3+S1', 'racers effects (start_fx, tyres, view) and feedback effects', [r'^game/core/racers/(start_fx|tyres|view)\.lua$', r'^game/core/feedback/effects\.lua$']),
    (6, 'SHARED', 'bootstrap and rewind hook points', [r'^game/main/(bootstrap\.script|rewind\.lua)$']),
    (7, 'S1+S3', 'world life.json sources', [r'^game/worlds/.*life\.json$']),
    (4, 'SHARED', 'render pipeline, quality, look, lighting, post, preferences, materials and shaders', [r'^game/render/(pipeline|racing\.render_script|quality|look|lighting|post|preferences)', r'^game/render/.*\.(material|vp|fp)$']),
    (14, 'SHARED', 'capacity tool', [r'^tools/riff_capacity/', r'^tests/test_riff_capacity\.py$']),
    (15, 'S3', 'sprint documents', [r'^docs/engineering/vfx-sprint-3/']),
    (16, 'S3', 'documents S3 may carry forward', [r'^docs/(weather|weather-3\.0|tyre-smoke-and-brakes|RENDERING_2_0|DEFOLD_CAPACITY_MANAGEMENT)\.md$']),
]
# areas the sprint does not own: a file here is listed with its commits and has to be explained (an owner approval, a named exception) or it is a finding
NOT_OURS = ('S1', 'S2', 'OWNER-READONLY', 'GAMEPLAY-FREEZE', 'SHARED', 'S1+S3', 'S3+S1')
COMPILED = [(row, owner, area, [re.compile(p) for p in patterns]) for row, owner, area, patterns in MATRIX]


def git(*args, cwd=None, check=True, env=None):
    result = subprocess.run(['git', *args], cwd=cwd or ROOT, capture_output=True, text=True, env=env)
    if check and result.returncode != 0:
        raise RuntimeError('git %s failed: %s' % (' '.join(args), (result.stderr or result.stdout).strip()[:400]))
    return result


def package_of(subject):
    """-> the package key of a commit subject: `AP-07`, or `AP-16-FU` for a follow-up that names AP-16 (the first AP it names), or None."""
    m = AP_SUBJECT.match(subject)
    if m:
        return 'AP-%02d' % int(m.group(1))
    m = FOLLOW_SUBJECT.match(subject)
    if m:
        return 'AP-%02d-FU' % int(m.group(1))
    return None


def classify(path):
    """-> (row, owner, area) of the conflict matrix for a path, or (None, 'S3-OTHER', 'tests, tools and modules of the sprint without a matrix row')."""
    for row, owner, area, patterns in COMPILED:
        if any(p.search(path) for p in patterns):
            return row, owner, area
    return None, 'S3-OTHER', 'tests, tools and modules of the sprint without a matrix row'


def docs_only(files):
    return bool(files) and all(f.startswith('docs/') for f in files)


def log_commits(base, head, cwd=None):
    """-> oldest first: [{sha, subject, package, files, docs_only}]"""
    out = git('log', '--reverse', '--format=%H%x1f%s', '%s..%s' % (base, head), cwd=cwd).stdout.strip().splitlines()
    commits = []
    for line in out:
        sha, subject = line.split('\x1f', 1)
        files = git('diff-tree', '--no-commit-id', '--name-only', '-r', '--root', sha, cwd=cwd).stdout.split()
        commits.append(dict(sha=sha, short=sha[:7], subject=subject, package=package_of(subject), files=files, docs_only=docs_only(files)))
    return commits


def report_commits(args):
    commits = log_commits(args.base, args.head)
    packages = {}
    for c in commits:
        key = c['package'] or 'OTHER'
        entry = packages.setdefault(key, dict(commits=0, code_commits=0, docs_commits=0, files=set()))
        entry['commits'] += 1
        entry['docs_commits' if c['docs_only'] else 'code_commits'] += 1
        entry['files'].update(c['files'])
    summary = {k: dict(commits=v['commits'], code_commits=v['code_commits'], docs_commits=v['docs_commits'], files=len(v['files'])) for k, v in sorted(packages.items())}
    result = dict(base=args.base, head=args.head, base_sha=git('rev-parse', args.base).stdout.strip(), head_sha=git('rev-parse', args.head).stdout.strip(), count=len(commits),
                  without_package=[c['short'] for c in commits if not c['package']], packages=summary,
                  commits=[{k: c[k] for k in ('short', 'subject', 'package', 'docs_only')} | dict(files=len(c['files'])) for c in commits])
    write(args.out, result)
    print('%d commits, %d packages' % (len(commits), len(summary)))
    return 0


def report_ownership(args):
    changed = git('diff', '--name-status', '--no-renames', args.base, args.head).stdout.strip().splitlines()
    commits = log_commits(args.base, args.head)
    touched_by = {}
    for c in commits:
        for f in c['files']:
            touched_by.setdefault(f, []).append(c['short'])
    counts, not_ours, files = {}, [], []
    for line in changed:
        status, path = line.split('\t', 1)
        row, owner, area = classify(path)
        key = '%s%s' % (owner, '' if row is None else ' (row %d)' % row)
        counts[key] = counts.get(key, 0) + 1
        files.append(dict(path=path, status=status, owner=owner, row=row, commits=len(touched_by.get(path, []))))
        if owner in NOT_OURS:
            not_ours.append(dict(path=path, status=status, owner=owner, row=row, area=area, commits=touched_by.get(path, [])))
    game_project = git('diff', '--quiet', args.base, args.head, '--', 'game.project', check=False).returncode == 0
    result = dict(base=args.base, head=args.head, files_changed=len(changed), counts=dict(sorted(counts.items())), game_project_unchanged=game_project,
                  not_owned=sorted(not_ours, key=lambda x: (x['owner'], x['path'])), files=sorted(files, key=lambda x: x['path']))
    write(args.out, result)
    print('%d files changed; game.project unchanged: %s; files in areas the sprint does not own: %d' % (len(changed), game_project, len(not_ours)))
    return 0


# ---- rollback probe -----------------------------------------------------------------------------------------------------------------------------------------------------------------

def tree_of(rev, cwd):
    return git('rev-parse', rev + '^{tree}', cwd=cwd).stdout.strip()


def reset_clean(cwd):
    git('revert', '--abort', cwd=cwd, check=False)
    git('reset', '--hard', '-q', cwd=cwd)
    git('clean', '-fdq', cwd=cwd)


def try_revert(shas_newest_first, cwd):
    """Revert the commits in the given order in ONE call (the sequencer keeps the staged result between them), without committing. -> (ok, conflicted files, tree of the result).
    The working tree and the index are reset afterwards."""
    result = git('revert', '--no-commit', *shas_newest_first, cwd=cwd, check=False)
    ok = result.returncode == 0
    conflicts = [] if ok else git('diff', '--name-only', '--diff-filter=U', cwd=cwd, check=False).stdout.split()
    tree = None
    if ok:
        git('add', '-A', cwd=cwd)
        tree = git('write-tree', cwd=cwd).stdout.strip()
    reset_clean(cwd)
    return ok, conflicts, tree


def try_reverse_apply(shas_newest_first, cwd, paths):
    """Reverse-apply the parts of the commits that touch `paths`, newest first, as plain patches (no 3-way merge: a patch that no longer fits IS the conflict). The working tree is reset afterwards.
    -> (ok, failed {commit, files} or None, number of non-empty patches)"""
    failed, patches = None, 0
    for sha in shas_newest_first:
        diff = git('diff', '--binary', sha + '^', sha, '--', *paths, cwd=cwd).stdout
        if not diff.strip():
            continue
        patches += 1
        result = subprocess.run(['git', 'apply', '-R', '--index', '--whitespace=nowarn', '-'], cwd=cwd or ROOT, input=diff, capture_output=True, text=True)
        if result.returncode != 0:
            failed = dict(commit=sha[:7], files=sorted(set(re.findall(r'^diff --git a/(\S+) b/', diff, re.M))))
            break
    reset_clean(cwd)
    return failed is None, failed, patches


def probe(base, head, scratch, source=None, runtime_paths=RUNTIME_PATHS):
    """The whole rollback probe against a repository (default: this one), in a scratch clone. -> dict"""
    source = source or ROOT
    env = dict(os.environ, GIT_AUTHOR_NAME='rollback-probe', GIT_AUTHOR_EMAIL='probe@invalid', GIT_COMMITTER_NAME='rollback-probe', GIT_COMMITTER_EMAIL='probe@invalid')
    clone = Path(scratch) / 'clone'
    git('clone', '--quiet', '--local', '--no-hardlinks', '--no-checkout', str(source), str(clone))
    # (signing is switched off in THIS scratch clone only: the probe's merge and revert commits must not ask for a key; the repository it reads keeps its configuration)
    for key, value in (('user.name', 'rollback-probe'), ('user.email', 'probe@invalid'), ('core.autocrlf', 'false'), ('advice.detachedHead', 'false'), ('commit.gpgsign', 'false'), ('tag.gpgsign', 'false')):
        git('config', key, value, cwd=clone)
    head_sha = git('rev-parse', head, cwd=source).stdout.strip()
    base_sha = git('rev-parse', base, cwd=source).stdout.strip()
    git('checkout', '--quiet', '--detach', head_sha, cwd=clone)
    commits = log_commits(base_sha, head_sha, cwd=clone)
    newest_first = [c['sha'] for c in reversed(commits)]
    result: dict = dict(base_sha=base_sha, head_sha=head_sha, commits=len(commits), scratch='a separate clone in a temporary directory (no branch, no worktree in the repository)')

    # 1 full: every commit, newest first, must give exactly the tree of the base
    ok, conflicts, tree = try_revert(newest_first, clone)
    result['full'] = dict(applies=ok, equals_base_tree=bool(ok and tree == tree_of(base_sha, clone)), conflicts=conflicts)

    # 2 merge: a no-ff merge into the base, then revert of the merge commit
    git('checkout', '--quiet', '--detach', base_sha, cwd=clone)
    merged = git('merge', '--no-ff', '--no-edit', '-m', 'probe merge', head_sha, cwd=clone, check=False, env=env)
    if merged.returncode == 0:
        merge_sha = git('rev-parse', 'HEAD', cwd=clone).stdout.strip()
        reverted = git('revert', '--no-edit', '-m', '1', merge_sha, cwd=clone, check=False, env=env)
        result['merge'] = dict(merge_applies=True, revert_applies=reverted.returncode == 0,
                               equals_base_tree=bool(reverted.returncode == 0 and tree_of('HEAD', clone) == tree_of(base_sha, clone)))
    else:
        result['merge'] = dict(merge_applies=False, detail=(merged.stdout + merged.stderr).strip()[:300])
    reset_clean(clone)
    git('checkout', '--quiet', '--detach', head_sha, cwd=clone)

    # 3 single: each commit alone
    singles = []
    for c in commits:
        ok, conflicts, _ = try_revert([c['sha']], clone)
        singles.append(dict(short=c['short'], package=c['package'], docs_only=c['docs_only'], applies=ok, conflicts=conflicts))
    result['single'] = dict(applies=sum(1 for s in singles if s['applies']), conflicts=sum(1 for s in singles if not s['applies']),
                            code_applies=sum(1 for s in singles if s['applies'] and not s['docs_only']), code_conflicts=sum(1 for s in singles if not s['applies'] and not s['docs_only']),
                            docs_applies=sum(1 for s in singles if s['applies'] and s['docs_only']), docs_conflicts=sum(1 for s in singles if not s['applies'] and s['docs_only']), commits=singles)

    # 4 package: the non-docs commits of each package, newest first; on a conflict add the later non-docs commits that touch the conflicting files, until it applies
    position = {c['sha']: i for i, c in enumerate(commits)}
    by_package = {}
    for c in commits:
        if c['package'] and not c['docs_only']:
            by_package.setdefault(c['package'], []).append(c)
    packages = {}
    for package, group in sorted(by_package.items()):
        own = {c['sha'] for c in group}
        chosen = set(own)
        alone = None
        while True:
            ordered = sorted((c for c in commits if c['sha'] in chosen), key=lambda c: -position[c['sha']])
            ok, conflicts, _ = try_revert([c['sha'] for c in ordered], clone)
            if alone is None:
                alone = dict(applies=ok, conflicts=conflicts)            # the package's own non-docs commits ALONE, before anything is taken along
            if ok:
                break
            first = min(position[s] for s in chosen)
            extra = {c['sha'] for c in commits[first:] if c['sha'] not in chosen and not c['docs_only'] and set(c['files']) & set(conflicts)}
            if not extra:
                break
            chosen |= extra
        along = sorted({c['package'] for c in commits if c['sha'] in chosen - own and c['package']})
        rt_ok, rt_failed, rt_patches = try_reverse_apply([c['sha'] for c in sorted(group, key=lambda c: -position[c['sha']])], clone, runtime_paths)
        packages[package] = dict(runtime=dict(applies=rt_ok, patches=rt_patches, failed=rt_failed), alone=alone, applies=ok, own_commits=len(own), takes_along=along, takes_along_commits=len(chosen - own), conflicts=[] if ok else conflicts, commits=[c['short'] for c in ordered])
    result['package'] = packages

    # 5 suffix: a package TOGETHER WITH everything built after it (every commit from the head down to the package's first commit, docs included), newest first. The stack discipline makes this
    #   exact: the result must be the tree of the commit just before the package's first commit
    first_of = {}
    for i, c in enumerate(commits):
        if c['package'] and c['package'] not in first_of:
            first_of[c['package']] = i
    suffix = {}
    for package, i in sorted(first_of.items(), key=lambda kv: kv[1]):
        parent = base_sha if i == 0 else commits[i - 1]['sha']
        ok, conflicts, tree = try_revert([c['sha'] for c in reversed(commits[i:])], clone)
        suffix[package] = dict(first=commits[i]['short'], commits_reverted=len(commits) - i, applies=ok, equals_state_before=bool(ok and tree == tree_of(parent, clone)), state_before=parent[:7], conflicts=conflicts)
    result['suffix'] = suffix
    git('checkout', '--quiet', '--detach', head_sha, cwd=clone)
    return result


def report_rollback(args):
    keep = bool(args.scratch)
    scratch = Path(args.scratch) if keep else Path(tempfile.mkdtemp(prefix='vfx-rollback-'))
    scratch.mkdir(parents=True, exist_ok=True)
    try:
        result = probe(args.base, args.head, scratch)
    finally:
        if not keep:
            shutil.rmtree(scratch, ignore_errors=True)
    write(args.out, result)
    s = result['single']
    print('full revert applies: %s, tree equals base: %s | merge revert equals base: %s | single: %d clean, %d conflict (code: %d clean, %d conflict) | packages: %d, of them %d need another package along' % (
        result['full']['applies'], result['full']['equals_base_tree'], result.get('merge', {}).get('equals_base_tree'), s['applies'], s['conflicts'], s['code_applies'], s['code_conflicts'],
        len(result['package']), sum(1 for p in result['package'].values() if p.get('takes_along'))) + ' | suffix ladder: %d of %d exact' % (sum(1 for v in result['suffix'].values() if v['equals_state_before']), len(result['suffix'])))
    return 0 if result['full']['equals_base_tree'] and result.get('merge', {}).get('equals_base_tree') and all(v['equals_state_before'] for v in result['suffix'].values()) else 1


def write(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name, fn in (('commits', report_commits), ('ownership', report_ownership), ('rollback', report_rollback)):
        p = sub.add_parser(name)
        p.add_argument('--out', required=True)
        p.add_argument('--base', default='main')
        p.add_argument('--head', default='HEAD')
        if name == 'rollback':
            p.add_argument('--scratch')
        p.set_defaults(fn=fn)
    args = parser.parse_args()
    return args.fn(args)


if __name__ == '__main__':
    sys.exit(main())
