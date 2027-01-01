"""The champion and the trophy (docs/trophies.md): the trophy stands on the open hand. Called by reaction_clips.py, no command of its own.

`open_hand` finds the point of the hand on which it stands (`trophy_hand` in game/content/racers.json) and opens the fingers, `trophy_clips` makes the two clips from the driver's own
`standing_idle`: the open hand waits at the side (`trophy_raise`, 5.97 s), the trophy lands in it, the arm carries it round the shoulder up beside the head, palm up all the time;
`trophy_hold` keeps it there. The trophy itself is moved by game/ui/presentation/driver_preview.lua, which knows the same size and the same moments."""
import math

import numpy as np

from reaction_clips import FPS, Clip, add_face, between, place_hand, qconj, qcontinuous, qmul, qrot, rotate_world, smooth, toward, turn
from steering_grip import FINGERS, hand_frame, shortest, twist, unit

RAISE_FRAMES, ARM = 180, ('clavicle.R', 'upper_arm.R', 'forearm.R', 'hand.R')
HELD = 1.2                                        # size of the trophy in the hand (driver_preview.lua)
FOOT, UNDER = .074 * HELD, .12 * HELD             # metres: radius of the foot, and its underside below the origin of the model
READY, LANDS, LIFT, UP = .85, 1.05, 1.30, 3.10     # seconds: the open hand waits at the side, the trophy lands in it, goes up, is up
THICK = .012                                       # half a finger
DIP, CLAVICLE = .035, 14                          # metres the hand gives way under the weight; degrees the shoulder comes up with the arm
# where the wrist is, seen from the shoulder: direction (right, up, forward) and share of the arm's length
WAIT, RAISED = ((.92, -.42, .22), .84), ((.74, .78, .10), .95)
WAIT_ELBOW, RAISED_ELBOW = (.30, -1, -.35), (.10, -.55, .80)
LIFTS = {                                         # what a driver does differently; `stand`: metres from the wrist to the middle of the foot, past a wide cuff or studs
    'mika_blaze': {'raised': ((.74, .74, .35), .94)},                                                          # further forward: the ponytail hangs on this side
    'zoe_volt': {'wait': ((.97, -.36, .10), .86)},                                                             # further out: the hair
    'nia_solara': {'stand': .120},
    'rhythm_kaur': {'stand': .110},
    'jax_monroe': {'stand': .145},
}
ELBOW = 130                                       # degrees of elbow for the full corrective shape `corr_elbow_R`: the delivered clips follow this line


def open_hand(mesh, clip, driver):
    """{'rest': the point of the right hand on which the trophy stands, in the space of the hand, 'fingers': rotations of the joints that carry it}. `mesh` the driver, `clip` any clip of it."""
    joints = [mesh.names[j] for j in mesh.doc['skins'][0]['joints']]
    bind = dict(zip(joints, mesh.read(mesh.doc['skins'][0]['inverseBindMatrices']).astype(float).reshape(-1, 4, 4).transpose(0, 2, 1)))
    own = {}                                       # the corners that follow a bone most, in the space of that bone
    for m in mesh.doc['meshes']:
        for p in m['primitives']:
            a = p['attributes']
            v, main = mesh.read(a['POSITION']).astype(float), mesh.read(a['JOINTS_0'])[np.arange(mesh.doc['accessors'][a['POSITION']]['count']), mesh.read(a['WEIGHTS_0']).argmax(1)]
            for k in np.unique(main):
                own.setdefault(joints[k], []).append(v[main == k] @ bind[joints[k]][:3, :3].T + bind[joints[k]][:3, 3])
    own = {b: np.concatenate(v) for b, v in own.items()}
    into = qconj(clip.world_rot('hand.R'))[:1]
    at = {f: qrot(into, (clip.world_pos(f + '_01.R') - clip.world_pos('hand.R'))[:1])[0] for f in ('thumb', *FINGERS)}
    _, _, palm = hand_frame(clip, '.R')
    ahead = np.array([0., 1, 0]); palm = unit(palm - ahead * (palm @ ahead)); row = np.cross(ahead, palm); row = row * np.sign(row @ at['thumb'])
    knuckles = np.mean([at[f] for f in FINGERS], axis=0)
    one = np.mean([np.linalg.norm(clip.T[f + '_02.R'][0]) for f in FINGERS]); two = np.mean([own[f + '_02.R'][:, 1].max() for f in FINGERS])
    top = np.quantile(own['hand.R'] @ palm, .97)            # the palm, without a single corner that sticks out
    lift = math.asin(np.clip((top - knuckles @ palm - THICK) / (one + two), -.3, .6))
    end = knuckles @ ahead + (one + two) * math.cos(lift)
    rest = ahead * max(end * .52, LIFTS.get(driver, {}).get('stand', FOOT)) + palm * top + row * (knuckles @ row) * .6
    along = {**{f: ahead * math.cos(lift) + palm * math.sin(lift) for f in FINGERS}, 'thumb': unit(ahead * .62 + row * .78 + palm * .05)}
    turned, fingers = {}, {}
    for finger, direction in along.items():
        before = None
        for joint in ('_01', '_02'):
            b = finger + joint + '.R'
            now = qmul(into, clip.world_rot(b)[:1])[0]
            new = qmul(shortest(qrot(now[None], [0., 1, 0])[0], direction)[None], now[None])[0]
            fingers[b] = (new if before is None else qmul(qconj(before[None]), new[None])[0]).tolist()
            before = new
    return {'rest': [round(float(v), 4) for v in rest], 'fingers': fingers}


