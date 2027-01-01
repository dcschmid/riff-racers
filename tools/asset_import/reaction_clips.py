#!/usr/bin/env python3
"""Clips derived from each driver's OWN approved clips (docs/character-reactions.md, docs/forma-racers.md).

Defold 1.14.1 plays exactly one model animation per model component, so a reaction cannot be layered on top of a driving clip at run time.
The reaction therefore ships as a pre-combined clip: the driver's `drive_idle` (seated, hands on the wheel) or `standing_idle` (podium) with a
short, eased overlay on the head, neck, chest and spine and on the face (the morph weights of brows, eyelids and mouth). In the seat the arms make up for the
turned chest, so both hands stay on the steering wheel exactly where `drive_idle` has them. Nothing else is touched: fingers, legs and pelvis (standing: the arms
too) are sampled from the base clip, the skeleton nodes are copied unchanged, so every clip passes
`art_quality.check_driver_clips` and the engine blends it with the other clips of the same rig.

Every gesture starts and ends at zero overlay, so the first frame is the base pose and the last frame is the base pose again.
The numbers per driver live in game/content/foundation/reactions.json (`profiles.<id>.style`, `profiles.<id>.idle`): amplitude, snap (how fast the
gesture bites), head-tilt habit, chest involvement, brow/mouth/eye emphasis and which brow lifts. The same file drives the run-time choice.

The champion's trophy lift (`trophy_raise`, `trophy_hold`) is derived the same way: `standing_idle` with the right arm brought into the driver's own hero pose
from `victory_podium`, the hand closed like the package's own fist (`grip.cup` in
`assets/forma-racers.json`, not the new grip on the wheel), and a smile.

    python3 tools/asset_import/forma_racers.py     # first: writes the approved clips
    python3 tools/asset_import/reaction_clips.py [--driver mika_blaze]

No Blender needed. Deterministic: the same inputs give byte-identical files.
"""
import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import forma_racers  # noqa: E402
from forma_racers import FPS, REST, Source, sample  # noqa: E402

DATA = ROOT / 'game/content/foundation/reactions.json'
TARGETS = ROOT / 'assets/forma-racers.json'

# ----------------------------------------------------------------------------------------------------------------------------------------------
# quaternions (x, y, z, w), arrays of shape (F, 4)


def qmul(a, b):
    x1, y1, z1, w1 = a[..., 0], a[..., 1], a[..., 2], a[..., 3]
    x2, y2, z2, w2 = b[..., 0], b[..., 1], b[..., 2], b[..., 3]
    return np.stack([w1 * x2 + x1 * w2 + y1 * z2 - z1 * y2, w1 * y2 - x1 * z2 + y1 * w2 + z1 * x2,
                     w1 * z2 + x1 * y2 - y1 * x2 + z1 * w2, w1 * w2 - x1 * x2 - y1 * y2 - z1 * z2], axis=-1)


def qconj(a):
    return a * np.array([-1.0, -1.0, -1.0, 1.0])


def qaxis(axis, degrees):
    """Rotation of `degrees` (array (F,) or scalar) about the unit vector `axis`."""
    half = np.radians(degrees) / 2.0
    axis = np.asarray(axis, dtype=np.float64)
    s = np.sin(half)
    return np.stack([axis[0] * s, axis[1] * s, axis[2] * s, np.cos(half)], axis=-1)


def qrot(q, v):
    """Rotate vectors v (F,3) or (3,) by quaternions q (F,4)."""
    v = np.broadcast_to(np.asarray(v, dtype=np.float64), q.shape[:-1] + (3,))
    vq = np.concatenate([v, np.zeros(q.shape[:-1] + (1,))], axis=-1)
    return qmul(qmul(q, vq), qconj(q))[..., :3]


def qcontinuous(q):
    q = q.copy()
    for i in range(1, len(q)):
        if np.dot(q[i], q[i - 1]) < 0:
            q[i] = -q[i]
    return q / np.linalg.norm(q, axis=-1, keepdims=True)


