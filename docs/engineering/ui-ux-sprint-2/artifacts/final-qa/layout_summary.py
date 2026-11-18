#!/usr/bin/env python3
"""UI sprint 2, package 19: aggregate the `LAYOUT <case> <size> ...` summary lines of the layout audit logs (layout-<size>-g1..g3.log) into one table per size.

    layout_summary.py LOGS_DIR            (the logs of the LAST attempt of each step; the status file says which attempts were clean)"""
import re
import sys
from collections import OrderedDict
from pathlib import Path

LINE = re.compile(r'^LAYOUT (\S+)\s+(\d+x\d+)\s+items=(\d+)\s+min_cap=([\d.]+)px clipped=(\d+) edge=(\d+) margin=(\d+) small=(\d+) tight=(\d+) overlaps=(\d+) spill=(\d+) contrast_min=([\d.]+) low=(\d+) unlocated=(\d+)')
per = OrderedDict()
for path in sorted(Path(sys.argv[1]).glob('layout-*-g*.log')):
    for line in path.read_text(errors='replace').splitlines():
        m = LINE.match(line)
        if m:
            case, size = m.group(1), m.group(2)
            v = [float(x) for x in m.groups()[2:]]
            per.setdefault(size, OrderedDict())[case] = v
print('| Größe | Zustände | Textobjekte | kleinste Versalhöhe px | abgeschnitten | Randverletzung | zu klein | zu eng | Überlappung | Überlauf | Kontrast zu niedrig | kleinster Kontrast | nicht verortet |')
print('|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|')
for size in ('1280x800', '1280x720', '1920x1080'):
    cases = per.get(size, {})
    if not cases:
        print('| %s | 0 | – | – | – | – | – | – | – | – | – | – | – |' % size)
        continue
    col = lambda i: [v[i] for v in cases.values()]
    print('| %s | %d | %d | %.2f | %d | %d | %d | %d | %d | %d | %d | %.2f:1 | %d |' % (size, len(cases), sum(col(0)), min(c for c in col(1) if c > 0), sum(col(2)), sum(col(3)), sum(col(5)), sum(col(6)),
                                                                                       sum(col(7)), sum(col(8)), sum(col(10)), min(col(9)), sum(col(11))))
bad = [(s, c) for s, cs in per.items() for c, v in cs.items() if any(v[i] for i in (2, 3, 5, 6, 7, 8, 10, 11))]
print('\nZustände mit einem Befund: %s' % (', '.join('%s@%s' % (c, s) for s, c in bad) if bad else 'keiner'))
print('Zustände je Größe: %s' % ', '.join('%s=%d' % (s, len(c)) for s, c in per.items()))
