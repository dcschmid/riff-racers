"""Pit lane content rules (track.json `pitlane`, checkpoint `span`): a pit lane is a second way through the same checkpoints.

The rules are the anti-exploit contract, written as data checks so a retune cannot silently open a shortcut:
  * the lane crosses exactly the gates that lie on the racing line between its entry and exit node, once each, in lap order, inside their `span`
    (no skipped gate, no second finish crossing, no credit for a gate the lane does not reach);
  * the lane is longer than the racing line it replaces (`MIN_RATIO`): it can never be the fast way round;
  * walls, openings, bays, markers and respawns are consistent with the lane (a respawn lies inside the lane and in the interval of its gate).
"""
import math

MIN_RATIO = 1.1
MIN_WIDTH = 6.0
MIN_BAYS = 4
MARKERS = ('pit_entry', 'pit_speed_start', 'pit_speed_end', 'pit_exit')


def _length(points, key=lambda p: p):
    return sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(points, points[1:]))


def _headings(pts):
    return [math.atan2(pts[min(len(pts) - 1, i + 1)]['x'] - pts[max(0, i - 1)]['x'], pts[min(len(pts) - 1, i + 1)]['z'] - pts[max(0, i - 1)]['z'])
            for i in range(len(pts))]


def lane_crossings(track, pit):
    """[(gate order, arclength, lateral on the gate plane)] for every crossing of a gate plane by the lane, in lane order."""
    points, pts = track['points'], pit['points']
    out, s = [], 0.0
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        seg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        for k, g in enumerate(track['checkpoints'], 1):
            n, m = points[g['node'] - 1], points[g['node'] % len(points)]
            yaw = math.atan2(m['x'] - n['x'], m['z'] - n['z'])
            nx, nz = math.sin(yaw), math.cos(yaw)
            before = (a['x'] - n['x']) * nx + (a['z'] - n['z']) * nz
            after = (b['x'] - n['x']) * nx + (b['z'] - n['z']) * nz
            if before < 0 <= after:
                u = -before / (after - before)
                x, z = a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u
                out.append((k, s + seg * u, (x - n['x']) * math.cos(yaw) - (z - n['z']) * math.sin(yaw)))
        s += seg
    return out


def in_lane(pit, x, z, margin=.3):
    pts, h = pit['points'], _headings(pit['points'])
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        seg = math.hypot(dx, dz)
        along = ((x - a['x']) * dx + (z - a['z']) * dz) / seg
        lateral = (x - a['x']) * math.cos(h[i]) - (z - a['z']) * math.sin(h[i])
        if -margin <= along <= seg + margin and -a['left'] - margin <= lateral <= a['right'] + margin:
            return True
    return False


