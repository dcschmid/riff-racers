"""A relaxed grip on the steering wheel for all twelve drivers (docs/forma-racers.md, "The grip on the wheel").

In the clips of the package each hand sits on the rim at one fixed angle, and wrist, forearm and elbow have to follow: wrists bent by up to 64 degrees, upper arms pulled through the vest, thumbs
up to 75 mm off the rim at full lock. Here every hand is laid on the wheel anew: knuckles along the rim, fingers closed joint by joint until they touch it, the thumb against them from the other
side. It keeps its place on the rim and turns with the wheel; about that place it may roll around the rim and tilt, and the elbow swings out. How far depends on the driver and on how far the
wheel is turned, nothing else, so all clips agree where they meet. Where a hand lets go of the wheel (a victory fist, a look back) the correction fades out and the motion of the package takes
over. Everything but the rotations of arms, hands and fingers stays what the package delivered.

`forma_racers.py` calls this right after it has written a driver's clips; it is not a command of its own, because a second pass would turn the hands twice.
"""
import numpy as np

from forma_racers import KART_CLIPS, Source, rim
from reaction_clips import Clip, between, place_hand, qconj, qcontinuous, qmul, qrot, turn, write_clip

# driver -> how far the hands slide along the rim (degrees, up), then roll about the rim, tilt (index finger up) and elbow angle (0 = hangs loose, positive = away from the body) in degrees for five
# positions of the wheel, as the LEFT hand sees them: full lock right, half, straight, half, full lock left. The right hand is the mirror image. Searched 2027-01-01 for the smallest bend and
# twist of the wrist with the arm clear of body, legs and kart; tests/test_driver_rig.py holds the result.
GRIP = {
    'mika_blaze': (0, ((-30, 20, 30), (-20, 25, 20), (10, 30, 20), (30, 25, 10), (50, 10, 0))),
    'daniel_stormforge': (0, ((60, 30, 80), (60, 20, 60), (50, 10, 40), (50, 0, 20), (50, -10, 0))),
    'tex_rivers': (-10, ((-10, 25, 80), (10, 30, 60), (30, 25, 40), (50, 15, 40), (50, 0, 40))),
    'nia_solara': (0, ((-30, 10, 40), (-20, 15, 20), (10, 15, 10), (30, 15, 10), (30, 10, 0))),
    'rhythm_kaur': (-10, ((-40, 20, 30), (-20, 25, 20), (0, 30, 20), (40, 30, 30), (50, 25, 30))),
    'zoe_volt': (-10, ((-20, 10, 50), (-10, 15, 30), (10, 15, 20), (20, 15, 10), (30, 15, 10))),
    'jax_monroe': (0, ((20, 30, 80), (50, 30, 70), (60, 25, 50), (60, 15, 40), (60, 5, 20))),
    'luca_moretti': (10, ((-20, 15, 40), (-20, 15, 40), (-10, 15, 30), (-10, 20, 20), (0, 20, 20))),
    'leo_cruz': (-10, ((0, 20, 40), (0, 20, 40), (10, 25, 40), (30, 25, 40), (30, 20, 40))),
    'sage_chen': (-10, ((-20, 25, 40), (0, 25, 40), (10, 20, 40), (10, 20, 40), (10, 20, 40))),
    'valen_koa': (-10, ((30, 25, 50), (30, 25, 40), (30, 20, 30), (30, 15, 30), (30, 15, 20))),
    'imani_reed': (-10, ((10, 25, 50), (10, 20, 40), (10, 15, 40), (10, 15, 30), (10, 10, 20))),
}
WHEEL = (-1, -.5, 0, .5, 1)
# driver -> millimetres measured on the mesh of the hand: from the knuckles down to the palm, half the thickness of a finger, length of its second part, the same two of the thumb
HAND = {
    'mika_blaze': (23, 11, 35, 12, 31), 'daniel_stormforge': (26, 12, 38, 13, 36), 'tex_rivers': (32, 14, 47, 16, 41), 'nia_solara': (23, 10, 35, 11, 29),
    'rhythm_kaur': (19, 8, 40, 9, 28), 'zoe_volt': (25, 12, 31, 13, 27), 'jax_monroe': (37, 17, 53, 19, 43), 'luca_moretti': (30, 11, 18, 12, 41),
    'leo_cruz': (30, 14, 56, 15, 53), 'sage_chen': (27, 12, 33, 13, 37), 'valen_koa': (41, 19, 62, 21, 59), 'imani_reed': (29, 10, 42, 11, 47),
}
RIM, PRESS = .019, .006               # metres: half the thickness of a rim, and how far palm and fingers press into it, so that no light shows between them
TOGETHER = (6, 14)                    # degrees the two joints of one finger may close less or more than those of its neighbours
FINGERS = ('index', 'middle', 'ring', 'pinky')
JOINTS = [finger + joint for finger in FINGERS for joint in ('_01', '_02')]
ON_RIM, ALIKE, SHORTEST = .012, np.radians(35), 3      # a hand holds the wheel with its fingers this much further from the rim (m) and turned this much against `drive_idle`, for this many frames
ALWAYS = .07                          # metres: a clip in which the fingers never get further from the rim holds the wheel all the time
STILL = np.radians(3)                 # a wheel turned less than this all through a clip: there a hand may slide along the rim on purpose (a defeated driver sinks down)
HANG = (0, -np.cos(np.radians(30)), -np.sin(np.radians(30)))    # where a loose elbow points: down and a little back, never along the line from the shoulder to a hand on the wheel
FADE = 8                              # frames a hand needs from the new grip to the motion of the package