# ----------------------------------------------------------------------------------------------------------------------------------------------
# reading and writing

class Clip:
    """One clip as full arrays per joint: T, R, S (F,3 / F,4) for every bone and W (F, targets) for the face, at `times`."""
    def __init__(self, path, times=None):
        src = Source(path)
        self.src, self.nodes, self.names, self.index, self.parent = src, src.nodes, src.names, src.index, src.parent
        a = src.doc['animations'][0]
        self.length = float(max(src.read(k['input'])[-1, 0] for k in a['samplers']))
        self.source_times = max((src.read(k['input'])[:, 0] for k in a['samplers']), key=len).astype(np.float64)
        self.tracks = {}
        for c in a['channels']:
            k = a['samplers'][c['sampler']]
            t, v = src.read(k['input'])[:, 0].astype(np.float64), src.read(k['output'])
            path_name = c['target']['path']
            self.tracks[(self.names[c['target']['node']], path_name)] = (t, v.reshape(len(t), -1))
        self.bones = [n['name'] for n in self.nodes if 'mesh' not in n and n['name'] != 'driver']
        self.resample(self.source_times if times is None else times)

    def resample(self, times):
        """Values at `times` seconds, walking the base loop (its last key repeats the first)."""
        self.times = np.asarray(times, dtype=np.float64)
        self.frames = len(self.times)
        at = np.where(self.times > self.length + 1e-6, self.times % self.length, self.times)
        self.T, self.R, self.S = {}, {}, {}
        for kind, out in (('translation', self.T), ('rotation', self.R), ('scale', self.S)):
            for bone in self.bones:
                track = self.tracks.get((bone, kind))
                if track:
                    out[bone] = sample(track[0], track[1], at, kind == 'rotation')
                else:
                    out[bone] = np.repeat(np.array([self.nodes[self.index[bone]].get(kind, REST[kind])], dtype=np.float64), self.frames, 0)
        face = self.tracks.get(('face', 'weights'))
        self.W = sample(face[0], face[1], at, False) if face else None
        return self

    def cyclic(self, frames, start=0.0):
        """A copy with `frames` samples at 30 fps, walking the base loop from `start` seconds."""
        out = object.__new__(Clip)
        out.__dict__.update(self.__dict__)
        out.resample(start + np.arange(frames) / FPS)
        out.times = np.arange(frames) / FPS
        return out

    def chain(self, name):
        chain, i = [], self.index[name]
        while i is not None:
            if self.names[i] in self.R:
                chain.append(self.names[i])
            i = self.parent.get(i)
        return chain[::-1]

    # forward kinematics on rotations only (scales of the rigs are 1)
    def world_rot(self, name):
        q = np.repeat(np.array([[0, 0, 0, 1.0]]), self.frames, 0)
        for bone in self.chain(name):
            q = qmul(q, self.R[bone])
        return q

    def world_pos(self, name):
        q, p = np.repeat(np.array([[0, 0, 0, 1.0]]), self.frames, 0), np.zeros((self.frames, 3))
        for bone in self.chain(name):
            p = p + qrot(q, self.T[bone])
            q = qmul(q, self.R[bone])
        return p

    def parent_world_rot(self, name):
        chain = self.chain(name)
        return self.world_rot(chain[-2]) if len(chain) > 1 else np.repeat(np.array([[0, 0, 0, 1.0]]), self.frames, 0)


def write_clip(path, clip, targets):
    motion = {(clip.index[b], kind): values[b] for kind, values in (('translation', clip.T), ('rotation', clip.R), ('scale', clip.S)) for b in clip.bones}
    motion[(clip.index['face'], 'weights')] = clip.W
    needed = {(clip.index[b], kind) for b, kind in clip.tracks if kind != 'weights' and b in clip.bones}         # every clip of the driver carries the tracks its base loop carries
    forma_racers.write_clip(Path(path), clip.nodes, motion, clip.times, targets, needed)


