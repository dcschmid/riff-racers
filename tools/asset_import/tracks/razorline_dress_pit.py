"""RAZORLINE RIOT pit lane dressing (Round 4): the Underground Riot Service Area, placed from the lane data only.

Every module of the `pit-*` kit (assets/blender/metal/README.md) is placed from `track['pitlane']` (centre line, walls, bays, markers), so retuning the
lane moves walls, garages, gantries and crew with it. Lateral offsets are measured from the lane centre line, right-positive; the pit lane stands on the
LEFT of the start straight (negative lateral from the straight), the pocket between the racing barrier and the lane is the pit wall zone.

  pocket (lateral +4.9 ... +14.4)   crew platforms with a strategy desk, light masts, overhead truss pylons
  pit wall   (+4.45)                steel wall modules (a: plain band, b: catch fence and lamp), nose pieces where it meets the racing barrier
  lane       (-4 ... +4)            the service lane; gantries over its mouth and its tail; the timing line is painted on the floor
  apron      (-4 ... -9.2)          service boxes, crew, carts and tyre stacks
  garages    (-9.2 ... -16.2)       six open service bays behind a counter wall (the collision line), signs with the bay numbers, an end cap
"""
import math
from tracks.razorline_pit import PIT
from tracks.razorline_pit_data import at_s, arclength, headings, barrier_distance

GARAGE_DEPTH = 7.0
FRONT = PIT['lane'] / 2 + PIT['apron']                        # lateral of the counter wall face: 9.2 m
BAY_VARIANTS = ('pit-bay-a', 'pit-bay-b', 'pit-bay-c')
CREW = ('pit-crew-a', 'pit-crew-b')
CART_PROPS = ('pit-crew-cart', 'pit-equipment-cases', 'pit-tire-stack')
TRUSS_SPAN = 15.25                                            # pit-truss-light: from the garage post to the pit wall pocket


def asset(name):
    return name


def right_xz(yaw):
    return math.cos(yaw), -math.sin(yaw)


class Lane:
    """Centre line helpers: position, heading and nearest arclength."""

    def __init__(self, pit):
        self.pts, self.pit = pit['points'], pit
        self.h, self.s = headings(self.pts), arclength(self.pts)

    def at(self, s, lateral=0.0):
        x, z, yaw = at_s(self.pts, self.h, self.s, s)
        rx, rz = right_xz(yaw)
        return x + rx * lateral, z + rz * lateral, yaw

    def nearest_s(self, x, z):
        best, out = math.inf, 0.0
        for i in range(len(self.pts) - 1):
            a, b = self.pts[i], self.pts[i + 1]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
            d = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
            if d < best:
                best, out = d, self.s[i] + math.hypot(dx, dz) * u
        return out


def put(P, base, name, x, z, yaw, y=0.0, boxes=None, radius=0.0):
    """Place a pit kit module exactly where the lane data says (no scatter rules apply); big modules reserve their footprint for the random scatter."""
    item = P.put(base, name, x, z, yaw, y, None, boxes, spans=True, claim=False)
    if item and radius:
        P.occupied.append((x, z, radius))
    return item


def pylon_boxes(centres, size=(1.1, 8.1, 1.1)):
    return [dict(id=f'pylon_{i}', position=dict(x=cx, y=size[1] / 2, z=0.0), size=list(size)) for i, cx in enumerate(centres)]


def wall_pieces(P, ctx, lane):
    """Pit wall along the authored polylines (road-side wall, outer wall); the bay row replaces the outer wall in the bay zone; nose pieces meet the racing barrier."""
    bays_lo, bays_hi = (next(m for m in lane.pit['markers'] if m['id'] == name)['s'] for name in ('pit_bay_01', 'pit_bay_06'))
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
                name, yaw = ('pit-wall-b' if i % 3 == 1 else 'pit-wall-a'), d - math.pi / 2
            else:
                name, yaw = ('pit-wall-a' if i % 4 == 2 else 'pit-wall-c'), d + math.pi / 2
            count += bool(put(P, 'pit_wall', asset(name), x, z, yaw))
        for k, at_start in ((0, True), (1, False)):
            if nose[k]:
                x, z, d = point(0.0 if at_start else total)
                ux, uz = (-math.sin(d), -math.cos(d)) if at_start else (math.sin(d), math.cos(d))
                cx, cz = x - ux * 2.0, z - uz * 2.0
                put(P, 'pit_nose', asset('pit-wall-nose'), cx, cz, math.atan2(-uz, ux))
    return count