def wheel_angle(kart):
    """Radians the steering wheel is turned from rest, positive to the left (F,). It turns about its bone's Y axis."""
    still = np.array(kart.nodes[kart.index['steering_column']].get('rotation', (0, 0, 0, 1)), dtype=np.float64)
    q = qmul(qconj(np.broadcast_to(still, (kart.frames, 4))), kart.R['steering_column'])
    return (2 * np.arctan2(q[:, 1], q[:, 3]) + np.pi) % (2 * np.pi) - np.pi


def on_wheel(kart, points):
    """World points (F,3) in the space of the steering wheel."""
    return qrot(qconj(kart.world_rot('steering_column')), points - kart.world_pos('steering_column'))


def unit(v):
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def calm(values):
    """Values (F,) without their jerks: a mean over three frames to both sides, fewer near the ends, so that the first and the last one stay. A bump throws the wheel by a third of its lock within one
    frame; the hands go with the rim at once, the arms behind them take their time."""
    weights = np.array([1, 2, 3, 4, 3, 2, 1], dtype=np.float64)
    result = np.empty(len(values))
    for f in range(len(values)):
        reach = min(3, f, len(values) - 1 - f)
        w = weights[3 - reach:4 + reach]
        result[f] = np.dot(values[f - reach:f + reach + 1], w) / w.sum()
    return result


def rim_at(line, angle):
    """The rim's point and direction at an angle around the wheel (F,), in the space of the wheel."""
    around = np.arctan2(line[:, 2], line[:, 0])
    radius, height = (np.interp(angle, around, v, period=2 * np.pi) for v in (np.hypot(line[:, 0], line[:, 2]), line[:, 1]))
    return np.stack([radius * np.cos(angle), height, radius * np.sin(angle)], axis=-1), np.stack([-np.sin(angle), np.zeros_like(angle), np.cos(angle)], axis=-1)


def fingers(clip, side):
    return np.mean([clip.world_pos(joint + side) for joint in JOINTS], axis=0)


def off_rim(clip, kart, line, side):
    """Distance (F,) between the middle of the fingers and the rim."""
    local = on_wheel(kart, fingers(clip, side))
    return np.linalg.norm(local - rim_at(line, np.arctan2(local[:, 2], local[:, 0]))[0], axis=-1)


def across(line, vector):
    """The part of `vector` at right angles to the unit vector `line`."""
    return vector - line * np.sum(line * vector, axis=-1, keepdims=True)


def elbow_direction(line, angle, side):
    """Unit vector across the line shoulder - wrist for an elbow angle in radians."""
    down = across(line, np.broadcast_to(HANG, line.shape))
    down /= np.linalg.norm(down, axis=-1, keepdims=True)
    out = np.cross(line, down) * (1 if side == '.L' else -1)
    return down * np.cos(angle)[:, None] + out * np.sin(angle)[:, None]


def signed(axis, a, b):
    """Angle (F,) from a to b about `axis`."""
    return np.arctan2(np.sum(np.cross(a, b) * axis, axis=-1), np.sum(a * b, axis=-1))


def blend(a, b, share):
    """Rotations (F,4) between a and b."""
    b = np.where(np.sum(a * b, axis=-1, keepdims=True) < 0, -b, b)
    return unit(a + (b - a) * share[:, None])


