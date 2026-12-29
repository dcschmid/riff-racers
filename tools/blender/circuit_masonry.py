"""Stone architecture for the road features of a masonry track (the Cathedral Circuit): everything a kart drives on or sees up close that is not a kit module.

A track opts in with `palette.masonry`; every other circuit is built exactly as before. All of it is derived from track.json (routes, ramps, hazards) and uses build.py's cube()
and mesh_object() helpers; colours come from the track palette through col(name, default).

`palette.masonry = 'steel'` is the industrial variant (Thunderforge): the same features in steel plate instead of stone. Shortcut mouths stop being a dark patch on the road: where a route
still lies on the road its floor is not drawn, the road is painted instead (yellow guide lines and arrows, the shortcut colour of this track), the floor starts with a bolted threshold plate
where the route leaves the road, and the barrier ends in a flared terminal either side of an opening. Launch ramps stand on a steel body with their own colour code (blue: the safe ramp,
red-orange: the risky one) and the twin ramps share one repaved approach with a hatched gore between them.

  corridor_floor   the floor of a ground corridor (the Cloister Cut): flagstones with stone kerbs, laid only where the corridor has left the main road (where it overlaps the road
                   the road is the floor and the lane is painted, `merge_lines`), with a lighter sill at each mouth, so the cut opens in the edge of the road instead of lying on it as a dark strip.
  gallery          the deck of a bridge route (the Broken Gallery): stone kerbs instead of neon strips, stair nosings on the climb, masonry piers instead of steel posts.
  ramp_bodies      every launch ramp stands on a stone body (cheeks, plinth, coping) instead of being a thin plank on the road.
  approach         the road before a launch ramp is repaved: ashlar panels and warning bands, so the jump is announced and the ramp grows out of a prepared stretch.
  hazard_marks     the exact footprint of every timed hazard painted on the road (hatched gold and dark) so the danger zone reads before the telegraph starts.
"""
import math
from track_geometry import main_distance, segments, road_slabs, box_top, route_geometry, ramp_frame, clear_route_spot, deck_gap_parts, shoulder_at

STONE = (.26, .26, .34)
STONE_LIGHT = (.45, .44, .53)
STONE_DARK = (.18, .18, .24)
GOLD = (.86, .66, .26)
SEAM = (.15, .15, .2)


def enabled(track):
    return bool(track.get('palette', {}).get('masonry'))


def steel(track):
    """True for the industrial variant (palette.masonry == 'steel'): the other value of the flag is the stone of the Cathedral."""
    return track.get('palette', {}).get('masonry') == 'steel'


YELLOW = (.95, .74, .10)               # shortcuts and warnings
BLACK = (.07, .07, .08)
RED = (1.0, .26, .07)                  # danger, and the risky ramp
BLUE = (.22, .58, 1.0)                 # the safe, technical route
PLATE = (.19, .21, .26)
PLATE_LIGHT = (.36, .38, .45)
WELD = (.62, .58, .50)
BOLT = (.52, .54, .60)


def lateral(yaw, offset):
    return math.cos(yaw) * offset, -math.sin(yaw) * offset


def emissive(obj):
    obj['surface_emissive'] = True
    return obj


def corridor_floor(track, cube, col):
    """Flagstone floor, kerbs and mouth sills for every ground corridor; nothing where the corridor still lies on the main road."""
    if steel(track):
        return steel_corridor_floor(track, cube, col)
    floor, kerb_a, kerb_b = col('corridor_floor', (.21, .21, .28)), col('kerb_a', STONE_LIGHT), col('kerb_b', STONE)
    sill, seam = col('corridor_sill', (.40, .39, .47)), col('corridor_seam', SEAM)
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        half = route['width'] / 2
        pieces = route_pieces(track, route)
        paved = [not inside and main_distance(track, cx, cz) >= 0 for cx, cz, _, _, _, inside in pieces]      # the flagstones end where the lane crosses the edge of the asphalt
        for i, (cx, cz, yaw, step, base, inside) in enumerate(pieces):
            if inside:
                continue
            for sign in (-1, 1):
                ox, oz = lateral(yaw, sign * (half - .28))
                if off_road(track, cx + ox, cz + oz):
                    cube('corridor-kerb', cx + ox, base + .09, cz + oz, .56, .2, step + .02, kerb_a if i % 2 == 0 else kerb_b, yaw)
            merge_lines(track, cube, col, (cx, cz, yaw, step, base), half, .28)
            if not paved[i]:
                continue
            cube('corridor-floor', cx, base - .115, cz, route['width'], .24, step + .05, floor, yaw)
            cube('corridor-seam', cx, base + .014, cz, route['width'] - .9, .02, .07, seam, yaw)
            first = i == 0 or not paved[i - 1]
            last = i == len(pieces) - 1 or not paved[i + 1]
            for edge, flag in ((-step / 2 + .3, first), (step / 2 - .3, last)):      # a lighter sill where the corridor leaves / meets the road
                if flag:
                    cube('corridor-sill', cx + math.sin(yaw) * edge, base + .018, cz + math.cos(yaw) * edge, route['width'], .03, .6, sill, yaw)
                    for sign in (-1, 1):
                        ox, oz = lateral(yaw, sign * (half - .5))
                        emissive(cube('ember-glow-sill', cx + math.sin(yaw) * edge + ox, base + .04, cz + math.cos(yaw) * edge + oz, .12, .03, .5, col('bridge_edge', GOLD), yaw))


def off_road(track, x, z):
    """True where a kerb may stand: beside the asphalt of the main road. Karts drive the lap's lanes there, so nothing raised may lie on it (Sprint 6 C03-T15)."""
    return main_distance(track, x, z) > .15


def merge_lines(track, cube, col, piece, half, inset):
    """The edge of a stone route where it crosses the asphalt, painted: one dash per piece on each side that has no kerb there. The merge lanes of the Cathedral run along the outer
    lane for a few metres (cathedral_cuts.py, THE MERGES); raised kerbs and a second floor on the road read as an obstacle and flickered."""
    cx, cz, yaw, step, base = piece
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * (half - inset))
        if not off_road(track, cx + ox, cz + oz):
            cube('route-line', cx + ox, base + .03, cz + oz, .2, .02, step * .7, col('route_mark', GOLD), yaw)


