"""Pit lane dressing helpers shared by every track with a pit lane (`tracks/<id>_dress_pit.py`): the lane centre line as a frame, exact placement, pylon boxes."""
import math
from pit_data import at_s, arclength, headings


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
