#!/usr/bin/env python3
"""The drivable graph of a track (docs/nav-contract.md): the main ring, the shortcuts that leave it and come back, and the pit lane.

  python3 tools/validation/nav_graph.py            the graph of every track and what is wrong with it
  python3 tools/validation/nav_graph.py --pin      write the waypoint ids and positions of the current data to nav_ids.json (a deliberate act)

Rules on the data only: every branch leaves from the road and every rejoin lands on it, further along the lap, roughly in its direction and at its height;
no leg is long enough to hide a jump; only a jump route leaves the ground; the pit markers are in driving order; the waypoint ids are the pinned ones.
Colliders along these lines: track_contract.py. Jumps and landings: tests/track_elements.lua. Gates: tests/lap_integrity.lua. Karts: tests/nav_continuity.lua.
"""
import hashlib
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import track_paths                                             # noqa: E402
from track_geometry import angle_diff, segments                # noqa: E402

PINS = Path(__file__).with_name('nav_ids.json')
# Chosen with margin above the shipped tracks (2026-12-07: heading <= 12 deg, height <= 0.5 m, legs 1.2-36 m, turn <= 31 deg).
HEADING, HEIGHT, LEG, TURN, NODE_SLACK = 20.0, 1.0, (1.0, 40.0), 40.0, 2


def bearing(a, b):
    return math.atan2(b['x'] - a['x'], b['z'] - a['z'])


def project(segs, point):
    """(distance to the centre line, segment index, fraction, heading, half width, height) of the nearest main segment."""
    found = []
    for i, s in enumerate(segs):
        a, b = s['p'], segs[(i + 1) % len(segs)]['p']
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0.0, min(1.0, ((point['x'] - a['x']) * dx + (point['z'] - a['z']) * dz) / max(dx * dx + dz * dz, 1e-9)))
        d = math.hypot(point['x'] - a['x'] - dx * u, point['z'] - a['z'] - dz * u)
        found.append((d, i, u, math.atan2(dx, dz), s['width'] / 2, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u))
    return min(found)


def branches(track):
    """The edges that leave the main ring: (id, kind, points, node it leaves at, node it rejoins at)."""
    out = [(r['id'], r['kind'], r['points'], r['node'], r['exit_node']) for r in track.get('shortcuts', [])]
    pit = track.get('pitlane')
    if pit:
        out.append((pit['id'], 'pit', pit['points'], pit['entry_node'], pit['exit_node']))
    return out


def junctions(segs, name, points, leave, rejoin):
    errors, count = [], len(segs)
    for label, point, node, heading in (('branch', points[0], leave, bearing(points[0], points[1])), ('rejoin', points[-1], rejoin, bearing(points[-2], points[-1]))):
        d, i, u, road, half, height = project(segs, point)
        off = math.degrees(abs(angle_diff(heading, road)))
        if d > half:
            errors.append(f'{name}: the {label} lies {d:.1f} m from the centre line, off the road ({half:.1f} m)')
        if off > HEADING:
            errors.append(f'{name}: the {label} points {off:.0f} deg away from the road (allowed {HEADING:.0f})')
        if abs(point.get('y', 0) - height) > HEIGHT:
            errors.append(f'{name}: the {label} is {point.get("y", 0) - height:+.1f} m off the road height')
        apart = min((node - 1 - i - u) % count, (i + u - node + 1) % count)
        if apart > NODE_SLACK:
            errors.append(f'{name}: the {label} node {node} is {apart:.0f} nodes from where the line is')
    lap = sum(s['length'] for s in segs)
    ahead = (sum(s['length'] for s in segs[:rejoin - 1]) - sum(s['length'] for s in segs[:leave - 1])) % lap
    if not 0 < ahead <= lap / 2:
        errors.append(f'{name}: it rejoins {ahead:.0f} m further on (must be ahead, at most half a lap)')
    return errors


def continuity(track, name, kind, points):
    errors = []
    for i, (a, b) in enumerate(zip(points, points[1:]), 1):
        leg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if not LEG[0] <= leg <= LEG[1]:
            errors.append(f'{name}: leg {i} is {leg:.1f} m long (allowed {LEG[0]:.0f}-{LEG[1]:.0f})')
    for i, (a, b, c) in enumerate(zip(points, points[1:], points[2:]), 2):
        turn = math.degrees(abs(angle_diff(bearing(b, c), bearing(a, b))))
        if turn > TURN:
            errors.append(f'{name}: it turns {turn:.0f} deg at point {i}')
    air = [i for i, p in enumerate(points) if p.get('air')]
    if air:
        jump = kind == 'bridge' and any(r.get('route') == name for r in track.get('ramps', []))
        if not jump or air[0] == 0 or air[-1] == len(points) - 1:
            errors.append(f'{name}: only a bridge route with a kicker may leave the ground, and not at its ends')
    return errors


