#!/usr/bin/env python3
"""S4-32: the sounds of the menus as the real engine played them, read from the dev recorder of the audio service (`racing.audio_state=1`: one line for every request of a UI sound).

  ui_audio_evidence.py inventory LOG...            per screen (the shell's state) and sound: how many requests, how many started, were dropped by the governor (and why) or denied by the voice limit
  ui_audio_evidence.py bursts LOG... [--gap 0.25]  the navigation sounds in bursts (requests closer than --gap): requests, clicks that started, seconds, clicks a second, the mean level of a click
  ui_audio_evidence.py fixture --run NAME=LOG... --out FILE

The line: UI_SOUND <wall>,<sound>,<started|denied|dropped>,<reason>,<factor>,<screen>
  started  the voice started (the governor let it through; `factor` is the level it was asked for relative to the sound: 1 = as it is)
  denied   the governor let it through, the voice limit of the sound (max_voices 1) or the category refused it
  dropped  the governor did not let it through (reason: same event, repeat, refusal repeated, swish repeated, muted)
With `racing.ui_governor=off` (development only) nothing is dropped: that is the behaviour before S4-32, in the same build.
"""
import argparse
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

LINE = re.compile(r'UI_SOUND (\d+\.\d+),(\w+),(started|denied|dropped),([^,]*),([\d.]+),(\S+)')


def parse(path):
    out = []
    for line in Path(path).read_text(errors='replace').splitlines():
        m = LINE.search(line)
        if m:
            out.append({'wall': float(m[1]), 'id': m[2], 'result': m[3], 'why': m[4], 'factor': float(m[5]), 'screen': m[6]})
    return out


def inventory(events):
    table = defaultdict(lambda: defaultdict(Counter))
    for e in events:
        c = table[e['screen']][e['id']]
        c['requests'] += 1
        c[e['result']] += 1
        if e['result'] == 'dropped':
            c['why:' + e['why']] += 1
    return {screen: {sid: dict(c) for sid, c in sounds.items()} for screen, sounds in table.items()}


def bursts(events, ids=('navigate',), gap=0.25):
    rows, current = [], None
    for e in events:
        if e['id'] not in ids:
            continue
        if current is None or e['wall'] - current['last'] > gap:
            current = {'start': e['wall'], 'last': e['wall'], 'requests': 0, 'started': 0, 'denied': 0, 'dropped': 0, 'levels': [], 'screen': e['screen']}
            rows.append(current)
        current['last'] = e['wall']
        current['requests'] += 1
        current[e['result']] += 1
        if e['result'] == 'started':
            current['levels'].append(20 * math.log10(max(e['factor'], 1e-6)))
    out = []
    for r in rows:
        seconds = r['last'] - r['start']
        out.append({'screen': r['screen'], 'requests': r['requests'], 'started': r['started'], 'denied': r['denied'], 'dropped': r['dropped'], 'seconds': round(seconds, 2),
                    'clicks_per_s': round(r['started'] / seconds, 2) if seconds > 0.5 else None, 'mean_level_db': round(sum(r['levels']) / len(r['levels']), 1) if r['levels'] else None})
    return out


def flow(path):
    """The phases of tools/audio_pipeline/ui_flow_probe.py: per phase the requests, how many started, were denied by the voice limit, were dropped by the governor (and why), the clicks of the navigation sounds
    a second and their mean level."""
    doc = json.loads(Path(path).read_text())
    out = {}
    for name, rows in doc['phases'].items():
        started = [r for r in rows if r['result'] == 'started']
        nav = [r for r in rows if r['id'] == 'navigate']
        nav_started = [r for r in nav if r['result'] == 'started']
        span = (nav[-1]['wall'] - nav[0]['wall']) if len(nav) > 1 else 0
        entry = {'requests': len(rows), 'started': len(started), 'denied': sum(r['result'] == 'denied' for r in rows), 'dropped': sum(r['result'] == 'dropped' for r in rows),
                 'by_sound': {sid: {'requests': sum(r['id'] == sid for r in rows), 'started': sum(r['id'] == sid and r['result'] == 'started' for r in rows)} for sid in sorted({r['id'] for r in rows})}}
        if nav_started and span > 1:
            entry['navigate_clicks_per_s'] = round(len(nav_started) / span, 2)
            entry['navigate_mean_level_db'] = round(sum(20 * math.log10(max(r['factor'], 1e-6)) for r in nav_started) / len(nav_started), 1)
            entry['navigate_span_s'] = round(span, 2)
        out[name] = entry
    return out


ROOT = Path(__file__).resolve().parents[2]
HOOK_PATTERNS = [
    ('shell focus observer', re.compile(r'audio\.cue\(\)')),
    ('UI facade', re.compile(r'(?<![\w.])audio\.play\("(\w+)"\)')),
    ('service', re.compile(r'play_ui\("(\w+)"')),
    ('service (id from a table)', re.compile(r'play_ui\((?:cue\.id|e\[1\]|cue|id)\b')),
    ('direct component', re.compile(r'sound\.play\("(#\w+)"')),
    ('command table', re.compile(r'commands"?\)?\.sound\(')),
]


def hooks():
    """Every place in game/ that makes a menu sound: file, line, how and which sound. The result of a grep, not of a run: a line that is in the file is a hook, whether it fires in the probes or not."""
    rows = []
    for path in sorted((ROOT / 'game').rglob('*.lua')) + sorted((ROOT / 'game').rglob('*.gui_script')):
        rel = path.relative_to(ROOT).as_posix()
        if rel.startswith(('game/content/', 'game/core/audio/')):
            continue
        for number, line in enumerate(path.read_text(errors='replace').splitlines(), 1):
            if line.lstrip().startswith('--'):
                continue
            for kind, rx in HOOK_PATTERNS:
                m = rx.search(line)
                if m:
                    rows.append({'file': rel, 'line': number, 'how': kind, 'sound': m[1] if m.groups() else ('navigate' if kind == 'shell focus observer' else '?')})
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    i = sub.add_parser('inventory')
    i.add_argument('logs', nargs='+')
    b = sub.add_parser('bursts')
    b.add_argument('logs', nargs='+')
    b.add_argument('--gap', type=float, default=0.25)
    sub.add_parser('hooks')
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True, help='NAME=LOG[,LOG...]')
    f.add_argument('--flow', action='append', default=[], help='NAME=JSON of ui_flow_probe.py')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'hooks':
        print(json.dumps(hooks(), indent=1))
    elif args.cmd == 'inventory':
        events = [e for log in args.logs for e in parse(log)]
        print(json.dumps(inventory(events), indent=1, sort_keys=True))
    elif args.cmd == 'bursts':
        events = [e for log in args.logs for e in parse(log)]
        print(json.dumps(bursts(events, gap=args.gap), indent=1))
    else:
        doc = {'schema': 'rr-ui-audio-engine/1', 'engine': 'Defold 1.14.1 (debug)', 'runs': {}}
        for spec in args.run:
            name, _, logs = spec.partition('=')
            events = [e for log in logs.split(',') for e in parse(log)]
            doc['runs'][name] = {'events': len(events), 'inventory': inventory(events), 'bursts': bursts(events)}
        doc['flow'] = {}
        for spec in args.flow:
            name, _, path = spec.partition('=')
            doc['flow'][name] = flow(path)
        doc['hooks'] = hooks()
        Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
        print('wrote', args.out, list(doc['runs']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
