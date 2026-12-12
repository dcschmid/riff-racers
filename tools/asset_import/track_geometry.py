"""Static track geometry shared by the Bullet scene generator and the Blender build.

Pieces are tuples (x, y, z, width, height, length, yaw, pitch) in metres, Y-up, +Z forward.
Straight runs are merged into long boxes so a ~1.3 km lap stays within the collision budget;
curves keep one box per node so barriers follow the racing line.
"""
import math

STEP_TOLERANCE = math.radians(.7)
TOTAL_TOLERANCE = math.radians(2.0)
MERGE_LIMIT = 30.0
GRADE_STEP = .012        # elevated runs merge only while the slope stays nearly constant
GRADE_TOTAL = .03
MAX_GRADE = .12          # validator limit for the main racing line


def angle_diff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def shoulder_at(track, point):
    return point.get('shoulder', track['shoulder'])


def has_elevation(track):
    """True when any racing node carries a height `y` (flat tracks never write the key)."""
    return any('y' in p for p in track['points'])


def segments(track):
    points, count = track['points'], len(track['points'])
    out = []
    for i, p in enumerate(points):
        q = points[(i + 1) % count]
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        out.append(dict(node=i + 1, p=p, q=q, length=math.hypot(dx, dz), yaw=math.atan2(dx, dz),
                        width=p.get('width', track['width']), shoulder=shoulder_at(track, p),
                        y=p.get('y', 0), dy=q.get('y', 0) - p.get('y', 0)))
    return out


def grade(s):
    return s.get('dy', 0) / s['length'] if s['length'] else 0


def wall_gap(track, node, sign):
    """True where a route opening (or a pit lane mouth / tail) removes the barrier on this side (node = 1-based segment start)."""
    pit = track.get('pitlane')
    if pit and any(g.get('side', 1) == sign and g['from'] <= node <= g['to'] for g in pit.get('openings', [])):
        return True
    for r in track.get('shortcuts', []):
        gaps = r.get('openings')
        if gaps is None:
            if sign == 1 and r['node'] - 2 <= node <= r['exit_node'] + 1:
                return True
            continue
        if any(g.get('side', 1) == sign and g['from'] <= node <= g['to'] for g in gaps):
            return True
    return False


def merge(items, key):
    groups = []
    for s in items:
        g = groups[-1] if groups else None
        if (g and key(g[0]) == key(s) and abs(angle_diff(g[-1]['yaw'], s['yaw'])) <= STEP_TOLERANCE
                and abs(angle_diff(g[0]['yaw'], s['yaw'])) <= TOTAL_TOLERANCE
                and abs(grade(g[-1]) - grade(s)) <= GRADE_STEP and abs(grade(g[0]) - grade(s)) <= GRADE_TOTAL
                and sum(x['length'] for x in g) + s['length'] <= MERGE_LIMIT):
            g.append(s)
        else:
            groups.append([s])
    return groups


