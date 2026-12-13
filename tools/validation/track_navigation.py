"""Navigation half of the track contract (track_contract.py): walk the racing line, every shortcut and the pit lane over the boxes that
tools/asset_import/generate.py gives Bullet, with the limits of the kart code (game/core/kart/tuning.lua, game/core/track/bullet.lua).
"""
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
from track_geometry import (angle_diff, collision_slabs, geometry, ground_box, landmark_geometry, pit_road, pit_walls, deck_gap_walls, ramp_supports,    # noqa: E402
                            route_geometry, route_walls, segments)

MAX_JOINT_ANGLE = 10.0                      # shipped tracks: <= 3.6 deg
RAY_UP, RAY_DOWN = 1.8, 4.0                 # the ground ray of game/core/track/bullet.lua, around the kart origin
SAMPLE, CELL, CLUSTER = .5, 8.0, 8.0


def tuning():
    text = (ROOT / 'game/core/kart/tuning.lua').read_text()
    return {key: float(re.search(rf'\b{key}\s*=\s*([\d.]+)', text).group(1)) for key in ('radius', 'ride_height', 'ground_snap')}


def finding(kind, line, value, x, z, text):
    return dict(kind=kind, line=line, value=round(value, 2), x=round(x, 1), z=round(z, 1), text=text)


