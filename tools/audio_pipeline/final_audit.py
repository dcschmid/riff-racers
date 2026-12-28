#!/usr/bin/env python3
"""S4-40: the closing audit of Sprint 4. Everything here is read from git and from the repository's own records; nothing is estimated and nothing is changed (the rollback test works in a scratch clone).

  final_audit.py commits  [--out FILE]     the commits of the sprint per package (hashes, files, lines): the table the rollback and the final report are built from
  final_audit.py freeze   [--out FILE]     the freeze proof of 00-scope-and-safety.md section 5 with every hit assigned to a named exception (or reported as a violation)
  final_audit.py assets   [--out FILE] [--licenses FILE]
                                           every runtime sound (audio-runtime-manifest.csv): hash against the manifest, origin, model version, licence row and stage, permitted use,
                                           listening approval; and the verdict that follows (a claim of PASS is refused for REVIEW/BLOCKED licences and for sounds nobody heard)
  final_audit.py rollback [--out FILE] [--work DIR]
                                           per package and for the whole sprint: revert the commits in a scratch clone, WITHOUT a working tree (git merge-tree), and report conflicts
  final_audit.py all [--dir DIR]           the four reports into docs/engineering/audio-sprint-4/final/

The base of the sprint is `118b04c` (Sprint 3, `demo`). Run with the QA interpreter or plain python3 (standard library only).
"""
import argparse
import csv
import fnmatch
import hashlib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / 'docs/engineering/audio-sprint-4'
BASE = '118b04c'
RUNTIME_MANIFEST = DOCS / 'audio-runtime-manifest.csv'
APPROVED = DOCS / 'approved-assets.csv'
INVENTORY = DOCS / 'audio-inventory.csv'
LICENSE_MATRIX = DOCS / 'license-matrix.csv'
LISTENING = DOCS / 'listening-approvals.json'
KERB = DOCS / 'kerb-candidates.json'
SCOPE = DOCS / '00-scope-and-safety.md'

# commits whose subject does not begin with `S4-NN`: the package they belong to (named by what the commit says)
OVERRIDE = {'202727e2': 'S4-21', '1a3ce5da': 'S4-21', 'c22a0945': 'S4-18', '509d2886': 'S4-16'}
PACKAGE = re.compile(r'^S4-(\d\d)\b')
# the dependencies of the package files (README of the package set, column "Abhängigkeiten"): what a revert of one package leaves standing
DEPENDS = {
    'S4-01': [], 'S4-02': ['S4-01'], 'S4-03': ['S4-01', 'S4-02'], 'S4-04': ['S4-01'], 'S4-05': ['S4-02', 'S4-04'], 'S4-06': ['S4-04', 'S4-05'], 'S4-07': ['S4-05', 'S4-06'],
    'S4-08': ['S4-02', 'S4-04', 'S4-05', 'S4-06'], 'S4-09': ['S4-07', 'S4-08'], 'S4-10': ['S4-02'], 'S4-11': ['S4-09', 'S4-10'], 'S4-12': ['S4-11'], 'S4-13': ['S4-10'],
    'S4-14': ['S4-11', 'S4-13'], 'S4-15': ['S4-13', 'S4-14'], 'S4-16': ['S4-02', 'S4-09', 'S4-10'], 'S4-17': ['S4-16'], 'S4-18': ['S4-09', 'S4-10'], 'S4-19': ['S4-09', 'S4-10'],
    'S4-20': ['S4-02', 'S4-09'], 'S4-21': ['S4-20', 'S4-14', 'S4-34'], 'S4-22': ['S4-09', 'S4-16'], 'S4-23': ['S4-09', 'S4-16', 'S4-19'], 'S4-24': ['S4-09', 'S4-13', 'S4-16'],
    'S4-25': ['S4-09', 'S4-16', 'S4-19'], 'S4-26': ['S4-09', 'S4-16', 'S4-17'], 'S4-27': ['S4-22', 'S4-23', 'S4-24', 'S4-25', 'S4-26'], 'S4-28': ['S4-02', 'S4-09'],
    'S4-29': ['S4-08', 'S4-09', 'S4-28'], 'S4-30': ['S4-15', 'S4-28', 'S4-34'], 'S4-31': ['S4-09', 'S4-28'], 'S4-32': ['S4-09', 'S4-02'], 'S4-33': ['S4-02', 'S4-14'],
    'S4-34': ['S4-15', 'S4-17', 'S4-19', 'S4-33'], 'S4-35': ['S4-33', 'S4-34', 'S4-32'], 'S4-36': ['S4-09', 'S4-33'], 'S4-37': ['S4-15', 'S4-21', 'S4-27', 'S4-31', 'S4-32', 'S4-36'],
    'S4-38': ['S4-03', 'S4-37'], 'S4-39': ['S4-03', 'S4-37', 'S4-38'], 'S4-40': ['S4-09', 'S4-21', 'S4-27', 'S4-29', 'S4-30', 'S4-31', 'S4-32', 'S4-33', 'S4-34', 'S4-35', 'S4-36', 'S4-37', 'S4-38', 'S4-39'],
}

