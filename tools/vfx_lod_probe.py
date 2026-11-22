#!/usr/bin/env python3
"""Sprint 3 / AP-19: how the classed props (fire, deco, storm, crowd) really change size in a running race, from the `CAPLOD` lines of the engine (racing.cap_lod=1, game/main/devcap.lua): one line per race second
with how many props are at full size, in the 30 m band and hidden, the largest change of any prop's size from one frame to the next in that second (1.0 = a pop from hidden to full size) and how often a prop went
from hidden to shown or back. The SAME build with `racing.cap_lod_hard=1` gives the hard edge of before AP-19: the A/B of the LOD decision.

  python3 tools/vfx_lod_probe.py FILE_OR_DIR [more ...] [--json out.json]        engine logs (engine.log / *-engine.log) of runs with racing.cap_lod=1
"""
import argparse
import json
import re
import sys
from pathlib import Path

LINE = re.compile(r'CAPLOD (\{.*\})')


def read(path):
    rows = []
    for m in LINE.finditer(Path(path).read_text(errors='replace')):
        try:
            rows.append(json.loads(m.group(1)))
        except ValueError:
            pass
    return rows


def summarise(path):
    rows = read(path)
    if not rows:
        return {'file': str(path), 'error': 'no CAPLOD lines'}
    steps = [r['max_step'] for r in rows]
    return {'file': str(path), 'seconds': len(rows), 'frames': sum(r['frames'] for r in rows),
            'props': rows[-1]['full'] + rows[-1]['band'] + rows[-1]['hidden'],
            # a pop is a prop that goes from hidden to full size (or back) in one frame: a step of 0.5 or more. The soft LOD moves a size by at most 4 per second (a step of 4 * dt per frame, up to 0.09 at 45 frames
            # per second) plus the hide threshold of 0.02, so a step above 0.1 would be a bug.
            'max_step_peak': max(steps), 'seconds_with_a_pop': sum(1 for s in steps if s >= 0.5), 'seconds_over_0_1': sum(1 for s in steps if s > 0.1),
            'flips': sum(r['flips'] for r in rows), 'band_peak': max(r['band'] for r in rows), 'hidden_range': [min(r['hidden'] for r in rows), max(r['hidden'] for r in rows)]}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('paths', nargs='+')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    files = []
    for p in args.paths:
        path = Path(p)
        files += sorted(path.rglob('*engine.log')) if path.is_dir() else [path]
    results = [summarise(f) for f in files]
    for r in results:
        print(json.dumps(r))
    if args.json:
        Path(args.json).write_text(json.dumps(results, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