def check(track, need):
    pit = track.get('pitlane')
    gates = track.get('checkpoints', [])
    if not pit:
        need(not any('span' in g for g in gates), 'gate span without a pit lane')
        return
    points, count = track['points'], len(track['points'])
    pts = pit.get('points', [])
    need(len(pts) >= 20 and all(isinstance(p.get(k), (int, float)) for p in pts for k in ('x', 'z', 'speed', 'left', 'right')), 'pit lane: invalid centre line')
    if len(pts) < 20:
        return
    need(isinstance(pit.get('id'), str) and pit.get('width', 0) >= MIN_WIDTH, f'pit lane: lane must be at least {MIN_WIDTH:.0f} m wide')
    need(all(p['left'] >= MIN_WIDTH / 2 and p['right'] >= MIN_WIDTH / 2 for p in pts), f'pit lane: every segment needs {MIN_WIDTH / 2:.0f} m on both sides')
    need(all(isinstance(pit.get(k), int) and 1 <= pit[k] <= count for k in ('entry_node', 'exit_node')), 'pit lane: invalid entry or exit node')
    lane = _length(pts)
    # Never faster than the racing line between its own entry and exit.
    node, main = pit.get('entry_node', 1), 0.0
    for _ in range(count):
        if node == pit.get('exit_node', 1):
            break
        a, b = points[node - 1], points[node % count]
        main += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        node = node % count + 1
    need(lane >= main * MIN_RATIO, f'pit lane: {lane:.0f} m is not at least {MIN_RATIO:.0%} of the {main:.0f} m racing line it replaces (it would be a shortcut)')
    # Every gate between entry and exit is crossed once, in lap order, inside its span; nothing else is crossed.
    entry, exit_ = pit.get('entry_node', 1), pit.get('exit_node', 1)
    expected = [k for k, g in enumerate(gates, 1) if 0 < (g['node'] - entry) % count <= (exit_ - entry) % count]
    expected.sort(key=lambda k: (gates[k - 1]['node'] - entry) % count)
    crossings = lane_crossings(track, pit)
    need([c[0] for c in crossings] == expected, f'pit lane: crosses gates {[c[0] for c in crossings]} but the racing line between its entry and exit has {expected}')
    for order, _, lateral in crossings:
        g = gates[order - 1]
        n = points[g['node'] - 1]
        half = n.get('width', track['width']) / 2 + n.get('shoulder', track['shoulder'])
        lo, hi = g.get('span', [-half, half])
        need(lo <= lateral <= hi, f'pit lane: crossing of gate {order} at {lateral:.1f} m lies outside the gate span')
    for g in gates:
        if 'span' in g:
            lo, hi = g['span']
            need(isinstance(lo, (int, float)) and isinstance(hi, (int, float)) and lo < 0 < hi, f'{g.get("id")}: invalid gate span')
            need(g['order'] in expected, f'{g.get("id")}: gate span on a gate the pit lane does not cross')
    # Bays, markers.
    bays = pit.get('bays', [])
    need(len(bays) >= MIN_BAYS and len({b.get('id') for b in bays}) == len(bays), f'pit lane: needs at least {MIN_BAYS} distinct bays')
    need(all(bays[i]['s'] + 8 <= bays[i + 1]['s'] for i in range(len(bays) - 1)), 'pit lane: bays must be at least 8 m apart and ascending')
    need(all(in_lane(pit, b['x'], b['z']) for b in bays), 'pit lane: a bay stop lies outside the lane')
    markers = {m.get('id'): m for m in pit.get('markers', [])}
    need(all(name in markers for name in MARKERS) and all(b['id'] in markers for b in bays), 'pit lane: missing marker hooks')
    if all(name in markers for name in MARKERS) and bays:
        order = [markers['pit_entry']['s'], markers['pit_speed_start']['s'], bays[0]['s'], bays[-1]['s'], markers['pit_speed_end']['s'], markers['pit_exit']['s']]
        need(order == sorted(order), 'pit lane: markers must run entry, speed start, bays, speed end, exit')
    # Respawns: inside the lane, ascending, and the gate they belong to is the last one the lane has crossed at that point.
    spawns = pit.get('respawns', [])
    need(bool(spawns) and all(spawns[i]['s'] < spawns[i + 1]['s'] for i in range(len(spawns) - 1)), 'pit lane: respawns must be ascending')
    need(all(in_lane(pit, r['x'], r['z'], 0) for r in spawns), 'pit lane: a respawn lies outside the lane')
    need(all(spawns[i + 1]['s'] - spawns[i]['s'] <= 60 for i in range(len(spawns) - 1)), 'pit lane: respawns are more than 60 m apart')
    for r in spawns:
        passed = [c[0] for c in crossings if c[1] <= r['s']]
        want = passed[-1] if passed else ((expected[0] - 2) % len(gates) + 1 if expected else 0)
        need(r.get('gate') == want, f'pit lane: respawn {r.get("id")} belongs to gate {r.get("gate")}, the lane has passed gate {want} there')
    need(all(len(w.get('points', [])) >= 2 for w in pit.get('walls', [])) and bool(pit.get('walls')), 'pit lane: walls missing')
    need(all(o.get('side') in (-1, 1) and o.get('from', 0) <= o.get('to', -1) for o in pit.get('openings', [])), 'pit lane: invalid barrier opening')
