"""Pit lane content rules (track.json `pitlane`, checkpoint `span`): a pit lane is a second way through the same checkpoints.

The rules are the anti-exploit contract, written as data checks so a retune cannot silently open a shortcut:
  * the lane crosses exactly the gates that lie on the racing line between its entry and exit node, once each, in lap order, inside their `span`
    (no skipped gate, no second finish crossing, no credit for a gate the lane does not reach);
  * the lane is longer than the racing line it replaces (`MIN_RATIO`): it can never be the fast way round;
  * walls, openings, bays, markers and respawns are consistent with the lane (a respawn lies inside the lane and in the interval of its gate).
"""
import json
import math
from pathlib import Path

MIN_RATIO = 1.1
MIN_WIDTH = 6.0
MIN_BAYS = 4
MARKERS = ('pit_entry', 'pit_speed_start', 'pit_speed_end', 'pit_exit')
# Entry contract (Sprint 6 P01). Thresholds are the measured data of the five lanes (heading difference at the mouth <= 3.6 deg, turn per lane point <= 7.5 deg,
# limit reached 2.9..20.2 m before the gantry) with a little room, not a wish: a retune that crosses them changes how the mouth drives.
ENTRY_HEADING = math.radians(10)     # the lane leaves the racing line along its own heading: nobody turns round to pit
LANE_TURN = math.radians(30)         # largest change of heading between two lane segments (no hairpin, no reversing)
LIMIT_LEAD = 21.0                    # the enforced limit is reached at most this far before the gantry that announces it, never after it (Iron Chorus 18.2, Razorline 14.4, Cathedral 20.2: ideal is under 8 m,
#                                      but the lane speeds are generated (tools/asset_import/tracks/*_pit.py) and part of the GLB geometry signature: moving them is a spec change plus a Blender rebuild of the track)
GANTRY_REACH = 1.0                   # the entry gantry stands on the speed_start marker (it cannot stand earlier: its pylons would be in the racing road)
WALL_START = 10.0                    # the wall between lane and racing road starts at most this far behind the gantry (the gantry's pylons close the mouth up to there)
SIGN_REACH = 60.0                    # the entry sign stands within this many metres of the lane along the lane's first stretch
BOARD_MIN, BOARD_MAX = 18.0, 70.0    # the approach board stands this far before the mouth along the road, metres
# Slot contract (Sprint 6 P02): twelve named bays per lane, each with room for a kart, for the kart beside it and for the traffic that passes it.
# Kart numbers: half width 1.6 m (a kart rests 2.05 m from a pit wall's centre line, the wall is 0.9 m thick: tuning radius 0.85 m is only the wall sensor), length 3.4 m (the longest
# kart body of the twelve is 3.22 m; the wheels' protrusion is UNKNOWN and covered by the margins below). They are conservative, not measured per kart.
BAYS = 12
KART_WIDTH, KART_LENGTH = 3.2, 3.4
POCKET_MARGIN = 0.4                  # the service pocket is at least this much deeper than the kart is wide
NEIGHBOUR_GAP = 1.0                  # two karts that both stop as far from their bay as stop_radius allows, towards each other, still leave this much between them
PASS_MARGIN = 0.8                    # the free lane beside a stopped kart is two kart widths plus this
MIN_LANE_RADIUS = 25.0               # smallest radius of the lane's centre line from the mouth to the last bay (measured 30 m on all five)
RUN_IN_SLOTS = 3                     # the run-in from the speed zone to the first bay holds at least this many queue gaps
# Stop pose contract (Sprint 6 P03): the pose the service needs (pitstop.json stop_heading_deg / stop_across / stop_along, all in the bay's own frame) leaves the kart's body inside the garage.
BACK_CLEAR = 0.5                     # the kart body at the edge of its pose window stays this far from the garage's back wall
LANE_PROTRUDE = 0.5                  # ... and may reach this far past the garage's lane-side edge into the lane (the lane keeps its passing room, see PASS_MARGIN)
WALL_CONTACT = 2.05                  # a kart pressed against a pit wall rests this far from the wall's centre line (measured in the engine, see game/core/pit/bay_path.lua)
# Exit contract (Sprint 6 P06), from the five lanes (lane ends 4.5..7.2 m from the racing line, joins at 2.2..2.6 degrees, wall-free last stretch 38..53 m, lane end speed 0.78..0.88 of the road's).
EXIT_HEADING = math.radians(10)      # the lane's last segment joins the racing line within this angle of the road's own heading (nobody is pushed across it)
EXIT_REACH = 8.0                     # the lane ends this close to the racing line (the merge lands on the road, not beside it)
EXIT_OPEN = 30.0                     # the last stretch of the lane has no wall towards the road for at least this long (room to join; the kart does not leave the lane through a wall)
EXIT_SPEED = 0.7                     # the lane's last point is at least this share of the racing line's speed there (the speed transition at the merge is not a cliff)
KART_RADIUS = 0.85                   # the kart's collision sphere (game/core/kart/kart.collisionobject)
LANE_KEEP = 1.0                      # P08: no solid prop closer than this to the lane's centre line: a kart that drives the middle never touches decor (tools/asset_import/ghost_colliders.py trims to it)
RESPAWN_CLEAR = KART_RADIUS + 0.3    # P08: a respawned kart stands at least this far from every solid (pit wall piece or prop box), centre to box edge
RESPAWN_HEADING = math.radians(5)    # P08: and faces along the lane
MAX_STOP_HEADING = 15.0              # degrees: a kart turned more than this is not parked, whatever the pocket allows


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
    entry_rules(track, need)
    exit_rules(track, need)
    slot_rules(track, need)
    pose_rules(track, need)
    boundary_rules(track, need)


