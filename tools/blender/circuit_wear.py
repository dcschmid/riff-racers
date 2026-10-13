"""Wear on the asphalt: tyre marks, braking zones, repair patches, cracks, dirt dragged onto the road and loose gravel.

Everything is derived from the lap (heading change and speed per node), never placed by hand, and drawn with build.py's `cube` as flat decals a
few centimetres above the road. Colours are the track's own asphalt scaled by a factor, so the shader's road mask (which recognises asphalt by
colour) keeps the tone, grain and sheen and a mark only darkens or lightens the surface. Pure visual: no collision, no gameplay data.
"""
import math
import random
from track_geometry import angle_diff, main_distance, segments

LIFT = .028                 # decal centre above the road top; the dashes (.0075-.0425) stay on top of the marks
THICK = .018
CORNER_RATE = .018          # rad per node that counts as a bend
CORNER_MIN = math.radians(24)
SPACING = 48.0              # minimum metres between two repair patches / crack groups on the main road


def mix(a, b, t):
    return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))


def scaled(color, k):
    return tuple(min(1.0, c * k) for c in color)


def inside(track, x, z, margin=.6):
    """True when (x, z) lies on the asphalt, `margin` metres from its edge."""
    return main_distance(track, x, z) <= -margin


def blocked_nodes(track):
    """Nodes (1-based) whose road carries something else: pads, ramps and landings, shortcut mouths, the pit lane mouth and tail, the grid."""
    count = len(track['points'])
    blocked = set()

    def block(lo, hi):
        for n in range(lo, hi + 1):
            blocked.add((n - 1) % count + 1)
    for pad in track.get('boost_pads', []):
        block(pad['node'] - 3, pad['node'] + 4)
    for ramp in track.get('ramps', []):
        if 'node' in ramp:
            block(ramp['node'] - 14, ramp['node'] + 12)
    for zone in track.get('landing_zones', []):
        if 'node' in zone:
            block(zone['node'] - 2, zone['node'] + 12)
    for lane in track.get('pulse_lanes', []):
        block(lane.get('node', 0) - 2, lane.get('exit_node', lane.get('node', 0)) + 2)
    for route in track.get('shortcuts', []):
        block(route['node'] - 6, route['node'] + 4)
        block(route['exit_node'] - 4, route['exit_node'] + 6)
    pit = track.get('pitlane')
    if pit:
        block(pit['entry_node'] - 6, pit['entry_node'] + 10)
        block(pit['exit_node'] - 10, pit['exit_node'] + 8)
    for gate in track.get('checkpoints', [])[:1]:            # the finish line carries its own markings
        block(gate['node'] - 2, gate['node'] + 2)
    zones = {z['id']: z['nodes'] for z in track.get('art_zones', [])}
    if 'pit' in zones:
        block(zones['pit'][0] - 2, zones['pit'][1] + 8)       # the grid and the first straight meters behind the line
    for zone_id in track.get('palette', {}).get('wear_skip', []):      # art zones whose road is painted by the look (the guitar neck)
        if zone_id in zones:
            block(zones[zone_id][0], zones[zone_id][1])
    for zone in track.get('grip_zones', []):                 # painted surfaces (ice plates, grease) keep their own look
        block(zone['from'] - 1, zone['to'] + 1)
    for belt in track.get('conveyors', []):
        block(belt['node'] - 1, belt['node'] + int(belt['length'] / 5) + 2)
    for hazard in track.get('timed_hazards', []):
        block(hazard['node'] - 3, hazard['node'] + 3)
    return blocked


class Frames:
    """Node frames of the racing line: position, height, heading and the signed bend per node."""

    def __init__(self, track):
        self.segs = segments(track)
        self.count = len(self.segs)
        self.turn = []
        for i, s in enumerate(self.segs):
            self.turn.append(angle_diff(s['yaw'], self.segs[i - 1]['yaw']))      # bend at the start of segment i

    def at(self, i):
        return self.segs[i % self.count]

    def offset(self, i, lateral):
        s = self.at(i)
        p = s['p']
        return p['x'] + math.cos(s['yaw']) * lateral, p['z'] - math.sin(s['yaw']) * lateral, s['y']