# the named exceptions of the freeze proof (00-scope-and-safety.md section 7): path patterns -> the exception that allows them
EXCEPTIONS = [
    ('S4-E1', 'game/content/credits.json game/content/credits.lua'),
    ('S4-E2', 'THIRD_PARTY_NOTICES.txt assets/licenses/registry.json game/main/main.collection game/main/race_*.collection game/app/app.collection tests/credits_ui.lua'),
    ('S4-E3', 'game/content/racers.json game/content/racers.lua'),
    ('S4-E4', 'game/core/rewind/audio.lua'),
    ('S4-E5', 'game/core/racers/pit_service.lua'),
    ('S4-E6', 'game/app/race_options.lua'),
    ('S4-E7', 'game/core/preferences/schema.lua game/app/settings_probe.lua tools/validation/settings_save_probe.py'),
    ('S4-31 hooks', 'game/app/flow.lua game/app/results_flow.lua game/ui/results/cues.lua game/ui/championship/finish.lua game/ui/championship/ceremony.lua'),
    ('S4-32 four lines', 'game/ui/championship/audio.lua game/ui/common/commands.lua game/app/pause_flow.lua game/ui/championship/finish.lua'),
    ('A-13', 'game.project'),
    ('S4 test data (the regex of section 5 does not list these fixtures)', 'tests/fixtures/audio_*.json tests/fixtures/audio_lifecycle/*.jsonl tests/fixtures/music_duck_*.csv'),
]
# paths of the last two commands of section 5 that must be empty, and the exceptions that may appear there
PROTECTED = ['game.project', 'game/render', 'native', 'game/core/audio/presentation.lua', 'tools/defold', 'tools/defold-version.json', 'tools/riff_capacity/limits.json']
GAMEPLAY = ['game/core/ai', 'game/core/kart', 'game/core/pit', 'game/core/weather', 'game/core/championship', 'game/core/rewind', 'game/core/race', 'game/core/scoring', 'game/core/progression',
            'game/core/groove', 'game/core/remix', 'game/core/track', 'game/core/camera', 'game/core/input', 'game/core/coop', 'game/core/results', 'game/core/reactions', 'game/main/runtime.lua',
            'game/main/rewind.lua']
PROTECTED_ALLOWED = {'game.project': 'A-13', 'game/core/rewind/audio.lua': 'S4-E4'}


def git(*args, cwd=ROOT, check=True):
    r = subprocess.run(['git', *args], cwd=cwd, capture_output=True, text=True)
    if check and r.returncode != 0:
        raise RuntimeError('git %s: %s' % (' '.join(args), r.stderr.strip()))
    return r


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


# ---- commits -------------------------------------------------------------------------------------------------------------------------
def package_of(short, subject):
    """`S4-NN` of a commit: from its subject, or from OVERRIDE for the few commits whose subject names an approval (A-18, A-19, S4-E4, the listening samples)."""
    if short[:8] in OVERRIDE:
        return OVERRIDE[short[:8]]
    m = PACKAGE.match(subject)
    return 'S4-' + m.group(1) if m else None


