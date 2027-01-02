"""Gestures of the package that a body cannot do or that miss what they are meant to do, put right (docs/forma-racers.md, "Gestures put right").

Found 2027-01-01 by measuring and looking at all 492 clips: fists and palms that stop 4 to 12 cm short of the steering wheel they are meant to hit, hands that hang from a wrist bent by up to 85
degrees, a half turn within four frames with the arms going through the head, a loop that jumps at its start, a coat that stands off like a tent. Since the same day Rhythm's braid flies in the
wind while driving (`stream`), as on the reference sheet. Everything not named here stays what the package delivered. `forma_racers.py` calls this after `steering_grip.py`; like the grip it is
not a command of its own, because a second pass would correct the corrected clip.
"""
import numpy as np

import steering_grip
from forma_racers import Source, rim
from reaction_clips import Clip, between, place_hand, place_limb, qconj, qcontinuous, qmul, qrot, rotate_world, toward, turn, write_clip
from steering_grip import FINGERS, HAND, JOINTS, PRESS, RIM, elbow_direction, hand_frame, rim_at, unit

# driver -> (sides, what hits, frames of the hits, angle on the rim from its top towards the side of the hand, height the hand is raised to in metres, elbow angle, last frame on the rim before, first
# after). The frames of the hits are the ones in which the kart jolts and the head nods; the package has the hands in the air at that moment.
STRIKES = {
    'mika_blaze': ('.R', 'fist', (13, 21), 20, .17, 45, 5, 32),
    'daniel_stormforge': ('.L.R', 'palm', (15, 35), 30, .15, 45, 6, 46),
    'tex_rivers': ('.R', 'palm', (22,), 30, .16, 45, 12, 33),
}
RISE, HIT, LAND = 5, 2, 4                                # frames a hand needs from its place to the raised one, stays on the rim, and falls
# (driver, clip) -> (side, first frame, last frame, None = to the end, degrees) in which the wrist never bends further than these degrees. A bend of less than half of them stays as it is, what lies
# above is pressed together. A raised fist is meant to be a straight line with the forearm, an open hand may bend more. True: the fist stays where it points and the forearm comes up under it.
WRISTS = {
    ('mika_blaze', 'seated_frustration'): (('.R', 23, 34, 45),),
    ('mika_blaze', 'seated_defeat'): (('.R', 14, 30, 40), ('.R', 62, 82, 40)),
    ('imani_reed', 'seated_defeat'): (('.R', 28, 90, 40),),
    ('imani_reed', 'seated_victory'): (('.R', 9, 86, 40),),
    ('jax_monroe', 'seated_victory'): (('.R', 8, 69, 20),),
    ('jax_monroe', 'victory_jubilation'): (('.R', 4, None, 20, True),), ('jax_monroe', 'victory_idle'): (('.R', 0, None, 20, True),),
    ('nia_solara', 'victory_jubilation'): (('.L', 54, None, 35), ('.R', 54, None, 35)), ('nia_solara', 'victory_idle'): (('.L', 0, None, 35), ('.R', 0, None, 35)),
    ('leo_cruz', 'victory_jubilation'): (('.L', 70, 120, 40),), ('leo_cruz', 'defeat'): (('.L', 38, 62, 40), ('.R', 38, 62, 40)),
}
EASE = 5                                                 # frames from the package's wrist to the limited one at both ends of a stretch
# driver -> (first, last frame of the new turn, first and last frame of the old one between which arms and legs are carried over) for each half turn of `victory_jubilation`
SPINS = {'nia_solara': ((28, 38.5, 30, 36), (44.5, 55, 46, 53))}
# (driver, clip) -> frames over which a loop leaves its first pose, which the package leaves within one
STARTS = {('imani_reed', 'victory_idle'): 14}
# (driver, clip) -> how far the parts of a coat fall back to where they hang on a standing figure (1 = all the way) once the figure has gone down by CROUCH metres
COATS = {('daniel_stormforge', 'defeat'): (('coat_back_01', .9), ('coat_side_01', .3), ('coat_front_02', .5))}
CROUCH = .12
# driver -> bones of a long braid, how far each of them points below the horizon and how far it waves (degrees), how far it stands out to the right-hand side. In the wind of the drive it flies behind
# the head as on the reference sheet instead of hanging down the back where nobody sees it (owner, 2027-01-01).
BRAIDS = {'rhythm_kaur': (('braid_01', 'braid_02', 'braid_03', 'braid_04'), (34, 28, 23, 28), (1, 2.5, 4, 6), -4)}
# clip -> waves per clip, swing to the left in degrees at its end (negative: to the right; the outside of the bend), and the wind: (share of the clip, strength), 1 as above, 0 hanging down.
# Standing on the grid and reversing there is no wind. The clips played once begin and end like the idle loop.
CALM = ((0, 1),)
LOOPS = ('drive_idle', 'drift_left', 'drift_right', 'boost')
WIND = {
    'drive_idle': (3, 0, CALM), 'steer_left': (0, -12, CALM), 'steer_right': (0, 12, CALM), 'drift_left': (4, -14, CALM), 'drift_right': (4, 14, CALM), 'boost': (6, 0, ((0, 1.25),)),
    'accelerate': (1, 0, ((0, 1), (.4, 1.2), (1, 1))), 'brake': (1, 0, ((0, 1), (.45, .62), (1, 1))), 'bump_left': (1, 0, CALM), 'bump_right': (1, 0, CALM),
    'jump_airborne': (1, 0, ((0, 1), (1, 1.2))), 'jump_landing': (1, 0, ((0, 1.2), (.45, .75), (1, 1))),
    'seated_frustration': (3, 0, CALM), 'seated_victory': (4, 0, CALM), 'seated_defeat': (4, 0, ((0, 1), (.3, .7), (.75, .7), (1, 1))),
}


