"""Pit lane dressing helpers shared by every track with a pit lane (`tracks/<id>_dress_pit.py`): the lane centre line as a frame, exact placement, pylon boxes."""
import math
from pit_data import at_s, arclength, headings
from ghost_colliders import vertices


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


def stands_clear(P, name, x, z, yaw):
    """True when nothing already placed has geometry inside the box of the module `name` at this spot (the finish gantry's pylon stands in the pit wall pocket)."""
    own = vertices(f'assets/processed/metal/{name}.glb')
    lo, hi = own.min(0) + (.1, .3, .1), own.max(0) - (.1, 0, .1)
    s, c = math.sin(yaw), math.cos(yaw)
    for item in P.items:
        p = item['position']
        if math.hypot(p['x'] - x, p['z'] - z) > 40.0:
            continue
        v = vertices(item['asset'])
        sc = item.get('scale') or [1, 1, 1]
        t, u = math.sin(item['yaw']), math.cos(item['yaw'])
        dx = p['x'] + u * v[:, 0] * sc[0] + t * v[:, 2] * sc[2] - x
        dz = p['z'] - t * v[:, 0] * sc[0] + u * v[:, 2] * sc[2] - z
        dy = p['y'] + v[:, 1] * sc[1]
        lx, lz = c * dx - s * dz, s * dx + c * dz
        if ((lx > lo[0]) & (lx < hi[0]) & (dy > lo[1]) & (dy < hi[1]) & (lz > lo[2]) & (lz < hi[2])).any():
            return False
    return True


def wall_modules(pts, point, lo, hi, module=6.0):
    """[(x, z, heading)] of the straight wall modules along a pit wall line, `point(s)` = position and heading at s metres. Where the line turns a corner inside a module (more than
    8 degrees at one point: the end of the funnel meets the merge arc) the module lies on the chord through the corner, half way out to it: turned like the line at its own middle it
    stood up to 1 m beside the collision wall, in the lane, and a kart drove through that end (Frostfire and Cathedral, found by `collision_audit.ghost_solids`)."""
    s, corners = 0.0, []
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        s += math.hypot(b[0] - a[0], b[1] - a[1])
        turn = math.atan2(c[0] - b[0], c[1] - b[1]) - math.atan2(b[0] - a[0], b[1] - a[1])
        if abs(math.atan2(math.sin(turn), math.cos(turn))) > math.radians(8):
            corners.append((s, b))
    n = max(1, round((hi - lo) / module))
    out = []
    for i in range(n):
        mid = lo + (i + .5) * (hi - lo) / n
        x, z, d = point(mid)
        inside = [c for c in corners if abs(c[0] - mid) < module / 2 - .2]
        if inside:
            (ax, az, _), (bx, bz, _) = point(mid - module / 2), point(mid + module / 2)
            d, (_, (cx, cz)) = math.atan2(bx - ax, bz - az), inside[0]
            off = ((cx - ax) * math.cos(d) - (cz - az) * math.sin(d)) / 2                     # half the distance of the corner from the chord
            x, z = (ax + bx) / 2 + off * math.cos(d), (az + bz) / 2 - off * math.sin(d)
        out.append((x, z, d))
    return out


def team_stands(P, lane, name, pieces, pitch, bays):
    """Which pieces of a road-side wall run give way to a team stand: the piece nearest to every second bay post (6 stands for 12 bays), or the next free one (up to a bay away) when something
    already stands in the pocket there. `pieces` = [(x, z, yaw of the stand)]; a run that does not reach a post keeps its wall there."""
    s0 = lane.pit['bays'][0]['s'] - pitch / 2
    at = [lane.nearest_s(x, z) for x, z, _ in pieces]
    out = set()
    for j in range(bays // 2):
        target = s0 + pitch * (2 * j + 1)
        for i in sorted(range(len(at)), key=lambda k: abs(at[k] - target)):
            if abs(at[i] - target) > pitch * 1.1:
                break
            if i not in out and stands_clear(P, name, *pieces[i]):
                out.add(i)
                break
    return out


def mouth_sign(P, ctx, lane, asset, reach=14.0):
    """The pit board on the racing road itself, 20 to 65 m before the lane's mouth, outside the barrier on the side the lane leaves to, facing the oncoming field (Sprint 6 P01).
    The spot with the most free ground around it wins (landmarks already on the track count with their reserved radius, so a speaker tower never hides the board); `reach` is the
    clearance in metres from every reserved footprint that ends the search."""
    from pit_data import barrier_distance
    node = lane.pit['entry_node']
    mx, mz, _ = ctx.frame(node)
    probe = lane.at(min(lane.s[-1], 40.0))
    best = None
    for meters in (45.0, 40.0, 35.0, 50.0, 30.0, 55.0, 25.0, 60.0, 20.0, 65.0):
        back = ctx.node_before(node, meters)
        x0, z0, yaw = ctx.frame(back)
        side = 1.0 if (probe[0] - mx) * math.cos(yaw) - (probe[1] - mz) * math.sin(yaw) > 0 else -1.0     # right-positive lateral, like the frame helpers
        if P.elev and P.node_y(back) > 1.5:               # on a bridge, jump deck or descent the ground beside the road is not at the road's height: the board would hang or sink
            continue
        n = ctx.nodes[back - 1]
        edge = n['width'] / 2 + n.get('shoulder', ctx.meta['shoulder'])
        for extra in (4.5, 5.5, 6.5, 8.0, 10.0, 12.0):
            x, z, _ = ctx.frame(back, 0.0, side * (edge + extra))
            if barrier_distance(ctx, x, z) < extra - 1.0:
                continue
            free = min((math.hypot(x - ox, z - oz) - orad for ox, oz, orad in P.occupied), default=math.inf)
            if best is None or free > best[0]:
                best = (free, x, z, yaw, P.node_y(back) if P.elev else 0.0)
            if free >= reach:
                return put(P, 'pit_sign_approach', asset, x, z, yaw + math.pi, y=P.node_y(back) if P.elev else 0.0, radius=3.0)
    if best:
        return put(P, 'pit_sign_approach', asset, best[1], best[2], best[3] + math.pi, y=best[4], radius=3.0)
    return None
