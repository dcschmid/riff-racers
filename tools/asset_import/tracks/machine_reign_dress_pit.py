"""THUNDERFORGE pit lane dressing: the Foundry Service Lane, placed from the lane data only.

Every module of the `tf-pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the
lane moves walls, garages, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the pit lane stands on the
LEFT of the start straight (negative lateral from the straight), the pocket between the racing barrier and the lane is the pit wall zone.

  pocket (lateral +4.9 ... +30)     floodlight masts and the strategy lamps between the racing barrier and the pit wall
  pit wall   (+4.45)                steel crash walls (a: hazard band, b: catch fence and lamp arm), six team stands, nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; gantries over its mouth and its tail; the timing line is painted on the floor
  apron      (-4 ... -9.2)          service boxes, crew, carts and tyre stacks
  garages    (-9.2 ... -17.4)       twelve open service bays under steel roofs behind a counter wall (the collision line), signs with the bay numbers, an end cap
  plateau    (Sprint 6 T04-T13)     a flush steel floor in every bay, number shields square to the lane, a raised steel platform at both ends of the row (`service_deck`)
  behind     (-27 ...)              the cliff face of the mountain and a floodlit yard
"""
import math
from tracks.machine_reign_pit import PIT
from pit_data import at_s, arclength, headings, barrier_distance
from pit_dress import right_xz, Lane, put, pylon_boxes, team_stands, mouth_sign, wall_modules

GARAGE_DEPTH = 8.2
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
LANE_SIGN = (58.0, -7.0)                                       # the PIT LANE board: 21 m behind the entry gantry, whose pylon hid it from the chase camera at s 12 ... 30 while it stood at s 44
BAY_LIGHT = .9                                                # the work light over a bay; 2.0 washed the hall front, the number sign and the yellow box into one orange tone (Sprint 6 T04-T13)
BAY_VARIANTS = ('tf-garage',)
CREW = ('tf-pit-crew-a', 'tf-pit-crew-b')


def asset(name):
    return name