def _box_gap(box, x, z):
    """Metres from (x, z) to the edge of a collision box (x, y, z, width, height, depth, yaw, pitch) in the ground plane; 0 inside it."""
    bx, _, bz, w, _, d, yaw = box[:7]
    lx = (x - bx) * math.cos(yaw) - (z - bz) * math.sin(yaw)
    lz = (x - bx) * math.sin(yaw) + (z - bz) * math.cos(yaw)
    return math.hypot(max(abs(lx) - w / 2, 0), max(abs(lz) - d / 2, 0))


def lane_samples(pit, step=0.5):
    pts, out = pit['points'], []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.hypot(b['x'] - a['x'], b['z'] - a['z']) / step))
        out += [(a['x'] + (b['x'] - a['x']) * i / n, a['z'] + (b['z'] - a['z']) * i / n) for i in range(n)]
    return out + [(pts[-1]['x'], pts[-1]['z'])]


def boundary_rules(track, need):
    """Boundary and collision contract of the lane (Sprint 6 P08).

    * The bay zone is closed towards the racing road: between the first and the last bay no station of the lane sees the road without a pit wall in between (no pit cut).
    * Decor is not in the way: every collision box of a landmark (gantry pylons, nose pieces, barrier connectors) stays LANE_KEEP away from the lane's centre line.
    * A respawn stands clear of every solid, faces along the lane and sits on its centre line."""
    from track_geometry import landmark_geometry, pit_walls
    pit = track['pitlane']
    bays = pit.get('bays', [])
    if bays:
        open_ = unwalled(track, pit, bays[0]['s'], bays[-1]['s'], 1.0)
        need(not open_, f'pit lane: the bay zone is open towards the racing road at lane station {open_[:3]} m (a kart could cut across)')
    try:
        named = [(g[0], g[1:]) for g in landmark_geometry(track)]
    except (KeyError, TypeError, ValueError):
        named = []                                            # a malformed landmark is reported by its own check; no box rule on broken data
    named = [(n, b) for n, b in named if all(isinstance(v, (int, float)) and math.isfinite(v) for v in b)]
    solids = [b for _, b in named]
    centre = lane_samples(pit)
    near = sorted((min(_box_gap(b, x, z) for x, z in centre), n) for n, b in named)
    if near:
        need(near[0][0] >= LANE_KEEP, f'pit lane: collision box {near[0][1]} is {near[0][0]:.2f} m from the lane centre line (at least {LANE_KEEP:.1f} m: a kart would scrape decor)')
    boxes = solids + list(pit_walls(track))
    for r in pit.get('respawns', []):
        gap = min(_box_gap(b, r['x'], r['z']) for b in boxes)
        need(gap >= RESPAWN_CLEAR, f'pit lane: respawn {r.get("id")} stands {gap:.2f} m from a solid (at least {RESPAWN_CLEAR:.2f} m)')
        best = min(range(len(pit['points']) - 1), key=lambda i: _seg_gap(pit['points'], i, r['x'], r['z']))
        a, b = pit['points'][best], pit['points'][best + 1]
        turn = abs((math.atan2(b['x'] - a['x'], b['z'] - a['z']) - r['yaw'] + math.pi) % (2 * math.pi) - math.pi)
        need(turn <= RESPAWN_HEADING, f'pit lane: respawn {r.get("id")} faces {math.degrees(turn):.0f} degrees off the lane')


