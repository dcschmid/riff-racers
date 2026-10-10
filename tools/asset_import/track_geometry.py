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


def geometry(track):
    segs = segments(track)
    road = []
    for g in merge(segs, lambda s: s['width']):
        x, z, length, yaw = chord(g)
        if elevated(g):
            ym, dy = rise(g)
            road.append((x, ym - .16, z, g[0]['width'], .32, math.hypot(length, dy) + .45, yaw, pitch_of(length, dy)))
            continue
        road.append((x, -.16, z, g[0]['width'], .32, length + .45, yaw, 0))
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
            for g in merge(r, lambda s: (s['width'], s['shoulder'])):
                x, z, length, yaw = chord(g)
                offset = sign * (g[0]['width'] / 2 + g[0]['shoulder'])
                if elevated(g):
                    ym, dy = rise(g)
                    walls.append((x + math.cos(yaw) * offset, ym + .65, z - math.sin(yaw) * offset, .5, 1.5,
                                  math.hypot(length, dy) + .5, yaw, pitch_of(length, dy)))
                    continue
                walls.append((x + math.cos(yaw) * offset, .65, z - math.sin(yaw) * offset, .5, 1.5, length + .5, yaw, 0))
    return road, walls, ramps(track)


def deck_geometry(track):
    """Collision/visual deck under the shoulders of elevated runs only (flat tracks: terrain catches them)."""
    out = []
    if not has_elevation(track):
        return out
    for g in merge(segments(track), lambda s: (s['width'], s['shoulder'])):
        if not elevated(g):
            continue
        x, z, length, yaw = chord(g)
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
        for a, b in zip(route['points'], route['points'][1:]):
            if a.get('air'):
                continue            # airborne segment of a drop route: no deck
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            dy = b.get('y', 0) - a.get('y', 0)
            pieces.append(((a['x'] + b['x']) / 2, (a.get('y', 0) + b.get('y', 0)) / 2 - .12,
                           (a['z'] + b['z']) / 2, route['width'], .24, math.hypot(length, dy) + .4,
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


def route_walls(track):
    """Both side walls of ground-level corridors, except where they would sit on the main road."""
    pieces = []
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        for a, b in zip(route['points'], route['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            yaw = math.atan2(dx, dz)
            count = max(1, round(length / 6)); step = length / count
            for k in range(count):
                cx, cz = a['x'] + dx / length * step * (k + .5), a['z'] + dz / length * step * (k + .5)
                for sign in (-1, 1):
                    offset = sign * (route['width'] / 2 + .35)
                    x, z = cx + math.cos(yaw) * offset, cz - math.sin(yaw) * offset
                    if main_distance(track, x, z) <= .6:
                        continue
                    base = (a.get('y', 0) + b.get('y', 0)) / 2
                    pieces.append((x, .65 + base if base else .65, z, .5, 1.5, step + .3, yaw, 0))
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