# ----------------------------------------------------------------------------------------------------------------------------------------------
# envelopes: eased piecewise curves over u in 0..1

def curve(keys, frames, snap):
    """Value per frame of keys [(u, value), ...]; `snap` 0 = smooth S-curves, 1 = a fast attack with a soft landing."""
    u = np.arange(frames) / (frames - 1)
    ku = np.array([k[0] for k in keys])
    kv = np.array([k[1] for k in keys], dtype=np.float64)
    seg = np.clip(np.searchsorted(ku, u, side='right') - 1, 0, len(keys) - 2)
    t = np.clip((u - ku[seg]) / np.maximum(ku[seg + 1] - ku[seg], 1e-9), 0, 1)
    smooth = t * t * (3 - 2 * t)
    attack = 1 - (1 - t) ** 2.2
    k = (1 - snap) * smooth + snap * attack
    return kv[seg] + (kv[seg + 1] - kv[seg]) * k


def bell(frames):
    u = np.arange(frames) / (frames - 1)
    return np.sin(np.pi * u) ** 1.5


# gesture tables: channel -> keys.  Rotations in degrees: yaw + = toward the driver's left, pitch + = chin down, roll_left + = head tops toward the
# left shoulder.  Face values: brow_up/asym in metres, brow_anger in degrees (+ = inner ends down), eye_open/smile/frown/open are unit amounts.
def gesture(kind, standing, side):
    s = 1.0 if side == 'left' else -1.0
    big = 1.18 if standing else 1.0
    if kind == 'gaze':
        return {'head_yaw': [(0, 0), (.20, 30 * big * s), (.68, 30 * big * s), (1, 0)],
                'neck_yaw': [(0, 0), (.20, 10 * big * s), (.68, 10 * big * s), (1, 0)],
                'chest_yaw': [(0, 0), (.24, (5 + 4 * standing) * s), (.66, (5 + 4 * standing) * s), (1, 0)],
                'spine_yaw': [(0, 0), (.26, 4.0 * standing * s), (.64, 4.0 * standing * s), (1, 0)],
                'head_pitch': [(0, 0), (.20, 2), (.68, 2), (1, 0)],
                'head_roll_left': [(0, 0), (.26, 3 * s), (.68, 3 * s), (1, 0)],
                'brow_up': [(0, 0), (.20, .003), (.68, .003), (1, 0)]}
    if kind == 'nod':
        return {'head_pitch': [(0, 0), (.16, 10 * big), (.32, 1.5), (.54, 8 * big), (.76, .5), (1, 0)],
                'neck_pitch': [(0, 0), (.16, 3.5), (.32, .5), (.54, 3), (.76, 0), (1, 0)],
                'chest_pitch': [(0, 0), (.20, 2 + 2 * standing), (.60, 1.5 + 2 * standing), (1, 0)],
                'brow_up': [(0, 0), (.20, .004), (.60, .003), (1, 0)],
                'smile': [(0, 0), (.20, .30), (.70, .25), (1, 0)]}
    if kind == 'shake':
        return {'head_yaw': [(0, 0), (.12, 15), (.27, -17), (.43, 12), (.58, -8), (.74, 3), (1, 0)],
                'neck_yaw': [(0, 0), (.12, 5), (.27, -6), (.43, 4), (.58, -3), (.74, 1), (1, 0)],
                'chest_yaw': [(0, 0), (.12, 2), (.27, -2.5), (.43, 1.5), (.58, -1), (1, 0)],
                'head_pitch': [(0, 0), (.14, 6), (.70, 6), (1, 0)],
                'head_roll_left': [(0, 0), (.14, -2), (.70, -2), (1, 0)],
                'brow_anger': [(0, 0), (.12, 12), (.70, 12), (1, 0)],
                'brow_up': [(0, 0), (.12, -.003), (.70, -.003), (1, 0)],
                'eye_open': [(0, 0), (.12, -.14), (.70, -.14), (1, 0)],
                'frown': [(0, 0), (.12, .9), (.72, .9), (1, 0)]}
    if kind == 'surprise':
        return {'head_pitch': [(0, 0), (.09, -5.5), (.52, -4.5), (1, 0)],
                'neck_pitch': [(0, 0), (.09, -2), (.52, -1.5), (1, 0)],
                'chest_pitch': [(0, 0), (.10, -1.5), (.50, -1), (1, 0)],
                'head_yaw': [(0, 0), (.08, 3 * s), (.50, 1.5 * s), (1, 0)],
                'brow_up': [(0, 0), (.08, .017), (.55, .014), (1, 0)],
                'eye_open': [(0, 0), (.08, .30), (.55, .24), (1, 0)],
                'open': [(0, 0), (.10, .8), (.55, .62), (1, 0)]}
    if kind == 'confident':
        return {'head_pitch': [(0, 0), (.26, -3.5), (.78, -3.5), (1, 0)],
                'head_roll_left': [(0, 0), (.26, 5), (.78, 5), (1, 0)],
                'head_yaw': [(0, 0), (.26, 5), (.78, 5), (1, 0)],
                'neck_pitch': [(0, 0), (.26, -1.5), (.78, -1.5), (1, 0)],
                'chest_pitch': [(0, 0), (.30, -1.8 - 1.4 * standing), (.78, -1.8 - 1.4 * standing), (1, 0)],
                'smile': [(0, 0), (.24, 1.0), (.78, .9), (1, 0)],
                'brow_up': [(0, 0), (.24, .004), (.78, .004), (1, 0)],
                'brow_asym': [(0, 0), (.24, .007), (.78, .007), (1, 0)],
                'eye_open': [(0, 0), (.24, -.06), (.78, -.06), (1, 0)]}
    if kind == 'disappointed':
        return {'head_pitch': [(0, 0), (.30, 12 * big), (.72, 12 * big), (1, 0)],
                'neck_pitch': [(0, 0), (.30, 4), (.72, 4), (1, 0)],
                'chest_pitch': [(0, 0), (.32, 3 + 3 * standing), (.72, 3 + 3 * standing), (1, 0)],
                'spine_pitch': [(0, 0), (.34, 1.5 + 2 * standing), (.72, 1.5 + 2 * standing), (1, 0)],
                'head_yaw': [(0, 0), (.35, -6), (.52, 5), (.72, -3), (1, 0)],
                'brow_anger': [(0, 0), (.30, -10), (.72, -10), (1, 0)],
                'brow_up': [(0, 0), (.30, -.002), (.72, -.002), (1, 0)],
                'frown': [(0, 0), (.30, 1.0), (.72, 1.0), (1, 0)],
                'eye_open': [(0, 0), (.30, -.10), (.72, -.10), (1, 0)],
                'open': [(0, 0), (.30, .15), (.55, .25), (.72, .1), (1, 0)]}
    raise KeyError(kind)


