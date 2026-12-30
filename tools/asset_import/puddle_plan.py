#!/usr/bin/env python3
"""Plans the puddles of every track from its geometry (data, not code: the result is `puddles` in game/content/foundation/weather.json).

A puddle is {node, lateral, radius, aspect, thr}: a place in a node's road frame (lateral metres, right positive, as landings.frame), an
outline radius, how much longer it is along the road than across, and the road wetness at which it begins to fill. The planner chooses
places the way water would gather and a track designer would want them:
  * on the outside of a corner where the water runs off the crown (never on the apex),
  * in a shallow dip on a long straight, sometimes right across the racing line (that is the one a kart splashes through),
and keeps them away from everything a puddle must not touch: the grid and the finish, boost pads, ramps and their landings, hazards, shortcut
entries, the pit lane, grip zones and steep slopes. They are spaced well apart, so a puddle is an event, not a texture.

  python3 tools/asset_import/puddle_plan.py [--write] [--track id]
"""
import argparse, json, math, random, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import track_paths

MIN_SPACING = 50.0         # metres of road between two puddles
PER_METRES = 105.0         # one puddle per this much road, before the exclusions thin them out
CORNER_ANGLE = 0.13        # radians of heading change over the look-ahead that make a corner
LOOK = 5                   # nodes either side
MAX_SLOPE = 0.07           # steepest road a puddle may lie on (tools/validation/weather_content.py holds every shipped puddle to it)
# painted look zones a puddle must not sit on (the look's own surface paint: the Guitar Bridge fretboard of Iron Chorus): x, z, half length, half width, yaw
PAINTED = {'iron_chorus': [(-7.0, 387.4, 58.0, 14.0, 1.5586)]}


def load(track_id):
    paths = track_paths.for_id(track_id)
    return json.loads((ROOT / paths.track_json).read_text())


def frames(points):
    out = []
    for i, p in enumerate(points):
        q = points[(i + 1) % len(points)]
        out.append(math.atan2(q['x'] - p['x'], q['z'] - p['z']))
    return out


def slope_at(points, i):
    """How steep the road is round point i (0-based), over LOOK points either side: the measure of MAX_SLOPE."""
    run = [points[(i + k) % len(points)] for k in range(-LOOK, LOOK + 1)]
    length = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(run, run[1:]))
    return abs(run[-1].get('y', 0) - run[0].get('y', 0)) / max(length, 1)


def blocked_nodes(track, count):
    block = set()

    def around(node, span):
        for k in range(node - span, node + span + 1):
            block.add(k % count)

    for k in range(0, 14):
        around(k, 0)
    for k in range(count - 12, count):
        around(k, 0)
    for gate in track.get('checkpoints', []):
        if gate.get('id') == track.get('finish'):
            around(gate['node'], 7)
    for pad in track.get('boost_pads', []):
        around(pad['node'], 5)
    for ramp in track.get('ramps', []):
        if 'node' in ramp:
            around(ramp['node'], 8)
        elif 'x' in ramp.get('frame', {}):
            pass
    for zone in track.get('landing_zones', []):
        around(zone['node'], 9)
    for hazard in track.get('timed_hazards', []):
        around(hazard['node'], 4)
    for cut in track.get('shortcuts', []):
        around(cut['node'], 5)
        around(cut['exit_node'], 5)
    for zone in track.get('grip_zones', []) or []:
        for k in range(zone['from'] - 4, zone['to'] + 5):
            block.add(k % count)
    pit = track.get('pitlane')
    if pit:
        around(pit['entry_node'], 8)
        around(pit['exit_node'], 8)
    for zone in track.get('art_zones', []):
        if zone['id'] == 'pit':
            for k in range(zone['nodes'][0] - 2, zone['nodes'][1] + 3):
                block.add(k % count)
    for key in ('pulse_lanes', 'conveyors'):
        for item in track.get(key) or []:
            around(item.get('node', 0), 5)
    return block