def smooth(f, start, end):
    k = np.clip((f - start) / (end - start), 0, 1)
    return k * k * (3 - 2 * k)


def mix(a, b, share):
    return a + (b - a) * share[:, None]


def face(frame, ahead, out):
    """World rotation (4,) of a hand whose fingers point along `ahead` and whose palm looks towards `out`."""
    _, own_ahead, own_out = frame
    ahead, out = unit(np.asarray(ahead, dtype=np.float64)), np.asarray(out, dtype=np.float64)
    out = unit(out - ahead * np.dot(out, ahead))
    m = np.stack([ahead, out, np.cross(ahead, out)], 1) @ np.stack([own_ahead, own_out, np.cross(own_ahead, own_out)])
    w = np.sqrt(max(1e-12, 1 + np.trace(m))) / 2
    if w < 1e-3:                                         # half a turn: about the axis that stays
        axis = np.linalg.svd(m - np.eye(3))[2][2]
        return np.append(axis, 0.)
    return unit(np.array([m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1], 4 * w * w]) / (4 * w))


def strike(clip, kart, idle, line, cup, side, driver):
    """One hand lets go, hits the rim on the beat and goes back to its place."""
    _, kind, hits, place, height, elbow, first, last = STRIKES[driver]
    mirror, upper, fore, hand = 1 if side == '.L' else -1, 'upper_arm' + side, 'forearm' + side, 'hand' + side
    f = np.arange(clip.frames, dtype=np.float64)
    row, ahead, out = frame = hand_frame(idle, side)
    into = qconj(idle.world_rot(hand))[:1]
    joint = {n: qrot(into, (idle.world_pos(n + '_01' + side) - idle.world_pos(hand))[:1])[0] for n in FINGERS}
    palm, finger = HAND[driver][0] / 1000, HAND[driver][1] / 1000
    wheel, centre = kart.world_rot('steering_column'), kart.world_pos('steering_column')
    here = lambda v: qrot(wheel[:1], np.asarray(v, dtype=np.float64))[0]
    up = qrot(qconj(wheel[:1]), np.array([0., 1., 0.]))[0]
    top = np.arctan2(up[2], up[0])                       # the highest point of the wheel, and from there towards the side of the hand
    spot = max((here(rim_at(line, np.array([top + s * np.radians(place)]))[0][0]) for s in (1, -1)), key=lambda p: p[0] * mirror)
    normal = here([0, 1, 0])
    normal *= 1 if normal[2] < 0 else -1                 # out of the wheel towards the driver
    if kind == 'palm':                                   # the palm comes down on the rim from above, fingers over it
        lie, reach = unit(np.array([0, 1., 0]) * .8 + normal * .6), np.array([-.55 * mirror, 0, 1])
        down = face(frame, reach - lie * np.dot(reach, lie), -lie)
        touch = np.mean(list(joint.values()), axis=0) - .012 * ahead + (palm + RIM - PRESS) * out
    else:                                                # the side of the little finger comes down, thumb on top
        lie, reach = unit(np.array([0, 1., 0]) * .9 + normal * .45), np.array([-.45 * mirror, 0, 1])
        reach = reach - lie * np.dot(reach, lie)
        down = face(frame, reach, np.cross(reach, lie) * mirror)
        touch = joint['pinky'] + finger * 1.4 * out - (finger + RIM - PRESS) * row
    drawn = qmul(turn(np.array([[1., 0, 0]]), np.radians([-35.]))[0], down)
    # how high (1) the hand is: it falls faster and faster, stays a moment and is pulled up again; after the last hit it goes straight back to its place
    lift = np.ones(clip.frames)
    for hit in hits:
        lift = np.minimum(lift, np.where(f <= hit, 1 - np.clip(1 - (hit - f) / LAND, 0, 1) ** 2, smooth(f, hit + HIT, hit + HIT + 6) * (hit != hits[-1])))
    pose = np.stack([toward(down[None], drawn, np.array([k]))[0] for k in lift])
    wrist = centre + spot + lift[:, None] * [.02 * mirror, height, -.06] - qrot(pose, touch)
    leave, back = smooth(f, first, first + RISE), smooth(f, hits[-1] + HIT, last)
    share, air = leave * (1 - back), 4 * (leave * (1 - leave) + back * (1 - back))           # of the strike, and 1 halfway between rim and strike, where the hand is open and clear of the rim
    held = np.where(f <= hits[-1], np.minimum(f, first), clip.frames - 1).astype(int)        # the place of the hand on the rim, before and after
    shoulder, elbows = clip.world_pos(upper), clip.world_pos(fore)
    length = np.linalg.norm(elbows - shoulder, axis=-1) + np.linalg.norm(clip.world_pos(hand) - elbows, axis=-1)
    aim = mix(clip.world_pos(hand)[held], wrist, share) + normal * .05 * air[:, None]
    aim = shoulder + (aim - shoulder) * np.minimum(1, .985 * length / np.linalg.norm(aim - shoulder, axis=-1))[:, None]
    bent = shoulder + elbow_direction(unit(aim - shoulder), np.full(clip.frames, np.radians(elbow)), side) * np.linalg.norm(elbows - shoulder, axis=-1, keepdims=True)
    grip = clip.world_rot(hand)[held]
    place_hand(clip, side, aim, np.stack([toward(a[None], b, np.array([k]))[0] for a, b, k in zip(grip, pose, share)]), mix(elbows[held], bent, share))
    for bone in JOINTS + ['thumb_01', 'thumb_02']:
        rest = np.array(clip.nodes[clip.index[bone + side]].get('rotation', (0, 0, 0, 1)), dtype=np.float64)
        closed = np.array(cup[bone + '.R']) * ([1, -1, -1, 1] if side == '.L' else 1)
        wanted = toward(rest[None], closed, np.array([.25 if kind == 'palm' else 1.]))[0]
        clip.R[bone + side] = toward(toward(clip.R[bone + side][held], wanted, share), rest, .6 * air)