# periodic overlays of the personal select-screen idle: channel -> (amplitude degrees, whole cycles per loop, phase 0..1)
IDLES = {
    'sway': {'chest_roll_left': (2.0, 1, 0), 'head_roll_left': (-1.5, 1, .15), 'head_yaw': (4.0, 1, .25), 'chest_yaw': (2.0, 1, 0)},
    'scan': {'head_yaw': (14.0, 1, 0), 'neck_yaw': (4.0, 1, 0), 'head_pitch': (2.0, 2, .3)},
    'relax': {'chest_pitch': (1.5, 1, .2), 'head_roll_left': (3.0, 1, .5), 'head_yaw': (3.0, 1, 0)},
    'groove': {'chest_roll_left': (3.0, 2, 0), 'head_roll_left': (-2.5, 2, .25), 'head_pitch': (2.5, 2, .5), 'chest_yaw': (3.0, 1, 0)},
    'bounce': {'spine_pitch': (1.6, 4, 0), 'head_pitch': (3.0, 4, .25), 'chest_roll_left': (2.0, 2, 0), 'head_yaw': (3.0, 1, .5)},
    'elegant': {'chest_yaw': (4.0, 1, 0), 'head_yaw': (-6.0, 1, .1), 'head_roll_left': (2.5, 1, .3), 'chest_pitch': (-1.5, 1, 0)},
    'breathe': {'chest_pitch': (.8, 1, 0), 'head_pitch': (.8, 1, .2)},
    'steady': {'head_pitch': (2.5, 2, 0), 'chest_pitch': (1.0, 2, .1)},
}