def ribbon(cube, name, frames, blocked, first, last, lateral, width, color, lift=LIFT, fade=None):
    """A mark along the racing line from node `first` to `last` at `lateral(u)` metres from the centre line (u 0..1 along the mark).
    Segments that lie on a pad, a ramp, a route mouth or the pit lane (`blocked`) are left out."""
    steps = list(range(first, last))
    for k, i in enumerate(steps):
        if (i % frames.count) + 1 in blocked:
            continue
        u0, u1 = k / max(1, len(steps)), (k + 1) / max(1, len(steps))
        ax, az, ay = frames.offset(i, lateral(u0))
        bx, bz, by = frames.offset(i + 1, lateral(u1))
        length = math.hypot(bx - ax, bz - az)
        if length < .05:
            continue
        yaw = math.atan2(bx - ax, bz - az)
        w = width * (fade(u0 + .5 / len(steps)) if fade else 1.0)
        if w < .03:
            continue
        pitch = -math.atan2(by - ay, length) if by != ay else 0
        cube(name, (ax + bx) / 2, (ay + by) / 2 + lift, (az + bz) / 2, w, THICK, length + .3, color, yaw, pitch)


def corners(frames):
    """Runs of nodes in one bend: (first, last, sign, total turn)."""
    out, i, n = [], 0, frames.count
    while i < n:
        if abs(frames.turn[i]) > CORNER_RATE:
            sign = 1 if frames.turn[i] > 0 else -1
            j, total = i, 0.0
            while j < n and frames.turn[j] * sign > CORNER_RATE * .5 and j - i < 80:
                total += frames.turn[j]
                j += 1
            if abs(total) >= CORNER_MIN:
                out.append((i, j - 1, sign, abs(total)))
            i = j + 1
        else:
            i += 1
    return out


