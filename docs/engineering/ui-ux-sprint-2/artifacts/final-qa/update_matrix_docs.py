#!/usr/bin/env python3
"""UI sprint 2, package 19: fill the generated matrices between marker pairs in the sprint documents.

    update_matrix_docs.py STATUS.jsonl

Markers: <!-- MATRIX:controller:BEGIN --> ... <!-- MATRIX:controller:END -->  (also :regression: and :visual:) in the documents listed below.
Run again after every new result; the tables are a pure function of status.jsonl (final_matrix.py)."""
import io
import sys
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import final_matrix  # noqa: E402

DOCS = Path(__file__).resolve().parents[2]
TARGETS = {'controller': '04-controller-validation.md', 'regression': '11-open-issues.md', 'visual': '09-visual-comparison.md', 'screens': 'README.md'}
rows = final_matrix.load(sys.argv[1])
for kind, doc in TARGETS.items():
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        getattr(final_matrix, kind)(rows)
    path = DOCS / doc
    text = path.read_text(encoding='utf-8')
    begin, end = '<!-- MATRIX:%s:BEGIN -->' % kind, '<!-- MATRIX:%s:END -->' % kind
    if begin not in text:
        print('no markers for', kind, 'in', doc)
        continue
    a, b = text.index(begin) + len(begin), text.index(end)
    path.write_text(text[:a] + '\n\n' + buffer.getvalue() + '\n' + text[b:], encoding='utf-8')
    print('updated', kind, 'in', doc)

# the lock statistics block of 11-open-issues.md U4.5
import subprocess
lock = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / 'lock_stats.py'), sys.argv[1], str(Path(sys.argv[1]).parent / 'display-transitions.log')], capture_output=True, text=True).stdout
path = DOCS / '11-open-issues.md'
text = path.read_text(encoding='utf-8')
begin, end = '<!-- LOCK:BEGIN -->', '<!-- LOCK:END -->'
if begin in text:
    a, b = text.index(begin) + len(begin), text.index(end)
    path.write_text(text[:a] + '\n\n```\n' + lock + '```\n' + text[b:], encoding='utf-8')
    print('updated lock statistics')


# the picture index of 09-visual-comparison.md F4, from screenshots/package-19/index.json
import json
index_path = DOCS / 'screenshots/package-19/index.json'
if index_path.is_file():
    index = json.loads(index_path.read_text())
    lines = ['| Blatt (Kacheln in Aufnahmereihenfolge) | Größe | Kacheln |', '|---|---|---:|']
    for name, info in sorted(index['sheets'].items()):
        size = name.rsplit('-', 1)[1].split('.')[0]
        lines.append('| `%s` | %s | %d (%s) |' % (name, size, len(info['tiles']), ', '.join(info['tiles'][:4]) + (' …' if len(info['tiles']) > 4 else '')))
    lines += ['', 'Paarbilder (links Baseline `9c41263`, rechts Endstand): ' + ', '.join('`%s`' % c for c in sorted(index['compare'])) + '.', '',
              'Nicht erzeugt, weil kein gültiger Lauf vorlag (`NOT RUN`): ' + (', '.join(index['missing']) if index['missing'] else 'nichts') + '.']
    path = DOCS / '09-visual-comparison.md'
    text = path.read_text(encoding='utf-8')
    begin, end = '<!-- IMAGES:BEGIN -->', '<!-- IMAGES:END -->'
    if begin in text:
        a, b = text.index(begin) + len(begin), text.index(end)
        path.write_text(text[:a] + '\n\n' + '\n'.join(lines) + '\n' + text[b:], encoding='utf-8')
        print('updated image index')
