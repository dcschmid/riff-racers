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
                        y=p.get('y', 0), dy=q.get('y', 0) - p.get('y', 0), gap=deck_gap(track, i + 1)))
    return out


def deck_gap(track, node):
    """The `deck_gaps` entry segment `node` (1-based segment start) lies in, or None.

    A deck gap (Sprint 6 I01-T07, Iron Chorus' Iron Leap) cuts the raised road deck on one `side` (+1 / -1, the lateral sign of ramp offsets) between `from_node` and
    `to_node`: the deck keeps the band from the far edge to `inner` metres beyond the centre line (the safe bridge), the rest is a pit down to the ground. Only a ramp
    leads across it; `funnel` (`start`, `full`: nodes) moves the barrier of that side in from the shoulder to the road edge before the gap, so nobody drives past the
    ramp into the pit (deck_gap_walls).

    Options of Sprint 6 F05-T08 (Frostfire's crevasse, a road 27 m above the ground): `floor` = height of the pit's own floor instead of the ground (deck_gap_floor), `abutment` (`below`, `inset`,
    `depth`) = the end wall under the far edge stands `inset` m behind the point where the deck begins and ends `below` m under it, so the ground rule of the kart cannot lift a kart that comes too low onto
    the deck, `built='kit'` = a kit module draws the pit and the rail (circuit_masonry.deck_gaps leaves it alone)."""
    for g in track.get('deck_gaps', []):
        if g['from_node'] <= node < g['to_node']:
            return g
    return None


def in_deck_gap(track, x, z):
    """True when (x, z) lies over the pit of a deck gap: on a gap segment, beyond `inner` on the gap's side (the declared hole of the raised road)."""
    points, count = track['points'], len(track['points'])
    for g in track.get('deck_gaps', []):
        for n in range(g['from_node'], g['to_node']):
            p, q = points[n - 1], points[n % count]
            dx, dz = q['x'] - p['x'], q['z'] - p['z']
            length = math.hypot(dx, dz)
            along = ((x - p['x']) * dx + (z - p['z']) * dz) / length
            lateral = ((x - p['x']) * dz - (z - p['z']) * dx) / length
            if 0 <= along <= length and g['side'] * lateral > g['inner']:
                return True
    return False


def gap_band(g, half):
    """(centre offset, width) of the band a deck gap leaves of a slab reaching `half` metres either side of the centre line."""
    return g['side'] * (g['inner'] - half) / 2, half + g['inner']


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


def slab_on_slope(track, group, shift, length):
    """(length along the slope, pitch, height correction) of a slab over `group` that corner_miter made `length` metres long and moved by `shift` metres along its heading.
    The grade is rise / run of the lap itself. Without `true_slope` the rise is spread over the LENGTHENED slab: in a bend every slab lies flatter than the road and the next one starts with a
    step (12 cm on the centre line and up to 20 cm beside it on the Summit climb of Frostfire Run). `true_slope` is opt-in, because it moves the colliders of the track that asks for it."""
    dy, run = rise(group)[1], chord(group)[2]
    if not track.get('true_slope') or not dy:
        return math.hypot(length, dy), pitch_of(length, dy), 0.0
    return length * math.hypot(1, dy / run), pitch_of(run, dy), dy / run * shift


def road_slabs(track, segs=None):
    """[(piece, raised)] road slabs of the lap: one per merged run (raised: the run lies above the ground, so a deck slab lies under it)."""
    segs = segs or segments(track)
    out = []
    groups = merge(segs, lambda s: (s['width'], s['gap'] and s['gap']['id']))
    for gi, g in enumerate(groups):
        x, z, length, yaw = chord(g)
        mx, mz = x, z
        if track.get('corner_miter'):
            x, z, length = widen(x, z, length, yaw, g[0]['width'] / 2, groups[gi - 1][-1]['yaw'], g[0]['yaw'], g[-1]['yaw'], groups[(gi + 1) % len(groups)][0]['yaw'])
        if elevated(g):
            slope, pitch, up = slab_on_slope(track, g, (x - mx) * math.sin(yaw) + (z - mz) * math.cos(yaw), length)
            ym = rise(g)[0] + up
            width = g[0]['width']
            if g[0]['gap']:                     # the safe bridge beside a deck gap: only the band up to `inner` on the gap's side
                shift, width = gap_band(g[0]['gap'], g[0]['width'] / 2)
                x, z = x + math.cos(yaw) * shift, z - math.sin(yaw) * shift
            out.append(((x, ym - .16, z, width, .32, slope + .45, yaw, pitch), True))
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
    return [piece for piece, group, before, after in deck_slabs(track)]