def tyre_marks(track, cube, frames, rubber, blocked):
    half = lambda i: frames.at(i)['width'] / 2
    for first, last, sign, total in corners(frames):
        inside = sign
        span = max(2, last - first)
        w = half(first)
        # braking: two tyre tracks on the approach, on the outside of the line the kart turns in from
        for lane in (-.5, .5):
            ribbon(cube, 'tyre-brake', frames, blocked, first - 4, first + 1, lambda u, lane=lane: -inside * w * .22 + lane * .95, .22, rubber,
                   fade=lambda u: .35 + .65 * u)
        # apex: the kart cuts the inside, the marks are heaviest in the middle of the bend
        a, b = first + max(1, span // 5), last - max(0, span // 5)
        if b > a + 1:
            for lane in (-.5, .5):
                ribbon(cube, 'tyre-apex', frames, blocked, a, b, lambda u, lane=lane: inside * w * (.30 + .14 * math.sin(math.pi * u)) + lane * .95, .24, rubber,
                       fade=lambda u: .5 + .5 * math.sin(math.pi * u))
        # exit: the line drifts wide, the marks fade out towards the outside
        for lane in (-.5, .5):
            ribbon(cube, 'tyre-exit', frames, blocked, last - 1, last + 4, lambda u, lane=lane: inside * w * .30 - inside * w * .72 * u + lane * .95, .2, rubber,
                   fade=lambda u: 1.0 - .85 * u)


def patches(track, cube, frames, asphalt, blocked, rng):
    """Repair patches (lighter) and oil or tyre stains (darker) on the straights, off the racing line, and cracks near the edges."""
    last = -10 ** 6
    made = 0
    order = list(range(frames.count))
    rng.shuffle(order)
    taken = []
    for i in order:
        if made >= 18:
            break
        s = frames.at(i)
        nodes = [frames.at(i + k) for k in range(-2, 4)]
        if (i % frames.count) + 1 in blocked or any(abs(frames.turn[(i + k) % frames.count]) > .25 for k in range(-2, 4)):
            continue
        if any(abs(frames.at(i + k)['y'] - s['y']) > .9 for k in range(-2, 4)):
            continue                                           # ramps, decks and climbs keep their own look
        x, z, y = frames.offset(i, 0)
        if any(math.hypot(x - tx, z - tz) < SPACING for tx, tz in taken):
            continue
        taken.append((x, z))
        w = s['width']
        lateral = rng.choice((-1, 1)) * rng.uniform(w * .16, w * .36)
        kind = rng.random()
        px, pz, _ = frames.offset(i, lateral)
        yaw = s['yaw'] + rng.uniform(-.04, .04)
        if kind < .38:                                         # a repair patch: slightly lighter, framed by a dark sealant line
            w, d = rng.uniform(2.2, 3.4), rng.uniform(4.0, 7.5)
            if not all(inside(track, px + math.cos(yaw) * sx * w / 2 + math.sin(yaw) * sz * d / 2, pz - math.sin(yaw) * sx * w / 2 + math.cos(yaw) * sz * d / 2, .3)
                       for sx in (-1, 1) for sz in (-1, 1)):
                continue
            cube('patch-repair', px, y + LIFT - .004, pz, w, THICK, d, scaled(asphalt, 1.07), yaw)
            for sx, sz, bw, bd in ((-w / 2, 0, .07, d + .07), (w / 2, 0, .07, d + .07), (0, -d / 2, w + .07, .07), (0, d / 2, w + .07, .07)):
                cube('patch-seal', px + math.cos(yaw) * sx + math.sin(yaw) * sz, y + LIFT, pz - math.sin(yaw) * sx + math.cos(yaw) * sz, bw, THICK, bd, scaled(asphalt, .64), yaw)
        elif kind < .70:                                       # an oil or tyre stain: two overlapping darker blots
            if not (inside(track, px, pz, 1.8) and inside(track, px + math.sin(yaw) * 1.1, pz + math.cos(yaw) * 1.1, 1.5)):
                continue
            cube('patch-stain', px, y + LIFT - .004, pz, rng.uniform(1.4, 2.4), THICK, rng.uniform(2.0, 4.2), scaled(asphalt, .88), yaw)
            cube('patch-stain', px + math.sin(yaw) * 1.1, y + LIFT - .004, pz + math.cos(yaw) * 1.1, rng.uniform(.8, 1.4), THICK, rng.uniform(1.2, 2.2), scaled(asphalt, .82), yaw + .3)
        else:                                                  # a crack: kinked pieces that never leave the asphalt
            cx, cz, heading = px, pz, yaw + rng.uniform(-.4, .4)
            pieces = []
            for _ in range(4):
                length = rng.uniform(1.2, 2.2)
                nx, nz = cx + math.sin(heading) * length, cz + math.cos(heading) * length
                if not inside(track, nx, nz, 1.0):
                    break
                pieces.append((cx, cz, heading, length))
                cx, cz = nx, nz
                heading += rng.uniform(-.55, .55)
            if len(pieces) < 2:
                continue
            for qx, qz, qh, ql in pieces:
                cube('crack', qx + math.sin(qh) * ql / 2, y + LIFT, qz + math.cos(qh) * ql / 2, .07, THICK, ql + .05, scaled(asphalt, .58), qh)
        made += 1


def spills(track, cube, frames, asphalt, ground, blocked, rng):
    """Dirt dragged from the shoulder onto the asphalt at the outside of a bend's exit, and a scatter of loose gravel beyond it."""
    dirt = mix(asphalt, ground, .42)
    for first, last, sign, total in corners(frames):
        if total < math.radians(40):
            continue
        outside = -sign
        for k in range(2):
            i = last + 1 + k * 3 + rng.randint(0, 1)
            if (i % frames.count) + 1 in blocked:
                continue
            s = frames.at(i)
            half = s['width'] / 2
            x, z, y = frames.offset(i, outside * (half - .55))
            length = rng.uniform(3.5, 7.0)
            cube('dirt-spill', x, y + LIFT - .002, z, rng.uniform(1.4, 2.4), THICK, length, dirt, s['yaw'] + outside * rng.uniform(.05, .22))
            for _ in range(rng.randint(5, 9)):                 # loose gravel at the edge of the asphalt, flat enough never to catch a kart
                gx, gz, gy = frames.offset(i + rng.randint(-2, 3), outside * (half - rng.uniform(.1, 1.8)))
                gx += rng.uniform(-.6, .6); gz += rng.uniform(-.6, .6)
                size = rng.uniform(.14, .34)
                cube('gravel', gx, gy + .035 + size * .15, gz, size, size * .35, size * rng.uniform(.8, 1.3), scaled(mix(asphalt, ground, .8), rng.uniform(.95, 1.25)), rng.uniform(0, math.tau))


def wear(track, cube):
    """Draw all wear decals for a track (called by build.py after the asphalt and the edge ribbons)."""
    pal = track.get('palette', {})
    asphalt = tuple(pal['asphalt']) if 'asphalt' in pal else (.108, .112, .13)
    ground = tuple(pal['ground']) if 'ground' in pal else (.052, .055, .07)
    rng = random.Random('wear:' + track['id'])
    frames = Frames(track)
    blocked = blocked_nodes(track)
    tyre_marks(track, cube, frames, scaled(asphalt, .74), blocked)
    patches(track, cube, frames, asphalt, blocked, rng)
    spills(track, cube, frames, asphalt, ground, blocked, rng)