def chord(group):
    a, b = group[0]['p'], group[-1]['q']
    dx, dz = b['x'] - a['x'], b['z'] - a['z']
    return (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2, math.hypot(dx, dz), math.atan2(dx, dz)


def rise(group):
    """(mid height, total rise) of a merged run; both 0 for flat tracks."""
    y0 = group[0].get('y', 0)
    dy = sum(s.get('dy', 0) for s in group)
    return y0 + dy / 2, dy


def elevated(group):
    return any(s.get('y', 0) or s.get('dy', 0) for s in group)


def pitch_of(length, dy):
    return -math.atan2(dy, length) if dy else 0


def road_slabs(track, segs=None):
    """[(piece, raised)] road slabs of the lap: one per merged run (raised: the run lies above the ground, so a deck slab lies under it)."""
    segs = segs or segments(track)
    out = []
    groups = merge(segs, lambda s: s['width'])
    for gi, g in enumerate(groups):
        x, z, length, yaw = chord(g)
        if track.get('corner_miter'):
            x, z, length = widen(x, z, length, yaw, g[0]['width'] / 2, groups[gi - 1][-1]['yaw'], g[0]['yaw'], g[-1]['yaw'], groups[(gi + 1) % len(groups)][0]['yaw'])
        if elevated(g):
            ym, dy = rise(g)
            out.append(((x, ym - .16, z, g[0]['width'], .32, math.hypot(length, dy) + .45, yaw, pitch_of(length, dy)), True))
            continue
        out.append(((x, -.16, z, g[0]['width'], .32, length + .45, yaw, 0), False))
    return out


def geometry(track):
    segs = segments(track)
    road = [piece for piece, raised in road_slabs(track, segs)]
    walls = []
    for sign in (-1, 1):
        kept = [s for s in segs if not wall_gap(track, s['node'], sign)]
        # Never merge across a removed segment: break groups on node discontinuity.
        runs, run = [], []
        for s in kept:
            if run and s['node'] != run[-1]['node'] + 1:
                runs.append(run); run = []
            run.append(s)
        if run:
            runs.append(run)
        for r in runs:
            groups = merge(r, lambda s: (s['width'], s['shoulder']))
            for gi, g in enumerate(groups):
                x, z, length, yaw = chord(g)
                offset = sign * (g[0]['width'] / 2 + g[0]['shoulder'])
                if track.get('corner_miter'):
                    # The barrier line on the outside of a bend is longer than the chord of the road: without this every piece leaves a gap to the next one (up to 1.4 m on a 24 m bend,
                    # and a kart is 1.7 m wide). Extend the piece on the outside of each corner to the mitre of the two offset lines.
                    start = mitre(groups[gi - 1][-1]['yaw'], g[0]['yaw'], offset) if gi else 0.0
                    end = mitre(g[-1]['yaw'], groups[gi + 1][0]['yaw'], offset) if gi + 1 < len(groups) else 0.0
                    x, z, length = x + math.sin(yaw) * (end - start) / 2, z + math.cos(yaw) * (end - start) / 2, length + start + end
                if elevated(g):
                    ym, dy = rise(g)
                    walls.append((x + math.cos(yaw) * offset, ym + .65, z - math.sin(yaw) * offset, .5, 1.5,
                                  math.hypot(length, dy) + .5, yaw, pitch_of(length, dy)))
                    continue
                walls.append((x + math.cos(yaw) * offset, .65, z - math.sin(yaw) * offset, .5, 1.5, length + .5, yaw, 0))
    return road, walls, ramps(track)


def widen(x, z, length, yaw, half, prev_yaw, first_yaw, last_yaw, next_yaw, cap=2.4):
    """A slab as wide as the road (`half` either side of its chord) leaves a wedge-shaped hole to the next slab on the outside of every corner; lengthen it at each end by half * tan(turn / 2).
    Returns the new (x, z, length): the slab grows by the same amount at both ends, so its middle stays where it is."""
    start = min(cap, half * math.tan(abs(angle_diff(first_yaw, prev_yaw)) / 2))
    end = min(cap, half * math.tan(abs(angle_diff(next_yaw, last_yaw)) / 2))
    return x + math.sin(yaw) * (end - start) / 2, z + math.cos(yaw) * (end - start) / 2, length + start + end


def mitre(before, after, offset, cap=1.6):
    """Metres a wall piece at the lateral `offset` must reach past a corner (heading `before` -> `after`) to meet its neighbour: 0 on the inside of the bend, offset * tan(turn / 2) on the outside."""
    turn = angle_diff(after, before)
    if turn * offset > 0:           # a positive turn bends toward the positive lateral side: that side is the inside and its pieces overlap anyway
        return 0.0
    return min(cap, abs(offset) * math.tan(abs(turn) / 2))


def collision_slabs(track):
    """(roads, decks) of the Bullet scene. A raised run has a road slab under the asphalt and a deck slab under the asphalt and its shoulders: two boxes for one surface. A track with
    `corner_miter` keeps the deck only (its top lifted to the height of the asphalt: 4 cm) and drops the road slab of every raised run, which halves the colliders of a raised lap.
    The visuals (circuit() in tools/blender/build.py) keep both. Other tracks: both, as ever."""
    roads = [piece for piece, raised in road_slabs(track)]
    decks = deck_geometry(track)
    if not track.get('corner_miter'):
        return roads, decks
    return [piece for piece, raised in road_slabs(track) if not raised], [(x, y + .04, z, w, h, d, yaw, pitch) for x, y, z, w, h, d, yaw, pitch in decks]


def deck_geometry(track):
    """Collision/visual deck under the shoulders of elevated runs only (flat tracks: terrain catches them)."""
    out = []
    if not has_elevation(track):
        return out
    groups = merge(segments(track), lambda s: (s['width'], s['shoulder']))
    for gi, g in enumerate(groups):
        if not elevated(g):
            continue
        x, z, length, yaw = chord(g)
        if track.get('corner_miter'):
            x, z, length = widen(x, z, length, yaw, g[0]['width'] / 2 + g[0]['shoulder'] + .5, groups[gi - 1][-1]['yaw'], g[0]['yaw'], g[-1]['yaw'], groups[(gi + 1) % len(groups)][0]['yaw'])
        ym, dy = rise(g)
        out.append((x, ym - .34, z, g[0]['width'] + 2 * g[0]['shoulder'] + 1.0, .6,
                    math.hypot(length, dy) + .45, yaw, pitch_of(length, dy)))
    return out


def ramp_frame(track, r):
    """(x, z, yaw, base height) of a ramp, from its main node or from a route point (route ramps)."""
    points = track['points']
    if r.get('route'):
        route = next(q for q in track['shortcuts'] if q['id'] == r['route'])
        a = route['points'][r['point']]; b = route['points'][r['point'] + 1]
        return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), a.get('y', 0)
    p, q = points[r['node'] - 1], points[r['node'] % len(points)]
    return p['x'], p['z'], math.atan2(q['x'] - p['x'], q['z'] - p['z']), p.get('y', 0)