def _seg_gap(pts, i, x, z):
    a, b = pts[i], pts[i + 1]
    dx, dz = b['x'] - a['x'], b['z'] - a['z']
    u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / ((dx * dx + dz * dz) or 1)))
    return math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)


def _segment_cross(p, q, a, b):
    """True when the segment p-q touches or crosses a-b (a point exactly on a wall vertex still counts: the walls are polylines with round vertices)."""
    def o(u, v, w):
        return (v[0] - u[0]) * (w[1] - u[1]) - (v[1] - u[1]) * (w[0] - u[0])
    d1, d2, d3, d4 = o(p, q, a), o(p, q, b), o(a, b, p), o(a, b, q)
    return d1 * d2 <= 0 and d3 * d4 <= 0


def _nearest_node(track, x, z):
    pts = track['points']
    return min(range(len(pts)), key=lambda i: (pts[i]['x'] - x) ** 2 + (pts[i]['z'] - z) ** 2)


def lane_station(pit, s):
    """(x, z) at arclength s of the lane centre line."""
    pts, run = pit['points'], 0.0
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if run + seg >= s:
            u = (s - run) / seg if seg else 0.0
            return a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u
        run += seg
    return pts[-1]['x'], pts[-1]['z']


def unwalled(track, pit, s0, s1, step=2.0):
    """Lane stations in [s0, s1] from which a straight line to the nearest racing-line node meets no pit wall: where a kart could cross between lane and road."""
    walls = [[tuple(q) for q in w['points']] for w in pit.get('walls', [])]
    points, out, s = track['points'], [], s0
    while s <= s1:
        x, z = lane_station(pit, s)
        n = points[_nearest_node(track, x, z)]
        if not any(_segment_cross((x, z), (n['x'], n['z']), w[k], w[k + 1]) for w in walls for k in range(len(w) - 1)):
            out.append(round(s, 1))
        s += step
    return out


def limit_start(pit):
    """Arclength of the first lane point whose speed is below the speed the lane starts with: where the limit is reached."""
    pts, run, first = pit['points'], 0.0, pit['points'][0]['speed']
    for a, b in zip(pts, pts[1:]):
        run += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if b['speed'] < first - 1e-6:
            return run
    return None