def straighten(clip, side, first, last, most, lifts=False):
    """Keeps the bend of a wrist within its limit: the hand turns to the forearm, or the forearm (`lifts`) about the elbow to the hand."""
    upper, fore, hand = 'upper_arm' + side, 'forearm' + side, 'hand' + side
    last = clip.frames - 1 if last is None else last
    f = np.arange(clip.frames, dtype=np.float64)
    rest = np.array(clip.nodes[clip.index[hand]].get('rotation', (0, 0, 0, 1)), dtype=np.float64)
    along = unit(np.mean([clip.T[n + '_01' + side][0] for n in FINGERS], axis=0))
    was, now = np.repeat(qrot(rest[None], along), clip.frames, 0), qrot(clip.R[hand], along)
    bend, half = np.degrees(between(now, was)), most / 2
    kept = np.where(bend > half, half + half * np.tanh((bend - half) / half), bend)
    share = (smooth(f, first, first + EASE) if first > 0 else 1.) * (1 - smooth(f, last - EASE, last) if last < clip.frames - 1 else 1.)
    back = np.radians(bend - kept) * share
    if lifts:
        arm, elbow, grip = clip.world_rot(fore), clip.world_pos(fore), clip.world_rot(hand)
        lifted = qrot(turn(np.cross(qrot(arm, was), qrot(arm, now)), back), clip.world_pos(hand) - elbow)
        place_hand(clip, side, elbow + lifted, grip, elbow)
    else:
        clip.R[hand] = qcontinuous(qmul(turn(np.cross(now, was), back), clip.R[hand]))