def read_log(base=BASE, head='HEAD'):
    """[(sha, short, date, subject, [(added, deleted, path)])] oldest first."""
    out = git('log', '--reverse', '--numstat', '--format=@@%H|%h|%ad|%s', '--date=short', '%s..%s' % (base, head)).stdout
    commits = []
    for line in out.splitlines():
        if line.startswith('@@'):
            sha, short, date, subject = line[2:].split('|', 3)
            commits.append((sha, short, date, subject, []))
        elif line.strip() and commits:
            a, d, p = line.split('\t', 2)
            commits[-1][4].append((0 if a == '-' else int(a), 0 if d == '-' else int(d), p))
    return commits


def commits_by_package(commits):
    """{package: [commit, ...]} oldest first; a commit with no package is reported under `None` (the audit refuses it)."""
    out = {}
    for c in commits:
        out.setdefault(package_of(c[1], c[3]), []).append(c)
    return out


def commit_rows(commits):
    rows = []
    for pkg, items in sorted(commits_by_package(commits).items(), key=lambda kv: kv[0] or 'zz'):
        files = {p for c in items for _, _, p in c[4]}
        rows.append({
            'package': pkg or 'UNASSIGNED', 'commits': len(items), 'first_date': items[0][2], 'last_date': items[-1][2],
            'hashes': ' '.join(c[1] for c in items), 'files_touched': len(files),
            'lines_added': sum(a for c in items for a, _, _ in c[4]), 'lines_deleted': sum(d for c in items for _, d, _ in c[4]),
            'game_or_tool_files': len([p for p in files if p.startswith(('game/', 'tools/', 'tests/'))]),
            'audio_asset_files': len([p for p in files if p.startswith('assets/audio/')]), 'doc_files': len([p for p in files if p.startswith('docs/')]),
            'subjects': ' | '.join(c[3][:70] for c in items[:2]) + (' | ...' if len(items) > 2 else ''),
        })
    return rows


# ---- freeze --------------------------------------------------------------------------------------------------------------------------
def scope_regex(text=None):
    """The regular expression of the first freeze command in 00-scope-and-safety.md section 5 (the proof's single source)."""
    text = text if text is not None else SCOPE.read_text()
    m = re.search(r"grep -v -E '(.*?)'\n", text)
    if not m:
        raise RuntimeError('the freeze regex of 00-scope-and-safety.md section 5 was not found')
    return re.compile(m.group(1))


def exception_of(path):
    """Every named exception that allows `path` (a file can sit under two, e.g. finish.lua under S4-31 and S4-32)."""
    return [name for name, patterns in EXCEPTIONS if any(fnmatch.fnmatch(path, pat) for pat in patterns.split())]


def freeze_audit(names, regex, protected_hits=None, gameplay_hits=None):
    """names: the files that differ from the sprint base. Returns the report: outside = files outside the S4 paths, each with its exceptions; violations = those with none."""
    outside = sorted(n for n in names if not regex.search(n))
    rows = [{'path': p, 'exceptions': exception_of(p)} for p in outside]
    violations = [r['path'] for r in rows if not r['exceptions']]
    prot = [{'path': p, 'allowed_by': PROTECTED_ALLOWED.get(p)} for p in sorted(protected_hits or [])]
    game = [{'path': p, 'allowed_by': PROTECTED_ALLOWED.get(p)} for p in sorted(gameplay_hits or [])]
    bad = [r['path'] for r in prot + game if not r['allowed_by']]
    return {'files_changed_total': len(names), 'outside_s4_paths': len(outside), 'rows': rows, 'violations': violations, 'protected_paths_changed': prot, 'gameplay_paths_changed': game,
            'protected_or_gameplay_violations': bad, 'ok': not violations and not bad}


def game_project_diff(end='HEAD'):
    """The lines `game.project` gained or lost between the base and `end` (default HEAD): the approval A-13 allows exactly one line for Sprint 4."""
    diff = git('diff', '-U0', BASE, end, '--', 'game.project').stdout
    return [l for l in diff.splitlines() if l[:1] in '+-' and not l.startswith(('+++', '---'))]


