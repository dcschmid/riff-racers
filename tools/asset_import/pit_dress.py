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