def deck_mouth(track, cube, col, route, a, b):
    """The leg a -> b of a stone deck that crosses the edge of the road: the deck is laid in 2 m pieces up to the edge (a finger's breadth above the shoulder, so the two never share a
    plane), the kerbs stand only beside the asphalt, and the lane on the asphalt is painted."""
    deck, kerb, edge = col('bridge_deck', (.2, .2, .28)), col('kerb_a', STONE_LIGHT), col('bridge_edge', GOLD)
    w = route['width']
    for cx, cz, yaw, step, base, inside in route_pieces(track, dict(route, points=[a, b])):
        if inside:
            continue
        merge_lines(track, cube, col, (cx, cz, yaw, step, base), w / 2, .3)
        if main_distance(track, cx, cz) >= 0:
            cube('solo-deck', cx, base - .1, cz, w, .24, step + .3, deck, yaw)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (w / 2 - .3))
            if off_road(track, cx + ox, cz + oz):
                cube('gallery-kerb', cx + ox, base + .14, cz + oz, .6, .28, step + .05, kerb, yaw)
                ox, oz = lateral(yaw, sign * (w / 2 - .72))
                emissive(cube('ember-glow-inlay', cx + ox, base + .035, cz + oz, .1, .03, step, edge, yaw))


def top_of(pieces, x, z):
    """Height of the highest of these boxes at (x, z), None beside all of them."""
    return max((h for h in (box_top(p, x, z) for p in pieces) if h is not None), default=None)


def near_segments(track, piece, reach):
    """The segments of the lap within `reach` m of a deck piece: main_distance over them alone is right for every place of the piece that is nearer to the road than that."""
    x, _, z, _, _, d, _, _ = piece
    return [s for s in segments(track) if math.hypot((s['p']['x'] + s['q']['x']) / 2 - x, (s['p']['z'] + s['q']['z']) / 2 - z)
            <= reach + d / 2 + s['width'] / 2 + math.hypot(s['q']['x'] - s['p']['x'], s['q']['z'] - s['p']['z']) / 2]


def beside_road(track, piece, offset, margin, step=.25):
    """[(from, to)] metres along a deck piece (0 = its middle) where the line `offset` m beside its centre line runs at least `margin` m beside the asphalt; the whole piece where the road is far."""
    x, _, z, _, _, d, yaw, pitch = piece
    near = near_segments(track, piece, abs(offset) + margin)
    if not near:
        return [(-d / 2, d / 2)]
    ox, oz = lateral(yaw, offset)
    n, out = max(1, math.ceil(d / step)), []
    for k in range(n):
        lo, hi = -d / 2 + k * d / n, -d / 2 + (k + 1) * d / n
        if not all(main_distance(track, x + ox + math.sin(yaw) * math.cos(pitch) * at, z + oz + math.cos(yaw) * math.cos(pitch) * at, near) >= margin for at in (lo, hi)):
            continue
        if out and abs(out[-1][1] - lo) < 1e-6:
            out[-1] = (out[-1][0], hi)
        else:
            out.append((lo, hi))
    return [r for r in out if r[1] - r[0] > .5]


def deck_cells(track, piece, margin=.3, step=.3):
    """[(from, to, left, right)] the deck of a piece cut along the edge of the road: metres along it (0 = its middle) and across it. One cell where the whole width is beside the asphalt, short
    ones along the edge. `margin`: the cells end under the painted edge line of the road (.075 to .525 m beside the asphalt), which covers their steps."""
    x, _, z, w, _, d, yaw, pitch = piece
    near = near_segments(track, piece, w / 2 + margin)
    if not near:
        return [(-d / 2, d / 2, -w / 2, w / 2)]
    n, m, out = max(1, math.ceil(d / step)), math.ceil(w / .1), []
    for k in range(n):
        lo, hi = -d / 2 + k * d / n, -d / 2 + (k + 1) * d / n
        flat, best, start = (lo + hi) / 2 * math.cos(pitch), None, None
        for i in range(m + 2):
            offset = -w / 2 + i * w / m
            ox, oz = lateral(yaw, offset)
            free = i <= m and main_distance(track, x + ox + math.sin(yaw) * flat, z + oz + math.cos(yaw) * flat, near) >= margin
            if free and start is None:
                start = offset
            if not free and start is not None:
                if best is None or offset - w / m - start > best[1] - best[0]:
                    best = (start, offset - w / m)
                start = None
        if best is None or best[1] - best[0] < .3:
            continue
        if out and out[-1][2:] == best and abs(out[-1][1] - lo) < 1e-6:
            out[-1] = (out[-1][0], hi) + best
        else:
            out.append((lo, hi) + best)
    return out


def steel_deck(track, cube, col, piece):
    """One piece of a steel bridge deck. Karts of the lap drive on the asphalt, so nothing raised may lie on it (until Sprint 6 F01 179 m of kerbs did, on four tracks): the deck is cut along the
    edge of the road, each kerb ends where its side of the lane meets the asphalt, and `fork_marks` paints the lane from there."""
    x, y, z, w, h, d, yaw, pitch = piece
    deck, edge, kerb, center = col('bridge_deck', (.2, .2, .28)), col('bridge_edge', GOLD), col('kerb_a', STONE_LIGHT), col('bridge_center', (.82, .72, .52))

    def bar(name, offset, lo, hi, up, width, height, color, share=1.0):
        ox, oz = lateral(yaw, offset)
        mid = (lo + hi) / 2
        flat = mid * math.cos(pitch)
        return cube(name, x + ox + math.sin(yaw) * flat, y + up - mid * math.sin(pitch), z + oz + math.cos(yaw) * flat, width, height, (hi - lo) * share, color, yaw, pitch)
    for lo, hi, left, right in deck_cells(track, piece):
        bar('solo-deck', (left + right) / 2, max(lo - .01, -d / 2), min(hi + .01, d / 2), 0, right - left, h, deck)       # a centimetre into the next cell: no hairline between them
    for lo, hi in beside_road(track, piece, 0, .4):
        emissive(bar('ember-glow-centre', 0, lo, hi, h / 2 + .03, .2, .05, center, .6))
    for sign in (-1, 1):
        for lo, hi in beside_road(track, piece, sign * (w / 2 - .3), .35):
            bar('gallery-kerb', sign * (w / 2 - .3), lo, hi, h / 2 + .14, .6, .28, kerb)
        for lo, hi in beside_road(track, piece, sign * (w / 2 - .72), .4):
            emissive(bar('ember-glow-inlay', sign * (w / 2 - .72), lo, hi, h / 2 + .03, .1, .03, edge, .96))