def ramps(track):
    out = []
    for r in track['ramps']:
        px, pz, yaw, base = ramp_frame(track, r)
        offset = r.get('offset', 0)
        height = r['height'] / 2 - .12
        out.append((px + math.cos(yaw) * offset, height + base if base else height, pz - math.sin(yaw) * offset,
                    r['width'], .3, math.hypot(r['length'], r['height']), yaw, -math.atan2(r['height'], r['length'])))
    return out


def route_geometry(track):
    pieces = []
    for route in track.get('shortcuts', []):
        legs = list(zip(route['points'], route['points'][1:]))
        yaws = [math.atan2(b['x'] - a['x'], b['z'] - a['z']) for a, b in legs]
        for i, (a, b) in enumerate(legs):
            if a.get('air'):
                continue            # airborne segment of a drop route: no deck
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            dy = b.get('y', 0) - a.get('y', 0)
            x, z, box = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2, length
            if track.get('corner_miter'):       # the wedge on the outside of a kink (see geometry())
                before = yaws[i - 1] if i and not legs[i - 1][0].get('air') else yaws[i]
                after = yaws[i + 1] if i + 1 < len(legs) and not legs[i + 1][0].get('air') else yaws[i]
                x, z, box = widen(x, z, length, yaws[i], route['width'] / 2, before, yaws[i], yaws[i], after, cap=1.2)
            if route.get('deck_pit') and not a.get('open') and max(a.get('y', 0), b.get('y', 0)) > .05:
                # A solid ramp (Sprint 6 I01-T06, `deck_pit`): the leg is a block from below the ground up to the deck plane, so nothing gets under it
                # and its end face closes the pit beneath the open legs. The block hangs from the deck plane along its normal.
                tall, slope = max(a.get('y', 0), b.get('y', 0)) + .4, math.atan2(dy, length)
                shift = tall / 2 * math.sin(slope)
                pieces.append((x + math.sin(math.atan2(dx, dz)) * shift, (a.get('y', 0) + b.get('y', 0)) / 2 - tall / 2 * math.cos(slope),
                               z + math.cos(math.atan2(dx, dz)) * shift, route['width'], tall, math.hypot(box, dy) + .4,
                               math.atan2(dx, dz), -slope))
                continue
            pieces.append((x, (a.get('y', 0) + b.get('y', 0)) / 2 - .12,
                           z, route['width'], .24, math.hypot(box, dy) + .4,
                           math.atan2(dx, dz), -math.atan2(dy, length)))
    return pieces


def pit_segments(track):
    """Lane centre-line segments as merge()-able items: lane extents `left` / `right` per segment, heading and length."""
    pit = track.get('pitlane')
    out = []
    for i, (p, q) in enumerate(zip(pit['points'], pit['points'][1:])) if pit else []:
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        out.append(dict(node=i + 1, p=p, q=q, length=math.hypot(dx, dz), yaw=math.atan2(dx, dz), left=p['left'], right=p['right'], dy=0))
    return out