def garages(P, lane, bays):
    """Six service bays behind the counter wall, an end cap, a number sign over every bay and a truss over the lane at every second post."""
    s0 = bays[0]['s'] - PIT['pitch'] / 2
    for k, bay in enumerate(bays):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH / 2))
        face = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2                            # front toward the lane
        put(P, f'pit_bay_{k + 1}', asset(BAY_VARIANTS[k % 3]), x, z, face, radius=7.0)
        sx, sz, _ = lane.at(bay['s'], -(FRONT - .08))
        put(P, f'pit_bay_sign_{k + 1}', asset(f'pit-bay-sign-{k + 1}'), sx, sz, face, y=4.98)
    x, z, yaw = lane.at(s0, -(FRONT + GARAGE_DEPTH / 2))
    put(P, 'pit_bay_end', asset('pit-bay-end'), x, z, yaw + math.pi / 2, radius=3.0)
    for k in (2, 4, 6):                                                                           # trusses stand on the forward post of bay k
        x, z, yaw = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45))
        put(P, 'pit_truss', asset('pit-truss-light'), x, z, yaw, y=5.3)
        fx, fz, _ = lane.at(s0 + PIT['pitch'] * k, -(FRONT + .45) + TRUSS_SPAN)
        P.occupied.append((fx, fz, 1.0))
    return s0


def pocket(P, lane, s0):
    """The pit wall zone between the racing barrier and the lane: three crew platforms, light masts, a power box, a cart."""
    def yaw_lane(s):
        return at_s(lane.pts, lane.h, lane.s, s)[2]
    for k in range(3):
        s = s0 + PIT['pitch'] * (1 + 2 * k) + (5.0 if k == 2 else 0.0)          # the third one clears the finish gantry's tower
        x, z, _ = lane.at(s, 8.4)
        face = yaw_lane(s) - math.pi / 2
        put(P, f'pit_platform_{k + 1}', asset('pit-crew-platform'), x, z, face, radius=4.2)
        cx, cz, _ = lane.at(s + 1.0, 8.4 - .3)
        put(P, 'pit_chief', asset('pit-crew-c'), cx, cz, face, y=.57)
    for k in range(4):
        x, z, _ = lane.at(s0 + PIT['pitch'] * 2 * k, 11.2)
        put(P, f'pit_mast_{k + 1}', asset('pit-light-mast'), x, z, yaw_lane(s0) - math.pi / 2, radius=2.0)
    for k, name in enumerate(('pit-power-box', 'pit-equipment-cases')):
        x, z, _ = lane.at(s0 + PIT['pitch'] * (2 + 2 * k) - 3.4, 12.6)
        put(P, 'pit_pocket_prop', asset(name), x, z, yaw_lane(s0) + math.pi / 2, radius=1.6)


def apron(P, lane, bays):
    """Service crew on the apron (mechanics with a tyre and an air wrench), carts, cases and tyre stacks between the bays, yard props behind the row."""
    for k, bay in enumerate(bays):
        yaw = at_s(lane.pts, lane.h, lane.s, bay['s'])[2] + math.pi / 2
        for j, name in enumerate(CREW):
            x, z, _ = lane.at(bay['s'] + (-1.9 if j == 0 else 1.9), -8.5)
            put(P, f'pit_crew_{k + 1}_{j}', asset(name), x, z, yaw)
        x, z, _ = lane.at(bay['s'] + 4.0, -8.55)
        put(P, 'pit_apron_prop', asset(CART_PROPS[k % 3]), x, z, yaw + (0.6 if k % 2 else -0.6))
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 2.2))
        put(P, f'pit_yard_{k + 1}', asset(('pit-tire-stack', 'pit-power-box', 'pit-equipment-cases')[k % 3]), x, z, yaw + math.pi / 2, radius=1.8)
        x, z, yaw = lane.at(bay['s'] + 5.0, -(FRONT + GARAGE_DEPTH + 3.0))
        put(P, f'pit_yard_mast_{k + 1}', asset('pit-light-mast'), x, z, yaw + math.pi / 2, radius=2.0)


