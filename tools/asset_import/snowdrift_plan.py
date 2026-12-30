#!/usr/bin/env python3
"""Places the Frostfire Run snowdrift layer (a second row of wind-sculpted drifts behind the barrier line, the existing snow banks and the rune posts).

Data only: the output is a list of placements that was handed to the live Blender session (docs/weather.md section 11, modelled with the Blender MCP,
assets/blender/metal/ff-snowdrift-kit.blend). Every drift is visual and has no collider, so it may only stand where no kart can ever reach it: beyond
the barrier line, beyond the existing snow banks, clear of every route, the pit lane, every other stretch of road and every solid prop. Corner outsides
come first (the wind drops its snow there), straights get a few more. Deterministic: the same track always gives the same drifts.

  python3 tools/asset_import/snowdrift_plan.py [--out docs/reports/frostfire-snowdrift-plan.json]
  python3 tools/asset_import/snowdrift_plan.py --follow-road       after a change of the road heights: lifts or lowers every built drift to its node

The strips are exported in world coordinates, so they do not follow the lap by themselves. `--follow-road` moves only the heights: each drift of the shipped GLBs by the difference between the road at its
node now and the height it was built for (the plan), and writes the new height into the plan. Places, shapes and colours stay; a second run changes nothing (F05-T01).
"""
import argparse, json, math, random, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACK = ROOT / 'game/worlds/metal/frostfire_run/track.json'
STRIPS = {
    'ff-snowdrift-fang': [(19, 26), (47, 62)],
    'ff-snowdrift-split': [(63, 69), (106, 114)],
    'ff-snowdrift-valhalla': [(283, 329)],
}
EDGE_OFFSET = (9.6, 11.8)           # metres from the road edge to the middle of a drift (the barrier line is at 4, the banks reach 7.7)
SPACING = 34.0                      # metres of road between two drifts on one side
CORNER_ANGLE = 0.09
IGNORE = ('ff-ground-', 'ff-snow-bank', 'ff-pine', 'ff-pennant', 'ff-rune-post', 'ff-torch-post', 'ff-banner', 'ff-chevron', 'ff-barrier')
CLEAR_LANDMARK = 7.5                # metres to any solid landmark
CLEAR_ROUTE = 12.0                  # beyond a route's own half width
CLEAR_PIT = 15.0
CLEAR_OTHER_ROAD = 26.0             # to a stretch of road that is not next to this node along the lap


def plan():
    d = json.loads(TRACK.read_text())
    pts = d['points']
    n = len(pts)
    yaw = [math.atan2(pts[(i + 1) % n]['x'] - p['x'], pts[(i + 1) % n]['z'] - p['z']) for i, p in enumerate(pts)]
    solid = [(l['position']['x'], l['position']['z']) for l in d['landmarks'] if not any(k in l['asset'] for k in IGNORE)]
    routes = [(r['width'] / 2, [(q['x'], q['z']) for q in r['points']]) for r in d.get('shortcuts', [])]
    pit = [(q['x'], q['z']) for q in (d.get('pitlane') or {}).get('points', [])]
    rnd = random.Random('frostfire-snowdrift')
    out = {name: [] for name in STRIPS}
    for name, ranges in STRIPS.items():
        for lo, hi in ranges:
            last = {-1: -999.0, 1: -999.0}
            s = 0.0
            for i in range(lo - 1, hi):
                p = pts[i]
                q = pts[(i + 1) % n]
                s += math.hypot(q['x'] - p['x'], q['z'] - p['z'])
                a, b = (i - 5) % n, (i + 5) % n
                turn = (yaw[b] - yaw[a] + math.pi) % (2 * math.pi) - math.pi
                corner = abs(turn) > CORNER_ANGLE
                sides = [-1 if turn > 0 else 1] if corner else [rnd.choice((-1, 1))]
                if not corner and rnd.random() > 0.65:
                    continue
                for side in sides:
                    if s - last[side] < SPACING:
                        continue
                    half = p['width'] / 2
                    off = rnd.uniform(*EDGE_OFFSET)
                    lateral = side * (half + off)
                    x = p['x'] + math.cos(yaw[i]) * lateral
                    z = p['z'] - math.sin(yaw[i]) * lateral
                    if any((x - lx) ** 2 + (z - lz) ** 2 < CLEAR_LANDMARK ** 2 for lx, lz in solid):
                        continue
                    if any(min((x - rx) ** 2 + (z - rz) ** 2 for rx, rz in poly) < (rw + CLEAR_ROUTE) ** 2 for rw, poly in routes):
                        continue
                    if pit and min((x - rx) ** 2 + (z - rz) ** 2 for rx, rz in pit) < CLEAR_PIT ** 2:
                        continue
                    far = False
                    for j, o in enumerate(pts):
                        gap = min(abs(j - i), n - abs(j - i))
                        if gap > 30 and (x - o['x']) ** 2 + (z - o['z']) ** 2 < (o['width'] / 2 + CLEAR_OTHER_ROAD) ** 2:
                            far = True
                            break
                    if far:
                        continue
                    heap = corner and abs(turn) > 0.26
                    variant = 'c' if heap else rnd.choice(('a', 'a', 'b'))
                    out[name].append({
                        'node': i + 1, 'side': side, 'x': round(x, 2), 'z': round(z, 2), 'y': round(p.get('y', 0), 2),
                        'yaw': round(yaw[i] + rnd.uniform(-0.18, 0.18), 3), 'variant': variant,
                        'length': round({'a': rnd.uniform(8, 10.5), 'b': rnd.uniform(12.5, 15), 'c': rnd.uniform(5, 6.5)}[variant], 1),
                        'seed': rnd.randrange(1, 10 ** 6), 'corner': corner})
                    last[side] = s
    return out


