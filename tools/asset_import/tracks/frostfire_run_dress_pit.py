"""FROSTFIRE RUN pit lane dressing: the Gate Service Lane, placed from the lane data only.

Every module of the `ff-pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the
lane moves walls, garages, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the pit lane stands on the
LEFT of the start straight (negative lateral from the straight), the pocket between the racing barrier and the lane is the pit wall zone.

  pocket (lateral +4.9 ... +30)     floodlight masts and the strategy lamps between the racing barrier and the pit wall
  pit wall   (+4.45)                steel crash walls (a: hazard band, b: catch fence and lamp arm), six team stands, nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; gantries over its mouth and its tail; the timing line is painted on the floor
  apron      (-4 ... -9.2)          service boxes, crew, carts and tyre stacks
  garages    (-9.2 ... -17.4)       twelve open service bays under steel roofs behind a counter wall (the collision line), signs with the bay numbers, an end cap
  thermal    (Sprint 6 F05-T13)     a heated basalt floor that keeps the snow away, a canopy with heat lamps, number plates square to the lane, lit snow stakes along both curves,
                                    a heated dark bed under the orange lane edges (`thermal_service`)
  behind     (-27 ...)              the cliff face of the mountain and a floodlit yard
"""
import math
from tracks.frostfire_run_pit import PIT
from pit_data import at_s, arclength, headings, barrier_distance
from pit_dress import right_xz, Lane, put, pylon_boxes, team_stands, mouth_sign, wall_modules

