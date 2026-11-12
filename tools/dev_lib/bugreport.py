"""Bug report packages: bugreports/RR-BUG-NNNN/{recording.mp4, engine.log, events.json, environment.json, reproduction.md, checksums.sha256}.

A file exists only when real data stands behind it (no empty placeholders). The engine log is sanitised (home directory, host name,
secret-looking key=value pairs, e-mail addresses). Determinism is never claimed here: the report states the seed it was given and
whether the owner/tool classified the failure as reproducible or a single observation.
"""
import json
import re
import shutil
from pathlib import Path

from .common import ROOT, git, host_facts, sha256_file, utc_stamp, write_json

TAGS = ('RR_EV', 'RR_CTX', 'RR_REC', 'RR_DAP', 'RR_DEVTOOLS')
SECRET = re.compile(r'(?i)\b([\w.-]*(?:token|secret|passw(?:or)?d|api[_-]?key|authorization)[\w.-]*)\s*[=:]\s*\S+')
EMAIL = re.compile(r'[\w.+-]+@[\w-]+\.[\w.-]+')
HOST = re.compile(r'(Target listening with name: )\S+')


def sanitize(text):
    home = str(Path.home())
    text = text.replace(home, '~')
    text = re.sub(r'/home/[^/\s]+', '/home/<user>', text)
    text = HOST.sub(r'\1<host>', text)
    text = SECRET.sub(lambda m: m.group(1) + '=<redacted>', text)
    return EMAIL.sub('<email>', text)


def next_id(root):
    root.mkdir(parents=True, exist_ok=True)
    taken = [int(m.group(1)) for p in root.iterdir() if (m := re.fullmatch(r'RR-BUG-(\d{4})', p.name))]
    return 'RR-BUG-%04d' % (max(taken, default=0) + 1)


def parse_events(log_text):
    rows = []
    for number, line in enumerate(log_text.splitlines(), 1):
        for tag in TAGS:
            index = line.find(tag + ' ')
            if index >= 0:
                try:
                    rows.append({'log_line': number, 'tag': tag, **json.loads(line[index + len(tag) + 1:])})
                except ValueError:
                    rows.append({'log_line': number, 'tag': tag, 'unparsed': line[index:][:300]})
                break
    return rows


def problems(log_text):
    return [l for l in log_text.splitlines() if re.match(r'(ERROR|WARNING):', l) and 'SOCKET: Unknown result code 19' not in l]


def create(title, log_text, out_root=None, recording=None, launch_configs=(), steps=(), expected='', actual='', classification='single observation',
           seed=None, affected=(), status='open', profile=None, bug_id=None, window=None, recording_info=None):
    """Assemble one package and return its directory. `classification`: 'reproducible' | 'single observation' (never guessed)."""
    root = Path(out_root) if out_root else ROOT / 'bugreports'
    bug_id = bug_id or next_id(root)
    out = root / bug_id
    out.mkdir(parents=True, exist_ok=False)
    files = {}
    clean = sanitize(log_text)
    (out / 'engine.log').write_text(clean)
    files['engine.log'] = 'sanitised engine stdout/stderr'
    events = parse_events(clean)
    if events:
        write_json(out / 'events.json', events)
        files['events.json'] = '%d RR_* lines (events, contexts, recorder transitions)' % len(events)
    if recording and Path(recording).is_file():
        shutil.copy2(recording, out / 'recording.mp4')
        files['recording.mp4'] = 'native recorder MP4 (profile %s)' % (profile or 'unknown')
    facts = host_facts(log_text)
    environment = {'bug_id': bug_id, 'created_utc': utc_stamp(), 'git_commit': git('rev-parse', 'HEAD'), 'git_branch': git('rev-parse', '--abbrev-ref', 'HEAD'),
                   'git_dirty': bool(git('status', '--porcelain')), 'build_type': 'debug' if 'ADAPTER_FAMILY' in log_text else 'unknown',
                   'window': window, 'recording_profile': profile, 'launch_configs': [sanitize(c) for c in launch_configs], **facts}
    write_json(out / 'environment.json', environment)
    files['environment.json'] = 'commit, branch, engine, OS, GPU, backend, launch configuration'
    ctx = [e for e in events if e['tag'] == 'RR_CTX' or e.get('event') == 'session']
    marks = [e for e in events if e.get('event') == 'marker']
    lines = ['# %s: %s' % (bug_id, title), '', '## Status', status + ' - ' + classification, '',
             '## Ausgangssituation', *(('- %s' % ', '.join('%s=%s' % (k, v) for k, v in sorted(ctx[0].items()) if k not in ('log_line', 'tag', 'w'))) if ctx else '- No RR_CTX snapshot in the log (start the engine with --config=racing.devtools=1).',),
             '', '## Spielkonfiguration', *('- `%s`' % sanitize(c) for c in launch_configs), '', '## Determinismus',
             '- Seed: %s' % (seed if seed is not None else 'NOT RECORDED'),
             '- Determinism is NOT claimed: the same seed fixes the AI/weather random streams, but frame timing and wall-clock inputs are not controlled.',
             '', '## Reproduktionsschritte', *(('%d. %s' % (i, s) for i, s in enumerate(steps, 1)) if steps else ['NOT PROVIDED']), '',
             '## Erwartetes Verhalten', expected or 'NOT PROVIDED', '', '## Tatsaechliches Verhalten', actual or 'NOT PROVIDED', '']
    if marks:
        lines += ['## Marker im Lauf', *('- #%s at race time %ss (log line %s)' % (m.get('id'), m.get('t'), m['log_line']) for m in marks), '']
    errors = problems(clean)
    lines += ['## Relevante Logzeilen', *(('- `%s`' % e[:200] for e in errors[:15]) if errors else ['- No ERROR/WARNING lines apart from the known private-namespace socket noise.']), '',
              '## Video', ('recording.mp4 (%s)' % files['recording.mp4'] + ('; ' + recording_info if recording_info else '')) if 'recording.mp4' in files else 'No recording available for this report.', '',
              '## Betroffene Dateien/Komponenten', *(('- %s' % a for a in affected) if affected else ['NOT PROVIDED']), '', '## Paketinhalt',
              *('- `%s`: %s' % (name, why) for name, why in sorted(files.items())), '']
    (out / 'reproduction.md').write_text('\n'.join(lines))
    files['reproduction.md'] = 'this report'
    digests = ['%s  %s' % (sha256_file(p), p.name) for p in sorted(out.iterdir()) if p.is_file()]
    (out / 'checksums.sha256').write_text('\n'.join(digests) + '\n')
    return out


def verify(directory):
    """Re-check a package: every listed file exists with the recorded checksum, and the mandatory files are present."""
    directory = Path(directory)
    result = {'directory': str(directory), 'problems': []}
    for name in ('engine.log', 'environment.json', 'reproduction.md', 'checksums.sha256'):
        if not (directory / name).is_file():
            result['problems'].append('missing ' + name)
    sums = directory / 'checksums.sha256'
    if sums.is_file():
        for line in sums.read_text().splitlines():
            digest, name = line.split('  ', 1)
            target = directory / name
            if not target.is_file() or sha256_file(target) != digest:
                result['problems'].append('checksum mismatch or missing: ' + name)
    for p in directory.iterdir():
        if p.is_file() and p.stat().st_size == 0:
            result['problems'].append('empty placeholder file: ' + p.name)
    result['verdict'] = 'PASS' if not result['problems'] else 'FAIL'
    return result
