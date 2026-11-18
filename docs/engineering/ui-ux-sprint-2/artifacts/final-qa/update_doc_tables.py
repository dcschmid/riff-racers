#!/usr/bin/env python3
"""UI sprint 2, package 19: put the generated A/B tables between the AB markers of 10-performance.md.

    update_doc_tables.py DATA_DIR STATUS.jsonl        (run again whenever a run is added or repeated)"""
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DOC = HERE.parents[1] / '10-performance.md'
table = subprocess.run([sys.executable, str(HERE / 'aggregate_ab.py'), sys.argv[1], sys.argv[2]], capture_output=True, text=True, check=True).stdout
table = '\n'.join(l for l in table.splitlines() if not l.startswith('<!-- skipped'))
text = DOC.read_text(encoding='utf-8')
begin, end = '<!-- AB:BEGIN -->', '<!-- AB:END -->'
a, b = text.index(begin) + len(begin), text.index(end)
DOC.write_text(text[:a] + '\n\n' + table.replace('\n### ', '\n#### ').replace('### Race (', '#### Race (', 1) + '\n' + text[b:], encoding='utf-8')
print('updated', DOC.name, len(table.splitlines()), 'lines')
