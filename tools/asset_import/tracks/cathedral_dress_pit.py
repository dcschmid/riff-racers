"""CATHEDRAL CIRCUIT pit lane dressing: the Sacristy Service Lane, placed from the lane data only.

Every module of the `cath-pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the
lane moves walls, garages, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the pit lane stands on the
LEFT of the start straight (negative lateral from the straight), the pocket between the racing barrier and the lane is the pit wall zone.

  pocket (lateral +4.9 ... +14.4)   lamp posts and the nave arcade behind the racing barrier
  pit wall   (+4.45)                stone wall modules (a: plain band, b: lantern post), six team stands, nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; gantries over its mouth and its tail; the timing line is painted on the floor
  apron      (-4 ... -9.2)          the crew (the carts and tyre stacks stand inside the bays: on the apron they would be solids in the lane)
  garages    (-9.2 ... -17.4)       twelve open service garages behind a counter wall (the collision line), signs with the bay numbers, an end cap; in every bay a tool cart,
                                    a stack of tyres and a timing board (`bay_props`)
"""
import math
from tracks.cathedral_pit import PIT
from pit_data import at_s, arclength, headings, barrier_distance
from pit_dress import right_xz, Lane, put, pylon_boxes, team_stands, mouth_sign, wall_modules

GARAGE_DEPTH = 8.2
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
BAY_VARIANTS = ('cath-garage',)
CREW = ('cath-pit-crew-a', 'cath-pit-crew-b')
# Inside every service bay (bay frame: x across, z toward the lane, the back wall and its benches behind z = -2.8): (module, x, z, turn, role). The cart and the tyres swap sides from bay to bay.
BAY_PROPS = (('cath-pit-cart', -2.5, .3, .35, 'cart'), ('cath-pit-tyres', 2.4, -.5, -.25, 'tyres'), ('cath-pit-display', 0.0, -2.55, 0.0, 'display'))
BAY_FLOOR = .1


def asset(name):
    return name