def cmd_freeze(args):
    names = [n for n in git('diff', '--name-only', BASE, 'HEAD').stdout.split('\n') if n]
    prot = [n for n in git('diff', '--name-only', BASE, 'HEAD', '--', *PROTECTED).stdout.split('\n') if n]
    game = [n for n in git('diff', '--name-only', BASE, 'HEAD', '--', *GAMEPLAY).stdout.split('\n') if n]
    report = freeze_audit(names, scope_regex(), prot, game)
    report['base'] = BASE
    report['head'] = git('rev-parse', 'HEAD').stdout.strip()
    report['game_project_diff'] = game_project_diff()
    report['game_project_ok'] = report['game_project_diff'] == ['+max_sound_data = 160']
    report['ok'] = report['ok'] and report['game_project_ok']
    write_json(args.out, report)
    print('%d files changed, %d outside the S4 paths, %d without a named exception, game.project diff %s -> %s' % (
        report['files_changed_total'], report['outside_s4_paths'], len(report['violations']), report['game_project_diff'], 'OK' if report['ok'] else 'VIOLATION'))
    return 0 if report['ok'] else 1


# ---- assets and licences -------------------------------------------------------------------------------------------------------------
def read_csv(path):
    with open(path, newline='') as f:
        return list(csv.DictReader(f))


def music_index():
    """{runtime ogg path: its master in game/content/audio/music.json} (the master carries review_status and the note of who decided what)."""
    manifest = json.loads((ROOT / 'assets/audio/processed/music/manifest.json').read_text())
    masters = {m['source']: m for m in json.loads((ROOT / 'game/content/audio/music.json').read_text())['masters'].values()}
    return {ogg: masters[v['source']] for ogg, v in manifest.items() if v['source'] in masters}


def riff_index():
    """{runtime ogg path: recipe} of the sounds computed by the project's own synthesiser (SOUND-01, riff_voices.py); `layers` names the recorded CC0 parts a voice mixes in."""
    return {r['output'][:-4] + '.ogg': r for r in json.loads((ROOT / 'assets/audio/recipes.json').read_text()) if r.get('synth') == 'riff'}


def license_rule(source, inv, approved, music=None, riff=None):
    """(licence row id, model/generator string, how the rule got there) for one runtime sound. The rules mirror license-matrix.csv; a sound that fits no rule is UNKNOWN (and the audit says so)."""
    if source in approved:
        a = approved[source]
        gen = a['generator_or_recording'] or ''
        return a['license_ref'], gen, 'approved-assets.csv'
    if source.endswith(('worlds/iron_chorus/grate_hiss.ogg', 'worlds/iron_chorus/grate_warm.ogg', 'kart/grate_sizzle.ogg')):
        return 'L38', 'recipes.json cut of Freesound 436470 (Sprint 6 I01-T10, the Hot Grates)', 'recipes.json + registry.json pack audio-grate-436470'
    if source.endswith(('metal_world_1/gust_rise.ogg', 'metal_world_1/gust_blow.ogg')):
        return 'L39', 'riff_voices.py cut of Freesound 876000 and 573194 (Sprint 6 F05-T10, the Ice Bridge Winds)', 'recipes.json synth riff + registry.json packs audio-gust-876000, audio-gust-573194'
    if riff and source in riff:
        parts = sorted({l['source'].rsplit('/', 1)[-1] for l in riff[source].get('layers', [])})
        return 'L34', 'riff_voices.py %s' % riff[source]['voice'], 'recipes.json synth riff: computed by the project' + (', with CC0 parts of ' + ', '.join(parts) if parts else '')
    if source.endswith('kart/drift/surface_kerb.ogg'):
        return 'L37', 'recipe kerb_rumble (kerb-candidates.json): Freesound 62652 + a grain of Kenney Impact Sounds (L32)', 'kerb-candidates.json + registry.json pack audio-kerb-62652'
    row = inv.get(source)
    if row is None and music and source in music:
        return 'L20', 'ACE-Step via GAF: ' + music[source].get('title', '')[:60], 'music.json master + registry.json pack (ACE-Step, LicenseRef-Project-Generated)'
    if row is None:
        return None, '', 'no record'
    pack, gen = row['creator_pack'], row['generator']
    if gen.startswith('sa3.cpp'):
        return 'L21', gen, 'inventory: generated with Stable Audio 3'
    if gen.startswith('acestep.cpp'):
        return 'L20', gen, 'inventory: generated with ACE-Step'
    if 'Racing car engine sound loops' in pack:
        return 'L30', '', 'inventory: pack "%s"' % pack[:40]
    if 'Karting' in pack or 'Mechanical Sounds' in pack or 'industrial steam' in pack or 'AF Crowd Cheer' in pack:
        return 'L31', '', 'inventory: CC0 pack "%s"' % pack[:40]
    if pack in ('ui-audio', 'Project contributors') or pack.startswith('project DSP recipe'):
        return 'L34', '', 'inventory: own work "%s"' % pack[:40]
    return None, gen, 'inventory: pack "%s" fits no rule' % pack[:40]