def pit_clearance(track, x, z):
    """Metres from (x, z) to the pit lane footprint (lane plus the apron in front of the bays); 0 inside it, infinity without a pit lane."""
    best = math.inf
    for seg in pit_segments(track):
        p = seg['p']
        lateral = (x - p['x']) * math.cos(seg['yaw']) - (z - p['z']) * math.sin(seg['yaw'])
        along = (x - p['x']) * math.sin(seg['yaw']) + (z - p['z']) * math.cos(seg['yaw'])
        best = min(best, math.hypot(max(-seg['left'] - lateral, lateral - seg['right'], 0), max(-along, along - seg['length'], 0)))
    return best


def pit_road(track):
    """Collision slabs under the pit lane (same top as the racing road, y = 0): straights merge, arcs keep one slab per segment."""
    pieces = []
    for g in merge(pit_segments(track), lambda s: (s['left'], s['right'])):
        x, z, length, yaw = chord(g)
        shift = (g[0]['right'] - g[0]['left']) / 2
        pieces.append((x + math.cos(yaw) * shift, -.16, z - math.sin(yaw) * shift, g[0]['left'] + g[0]['right'], .32, length + .45, yaw, 0))
    return pieces


def pit_walls(track):
    """Collision walls along the authored pit wall polylines (the road-side pit wall, the outer wall, the garage back wall)."""
    pieces = []
    for run in (track.get('pitlane') or {}).get('walls', []):
        segs = []
        for i, (a, b) in enumerate(zip(run['points'], run['points'][1:])):
            dx, dz = b[0] - a[0], b[1] - a[1]
            if dx or dz:
                segs.append(dict(node=i + 1, p=dict(x=a[0], z=a[1]), q=dict(x=b[0], z=b[1]), length=math.hypot(dx, dz), yaw=math.atan2(dx, dz), dy=0))
        for g in merge(segs, lambda s: 0):
            x, z, length, yaw = chord(g)
            pieces.append((x, .65, z, track['pitlane'].get('wall', .9), 1.5, length + .5, yaw, 0))
    return pieces


def main_distance(track, x, z):
    best = math.inf
    for s in segments(track):
        p = s['p']
        dx, dz = s['q']['x'] - p['x'], s['q']['z'] - p['z']
        u = max(0, min(1, ((x - p['x']) * dx + (z - p['z']) * dz) / (dx * dx + dz * dz)))
        d = math.hypot(x - p['x'] - dx * u, z - p['z'] - dz * u)
        if d - s['width'] / 2 < best:
            best = d - s['width'] / 2
    return best


def clear_route_spot(track, route, from_end=False, leg=4.5, clear=5.5, margin=2.0, step=.5):
    """(x, z, heading, y) on a shortcut's polyline, walked from its start (or its end), where both legs of a gate (`leg` metres either side of the middle) are `clear` metres beyond the
    road, plus `margin`: the first place a structure that spans the route can stand without any part of it on or beside the main road. `heading` is the direction of the walk."""
    pts = route['points'][::-1] if from_end else route['points']
    walked, found = 0.0, None
    for a, b in zip(pts, pts[1:]):
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        k = 0.0
        while k < length:
            x, z = a['x'] + (b['x'] - a['x']) * k / length, a['z'] + (b['z'] - a['z']) * k / length
            legs = [main_distance(track, x + math.cos(yaw) * s * leg, z - math.sin(yaw) * s * leg) for s in (-1, 1)]
            if found is None and min(legs) >= clear:
                found = walked + k + margin
            k += step
        if found is not None and walked + length >= found:
            u = (found - walked) / length
            return (a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, yaw, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u)
        walked += length
    return None


def ramp_supports(track):
    """The solid cheeks of every launch ramp of a masonry track (the stone body of tools/blender/circuit_masonry.ramp_bodies): one thin wall inside each edge of the plank, 1 m high, from the
    point where the visible body is half a metre high to the lip. A kart cannot drive in under the high end of a ramp from the side; the free strip beside a twin ramp keeps its full width
    (the walls stand inside the plank edges, not beside them), and a kart that enters the ramp from its tail is not touched by them.
    Boxes directly under the plank stop a riding kart (its sphere reaches lower than the ride height suggests), and walls beside the plank narrowed the centre line of the road: both cost the
    AI four seconds a lap in the first version of this pass (lap-probe), which is why the walls are what they are."""
    if not track.get('palette', {}).get('masonry'):
        return []
    out = []
    for r in track.get('ramps', []):
        px, pz, yaw, base = ramp_frame(track, r)
        length, height = r['length'], r['height']
        cx, cz = px + math.cos(yaw) * r.get('offset', 0), pz - math.sin(yaw) * r.get('offset', 0)
        start = min(.6, max(0.0, (.5 + .25 - .03) / height)) * length          # distance from the tail where the body is .5 m high
        run = length - start
        u = -length / 2 + start + run / 2
        for sign in (-1, 1):
            off = sign * (r['width'] / 2 - .12)
            out.append((cx + math.sin(yaw) * u + math.cos(yaw) * off, base + .5, cz + math.cos(yaw) * u - math.sin(yaw) * off, .24, 1.0, run, yaw, 0))
    return out