def periodic(spec, u, amp, slouch=0.0):
    """`u` runs from 0 to 1 over the loop: the last sample closes it (same value as the first)."""
    out = {}
    for channel, (a, k, phase) in spec.items():
        out[channel] = a * amp * np.sin(2 * np.pi * (u * k + phase)) - a * amp * math.sin(2 * math.pi * phase)   # starts and ends at zero
    if slouch:
        out['chest_pitch'] = out.get('chest_pitch', 0) + 2.5 * slouch
        out['head_pitch'] = out.get('head_pitch', 0) - 1.5 * slouch
    return out


# ----------------------------------------------------------------------------------------------------------------------------------------------
# applying an overlay to a rig

class Axes:
    """The driver's own axes: every rig of the roster faces +Z, so its left is +X."""
    def __init__(self, _clip=None):
        self.up, self.fwd = np.array([0.0, 1.0, 0.0]), np.array([0.0, 0.0, 1.0])
        self.left = np.cross(self.up, self.fwd)


def rotate_world(clip, name, delta):
    """Apply a world-space rotation (F,4) to a joint about its own head: L' = P^-1 * D * P * L."""
    p = clip.parent_world_rot(name)
    clip.R[name] = qcontinuous(qmul(qmul(qmul(qconj(p), delta), p), clip.R[name]))


def rot3(axes, yaw=0.0, pitch=0.0, roll_left=0.0):
    """World rotation from driver-axis angles in degrees (arrays or scalars)."""
    q = qaxis(axes.up, yaw)                       # + yaw turns forward toward left
    q = qmul(q, qaxis(axes.left, pitch))          # + pitch tips the nose down
    q = qmul(q, qaxis(axes.fwd, -roll_left))      # + roll_left tips the top to the left shoulder
    return q


def turn(axis, angle):
    """Rotation by `angle` (F,) radians about the axes (F,3)."""
    axis = axis / np.maximum(np.linalg.norm(axis, axis=-1, keepdims=True), 1e-9)
    return np.concatenate([axis * np.sin(angle / 2)[:, None], np.cos(angle / 2)[:, None]], axis=-1)


def between(a, b):
    """Angle (F,) in radians between the vectors a and b (F,3)."""
    return np.arctan2(np.linalg.norm(np.cross(a, b), axis=-1), np.sum(a * b, axis=-1))


def place_hand(clip, side, wrist, grip, elbow):
    """Brings the hand of one arm to the place `wrist` (F,3) and the world rotation `grip` (F,4). The fingers follow the hand."""
    place_limb(clip, ('upper_arm' + side, 'forearm' + side, 'hand' + side), wrist, grip, elbow)