def deck_slabs(track):
    """[(piece, group, yaw of the slab before, yaw of the slab after)] of the deck: see deck_geometry()."""
    out = []
    if not has_elevation(track):
        return out
    groups = merge(segments(track), lambda s: (s['width'], s['shoulder'], s['gap'] and s['gap']['id']))
    for gi, g in enumerate(groups):
        if not elevated(g):
            continue
        x, z, length, yaw = chord(g)
        mx, mz = x, z
        before, after = groups[gi - 1][-1]['yaw'], groups[(gi + 1) % len(groups)][0]['yaw']
        if track.get('corner_miter'):
            x, z, length = widen(x, z, length, yaw, g[0]['width'] / 2 + g[0]['shoulder'] + .5, before, g[0]['yaw'], g[-1]['yaw'], after)
        slope, pitch, up = slab_on_slope(track, g, (x - mx) * math.sin(yaw) + (z - mz) * math.cos(yaw), length)
        ym = rise(g)[0] + up
        width = g[0]['width'] + 2 * g[0]['shoulder'] + 1.0
        if g[0]['gap']:                         # a deck gap (deck_gap): the deck ends at `inner` on the gap's side
            shift, width = gap_band(g[0]['gap'], width / 2)
            x, z = x + math.cos(yaw) * shift, z - math.sin(yaw) * shift
        out.append(((x, ym - .34, z, width, .6, slope + .45, yaw, pitch), g, before, after))
    return out


def deck_strips(track, sink=.2):
    """The VISIBLE deck of a `true_slope` track: a body `sink` metres lower under the asphalt and a strip at the old height under each shoulder.
    One slab as wide as the shoulders has to reach past every corner to close the wedge on the outside, and in a bend on a slope the end that reaches past it on the inside stands above the
    asphalt of the next slab: a dark bar across the road at every joint of a climb. A strip reaches past the corner on the outside of the bend only.
    The collider (collision_slabs) stays one slab."""
    out = []
    for (x, y, z, w, h, d, yaw, pitch), g, before, after in deck_slabs(track):
        road, side = g[0]['width'], g[0]['shoulder'] + .5
        gap, signs = g[0]['gap'], (-1, 1)
        if gap:                                     # beside a deck gap: the road ends at `inner`, there is no shoulder on that side
            signs, half = (-gap['side'],), road / 2
            x, z, road = x + math.cos(yaw) * gap['side'] * side / 2, z - math.sin(yaw) * gap['side'] * side / 2, half + gap['inner']
        out.append((x, y - sink / 2, z, road, h - sink, d, yaw, pitch))
        cx, cz, run, yaw = chord(g)
        ym, dy = rise(g)
        road = g[0]['width']
        for sign in signs:
            offset, edge = sign * (road + side) / 2, sign * (road / 2 + side)
            start, end = mitre(before, g[0]['yaw'], edge, 2.4), mitre(g[-1]['yaw'], after, edge, 2.4)
            ahead = (end - start) / 2
            out.append((cx + math.cos(yaw) * offset + math.sin(yaw) * ahead, ym - .34 + dy / run * ahead, cz - math.sin(yaw) * offset + math.cos(yaw) * ahead, side, h,
                        (run + start + end) * math.hypot(1, dy / run) + .45, yaw, pitch))
    return out