def wall_pieces(P, ctx, lane):
    """Pit wall along the authored polylines (road-side wall, outer wall); the bay row replaces the outer wall in the bay zone; nose pieces meet the racing barrier."""
    bays_lo, bays_hi = (next(m for m in lane.pit['markers'] if m['id'] == name)['s'] for name in ('pit_bay_01', 'pit_bay_12'))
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
        stands = team_stands(P, lane, 'tf-pit-stand', [(x, z, d - math.pi / 2) for x, z, d in pieces], PIT['pitch'], PIT['bays']) if run['side'] > 0 else set()
        for i, (x, z, d) in enumerate(pieces):
            if run['side'] < 0 and bays_lo <= lane.nearest_s(x, z) <= bays_hi:
                continue
            if i in stands:                                                            # a team stand instead of a wall piece, its front to the lane (local +Z)
                put(P, 'pit_team_stand', 'tf-pit-stand', x, z, d - math.pi / 2, radius=3.5)
                continue
            # The tf-pit-wall modules (like the nose) have their long axis along local Z; the pit kits of the other tracks have it along X. The rule `d -+ pi / 2` of those kits stood these
            # pieces across the wall line, a comb of 6 m fins that reached 3 m into the lane while the collision was one invisible wall behind them. Local +Z runs along the wall here.
            if run['side'] > 0:
                name, yaw = ('tf-pit-wall-b' if i % 3 == 1 else 'tf-pit-wall-a'), d
            else:
                name, yaw = ('tf-pit-wall-a' if i % 4 == 2 else 'tf-pit-wall-c'), d
            count += bool(put(P, 'pit_wall', asset(name), x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                # the nose lies ON the wall, 2 m from its end, along the wall there (the first segment of a run is the short piece that joins it to the barrier, perpendicular to the road,
                # and the wall bends on its way into the merge: taking the direction of either made the nose stand across the lane edge)
                cx, cz, d = point(2.0 if at_start else total - 2.0)
                ux, uz = (-math.sin(d), -math.cos(d)) if at_start else (math.sin(d), math.cos(d))
                put(P, 'pit_nose', asset('tf-pit-wall-nose'), cx, cz, math.atan2(ux, uz))
    return count


def garages(P, lane, bays):
    """Twelve service bays behind the counter wall, an end cap and a number sign over every bay."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', asset(BAY_VARIANTS[k % len(BAY_VARIANTS)]), x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', asset(f'tf-pit-bay-sign-{k + 1}'), sx, sz, face, y=4.7)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', asset('tf-pit-bay-end'), x, z, yaw + math.pi / 2, radius=3.0)
    return s0


BAY_FLOOR = .06
# what stands inside a service bay, in the bay's own frame (x along the lane, z toward the lane, the interior is 10.4 x 8.2 m): asset, x, z, turn, role. Every second bay mirrors the layout.
BAY_PROPS = (('tf-pit-cart', -2.6, -.4, .5, 'cart'), ('tf-pit-tyres', 2.5, -2.1, -.3, 'tyres'), ('tf-pit-display', -3.0, -2.45, 0.0, 'display'))


def bay_props(P, lane, bays):
    """The inside of the twelve service bays: a tool cart with a work lamp, a stack of racing tyres and a timing board in front of the back wall benches. They stand behind the counter wall, where no kart
    can reach, so none of them has a collider (the open front of the bay shows them from the lane). The same three modules in every bay, mirrored in every second one."""
    for k, bay in enumerate(bays):
        x, z, _ = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        c, s = math.cos(face), math.sin(face)
        flip = -1 if k % 2 else 1
        for name, lx, lz, turn, role in BAY_PROPS:
            put(P, f'pit_bay_{role}_{k + 1}', asset(name), x + c * lx * flip + s * lz, z - s * lx * flip + c * lz, face + turn * flip, y=BAY_FLOOR)


def pocket(P, lane, s0):
    """The pit wall zone between the racing barrier and the lane: a floodlight mast at every second bay."""
    def yaw_lane(s):
        return at_s(lane.pts, lane.h, lane.s, s)[2]
    for k in range(6):
        x, z, _ = lane.at(s0 + PIT['pitch'] * 2 * k + PIT['pitch'] / 2, 11.2)
        put(P, f'pit_lamp_{k + 1}', asset('tf-pit-lamp'), x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)


def apron(P, lane, bays):
    """Service crew on the apron (a mechanic with a wheel, one with a wrench) at every bay."""
    for k, bay in enumerate(bays):
        yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        for j, name in enumerate(CREW):
            x, z, _ = lane.at(bay['s'] + (-1.9 if j == 0 else 1.9), -8.5)
            # a life entry instead of a still landmark: the mechanic turns slowly toward the lane and back (speed and phase differ per person; the quality tier thins the crew like the other deco)
            # (the race collection holds 256 model components: only the first mechanic of each bay is a life entry, the second stays a still landmark)
            if j == 0:
                P.deco.append((name, x, 0.0, z, yaw, dict(type='sweep', axis='y', amplitude=round(.28 + .06 * (k % 3), 2), speed=round(.07 + .02 * (k % 4), 3), phase=round((k * .29) % 1, 2), rank=.6 + .04 * (k % 4))))
            else:
                put(P, f'pit_crew_{k + 1}_{j}', asset(name), x, z, yaw)


def gantries(P, ctx, lane):
    """The PIT ENTRY gantry stands on `pit_speed_start` and the PIT EXIT gantry on `pit_speed_end` (their positions come from the lane data)."""
    mk = {m['id']: m for m in lane.pit['markers']}
    for name, marker in (('tf-pit-gantry-entry', 'pit_speed_start'), ('tf-pit-gantry-exit', 'pit_speed_end')):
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
        put(P, 'pit_sign_entry', asset('tf-pit-sign-entry'), placed[0], placed[1], lane.h[0] + math.pi, radius=4.0)
    mouth_sign(P, ctx, lane, asset('tf-pit-sign-entry'))
    for k in range(6):
        x, z, yaw = lane.at(16.0 + k * 6.0, -(lane.pit['points'][min(len(lane.pts) - 1, 4 + k * 2)]['left'] + 1.3))
        if barrier_distance(ctx, x, z) > 1.4:
            put(P, 'pit_marker', asset('tf-pit-post'), x, z, yaw)
    x, z, yaw = lane.at(*LANE_SIGN)
    put(P, 'pit_sign_lane', asset('tf-pit-sign-lane'), x, z, yaw + math.pi)


def behind(P, lane, bays):
    """Behind the garage row: the cliff face of the mountain (the walls stand on the ground and rise well above the roofs) and a boulder at every fourth bay."""
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 12.0))
        P.put('pit_cliff', ('tf-rock-wall-a', 'tf-rock-wall-b', 'tf-rock-wall-c')[k % 3], x, z, yaw + math.pi / 2, 0.0, [1.0, .55, 1.0], None, spans=False, claim=True)
    for k, bay in enumerate(bays[1::4]):
        bx, bz, _ = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 5.0))
        P.put('pit_boulder', 'tf-rock-boulder-b', bx, bz, k * 1.7, 0.0, None, None, spans=False, claim=True)


def surround(P, ctx, lane):
    """The outside of the entry run: floodlight masts at the edge of the flare and cliff behind, so the service lane is not a road in an empty field."""
    mk = {m['id']: m for m in lane.pit['markers']}
    lo, hi = mk['pit_speed_start']['s'] + 6.0, mk['pit_bay_01']['s'] - 6.0
    k = 0
    s = lo
    while s < hi:
        x, z, yaw = lane.at(s, -(lane.pts[0]['left'] + 9.0))
        facing = yaw + math.pi / 2
        if k % 2 == 0:
            P.put('pit_south_lamp', 'tf-pit-lamp', x, z, facing, 0.0, None, None, spans=False, claim=True)
        k += 1
        s += 24.0


DECK_LATERAL = -6.6                                           # middle of the apron (4.0 ... 9.2 m beside the centre line)
BLADE_Y = 6.15                                                # origin of a number shield: its arm meets the roof edge of the hall at 7.2 m, its tip hangs 5.0 m over the lane level
PLATEAU = (9.0, 6.8)                                          # the raised platform: along the lane, across it


def service_deck(P, ctx):
    """The steel plateau of the service lane (Sprint 6 T04-T13): a flush steel floor in every bay, a number shield that faces the arriving driver, the missing end cap in the north and a
    raised steel platform at both ends of the row. Placed after everything else in `dress`, so no seeded filler rule moves. Pictures only: nothing here has a collider, nothing is read
    by the pit logic. The floor plates lie inside the painted boxes, 7.5 cm over the lane level (the paint ends at 6.5 cm, the guide lamps at 10 cm); paint, pose and zone of a bay stay as they are."""
    pit = P.track.get('pitlane')
    if not pit:
        return
    P.pit = True
    try:
        lane, bays = Lane(pit), pit['bays']
        for k, bay in enumerate(bays):
            yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2]
            x, z, _ = lane.at(bay['s'], DECK_LATERAL)
            put(P, f'pit_deck_{k + 1}', asset('tf-pit-deck'), x, z, yaw + math.pi / 2)
            x, z, _ = lane.at(bay['s'], -FRONT)
            put(P, f'pit_blade_{k + 1}', asset(f'tf-pit-blade-{k + 1}'), x, z, yaw + math.pi, y=BLADE_Y)
        half = PIT['pitch'] / 2
        first, last = bays[0]['s'] - half, bays[-1]['s'] + half
        x, z, yaw = lane.at(last, -(FRONT + GARAGE_DEPTH / 2))
        put(P, 'pit_bay_end_north', asset('tf-pit-bay-end'), x, z, yaw - math.pi / 2)
        for name, s in (('pit_plateau_south', first - 1.0 - PLATEAU[0] / 2), ('pit_plateau_north', last + 1.0 + PLATEAU[0] / 2)):
            x, z, yaw = lane.at(bays[0]['s'], 0.0)                  # the row is straight: both platforms stand on its axis, not on the lane that already bends away beside them
            d = s - bays[0]['s']
            lateral = -(FRONT + 1.0 + PLATEAU[1] / 2)
            rx, rz = right_xz(yaw)
            put(P, name, asset('tf-pit-plateau'), x + math.sin(yaw) * d + rx * lateral, z + math.cos(yaw) * d + rz * lateral, yaw + math.pi / 2)
    finally:
        P.pit = False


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
        from tracks import machine_reign_dress_life as background
        background.pit_life(P, lane, pit['bays'], FRONT, GARAGE_DEPTH)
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
        pool(bay['s'], -8.4, 4.6, [1, .66, .34], 12, BAY_LIGHT, 2.7)          # over the front of the bay: it lights the apron and the bay behind the counter wall (cart, tyres and board)
    pool(mk['pit_speed_start']['s'] + 6, 0, 7.0, [1, .30, .26], 15, 2.2, 2.6)
    pool(mk['pit_speed_end']['s'] + 8, 0, 7.0, [.56, 1, .64], 13, 1.8, 2.4)
    for k in range(3):
        pool(pit['bays'][0]['s'] + PIT['pitch'] * (.5 + 2 * k), 8.4, 4.0, [.62, .74, 1], 8, 1.4, 2.0)
    return out