def ear_status(source, approved, inv, kerb_ok, music=None, riff=None):
    """What a person heard of this sound. `released` = in the game before Sprint 4 (the owner's own build, no Sprint-4 verdict needed). Nothing here is the model's hearing."""
    if source in approved:
        return 'owner approved ' + approved[source]['listening_approval'][:60]
    master = (music or {}).get(source)
    if master and master.get('review_status') == 'provisional' and 'BEFORE the owner has listened' in master.get('review_note', ''):
        return 'provisional: built in on the owner\'s instruction BEFORE he listened (music.json review_note); not heard'
    if master and master.get('review_status') == 'reviewed':
        return 'owner approved (music.json reviewed)'
    if riff and source in riff:
        name = riff[source]['approved_from']['set']; given = [a for a in json.loads(LISTENING.read_text())['approvals'] if name in a['scope']]
        if given and given[0].get('status') == 'provisional':
            return 'provisional: built in on the owner\'s order of %s, hearing not confirmed (listening-approvals.json, set %s)' % (given[0]['date'], name)
        return 'owner approved %s (listening-approvals.json, set %s)' % (given[0]['date'], name) if given else 'not heard: the owner has not chosen yet (set %s)' % name
    if source.endswith('surface_kerb.ogg'):
        return 'owner approved, provisional (kerb-candidates.json: owner_approved_provisional)' if kerb_ok else 'not heard'
    row = inv.get(source)
    if row and row['review_status'].startswith('provisional'):
        return 'provisional: ' + row['review_status'][:50]
    if row and row['review_status'].startswith('converted'):
        return 'released before Sprint 4 (human comparison at conversion)'
    return 'no review record'


LICENSE_TEXT = {
    'L20': ['docs/audio-production/licenses/ace-step-MIT.txt', 'docs/audio-production/licenses/GENERATED_OUTPUTS.md'], 'L21': ['docs/audio-production/licenses/stable-audio-community.txt'],
    'L30': ['assets/audio/licenses/CC0-1.0.txt'], 'L31': ['assets/audio/licenses/CC0-1.0.txt'], 'L32': ['assets/audio/licenses/kenney-impact.txt'], 'L34': ['assets/audio/licenses/CC0-1.0.txt'],
    'L36': ['assets/audio/licenses/CC0-1.0.txt'], 'L37': ['assets/audio/licenses/CC0-1.0.txt'], 'L38': ['assets/audio/licenses/CC0-1.0.txt'], 'L39': ['assets/audio/licenses/CC0-1.0.txt'],
}


def license_text_present(lic):
    """The licence text the row relies on lies in the repository (a path list per row); an empty answer means the text is NOT in the repository."""
    files = LICENSE_TEXT.get(lic, [])
    return bool(files) and all((ROOT / f).is_file() for f in files)


def asset_verdict(stage, ear, hash_ok, known, text_ok=True):
    """Why a sound may not be called PASS: licence not CLEAR, nobody listened, hash drift, unknown origin."""
    reasons = []
    if not known:
        reasons.append('origin unknown')
    elif stage != 'CLEAR':
        reasons.append('licence %s' % stage)
    if not hash_ok:
        reasons.append('hash differs from the manifest')
    if not text_ok:
        reasons.append('licence text not in the repository')
    if ear.startswith('no review'):
        reasons.append('no review record (released before Sprint 4)')
    elif ear.startswith('provisional'):
        reasons.append('not heard / provisional')
    elif 'provisional' in ear:
        reasons.append('listening provisional')
    return ('PARTIAL: ' + '; '.join(reasons)) if reasons else 'PASS'