def follow_road(plan_path):
    items_of, pts = json.loads(plan_path.read_text()), json.loads(TRACK.read_text())['points']
    for name, items in items_of.items():
        shift = [round(round(pts[i['node'] - 1].get('y', 0), 2) - i['y'], 2) for i in items]
        if not any(shift):
            print('%-24s follows the road' % name)
            continue
        path = ROOT / 'assets/processed/metal' / (name + '.glb')
        data = bytearray(path.read_bytes())
        size = struct.unpack('<I', data[12:16])[0]
        doc = json.loads(data[20:20 + size])
        acc = doc['accessors'][doc['meshes'][0]['primitives'][0]['attributes']['POSITION']]
        view = doc['bufferViews'][acc['bufferView']]
        start, stride, ys = 28 + size + view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride', 12), []
        for k in range(acc['count']):
            x, y, z = struct.unpack_from('<3f', data, start + k * stride)
            drift = min(range(len(items)), key=lambda j: (x - items[j]['x']) ** 2 + (z - items[j]['z']) ** 2)      # the drifts of a strip stand 34 m apart, none is longer than 15 m
            struct.pack_into('<f', data, start + k * stride + 4, y + shift[drift])
            ys.append(struct.unpack_from('<f', data, start + k * stride + 4)[0])
        acc['min'][1], acc['max'][1] = min(ys), max(ys)
        text = json.dumps(doc, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        body = bytes(data[20 + size:])
        path.write_bytes(struct.pack('<III', 0x46546C67, 2, 20 + len(text) + len(body)) + struct.pack('<II', len(text), 0x4E4F534A) + text + body)
        for i, d in zip(items, shift):
            i['y'] = round(i['y'] + d, 2)
        print('%-24s moved: %s' % (name, ', '.join('n%d %+.2f m' % (i['node'], d) for i, d in zip(items, shift) if d)))
    plan_path.write_text(json.dumps(items_of, indent=1))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--out', default='')
    ap.add_argument('--follow-road', action='store_true')
    args = ap.parse_args()
    if args.follow_road:
        return follow_road(ROOT / 'docs/reports/frostfire-snowdrift-plan.json')
    result = plan()
    for name, items in result.items():
        print('%-24s %2d drifts  (%d on a corner)' % (name, len(items), sum(1 for i in items if i['corner'])))
    if args.out:
        path = ROOT / args.out
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(result, indent=1))
        print('wrote', path.relative_to(ROOT))


if __name__ == '__main__':
    main()