def entry_rules(track, need):
    """The way into the lane: it starts on the racing line, never needs a reversal, announces the limit it enforces, and is walled off from the road after the mouth."""
    pit = track['pitlane']
    points, pts = track['points'], pit['points']
    count = len(points)
    node, nxt = points[pit['entry_node'] - 1], points[pit['entry_node'] % count]
    road_yaw = math.atan2(nxt['x'] - node['x'], nxt['z'] - node['z'])
    lane_yaw = math.atan2(pts[1]['x'] - pts[0]['x'], pts[1]['z'] - pts[0]['z'])
    mouth = math.hypot(pts[0]['x'] - node['x'], pts[0]['z'] - node['z'])
    need(mouth <= .5, f'pit entry: the lane starts {mouth:.1f} m from the racing line at its entry node')
    turn = abs((lane_yaw - road_yaw + math.pi) % (2 * math.pi) - math.pi)
    need(turn <= ENTRY_HEADING, f'pit entry: the lane leaves the racing line at {math.degrees(turn):.0f} degrees, a kart would have to turn round')
    yaws = _headings(pts)
    worst = max((abs((b - a + math.pi) % (2 * math.pi) - math.pi) for a, b in zip(yaws, yaws[1:])), default=0)
    need(worst <= LANE_TURN, f'pit entry: the lane turns {math.degrees(worst):.0f} degrees between two points (a hairpin: reversing)')
    need(pts[0]['speed'] <= node.get('speed', pts[0]['speed']), f'pit entry: the lane starts at {pts[0]["speed"]:.1f} m/s, faster than the racing line ({node.get("speed")}) it leaves')
    # The limit: a monotone profile into the bays, reached at the gantry that announces it (the marker), never earlier than the gantry's reach.
    bays = pit.get('bays', [])
    markers = {m.get('id'): m for m in pit.get('markers', [])}
    start = markers.get('pit_speed_start')
    run, previous, rising = 0.0, pts[0]['speed'], False
    for a, b in zip(pts, pts[1:]):
        run += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if bays and run <= bays[0]['s'] and b['speed'] > previous + 1e-6:
            rising = True
        previous = b['speed']
    need(not rising, 'pit entry: the lane speeds up again before the first bay')
    if start:
        reached = limit_start(pit)
        need(reached is not None, 'pit entry: the lane never lowers its speed, there is no limit')
        if reached is not None:
            lead = start['s'] - reached
            need(-.5 <= lead <= LIMIT_LEAD, f'pit entry: the limit is reached {lead:.1f} m before the speed_start marker (gantry); it must be within 0..{LIMIT_LEAD:.0f} m')
        # Walls: from just behind the gantry to the exit limit nothing lets a kart cross between the lane and the racing road.
        end = markers.get('pit_speed_end', {}).get('s')
        if end:
            gaps = unwalled(track, pit, start['s'], end, 1.0)
            late = [g for g in gaps if g > start['s'] + WALL_START]
            need(not late, f'pit entry: no wall between lane and racing road at lane stations {late[:3]} (more than {WALL_START:.0f} m behind the gantry)')
    # Signage: the gantry stands on the marker, the entry sign close to the mouth.
    marks = track.get('landmarks', [])
    gantry = [m for m in marks if 'pit_gantry_entry' in m.get('id', '')]
    need(len(gantry) == 1, f'pit entry: expected one entry gantry landmark, found {len(gantry)}')
    if gantry and start:
        g = gantry[0]['position']
        need(math.hypot(g['x'] - start['x'], g['z'] - start['z']) <= GANTRY_REACH, 'pit entry: the entry gantry is not on the speed_start marker')
    signs = [m for m in marks if m.get('id', '').startswith('pit_sign_entry')]
    need(len(signs) == 1, f'pit entry: expected one pit_sign_entry landmark, found {len(signs)}')
    if signs:
        p = signs[0]['position']
        near = min(math.hypot(p['x'] - q['x'], p['z'] - q['z']) for q in pts[: max(2, int(SIGN_REACH // 4))])
        need(near <= 20.0, f'pit entry: the entry sign is {near:.0f} m from the first {SIGN_REACH:.0f} m of the lane')
    # A board on the racing road itself, 18 to 70 m before the mouth, outside the barrier: the first thing a driver reads of the lane.
    boards = [m for m in marks if m.get('id', '').startswith('pit_sign_approach')]
    need(len(boards) == 1, f'pit entry: expected one pit_sign_approach landmark before the mouth, found {len(boards)}')
    if boards:
        p = boards[0]['position']
        road = track['points']
        n, mouth = len(road), pit['entry_node'] - 1
        i = _nearest_node(track, p['x'], p['z'])
        behind = (road[mouth].get('distance', 0.0) - road[i].get('distance', 0.0)) % track.get('length', 1e9) if 'distance' in road[mouth] else None
        if behind is None:
            behind = sum(math.hypot(road[(k + 1) % n]['x'] - road[k % n]['x'], road[(k + 1) % n]['z'] - road[k % n]['z']) for k in range(i, i + (mouth - i) % n))
        need(BOARD_MIN <= behind <= BOARD_MAX, f'pit entry: the approach board is {behind:.0f} m before the mouth, expected {BOARD_MIN:.0f} to {BOARD_MAX:.0f} m')
        edge = road[i]['width'] / 2 + road[i].get('shoulder', track.get('shoulder', 0.0))
        need(math.hypot(p['x'] - road[i]['x'], p['z'] - road[i]['z']) >= edge + 2.0, 'pit entry: the approach board stands on the racing road')


def _pitstop_numbers():
    data = json.loads((Path(__file__).resolve().parents[2] / 'game/content/foundation/pitstop.json').read_text())
    return data['pitstop']


def _circumradius(a, b, c):
    ab, bc, ca = math.hypot(b['x'] - a['x'], b['z'] - a['z']), math.hypot(c['x'] - b['x'], c['z'] - b['z']), math.hypot(a['x'] - c['x'], a['z'] - c['z'])
    area = abs((b['x'] - a['x']) * (c['z'] - a['z']) - (c['x'] - a['x']) * (b['z'] - a['z'])) / 2
    return math.inf if area < 1e-9 else ab * bc * ca / (4 * area)


def exit_rules(track, need):
    """The way out of the lane (P06): it joins the racing line along the road's heading, ends on the road, is open towards it over a stretch, and does not drop the kart in at a crawl."""
    pit = track['pitlane']
    points, pts = track['points'], pit['points']
    count = len(points)
    node = points[pit['exit_node'] - 1]
    prev, nxt = points[(pit['exit_node'] - 2) % count], points[pit['exit_node'] % count]
    road_yaw = math.atan2(nxt['x'] - prev['x'], nxt['z'] - prev['z'])
    lane_yaw = math.atan2(pts[-1]['x'] - pts[-2]['x'], pts[-1]['z'] - pts[-2]['z'])
    turn = abs((lane_yaw - road_yaw + math.pi) % (2 * math.pi) - math.pi)
    need(turn <= EXIT_HEADING, f'pit exit: the lane joins the racing line at {math.degrees(turn):.0f} degrees, a kart would be pushed across it')
    reach = math.hypot(pts[-1]['x'] - node['x'], pts[-1]['z'] - node['z'])
    need(reach <= EXIT_REACH, f'pit exit: the lane ends {reach:.1f} m from the racing line at its exit node (at most {EXIT_REACH:.0f} m)')
    run = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pts, pts[1:]))
    open_ = unwalled(track, pit, max(0.0, run - 80.0), run, 1.0)
    tail = 0.0
    for a, b in zip(reversed(open_[:-1]), reversed(open_[1:])) if open_ else []:
        if abs((b - a) - 1.0) > 1e-6: break
        tail += 1.0
    need(open_ and abs(open_[-1] - run) <= 1.5 and tail >= EXIT_OPEN, f'pit exit: only {tail:.0f} m of the lane end are open towards the racing line (at least {EXIT_OPEN:.0f} m)')
    if node.get('speed'):
        need(pts[-1]['speed'] >= EXIT_SPEED * node['speed'], f'pit exit: the lane ends at {pts[-1]["speed"]:.1f} m/s, below {EXIT_SPEED:.0%} of the racing line ({node["speed"]:.1f} m/s)')


def slot_rules(track, need):
    """Twelve stable, separate, drivable slots (Sprint 6 P02): names, spacing, footprint, passing room, steering radius and the run-in."""
    pit = track['pitlane']
    bays, pts = pit.get('bays', []), pit['points']
    need(len(bays) == BAYS, f'pit slots: expected {BAYS} bays, found {len(bays)}')
    names = [f'pit_bay_{i + 1:02d}' for i in range(len(bays))]
    need([b.get('id') for b in bays] == names, 'pit slots: the bay ids must be pit_bay_01.. in lane order (the slot id is its name and its place)')
    markers = [m for m in pit.get('markers', []) if str(m.get('id', '')).startswith('pit_bay_')]
    need(sorted(m['id'] for m in markers) == sorted(names), 'pit slots: every bay has exactly one marker of its name')
    need(all(abs(m['s'] - b['s']) < 0.5 for b in bays for m in markers if m['id'] == b['id']), 'pit slots: a bay marker is not at its bay station')
    if len(bays) < 2:
        return
    data = _pitstop_numbers()
    pitch = [b2['s'] - b1['s'] for b1, b2 in zip(bays, bays[1:])]
    need(max(pitch) - min(pitch) < 0.5, 'pit slots: the bays are not evenly spaced')
    need(min(pitch) - 2 * data['stop_radius'] - KART_LENGTH >= NEIGHBOUR_GAP,
         f'pit slots: two karts stopping {data["stop_radius"]} m off their bay towards each other leave {min(pitch) - 2 * data["stop_radius"] - KART_LENGTH:.1f} m, need {NEIGHBOUR_GAP} m')
    for b in bays:
        zone, garage = b['zone'], b['garage']
        need(zone['depth'] >= KART_WIDTH + POCKET_MARGIN, f'{b["id"]}: the service pocket is {zone["depth"]} m deep for a {KART_WIDTH} m kart')
        need(zone['width'] >= KART_LENGTH, f'{b["id"]}: the service pocket is {zone["width"]} m long for a {KART_LENGTH} m kart')
        need(garage['width'] <= min(pitch) + 1e-6, f'{b["id"]}: the garage ({garage["width"]} m) is wider than the bay pitch ({min(pitch):.1f} m)')
        need(math.hypot(b['x'] - b['lane']['x'], b['z'] - b['lane']['z']) > zone['depth'] / 2, f'{b["id"]}: the pocket is not beside the lane')
    # Passing room: beside a kart stopped in its pocket the rest of the drivable lane holds two karts side by side.
    run, stations = 0.0, [0.0]
    for a, b in zip(pts, pts[1:]):
        run += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        stations.append(run)
    for b in bays:
        i = max(0, min(len(pts) - 2, max(k for k in range(len(stations) - 1) if stations[k] <= b['s'])))
        a, c = pts[i], pts[i + 1]
        yaw = math.atan2(c['x'] - a['x'], c['z'] - a['z'])
        lateral = (b['x'] - b['lane']['x']) * math.cos(yaw) - (b['z'] - b['lane']['z']) * math.sin(yaw)     # right-positive
        u = (b['s'] - stations[i]) / max(1e-9, stations[i + 1] - stations[i])
        left, right = a['left'] + (c['left'] - a['left']) * u, a['right'] + (c['right'] - a['right']) * u
        if lateral < 0:                                       # pocket on the left: the pocket's inner edge, then the rest of the lane up to the right edge
            free = right - (lateral + b['zone']['depth'] / 2)
        else:
            free = (lateral - b['zone']['depth'] / 2) + left
        need(free >= 2 * KART_WIDTH + PASS_MARGIN, f'{b["id"]}: {free:.1f} m of lane stay free beside a stopped kart, two karts need {2 * KART_WIDTH + PASS_MARGIN:.1f} m')
    # Steering radius: the lane's centre line between the mouth and the last bay is no tighter than the kart can follow.
    last = bays[-1]['s']
    radii = [_circumradius(pts[k - 1], pts[k], pts[k + 1]) for k in range(1, len(pts) - 1) if stations[k] <= last]
    need(not radii or min(radii) >= MIN_LANE_RADIUS, f'pit slots: the lane bends with a radius of {min(radii) if radii else 0:.0f} m before the last bay, the kart needs {MIN_LANE_RADIUS:.0f} m')
    start = next((m['s'] for m in pit.get('markers', []) if m.get('id') == 'pit_speed_start'), 0.0)
    need(bays[0]['s'] - start >= RUN_IN_SLOTS * data['queue_gap'], f'pit slots: the run-in to the first bay is {bays[0]["s"] - start:.0f} m, it holds {RUN_IN_SLOTS} queue gaps ({RUN_IN_SLOTS * data["queue_gap"]:.0f} m)')


def _wall_distance(walls, x, z):
    best = math.inf
    for wall in walls or []:
        pts = wall['points']
        for p, q in zip(pts, pts[1:]):
            ax, az, bx, bz = (p[0], p[1], q[0], q[1]) if isinstance(p, (list, tuple)) else (p['x'], p['z'], q['x'], q['z'])
            dx, dz = bx - ax, bz - az
            len2 = dx * dx + dz * dz
            u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / len2)) if len2 > 0 else 0.0
            best = min(best, math.hypot(x - (ax + dx * u), z - (az + dz * u)))
    return best