def deck_gap_floor(track):
    """The floors of the deck gaps that have one of their own (`floor`): one ground slab per segment between the rail and the wall under the barrier, its top at that height."""
    out = []
    points, count = track['points'], len(track['points'])
    for g in track.get('deck_gaps', []):
        for n in range(g['from_node'], g['to_node']) if g.get('floor') else ():
            p, q = points[n - 1], points[n % count]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            outer = max(e.get('width', track['width']) / 2 + shoulder_at(track, e) for e in (p, q)) + .5
            mid = g['side'] * (g['inner'] + outer) / 2
            out.append(((p['x'] + q['x']) / 2 + math.cos(yaw) * mid, g['floor'] - .3, (p['z'] + q['z']) / 2 - math.sin(yaw) * mid, outer - g['inner'], .6,
                        math.hypot(q['x'] - p['x'], q['z'] - p['z']) + 2.0, yaw, 0))
    return out


def deck_gap_walls(track):
    """Every wall of every deck gap (deck_gap_parts), one list: rails, walls under the barrier, end walls, funnel."""
    parts = deck_gap_parts(track)
    return parts['rail'] + parts['under'] + parts['ends'] + parts['funnel']


def deck_gap_parts(track):
    """The walls of every deck gap (deck_gap), a list of their own so the barrier pieces of geometry() and the modules placed along them stay as they are:
    the rail of the safe bridge at `inner` (from the ground to 1.4 m above the deck, standing in the pit), a wall from the ground up to the deck under the barrier
    of the gap's side (the barrier itself stays on its deck line), an end wall under each end of the deck across the pit, and the funnel: from `funnel.start` to
    `funnel.full` the barrier of that side comes in from the shoulder to the road edge, and stays there up to the gap (the risk ramp fills the lane beside it).
    Returns {rail, under, ends, funnel}: lists of pieces (x, y, z, width, height, length, yaw, pitch)."""
    out = dict(rail=[], under=[], ends=[], funnel=[])
    points, count = track['points'], len(track['points'])
    for g in track.get('deck_gaps', []):
        side, inner, floor = g['side'], g['inner'], g.get('floor', 0)
        def frame(node):
            p, q = points[node - 1], points[node % count]
            return p, math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        def piece(a, b, oa, ob, bottom, top_a, top_b, thick=.5):
            # a wall from node a at lateral oa to node b at lateral ob (each measured on its own node's frame), from `bottom` up to the tops
            (pa, ya), (pb, yb) = frame(a), frame(b)
            ax, az = pa['x'] + math.cos(ya) * oa, pa['z'] - math.sin(ya) * oa
            bx, bz = pb['x'] + math.cos(yb) * ob, pb['z'] - math.sin(yb) * ob
            yaw, length = math.atan2(bx - ax, bz - az), math.hypot(bx - ax, bz - az)
            top = max(top_a, top_b)
            return ((ax + bx) / 2, (bottom + top) / 2, (az + bz) / 2, thick, top - bottom, length + .3, yaw, 0)
        for n in range(g['from_node'], g['to_node']):
            p, q = points[n - 1], points[n % count]
            yp, yq = p.get('y', 0), q.get('y', 0)
            half_p = p.get('width', track['width']) / 2 + shoulder_at(track, p)
            half_q = q.get('width', track['width']) / 2 + shoulder_at(track, q)
            out['rail'].append(piece(n, n + 1, side * (inner + .25), side * (inner + .25), floor, yp + 1.4, yq + 1.4))          # the rail of the safe bridge
            out['under'].append(piece(n, n + 1, side * half_p, side * half_q, floor, yp - .05, yq - .05))                       # under the barrier
        for node, into in ((g['from_node'], 1), (g['to_node'], -1)):
            p, yaw = frame(node)
            edge = p.get('width', track['width']) / 2 + shoulder_at(track, p) + .5
            mid = side * (inner + edge) / 2
            thick, along, top, x, z = .5, .25 * into, p.get('y', 0) - .05, p['x'], p['z']
            if into < 0 and g.get('abutment'):              # behind the edge of the deck slab that begins here (in a bend the mitre lets it begin before its node) and parallel to that edge
                a, (slab, *_) = g['abutment'], next(s for s in deck_slabs(track) if s[1][0]['node'] == node)
                yaw, x, z = slab[6], slab[0], slab[2]
                thick, along, top = a['depth'], -slab[5] / 2 * math.cos(slab[7]) + a['inset'] + a['depth'] / 2, p.get('y', 0) - a['below']
            x, z = x + math.cos(yaw) * mid + math.sin(yaw) * along, z - math.sin(yaw) * mid + math.cos(yaw) * along
            out['ends'].append((x, (floor + top) / 2, z, edge - inner, top - floor, thick, yaw, 0))
        funnel = g.get('funnel')
        if funnel:
            def inset(node):
                p = points[node - 1]
                f = 1.0 if node <= funnel['start'] else 0.0 if node >= funnel['full'] else (funnel['full'] - node) / (funnel['full'] - funnel['start'])
                return side * (p.get('width', track['width']) / 2 + .25 + shoulder_at(track, p) * f)
            for n in range(funnel['start'], g['from_node']):
                p, q = points[n - 1], points[n % count]
                out['funnel'].append(piece(n, n + 1, inset(n), inset(n + 1), p.get('y', 0) - .1, p.get('y', 0) + 1.4, q.get('y', 0) + 1.4))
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
    """Collision slabs under the pit lane (same top as the racing road, y = 0): straights merge, arcs keep one slab per segment. Where the lane has to climb onto a rising road
    (`pit_merge_ramps`) the ramp slabs follow, so the collision scene and the painted lane stay one surface."""
    pieces = []
    for g in merge(pit_segments(track), lambda s: (s['left'], s['right'])):
        x, z, length, yaw = chord(g)
        shift = (g[0]['right'] - g[0]['left']) / 2
        pieces.append((x + math.cos(yaw) * shift, -.16, z - math.sin(yaw) * shift, g[0]['left'] + g[0]['right'], .32, length + .45, yaw, 0))
    return pieces + pit_merge_ramps(track)


