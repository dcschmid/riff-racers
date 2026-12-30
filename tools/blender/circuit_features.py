"""Procedural circuit features driven by track.json: boost pads, jump landing strips, pulse lanes, corridor
surface, mosh arena, tunnel floor lights and the pit lane floor. Uses build.py's cube/cylinder helpers."""
import math
from track_geometry import box_top, collision_slabs, pit_merge_ramps, pit_road, pit_segments

CYAN = (.1, .7, .88)
CREAM = (.82, .82, .84)
ORANGE = (.95, .30, .06)
DARK = (.08, .09, .13)
EMBER = (1.0, .42, .08)
EMBER_BASE = (.30, .06, .03)
PIT_LIFT = .025          # metres the painted pit lane floor stands above the racing road it overlaps (visual only, see pit_lane)


def node_frame(track, node, along=0.0, lateral=0.0):
    pts = track['points']
    p, q = pts[node - 1], pts[node % len(pts)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    return (p['x'] + math.sin(yaw) * along + math.cos(yaw) * lateral,
            p['z'] + math.cos(yaw) * along - math.sin(yaw) * lateral, yaw)


def road_under(track, x, z, node):
    """(height, yaw, pitch) of the road surface at a point near `node` (the segments from two before it to 14 behind it): painted marks lie on the road, not on the ground under a raised
    one. A road that climbs has a negative pitch, like every sloped slab of the generator."""
    pts, best = track['points'], None
    for k in range(node - 3, node + 14):
        p, q = pts[k % len(pts)], pts[(k + 1) % len(pts)]
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        length = math.hypot(dx, dz)
        u = max(0.0, min(1.0, ((x - p['x']) * dx + (z - p['z']) * dz) / length ** 2))
        off = math.hypot(x - p['x'] - dx * u, z - p['z'] - dz * u)
        if best is None or off < best[0] - 1e-6:
            rise = q.get('y', 0) - p.get('y', 0)
            best = (off, p.get('y', 0) + rise * u, math.atan2(dx, dz), -math.atan2(rise, length))
    return best[1:]


def painted(track, cube, name, x, z, lift, w, h, d, color, yaw, node):
    """A flat mark at (x, z), `lift` metres over the road, turned to `yaw` in the plane of the road surface under it."""
    y, road_yaw, pitch = road_under(track, x, z, node)
    mark = cube(name, x, y + lift, z, w, h, d, color, yaw)
    if abs(pitch) > 1e-4:                                           # Rz(road yaw) Rx(pitch) Rz(turn) as XYZ Euler angles
        turn = yaw - road_yaw
        rise, run, side, ahead = math.sin(pitch), math.cos(pitch), math.sin(turn), math.cos(turn)
        mark.rotation_euler = (math.atan2(rise * ahead, run), -math.asin(rise * side), road_yaw + math.atan2(run * side, ahead))


def strip_pieces(track, node, start, finish, lateral, step=.5):
    """[(from, to)] metres after `node`: a straight strip cut where the plane of the road under it changes (a grade that begins, a bend on a slope), one piece on a flat road."""
    count = max(1, round((finish - start) / step))
    pieces, last = [], None
    for i in range(count):
        a, b = start + (finish - start) * i / count, start + (finish - start) * (i + 1) / count
        x, z, _ = node_frame(track, node, (a + b) / 2, lateral)
        _, yaw, pitch = road_under(track, x, z, node)
        plane = (round(yaw, 3), round(pitch, 3)) if abs(pitch) > 1e-3 else None
        if pieces and plane == last:
            pieces[-1] = (pieces[-1][0], b)
        else:
            pieces.append((a, b))
        last = plane
    return pieces


def landing_strips(track, cube):
    """Perfect landings glow cyan with chevrons; clean-landing zones get discreet cream bounds, both on the surface of the road (a raised road too). A palette may recolour them
    (`landing_platform`, `landing_chevron`). A track that places its own landing models (`landing_mark_*` scenery, Cathedral Circuit) gets none of these."""
    if any(item['id'].startswith('landing_mark') for item in track.get('landmarks', [])):
        return
    pal = track.get('palette', {})
    platform, colour = tuple(pal.get('landing_platform', CYAN)), tuple(pal.get('landing_chevron', CREAM))
    for zone in track.get('landing_zones', []):
        node, lateral, length = zone['node'], zone['offset'], zone['finish'] - zone['start']
        if zone['boost_strength'] > 0:
            for a, b in strip_pieces(track, node, zone['start'], zone['finish'], lateral):
                x, z, yaw = node_frame(track, node, (a + b) / 2, lateral)
                painted(track, cube, 'landing-platform', x, z, .045, zone['width'], .06, b - a, platform, yaw, node)
            for k in range(4):
                cx, cz, yaw = node_frame(track, node, zone['start'] + 3 + k * (length - 6) / 3, lateral)
                for sign in (-1, 1):
                    painted(track, cube, 'boost-chevron', cx + math.cos(yaw) * sign * .9, cz - math.sin(yaw) * sign * .9, .09, 2.2, .035, .22, colour, yaw + sign * .45, node)
        else:
            for edge in (zone['start'], zone['finish']):
                cx, cz, yaw = node_frame(track, node, edge, lateral)
                painted(track, cube, 'landing-bound', cx, cz, .035, zone['width'], .03, .3, CREAM, yaw, node)


def plain_plate(track, pad, width=7.0, length=3.0, gap=.15):
    """(lateral shift, width) of a plain pad's plate: it stops `gap` beside an ember pad or a perfect landing zone on the same piece of road (two plates in one plane flicker). Only the
    paint is narrower, the boost itself still works in `radius` around the pad."""
    px, pz, yaw = node_frame(track, pad['node'], 0, pad.get('offset', 0))
    lo, hi = -width / 2, width / 2
    others = [(q['node'], 0, q.get('offset', 0), q.get('width', 6.0), q.get('length', 6.0)) for q in track.get('boost_pads', []) if q.get('kind') or q.get('length')]
    others += [(z['node'], (z['start'] + z['finish']) / 2, z['offset'], z['width'], z['finish'] - z['start']) for z in track.get('landing_zones', []) if z['boost_strength'] > 0]
    for node, along, offset, w, d in others:
        x, z, _ = node_frame(track, node, along, offset)
        dx, dz = x - px, z - pz
        ahead, side = dx * math.sin(yaw) + dz * math.cos(yaw), dx * math.cos(yaw) - dz * math.sin(yaw)
        if abs(ahead) < (length + d) / 2 + gap and abs(side) < (width + w) / 2 + gap:
            if side > 0:
                hi = min(hi, side - w / 2 - gap)
            else:
                lo = max(lo, side + w / 2 + gap)
    return (lo + hi) / 2, hi - lo


def boost_pad(track, pad, cube):
    """A boost pad on the surface of the road: a plate with forward chevrons. The plain pad is 7 x 3 m (`plain_plate`); a pad with a `kind` or a `length` has its own size (default 6 x 6 m), and
    kind 'fire' is the strong ember pad with glowing rails."""
    node, offset = pad['node'], pad.get('offset', 0)
    x, z, yaw = node_frame(track, node, 0, offset)
    fire, sized = pad.get('kind') == 'fire', bool(pad.get('kind') or pad.get('length'))
    if sized:
        width, length, thick = pad.get('width', 6.0), pad.get('length', 6.0), .22
        rows = max(2, int(length // 2.4))
        forwards = [-length / 2 + (r + .5) * length / rows for r in range(rows)]
        side, bar, base, glow = width * .2, width * .36, EMBER_BASE if fire else CYAN, EMBER if fire else CREAM
    else:
        shift, width = plain_plate(track, pad)
        length, thick, forwards, offset = 3, .2, (-.8, 0, .8), offset + shift
        x, z, yaw = node_frame(track, node, 0, offset)
        side, bar, base, glow = .9 * width / 7, 2 * width / 7, CYAN, tuple(track.get('palette', {}).get('curb_b', CREAM))
    painted(track, cube, 'boost-platform', x, z, .04, width, .06, length, base, yaw, node)
    for forward in forwards:
        cx, cz, _ = node_frame(track, node, forward, offset)
        for sign in (-1, 1):
            painted(track, cube, 'boost-chevron', cx + math.cos(yaw) * sign * side, cz - math.sin(yaw) * sign * side, .08, bar, .035, thick, glow, yaw + sign * .45, node)
    if fire:                     # ember rails keep the fire lane readable at speed
        for sign in (-1, 1):
            edge = sign * (width / 2 - .12)
            painted(track, cube, 'fire-rail', x + math.cos(yaw) * edge, z - math.sin(yaw) * edge, .075, .16, .04, length, EMBER, yaw, node)


def pulse_lanes(track, cube):
    """Dark base plates with cyan rails; the timed lane-lamp life objects light them on the beat."""
    for lane in track.get('pulse_lanes', []):
        x, z, yaw = node_frame(track, lane['node'], 0, lane['offset'])
        cube('lane-plate', x, .035, z, lane['width'] + .5, .05, lane['length'] + .4, (.06, .075, .11), yaw)
        for sign in (-1, 1):
            ox, oz = math.cos(yaw) * sign * (lane['width'] / 2 + .15), -math.sin(yaw) * sign * (lane['width'] / 2 + .15)
            cube('lane-rail', x + ox, .075, z + oz, .12, .04, lane['length'] + .4, CYAN, yaw)


def corridors(track, cube):
    """Ground-level shortcut: asphalt strip with hazard-striped kerbs (walls come from the generator)."""
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        for a, b in zip(route['points'], route['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            length = math.hypot(dx, dz)
            yaw = math.atan2(dx, dz)
            mx, mz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
            base = (a.get('y', 0) + b.get('y', 0)) / 2
            cube('corridor-asphalt', mx, base - .115 if base else -.115, mz, route['width'], .24, length + .4, (.13, .135, .155), yaw)
            for sign in (-1, 1):
                off = sign * (route['width'] / 2 - .2)
                for k in range(max(1, int(length // 2))):
                    t = (k + .5) * 2 / length
                    if t > 1:
                        break
                    cube('corridor-hazard', a['x'] + dx * t + math.cos(yaw) * off, base + .02 if base else .02, a['z'] + dz * t - math.sin(yaw) * off,
                         .3, .03, 1.0, ORANGE if k % 2 == 0 else DARK, yaw)


def mosh_arena(track, cube, cylinder):
    zone = next((z for z in track['art_zones'] if z['id'] == 'mosh'), None)
    if zone is None:
        return
    a, b = track['points'][zone['nodes'][0] - 1], track['points'][zone['nodes'][1] - 1]
    cx, cz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
    cylinder('arena-floor', cx, .1, cz, 15.0, .2, (.10, .045, .06), vertices=32)
    cylinder('arena-inner', cx, .24, cz, 11.0, .12, (.07, .075, .11), vertices=32)
    cylinder('arena-dais', cx, .65, cz, 2.6, 1.0, (.24, .28, .34), vertices=16)
    cylinder('arena-dais-cap', cx, 1.2, cz, 2.3, .12, (.54, .59, .66), vertices=16)
    for k in range(28):
        ang = k * math.tau / 28
        cube('arena-light', cx + math.sin(ang) * 13.2, .22, cz + math.cos(ang) * 13.2, .5, .08, .5,
             (1, .38, .055) if k % 2 == 0 else (1, .12, .65), -ang)


def tunnel_floor(track, cube):
    """Light strips along the enclosed tunnel floor give a strong speed cue and lane read."""
    pts = track['points']
    zone = next((z for z in track['art_zones'] if z['id'] == 'tunnel'), None)
    if zone is None:
        return
    for node in range(zone['nodes'][0], zone['nodes'][1]):
        p, q = pts[node - 1], pts[node]
        length = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        x, z, yaw = node_frame(track, node, length / 2, 0)
        half = p.get('width', 12) / 2 - .35
        for sign in (-1, 1):
            cube('tunnel-light-floor', x + math.cos(yaw) * sign * half, .03, z - math.sin(yaw) * sign * half,
                 .22, .04, length * .62, (1.0, .80, .48), yaw)


SEGMENTS = {'0': 'abcdef', '1': 'bc', '2': 'abged', '3': 'abgcd', '4': 'fgbc', '5': 'afgcd', '6': 'afgedc', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
DIGIT_PITCH = 1.25      # metres between the centres of two painted digits (bay numbers above 9)
DIGIT_WIDTH, DIGIT_LANE, DIGIT_GAP = .8, 2.9, .2      # a digit's width, the usual distance of a number from the lane centre, the clear asphalt it keeps to the white lane line


def lane_frame(pit, s):
    """(x, z, yaw) at arclength s of the lane centre line."""
    pts = pit['points']
    for a, b in zip(pts, pts[1:]):
        length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if s <= length or b is pts[-1]:
            u = max(0.0, min(1.0, s / length))
            return a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        s -= length
    return pts[-1]['x'], pts[-1]['z'], 0.0


def pit_markings(track, pit, cube, white, edge, yellow):
    """Painted guidance on the lane floor: white centre dashes, a yellow bay number beside every service box (readable from behind, along the lane),
    and orange chevrons at the mouth and before the merge."""
    pts = pit['points']
    total = sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pts, pts[1:]))
    for i in range(6, len(pts) - 10, 2):
        a, b = pts[i], pts[i + 1]
        cube('pit-dash', (a['x'] + b['x']) / 2, .03, (a['z'] + b['z']) / 2, .14, .03, 2.0, white, math.atan2(b['x'] - a['x'], b['z'] - a['z']))

    def at(s, lateral, forward):
        x, z, yaw = lane_frame(pit, s)
        return x + math.cos(yaw) * lateral + math.sin(yaw) * forward, z - math.sin(yaw) * lateral + math.cos(yaw) * forward, yaw
    for k, bay in enumerate(pit.get('bays', []), 1):
        digits = str(k)
        half = ((len(digits) - 1) * DIGIT_PITCH + DIGIT_WIDTH) / 2
        centre = min(DIGIT_LANE, pit['width'] / 2 - .11 - DIGIT_GAP - half)          # two digits move toward the lane centre: "11" was painted onto the white line (.22 m wide)
        for place, digit in enumerate(digits):
            shift = (place - (len(digits) - 1) / 2) * DIGIT_PITCH          # the first digit stands on the screen-left side of the number
            for seg in SEGMENTS.get(digit, ''):
                h, w, t = 1.5, DIGIT_WIDTH, .15
                u, v, su, sv = {'a': (0, h / 2 - t / 2, w, t), 'd': (0, -h / 2 + t / 2, w, t), 'g': (0, 0, w, t),
                                'b': (w / 2 - t / 2, h / 4, t, h / 2), 'c': (w / 2 - t / 2, -h / 4, t, h / 2),
                                'e': (-w / 2 + t / 2, -h / 4, t, h / 2), 'f': (-w / 2 + t / 2, h / 4, t, h / 2)}[seg]
                x, z, yaw = at(bay['s'], -centre - u - shift, v)          # the engine shows data-right on screen-left: mirror the glyph so the number reads correctly
                cube('pit-bay-number', x, .045, z, su, .03, sv, yellow, yaw)
    for s0 in (28.0, 34.0, 40.0, total - 66.0, total - 60.0, total - 54.0):
        for sign in (-1, 1):
            x, z, yaw = at(s0, sign * .75, 0)
            cube('pit-chevron', x, .04, z, 1.7, .03, .22, edge, yaw + sign * .55)


def pit_lane(track, cube):
    """Pit lane floor: darker service asphalt, hazard edge lines, an apron with painted service boxes, the timing line. The walls and the
    garages are authored kit modules (razorline_dress_pit); this only paints the ground the collision slabs of generate.py cover."""
    pit = track.get('pitlane')
    if not pit:
        return
    # The lane slabs have the same top as the racing road (y = 0, the collision contract), and the mouth and the tail overlap the road. The slab is
    # painted in exactly the racing asphalt (the shader recognises asphalt by colour, so the lane gets the same tone, grain and sheen and the mouth
    # shows no seam) and stays flush: coplanar surfaces of one colour cannot be told apart, a lifted slab showed its edge as a dashed dark line.
    # Everything painted on the lane (edges, lines, numbers) stands PIT_LIFT above it.
    paint = cube
    ramps = pit_merge_ramps(track)                               # the climb onto a rising road (pit_merge_ramps): painted lane marks ride on it instead of sinking under it

    def ramp_top(x, z):
        return max((h for h in (box_top(r, x, z) for r in ramps) if h is not None), default=0.0)

    road_slabs = sum(collision_slabs(track), []) if ramps else []

    def cube(name, x, y, z, w, h, d, color, yaw=0, pitch=0):
        lift = ramp_top(x, z) if ramps else 0.0
        if lift > .01:                                           # on a ramp: stand on its surface and follow its slope along the mark
            if any(box_top(slab, x, z) is not None for slab in road_slabs):
                return None                                      # already on the road deck: the lane is over there, a mark would only lie on the shoulder (it was always buried under it)
            run = (ramp_top(x + math.sin(yaw) * .5, z + math.cos(yaw) * .5) - ramp_top(x - math.sin(yaw) * .5, z - math.cos(yaw) * .5))
            y, pitch = y + lift, -math.atan(run)
        return paint(name, x, y + PIT_LIFT, z, w, h, d, color, yaw, pitch)
    pal = track.get('palette', {})
    color = lambda name, default: tuple(pal[name]) if name in pal else default
    asphalt, apron = color('asphalt', (.108, .112, .13)), color('pit_apron', (.27, .25, .23))
    edge, white, yellow = color('pit_edge', (1.0, .46, .08)), color('pit_line', (.90, .90, .92)), color('pit_box', (.95, .78, .30))
    for piece in pit_road(track):
        paint('pit-asphalt', *piece[:6], asphalt, *piece[6:])
    smooth = bool(pal.get('pit_edge_smooth'))
    segs = pit_segments(track)
    for i, seg in enumerate(segs):
        x, z, yaw = (seg['p']['x'] + seg['q']['x']) / 2, (seg['p']['z'] + seg['q']['z']) / 2, seg['yaw']
        cx, cz = math.cos(yaw), -math.sin(yaw)
        if smooth and any(abs(seg['p'][key] - seg['q'][key]) > 1e-6 for key in ('left', 'right')):
            # the flare of the mouth and of the merge: the extents change from point to point, and one straight cube per segment at its start extent made the edge a flight of steps.
            # Each edge piece runs from the edge point of its start to the edge point of its end (one normal per point, so neighbours share their corner)
            for key, sign in (('left', -1), ('right', 1)):
                ends = []
                for j, pt in ((i, seg['p']), (i + 1, seg['q'])):
                    a, b = segs[j - 1]['yaw'] if j > 0 else None, segs[j]['yaw'] if j < len(segs) else None
                    pyaw = a if b is None else b if a is None else math.atan2(math.sin(a) + math.sin(b), math.cos(a) + math.cos(b))
                    lateral = sign * (pt[key] - .45)
                    ends.append((pt['x'] + math.cos(pyaw) * lateral, pt['z'] - math.sin(pyaw) * lateral))
                (ax, az), (bx, bz) = ends
                cube('pit-edge', (ax + bx) / 2, .03, (az + bz) / 2, .5, .03, math.hypot(bx - ax, bz - az) + .1, edge, math.atan2(bx - ax, bz - az))
        else:
            for lateral, width, tone in ((-seg['left'] + .45, .5, edge), (seg['right'] - .45, .5, edge)):
                cube('pit-edge', x + cx * lateral, .03, z + cz * lateral, width, .03, seg['length'] + .1, tone, yaw)
        if seg['left'] > seg['right'] + 1:                       # the apron in front of the bays: warm concrete, a white line separates it from the lane
            width = seg['left'] - seg['right']
            lateral = -(seg['right'] + width / 2)
            cube('pit-apron', x + cx * lateral, .02, z + cz * lateral, width, .03, seg['length'] + .1, apron, yaw)
            cube('pit-lane-line', x - cx * seg['right'], .045, z - cz * seg['right'], .22, .03, seg['length'] + .1, white, yaw)
    for bay in pit.get('bays', []):                              # the service box of every bay: a yellow outline
        yaw = bay['yaw']
        c, s = math.cos(yaw), -math.sin(yaw)
        u, v = math.sin(yaw), math.cos(yaw)
        w, d = bay['zone']['width'], bay['zone']['depth']
        for dx, dz, sx, sz in ((-d / 2, 0, .2, w), (d / 2, 0, .2, w), (0, -w / 2, d, .2), (0, w / 2, d, .2)):
            cube('pit-bay-box', bay['x'] + c * dx + u * dz, .05, bay['z'] + s * dx + v * dz, sx, .03, sz, yellow, yaw)
    pit_markings(track, pit, cube, white, edge, yellow)
    marker = next((m for m in pit.get('markers', []) if m['kind'] == 'timing'), None)
    if marker:                                                   # the finish line continues across the lane
        yaw = marker['yaw']
        c, s = math.cos(yaw), -math.sin(yaw)
        lane = pit['width']
        cells = int(lane // .8)
        for row in range(2):
            for k in range(cells):
                lateral = -lane / 2 + (k + .5) * lane / cells
                cube('finish-check', marker['x'] + c * lateral + math.sin(yaw) * (row - .5) * .8, .035, marker['z'] + s * lateral + math.cos(yaw) * (row - .5) * .8,
                     lane / cells, .04, .8, CREAM if (k + row) % 2 else DARK, yaw)