def place_limb(clip, bones, wrist, grip, elbow):
    """The same for any limb of three bones (arm or leg): the elbow bends to the new distance, the upper arm swings the wrist onto its place with the elbow as close as
    possible to the point `elbow`."""
    upper, fore, hand = bones
    shoulder, joint, now = clip.world_pos(upper), clip.world_pos(fore), clip.world_pos(hand)
    a, b, reach = (np.linalg.norm(v, axis=-1) for v in (joint - shoulder, now - joint, wrist - shoulder))
    if np.any(reach > a + b) or np.any(reach < np.abs(a - b)):
        raise ValueError(f'the limb is too short to get there: {upper}, {max((reach - a - b).max(), (np.abs(a - b) - reach).max()) * 1000:.0f} mm')
    bend = np.pi - np.arccos(np.clip((a * a + b * b - reach * reach) / (2 * a * b), -1, 1))      # 0 = a straight arm
    rotate_world(clip, fore, turn(np.cross(joint - shoulder, now - joint), bend - between(joint - shoulder, now - joint)))
    now = clip.world_pos(hand)
    rotate_world(clip, upper, turn(np.cross(now - shoulder, wrist - shoulder), between(now - shoulder, wrist - shoulder)))
    line = (wrist - shoulder) / reach[:, None]                                                    # the elbow may still turn about the line shoulder - wrist
    off = [v - np.sum(v * line, axis=-1, keepdims=True) * line for v in (clip.world_pos(fore) - shoulder, elbow - shoulder)]
    rotate_world(clip, upper, turn(line, between(*off) * np.sign(np.sum(np.cross(*off) * line, axis=-1))))
    clip.R[hand] = qcontinuous(qmul(qconj(clip.parent_world_rot(hand)), grip))


def hold_hands(clip, base):
    """Brings both hands back to where `base` has them after spine and chest have turned, with the elbows as close as possible to where they were."""
    for side in ('.L', '.R'):
        place_hand(clip, side, base.world_pos('hand' + side), base.world_rot('hand' + side), base.world_pos('forearm' + side))


def add_face(clip, targets, name, value):
    clip.W[:, targets.index(name)] = np.clip(clip.W[:, targets.index(name)] + value, 0, 1)


def apply_overlay(clip, axes, ch, style, targets, frames):
    """ch: channel -> array (F,). Order chest -> neck -> head -> face so each child sees the moved parent."""
    amp, chest_k = style['amp'], style['chest']
    zero = np.zeros(frames)

    def get(name):
        return ch.get(name, zero)

    for joint in ('spine', 'chest'):
        rotate_world(clip, joint, rot3(axes, get(f'{joint}_yaw') * amp * chest_k, get(f'{joint}_pitch') * amp * chest_k, get(f'{joint}_roll_left') * amp * chest_k))
    for joint in ('neck', 'head'):
        roll = get(f'{joint}_roll_left') * amp
        if joint == 'head':
            roll = roll + style['tilt'] * bell(frames) * (1 if 'head_roll_left' in ch or 'head_yaw' in ch else 0) * .6
        rotate_world(clip, joint, rot3(axes, get(f'{joint}_yaw') * amp, get(f'{joint}_pitch') * amp, roll))
    # The face: the gesture tables speak in metres and degrees of a brow, the drivers in morph weights (0..1); a full brow lift is about 15 mm.
    b, m, e = style['brow'], style['mouth'], style['eyes']
    lift, anger, asym = get('brow_up') * b, get('brow_anger') * b, get('brow_asym') * b * style['asym']
    for side, extra in (('L', np.maximum(asym, 0)), ('R', np.maximum(-asym, 0))):
        add_face(clip, targets, 'brow_up_' + side, np.maximum(lift + extra, 0) / .015)
        add_face(clip, targets, 'brow_down_' + side, np.maximum(-lift, 0) / .006)
    add_face(clip, targets, 'brow_angry', np.maximum(anger, 0) / 14)
    add_face(clip, targets, 'brow_sad', np.maximum(-anger, 0) / 12)
    eyes = get('eye_open') * e
    add_face(clip, targets, 'eyes_wide', np.maximum(eyes, 0) / .32)
    add_face(clip, targets, 'eyes_squint', np.maximum(-eyes, 0) / .25)
    add_face(clip, targets, 'smile', get('smile') * m * .85)
    add_face(clip, targets, 'frown', get('frown') * m * .8)
    add_face(clip, targets, 'mouth_open', get('open') * m * .6)


# ----------------------------------------------------------------------------------------------------------------------------------------------
# the champion's trophy