def gallery(track, cube, col):
    """The deck of a bridge route in stone: kerbs instead of neon strips, stair nosings on the climb, masonry piers instead of steel posts, and a gate tower pair on each end.
    Pieces whose whole strip still lies on the main road are not drawn (the road is the deck there)."""
    deck, deck_edge, kerb = col('bridge_deck', (.2, .2, .28)), col('bridge_edge', GOLD), col('kerb_a', STONE_LIGHT)
    pier, cap, center = col('bridge_post', STONE), col('kerb_a', STONE_LIGHT), col('bridge_center', (.82, .72, .52))
    lift = track.get('palette', {}).get('deck_lift', 0.0)          # opt-in (Frostfire Run): metres a deck piece that overlaps the main road is lifted
    nosings = track.get('palette', {}).get('deck_nosing', True)    # opt-out (Frostfire Run): its climb is a plain plate, a rung every 1.5 m read as a ladder
    roads = [slab for slab, _ in road_slabs(track)] if steel(track) else []
    for route in track.get('shortcuts', []):
        if route.get('kind') not in ('bridge', 'drop'):
            continue
        pit = route.get('deck_pit')
        legs = [(a, b) for a, b in zip(route['points'], route['points'][1:]) if not a.get('air')]       # route_geometry: one piece per leg that is not airborne
        for (leg, after), (x, y, z, w, h, d, yaw, pitch) in zip(legs, route_geometry({'shortcuts': [route]})):
            on_road = main_distance(track, x, z) < -(w / 2 + .4)
            if on_road and not steel(track):
                continue
            if not steel(track) and abs(pitch) < .01 and min(main_distance(track, p['x'], p['z']) for p in (leg, after)) < w / 2:
                deck_mouth(track, cube, col, route, leg, after)
                continue
            if pit and leg.get('open'):
                open_deck(cube, col, pit, x, y, z, w, h, d, yaw, pitch)
                continue
            if lift and main_distance(track, x, z) < w / 2 + 1.0:
                y += lift                                       # the piece still overlaps the asphalt of the main road: lifted a hand's breadth, so deck and road never share a plane (z-fighting)
            rotation = lateral(yaw, 1.0)
            if steel(track):
                ground = top_of(roads, x, z)
                if ground is not None and abs(y + h / 2 - ground) < .01:
                    y += .02                                    # deck and asphalt in one plane: lifted a finger's breadth
                steel_deck(track, cube, col, (x, y, z, w, h, d, yaw, pitch))
                if on_road:
                    continue
            else:
                cube('solo-deck', x, y, z, w, h, d, deck, yaw, pitch)
                emissive(cube('ember-glow-centre', x, y + h / 2 + .03, z, .2, .05, d * .6, center, yaw, pitch))
            for sign in () if steel(track) else (-1, 1):
                off = sign * (w / 2 - .3)
                cube('gallery-kerb', x + rotation[0] * off, y + h / 2 + .14, z + rotation[1] * off, .6, .28, d, kerb, yaw, pitch)
                emissive(cube('ember-glow-inlay', x + rotation[0] * sign * (w / 2 - .72), y + h / 2 + .03, z + rotation[1] * sign * (w / 2 - .72), .1, .03, d * .96, deck_edge, yaw, pitch))
            if nosings and abs(pitch) > .08:                                  # the climb: stair nosings every 1.5 m (the deck itself is a smooth slope)
                for s in range(max(1, int(d // 1.5))):
                    along = -d / 2 + (s + .5) * 1.5
                    flat = along * math.cos(pitch)
                    cube('gallery-nosing', x + math.sin(yaw) * flat, y + h / 2 + .03 - along * math.sin(pitch), z + math.cos(yaw) * flat, w - 1.4, .07, .3, kerb, yaw, pitch)
            if y > 1.5 and d > 3.0:                                           # masonry piers under the deck, a capital on each
                for sign in (-1, 1):
                    off = sign * w * .38
                    px, pz = x + rotation[0] * off, z + rotation[1] * off
                    if lift and main_distance(track, px, pz) < 1.5:               # opt-in (Frostfire Run): no pier on or beside the asphalt, the road's own foundation carries a deck that lies on it
                        continue
                    top = y - h / 2
                    cube('gallery-pier', px, top / 2, pz, 1.2, top, 1.2, pier, yaw)
                    cube('gallery-capital', px, top - .2, pz, 1.7, .4, 1.7, cap, yaw)
        for from_end in (False, True):
            spot = None if steel(track) else clear_route_spot(track, route, from_end, leg=route['width'] / 2 + 1.6)       # a steel track stands its gates as kit props (the beacons and gates of the dressing)
            if spot is not None:
                gate_tower(cube, spot, route['width'], col)


def open_deck(cube, col, pit, x, y, z, w, h, d, yaw, pitch):
    """An open leg of a bridge over a closed pit (`deck_pit`, Sprint 6 I01-T06, the Backstage Bridge): the drop must read from the chase camera. The deck edge is a flat
    yellow and black hazard band (no kerb that looks like a parapet), a striped orange girder hangs under each edge, and the pit floor below is a dark plate with yellow
    lines along its walls, so the eye finds the ground two metres down."""
    deck, center = col('bridge_deck', (.2, .2, .28)), col('bridge_center', (.82, .72, .52))
    yellow, black, girder = col('kerb_a', (.95, .74, .10)), col('kerb_b', (.07, .07, .08)), col('bridge_edge', GOLD)
    floor, line = col('corridor_seam', STONE_DARK), col('kerb_a', (.95, .74, .10))
    cube('solo-deck', x, y, z, w, h, d, deck, yaw, pitch)
    emissive(cube('ember-glow-centre', x, y + h / 2 + .03, z, .2, .05, d * .6, center, yaw, pitch))
    blocks = max(1, int(d // 1.0))
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * (w / 2 - .3))
        for k in range(blocks):
            along = -d / 2 + (k + .5) * d / blocks
            flat = along * math.cos(pitch)
            cube('deck-edge-hazard', x + ox + math.sin(yaw) * flat, y + h / 2 + .02 - along * math.sin(pitch), z + oz + math.cos(yaw) * flat,
                 .6, .04, d / blocks + .02, yellow if k % 2 == 0 else black, yaw, pitch)
        gx, gz = lateral(yaw, sign * (w / 2 - .2))
        cube('deck-girder', x + gx, y - h / 2 - .3, z + gz, .4, .6, d, girder, yaw, pitch)
        sx, sz = lateral(yaw, sign * (w / 2 + .02))
        for k in range(blocks):
            if k % 2:
                continue
            along = -d / 2 + (k + .5) * d / blocks
            flat = along * math.cos(pitch)
            cube('deck-girder-stripe', x + sx + math.sin(yaw) * flat, y - h / 2 - .3 - along * math.sin(pitch), z + sz + math.cos(yaw) * flat,
                 .04, .62, d / blocks * .5, black, yaw, pitch)
    reach = w / 2 + pit['offset'] - .25                     # the inner face of the pit wall
    flat_length = d * math.cos(pitch)
    cube('pit-floor', x, .02, z, 2 * reach, .04, flat_length + .1, floor, yaw)
    for sign in (-1, 1):
        lx, lz = lateral(yaw, sign * (reach - .5))
        cube('pit-line', x + lx, .05, z + lz, .25, .03, flat_length + .1, line, yaw)
        top = y - h / 2 - .6                                 # a steel pier under each deck edge at the leg's middle (the gallery's masonry pier in steel)
        if top > .8:
            px, pz = lateral(yaw, sign * w * .38)
            cube('deck-pier', x + px, top / 2, z + pz, .5, top, .5, girder, yaw)


def gate_tower(cube, spot, width, col):
    """A pair of stone towers either side of a route with a lintel across: they stand on the ground (a pier from the ground up to the deck) and rise 9 m above the deck, so the lintel
    (8 m over the deck) stays above the chase camera."""
    stone, light, dark = col('bridge_post', STONE), col('kerb_a', STONE_LIGHT), col('corridor_seam', STONE_DARK)
    x, z, yaw, y = spot
    half = width / 2 + 1.6
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * half)
        cube('gate-tower-pier', x + ox, (y - .4) / 2, z + oz, 1.9, y - .4, 1.9, dark, yaw)
        cube('gate-tower', x + ox, y + 4.3, z + oz, 1.6, 9.4, 1.6, stone, yaw)
        for band in (1.2, 3.8, 6.4):
            cube('gate-tower-band', x + ox, y + band, z + oz, 1.85, .22, 1.85, light, yaw)
        cube('gate-tower-cap', x + ox, y + 9.2, z + oz, 2.1, .5, 2.1, light, yaw)
        cube('gate-tower-crest', x + ox, y + 9.9, z + oz, 1.2, .9, 1.2, stone, yaw, 0)
    cube('gate-lintel', x, y + 8.3, z, 2 * half - .8, 1.0, 1.4, stone, yaw)
    cube('gate-lintel-band', x, y + 8.9, z, 2 * half - .6, .2, 1.6, light, yaw)
    for sign in (-1, 1):
        ox, oz = lateral(yaw, sign * (half - 1.4))
        cube('gate-corbel', x + ox, y + 7.5, z + oz, 1.3, .8, 1.3, light, yaw)


def wedge(mesh, name, vertices, color):
    """A closed convex solid from 6 vertices (a triangular prism); faces are wound outwards by their centroid."""
    from mathutils import Vector
    centroid = sum((Vector(v) for v in vertices), Vector()) / len(vertices)
    faces = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (2, 5, 3, 0)]
    out = []
    for f in faces:
        pts = [Vector(vertices[i]) for i in f]
        normal = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        centre = sum(pts, Vector()) / len(pts)
        out.append(tuple(f) if normal.dot(centre - centroid) >= 0 else tuple(reversed(f)))
    return mesh(name, vertices, out, (0, 0, 0), color)


def ramp_bodies(track, cube, mesh, col):
    """A stone body under every ramp: the cheeks rise with the slope, a plinth runs along the foot, a coping crowns the cheek."""
    if steel(track):
        return steel_ramp_bodies(track, cube, mesh, col)
    body, plinth, coping = col('ramp_body', (.23, .23, .31)), col('kerb_b', STONE), col('kerb_a', STONE_LIGHT)
    for r in track.get('ramps', []):
        px, pz, yaw, base = ramp_frame(track, r)
        length, height, width = r['length'], r['height'], r['width']            # the body is as wide as the plank: its cheeks are the walls of the collision (track_geometry.ramp_supports)
        cx, cz = px + math.cos(yaw) * r.get('offset', 0), pz - math.sin(yaw) * r.get('offset', 0)
        s, c = math.sin(yaw), math.cos(yaw)

        def at(u, v, y):          # blender coordinates of a point at u metres along the ramp and v metres to its right
            return (cx + s * u + c * v, -(cz + c * u - s * v), y)
        tail, lip = base - .05, base + height - .26
        wedge(mesh, 'ramp-body', [at(-length / 2, -width / 2, tail), at(length / 2, -width / 2, tail), at(length / 2, -width / 2, lip),
                                  at(-length / 2, width / 2, tail), at(length / 2, width / 2, tail), at(length / 2, width / 2, lip)], body)
        pitch = -math.atan2(height, length)
        slope = math.hypot(length, height)
        for sign in (-1, 1):
            ox, oz = lateral(yaw, sign * (width / 2 + .12))
            cube('ramp-plinth', cx + ox, base + .1, cz + oz, .5, .2, length + 1.2, plinth, yaw)
            ox, oz = lateral(yaw, sign * (width / 2 - .25))
            cube('ramp-coping', cx + ox, base + height / 2 - .17, cz + oz, .5, .16, slope, coping, yaw, pitch)


def approach(track, cube, col):
    """Ashlar panels and warning bands on the road before every launch ramp (grouped by node: a twin ramp has one approach)."""
    if steel(track):
        return steel_approach(track, cube, col)
    panel, seam, band = col('approach', (.335, .335, .415)), col('corridor_seam', SEAM), col('approach_band', (.62, .58, .68))
    groups = {}
    for r in track.get('ramps', []):
        if r.get('route'):
            continue
        groups.setdefault(r['node'], []).append(r)
    pts = track['points']
    for node, ramps in groups.items():
        p, q = pts[node - 1], pts[node % len(pts)]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        base = p.get('y', 0)
        width = p.get('width', track['width'])
        tail = max(r['length'] for r in ramps) / 2
        length = 14.0
        for k in range(int(length // 3.5)):                                    # ashlar panels, 3.5 m long, a seam between them
            along = -tail - 1.5 - k * 3.5 - 1.75
            x, z = p['x'] + math.sin(yaw) * along, p['z'] + math.cos(yaw) * along
            cube('approach-panel', x, base + .012, z, width - .6, .02, 3.38, panel, yaw)
            cube('approach-seam', x + math.sin(yaw) * -1.75, base + .026, z + math.cos(yaw) * -1.75, width - .6, .02, .1, seam, yaw)
        for k, gap in enumerate((3.0, 7.0, 11.0)):                              # three warning bands, closer together toward the ramp
            along = -tail - gap
            x, z = p['x'] + math.sin(yaw) * along, p['z'] + math.cos(yaw) * along
            for lane in (-1, 1):
                ox, oz = lateral(yaw, lane * width * .22)
                emissive(cube('ember-glow-band', x + ox, base + .04, z + oz, width * .38, .03, .32, band, yaw + lane * .5))


def hazard_marks(track, cube, col):
    """The footprint of every timed hazard on the asphalt: a dark field with a gold hatch (and a gold border for a pendulum's lane)."""
    ink, field, border = col('hazard_gold', (.86, .64, .2)), col('hazard_field', (.07, .065, .09)), col('hazard_gold', (.86, .64, .2))
    pts = track['points']
    for h in track.get('timed_hazards', []):
        if h.get('kind') == 'grate':
            continue                     # a hot grate (Iron Chorus, Sprint 6 I01-T10) is its own footprint: its plates lie on the road and follow the grade, flat paint would not
        p, q = pts[h['node'] - 1], pts[h['node'] % len(pts)]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        half = p.get('width', track['width']) / 2
        wall = half + p.get('shoulder', track['shoulder']) - .25
        side, base = h['side'], p.get('y', 0)
        # a scaffold sweep (Iron Chorus, Sprint 6 I01-T11) may stand on a grade (the guitar neck rises 3 %): its field lies on the slope of its segment (route_geometry's pitch);
        # every other footprint stays flat as it was built
        pitch = -math.atan2(q.get('y', 0) - base, math.hypot(q['x'] - p['x'], q['z'] - p['z'])) if h.get('kind') == 'sweep' else 0
        if h.get('kind') == 'swing':
            lo, hi = abs(h['lateral']) - h['radius'] - .6, abs(h['lateral']) + h['radius'] + .6
            along_len = h['length'] + 1.2
        else:
            lo, hi = wall - h['reach'], half                                    # the part of the footprint that lies on the asphalt
            along_len = h['length'] + 1.4
        lo, hi = max(lo, 0), min(hi, half)
        if hi - lo < .5:
            continue
        middle = side * (lo + hi) / 2
        ox, oz = lateral(yaw, middle)
        cx, cz = p['x'] + ox, p['z'] + oz
        cube('hazard-field', cx, base + .014, cz, hi - lo, .02, along_len, field, yaw, pitch)
        for k in range(int((hi - lo) // .9)):
            v = side * (lo + .45 + k * .9)
            if v * side > hi:
                break
            sx, sz = lateral(yaw, v)
            cube('hazard-hatch', p['x'] + sx, base + .03, p['z'] + sz, .34, .02, along_len - .2, ink if k % 2 == 0 else field, yaw, pitch)
        if h.get('kind') == 'swing':
            for edge in (-along_len / 2 + .15, along_len / 2 - .15):
                emissive(cube('ember-glow-hazard', cx + math.sin(yaw) * edge, base + .04, cz + math.cos(yaw) * edge, hi - lo, .03, .3, border, yaw))


# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
# Steel (palette.masonry == 'steel'): the industrial variant of the features above
# ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------


def route_pieces(track, route, step=2.0):
    """[(x, z, yaw, length, base height, inside)] of a route polyline cut into ~`step` m pieces; `inside`: the whole strip lies on the main road (the road is the floor there)."""
    half = route['width'] / 2
    out = []
    for a, b in zip(route['points'], route['points'][1:]):
        if a.get('air'):
            continue
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        length = math.hypot(dx, dz)
        n = max(1, round(length / step))
        for k in range(n):
            t = (k + .5) / n
            cx, cz = a['x'] + dx * t, a['z'] + dz * t
            out.append((cx, cz, math.atan2(dx, dz), length / n, (a.get('y', 0) + b.get('y', 0)) / 2, main_distance(track, cx, cz) < -(half + .4)))
    return out


def bolts(cube, x, z, base, yaw, across, along, color, top=.03):
    """A bolt head at each corner of a plate (`across` x `along` metres, centre x, z)."""
    for sa in (-1, 1):
        for sb in (-1, 1):
            ox, oz = lateral(yaw, sa * across / 2)
            cube('plate-bolt', x + ox + math.sin(yaw) * sb * along / 2, base + top, z + oz + math.cos(yaw) * sb * along / 2, .16, .04, .16, color, yaw)


def steel_corridor_floor(track, cube, col):
    """Steel service floor for every ground corridor: plates with seams and bolts, hazard-striped kerbs, nothing where the corridor still lies on the main road, and a threshold plate
    (lighter steel, bolted, with an amber edge) where the floor starts and where it ends, so the cut opens in the edge of the road instead of lying on it as a dark patch.
    `palette.merge_paint` (opt-in, Thunderforge, Sprint 6 T04-T15): the floor ends at the edge of the asphalt, kerbs stand only beside it and `fork_marks` paints the lane across it."""
    floor, seam, plate = col('corridor_floor', PLATE), col('corridor_seam', (.09, .1, .13)), col('corridor_sill', PLATE_LIGHT)
    yellow, black, bolt, glow = col('kerb_a', YELLOW), col('kerb_b', BLACK), col('plate_bolt', BOLT), col('route_glow', YELLOW)
    lift = track.get('palette', {}).get('deck_lift', 0.0)          # opt-in (Frostfire Run): a floor piece that overlaps the main road is lifted, so it never shares a plane with the asphalt
    paint = track.get('palette', {}).get('merge_paint')
    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        half = route['width'] / 2
        pieces = route_pieces(track, route)
        bare = [inside or bool(paint) and main_distance(track, cx, cz) < 0 for cx, cz, _, _, _, inside in pieces]      # no steel floor here: the road is the floor
        for i, (cx, cz, yaw, step, base, inside) in enumerate(pieces):
            if inside:
                continue
            if lift and main_distance(track, cx, cz) < half + 1.0:
                base += lift
            if not bare[i]:
                cube('corridor-floor', cx, base - .115, cz, route['width'], .24, step + .05, floor, yaw)
                cube('corridor-seam', cx, base + .014, cz, route['width'] - .9, .02, .07, seam, yaw)
            for sign in (-1, 1):
                ox, oz = lateral(yaw, sign * (half - .28))
                if not paint or off_road(track, cx + ox, cz + oz):
                    cube('corridor-kerb', cx + ox, base + .09, cz + oz, .56, .2, step + .02, yellow if i % 2 == 0 else black, yaw)
            if bare[i]:
                continue
            if i % 2 == 0:
                bolts(cube, cx, cz, base, yaw, route['width'] - 1.5, step - .5, bolt)
            first = i == 0 or bare[i - 1]
            last = i == len(pieces) - 1 or bare[i + 1]
            for edge, flag in ((-step / 2 + .45, first), (step / 2 - .45, last)):
                if flag:
                    ex, ez = cx + math.sin(yaw) * edge, cz + math.cos(yaw) * edge
                    cube('corridor-sill', ex, base + .02, ez, route['width'] + .3, .035, .9, plate, yaw)
                    cube('corridor-weld', ex + math.sin(yaw) * .5 * (1 if edge > 0 else -1), base + .042, ez + math.cos(yaw) * .5 * (1 if edge > 0 else -1), route['width'] - .2, .015, .06, WELD, yaw)
                    bolts(cube, ex, ez, base, yaw, route['width'] - .3, .6, bolt, .045)
                    for sign in (-1, 1):
                        ox, oz = lateral(yaw, sign * (half - .5))
                        emissive(cube('ember-glow-sill', ex + ox, base + .045, ez + oz, .14, .03, .7, glow, yaw))


def fork_marks(track, cube, col):
    """Where a shortcut still lies on the main road its lane is painted instead of drawn: two dashed yellow edge lines and a yellow arrow every 8 m (pointing along the route), so the road
    visibly splits into a second lane that carries on as the shortcut. The same marks lead the shortcut back in at its exit (the arrows point along the route, away from the corridor).
    The paint lies on what is drawn there, the asphalt or the end of the deck, and follows its slope: by the height of the route alone it lay up to .39 m under the road of Thunderforge and up to .41 m over it."""
    yellow, paint = col('route_mark', YELLOW), track.get('palette', {}).get('merge_paint')
    lift, roads = track.get('palette', {}).get('deck_lift', 0.0), [slab for slab, _ in road_slabs(track)]
    for route in track.get('shortcuts', []):
        if route.get('kind') not in ('corridor', 'bridge', 'drop'):
            continue
        half, decks = route['width'] / 2, route_geometry({'shortcuts': [route]})
        pieces = route_pieces(track, route)
        for i, (cx, cz, yaw, step, base, inside) in enumerate(pieces):
            across = (bool(paint) or route['kind'] != 'corridor') and not inside       # the lane crosses the edge of the asphalt: each side is painted as long as it lies on the road
            if not inside and not across:
                continue
            bridge = route['kind'] != 'corridor'
            bare = inside or bridge or main_distance(track, cx, cz) < 0                # no floor of the route on the asphalt here (a bridge deck is cut along its edge)

            def ground(x, z):
                road, deck = top_of(roads, x, z), top_of(decks, x, z)
                if road is not None and (bare or deck is None):
                    return road
                return base if deck is None else max(deck + lift, deck if road is None else road)
            if i % 2 == 0:
                for sign in (-1, 1):
                    ox, oz = lateral(yaw, sign * (half - .12))
                    if across and off_road(track, cx + ox, cz + oz):
                        continue
                    lo, hi = -step * .4, step * .4
                    back, middle, front = (ground(cx + ox + math.sin(yaw) * at, cz + oz + math.cos(yaw) * at) for at in (lo, 0, hi))
                    if abs((back + front) / 2 - middle) > .04:              # the dash would bridge the foot of a climb: only its flatter half
                        lo, back, hi, front = (lo, back, 0, middle) if abs(back - middle) < abs(front - middle) else (0, middle, hi, front)
                    at, pitch = (lo + hi) / 2, -math.atan2(front - back, hi - lo) if abs(front - back) > .004 else 0
                    cube('route-line', cx + ox + math.sin(yaw) * at, (back + front) / 2 + .03, cz + oz + math.cos(yaw) * at, .16, .02, hi - lo, yellow, yaw, pitch)
            if i % 4 == 1 and (inside or main_distance(track, cx, cz) < (-.8 if bridge else 0)):
                for sign in (-1, 1):
                    ox, oz = lateral(yaw, sign * .62)
                    x, z = cx + ox + math.sin(yaw) * .35, cz + oz + math.cos(yaw) * .35
                    cube('route-arrow', x, ground(x, z) + .031, z, 1.3, .02, .2, yellow, yaw + sign * .6)


def terminals(track, cube, col):
    """The barrier ends in a striped terminal either side of every shortcut opening (a raw cut ends of a modular barrier read as a hole): a yellow and black block on the barrier line with an
    amber lamp on top, 0.6 m back from the end so it stands on the last piece."""
    yellow, black = col('kerb_a', YELLOW), col('kerb_b', BLACK)
    pts = track['points']
    n = len(pts)
    for route in track.get('shortcuts', []):
        for g in route.get('openings', []):
            for node, sign_along in ((g['from'], -1), (g['to'] % n + 1, 1)):
                p, q = pts[(node - 1) % n], pts[node % n]
                yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
                half = p.get('width', track['width']) / 2 + p.get('shoulder', track['shoulder'])
                x, z = p['x'] + math.cos(yaw) * g['side'] * half + math.sin(yaw) * sign_along * .7, p['z'] - math.sin(yaw) * g['side'] * half + math.cos(yaw) * sign_along * .7
                base = p.get('y', 0)
                cube('barrier-end', x, base + .85, z, .9, 1.7, 1.2, yellow, yaw)
                for k, h in enumerate((.35, .95, 1.55)):
                    cube('barrier-end-band', x, base + h, z, .94, .2, 1.24, black, yaw)
                emissive(cube('beacon-lens-end', x, base + 1.84, z, .34, .22, .34, (1.0, .52, .12), yaw))


def steel_ramp_bodies(track, cube, mesh, col):
    """A steel body under every ramp: a welded wedge between two cheeks, a base frame along the foot, and an angle-iron edge in the ramp's colour code (blue: the safe ramp, red-orange: the risky
    one). The cheeks are the walls of the collision (track_geometry.ramp_supports)."""
    body, frame, bolt = col('ramp_body', (.17, .19, .24)), col('plate_light', PLATE_LIGHT), col('plate_bolt', BOLT)
    codes = {'normal': col('ramp_safe', BLUE), 'risk': col('ramp_risk', RED)}
    for r in track.get('ramps', []):
        px, pz, yaw, base = ramp_frame(track, r)
        length, height, width = r['length'], r['height'], r['width']
        cx, cz = px + math.cos(yaw) * r.get('offset', 0), pz - math.sin(yaw) * r.get('offset', 0)
        s, c = math.sin(yaw), math.cos(yaw)

        def at(u, v, y):
            return (cx + s * u + c * v, -(cz + c * u - s * v), y)
        tail, lip = base - .05, base + height - .26
        built = r.get('body') is not False                              # a ramp whose body is a kit module (the broken bridge of the Frostfire Leap) draws only its glowing edges
        if built:
            wedge(mesh, 'ramp-body', [at(-length / 2, -width / 2, tail), at(length / 2, -width / 2, tail), at(length / 2, -width / 2, lip),
                                      at(-length / 2, width / 2, tail), at(length / 2, width / 2, tail), at(length / 2, width / 2, lip)], body)
        pitch = -math.atan2(height, length)
        slope = math.hypot(length, height)
        code = codes.get(r.get('variant'), YELLOW)
        for sign in (-1, 1):
            if built:
                ox, oz = lateral(yaw, sign * (width / 2 + .12))
                cube('ramp-plinth', cx + ox, base + .1, cz + oz, .5, .2, length + 1.2, frame, yaw)
            ox, oz = lateral(yaw, sign * (width / 2 - .25))
            emissive(cube('ember-glow-ramp', cx + ox, base + height / 2 - .17, cz + oz, .42, .16, slope, code, yaw, pitch))
            for k in range(int(length // 2.4) if built else 0):       # bolt heads along the cheek, one every 2.4 m
                u = -length / 2 + (k + .5) * length / int(length // 2.4)
                ox, oz = lateral(yaw, sign * (width / 2 + .12))
                cube('ramp-bolt', cx + ox + s * u, base + .22, cz + oz + c * u, .16, .05, .16, bolt, yaw)


def steel_approach(track, cube, col):
    """The road before a launch ramp is repaved in steel plates (3.5 m, a weld seam between them, bolts at the corners) and the twin ramps share it: each ramp has its own coloured lane (blue to
    the safe ramp, red-orange to the risky one) and a hatched yellow and black gore fills the strip between the two planks, narrowing away from them over 14 m."""
    plate, seam, bolt = col('approach', (.26, .28, .34)), col('corridor_seam', (.09, .1, .13)), col('plate_bolt', BOLT)
    codes = {'normal': col('ramp_safe', BLUE), 'risk': col('ramp_risk', RED)}
    yellow, black = col('kerb_a', YELLOW), col('kerb_b', BLACK)
    groups = {}
    for r in track.get('ramps', []):
        if r.get('route'):
            continue
        groups.setdefault(r['node'], []).append(r)
    pts = track['points']
    for node, ramps in groups.items():
        p, q = pts[node - 1], pts[node % len(pts)]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        base = p.get('y', 0)
        width = p.get('width', track['width'])
        tail = max(r['length'] for r in ramps) / 2
        length = 14.0
        for k in range(int(length // 3.5)):
            along = -tail - 1.5 - k * 3.5 - 1.75
            x, z = p['x'] + math.sin(yaw) * along, p['z'] + math.cos(yaw) * along
            cube('approach-panel', x, base + .012, z, width - .6, .02, 3.38, plate, yaw)
            cube('approach-seam', x + math.sin(yaw) * -1.75, base + .026, z + math.cos(yaw) * -1.75, width - .6, .02, .1, seam, yaw)
            bolts(cube, x, z, base, yaw, width - 1.4, 3.0, bolt, .024)
        ordered = sorted(ramps, key=lambda r: r.get('offset', 0))
        for r in ordered:                                                       # a coloured lane to each plank: two edge lines and a run of chevrons that point at the ramp
            code = codes.get(r.get('variant'), yellow)
            offset = r.get('offset', 0)
            for sign in (-1, 1):
                ox, oz = lateral(yaw, offset + sign * (r['width'] / 2 - .2))
                x, z = p['x'] + ox - math.sin(yaw) * (tail + length / 2), p['z'] + oz - math.cos(yaw) * (tail + length / 2)
                emissive(cube('ember-glow-lane', x, base + .04, z, .2, .03, length, code, yaw))
            for k, gap in enumerate((2.5, 5.5, 8.5, 11.5)):
                for sign in (-1, 1):
                    ox, oz = lateral(yaw, offset + sign * r['width'] * .2)
                    emissive(cube('ember-glow-chevron', p['x'] + ox - math.sin(yaw) * (tail + gap), base + .042, p['z'] + oz - math.cos(yaw) * (tail + gap), r['width'] * .3, .03, .26, code, yaw + sign * .55))
        for a, b in zip(ordered, ordered[1:]):                                  # the gore between two planks
            lo, hi = a.get('offset', 0) + a['width'] / 2, b.get('offset', 0) - b['width'] / 2
            if hi - lo < 1.0 or hi - lo > 8.0:                                    # more than 8 m is a lane of its own, not a gore (Frostfire Run's summit, F05-T08)
                continue
            for k in range(6):
                shrink = 1.0 - k / 6.5
                along = -tail - .8 - k * 2.2
                mid = (lo + hi) / 2
                ox, oz = lateral(yaw, mid)
                cube('gore-hatch', p['x'] + ox + math.sin(yaw) * along, base + .034, p['z'] + oz + math.cos(yaw) * along, (hi - lo) * shrink, .02, .7, yellow if k % 2 == 0 else black, yaw)


def deck_gaps(track, cube, col):
    """The sunken concert pit of a deck gap (Sprint 6 I01-T07, Iron Chorus' Iron Leap: track_geometry.deck_gap): the drop must read from the chase camera on the
    plateau. The safe bridge ends in a flat yellow and black hazard band with a striped girder under it and a steel rail beside it (hazard cap, red glow strip on
    its bridge face); both ends of the deck across the pit carry a hazard band, and the end wall the jump flies at is striped. The pit floor is a dark plate four
    metres down with yellow lines along its walls and amber floor lights across it (a lowered stage pit), the walls are steel plate."""
    gaps = [g for g in track.get('deck_gaps', []) if g.get('built') != 'kit']              # the crevasse of Frostfire Run is a kit module (F05-T08)
    if not gaps:
        return
    parts = deck_gap_parts(dict(track, deck_gaps=gaps))
    plate, light = col('ramp_body', (.17, .19, .24)), col('plate_light', PLATE_LIGHT)
    yellow, black = col('kerb_a', YELLOW), col('kerb_b', BLACK)
    girder, floor, red = col('bridge_edge', GOLD), col('corridor_seam', STONE_DARK), col('ramp_risk', RED)
    amber = (1.0, .55, .12)
    pts = track['points']
    for x, y, z, w, h, d, yaw, pitch in parts['rail']:
        cube('gap-rail', x, y, z, w, h, d, plate, yaw)
        top = y + h / 2
        blocks = max(1, int(d // 1.0))
        for k in range(blocks):
            along = -d / 2 + (k + .5) * d / blocks
            cube('gap-rail-cap', x + math.sin(yaw) * along, top + .03, z + math.cos(yaw) * along, w + .08, .06, d / blocks + .01, yellow if k % 2 == 0 else black, yaw)
    for x, y, z, w, h, d, yaw, pitch in parts['under']:
        cube('pit-wall', x, y, z, w, h, d, plate, yaw)
    for g in gaps:
        side, inner = g['side'], g['inner']
        for n in range(g['from_node'], g['to_node']):
            p, q = pts[n - 1], pts[n % len(pts)]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            length = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
            top = p.get('y', 0)
            mx, mz = (p['x'] + q['x']) / 2, (p['z'] + q['z']) / 2
            # the bridge edge: hazard band on the deck, girder under it, a red glow strip along the rail's bridge face
            ox, oz = lateral(yaw, side * (inner - .3))
            blocks = max(1, int(length // 1.0))
            for k in range(blocks):
                along = -length / 2 + (k + .5) * length / blocks
                cube('deck-edge-hazard', mx + ox + math.sin(yaw) * along, top + .05, mz + oz + math.cos(yaw) * along, .6, .04, length / blocks + .02, yellow if k % 2 == 0 else black, yaw)
            gx, gz = lateral(yaw, side * (inner - .2))
            cube('deck-girder', mx + gx, top - .64 - .3, mz + gz, .4, .6, length, girder, yaw)
            rx, rz = lateral(yaw, side * (inner + .02))
            emissive(cube('ember-glow-rail', mx + rx, top + .7, mz + rz, .06, .14, length * .96, red, yaw))
            # the pit floor and its lines (the floor reaches the inner faces of the rail and of the wall under the barrier)
            outer = (p.get('width', track['width']) + q.get('width', track['width'])) / 4 + shoulder_at(track, p) - .25
            near = inner + .5
            fx, fz = lateral(yaw, side * (near + outer) / 2)
            cube('pit-floor', mx + fx, .02, mz + fz, outer - near, .04, length + .05, floor, yaw)
            for edge in (near + .4, outer - .4):
                lx, lz = lateral(yaw, side * edge)
                cube('pit-line', mx + lx, .05, mz + lz, .25, .03, length + .05, yellow, yaw)
            for k in range(2):                                   # amber floor lights across the pit, two rows per segment
                along = -length / 4 + k * length / 2
                emissive(cube('ember-glow-pit', mx + fx + math.sin(yaw) * along, .07, mz + fz + math.cos(yaw) * along, (outer - near) * .7, .03, .3, amber, yaw))
        for node, into in ((g['from_node'], 1), (g['to_node'], -1)):
            p = pts[node - 1]
            q = pts[node % len(pts)]
            yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
            top = p.get('y', 0)
            edge = p.get('width', track['width']) / 2 + shoulder_at(track, p) + .5
            # the hazard band along the deck end, across the pit
            span = edge - inner
            blocks = max(1, int(span // 1.0))
            for k in range(blocks):
                v = inner + (k + .5) * span / blocks
                ox, oz = lateral(yaw, side * v)
                back = -.35 * into
                cube('deck-end-hazard', p['x'] + ox + math.sin(yaw) * back, top + .05, p['z'] + oz + math.cos(yaw) * back, span / blocks + .02, .04, .6, yellow if k % 2 == 0 else black, yaw)
            # vertical stripes on the face of the end wall that looks into the pit (the landing side wall is the one the jump flies at)
            stripes = max(2, int(span // 1.2))
            for k in range(stripes):
                if k % 2:
                    continue
                v = inner + (k + .5) * span / stripes
                ox, oz = lateral(yaw, side * v)
                face = .52 * into
                cube('pit-end-stripe', p['x'] + ox + math.sin(yaw) * face, top / 2, p['z'] + oz + math.cos(yaw) * face, span / stripes, top - .1, .04, yellow, yaw)
    for x, y, z, w, h, d, yaw, pitch in parts['ends']:
        cube('pit-end', x, y, z, w, h, d, light, yaw)