def wall_pieces(P, ctx, lane):
    """Pit wall along the authored polylines (road-side wall, outer wall); the bay row replaces the outer wall in the bay zone; nose pieces meet the racing barrier."""
    bays_lo, bays_hi = (next(m for m in lane.pit['markers'] if m['id'] == name)['s'] for name in ('pit_bay_01', f"pit_bay_{PIT['bays']:02d}"))
    bays_lo, bays_hi = bays_lo - PIT['pitch'] / 2 - 1.0, bays_hi + PIT['pitch'] / 2 + 1.0
    count = 0
    for run in lane.pit['walls']:
        pts = run['points']
        seg = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:])]
        total = sum(seg)
        nose = [barrier_distance(ctx, *pts[0]) < 1.0, barrier_distance(ctx, *pts[-1]) < 1.0]
        lo, hi = (4.0 if nose[0] else 0.0), total - (4.0 if nose[1] else 0.0)

        def point(s):
            for (a, b), ln in zip(zip(pts, pts[1:]), seg):
                if s <= ln or ln == seg[-1]:
                    u = max(0.0, min(1.0, s / ln))
                    return a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, math.atan2(b[0] - a[0], b[1] - a[1])
                s -= ln
        pieces = wall_modules(pts, point, lo, hi)
        stands = team_stands(P, lane, 'cath-pit-stand', [(x, z, d - math.pi / 2) for x, z, d in pieces], PIT['pitch'], PIT['bays']) if run['side'] > 0 else set()
        for i, (x, z, d) in enumerate(pieces):
            if run['side'] < 0 and bays_lo <= lane.nearest_s(x, z) <= bays_hi:
                continue
            if i in stands:                                                            # a team stand instead of a wall piece, its front to the lane (local +Z)
                put(P, 'pit_team_stand', 'cath-pit-stand', x, z, d - math.pi / 2, radius=3.5)
                continue
            if run['side'] > 0:
                name, yaw = ('cath-pit-wall-b' if i % 3 == 1 else 'cath-pit-wall-a'), d - math.pi / 2
            else:
                name, yaw = ('cath-pit-wall-a' if i % 4 == 2 else 'cath-pit-wall-c'), d + math.pi / 2
            count += bool(put(P, 'pit_wall', asset(name), x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                x, z, d = point(0.0 if at_start else total)
                ux, uz = (-math.sin(d), -math.cos(d)) if at_start else (math.sin(d), math.cos(d))
                cx, cz = x - ux * 2.0, z - uz * 2.0
                put(P, 'pit_nose', asset('cath-pit-wall-nose'), cx, cz, math.atan2(-uz, ux))
    return count


def garages(P, lane, bays):
    """Twelve service bays behind the counter wall, an end cap, a number sign over every bay and a truss over the lane at every second post."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', asset(BAY_VARIANTS[k % len(BAY_VARIANTS)]), x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', asset(f'cath-pit-bay-sign-{k + 1}'), sx, sz, face, y=4.98)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', asset('cath-pit-bay-end'), x, z, yaw + math.pi / 2, radius=3.0)         # the gable end toward the entry (local +X = outward)
    x, z, yaw = lane.at(bays[-1]['s'] + PIT['pitch'] / 2 - .01, -(FRONT + GARAGE_DEPTH / 2))        # 1 cm before the end: still on the straight, the merge arc begins there
    put(P, 'pit_bay_end_north', asset('cath-pit-bay-end'), x, z, yaw - math.pi / 2, radius=3.0)   # the same gable at the exit end, turned about so its face looks down the lane toward the exit
    return s0


def bay_props(P, lane, bays):
    """The inside of the twelve service bays: a tool cart with a work lamp, a stack of racing tyres and a timing board on the back wall. They stand behind the counter wall, where no kart
    can reach, so none of them has a collider; the open front of the bay shows them from the lane."""
    for k, bay in enumerate(bays):
        x, z, _ = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        c, s = math.cos(face), math.sin(face)
        flip = -1 if k % 2 else 1
        for name, lx, lz, turn, role in BAY_PROPS:
            side = 1 if role == 'display' else flip
            put(P, f'pit_bay_{role}_{k + 1}', asset(name), x + c * lx * side + s * lz, z - s * lx * side + c * lz, face + turn * side, y=BAY_FLOOR)


def pocket(P, lane, s0):
    """The pit wall zone between the racing barrier and the lane: lamp posts at every second bay."""
    def yaw_lane(s):
        return at_s(lane.pts, lane.h, lane.s, s)[2]
    for k in range(PIT['bays'] // 2):
        x, z, _ = lane.at(s0 + PIT['pitch'] * 2 * k, 11.2)
        put(P, f'pit_lamp_{k + 1}', asset('cath-pit-lamp'), x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)


def apron(P, lane, bays):
    """Service crew on the apron (a mechanic with a wheel, one with a wrench) at every bay."""
    for k, bay in enumerate(bays):
        yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        for j, name in enumerate(CREW):
            x, z, _ = lane.at(bay['s'] + (-1.9 if j == 0 else 1.9), -8.5)
            put(P, f'pit_crew_{k + 1}_{j}', asset(name), x, z, yaw)


def gantries(P, ctx, lane):
    """The PIT ENTRY gantry stands on `pit_speed_start` and the PIT EXIT gantry on `pit_speed_end` (their positions come from the lane data)."""
    mk = {m['id']: m for m in lane.pit['markers']}
    for name, marker in (('cath-pit-gantry-entry', 'pit_speed_start'), ('cath-pit-gantry-exit', 'pit_speed_end')):
        x, z, yaw = lane.at(mk[marker]['s'])
        put(P, name.replace('-', '_'), asset(name), x, z, yaw + math.pi, boxes=pylon_boxes((-5.7, 5.7)), radius=7.0)


def approach(P, ctx, lane):
    """The entry board in the pit wall pocket right behind the fork, facing the oncoming finale straight (the grandstands hide every spot beside the road);
    a PIT LANE board at the mouth and marker posts along the outside edge of the flare."""
    placed = None
    gantry = next(m['s'] for m in lane.pit['markers'] if m['id'] == 'pit_speed_start')
    for s in range(int(gantry) + 10, int(gantry) + 70, 4):                    # past the gantry's pylon, so the board is not half hidden behind it
        for lateral in (8.6, 9.6, 10.6):
            x, z, _ = lane.at(float(s), lateral)
            if barrier_distance(ctx, x, z) >= 4.2 and not placed:
                placed = (x, z)
    if placed:
        put(P, 'pit_sign_entry', asset('cath-pit-sign-entry'), placed[0], placed[1], lane.h[0] + math.pi, radius=4.0)
    mouth_sign(P, ctx, lane, asset('cath-pit-sign-entry'))
    for k in range(6):
        x, z, yaw = lane.at(16.0 + k * 6.0, -(lane.pit['points'][min(len(lane.pts) - 1, 4 + k * 2)]['left'] + 1.3))
        if barrier_distance(ctx, x, z) > 1.4:
            put(P, 'pit_marker', asset('cath-pit-post'), x, z, yaw)
    x, z, yaw = lane.at(44.0, -6.2)
    put(P, 'pit_sign_lane', asset('cath-pit-sign-lane'), x, z, yaw + math.pi)


def behind(P, lane, bays):
    """Behind the garage row: ruined arcade walls and pines, so the back of the service area is not an empty field."""
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 7.0))
        P.put('pit_yard_wall', ('cath-ruin-wall-a', 'cath-ruin-wall-b', 'cath-ruin-wall-c')[k % 3], x, z, yaw + math.pi / 2, 0.0, None, None, spans=False, claim=True)
        tx, tz, _ = lane.at(bay['s'] + 6.0, -(FRONT + GARAGE_DEPTH + 4.0))
        P.put('pit_yard_tree', 'cath-tree-a' if k % 2 else 'cath-tree-b', tx, tz, yaw, 0.0, None, None, spans=False, claim=True)


def surround(P, ctx, lane):
    """The outside of the south run and the loop: lamp posts, pines and ruin walls, so the service lane is not a road in an empty field."""
    mk = {m['id']: m for m in lane.pit['markers']}
    lo, hi = mk['pit_speed_start']['s'] + 6.0, mk['pit_bay_01']['s'] - 6.0
    k = 0
    s = lo
    while s < hi:
        x, z, yaw = lane.at(s, -(lane.pts[0]['left'] + 9.0))
        facing = yaw + math.pi / 2
        if k % 3 == 0:
            P.put('pit_ruin', 'cath-ruin-wall-b', x, z, facing, 0.0, None, None, spans=False, claim=True)
        elif k % 3 == 1:
            P.put('pit_south_tree', 'cath-tree-a', x, z, facing, 0.0, None, None, spans=False, claim=True)
        else:
            mx, mz, _ = lane.at(s, -(lane.pts[0]['left'] + 3.2))
            P.put('pit_south_lamp', 'cath-pit-lamp', mx, mz, facing, 0.0, None, None, spans=False, claim=True)
        k += 1
        s += 17.0


def dress_pit(P, ctx):
    pit = P.track.get('pitlane')
    if not pit:
        return
    P.pit = True
    try:
        lane = Lane(pit)
        wall_pieces(P, ctx, lane)
        s0 = garages(P, lane, pit['bays'])
        bay_props(P, lane, pit['bays'])
        pocket(P, lane, s0)
        apron(P, lane, pit['bays'])
        gantries(P, ctx, lane)
        approach(P, ctx, lane)
        surround(P, ctx, lane)
        behind(P, lane, pit['bays'])
    finally:
        P.pit = False


def pit_light_pools(P, ctx):
    """Utility light: warm work lights over the bays, red status light at the mouth, green at the tail, cool light over the platforms."""
    pit = P.track.get('pitlane')
    if not pit:
        return []
    lane = Lane(pit)
    out = []

    def pool(s, lateral, y, color, radius, intensity, priority):
        x, z, _ = lane.at(s, lateral)
        out.append(dict(position=[round(x, 2), y, round(z, 2)], color=color, radius=radius, intensity=intensity, priority=priority, music=dict(energy=.12, pulse=.05)))
    mk = {m['id']: m for m in pit['markers']}
    for bay in pit['bays']:
        pool(bay['s'], -4.6, 5.2, [1, .66, .34], 11, 2.0, 2.7)
    pool(mk['pit_speed_start']['s'] + 6, 0, 7.0, [1, .30, .26], 15, 2.2, 2.6)
    pool(mk['pit_speed_end']['s'] + 8, 0, 7.0, [.56, 1, .64], 13, 1.8, 2.4)
    for k in range(3):
        pool(pit['bays'][0]['s'] + PIT['pitch'] * (.5 + 2 * k), 8.4, 4.0, [.62, .74, 1], 8, 1.4, 2.0)
    return out