def gantries(P, ctx, lane):
    """The PIT ENTRY gantry stands on `pit_speed_start` and the PIT EXIT gantry on `pit_speed_end` (their positions come from the lane data)."""
    mk = {m['id']: m for m in lane.pit['markers']}
    for name, marker in (('pit-gantry-entry', 'pit_speed_start'), ('pit-gantry-exit', 'pit_speed_end')):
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
        put(P, 'pit_sign_entry', asset('pit-sign-entry'), placed[0], placed[1], lane.h[0] + math.pi, radius=4.0)
    for k in range(6):
        x, z, yaw = lane.at(16.0 + k * 6.0, -(lane.pit['points'][min(len(lane.pts) - 1, 4 + k * 2)]['left'] + 1.3))
        if barrier_distance(ctx, x, z) > 1.4:
            put(P, 'pit_marker', asset('pit-marker-post'), x, z, yaw)
    x, z, yaw = lane.at(44.0, -6.2)
    put(P, 'pit_sign_lane', asset('pit-sign-lane'), x, z, yaw + math.pi)


def behind(P, lane, bays):
    """Behind the garage row: scaffold crowd towers and banners, so the back of the service area is not an empty field."""
    for k, bay in enumerate(bays[::2]):
        x, z, yaw = lane.at(bay['s'], -(FRONT + GARAGE_DEPTH + 9.0))
        P.put('pit_yard_scaffold', 'riot-scaffold-tower', x, z, yaw + math.pi / 2, 0.0, None, None, spans=False, claim=True)
        bx, bz, _ = lane.at(bay['s'] + 5.0, -(FRONT + GARAGE_DEPTH + 5.5))
        P.put('pit_yard_banner', ['riot-banner-a', 'riot-banner-b'][k % 2], bx, bz, yaw + math.pi / 2, 0.0, None, None, spans=True, claim=False)


def surround(P, ctx, lane):
    """The outside of the south run and the loop: scaffold towers with crowd platforms (the riot's own crew gallery), banners on the outer wall and light masts,
    so the service lane is not a road in an empty field. They follow the usual scatter rules (clearance from every road and prop)."""
    mk = {m['id']: m for m in lane.pit['markers']}
    lo, hi = mk['pit_speed_start']['s'] + 6.0, mk['pit_bay_01']['s'] - 6.0
    k = 0
    s = lo
    while s < hi:
        x, z, yaw = lane.at(s, -(lane.pts[0]['left'] + 9.0))
        facing = yaw + math.pi / 2
        if k % 3 == 0:
            P.put('pit_scaffold', 'riot-scaffold-tower', x, z, facing, 0.0, None, None, spans=False, claim=True)
        elif k % 3 == 1:
            bx, bz, _ = lane.at(s, -(lane.pts[0]['left'] + 1.9))
            P.put('pit_banner', ['riot-banner-a', 'riot-banner-b'][(k // 3) % 2], bx, bz, facing, 0.0, None, None, spans=True, claim=False)
        else:
            mx, mz, _ = lane.at(s, -(lane.pts[0]['left'] + 3.2))
            P.put('pit_south_mast', 'pit-light-mast', mx, mz, facing, 0.0, None, None, spans=False, claim=True)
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
    for bay in pit['bays']:
        pool(bay['s'], -4.6, 5.2, [1, .80, .52], 11, 2.0, 2.7)
    pool(mk['pit_speed_start']['s'] + 6, 0, 7.0, [1, .30, .26], 15, 2.2, 2.6)
    pool(mk['pit_speed_end']['s'] + 8, 0, 7.0, [.56, 1, .64], 13, 1.8, 2.4)
    for k in range(3):
        pool(pit['bays'][0]['s'] + PIT['pitch'] * (.5 + 2 * k), 8.4, 4.0, [.82, .90, 1], 8, 1.4, 2.0)
    return out