def twist(clip, side):
    """How far the hand is twisted against the forearm about the forearm's own line (F,), from the rest pose."""
    hand = 'hand' + side
    rest = np.array(clip.nodes[clip.index[hand]].get('rotation', (0, 0, 0, 1)), dtype=np.float64)
    axis = clip.T[hand] / np.linalg.norm(clip.T[hand], axis=-1, keepdims=True)
    q = qmul(clip.R[hand], qconj(np.broadcast_to(rest, clip.R[hand].shape)))
    return 2 * np.arctan2(np.sum(q[:, :3] * axis, axis=-1), q[:, 3]), axis


def shortest(a, b):
    """Rotation (4,) that takes the unit vector a to b the short way."""
    return turn(np.cross(a, b)[None], np.array([np.arctan2(np.linalg.norm(np.cross(a, b)), np.dot(a, b))]))[0]


def hand_frame(idle, side):
    """Three axes of the hand in its own space: along the knuckles to the thumb, to the finger tips, out of the palm."""
    bone = 'hand' + side
    into = qconj(idle.world_rot(bone))[:1]
    joint = {f: qrot(into, (idle.world_pos(f + '_01' + side) - idle.world_pos(bone))[:1])[0] for f in FINGERS}
    knuckles, row = np.mean(list(joint.values()), axis=0), joint['index'] - joint['pinky']
    out, row = unit(np.cross(knuckles, row)) * (1 if side == '.L' else -1), unit(row)
    return row, np.cross(out, row) * (1 if np.dot(np.cross(out, row), knuckles) > 0 else -1), out


