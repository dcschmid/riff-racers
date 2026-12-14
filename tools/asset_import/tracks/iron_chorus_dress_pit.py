"""IRON CHORUS pit lane dressing: the Festival Service Lane, placed from the lane data only (see iron_chorus_pit.py).

Every module of the `iron-pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the lane moves
walls, bays, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the lane stands on the LEFT of the start straight (negative
lateral from the straight, the west side), the pocket between the racing barrier and the lane is the pit wall zone. The main grandstand stays on the east side of the straight.

  pocket (lateral +4.9 ... +14.4)   light masts, overhead truss pylons
  pit wall   (+4.45)                flight-case wall modules (a: plain, b: catch fence and work lamp), six team stands, nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; the PIT ENTRY gantry at the mouth, the PIT EXIT gantry before the merge; the timing line is painted on the floor
  apron      (-4 ... -9.2)          service boxes, crew, tool carts, flight cases, service screens and a kart on a stand
  bays       (-9.2 ... -17.4)       twelve open service garages behind a counter (the collision line), a numbered sign over every bay, an end cap
  stands     (beyond the bays)      I01-T13: seven grandstand-iron on raised steel decks right behind the garages (the bays stand under/along a steel grandstand), a giant speaker tower at each end
"""
import math
from tracks.iron_chorus_pit import PIT
from pit_data import at_s, barrier_distance
from pit_dress import Lane, put, pylon_boxes, team_stands, mouth_sign
from ghost_colliders import vertices

