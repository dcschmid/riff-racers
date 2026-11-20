#!/usr/bin/env python3
"""Sprint 3 / AP-13: stills of Razorline Riot with the full field of twelve, cut at fixed places of the lap instead of fixed seconds: the problem spots of the track (the start straight and the Riot Kicker,
the flicks of Knife Alley, the neck of the Razor Bridge, the press rows of the Core Pit, the fork and mouth of the Catwalk Cut, the Driftwall Ring, the finale chicane and the line). One engine, the AI field
races (racing.autoplay), the player's kart (kart 1, the chase camera) is driven by autoplay too.

  tools/vfx_razor_look.py run --out DIR --label old|new [--track cathedral_of_ash] [--size 1280x800] [--plan "d:200,d:260,d:790:0.3,d:1000" | zones | zones:0.5] [--lap 0] [--kart 9] [--extra racing.cap_fx_arena_off=1 ...]

`--plan zones[:fraction]` takes one shot in every art zone of the track (`track.json` `art_zones`, at `fraction` of the zone's length, default 0.3); it works for any track (AP-14: Into the Cathedral).

A shot `d:<metres>[:<delay s>[:<lap>]]` is taken when the player's kart has driven `metres` along the lap (the CAP rows: row[3] = distance along the lap, row[2] = laps done), `delay` seconds later;
`<lap>` is the number of laps done (default `--lap`). `t:<seconds>` is a race second (CAP `t`), `countdown:<s>` the grid. Every still is exactly what the player sees (HUD included); the race clock and
the lap distance of every shot are written to the json, so two runs of the same build are aligned by their own numbers, not by the wall clock. Keys and files go to the PRIVATE nested display only.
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

# the problem spots, metres along the lap from the start line (node arclengths of track.json, see docs/engineering/vfx-sprint-3/04-metal-world-effects.md section 2)
SPOTS = {
    'kicker': 112,        # Riot Kicker, node 21 at 119 m: the take-off is just ahead
    'arena_end': 170,
    'alley_in': 200,      # first flick of Knife Alley (node 32 at 182 m)
    'alley_mid': 275,
    'alley_out': 345,
    'neck': 560,          # bridge neck (11 m)
    'bridge_desc': 700,
    'core_in': 790,       # Core Pit portal (node 145 at 776 m)
    'press_a': 985,       # press row A (node 187 at 998 m)
    'press_b': 1085,      # press row B (node 206 at 1096 m)
    'press_c': 1128,      # press row C (node 214 at 1139 m)
    'fork': 1160,         # the fork of the Catwalk Cut (node 221 at 1172 m)
    'ring': 1450,
    'finale': 1760,
    'line': 1880,
}
PLAN = ','.join('d:%d' % SPOTS[k] for k in ('kicker', 'alley_in', 'alley_mid', 'neck', 'core_in', 'press_a', 'press_b', 'fork', 'ring', 'finale'))
CAP = re.compile(r'CAP (\{.*\})')


def newest_cap(log):
    last = None
    for m in CAP.finditer(log[-20000:]):
        try:
            last = json.loads(m.group(1))
        except ValueError:
            pass
    return last


def zone_plan(track, fraction=0.3):
    """One `d:` shot per art zone: the lap metre at `fraction` of the zone (arclength of the track.json points, the same metres as the CAP rows)."""
    import math
    data = json.loads((ROOT / 'game' / 'worlds' / 'metal' / track / 'track.json').read_text())
    pts = data['points']
    cum = [0.0]
    for a, b in zip(pts, pts[1:]):
        cum.append(cum[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    shots = []
    for zone in data['art_zones']:
        lo, hi = zone['nodes']
        if zone['id'] in ('pit',):
            continue
        at = cum[lo - 1] + fraction * (cum[min(hi, len(cum)) - 1] - cum[lo - 1])
        shots.append('d:%d' % round(at))
    return ','.join(shots)


def player(cap, kart=1):
    """(race second, laps done, distance along the lap, finished) of one kart from a CAP line."""
    if not cap:
        return None
    row = cap['k'][kart - 1]
    return cap.get('t'), row[2], row[3], row[9] == 1


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    plan = '0:%s' % args.camera if args.kart == 1 else '0:@%d:%s' % (args.kart, args.camera)          # the camera follows kart N (the mid-field karts see the dense field; kart 1, the player, usually leads it)
    configs = [*BASE, 'racing.track=' + args.track, 'racing.difficulty=' + args.difficulty, 'racing.weather=' + args.weather, 'racing.cap_log=1', 'racing.cap_plan=' + plan, *args.extra]
    plan = args.plan
    if plan.startswith('zones'):
        plan = zone_plan(args.track, float(plan.partition(':')[2] or 0.3))
        args.plan = plan
    result = {'label': args.label, 'track': args.track, 'size': args.size, 'plan': args.plan, 'configs': configs, 'host': host_facts(), 'shots': []}
    size = tuple(int(x) for x in args.size.split('x'))
    with Engine(out, configs=configs, size=size) as engine:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"countdown"', 240, 'phase countdown')
        for step in args.plan.split(','):
            parts = step.split(':')
            kind = parts[0]
            value = float(parts[1]) if len(parts) > 1 else 0.0
            delay = float(parts[2]) if len(parts) > 2 else 0.0
            lap = int(parts[3]) if len(parts) > 3 else args.lap
            if kind == 'countdown':
                time.sleep(value)
            elif kind == 't':
                deadline = time.time() + 900
                while time.time() < deadline:
                    s = player(newest_cap(engine.log()), args.kart)
                    if s and s[0] is not None and s[0] >= value:
                        break
                    time.sleep(.03)
            elif kind == 'd':
                deadline = time.time() + 900
                while time.time() < deadline:
                    s = player(newest_cap(engine.log()), args.kart)
                    # the grid stands behind the line (distance about 1900 m at the start): the first lap counts from the line, so a shot is only due once the race is running and the kart is inside
                    # the window [value, value + 250] of its lap (or in a later lap)
                    if s and s[0] is not None and s[0] > 2.0 and (s[1] > lap or (s[1] == lap and value <= s[2] <= value + 250)):
                        break
                    time.sleep(.02)
                if delay:
                    time.sleep(delay)
            name = '%s_%s_%s' % (args.label, kind, ('%g' % value).replace('.', 'p'))
            if kind == 'd' and lap:
                name += '_lap%d' % lap
            png = out / (name + '.png')
            ok = screenshot(engine, png, size)
            s = player(newest_cap(engine.log()), args.kart)
            result['shots'].append({'name': name, 'kind': kind, 'value': value, 'delay': delay, 'lap': lap, 'ok': ok, 'race_t': s and s[0], 'laps': s and s[1], 'distance': s and s[2]})
            print(name, ok, result['shots'][-1]['race_t'], result['shots'][-1]['distance'], flush=True)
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
    r.add_argument('--track', default='razorline_riot')
    r.add_argument('--size', default='1280x720', help='1280x720 or 1280x800 (the two target resolutions)')
    r.add_argument('--plan', default=PLAN)
    r.add_argument('--kart', type=int, default=1, help='the kart the camera follows and whose lap distance triggers the shots (default 1, the player)')
    r.add_argument('--camera', default='chase', help='the media director\'s camera mode (chase, low, wide, mid, high; game/main/devcap.lua PRESETS)')
    r.add_argument('--lap', type=int, default=0, help='laps done at which the d: shots are taken (0 = the first lap, the densest field)')
    r.add_argument('--difficulty', default='warm_up', help='warm_up = three laps')
    r.add_argument('--weather', default='off')
    r.add_argument('--extra', nargs='*', default=[])
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