def pit_order(pit):
    errors, marks = [], pit.get('markers', [])
    length = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pit['points'], pit['points'][1:]))
    where = {kind: [m['s'] for m in marks if m['kind'] == kind] for kind in ('entry', 'speed_start', 'bay', 'speed_end', 'exit')}
    if any(not v for v in where.values()):
        return [f'{pit["id"]}: a pit marker is missing ({", ".join(k for k, v in where.items() if not v)})']
    order = where['entry'] + where['speed_start'] + where['bay'] + where['speed_end'] + where['exit']
    if order != sorted(order) or len(set(order)) != len(order):
        errors.append(f'{pit["id"]}: pit-in, speed start, bays, speed end and pit-out are not in driving order')
    if abs(where['entry'][0]) > .5 or abs(where['exit'][0] - length) > 1:
        errors.append(f'{pit["id"]}: pit-in and pit-out are not the two ends of the {length:.0f} m lane')
    return errors


def findings(track):
    segs, errors = segments(track), []
    names = [b[0] for b in branches(track)] + [r['id'] for r in track.get('ramps', [])]
    errors += [f'id {n} is used twice' for n in sorted(set(names)) if names.count(n) > 1]
    for name, kind, points, leave, rejoin in branches(track):
        errors += junctions(segs, name, points, leave, rejoin) + continuity(track, name, kind, points)
    for r in track.get('shortcuts', []):
        if r['kind'] not in ('corridor', 'bridge') or r.get('timeout', 0) <= 0 or not 1 <= r.get('entry_gate', 0) <= len(track['checkpoints']):
            errors.append(f'{r["id"]}: needs a kind (corridor or bridge), a timeout and an entry gate of this track')
    if track.get('pitlane'):
        errors += pit_order(track['pitlane'])
    return errors


def digest(points):
    return hashlib.sha256(';'.join(f'{p["x"]:.2f},{p["z"]:.2f},{p.get("y", 0):.2f}' for p in points).encode()).hexdigest()[:16]


def ids(track):
    """What other data and code address by number or name: it must not shift unnoticed."""
    pit = track.get('pitlane') or {}
    return {'main': [len(track['points']), digest(track['points'])],
            'gates': [[g['id'], g['node']] for g in track['checkpoints']],
            'routes': {r['id']: [r['node'], r['exit_node'], r['entry_gate'], len(r['points']), digest(r['points'])] for r in track.get('shortcuts', [])},
            'ramps': {r['id']: [r['route'], r['point']] if r.get('route') else r['node'] for r in track.get('ramps', [])},
            'pit': [pit['entry_node'], pit['exit_node'], len(pit['points']), digest(pit['points'])] if pit else None,
            'markers': [m['id'] for m in pit.get('markers', [])],
            'respawns': [[r['id'], r.get('node')] for r in track.get('respawns', [])] + [[r['id'], r.get('gate')] for r in pit.get('respawns', [])]}


def check(track, track_id):
    pinned = json.loads(PINS.read_text()).get(track_id)
    now = ids(track)
    moved = ['no ids pinned'] if pinned is None else [key for key in now if now[key] != pinned.get(key)]
    errors = findings(track)
    if moved:
        errors.append(f'waypoint ids changed ({", ".join(moved)}): if that is intended, run python3 tools/validation/nav_graph.py --pin and say why in the commit')
    return [f'navigation graph: {track_id} {e}' for e in errors]


def main(argv):
    loaded = [(p.id, json.loads((ROOT / p.track_json).read_text())) for p in track_paths.tracks(ROOT)]
    if '--pin' in argv:
        PINS.write_text('{\n' + ',\n'.join(f' {json.dumps(i)}: {json.dumps(ids(t), separators=(",", ":"))}' for i, t in loaded) + '\n}\n')
    failed = False
    for track_id, track in loaded:
        errors = check(track, track_id)
        failed = failed or bool(errors)
        edges = ', '.join(f'{n} {k} {a}->{b}' for n, k, _, a, b in branches(track))
        print(f'{track_id}: main {len(track["points"])} nodes; {edges}: {"FAIL" if errors else "PASS"}')
        for line in errors:
            print('  ' + line)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