RAISE_FRAMES, ARM = 180, ('clavicle.R', 'upper_arm.R', 'forearm.R', 'hand.R')
LIFT_OUTWARD = .30                                # how far the straightened arm leans out, per unit up
HAND_ABOVE_HEAD = .16                             # metres the raised hand stands above the head joint
HAND_BESIDE_HEAD = .22                            # and beside it, so the forearm leaves the face free
LIFTS = {                                         # a driver whose arm needs more: (outward lean, distance beside the head, by way of this direction from the shoulder (left, up, forward) or None)
    'tex_rivers': (.75, .42, (-.95, -.1, .3)),    # round the brim of the hat and past it
    'jax_monroe': (LIFT_OUTWARD, HAND_BESIDE_HEAD, (-.75, -.1, .65)),         # from the fist on the hip to the raised arm is half a turn: without a way the arm flips from front to back
    'zoe_volt': (LIFT_OUTWARD, HAND_BESIDE_HEAD, (-.75, -.1, .65)),           # or goes up behind the back
}


def smooth(t, start, end):
    k = np.clip((t - start) / (end - start), 0, 1)
    return k * k * k * (k * (6 * k - 15) + 10)


def toward(a, b, k):
    """Per-frame rotation from `a` (F,4) to `b` (4,) or (F,4) by `k` (F,): normalised, along the short way."""
    b = np.where(np.sum(a * b, axis=1, keepdims=True) < 0, -b, b)
    return qcontinuous(a * (1 - k[:, None]) + b * k[:, None])


def by_way(standing, direction):
    """Local rotations of the right arm half stretched in a direction from the shoulder, the elbow below, the back of the hand up."""
    clip = standing.cyclic(1)
    shoulder, elbow, wrist = (clip.world_pos(b) for b in ('upper_arm.R', 'forearm.R', 'hand.R'))
    length = np.linalg.norm(elbow - shoulder) + np.linalg.norm(wrist - elbow)
    along = np.array([direction]) / np.linalg.norm(direction)
    place_hand(clip, '.R', shoulder + along * length * .85, clip.world_rot('hand.R'), shoulder + along * length * .45 + [[-.1, -.3, 0]])
    rest = clip.nodes[clip.index['hand.R']].get('rotation', (0, 0, 0, 1))
    return {bone: clip.R[bone][0] if bone != 'hand.R' else np.array(rest, dtype=np.float64) for bone in ARM}


def trophy_clips(folder, targets, cup, driver):
    standing, hero = Clip(folder / 'standing_idle.glb'), Clip(folder / 'victory_podium.glb')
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
    axes = Axes()
    outward, beside, direction = LIFTS.get(driver, (LIFT_OUTWARD, HAND_BESIDE_HEAD, None))
    way = by_way(standing, direction) if direction else None
    for clip, t in ((raised, raised.times), (hold, start + grid)):
        for bone, begin, end in (('clavicle.R', .8, 2.7), ('upper_arm.R', .8, 2.9), ('forearm.R', 1.0, 3.2), ('hand.R', 1.0, 3.2)):
            k, last = smooth(t, begin, end), hero.R[bone][-1]
            if way:                                      # a curve that starts towards the way and ends coming from it
                last = np.concatenate([toward(way[bone][None], last, k[i:i + 1]) for i in range(len(k))])
                clip.R[bone] = toward(toward(clip.R[bone], way[bone], k), last, k)
            else:
                clip.R[bone] = toward(clip.R[bone], last, k)
        for bone in clip.bones:
            if bone.endswith('.R') and bone.split('_')[0] in ('index', 'middle', 'ring', 'pinky', 'thumb'):
                clip.R[bone] = toward(clip.R[bone], np.array(cup[bone]), smooth(t, .2, .9))
        # a hero pose that is not a raised arm is lifted further: upper arm and forearm turn in small steps toward up and a little outward (the short arms of
        # these figures would otherwise hold the cup in front of the face), until the hand stands above and beside the head or the arm is straight
        lifted, aim = smooth(t, .8, 2.9), axes.up - outward * axes.left
        for step in range(60):
            hand = (clip.world_pos('hand.R') - clip.world_pos('head'))[-1]
            if hand[1] >= HAND_ABOVE_HEAD and -float(hand @ axes.left) >= beside:
                break
            bone, tip = (('upper_arm.R', 'forearm.R'), ('forearm.R', 'hand.R'), ('clavicle.R', 'upper_arm.R'))[step % 3 if step < 9 else step % 2]
            along = (clip.world_pos(tip) - clip.world_pos(bone))[-1]
            axis = np.cross(along, aim)
            left = math.degrees(math.atan2(np.linalg.norm(axis), float(np.dot(along, aim))))
            rotate_world(clip, bone, qaxis(axis / max(np.linalg.norm(axis), 1e-6), min(6.0, left) * lifted))
        joy = smooth(t, 1.2, 2.8)
        add_face(clip, targets, 'smile', .8 * joy)
        add_face(clip, targets, 'eyes_happy', .45 * joy)
        for name in ('corr_elbow_R', 'corr_grip_R', 'corr_grip_free_R'):
            if name in targets:
                k = targets.index(name)
                clip.W[:, k] += (hero.W[-1, k] - clip.W[:, k]) * smooth(t, 1.0, 3.2)
    return {'trophy_raise': raised, 'trophy_hold': hold}