def audit_assets():
    manifest = read_csv(RUNTIME_MANIFEST)
    inv = {r['path']: r for r in read_csv(INVENTORY)}
    approved = {r['runtime_file']: r for r in read_csv(APPROVED)}
    matrix = {r['id']: r for r in read_csv(LICENSE_MATRIX)}
    kerb = json.loads(KERB.read_text()) if KERB.exists() else {}
    kerb_ok = kerb.get('candidates', {}).get('kerb_rumble', {}).get('listening') == 'owner_approved_provisional'
    music, riff = music_index(), riff_index()
    base_files = set(git('ls-tree', '-r', '--name-only', BASE, '--', 'assets/audio', 'assets/processed').stdout.split('\n'))
    rows = []
    for m in manifest:
        src = m['source_path']
        lic, gen, how = license_rule(src, inv, approved, music, riff)
        stage = matrix[lic]['status'] if lic in matrix else 'UNKNOWN'
        if src in approved and approved[src]['license_stage']:
            stage = approved[src]['license_stage']
        path = ROOT / src
        actual = sha256_file(path) if path.exists() else ''
        ear = ear_status(src, approved, inv, kerb_ok, music, riff)
        rows.append({
            'bundle_path': m['bundle_path'], 'source_path': src, 'class': m['class'], 'codec': m['codec'], 'duration_s': m['duration_s'],
            'in_base': 'yes' if src in base_files else 'no (added by Sprint 4)', 'sha256': actual, 'hash_matches_manifest': 'yes' if actual == m['source_sha256'] else 'NO',
            'licence_row': lic or 'UNKNOWN', 'licence_stage': stage, 'licence': (matrix[lic]['license'][:70] if lic in matrix else ''), 'commercial_use': (matrix[lic]['commercial_use'][:40] if lic in matrix else ''),
            'model_or_recording': gen[:80], 'rule': how, 'listening': ear,
            'licence_text_in_repo': 'yes' if license_text_present(lic) else 'NO', 'verdict': asset_verdict(stage, ear, actual == m['source_sha256'], lic is not None, license_text_present(lic)),
        })
    return rows


def licence_summary(rows):
    out = {'files': len(rows), 'by_stage': {}, 'by_row': {}, 'by_verdict': {}, 'hash_mismatch': [r['source_path'] for r in rows if r['hash_matches_manifest'] != 'yes'],
           'unknown_origin': [r['source_path'] for r in rows if r['licence_row'] == 'UNKNOWN'], 'added_by_sprint4': len([r for r in rows if r['in_base'] != 'yes'])}
    for r in rows:
        out['by_stage'][r['licence_stage']] = out['by_stage'].get(r['licence_stage'], 0) + 1
        out['by_row'][r['licence_row']] = out['by_row'].get(r['licence_row'], 0) + 1
        v = r['verdict'].split(':')[0]
        out['by_verdict'][v] = out['by_verdict'].get(v, 0) + 1
    out['not_clear'] = sorted({(r['licence_row'], r['licence_stage']) for r in rows if r['licence_stage'] != 'CLEAR'})
    return out


def sprint_changes_to_audio():
    """Every audio-relevant file the sprint added, changed or removed against the base (the asset list of the final report), and the proof that no released sound was altered."""
    rows = []
    for line in git('diff', '--name-status', BASE, 'HEAD', '--', 'assets/audio', 'game/content/audio').stdout.splitlines():
        status, path = line.split('\t', 1)
        rows.append({'status': status, 'path': path, 'bytes': (ROOT / path).stat().st_size if (ROOT / path).exists() else 0})
    released_changed = [r['path'] for r in rows if r['status'] != 'A' and r['path'].endswith(('.ogg', '.wav', '.mp3', '.flac'))]
    return rows, released_changed


def cmd_assets(args):
    rows = audit_assets()
    write_csv(args.out, rows)
    summary = licence_summary(rows)
    changes, released_changed = sprint_changes_to_audio()
    summary['audio_files_changed_or_removed_that_existed_before_the_sprint'] = released_changed
    summary['sprint_audio_changes'] = {'added': len([r for r in changes if r['status'] == 'A']), 'modified': len([r for r in changes if r['status'] == 'M']), 'deleted': len([r for r in changes if r['status'] == 'D'])}
    summary['changes'] = changes
    write_json(args.licenses, summary)
    print('%d runtime sounds: %s; verdicts %s; hash mismatches %d; unknown origin %d; released audio altered: %d' % (
        len(rows), summary['by_stage'], summary['by_verdict'], len(summary['hash_mismatch']), len(summary['unknown_origin']), len(released_changed)))
    return 0