class Hold:
    """What one hand does on the wheel. Where it holds comes from the first frame of `drive_idle`; the hand itself is laid on the rim anew: knuckles along the rim, the rim against the palm, the
    fingers closed around it joint by joint until they touch, the thumb against it from the other side. In the package the fingers hang past the rim with their second joints nearly straight."""
    def __init__(self, idle, kart, line, side, hand):
        self.line, self.side, self.mirror, bone = line, side, 1 if side == '.L' else -1, 'hand' + side
        self.palm, self.finger, self.tip, self.thumb, self.thumb_tip = (v / 1000 for v in hand)
        local = on_wheel(kart, fingers(idle, side))
        self.angle = np.arctan2(local[:1, 2], local[:1, 0])
        self.place, along = (v[:1] for v in rim_at(line, self.angle))
        wheel = qconj(kart.world_rot('steering_column'))[:1]
        self.sense = 1. if qrot(qconj(wheel), along)[0, 1] > 0 else -1.                      # the direction that leads up, kept all the way round
        self.package = qmul(wheel, idle.world_rot(bone)[:1])                                 # how the package turns the hand, to tell a hand that holds from one that passes
        self.distance = off_rim(idle, kart, line, side).max()
        # the hand's own space: joints, rotations and axes
        into = qconj(idle.world_rot(bone))[:1]
        self.joint = {j: qrot(into, (idle.world_pos(j + side) - idle.world_pos(bone))[:1])[0] for j in JOINTS + ['thumb_01', 'thumb_02']}
        self.turned = {j: qmul(into, idle.world_rot(j + side)[:1])[0] for j in self.joint}
        knuckles = np.mean([self.joint[f + '_01'] for f in FINGERS], axis=0)
        self.row, self.ahead, self.out = hand_frame(idle, side)
        self.grip = qmul(shortest(qrot(self.package, self.row)[0], along[0] * self.sense)[None], self.package)
        self.normal = qrot(self.grip, self.out)
        # how deep the rim sits in the hand: where the closed fingers lie closest around it, but not behind the front third of the hand
        best = []
        for back in np.arange(.0, .05, .004):
            self.wrist = self.place - qrot(self.grip, knuckles - back * self.ahead + (self.palm + RIM - PRESS) * self.out)
            best.append((sum(self.curl(f, self.seen(0, 0, 0))[2] for f in FINGERS), back))
        self.back = min(min(best)[1], np.linalg.norm(knuckles) / 3)
        self.wrist = self.place - qrot(self.grip, knuckles - self.back * self.ahead + (self.palm + RIM - PRESS) * self.out)
        self.rest = None

    def laid(self, slide, roll, tilt):
        """Place and rotation of the hand in the space of the wheel, angles in radians (F,)."""
        place, along = rim_at(self.line, self.angle + slide * self.sense)
        turned = turn(np.broadcast_to([0., 1., 0.], along.shape), -slide * self.sense)
        turned = qmul(turn(along * self.sense, -roll * self.mirror), turned)
        turned = qmul(turn(qrot(turned, np.repeat(self.normal, len(along), 0)), tilt * self.mirror), turned)
        return place + qrot(turned, self.wrist - self.place), qmul(turned, np.repeat(self.grip, len(along), 0))

    def at(self, kart, slide, roll, tilt):
        """World place and rotation of the hand."""
        place, turned = self.laid(slide, roll, tilt)
        wheel = kart.world_rot('steering_column')
        return kart.world_pos('steering_column') + qrot(wheel, place), qmul(wheel, turned)

    def seen(self, slide, roll, tilt):
        """The rim near the hand as points (N,3) in the hand's own space."""
        place, turned = self.laid(*(np.array([v], dtype=np.float64) for v in (slide, roll, tilt)))
        points = rim_at(self.line, self.angle + slide * self.sense + np.radians(np.arange(-70, 71, 2)))[0]
        return qrot(np.repeat(qconj(turned), len(points), 0), points - place)

    def curl(self, finger, rim_points):
        """Angles (0 = stretched, 90 = straight out of the palm) of both parts of a finger closed around the rim, and how far it is from lying on it."""
        first, second = self.joint[finger + '_01'], self.joint[finger + '_02']
        reach, near = np.linalg.norm(second - first), RIM + self.finger - PRESS
        ray = lambda degrees: np.cos(np.radians(degrees))[:, None] * self.ahead + np.sin(np.radians(degrees))[:, None] * self.out
        gap = lambda points: np.linalg.norm(points[..., None, :] - rim_points, axis=-1).min(-1)
        steps = np.array([.25, .5, .75, 1])[:, None]
        angles = np.arange(20, 101, 1.)
        space = gap(first + ray(angles)[:, None] * reach * steps).min(-1)
        one = angles[space >= near].max() if (space >= near).any() else angles[space.argmax()]
        joint = first + ray(np.array([one])) * reach
        angles = np.arange(one, one + 106, 1.)
        space = gap(joint + ray(angles)[:, None] * self.tip * steps)
        free = space.min(-1) >= min(near, gap(joint)[0]) - 1e-6
        two = angles[np.argmin(free) - 1] if not free.all() and free[0] else angles[-1] if free.all() else angles[space.min(-1).argmax()]
        return one, two, float(np.abs(gap(joint + ray(np.array([two])) * self.tip * steps) - near).mean() + .5 * np.abs(gap(joint) - near)[0])

    def fist(self, slide, roll, tilt):
        """Rotations of all finger joints {bone: (4,)} against their parents for one position of the hand."""
        rim_points, result = self.seen(slide, roll, tilt), {}
        axis = np.cross(self.ahead, self.out)
        curls = np.array([self.curl(finger, rim_points)[:2] for finger in FINGERS])
        curls = curls.mean(0) + np.clip(curls - curls.mean(0), -np.array(TOGETHER), TOGETHER)  # the rim crosses the hand at an angle; the fingers stay side by side
        for finger, angles in zip(FINGERS, curls):
            last = None
            for joint, wanted in zip(('_01', '_02'), angles):
                turned = self.turned[finger + joint]
                points = qrot(turned[None], [0., 1., 0.])[0]
                now = np.arctan2(np.dot(points, self.out), np.dot(points, self.ahead))
                new = qmul(turn(axis[None], np.array([np.radians(wanted) - now]))[0], turned)
                result[finger + joint + self.side] = new if last is None else qmul(qconj(last), new)
                last = new
        one, two = self.oppose(rim_points)
        result['thumb_01' + self.side], result['thumb_02' + self.side] = one, qmul(qconj(one), two)
        return result

    def oppose(self, rim_points):
        """Rotations of the two parts of the thumb in the hand's space: against the rim with as little turning as possible."""
        first, reach, near = self.joint['thumb_01'], np.linalg.norm(self.joint['thumb_02'] - self.joint['thumb_01']), RIM + self.thumb - PRESS
        base = self.rest or (self.turned['thumb_01'], self.turned['thumb_02'])
        spread = np.radians(np.arange(-80, 81, 10.) if self.rest is None else np.arange(-15, 16, 5.))
        a, b = (v.ravel() for v in np.meshgrid(spread, spread, indexing='ij'))
        lean = np.stack([a, np.zeros_like(a), b], axis=-1)
        size = np.linalg.norm(lean, axis=-1)
        bend = turn(np.where(size[:, None] > 0, lean, [1., 0, 0]), size)                       # turns about the two axes across the bone, none about the bone itself
        gap = lambda points: np.linalg.norm(points[..., None, :] - rim_points, axis=-1).min(-1)
        cost = lambda space: np.maximum(0, near - space) ** 2 * 4 + np.maximum(0, space - near) ** 2
        ones = qmul(np.repeat(base[0][None], len(bend), 0), bend)
        ends = first + qrot(ones, [0., 1., 0.]) * reach
        price = size ** 2 * .00006 + cost(gap((first + ends) / 2)) * .3 + cost(gap(ends))
        best = None
        relative = qmul(qconj(base[0]), base[1])
        for i in np.argsort(price)[:40]:
            twos = qmul(np.repeat(qmul(ones[i], relative)[None], len(bend), 0), bend)
            along = qrot(twos, [0., 1., 0.])
            knee = np.degrees(np.arccos(np.clip(along @ qrot(ones[i][None], [0., 1., 0.])[0], -1, 1)))
            total = price[i] + size ** 2 * .00003 + np.mean([cost(gap(ends[i] + along * self.thumb_tip * part)) for part in (.35, .7, 1)], axis=0) * 2 + np.maximum(0, knee - 75) ** 2 * 1e-6
            if best is None or total.min() < best[0]:
                best = total.min(), ones[i], twos[total.argmin()]
        if self.rest is None:
            self.rest = best[1:]
        return best[1:]

    def slid(self, clip, kart):
        """How far the hand of the package has slid along the rim, upwards in radians (F,)."""
        local = on_wheel(kart, fingers(clip, self.side))
        return ((np.arctan2(local[:, 2], local[:, 0]) - self.angle + np.pi) % (2 * np.pi) - np.pi) * self.sense


