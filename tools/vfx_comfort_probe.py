#!/usr/bin/env python3
"""Sprint 3 / AP-20: what the accessibility settings really do to the decorative effects in a running race, from the `CAPCOMFORT` lines of the engine (racing.cap_comfort=1, game/main/devcap.lua): per race second
the adapter's shares (`flash`, `share`), the brightest a lightning bolt got (the engine's own tint, read back), the swing of the beat-pulsing flames and the number of ember, smoke and spark sources that play.
Run the same race with racing.menu_probe=1 and racing.menu_reduced=0 (standard), 1 (REDUCED MOTION), 2 (REDUCED STAGE FLASHES) or 3 (both) and compare:
  python3 tools/vfx_comfort_probe.py STD_DIR REDUCED_DIR [--json out.json]
"""
import argparse
import json
import re
import statistics
import sys
from pathlib import Path

LINE = re.compile(r'CAPCOMFORT (\{.*\})')


def read(path):
    p = Path(path)
    log = p / 'engine.log' if p.is_dir() else p
    rows = []
    for m in LINE.finditer(log.read_text(errors='replace')):
        try:
            rows.append(json.loads(m.group(1)))
        except ValueError:
            pass
    return rows


def summarise(path):
    rows = read(path)
    if not rows:
        return {'path': str(path), 'error': 'no CAPCOMFORT lines'}
    bolts = [r['bolt'] for r in rows]
    swings = [r['swing'] for r in rows if r['swing'] >= 0]
    sources = [r['sources'] for r in rows]
    return {'path': str(path), 'seconds': len(rows), 'flash': rows[-1]['flash'], 'share': rows[-1]['share'],
            'bolt_peak': max(bolts), 'bolt_seconds': sum(1 for b in bolts if b > 0.05),
            'swing_max': max(swings) if swings else None, 'swing_median': round(statistics.median(swings), 3) if swings else None,
            'sources_median': statistics.median(sources), 'sources_max': max(sources)}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='+')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    results = [summarise(p) for p in args.paths]
    for r in results:
        print(json.dumps(r))
    if len(results) == 2 and all('error' not in r for r in results):
        a, b = results
        print('bolt peak: %.3f -> %.3f (x%.2f)' % (a['bolt_peak'], b['bolt_peak'], b['bolt_peak'] / a['bolt_peak']) if a['bolt_peak'] else 'no bolt flashed in the standard run')
        if a['swing_max'] and b['swing_max'] is not None:
            print('pulse swing (max): %.3f -> %.3f (x%.2f)' % (a['swing_max'], b['swing_max'], b['swing_max'] / a['swing_max']))
        print('sources playing (median): %.1f -> %.1f (x%.2f)' % (a['sources_median'], b['sources_median'], b['sources_median'] / a['sources_median'] if a['sources_median'] else 0))
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