# ---- rollback ------------------------------------------------------------------------------------------------------------------------
def conflicted_paths(output):
    """`git merge-tree --write-tree --name-only` prints the tree id, then the conflicted paths up to the first blank line, then the messages."""
    lines = output.split('\n')
    paths = []
    for line in lines[1:]:
        if not line:
            break
        paths.append(line)
    return paths


def revert_tree(work, start_commit, commits, carry=False):
    """Revert `commits` (a list of shas, any order) one after the other, newest first, on top of `start_commit`, without a working tree: git merge-tree per step
    (base = the commit, ours = the current state, theirs = the commit's parent), a synthetic commit per step to carry the state. Returns (tree, conflicts) where conflicts is [(sha, [paths])].
    carry=False stops at the first conflict (tree is None); carry=True goes on with the conflicted tree (its files hold conflict markers) and returns every conflict, so that the caller
    can tell a conflict in a document from one in code or assets."""
    cur = start_commit
    conflicts = []
    for sha in commits:
        r = git('merge-tree', '--write-tree', '--name-only', '--merge-base=' + sha, cur, sha + '^', cwd=work, check=False)
        if r.returncode == 1:
            conflicts.append((sha, conflicted_paths(r.stdout)))
            if not carry:
                return None, conflicts
        elif r.returncode != 0:
            raise RuntimeError('merge-tree failed: ' + r.stderr)
        tree = r.stdout.split('\n')[0].strip()
        cur = git('-c', 'user.name=audit', '-c', 'user.email=audit@example.invalid', 'commit-tree', tree, '-p', cur, '-m', 'revert ' + sha[:8], cwd=work).stdout.strip()
    return git('rev-parse', cur + '^{tree}', cwd=work).stdout.strip(), conflicts


DOC_PREFIX = 'docs/engineering/audio-sprint-4/'