def pose_rules(track, need, data=None):
    """The stop pose of a bay (Sprint 6 P03): the window of heading, centring and speed the service needs fits the pocket, the garage and the lane around it.

    The kart is the conservative 3.2 x 3.4 m body of the slot contract. At the edge of the window (turned by `stop_heading_deg`, `stop_across` off the bay's axis, `stop_along` along it) the body stays
    inside the garage with BACK_CLEAR to its back wall and reaches at most LANE_PROTRUDE into the lane, two karts at the along edges of neighbouring bays keep NEIGHBOUR_GAP apart, and the kart's
    centre keeps the measured wall contact distance from every pit wall. The speed numbers must let the lane's pace reach the stop speed."""
    pit = track['pitlane']
    data = data or _pitstop_numbers()
    heading, across, along = math.radians(data['stop_heading_deg']), data['stop_across'], data['stop_along']
    need(0 < data['stop_heading_deg'] <= MAX_STOP_HEADING, f'stop pose: the heading window {data["stop_heading_deg"]} deg must be 0..{MAX_STOP_HEADING:.0f} deg')
    need(0 < data['halt_speed'] < data['stop_speed'], f'stop pose: halt_speed {data["halt_speed"]} must be below stop_speed {data["stop_speed"]} (the service starts only after the halt)')
    need(0 < data['dock_floor'] < data['stop_speed'], f'stop pose: the dock pace floor {data["dock_floor"]} m/s must be below the stop speed {data["stop_speed"]} m/s, or the lane never lets a kart reach the stop window')
    need(data['dock_gain'] > 0 and data['dock_look'] > 0, 'stop pose: dock_gain and dock_look must be positive')
    need(0 <= data['dock_hold'] <= data['stop_along'], f'stop pose: dock_hold {data["dock_hold"]} m must lie within the along window (stop_along {data["stop_along"]} m), or the stop happens at its edge')
    reach = (KART_WIDTH * math.cos(heading) + KART_LENGTH * math.sin(heading)) / 2 + across      # half depth the body can reach from the bay's axis
    extent = (KART_LENGTH * math.cos(heading) + KART_WIDTH * math.sin(heading)) / 2 + along      # half length along the lane
    bays = pit.get('bays', [])
    pitch = [b2['s'] - b1['s'] for b1, b2 in zip(bays, bays[1:])]
    if pitch:
        need(min(pitch) - 2 * extent >= NEIGHBOUR_GAP, f'stop pose: two karts at the along edge of neighbouring bays leave {min(pitch) - 2 * extent:.1f} m, need {NEIGHBOUR_GAP} m')
    for b in bays:
        zone, garage = b['zone'], b['garage']
        yaw = b.get('yaw', 0.0)
        side = 1.0 if (b['x'] - b['lane']['x']) * math.cos(yaw) - (b['z'] - b['lane']['z']) * math.sin(yaw) > 0 else -1.0     # which side of the lane the pocket is on
        offset = ((garage['x'] - b['x']) * math.cos(yaw) - (garage['z'] - b['z']) * math.sin(yaw)) * side                    # garage centre, away from the lane
        back, lane_edge = garage['depth'] / 2 + offset, garage['depth'] / 2 - offset
        need(reach <= back - BACK_CLEAR, f'{b["id"]}: a kart at the edge of the stop pose reaches {reach:.2f} m from the axis, the garage wall is {back:.2f} m away (needs {BACK_CLEAR} m clear)')
        need(reach - lane_edge <= LANE_PROTRUDE, f'{b["id"]}: a kart at the edge of the stop pose reaches {reach - lane_edge:.2f} m into the lane, at most {LANE_PROTRUDE} m')
        need(extent <= zone['width'] / 2, f'{b["id"]}: a kart at the edge of the stop pose reaches {extent:.2f} m along the lane, the pocket holds {zone["width"] / 2:.1f} m')
        worst = min(_wall_distance(pit.get('walls'), b['x'] + dx * math.cos(yaw) * across + dz * math.sin(yaw) * along, b['z'] - dx * math.sin(yaw) * across + dz * math.cos(yaw) * along)
                    for dx in (-1, 1) for dz in (-1, 1))
        need(worst >= WALL_CONTACT, f'{b["id"]}: the kart centre at the edge of the stop pose is {worst:.2f} m from a pit wall, a kart rests {WALL_CONTACT} m from it')