# ----------------------------------------------------------------------------------------------------------------------------------------------

def build_driver(driver_id, data, source_dir, out_dir, trophy_dir=None):
    profile = data['profiles'][driver_id]
    style, clips = profile['style'], data['clips']
    racer = json.loads(TARGETS.read_text())['racers'][driver_id]
    targets = racer['targets']
    seated, standing = Clip(source_dir / 'drive_idle.glb'), Clip(source_dir / 'standing_idle.glb')
    written, axes = {}, Axes()
    for base, names in ((seated, clips['seated']), (standing, clips['standing'])):
        for key, name in names.items():
            kind, _, side = key.partition('_')
            frames = clips['frames'][name]
            clip = base.cyclic(frames)
            spec = gesture(kind, 1.0 if base is standing else 0.0, side or 'left')
            apply_overlay(clip, axes, {c: curve(keys, frames, style['snap']) for c, keys in spec.items()}, style, targets, frames)
            if base is seated:
                hold_hands(clip, base.cyclic(frames))
            written[name] = clip
    idle_spec = profile['idle']
    idle = Clip(source_dir / 'standing_idle.glb')            # one full turn of the base loop, on its own keys
    apply_overlay(idle, axes, periodic(IDLES[idle_spec['kind']], idle.times / idle.length, idle_spec['amp'] * style['amp'], idle_spec.get('slouch', 0)), style, targets, idle.frames)
    written[clips['select']] = idle
    for name, clip in written.items():
        write_clip(out_dir / f'{name}.glb', clip, len(targets))
    if trophy_dir:
        for name, clip in trophy_clips(source_dir, targets, racer['grip']['cup'], driver_id).items():
            write_clip(trophy_dir / f'{name}.glb', clip, len(targets))
            written[name] = clip
    return written


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--driver', action='append', help='driver id (default: all twelve)')
    args = parser.parse_args()
    data = json.loads(DATA.read_text())
    for driver_id in args.driver or list(data['profiles']):
        slug = driver_id.replace('_', '-')
        folder = ROOT / 'assets/processed/drivers' / f'{slug}-animations'
        written = build_driver(driver_id, data, folder, folder, ROOT / 'assets/processed/presentation' / slug)
        lift = written['trophy_raise']
        above = lift.world_pos('hand.R')[:, 1] - lift.world_pos('head')[:, 1]
        print(f'{driver_id}: {len(written)} clips, cup {above[-1]:.2f} m above the head joint, raised by {lift.world_pos("hand.R")[-1, 1] - lift.world_pos("hand.R")[0, 1]:.2f} m')


if __name__ == '__main__':
    main()