def cmd_rollback(args):
    commits = read_log()
    by_pkg = commits_by_package(commits)
    work = Path(args.work or tempfile.mkdtemp(prefix='s440_roll_'))
    if not (work / '.git').exists():
        git('clone', '--shared', '--no-checkout', '--quiet', str(ROOT), str(work), cwd=ROOT.parent)
    head = git('rev-parse', 'HEAD').stdout.strip()
    git('fetch', '--quiet', str(ROOT), 'HEAD', cwd=work, check=False)
    head_tree = git('rev-parse', head + '^{tree}', cwd=work).stdout.strip()
    base_tree = git('rev-parse', BASE + '^{tree}', cwd=work).stdout.strip()
    results = []
    for pkg in sorted(k for k in by_pkg if k):
        shas = [c[0] for c in reversed(by_pkg[pkg])]
        tree, conflicts = revert_tree(work, head, shas, carry=True)
        row = {'package': pkg, 'commits': [c[1] for c in by_pkg[pkg]], 'depends_on': DEPENDS.get(pkg, []), 'dependents_still_standing': sorted(p for p, d in DEPENDS.items() if pkg in d and p in by_pkg and p != pkg)}
        changed = [c for c in git('diff', '--name-only', head_tree, tree, cwd=work).stdout.split('\n') if c]
        files = sorted({f for _, fs in conflicts for f in fs})
        outside = [f for f in files if not f.startswith(DOC_PREFIX)]
        row['files_changed_by_the_revert'] = len(changed)
        row['conflict_files'] = files
        row['conflicts_in_documents'] = len(files) - len(outside)
        row['conflicts_outside_documents'] = outside
        row['conflict_commits'] = [c[0][:8] for c in conflicts]
        row['textual_revert'] = 'clean' if not conflicts else ('conflict_documents_only' if not outside else 'conflict_code_or_assets')
        results.append(row)
    # the ladder: revert newest-first, one commit at a time, and compare each result with the real state before that commit (exact, or not)
    cur, ladder, broken = head, {}, False
    for c in reversed(commits):
        tree, conflicts = revert_tree(work, cur, [c[0]])
        broken = broken or tree is None
        exact = (tree is not None and git('rev-parse', c[0] + '^^{tree}', cwd=work).stdout.strip() == tree)
        ladder[c[0]] = exact and not broken
        if tree is None:
            break
        cur = git('-c', 'user.name=audit', '-c', 'user.email=audit@example.invalid', 'commit-tree', tree, '-p', cur, '-m', 'revert ' + c[1], cwd=work).stdout.strip()
    for r in results:
        first = next(c for c in commits if c[1] == r['commits'][0])
        r['rollback_to_before_this_package'] = {'revert_commits_newest_first': len([c for c in commits if commits.index(c) >= commits.index(first)]), 'first_commit': first[1], 'exact': ladder.get(first[0], False)}
    whole_tree, whole_conflicts = revert_tree(work, head, [c[0] for c in reversed(commits)], carry=True)
    whole = {'commits': len(commits), 'textual_revert': 'clean' if not whole_conflicts else 'CONFLICT'}
    if whole_tree is not None and not whole_conflicts:
        whole['tree_equals_base'] = whole_tree == base_tree
        diff = [p for p in git('diff', '--name-only', base_tree, whole_tree, cwd=work).stdout.split('\n') if p]
        whole['files_differing_from_base'] = len(diff)
        whole['examples'] = diff[:5]
    else:
        whole['conflict_commit'] = whole_conflicts[0][0][:8] if whole_conflicts else None
        whole['conflict_files'] = whole_conflicts[0][1] if whole_conflicts else []
    report = {'base': BASE, 'head': head, 'method': 'git merge-tree --write-tree per commit in a scratch clone without a working tree: a TEXTUAL test only, nothing is built or run',
              'unassigned_commits': [c[1] for c in by_pkg.get(None, [])], 'packages': results, 'whole_sprint': whole,
              'alternative_whole_sprint': 'git checkout %s -- <paths> (restores the files of the base) or: git reset --hard %s on the local-only branch' % (BASE, BASE)}
    write_json(args.out, report)
    clean = len([r for r in results if r['textual_revert'] == 'clean'])
    print('%d packages: %d revert cleanly (textually), %d conflict only in documents, %d conflict in code or assets; whole sprint: %s%s' % (len(results), clean, len([r for r in results if r['textual_revert'] == 'conflict_documents_only']), len([r for r in results if r['textual_revert'] == 'conflict_code_or_assets']), whole['textual_revert'], ' and equals the base' if whole.get('tree_equals_base') else ''))
    return 0


# ---- output --------------------------------------------------------------------------------------------------------------------------
def write_json(path, data):
    if path:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n')
    else:
        print(json.dumps(data, indent=1, ensure_ascii=False))


def write_csv(path, rows):
    if not rows:
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def cmd_commits(args):
    commits = read_log()
    rows = commit_rows(commits)
    write_csv(args.out, rows)
    print('%d commits in %d packages (unassigned: %d)' % (len(commits), len([r for r in rows if r['package'] != 'UNASSIGNED']), len([r for r in rows if r['package'] == 'UNASSIGNED'])))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    d = DOCS / 'final'
    for name in ('commits', 'freeze', 'assets', 'rollback'):
        p = sub.add_parser(name)
        p.add_argument('--out', default=str(d / {'commits': 'commits-by-package.csv', 'freeze': 'freeze-audit.json', 'assets': 'asset-list.csv', 'rollback': 'rollback-check.json'}[name]))
        if name == 'assets':
            p.add_argument('--licenses', default=str(d / 'license-audit.json'))
        if name == 'rollback':
            p.add_argument('--work')
    a = sub.add_parser('all')
    a.add_argument('--dir', default=str(d))
    args = parser.parse_args(argv)
    if args.cmd == 'all':
        rc = 0
        base = Path(args.dir)
        rc |= cmd_commits(argparse.Namespace(out=str(base / 'commits-by-package.csv')))
        rc |= cmd_freeze(argparse.Namespace(out=str(base / 'freeze-audit.json')))
        rc |= cmd_assets(argparse.Namespace(out=str(base / 'asset-list.csv'), licenses=str(base / 'license-audit.json')))
        rc |= cmd_rollback(argparse.Namespace(out=str(base / 'rollback-check.json'), work=None))
        return rc
    return {'commits': cmd_commits, 'freeze': cmd_freeze, 'assets': cmd_assets, 'rollback': cmd_rollback}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main())