def held(distance, usual, turned):
    """(frames in which the hand holds the wheel, {frame without: [(last or next frame with, share of its correction)]})."""
    on = (distance < usual + ON_RIM) & (turned < ALIKE)
    if distance.max() < ALWAYS:
        on[:] = True
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    for start, end in zip(edges[::2], edges[1::2]):
        if end - start < SHORTEST and start > 0 and end < len(on):                           # the hand only passes by
            on[start:end] = False
    fades, frames = {}, np.flatnonzero(on)
    for f in np.flatnonzero(~on):
        near = [(frames[frames < f].max(), f - frames[frames < f].max())] if (frames < f).any() else []
        near += [(frames[frames > f].min(), frames[frames > f].min() - f)] if (frames > f).any() else []
        share = [(n, np.cos(np.pi / 2 * min(1, steps / (FADE + 1))) ** 2) for n, steps in near]
        total = max(1, sum(s for _, s in share))
        fades[f] = [(n, s / total) for n, s in share if s > 1e-6]
    return on, fades


def regrip(clip, kart, hold, lock, slide, table):
    """Puts one hand of a clip into the new grip. Returns whether it holds the wheel at all."""
    side, mirror = hold.side, 1 if hold.side == '.L' else -1
    upper, fore, hand = 'upper_arm' + side, 'forearm' + side, 'hand' + side
    against = qmul(qmul(qconj(kart.world_rot('steering_column')), clip.world_rot(hand)), qconj(np.repeat(hold.package, clip.frames, 0)))
    on, fades = held(off_rim(clip, kart, hold.line, side), hold.distance, 2 * np.arccos(np.clip(np.abs(against[:, 3]), 0, 1)))
    if not on.any():
        return False
    roll, tilt, angle = (np.radians(np.interp(calm(wheel_angle(kart)) / lock * mirror, WHEEL, column)) for column in zip(*table))
    shoulder, elbow, wrist, grip = clip.world_pos(upper), clip.world_pos(fore), clip.world_pos(hand), clip.world_rot(hand)
    before, _ = twist(clip, side)
    slid = hold.slid(clip, kart) if np.abs(wheel_angle(kart)).max() < STILL else 0
    wanted, pose = hold.at(kart, np.full(clip.frames, np.radians(slide)) + slid, roll, tilt)
    line = lambda w: (w - shoulder) / np.linalg.norm(w - shoulder, axis=-1, keepdims=True)
    # the correction of every frame as a shift, a turn and a swing of the elbow; a hand in the air gets a share of what it had on the rim
    shift, change = wanted - wrist, qmul(pose, qconj(grip))
    change *= np.where(change[:, 3:] < 0, -1, 1)
    spin = 2 * np.arctan2(np.linalg.norm(change[:, :3], axis=-1), change[:, 3])
    vector = change[:, :3] / np.maximum(np.linalg.norm(change[:, :3], axis=-1, keepdims=True), 1e-9) * spin[:, None]
    carried = lambda w: qrot(turn(np.cross(line(wrist), line(w)), between(line(wrist), line(w))), elbow - shoulder)          # where the elbow points when the arm just follows the wrist
    swing = signed(line(wanted), across(line(wanted), carried(wanted)), elbow_direction(line(wanted), angle, side))
    for f in range(clip.frames):
        if not on[f]:
            shift[f], vector[f], swing[f] = (sum((s * v[n] for n, s in fades[f]), np.zeros_like(v[f])) for v in (shift, vector, swing))
    wanted = wrist + shift
    pose = qmul(turn(vector, np.linalg.norm(vector, axis=-1)), grip)
    moved = on | np.array([bool(fades.get(f)) for f in range(clip.frames)])
    package = {bone: clip.R[bone].copy() for bone in (upper, fore, hand)}
    target = qrot(turn(line(wanted), swing), carried(wanted))
    place_hand(clip, side, np.where(moved[:, None], wanted, wrist), np.where(moved[:, None], pose, grip), shoulder + np.where(moved[:, None], target, elbow - shoulder))
    # half of the new twist goes into the forearm, as the two bones of a real one do it
    after, axis = twist(clip, side)
    half = turn(axis, ((after - before + np.pi) % (2 * np.pi) - np.pi) / 2)
    clip.R[fore], clip.R[hand] = qmul(clip.R[fore], half), qmul(qconj(half), clip.R[hand])
    for bone, values in package.items():
        clip.R[bone] = qcontinuous(np.where(moved[:, None], clip.R[bone], values))
    # the fingers: closed around the rim for each of the five positions of the wheel, in between by share, open in the air as the package has them
    share = np.array([1. if on[f] else sum(s for _, s in fades[f]) for f in range(clip.frames)])
    along = np.interp(calm(wheel_angle(kart)) / lock * mirror, WHEEL, range(len(WHEEL)))
    for bone in hold.fists[0]:
        knots = qcontinuous(np.array([f[bone] for f in hold.fists]))
        low = np.minimum(along.astype(int), len(WHEEL) - 2)
        closed = blend(knots[low], knots[low + 1], along - low)
        clip.R[bone] = qcontinuous(np.where(moved[:, None], blend(clip.R[bone], closed, share), clip.R[bone]))
    return True