RAMP_MIN = .25          # a step up from the flat lane the kart (ride height .28) may not follow: the lane gets a ramp there
RAMP_GRADE = .075       # slope of such a ramp (4.3 degrees); the ramp is as long as the climb needs
RAMP_PIECE = 6.0        # one slab per this many metres along the road edge: the road keeps rising along it, a slab is flat across
RAMP_SINK = .02         # the ramp ends this far under the deck top, so the two never share a surface (no z-fighting under the asphalt)


def box_top(piece, px, pz):
    """Height of the top face of a (pitched) collision box above (px, pz), None beside it: the maths of the Bullet scene (tools/validation/track_navigation.top does the same)."""
    x, y, z, w, h, d, yaw, pitch = piece
    dx, dz = px - x, pz - z
    lx, lz = dx * math.cos(yaw) - dz * math.sin(yaw), dx * math.sin(yaw) + dz * math.cos(yaw)
    along = (lz - h / 2 * math.sin(pitch)) / math.cos(pitch)
    if abs(lx) > w / 2 or abs(along) > d / 2:
        return None
    return y + h / 2 * math.cos(pitch) - along * math.sin(pitch)


def pit_merge_ramps(track):
    """Ramps that carry the flat pit lane up onto a RISING racing road. The lane slabs are flat (y = 0); the deck of a road that has climbed since the finish line stands higher at its
    outer edge, so a lane that merges there meets a vertical step (Cathedral: 0.32 m, more than the kart follows). Where the centre line of the lane steps up by more than RAMP_MIN onto a
    road or deck slab, wedge slabs are laid in front of the slab's edge: they start at lane level, rise at RAMP_GRADE, end RAMP_SINK under the deck top and cover the part of the lane
    footprint that reaches the edge. No other track has such a step (the largest is 0.16 m), so the other four lanes are unchanged. Derived from the lap, like the rest of the lane."""
    pit = track.get('pitlane')
    if not pit or not has_elevation(track):
        return []
    roads, decks = collision_slabs(track)
    slabs = [(p, (p[3] + p[5]) / 2 + 1.0) for p in roads + decks]

    def road_top(px, pz):
        best = None
        for piece, reach in slabs:
            if abs(piece[0] - px) > reach or abs(piece[2] - pz) > reach:
                continue
            h = box_top(piece, px, pz)
            if h is not None and (best is None or h > best[0]):
                best = (h, piece)
        return best
    points, previous, found = pit['points'], 0.0, None
    for a, b in zip(points, points[1:]):
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        for k in range(max(1, int(length / .5))):
            u = k * .5 / length
            qx, qz = a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u
            hit = road_top(qx, qz)
            height = hit[0] if hit else 0.0
            if hit and height - previous > RAMP_MIN:
                found = (qx, qz, hit)
                break
            previous = height
        if found:
            break
    if not found:
        return []
    qx, qz, (top, slab) = found
    sx, sy, sz, sw, sh, sd, syaw, spitch = slab
    across = (math.cos(syaw), -math.sin(syaw))                         # the slab's own x axis in plan (x, z)
    along = (math.sin(syaw), math.cos(syaw))
    lateral = (qx - sx) * across[0] + (qz - sz) * across[1]
    side = 1 if lateral > 0 else -1
    inward = (-side * across[0], -side * across[1])
    reach = max(4.0, (top + .1) / RAMP_GRADE)                           # the road keeps rising along the lane footprint: 10 cm to spare for the pieces further on
    ex, ez = qx - inward[0] * (sw / 2 - abs(lateral)), qz - inward[1] * (sw / 2 - abs(lateral))      # where the centre line meets the slab edge
    base = (ex - sx) * along[0] + (ez - sz) * along[1]                  # along the slab, at the centre line

    def frame(px, pz):
        return side * ((px - sx) * across[0] + (pz - sz) * across[1]) - sw / 2, (px - sx) * along[0] + (pz - sz) * along[1]
    foot = []                                                            # (metres in front of the slab edge, metres along it) of every footprint sample within `reach` of the edge
    for seg in pit_segments(track):
        if math.hypot(seg['p']['x'] - ex, seg['p']['z'] - ez) > 60.0:
            continue
        cx, cz = math.cos(seg['yaw']), -math.sin(seg['yaw'])
        for i in range(int(seg['length'] / .5) + 1):
            u = min(1.0, i * .5 / seg['length'])
            px, pz = seg['p']['x'] + (seg['q']['x'] - seg['p']['x']) * u, seg['p']['z'] + (seg['q']['z'] - seg['p']['z']) * u
            for j in range(int((seg['left'] + seg['right']) / .5) + 1):
                off = -seg['left'] + j * .5
                out, at = frame(px + cx * off, pz + cz * off)
                if 0.0 <= out <= reach:
                    foot.append((out, at))
    if not foot:
        return []
    lo, hi = min(at for _, at in foot) + .3, max(at for _, at in foot) - .3
    pieces = []
    count = max(1, math.ceil((hi - lo) / RAMP_PIECE))
    yaw = math.atan2(inward[0], inward[1])                               # local z of the box = inward, so the slab rises along its length
    for i in range(count):
        a, b = lo + (hi - lo) * i / count, lo + (hi - lo) * (i + 1) / count
        mid = (a + b) / 2
        edge = (sx + across[0] * side * sw / 2 + along[0] * mid, sz + across[1] * side * sw / 2 + along[1] * mid)
        probe = road_top(edge[0] + inward[0] * .2, edge[1] + inward[1] * .2)
        if not probe or probe[0] < .05:
            continue
        height = probe[0] - RAMP_SINK
        pitch = -math.atan2(height, reach)
        # the slab stops where the lane footprint stops (beside the wall the ramp would only be a sliver outside the lane): its low end is then above lane level, outside the footprint
        far = min(reach, max(out for out, at in foot if a - .5 <= at <= b + .5) + .25)
        depth = far + .3
        cx, cz = edge[0] - inward[0] * (far / 2 - .15), edge[1] - inward[1] * (far / 2 - .15)
        piece = (cx, 0.0, cz, b - a + .2, .32, depth, yaw, pitch)
        y = height - box_top(piece, edge[0], edge[1])
        pieces.append((round(cx, 3), round(y, 3), round(cz, 3), round(b - a + .2, 3), .32, round(depth, 3), round(yaw, 4), round(pitch, 4)))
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


