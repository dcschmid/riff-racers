#!/usr/bin/env python3
"""Sprint 3 / AP-05: read the result of tools/vfx_lifecycle_run.py: ParticleFx (effects the engine runs) per step of the sequence, from the census lines.

  tools/vfx_lifecycle_report.py FILE.json [--markdown]
"""
import json
import statistics
import sys
from pathlib import Path


def windows(data):
    """For every timeline step, the census rows taken after it and before the next step."""
    steps = data['timeline']
    rows = data['census']
    out = []
    for i, step in enumerate(steps):
        end = steps[i + 1]['t'] if i + 1 < len(steps) else float('inf')
        inside = [r for r in rows if step['t'] <= r['wall'] < end and 'rmtp_ParticleFx' in r]
        out.append((step, inside))
    return out


def main():
    data = json.loads(Path(sys.argv[1]).read_text())
    print('%-34s %-16s %5s  %s' % ('step', 'track', 'rows', 'ParticleFx (min/median/max)   GOInstances'))
    for step, inside in windows(data):
        if not inside:
            continue
        fx = [r['rmtp_ParticleFx'] for r in inside]
        go = sorted({r.get('rmtp_GOInstances') for r in inside})
        print('%-34s %-16s %5d  %5.0f / %5.0f / %5.0f   %s' % (step['label'], step.get('track', ''), len(inside), min(fx), statistics.median(fx), max(fx), go))


if __name__ == '__main__':
    main()