def index(pieces):
    cells = {}
    for piece in pieces:
        x, _, z, w, _, d = piece[:6]
        span = (w + d) / 2 + 1
        for i in range(int((x - span) // CELL), int((x + span) // CELL) + 1):
            for j in range(int((z - span) // CELL), int((z + span) // CELL) + 1):
                cells.setdefault((i, j), []).append(piece)
    return cells


def local(piece, px, pz):
    x, _, z, *_, yaw, _ = piece
    dx, dz = px - x, pz - z
    return dx * math.cos(yaw) - dz * math.sin(yaw), dx * math.sin(yaw) + dz * math.cos(yaw)


def top(piece, px, pz):
    """Height of the top face of a (pitched) box above (px, pz), or None beside it."""
    _, y, _, w, h, d, _, pitch = piece
    lx, lz = local(piece, px, pz)
    along = (lz - h / 2 * math.sin(pitch)) / math.cos(pitch)
    if abs(lx) > w / 2 or abs(along) > d / 2:
        return None
    return y + h / 2 * math.cos(pitch) - along * math.sin(pitch)


class Scene:
    """The static boxes of the Bullet scene (ramp planks left out: their lips are jumps, not defects)."""

    def __init__(self, track):
        road, deck = collision_slabs(track)
        self.ground = index(road + deck + route_geometry(track) + pit_road(track))
        self.walls = index(geometry(track)[1] + route_walls(track) + pit_walls(track) + deck_gap_walls(track) + ramp_supports(track) + [p[1:] for p in landmark_geometry(track)])
        self.box = ground_box(track)

    def height(self, px, pz, below, above):
        hits = [h for h in (top(p, px, pz) for p in self.ground.get((int(px // CELL), int(pz // CELL)), [])) if h is not None]
        gx, gz, gw, gd = self.box
        if abs(px - gx) <= gw / 2 and abs(pz - gz) <= gd / 2:
            hits.append(-.1)                # top of the terrain box (generate.py: centre -0.6, height 1)
        hits = [h for h in hits if below <= h <= above]
        return max(hits) if hits else None

    def clearance(self, px, pz, ground, within):
        """Plan distance to the nearest wall box that stands at kart height, or None when none is closer than `within`."""
        best = None
        for piece in self.walls.get((int(px // CELL), int(pz // CELL)), []):
            _, y, _, w, h, d, _, pitch = piece
            lx, lz = local(piece, px, pz)
            gap = math.hypot(max(abs(lx) - w / 2, 0), max(abs(lz) - d / 2, 0))
            centre = y - max(-d / 2, min(d / 2, lz)) * math.tan(pitch)
            if gap < within and centre + h / 2 > ground + .2 and centre - h / 2 < ground + 1.2 and (best is None or gap < best):
                best = gap
        return best


def drivable_lines(track):
    """{name: [(x, z, y, airborne)]}: the racing line (closed), every shortcut, the pit lane with its approach and its exit."""
    points, n = track['points'], len(track['points'])
    node = lambda i: (points[(i - 1) % n]['x'], points[(i - 1) % n]['z'], points[(i - 1) % n].get('y', 0), False)
    lines = {'main': [node(i) for i in range(1, n + 3)]}
    for route in track.get('shortcuts', []):
        lines[route['id']] = [(p['x'], p['z'], p.get('y', 0), bool(p.get('air'))) for p in route['points']]
    pit = track.get('pitlane')
    if pit:
        lines['pit'] = ([node(pit['entry_node'] - k) for k in (4, 3, 2, 1)] + [(p['x'], p['z'], p.get('y', 0), False) for p in pit['points']]
                        + [node(pit['exit_node'] + k) for k in (1, 2, 3, 4)])
    return lines


def walk(scene, name, line, kart):
    """Raw step / hole / blocked hits of one line, driven over the ground colliders the way the ground ray of the kart sees them."""
    ground, previous, hits = line[0][2], None, []
    for a, b in zip(line, line[1:]):
        count = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / SAMPLE))
        for k in range(count):
            x, z, y = (a[i] + (b[i] - a[i]) * k / count for i in range(3))
            if a[3]:                        # airborne leg of a route: land on the line again
                ground, previous = y, None
                continue
            origin = ground + kart['ride_height']
            h = scene.height(x, z, origin - RAY_DOWN, origin + RAY_UP)
            if h is None:
                hits.append(finding('hole', name, 0, x, z, 'no ground collider under the line'))
                previous = None
                continue
            if previous is not None and not -kart['ground_snap'] <= h - previous <= kart['ride_height']:
                hits.append(finding('step', name, h - previous, x, z, f'ground steps {h - previous:+.2f} m (kart follows +{kart["ride_height"]} / -{kart["ground_snap"]} m)'))
            ground = previous = h
            gap = scene.clearance(x, z, h, kart['radius'])
            if gap is not None:
                hits.append(finding('blocked', name, gap, x, z, f'a wall collider {gap:.2f} m from the line (kart radius {kart["radius"]} m)'))
    return hits


def worse(a, b):
    """True when finding value `a` is worse than `b`: less room for `blocked`, a bigger jump for everything else."""
    return a['value'] < b['value'] if a['kind'] == 'blocked' else abs(a['value']) > abs(b['value'])


def cluster(hits):
    """One finding per place: neighbouring samples of the same kind and line keep their worst value."""
    out = []
    for hit in hits:
        last = out[-1] if out else None
        if last and (last[0]['kind'], last[0]['line']) == (hit['kind'], hit['line']) and math.hypot(hit['x'] - last[1][0], hit['z'] - last[1][1]) <= CLUSTER:
            out[-1] = (hit if worse(hit, last[0]) else last[0], (hit['x'], hit['z']))
        else:
            out.append((hit, (hit['x'], hit['z'])))
    return [item for item, _ in out]


def pit_joints(track):
    pit, out = track.get('pitlane'), []
    if not pit:
        return out
    pts, road = pit['points'], segments(track)
    for label, point, a, b, node in (('start', pts[0], pts[0], pts[1], pit['entry_node']), ('end', pts[-1], pts[-2], pts[-1], pit['exit_node'])):
        distance, seg = math.inf, None
        for s in road:
            p, q = s['p'], s['q']
            dx, dz = q['x'] - p['x'], q['z'] - p['z']
            u = max(0, min(1, ((point['x'] - p['x']) * dx + (point['z'] - p['z']) * dz) / (dx * dx + dz * dz or 1)))
            d = math.hypot(point['x'] - p['x'] - dx * u, point['z'] - p['z'] - dz * u)
            if d < distance and min((s['node'] - node) % len(road), (node - s['node']) % len(road)) <= 3:
                distance, seg = d, s
        angle = math.degrees(abs(angle_diff(math.atan2(b['x'] - a['x'], b['z'] - a['z']), seg['yaw']))) if seg else 180.0
        if not seg or distance > seg['width'] / 2:
            out.append(finding('joint', 'pit', distance if seg else 0, point['x'], point['z'], f'pit lane {label} is not on the road beside node {node}'))
        elif angle > MAX_JOINT_ANGLE:
            out.append(finding('joint', 'pit', angle, point['x'], point['z'], f'pit lane {label} meets the road at {angle:.1f} deg (allowed {MAX_JOINT_ANGLE:.0f})'))
    return out


def navigation(track):
    scene, kart, out = Scene(track), tuning(), []
    for name, line in drivable_lines(track).items():
        hits = walk(scene, name, line, kart)
        for kind in ('hole', 'step', 'blocked'):
            out += cluster([h for h in hits if h['kind'] == kind])
    return out + pit_joints(track)
