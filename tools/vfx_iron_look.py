#!/usr/bin/env python3
"""Sprint 3 / AP-12: stills of Iron Chorus with the full field of twelve, at the moments of a race that carry its atmosphere: the grid (countdown), GO, the start straight, the first stretch past
the stands, the arena sweep in front of the Main Stage, an overtake and the finish. One engine, one lap (racing.foundation_laps=1), the AI field races, the player's kart is driven by autoplay.

  tools/vfx_iron_look.py run --out DIR --label old|new [--plan "countdown:0.6,go:0.5,go:4,go:12,go:30,finish:0.5,finish:3"]

Shots are cut by the game's own phase events (RR_EV phase) and the race clock in the CAP lines, not by guesswork about the wall clock. Keys and files go to the PRIVATE nested display only.
Every still is exactly what the player sees (HUD included).
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE, screenshot  # noqa: E402

PLAN = 'countdown:0.4,go:0.3,go:0.9,go:1.6,go:3,go:9,go:20,lap:3,finish:0.3,finish:0.9,finish:1.6,finish:3'
CAP = re.compile(r'CAP (\{.*\})')


def kart_state(log, kart=1):
    """(race second, laps, finished) of one kart from the newest CAP line: row = [id, position, laps, distance, lateral, speed, air, drift, boost, finished, ...]."""
    last = None
    for m in CAP.finditer(log[-20000:]):
        try:
            last = json.loads(m.group(1))
        except ValueError:
            pass
    if not last:
        return None
    row = last['k'][kart - 1]
    return last.get('t'), row[2], row[9] == 1


def race_clock(log):
    """The newest race second the game logged (CAP lines, 10 Hz), or None."""
    found = None
    for m in CAP.finditer(log[-20000:]):
        try:
            found = json.loads(m.group(1)).get('t', found)
        except ValueError:
            pass
    return found


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    configs = [*BASE, 'racing.track=iron_chorus', 'racing.difficulty=' + args.difficulty, 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', *args.extra]
    result = {'label': args.label, 'plan': args.plan, 'configs': configs, 'host': host_facts(), 'shots': []}
    size = (1280, 720)
    with Engine(out, configs=configs, size=size) as engine:
        def phase(name, timeout=240):
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"%s"' % name, timeout, 'phase ' + name)
        for step in args.plan.split(','):
            kind, _, offset = step.partition(':')
            offset = float(offset or 0)
            if kind == 'countdown':
                phase('countdown')
                time.sleep(offset)
            elif kind == 'go':
                phase('racing')
                # the race clock: wait until the game says `offset` seconds have been raced
                deadline = time.time() + 240
                while time.time() < deadline:
                    t = race_clock(engine.log())
                    if t is not None and t >= offset:
                        break
                    time.sleep(.05)
            elif kind == 'lap':
                # the first moment the human kart is on its last lap (laps completed = track laps - 1), `offset` seconds later
                deadline = time.time() + 600
                while time.time() < deadline:
                    s = kart_state(engine.log())
                    if s and s[1] >= args.laps - 1:
                        break
                    time.sleep(.1)
                time.sleep(offset)
            elif kind == 'finish':
                # the human kart has taken the flag (the CAP row says finished); further `finish:` shots count from that moment, not from the one before
                if 'finish_wall' not in result:
                    deadline = time.time() + 900
                    while time.time() < deadline:
                        s = kart_state(engine.log())
                        if s and s[2]:
                            break
                        time.sleep(.03)
                    result['finish_wall'] = time.time()
                wait = result['finish_wall'] + offset - time.time()
                if wait > 0:
                    time.sleep(wait)
            name = '%s_%s_%s' % (args.label, kind, ('%g' % offset).replace('.', 'p'))
            png = out / (name + '.png')
            ok = screenshot(engine, png, size)
            result['shots'].append({'name': name, 'kind': kind, 'offset': offset, 'ok': ok, 'race_t': race_clock(engine.log())})
            print(name, ok, result['shots'][-1]['race_t'], flush=True)
        log = engine.log()
    (out / (args.label + '-engine.log')).write_text(log)
    result['errors'] = [l for l in log.splitlines() if l.startswith('ERROR:') and 'SOCKET: Unknown result code 19' not in l][:5]
    write_json(out / (args.label + '.json'), result)
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--label', required=True)
    r.add_argument('--plan', default=PLAN)
    r.add_argument('--difficulty', default='warm_up', help='warm_up = three laps, the shortest race with twelve karts')
    r.add_argument('--laps', type=int, default=3)
    r.add_argument('--extra', nargs='*', default=[])
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
