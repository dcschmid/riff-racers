"""IRON CHORUS pit lane dressing: the Festival Service Lane, placed from the lane data only (see iron_chorus_pit.py).

Every module of the `iron-pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the lane moves
walls, bays, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the lane stands on the LEFT of the start straight (negative
lateral from the straight, the west side), the pocket between the racing barrier and the lane is the pit wall zone. The main grandstand stays on the east side of the straight.

  pocket (lateral +4.9 ... +14.4)   crew platforms with a strategy desk, light masts, overhead truss pylons
  pit wall   (+4.45)                flight-case wall modules (a: plain, b: catch fence and work lamp), nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; the PIT ENTRY gantry at the mouth, the PIT EXIT gantry before the merge; the timing line is painted on the floor
  apron      (-4 ... -9.2)          service boxes, crew, tool carts, flight cases, service screens and a kart on a stand
  bays       (-9.2 ... -16.2)       ten open service bays behind a flight-case counter (the collision line), a numbered sign over every bay, an end cap
  yard       (beyond the bays)      speaker towers, banners and light masts, a second tier of grandstands further back
"""
import math
from tracks.iron_chorus_pit import PIT
from pit_data import at_s, barrier_distance
from pit_dress import Lane, put, pylon_boxes

GARAGE_DEPTH = 7.0
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
BAY_VARIANTS = ('iron-pit-bay-a', 'iron-pit-bay-b', 'iron-pit-bay-c')
CREW = ('pit-crew-a', 'pit-crew-b')                           # the shared static mechanics (rounded limbs, headset, visor helmet)
APRON_PROPS = ('iron-pit-tool-cart', 'flight-case-stack-a', 'iron-pit-service-rack', 'iron-pit-tool-cart', 'flight-case-stack-b')
TOWERS = ('speaker-tower-giant-b', 'speaker-tower-giant-c', 'speaker-tower-giant-a')
BANNERS = ('metal-banner-c', 'metal-banner-d')
TRUSS_SPAN = 15.25                                            # iron-pit-truss-light: from the bay post to the pit wall pocket pylon
PLATFORMS = (1, 3, 5, 9)                                      # in bay pitches from the start of the bay row (the finish gantry's pylon stands at about 6.5 pitches)


def bay_marker(lane, number):
    return next(m for m in lane.pit['markers'] if m['id'] == f'pit_bay_{number:02d}')