def carry(clip, t, wait, raised):
    """Arm and hand of every frame as if the trophy stood on the hand all the time: {bone: (F,4)}. `clip` is changed."""
    k = smooth(t, LIFT, UP)
    rotate_world(clip, 'clavicle.R', turn(np.repeat([[0., 0, 1]], clip.frames, 0), -np.radians(CLAVICLE) * k))
    side = np.array([-1., 1, 1])
    shoulder, elbow, wrist = (clip.world_pos(b) for b in ('upper_arm.R', 'forearm.R', 'hand.R'))
    length = np.linalg.norm(elbow - shoulder, axis=1).mean() + np.linalg.norm(wrist - elbow, axis=1).mean()
    a, b = (unit(np.array(v[0]) * side) for v in (wait, raised))
    angle = math.acos(np.clip(a @ b, -1, 1))
    way = (np.sin((1 - k) * angle)[:, None] * a + np.sin(k * angle)[:, None] * b) / math.sin(angle)           # round the shoulder, not through it
    target = shoulder + way * (length * (wait[1] + (raised[1] - wait[1]) * k))[:, None]
    give = np.clip((t - LANDS) / .45, 0, 1)
    target[:, 1] -= DIP * np.sin(np.pi * give ** .6) ** 2
    pole = shoulder + unit(np.array(WAIT_ELBOW) * side) * (1 - k)[:, None] * length + unit(np.array(RAISED_ELBOW) * side) * k[:, None] * length
    _, _, palm = hand_frame(clip, '.R')
    ahead = np.array([0., 1, 0]); palm = unit(palm - ahead * (palm @ ahead)); own = np.stack([ahead, palm, np.cross(ahead, palm)], axis=1)
    place_hand(clip, '.R', target, clip.world_rot('hand.R'), pole)
    fore = clip.world_pos('hand.R') - clip.world_pos('forearm.R')
    flat = unit(fore * [1, 0, 1]); up = np.repeat([[0., 1, 0]], clip.frames, 0)
    grip = quaternion(np.stack([flat, up, np.cross(flat, up)], axis=2) @ own.T)
    place_hand(clip, '.R', target, grip, pole)
    rolled, axis = twist(clip, '.R')                                                                         # the forearm takes its share of the turn of the hand
    rolled = np.unwrap(rolled); rolled -= 2 * np.pi * np.round(rolled[-1] / (2 * np.pi))
    clip.R['forearm.R'] = qcontinuous(qmul(clip.R['forearm.R'], turn(axis, rolled * .75)))
    clip.R['hand.R'] = qcontinuous(qmul(qconj(clip.parent_world_rot('hand.R')), grip))
    return {bone: clip.R[bone].copy() for bone in ARM}


def quaternion(m):
    """(F,3,3) -> (F,4) x y z w."""
    out = np.zeros((len(m), 4))
    for i, r in enumerate(m):
        k = np.array([[r[0, 0] - r[1, 1] - r[2, 2], 0, 0, 0], [r[0, 1] + r[1, 0], r[1, 1] - r[0, 0] - r[2, 2], 0, 0], [r[0, 2] + r[2, 0], r[1, 2] + r[2, 1], r[2, 2] - r[0, 0] - r[1, 1], 0], [r[2, 1] - r[1, 2], r[0, 2] - r[2, 0], r[1, 0] - r[0, 1], r[0, 0] + r[1, 1] + r[2, 2]]]) / 3
        out[i] = np.linalg.eigh(k)[1][:, -1]
    return qcontinuous(out)


def trophy_clips(folder, targets, hand, driver):
    """{'trophy_raise': clip, 'trophy_hold': clip}; `hand` from `open_hand`."""
    standing = Clip(folder / 'standing_idle.glb')
    raised = standing.cyclic(RAISE_FRAMES)
    # the loop goes on where the raise ends, for one full turn of the idle
    start = (RAISE_FRAMES - 1) / FPS
    count = int(math.floor(standing.length * FPS + 1e-4)) + 1
    grid = np.arange(count) / FPS
    if standing.length - grid[-1] > 1e-4:
        grid = np.append(grid, standing.length)
    hold = standing.cyclic(count)
    hold.resample((start + grid) % standing.length)
    hold.times = grid
    entry = LIFTS.get(driver, {})
    for clip, t in ((raised, raised.times), (hold, start + grid)):
        before = {bone: clip.R[bone].copy() for bone in ARM}
        held = carry(clip, t, entry.get('wait', WAIT), entry.get('raised', RAISED))
        k = smooth(t, .05, READY)
        for bone in ARM:
            clip.R[bone] = toward(before[bone], held[bone], k)
        for bone, turned in hand['fingers'].items():
            clip.R[bone] = toward(clip.R[bone], np.array(turned), smooth(t, .1, READY))
        if 'corr_elbow_R' in targets:
            elbow = np.degrees(between(clip.world_pos('forearm.R') - clip.world_pos('upper_arm.R'), clip.world_pos('hand.R') - clip.world_pos('forearm.R')))
            row = targets.index('corr_elbow_R')
            clip.W[:, row] += (elbow / ELBOW - clip.W[:, row]) * k
        joy = smooth(t, 1.2, 2.8)
        add_face(clip, targets, 'smile', .8 * joy)
        add_face(clip, targets, 'eyes_happy', .45 * joy)
    return {'trophy_raise': raised, 'trophy_hold': hold}