GARAGE_DEPTH = 8.2
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
BAY_VARIANTS = ('iron-garage',)
CREW = ('pit-crew-a', 'pit-crew-b')                           # the shared static mechanics (rounded limbs, headset, visor helmet)
APRON_PROPS = ('iron-pit-tool-cart', 'flight-case-stack-a', 'iron-pit-tire-rack', 'iron-pit-tool-cart', 'flight-case-stack-a')
TURNING_CREW = (1, 4, 6, 8)                                   # bays whose first mechanic turns (life entries)
CREW_LATERAL = -(FRONT - .35)                                 # the crew stands against the counter wall: the kart sphere is held 0.85 m off the wall, so nobody can be driven through
TOWERS = ('speaker-tower-giant-b', 'speaker-tower-giant-c', 'speaker-tower-giant-a')
BANNERS = ('metal-banner-c', 'metal-banner-d')
TRUSS_SPAN = 15.25                                            # iron-pit-truss-light: from the bay post to the pit wall pocket pylon
STAND, DECK = 'grandstand-iron', 'iron-pit-stand-deck'        # I01-T13: the stand on its deck (same origin and front; the deck's plate is DECK_HEIGHT high)
DECK_HEIGHT = 5.0                                             # the lowest terrace (3.3 m in the stand) clears the garage roofs (7.5-8.3 m at the back), so the front rows look over them at the lane
STAND_FRONT = 2.78                                            # metres from the stand's origin to its front face (local +Z, toward the lane)
STAND_GAP = .4                                                # between the back of a garage and the deck's front
STAND_PITCH = 16.8 + .4                                       # seven stands side by side cover the twelve bays (120 m)
STAND_COUNT = 7
END_TOWER = 'speaker-tower-giant-c'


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
        pieces = [point(lo + (i + .5) * (hi - lo) / n) for i in range(n)]
        stands = team_stands(P, lane, 'iron-pit-stand', [(x, z, d - math.pi / 2) for x, z, d in pieces], PIT['pitch'], PIT['bays']) if run['side'] > 0 else set()
        for i, (x, z, d) in enumerate(pieces):
            if run['side'] < 0 and bays_lo <= lane.nearest_s(x, z) <= bays_hi:
                continue
            if i in stands:                                                            # a team stand instead of a wall piece, its front to the lane (local +Z)
                put(P, 'pit_team_stand', 'iron-pit-stand', x, z, d - math.pi / 2, radius=3.5)
                continue
            if run['side'] > 0:
                name, yaw = ('iron-pit-wall-b' if i % 3 == 1 else 'iron-pit-wall-a'), d - math.pi / 2
            else:
                name, yaw = ('iron-pit-wall-a' if i % 4 == 2 else 'iron-pit-wall-c'), d + math.pi / 2
            count += bool(put(P, 'pit_wall', name, x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                # The nose lies on the wall, along its direction over the last 6 m (the wall ends in a 2 m connector to the barrier at the merge: the heading of the last segment alone stood the
                # 4.5 m block across the lane edge, 2.6 m into the lane, with no collider behind it).
                x, z, _ = point(0.0 if at_start else total)
                xi, zi, _ = point(min(total, 6.0) if at_start else max(0.0, total - 6.0))
                run = math.hypot(x - xi, z - zi) or 1.0
                ux, uz = (x - xi) / run, (z - zi) / run
                cx, cz = x - ux * 2.0, z - uz * 2.0
                put(P, 'pit_nose', 'iron-pit-wall-nose', cx, cz, math.atan2(-uz, ux))
    return count


def garages(P, lane, bays):
    """Twelve service bays behind the counter wall, an end cap, a number sign over every bay and a truss over the lane at every second post."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', BAY_VARIANTS[k % len(BAY_VARIANTS)], x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', f'iron-pit-bay-sign-{k + 1}', sx, sz, face, y=4.98)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', 'iron-pit-bay-end', x, z, yaw + math.pi / 2, radius=3.0)
    x, z, yaw = lane.at(s0 + PIT['pitch'] * PIT['bays'], -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', 'iron-pit-bay-end', x, z, yaw + math.pi / 2, radius=3.0)
    for k in range(2, PIT['bays'] + 1, 2):                                                       # trusses stand on the forward post of bay k
        fx, fz, _ = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45) + TRUSS_SPAN)
        if any(i['id'].startswith('pit_team_stand') and math.hypot(i['position']['x'] - fx, i['position']['z'] - fz) < 4.0 for i in P.items):
            continue                                                  # the stand that moved away from the finish gantry takes this post's pocket
        x, z, yaw = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45))
        put(P, 'pit_truss', 'iron-pit-truss-light', x, z, yaw, y=5.3)
        P.occupied.append((fx, fz, 1.0))
    return s0


def pocket(P, lane, s0):
    """The pit wall zone between the racing barrier and the lane: light masts, a service rack and flight cases (the team stands are part of the wall, see `wall_pieces`)."""
    def yaw_lane(s):
        return at_s(lane.pts, lane.h, lane.s, s)[2]
    for k in range(PIT['bays'] // 2):
        x, z, _ = lane.at(s0 + PIT['pitch'] * 2 * k, 11.2)
        put(P, f'pit_mast_{k + 1}', 'iron-pit-light-mast', x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)
    for k, name in enumerate(('iron-pit-service-rack', 'flight-case-stack-a', 'iron-pit-service-rack')):
        x, z, _ = lane.at(s0 + PIT['pitch'] * (2 + 2 * k) - 3.4, 12.6)
        put(P, 'pit_pocket_prop', name, x, z, yaw_lane(s0) + math.pi / 2, radius=1.6)


def footprint(name, top=3.3):
    """(centre x, centre z, width, depth, height) in the module's own frame of the slab a kart can hit (between 0.25 m and `top`), measured from the GLB: one simple box per prop."""
    v = vertices(f'assets/processed/metal/{name}.glb')
    m = (v[:, 1] >= .25) & (v[:, 1] <= top)
    x0, x1, z0, z1 = v[m, 0].min(), v[m, 0].max(), v[m, 2].min(), v[m, 2].max()
    return (x0 + x1) / 2, (z0 + z1) / 2, x1 - x0, z1 - z0, min(float(v[:, 1].max()), top), z0


def apron_prop(P, lane, base, name, s, yaw):
    """An apron prop (tool cart, tyre rack, case stack) standing flush against the counter wall with its own box: solid-looking equipment on the apron is solid, and it does not lean
    into the stop zone (the old placement turned it by 35 degrees and left it half on the apron without a collider)."""
    cx, cz, w, d, h, back = footprint(name)
    box = dict(id='body', position=dict(x=round(cx, 3), y=round(h / 2, 3), z=round(cz, 3)), size=[round(w + .1, 3), round(h, 3), round(d + .1, 3)])
    # (P09) A kart that docks drives the axis of its bay (the last 12 m, bay_path.dock_aim) and is a 0.85 m sphere. The case stacks (2.4 m deep) beside bays 2, 5, 7 and 10 stood with their front
    # face 0.73 m from the axis of the next bay: a docking kart scraped them. A prop that comes nearer than AXIS_KEEP is moved back into the counter wall (its rear face sinks into the wall,
    # which hides it; the box moves with it) until it is clear.
    sink = 0.0
    while True:
        x, z, _ = lane.at(s, -(FRONT - .12 + back + sink))      # `back` is negative: the origin sits that far in front of the rear face
        if axis_gap(lane, axis_bays, x, z, yaw, box) >= AXIS_KEEP or sink > .8:
            break
        sink += .02
    return put(P, base, name, x, z, yaw, boxes=[box])


AXIS_KEEP = 1.0                                              # a prop's edge keeps this far from every bay's dock axis (ghost_colliders.LANE_KEEP)
AXIS_BEFORE, AXIS_AFTER = 12.0, 2.0                          # the dock axis: 12 m before the stop point (bay_path.DOCK_END) to 2 m after it
axis_bays = []                                               # the bay markers of the lane being dressed (set by `apron`)


def axis_gap(lane, bays, x, z, yaw, box):
    """Smallest distance between a prop's box (placed at x, z, yaw) and the dock axes of `bays`."""
    c, sn = math.cos(yaw), math.sin(yaw)
    bx, bz = x + c * box['position']['x'] + sn * box['position']['z'], z - sn * box['position']['x'] + c * box['position']['z']
    w, d = box['size'][0], box['size'][2]
    best = math.inf
    for bay in bays:
        a = -AXIS_BEFORE
        while a <= AXIS_AFTER:
            px, pz, _ = lane.at(bay['s'] + a, -PIT['stop'])
            lx, lz = (px - bx) * c - (pz - bz) * sn, (px - bx) * sn + (pz - bz) * c
            best = min(best, math.hypot(max(abs(lx) - w / 2, 0), max(abs(lz) - d / 2, 0)))
            a += .5
    return best


def apron(P, lane, bays):
    """Service crew on the apron, tool carts, case stacks and screens between the bays, a kart on a stand in some bays (the yard behind the row is the stand row since I01-T13)."""
    axis_bays[:] = list(bays)
    for k, bay in enumerate(bays):
        yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        for j, name in enumerate(CREW):
            if j == 1 and k % 2:                                                                # every second bay has one mechanic only
                continue
            x, z, _ = lane.at(bay['s'] + (-1.9 if j == 0 else 1.9), CREW_LATERAL)
            if j == 0 and k in TURNING_CREW:                                                    # the mechanic turns slowly toward the lane and back (a life entry; the others stand as landmarks)
                P.moving.append((P.name(f'pit_crew_{k + 1}_{j}'), CREW[(j + k) % 2], x, 0.0, z, yaw,
                                 dict(type='sweep', axis='y', amplitude=.42, speed=round(.10 + .017 * TURNING_CREW.index(k), 3), phase=round(.23 * TURNING_CREW.index(k), 3)), {}))
                continue
            put(P, f'pit_crew_{k + 1}_{j}', CREW[(j + k) % 2], x, z, yaw)
        name = APRON_PROPS[k % len(APRON_PROPS)]
        apron_prop(P, lane, 'pit_apron_prop', name, bay['s'] + (5.0 if name.startswith('flight') else 4.0), yaw + (.06 if k % 2 else -.06))
        if k % 4 == 1:
            x, z, _ = lane.at(bay['s'] - 3.9, -8.7)
            put(P, f'pit_screen_{k + 1}', 'iron-pit-screen', x, z, yaw)
        if k % 3 == 1:                                                                           # a kart on a service stand inside every third bay
            x, z, _ = lane.at(bay['s'] - .8, -(FRONT + 2.1))
            put(P, f'pit_kart_stand_{k + 1}', 'iron-pit-kart-stand', x, z, yaw + math.pi / 2)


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
    mouth_sign(P, ctx, lane, 'iron-pit-sign-entry')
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
    """I01-T13: the service bays stand along a steel grandstand. Seven `grandstand-iron` on raised steel decks (`iron-pit-stand-deck`) right behind the
    garage row, fronts to the lane, so the stand reads over the garage roofs from the start straight and the lane; `fill_stands` gives each its
    spectator layer at the same origin (y included). A giant speaker tower closes each end of the row. Purely visual: no collider, the stands are
    7.6 m or more behind the bay counter (the collision line) and the karts never reach them; the pit state, bays and lane are untouched."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    mid = s0 + PIT['pitch'] * PIT['bays'] / 2
    lateral = -(FRONT + GARAGE_DEPTH + STAND_GAP + STAND_FRONT)
    for k in range(STAND_COUNT):
        s = mid + (k - (STAND_COUNT - 1) / 2) * STAND_PITCH
        x, z, _ = lane.at(s, lateral)
        face = at_s(lane.pts, lane.h, lane.s, s)[2] + math.pi / 2                                   # front toward the lane, like the garages
        put(P, f'pit_deck_{k + 1}', DECK, x, z, face)
        put(P, f'pit_grandstand_{k + 1}', STAND, x, z, face, y=DECK_HEIGHT)
        cx, cz, _ = lane.at(s, lateral - 5.0)                                                      # the stand's middle lies 5 m behind its origin
        P.occupied.append((cx, cz, 9.0))
    half = STAND_COUNT * STAND_PITCH / 2
    for k, s in enumerate((mid - half - 6.5, mid + half + 6.5)):
        x, z, yaw = lane.at(s, lateral - 4.0)
        P.put('pit_yard_tower', END_TOWER, x, z, yaw + math.pi / 2, 0.0, None, None, spans=False, claim=True)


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