def wall_pieces(P, ctx, lane):
    """Pit wall along the authored polylines (road-side wall, outer wall); the bay row replaces the outer wall in the bay zone; nose pieces meet the racing barrier."""
    bays_lo, bays_hi = bay_marker(lane, 1)['s'], bay_marker(lane, PIT['bays'])['s']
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
        n = max(1, round((hi - lo) / 6.0))
        for i in range(n):
            s = lo + (i + .5) * (hi - lo) / n
            x, z, d = point(s)
            if run['side'] < 0 and bays_lo <= lane.nearest_s(x, z) <= bays_hi:
                continue
            if run['side'] > 0:
                name, yaw = ('iron-pit-wall-b' if i % 3 == 1 else 'iron-pit-wall-a'), d - math.pi / 2
            else:
                name, yaw = ('iron-pit-wall-a' if i % 4 == 2 else 'iron-pit-wall-c'), d + math.pi / 2
            count += bool(put(P, 'pit_wall', name, x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                x, z, d = point(0.0 if at_start else total)
                ux, uz = (-math.sin(d), -math.cos(d)) if at_start else (math.sin(d), math.cos(d))
                cx, cz = x - ux * 2.0, z - uz * 2.0
                put(P, 'pit_nose', 'iron-pit-wall-nose', cx, cz, math.atan2(-uz, ux))
    return count


def garages(P, lane, bays):
    """Ten service bays behind the counter wall, an end cap, a number sign over every bay and a truss over the lane at every second post."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', BAY_VARIANTS[k % 3], x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', f'iron-pit-bay-sign-{k + 1}', sx, sz, face, y=4.98)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', 'iron-pit-bay-end', x, z, yaw + math.pi / 2, radius=3.0)
    x, z, yaw = lane.at(s0 + PIT['pitch'] * PIT['bays'], -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', 'iron-pit-bay-end', x, z, yaw + math.pi / 2, radius=3.0)
    for k in range(2, PIT['bays'] + 1, 2):                                                       # trusses stand on the forward post of bay k
        x, z, yaw = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45))
        put(P, 'pit_truss', 'iron-pit-truss-light', x, z, yaw, y=5.3)
        fx, fz, _ = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45) + TRUSS_SPAN)
        P.occupied.append((fx, fz, 1.0))
    return s0


def pocket(P, lane, s0):
    """The pit wall zone between the racing barrier and the lane: crew platforms, light masts, a service rack and flight cases."""
    def yaw_lane(s):
        return at_s(lane.pts, lane.h, lane.s, s)[2]
    for k, pitches in enumerate(PLATFORMS):
        s = s0 + PIT['pitch'] * pitches
        x, z, _ = lane.at(s, 8.4)
        face = yaw_lane(s) - math.pi / 2
        put(P, f'pit_platform_{k + 1}', 'iron-pit-crew-platform', x, z, face, radius=4.4)
        cx, cz, _ = lane.at(s + 1.0, 8.4 - .3)
        put(P, 'pit_chief', 'pit-crew-c', cx, cz, face, y=.57)
    for k in range(4):
        x, z, _ = lane.at(s0 + PIT['pitch'] * 2 * k, 11.2)
        put(P, f'pit_mast_{k + 1}', 'iron-pit-light-mast', x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)
    for k, name in enumerate(('iron-pit-service-rack', 'flight-case-stack-a', 'iron-pit-service-rack')):
        x, z, _ = lane.at(s0 + PIT['pitch'] * (2 + 2 * k) - 3.4, 12.6)
        put(P, 'pit_pocket_prop', name, x, z, yaw_lane(s0) + math.pi / 2, radius=1.6)


def apron(P, lane, bays):
    """Service crew on the apron, tool carts, flight cases and screens between the bays, a kart on a stand in some bays, yard props behind the row."""
    for k, bay in enumerate(bays):
        yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        for j, name in enumerate(CREW):
            if j == 1 and k % 2:                                                                # every second bay has one mechanic only
                continue
            x, z, _ = lane.at(bay['s'] + (-1.9 if j == 0 else 1.9), -8.5)
            put(P, f'pit_crew_{k + 1}_{j}', CREW[(j + k) % 2], x, z, yaw)
        x, z, _ = lane.at(bay['s'] + 4.0, -8.55)
        put(P, 'pit_apron_prop', APRON_PROPS[k % len(APRON_PROPS)], x, z, yaw + (0.6 if k % 2 else -0.6))
        if k % 4 == 1:
            x, z, _ = lane.at(bay['s'] - 3.9, -8.7)
            put(P, f'pit_screen_{k + 1}', 'iron-pit-screen', x, z, yaw)
        if k % 3 == 1:                                                                           # a kart on a service stand inside the bay (bay variant b)
            x, z, _ = lane.at(bay['s'] - .8, -(FRONT + 2.1))
            put(P, f'pit_kart_stand_{k + 1}', 'iron-pit-kart-stand', x, z, yaw + math.pi / 2)
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 2.2))
        put(P, f'pit_yard_{k + 1}', ('iron-pit-tire-rack', 'iron-pit-service-rack', 'flight-case-stack-b')[k % 3], x, z, yaw + math.pi / 2, radius=1.8)
        x, z, yaw = lane.at(bay['s'] + 5.0, -(FRONT + GARAGE_DEPTH + 3.0))
        put(P, f'pit_yard_mast_{k + 1}', 'iron-pit-light-mast', x, z, yaw + math.pi / 2, radius=2.0)


def gantries(P, ctx, lane):
    """The PIT ENTRY gantry stands on `pit_speed_start` and the PIT EXIT gantry on `pit_speed_end` (their positions come from the lane data)."""
    mk = {m['id']: m for m in lane.pit['markers']}
    for name, marker in (('iron-pit-gantry-entry', 'pit_speed_start'), ('iron-pit-gantry-exit', 'pit_speed_end')):
        x, z, yaw = lane.at(mk[marker]['s'])
        put(P, name.replace('-', '_'), name, x, z, yaw + math.pi, boxes=pylon_boxes((-5.7, 5.7)), radius=7.0)


def approach(P, ctx, lane):
    """The entry board in the pocket right behind the fork, facing the oncoming finale; a PIT LANE board at the mouth, marker posts along the flare and a MERGE board before the tail."""
    placed = None
    gantry = next(m['s'] for m in lane.pit['markers'] if m['id'] == 'pit_speed_start')
    for s in range(int(gantry) + 10, int(gantry) + 70, 4):                    # past the gantry's pylon, so the board is not half hidden behind it
        for lateral in (8.6, 9.6, 10.6):
            x, z, _ = lane.at(float(s), lateral)
            if barrier_distance(ctx, x, z) >= 4.2 and not placed:
                placed = (x, z)
    if placed:
        put(P, 'pit_sign_entry', 'iron-pit-sign-entry', placed[0], placed[1], lane.h[0] + math.pi, radius=4.0)
    for k in range(6):
        x, z, yaw = lane.at(16.0 + k * 6.0, -(lane.pit['points'][min(len(lane.pts) - 1, 4 + k * 2)]['left'] + 1.3))
        if barrier_distance(ctx, x, z) > 1.4:
            put(P, 'pit_marker', 'iron-pit-marker-post', x, z, yaw)
    x, z, yaw = lane.at(44.0, -6.2)
    put(P, 'pit_sign_lane', 'iron-pit-sign-lane', x, z, yaw + math.pi)
    merge = next(m for m in lane.pit['markers'] if m['id'] == 'pit_merge')
    x, z, yaw = lane.at(merge['s'] + 6.0, -5.2)
    put(P, 'pit_sign_merge', 'iron-pit-sign-merge', x, z, yaw + math.pi)
    for k in range(5):                                                         # delineators along the merge, on the outer edge
        x, z, yaw = lane.at(merge['s'] + 8.0 + k * 8.0, -(PIT['lane'] / 2 + 1.2))
        put(P, 'pit_merge_marker', 'iron-pit-marker-post', x, z, yaw)


def behind(P, lane, bays):
    """Behind the bay row: speaker towers and banners, so the back of the service area is a festival yard and not an empty field."""
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 9.0))
        P.put('pit_yard_tower', TOWERS[k % 3], x, z, yaw + math.pi / 2, 0.0, None, None, spans=False, claim=True)
        bx, bz, _ = lane.at(bay['s'] + 5.0, -(FRONT + GARAGE_DEPTH + 5.5))
        P.put('pit_yard_banner', BANNERS[k % 2], bx, bz, yaw + math.pi / 2, 0.0, None, None, spans=True, claim=False)


def surround(P, ctx, lane):
    """The outside of the diversion and the loop: speaker towers, banners and light masts along the outer edge, so the lane is not a road in an empty field."""
    mk = {m['id']: m for m in lane.pit['markers']}
    lo, hi = mk['pit_speed_start']['s'] + 6.0, bay_marker(lane, 1)['s'] - 6.0
    k = 0
    s = lo
    while s < hi:
        x, z, yaw = lane.at(s, -(lane.pts[0]['left'] + 9.0))
        facing = yaw + math.pi / 2
        if k % 3 == 0:
            P.put('pit_tower', TOWERS[(k // 3) % 3], x, z, facing, 0.0, None, None, spans=False, claim=True)
        elif k % 3 == 1:
            bx, bz, _ = lane.at(s, -(lane.pts[0]['left'] + 1.9))
            P.put('pit_banner', BANNERS[(k // 3) % 2], bx, bz, facing, 0.0, None, None, spans=True, claim=False)
        else:
            mx, mz, _ = lane.at(s, -(lane.pts[0]['left'] + 3.2))
            P.put('pit_south_mast', 'iron-pit-light-mast', mx, mz, facing, 0.0, None, None, spans=False, claim=True)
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
    for bay in pit['bays'][::2]:
        pool(bay['s'] + PIT['pitch'] / 2, -4.6, 5.2, [1, .80, .52], 14, 2.0, 2.7)
    pool(mk['pit_speed_start']['s'] + 6, 0, 7.0, [1, .30, .26], 15, 2.2, 2.6)
    pool(mk['pit_speed_end']['s'] + 8, 0, 7.0, [.56, 1, .64], 13, 1.8, 2.4)
    for k in range(3):
        pool(pit['bays'][0]['s'] + PIT['pitch'] * (.5 + 3 * k), 8.4, 4.0, [.82, .90, 1], 8, 1.4, 2.0)
    return out