def route_walls(track):
    """Both side walls of ground-level corridors, except where they would sit on the main road.

    A bridge route with `deck_pit` (Sprint 6 I01-T06, BACKSTAGE BRIDGE) is walled the same way on every leg that is not flagged `open` (its mouth, its solid
    ramps, its merge); under the open legs the walls stand on the ground `deck_pit.offset` metres beyond the deck edge, `deck_pit.height` high, and a
    cross piece at each change joins the two lines: a kart that falls off the deck lands in a closed pit (route failed, recovered) and never reaches the
    infield."""
    pieces = []
    for route in track.get('shortcuts', []):
        pit = route.get('deck_pit')
        if route.get('kind') != 'corridor' and not pit:
            continue
        legs = list(zip(route['points'], route['points'][1:]))
        yaws = [math.atan2(b['x'] - a['x'], b['z'] - a['z']) for a, b in legs]
        opened = [bool(pit and a.get('open')) for a, _ in legs]
        for i, (a, b) in enumerate(legs):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            yaw = yaws[i]
            count = max(1, round(length / 6)); step = length / count
            for k in range(count):
                cx, cz = a['x'] + dx / length * step * (k + .5), a['z'] + dz / length * step * (k + .5)
                for sign in (-1, 1):
                    offset = sign * (route['width'] / 2 + (pit['offset'] if opened[i] else .35))
                    # a kinked corridor leaves a gap on the outside of every kink (see geometry(): wall_miter): the first / last piece of a leg reaches to the mitre
                    start = mitre(yaws[i - 1], yaw, offset) if track.get('corner_miter') and k == 0 and i and opened[i - 1] == opened[i] else 0.0
                    end = mitre(yaw, yaws[i + 1], offset) if track.get('corner_miter') and k == count - 1 and i + 1 < len(legs) and opened[i + 1] == opened[i] else 0.0
                    px, pz = cx + math.sin(yaw) * (end - start) / 2, cz + math.cos(yaw) * (end - start) / 2
                    x, z = px + math.cos(yaw) * offset, pz - math.sin(yaw) * offset
                    if main_distance(track, x, z) <= .6:
                        continue
                    if opened[i]:
                        pieces.append((x, pit['height'] / 2, z, .5, pit['height'], step + .3 + start + end, yaw, 0))
                        continue
                    base = (a.get('y', 0) + b.get('y', 0)) / 2
                    pieces.append((x, .65 + base if base else .65, z, .5, 1.5, step + .3 + start + end, yaw, 0))
        for i in range(1, len(legs)):
            if opened[i] == opened[i - 1]:
                continue
            p, yaw = legs[i][0], yaws[i] if opened[i] else yaws[i - 1]
            inner, outer = route['width'] / 2, route['width'] / 2 + pit['offset'] + .25
            for sign in (-1, 1):
                mid = sign * (inner + outer) / 2
                pieces.append((p['x'] + math.cos(yaw) * mid, pit['height'] / 2, p['z'] - math.sin(yaw) * mid, .5, pit['height'], outer - inner, yaw + math.pi / 2, 0))
    return pieces


def ground_box(track):
    g = track.get('ground') or dict(x=0, z=0, width=240, depth=260)
    return g['x'], g['z'], g['width'], g['depth']


def landmark_geometry(track):
    """Transform authored local collision boxes with the same Y-up yaw as visuals."""
    pieces = []
    for item in track.get('landmarks', []):
        if not item.get('asset'):
            continue
        p = item['position']; yaw = item['yaw']; s, c = math.sin(yaw), math.cos(yaw)
        for box in item.get('collision_boxes', []):
            b = box['position']; w, h, d = box['size']
            pieces.append((item['id'] + '_' + box['id'], p['x'] + c * b['x'] + s * b['z'],
                           p['y'] + b['y'], p['z'] - s * b['x'] + c * b['z'], w, h, d, yaw, 0))
    return pieces