def correct(driver, clips, kart_mesh, kart_clips, targets):
    """Rewrites the seated clips in the folder `clips`. Returns what the manifest notes about it."""
    slide, table = GRIP[driver]
    line, idle = rim(Source(kart_mesh)), Clip(clips / 'drive_idle.glb')
    kart = Clip(kart_clips / 'drive_idle.glb', idle.times)
    holds = [Hold(idle, kart, line, side, HAND[driver]) for side in ('.L', '.R')]
    for hold in holds:
        hold.fist(*np.radians([slide, *table[2][:2]]))                                        # straight on first: the other thumbs start from this one
        hold.fists = [hold.fist(*np.radians([slide, roll, tilt])) for roll, tilt, _ in table]
    lock = wheel_angle(Clip(kart_clips / 'steer_left.glb')).max()
    cup = {bone + '.R': idle.R[bone + '.R'][0].tolist() for bone in ('thumb_01', 'thumb_02', *JOINTS)}         # the package's own fist: reaction_clips.py closes it around the champion's cup
    loose = {}
    for name in KART_CLIPS:
        clip = Clip(clips / (name + '.glb'))
        kart = Clip(kart_clips / (name + '.glb'), clip.times)
        sides = [h.side for h in holds if regrip(clip, kart, h, lock, slide, table)]
        arms = [bone + side for bone in ('upper_arm', 'forearm', 'hand', 'thumb_01', 'thumb_02', *JOINTS) for side in sides]
        for (bone, kind), (_, values) in clip.tracks.items():                               # everything but the arms goes back exactly as it was read
            if kind != 'weights' and not (kind == 'rotation' and bone in arms):
                {'translation': clip.T, 'rotation': clip.R, 'scale': clip.S}[kind][bone] = values
        write_clip(clips / (name + '.glb'), clip, targets)
        if len(sides) < 2:
            loose[name] = ''.join(h.side[1] for h in holds if h.side not in sides)
    return {'slide': slide, 'never_on_the_wheel': loose, 'cup': cup}