GARAGE_DEPTH = 8.2
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
BAY_VARIANTS = ('ff-garage',)
LANE_SIGN = (40.0, -9.0)                                      # the PIT LANE board: beside the entry gantry, outside its pylon; at (44, -6.2) the pylon hid more than half of it from the chase camera all the way in
MOUTH = 20.0                                                  # both boards look at this point of the lane, where a driver has just turned in
BAY_LIGHT = .9                                                # the work light over a bay; 2.0 washed hall front, number and yellow box into one orange tone (Sprint 6 F05-T13)
GATE_LIGHT = .4                                               # the red light of the mouth and the green one of the tail: 2.2 and 1.8 drowned the orange lane edges, worst of all on snow (and .8 still did)
CREW = ('ff-pit-crew-a', 'ff-pit-crew-b')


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
        stands = team_stands(P, lane, 'ff-pit-stand', [(x, z, d - math.pi / 2) for x, z, d in pieces], PIT['pitch'], PIT['bays']) if run['side'] > 0 else set()
        for i, (x, z, d) in enumerate(pieces):
            if run['side'] < 0 and bays_lo <= lane.nearest_s(x, z) <= bays_hi:
                continue
            if i in stands:                                                            # a team stand instead of a wall piece, its front to the lane (local +Z)
                put(P, 'pit_team_stand', 'ff-pit-stand', x, z, d - math.pi / 2, radius=3.5)
                continue
            if run['side'] > 0:
                name, yaw = ('ff-pit-wall-b' if i % 3 == 1 else 'ff-pit-wall-a'), d - math.pi / 2
            else:
                name, yaw = ('ff-pit-wall-a' if i % 4 == 2 else 'ff-pit-wall-c'), d + math.pi / 2
            count += bool(put(P, 'pit_wall', asset(name), x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                x, z, d = point(0.0 if at_start else total)
                ux, uz = (-math.sin(d), -math.cos(d)) if at_start else (math.sin(d), math.cos(d))
                cx, cz = x - ux * 2.0, z - uz * 2.0
                put(P, 'pit_nose', asset('ff-pit-wall-nose'), cx, cz, math.atan2(-uz, ux))
    return count


def garages(P, lane, bays):
    """Twelve service bays behind the counter wall, an end cap and a number sign over every bay."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', asset(BAY_VARIANTS[k % len(BAY_VARIANTS)]), x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', asset(f'ff-pit-bay-sign-{k + 1}'), sx, sz, face, y=4.7)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', asset('ff-pit-bay-end'), x, z, yaw + math.pi / 2, radius=3.0)
    return s0


BAY_FLOOR = .06
BAY_PROPS = (('ff-pit-sledge', -2.6, -.4, .5, 'sledge'), ('ff-pit-warmer', 2.5, -2.1, -.3, 'warmer'), ('ff-pit-boiler', -3.0, -2.6, 0.0, 'boiler'))


def bay_props(P, lane, bays):
    """The inside of the twelve service bays, the workshop of a thermal building: a tool sledge with a work lamp, a rack that warms the tyres and the boiler of the hot spring. They stand behind the
    counter wall, where no kart can reach, so none of them has a collider; the open front of the bay shows them from the lane. The same three modules in every bay, mirrored in every second one."""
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
        put(P, f'pit_lamp_{k + 1}', asset('ff-pit-lamp'), x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)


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
    for name, marker in (('ff-pit-gantry-entry', 'pit_speed_start'), ('ff-pit-gantry-exit', 'pit_speed_end')):
        x, z, yaw = lane.at(mk[marker]['s'])
        put(P, name.replace('-', '_'), asset(name), x, z, yaw + math.pi, boxes=pylon_boxes((-5.7, 5.7)), radius=7.0)


def facing(lane, x, z):
    """Yaw of a board at (x, z) that looks at the mouth of the lane."""
    mx, mz, _ = lane.at(MOUTH)
    return math.atan2(mx - x, mz - z)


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
        put(P, 'pit_sign_entry', asset('ff-pit-sign-entry'), placed[0], placed[1], lane.h[0] + math.pi, radius=4.0)
    mouth_sign(P, ctx, lane, asset('ff-pit-sign-entry'))
    for k in range(6):
        x, z, yaw = lane.at(16.0 + k * 6.0, -(lane.pit['points'][min(len(lane.pts) - 1, 4 + k * 2)]['left'] + 1.3))
        if barrier_distance(ctx, x, z) > 1.4:
            put(P, 'pit_marker', asset('ff-pit-post'), x, z, yaw)
    x, z, _ = lane.at(*LANE_SIGN)
    put(P, 'pit_sign_lane', asset('ff-pit-sign-lane'), x, z, facing(lane, x, z))


def behind(P, lane, bays):
    """Behind the garage row: the cliff face of the mountain (the walls stand on the ground and rise well above the roofs) and a boulder at every fourth bay."""
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 12.0))
        P.put('pit_cliff', ('ff-rock-wall-a', 'ff-rock-wall-b', 'ff-rock-wall-c')[k % 3], x, z, yaw + math.pi / 2, 0.0, [1.0, .55, 1.0], None, spans=False, claim=True)
    for k, bay in enumerate(bays[1::4]):
        bx, bz, _ = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 5.0))
        P.put('pit_boulder', 'ff-boulder-a', bx, bz, k * 1.7, 0.0, None, None, spans=False, claim=True)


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
            P.put('pit_south_lamp', 'ff-pit-lamp', x, z, facing, 0.0, None, None, spans=False, claim=True)
        k += 1
        s += 24.0


FLOOR_LATERAL = -6.6                                          # middle of the apron (4.0 ... 9.2 m beside the centre line)
PLATE = (-8.05, 5.98)                                         # lateral and height of a number plate: under the canopy, its lane-side edge 7.2 m beside the centre line, its tip 5.0 m over the lane
ENTRY_SIGN = (46.0, 14.0)                                     # the PIT board in the pocket: free of the gantry's pylon for a driver in the lane's mouth
STAKE_STEP, STAKE_OUT = 6.0, 1.05                             # metres between two snow stakes along a pit wall, and from its line outward


EDGE_LINE = .45                                               # the middle of the painted orange edge, measured inward from the edge of the lane (circuit_features.pit_lane)


def stakes(P, ctx, lane):
    """Snow stakes with a lamp behind the pit walls of both curves: the row of lights shows a driver where the lane bends when the ground is white from wall to wall. None beside the bays."""
    mk = {m['id']: m['s'] for m in lane.pit['markers']}
    zones = ((mk['pit_speed_start'] + 5.0, mk['pit_bay_01'] - PIT['pitch'] / 2 - 3.0), (mk['pit_bay_12'] + PIT['pitch'] / 2 + 3.0, mk['pit_exit'] - 22.0))
    for run in lane.pit['walls']:
        pts, s, due = run['points'], 0.0, STAKE_STEP / 2
        for a, b in zip(pts, pts[1:]):
            length = math.hypot(b[0] - a[0], b[1] - a[1])
            while length and due <= s + length:
                u, h = (due - s) / length, math.atan2(b[0] - a[0], b[1] - a[1])
                rx, rz = right_xz(h)
                x, z = a[0] + (b[0] - a[0]) * u + rx * run['side'] * STAKE_OUT, a[1] + (b[1] - a[1]) * u + rz * run['side'] * STAKE_OUT
                at = lane.nearest_s(x, z)
                clear = all(math.hypot(x - item['position']['x'], z - item['position']['z']) > 2.0 for item in P.items if item['id'].startswith(('pit_sign', 'pit_lamp', 'pit_south', 'ff_pit_gantry', 'banner', 'flag')))
                if any(lo <= at <= hi for lo, hi in zones) and barrier_distance(ctx, x, z) > 1.4 and clear:
                    put(P, 'pit_stake', asset('ff-pit-stake'), x, z, h)
                due += STAKE_STEP
            s += length


def road_depth(track, x, z):
    """Metres from the edge of the main road inward; negative beside the road."""
    pts, best = track['points'], -1e9
    for a, b in zip(pts, pts[1:] + pts[:1]):
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        size = dx * dx + dz * dz
        u = min(1.0, max(0.0, ((x - a['x']) * dx + (z - a['z']) * dz) / size)) if size else 0.0
        wide, wide2 = a.get('width', track['width']), b.get('width', track['width'])
        best = max(best, (wide + (wide2 - wide) * u) / 2 - math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
    return best


def edge_beds(P, lane):
    """The heated bed of the orange lane edges: dark basalt from under the line to .85 m into the lane, so the line keeps a dark neighbour when the lane turns white (orange and snow are equally bright).
    Along both edges wherever the lane has its plain width; one piece follows every painted piece of the edge, short ones (the lane's points stand closer at the ends of the bay row) share one.
    The pieces run from corner to corner and carry the colour of the line 8 mm under its paint: that closes the notches between the straight painted pieces on the outside of a curve.
    At the merge the beds stop at the edge of the main road: the painted line runs on over it, flat, but a dark strip with a light pipe has no business on the racing surface."""
    end = next(m['s'] for m in lane.pit['markers'] if m['id'] == 'pit_exit') - 22.0
    begin = next(m['s'] for m in lane.pit['markers'] if m['id'] == 'pit_speed_start')
    pts, half = lane.pit['points'], PIT['lane'] / 2
    for key, sign in (('right', 1), ('left', -1)):
        start = None
        for i, pt in enumerate(pts):
            plain = abs(pt[key] - half) < 1e-6 and begin <= lane.s[i] <= end
            here = None
            if plain:
                rx, rz = right_xz(lane.h[i])
                here = (pt['x'] + rx * sign * (half - EDGE_LINE), pt['z'] + rz * sign * (half - EDGE_LINE))
                if max(road_depth(P.track, *here), road_depth(P.track, here[0] - rx * sign * .85, here[1] - rz * sign * .85)) > 0:
                    here = None
            if start and here and math.hypot(here[0] - start[0], here[1] - start[1]) >= 2.2:
                dx, dz = here[0] - start[0], here[1] - start[1]
                P.put('pit_edge_bed', asset('ff-pit-edge-bed'), (here[0] + start[0]) / 2, (here[1] + start[1]) / 2, math.atan2(dx, dz) - sign * math.pi / 2, 0.0,
                      [round((math.hypot(dx, dz) + .04) / 5.0, 4), 1.0, 1.0], None, spans=True, claim=False)
                start = here
            elif not (start and here):
                start = here


def thermal_service(P, ctx):
    """The thermal service of the lane (Sprint 6 F05-T13), placed after everything else in `dress`, so no seeded filler rule moves. Pictures only: nothing here has a collider or a runtime model, nothing is
    read by the pit logic. The floor is heated: its surface code is satin, and snow lies on matt surfaces only (lowpoly.fp), so the yellow boxes stay on dark ground in heavy snow."""
    pit = P.track.get('pitlane')
    if not pit:
        return
    P.pit = True
    try:
        lane, bays = Lane(pit), pit['bays']
        for k, bay in enumerate(bays):
            yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2]
            x, z, _ = lane.at(bay['s'], FLOOR_LATERAL)
            put(P, f'pit_floor_{k + 1}', asset('ff-pit-floor'), x, z, yaw + math.pi / 2)
            x, z, _ = lane.at(bay['s'], -FRONT)
            put(P, f'pit_canopy_{k + 1}', asset('ff-pit-canopy'), x, z, yaw + math.pi / 2)
            x, z, _ = lane.at(bay['s'], PLATE[0])
            put(P, f'pit_plate_{k + 1}', asset(f'ff-pit-hex-{k + 1}'), x, z, yaw + math.pi, y=PLATE[1])
        x, z, yaw = lane.at(bays[-1]['s'] + PIT['pitch'] / 2, -(FRONT + GARAGE_DEPTH / 2))
        put(P, 'pit_bay_end_north', asset('ff-pit-bay-end'), x, z, yaw - math.pi / 2)
        board = next(item for item in P.items if item['id'] == 'pit_sign_entry_1')                            # moved here and not in `approach`: the ground it reserved there stays reserved
        x, z, _ = lane.at(*ENTRY_SIGN)
        board['position'].update(x=round(x, 3), z=round(z, 3))
        board['yaw'] = round(facing(lane, x, z), 5)
        stakes(P, ctx, lane)
        edge_beds(P, lane)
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
        pocket(P, lane, s0)
        apron(P, lane, pit['bays'])
        bay_props(P, lane, pit['bays'])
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
        pool(bay['s'], -7.6, 5.6, [1, .66, .34], 12, BAY_LIGHT, 2.7)          # under the heat lamps: it lights the apron, the crew and the bay behind the counter wall
    pool(mk['pit_speed_start']['s'] + 6, 0, 7.0, [1, .30, .26], 15, GATE_LIGHT, 2.6)
    pool(mk['pit_speed_end']['s'] + 8, 0, 7.0, [.56, 1, .64], 13, GATE_LIGHT, 2.4)
    for k in range(3):
        pool(pit['bays'][0]['s'] + PIT['pitch'] * (.5 + 2 * k), 8.4, 4.0, [.62, .74, 1], 8, 1.4, 2.0)
    return out