def spin(clip, turns):
    """The half turns of a jump last as long as the feet are off the ground; arms and legs turn with the body instead of cutting through it."""
    f = np.arange(clip.frames, dtype=np.float64)
    limbs = [b for b in clip.bones if b.split('.')[0].split('_')[0] in ('clavicle', 'upper', 'forearm', 'hand', 'thigh', 'shin', 'foot', 'toe')]
    stand = np.repeat(clip.R['root'][:1], clip.frames, 0)
    old = qcontinuous(qmul(clip.R['root'], qconj(stand)))
    angle = np.unwrap(2 * np.arctan2(old[:, 1], old[:, 3]), period=4 * np.pi)
    new = np.full(clip.frames, angle[0])
    for first, last, before, after in turns:
        new += (angle[after] - angle[before]) * smooth(f, first, last)
        share = smooth(f, before, after)
        for bone in limbs:
            bridge = toward(np.repeat(clip.R[bone][before:before + 1], clip.frames, 0), clip.R[bone][after], share)
            inside = (f > before) & (f < after)
            clip.R[bone] = qcontinuous(np.where(inside[:, None], bridge, clip.R[bone]))
    clip.R['root'] = qcontinuous(qmul(turn(np.repeat([[0., 1., 0.]], clip.frames, 0), new), stand))
    # the feet turn only while they are in the air (`before` to `after`): the hips wind up over standing feet and come round over feet that have landed
    late = np.zeros(clip.frames)
    for first, last, before, after in turns:
        late += (angle[after] - angle[before]) * (smooth(f, before, after) - smooth(f, first, last))
    follow = turn(np.repeat([[0., 1., 0.]], clip.frames, 0), late)
    for side in ('.L', '.R'):
        leg = ('thigh' + side, 'shin' + side, 'foot' + side)
        hip, knee, ankle = (clip.world_pos(b) for b in leg)
        centre = clip.world_pos('root') * [1, 0, 1]
        wanted = centre + qrot(follow, ankle - centre)
        length = np.linalg.norm(knee - hip, axis=-1) + np.linalg.norm(ankle - knee, axis=-1)
        wanted = hip + (wanted - hip) * np.minimum(1, .9999 * length / np.linalg.norm(wanted - hip, axis=-1))[:, None]
        place_limb(clip, leg, wanted, qmul(follow, clip.world_rot(leg[2])), centre + qrot(turn(np.repeat([[0., 1., 0.]], clip.frames, 0), late / 2), knee - centre))


def start(clip, frames):
    """A loop leaves its first pose over `frames` frames."""
    share = smooth(np.arange(clip.frames, dtype=np.float64), 0, frames)
    for bone in clip.bones:
        if bone.split('_')[0] not in (*FINGERS, 'thumb'):
            clip.T[bone] = mix(np.repeat(clip.T[bone][:1], clip.frames, 0), clip.T[bone], share)
            clip.R[bone] = np.stack([toward(clip.R[bone][:1], r, np.array([k]))[0] for r, k in zip(clip.R[bone], share)])


def drape(clip, parts):
    """The parts of a coat hang down instead of standing off with the hips."""
    height = clip.world_pos('pelvis')[:, 1]
    low = smooth(height[0] - height, 0, CROUCH)
    for part, share in parts:
        for side in ('.L', '.R'):
            stand = np.array([[0., 0, 0, 1]])
            for bone in clip.chain(part + side):
                stand = qmul(stand, np.array([clip.nodes[clip.index[bone]].get('rotation', (0, 0, 0, 1))], dtype=np.float64))
            hangs, now = np.repeat(qrot(stand, [0., 1., 0.]), clip.frames, 0), qrot(clip.world_rot(part + side), [0., 1., 0.])
            rotate_world(clip, part + side, turn(np.cross(now, hangs), between(now, hangs) * share * low))


def braid_ways(clip, bones):
    """Mean direction of every bone of a braid in a clip: to the next bone, the last one goes on like the one before."""
    at = [clip.world_pos(b) for b in bones]
    ways = [unit((b - a).mean(0)) for a, b in zip(at, at[1:])]
    return ways + [qrot(clip.world_rot(bones[-1]).mean(0)[None], qrot(qconj(clip.world_rot(bones[-2])).mean(0)[None], ways[-1]))[0]]