def plan(track_id):
    track = load(track_id)
    points = track['points']
    n = len(points)
    yaw = frames(points)
    dist = [0.0]
    for i in range(1, n + 1):
        a, b = points[i - 1], points[i % n]
        dist.append(dist[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    length = dist[n]
    blocked = blocked_nodes(track, n)
    rnd = random.Random('puddles:' + track_id)
    want = max(10, min(26, round(length / PER_METRES)))
    candidates = []
    for i in range(n):
        if i in blocked:
            continue
        a, b = (i - LOOK) % n, (i + LOOK) % n
        turn = (yaw[b] - yaw[a] + math.pi) % (2 * math.pi) - math.pi
        if slope_at(points, i) > MAX_SLOPE:
            continue
        straight = abs(turn) < 0.07
        corner = abs(turn) > CORNER_ANGLE
        if not (straight or corner):
            continue
        candidates.append((i, turn, straight))
    rnd.shuffle(candidates)
    chosen = []
    for i, turn, straight in candidates:
        if any(abs((points[i]['x'] - bx) * math.sin(by) + (points[i]['z'] - bz) * math.cos(by)) < hl and abs((points[i]['x'] - bx) * math.cos(by) - (points[i]['z'] - bz) * math.sin(by)) < hw for bx, bz, hl, hw, by in PAINTED.get(track_id, [])):
            continue
        if len(chosen) >= want:
            break
        d = dist[i]
        if any(min(abs(d - dist[c['node']]), length - abs(d - dist[c['node']])) < MIN_SPACING for c in chosen):
            continue
        half = points[i]['width'] / 2.0
        if straight:
            lateral = rnd.choice((-1, 1)) * half * rnd.uniform(0.10, 0.48)
            radius = rnd.uniform(3.0, 5.4)
            aspect = rnd.uniform(1.6, 2.5)
        else:
            outside = 1 if turn > 0 else -1            # a right-hand corner (turn > 0) throws water to the left: the outside is the negative side
            lateral = -outside * half * rnd.uniform(0.42, 0.66)
            radius = rnd.uniform(2.6, 4.4)
            aspect = rnd.uniform(1.2, 1.9)
        radius = min(radius, max(1.6, half * 0.92 - abs(lateral)) if abs(lateral) + radius > half * 0.95 else radius)
        chosen.append({'node': i, 'lateral': round(lateral, 2), 'radius': round(radius, 2), 'aspect': round(aspect, 2), 'thr': 0.0})
    chosen.sort(key=lambda c: c['node'])
    # the thresholds spread over the wet range: a few puddles show up in the first light rain, the last ones only when the road is soaked
    order = list(range(len(chosen)))
    rnd.shuffle(order)
    for rank, index in enumerate(order):
        chosen[index]['thr'] = round(0.26 + 0.60 * rank / max(1, len(chosen) - 1), 2)
    return chosen, length


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--write', action='store_true')
    ap.add_argument('--track', action='append', default=[])
    args = ap.parse_args()
    weather_path = ROOT / 'game/content/foundation/weather.json'
    weather = json.loads(weather_path.read_text())
    result = {}
    for track_id in args.track or ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign']:
        puddles, length = plan(track_id)
        result[track_id] = puddles
        print('%-18s %5.0f m  %2d puddles  corner %d  straight %d' % (track_id, length, len(puddles), sum(1 for p in puddles if p['aspect'] < 1.95 and p['radius'] < 4.5), len(puddles)))
    if args.write:
        text = weather_path.read_text()
        # keep the file's compact style: one puddle per line
        block = '  "puddles": {\n' + ',\n'.join(
            '    "%s": [\n%s\n    ]' % (track, ',\n'.join('      ' + json.dumps(p) for p in puddles)) for track, puddles in result.items()) + '\n  }\n}\n'
        head = text[:text.index('  "puddles"')].rstrip() if '  "puddles"' in text else text.rstrip()[:-1].rstrip()
        if not head.endswith(','):
            head += ','
        weather_path.write_text(head + '\n' + block)
        json.loads(weather_path.read_text())
        print('wrote puddles into', weather_path.relative_to(ROOT))


if __name__ == '__main__':
    main()