def main_distance(track, x, z, segs=None):
    """Metres from (x, z) to the edge of the asphalt of the main road, negative on it. `segs`: the segments to look at (many calls in a row share one list)."""
    best = math.inf
    for s in segments(track) if segs is None else segs:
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


KART_RADIUS, RIDE_HEIGHT = .85, .28      # the kart's collision sphere (game/core/kart/kart.collisionobject) and the height of its centre above the ground (kart/tuning.lua)
CHEEK_AIR = .06                          # free space between the sphere of a kart that rides on a plank and the cheek under it
CHEEK_LEAD, CHEEK_TUCK, CHEEK_TOE = 2.4, .85, .12      # the oblique front of a cheek: its length along the ramp, how far it starts inside the plank edge, how high it is


def cheek_drop(r):
    """How far (metres, vertical) the top of a cheek must stay below the plank above it, so that the sphere of a kart riding on the plank never touches it."""
    return (KART_RADIUS + CHEEK_AIR) / math.cos(math.atan2(r['height'], r['length'])) - RIDE_HEIGHT


def ramp_supports(track):
    """The solid cheeks of every launch ramp of a masonry track (the stone body of tools/blender/circuit_masonry.ramp_bodies). Four boxes per ramp: left and right cheek, then their left and
    right fronts. A cheek is a thin wall just inside the plank edge, up to 1 m high, that ends at the lip; a kart cannot drive in under the high end of a ramp from the side, and the free strip
    beside a twin ramp keeps its full width (the walls stand inside the plank edges, not beside them).
    Everything stays `cheek_drop` below the plank (Sprint 6, the ramp edge package): a kart whose centre is on the plank is never stopped, wherever it rides. Until then the cheeks began as a
    1 m high end face where the plank was only 0.72 m high: invisible, and hit head-on by karts that rode within a metre of the edge (99 of 154 recorded contacts; the other 55 drove beside the
    plank into the same end face). The front now runs obliquely from under the plank out to the cheek, so that a kart beside the ramp is led past it instead of stopped."""
    if not track.get('palette', {}).get('masonry'):
        return []
    out = []
    for r, plank in zip(track.get('ramps', []), ramps(track)):
        px, pz, yaw, base = ramp_frame(track, r)
        length, height = r['length'], r['height']
        cx, cz = px + math.cos(yaw) * r.get('offset', 0), pz - math.sin(yaw) * r.get('offset', 0)
        drop, slope = cheek_drop(r), height / length
        rise = plank[1] - base + plank[4] / 2 / math.cos(plank[7])              # height of the plank's surface above the road in the middle of the ramp
        toe = (drop + CHEEK_TOE - rise) / slope                                 # metres along the ramp (0 = its middle) from where a front fits under the plank
        start = toe + CHEEK_LEAD                                                # here the front meets the cheek
        run, top = length / 2 - start, min(1.0, rise + start * slope - drop)
        edge = r['width'] / 2 - .12

        def at(u, off):
            return cx + math.sin(yaw) * u + math.cos(yaw) * off, cz + math.cos(yaw) * u - math.sin(yaw) * off
        for sign in (-1, 1):
            x, z = at(start + run / 2, sign * edge)
            out.append((x, base + top / 2, z, .24, top, run, yaw, 0))
        for sign in (-1, 1):
            x, z = at(toe + CHEEK_LEAD / 2, sign * (edge - CHEEK_TUCK / 2))
            out.append((x, base + CHEEK_TOE - .25, z, .24, .5, math.hypot(CHEEK_LEAD, CHEEK_TUCK), yaw + sign * math.atan2(CHEEK_TUCK, CHEEK_LEAD), 0))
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
            if opened[i - 1] and legs[i - 1][0].get('air') and max(p.get('y', 0), legs[i][1].get('y', 0)) > .05:
                # Sprint 6 I01-T08 (BACKSTAGE STEP): a pit under an airborne leg (no deck) ends at a solid landing block; the karts' ground model does not stop a
                # kart below the block's top, so the block's face across the whole deck width is a wall: a kart that falls short stays in the closed pit. The wall
                # stands in the pit against the face and ends .3 m under the deck plane, so a kart that just reaches the edge lands instead of hitting it.
                top = min(pit['height'], p.get('y', 0) - .3)
                pieces.append((p['x'] - math.sin(yaw) * .25, top / 2, p['z'] - math.cos(yaw) * .25, .5, top, 2 * outer, yaw + math.pi / 2, 0))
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