def soften(q, width, loop):
    """Rounds a movement off over `width` frames (the deviation of a bell curve). A heavy braid follows a jerk of the head, its tip later than its root. A clip played once keeps its first and last pose."""
    n, reach = len(q), int(3 * width) + 1
    bell = np.exp(-.5 * (np.arange(-reach, reach + 1) / width) ** 2)
    at = np.arange(-reach, n + reach)
    padded = q[at % (n - 1) if loop else np.clip(at, 0, n - 1)]
    padded = padded * np.where(np.sum(padded * q[:1], axis=1, keepdims=True) < 0, -1, 1)
    round_ = np.stack([np.convolve(padded[:, i], bell / bell.sum(), 'valid') for i in range(4)], 1)
    if loop:
        return unit(round_)
    f, edge = np.arange(n, dtype=np.float64), min(2 * width, (n - 1) / 2)
    return toward(toward(unit(round_), q[0], 1 - smooth(f, 0, edge)), q[-1], smooth(f, n - 1 - edge, n - 1))


def stream(clip, ways, braid, waves, swing, wind, loop):
    """A braid flies behind the head. Each bone is turned as a whole, so the movement the package gave it goes on."""
    bones, below, play, out = braid
    share = np.linspace(0, 1, clip.frames)
    blow = np.full(clip.frames, float(wind[0][1]))
    for (a, _), (b, strength) in zip(wind, wind[1:]):
        blow += (strength - blow) * smooth(share, a, b)
    aside = np.radians(out - swing * (share if clip.frames < 30 and waves == 0 else 1))
    wanted = []
    for k, bone in enumerate(bones):
        beat = 2 * np.pi * (waves * share - .16 * k)
        fall = np.radians(90 - (90 - below[k]) * blow + play[k] * np.sin(beat))
        way = aside + np.radians(.8 * play[k] * np.sin(beat + 1.9))
        aim = np.stack([-np.sin(way) * np.cos(fall), -np.sin(fall), -np.cos(way) * np.cos(fall)], 1)
        was = np.repeat(ways[k][None], clip.frames, 0)
        wanted.append(soften(qcontinuous(qmul(turn(np.cross(was, aim), between(was, aim)), clip.world_rot(bone))), 1.4 + .7 * k, loop))
    for bone, rotation in zip(bones, wanted):
        clip.R[bone] = qcontinuous(qmul(qconj(clip.parent_world_rot(bone)), rotation))


def repair(driver, clips, kart_mesh, kart_clips, targets, cup):
    """Rewrites the clips of one driver that are named above. Returns their names."""
    changed = {}
    get = lambda name: changed.setdefault(name, Clip(clips / (name + '.glb')))
    if driver in STRIKES:
        clip, idle = get('seated_frustration'), Clip(clips / 'drive_idle.glb')
        kart = Clip(kart_clips / 'seated_frustration.glb', clip.times)
        for side in ('.L', '.R'):
            if side in STRIKES[driver][0]:
                strike(clip, kart, idle, rim(Source(kart_mesh)), cup, side, driver)
    if driver in SPINS:
        spin(get('victory_jubilation'), SPINS[driver])
    for (who, name), stretches in WRISTS.items():
        if who == driver:
            for stretch in stretches:
                straighten(get(name), *stretch)
    for (who, name), parts in COATS.items():
        if who == driver:
            drape(get(name), parts)
    for (who, name), frames in STARTS.items():
        if who == driver:
            start(get(name), frames)
    if driver in BRAIDS:
        ways = braid_ways(Clip(clips / 'drive_idle.glb'), BRAIDS[driver][0])
        for name, (waves, swing, wind) in WIND.items():
            stream(get(name), ways, BRAIDS[driver], waves, swing, wind, name in LOOPS)
    for name, clip in changed.items():
        write_clip(clips / (name + '.glb'), clip, targets)
    return sorted(changed)


def correct(driver, clips, kart_mesh, kart_clips, targets):
    """The new grip and after it the gestures, for one driver. Returns what the manifest notes about both."""
    grip = steering_grip.correct(driver, clips, kart_mesh, kart_clips, targets)
    return grip, repair(driver, clips, kart_mesh, kart_clips, targets, grip['cup'])
