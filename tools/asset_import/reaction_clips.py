#!/usr/bin/env python3
"""Character-reaction clips, derived from each driver's OWN shipped idle clips (docs/character-reactions.md).

Defold 1.14.0 plays exactly one model animation per model component, so a reaction cannot be layered on top of a steering clip at run time.
The reaction therefore ships as a pre-combined clip: the driver's `drive_idle` (seated, hands on the wheel) or `stand_idle` (podium) with a
short, eased overlay on the head, neck, chest and spine and on the face bones (brows, eyes, mouth, jaw). Nothing else is touched: hands, arms,
legs and pelvis are copied sample by sample from the base clip, the skeleton nodes are copied unchanged, so every clip passes
`art_quality.check_driver_clips` and the engine blends it with the other clips of the same rig.

Every gesture starts and ends at zero overlay, so the first frame is the base pose and the last frame is the base pose again.
The numbers per driver live in game/content/foundation/reactions.json (`profiles.<id>.style`, `profiles.<id>.idle`): amplitude, snap (how fast the
gesture bites), head-tilt habit, chest involvement, brow/mouth/eye emphasis and which brow lifts. The same file drives the run-time choice.

    python3 tools/asset_import/reaction_clips.py [--driver mika_blaze] [--check]

No Blender needed: the base data is read from the shipped GLBs and written back as sampled glTF animation, the same layout Blender's exporter
produced for the other clips (one shared time accessor, translation/rotation/scale per node). A rig with a closed helmet (`face: closed`) gets no
face tracks. Deterministic: the same inputs give byte-identical files.
"""
import argparse
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools/validation'))
from glb import GLB  # noqa: E402

DATA = ROOT / 'game/content/foundation/reactions.json'
FACE = ('brow.L', 'brow.R', 'eye.L', 'eye.R', 'lid.L', 'lid.R', 'mouth', 'mouth.L', 'mouth.R', 'mouth.C', 'mouth.D', 'jaw')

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
    def __init__(self, path):
        g = GLB(path)
        self.glb = g
        self.doc = g.doc
        d = self.doc
        a = d['animations'][0]
        self.nodes = d['nodes']
        self.names = [n.get('name') for n in self.nodes]
        self.index = {n: i for i, n in enumerate(self.names)}
        self.parent = {}
        for i, n in enumerate(self.nodes):
            for c in n.get('children', []):
                self.parent[c] = i
        self.times = np.array([v[0] for v in g.values(a['samplers'][0]['input'])], dtype=np.float64)
        self.T, self.R, self.S, self.order = {}, {}, {}, []
        for ch in a['channels']:
            sampler = a['samplers'][ch['sampler']]
            values = np.array(list(g.values(sampler['output'])), dtype=np.float64)
            name = self.names[ch['target']['node']]
            {'translation': self.T, 'rotation': self.R, 'scale': self.S}[ch['target']['path']][name] = values
            self.order.append((name, ch['target']['path']))
        self.frames = len(self.times)
        self.dt = float(self.times[1] - self.times[0]) if self.frames > 1 else 1 / 30

    def period(self):
        """Frames in one cycle: a base whose last sample repeats the first one is a closed loop of frames-1 samples."""
        a = np.concatenate([self.R[n][0] for n in self.R if n in ('head', 'chest', 'spine')])
        b = np.concatenate([self.R[n][-1] for n in self.R if n in ('head', 'chest', 'spine')])
        return self.frames - 1 if np.abs(a - b).max() < 1e-6 else self.frames

    def cyclic(self, frames):
        """A copy resampled to `frames` samples by walking the base loop (index modulo its period)."""
        period = self.period()
        idx = np.arange(frames) % period
        out = object.__new__(Clip)
        out.doc, out.nodes, out.names, out.index, out.parent, out.order, out.glb = self.doc, self.nodes, self.names, self.index, self.parent, self.order, self.glb
        out.dt, out.frames = self.dt, frames
        out.times = np.arange(frames) * self.dt
        out.T = {k: v[idx].copy() for k, v in self.T.items()}
        out.R = {k: v[idx].copy() for k, v in self.R.items()}
        out.S = {k: v[idx].copy() for k, v in self.S.items()}
        return out

    # forward kinematics on rotations only (scales of the rigs are 1 within 1e-6)
    def world_rot(self, name):
        chain = []
        i = self.index[name]
        while i is not None:
            chain.append(i)
            i = self.parent.get(i)
        q = None
        for i in reversed(chain):
            n = self.names[i]
            local = self.R.get(n)
            if local is None:
                local = np.broadcast_to(np.array(self.nodes[i].get('rotation', [0, 0, 0, 1]), dtype=np.float64), (self.frames, 4))
            q = local if q is None else qmul(q, local)
        return q

    def parent_world_rot(self, name):
        p = self.parent.get(self.index[name])
        if p is None:
            return np.broadcast_to(np.array([0, 0, 0, 1.0]), (self.frames, 4))
        return self.world_rot(self.names[p])

    def world_pos0(self, name):
        """World position of a joint in frame 0 (translations rotated by the parents' rotations)."""
        chain = []
        i = self.index[name]
        while i is not None:
            chain.append(i)
            i = self.parent.get(i)
        pos, rot = np.zeros(3), np.array([0, 0, 0, 1.0])
        for i in reversed(chain):
            n = self.names[i]
            t = self.T[n][0] if n in self.T else np.array(self.nodes[i].get('translation', [0, 0, 0]), dtype=np.float64)
            r = self.R[n][0] if n in self.R else np.array(self.nodes[i].get('rotation', [0, 0, 0, 1]), dtype=np.float64)
            pos = pos + qrot(rot[None], t[None])[0]
            rot = qmul(rot[None], r[None])[0]
        return pos


def write_clip(path, clip, name='Animation'):
    """Sampled glTF animation in the layout of the Blender exporter: one shared time accessor, T/R/S per node."""
    chunks, views, accessors = [], [], []
    offset = 0

    def add(arr, kind, minmax=False):
        nonlocal offset
        data = np.ascontiguousarray(arr, dtype='<f4').tobytes()
        views.append({'buffer': 0, 'byteLength': len(data), 'byteOffset': offset})
        acc = {'bufferView': len(views) - 1, 'componentType': 5126, 'count': int(len(arr)), 'type': kind}
        if minmax:
            acc['max'] = [float(arr.max())]
            acc['min'] = [float(arr.min())]
        accessors.append(acc)
        chunks.append(data)
        offset += len(data)
        return len(accessors) - 1

    # Some exporter runs keep a skin in the clip file: its inverse bind matrices live in an accessor of the old buffer, so they are carried over and re-pointed.
    doc = dict(clip.doc)
    if 'meshes' in doc or 'images' in doc:
        raise ValueError('a clip file must hold only the skeleton nodes and one animation')
    if doc.get('skins'):
        skins = []
        for skin in doc['skins']:
            skin = dict(skin)
            if 'inverseBindMatrices' in skin:
                skin['inverseBindMatrices'] = add(np.array(list(clip.glb.values(skin['inverseBindMatrices'])), dtype=np.float64), 'MAT4')
            skins.append(skin)
        doc['skins'] = skins
    time_acc = add(clip.times, 'SCALAR', True)
    channels, samplers = [], []
    for node_name, path_name in clip.order:
        arr = {'translation': clip.T, 'rotation': clip.R, 'scale': clip.S}[path_name][node_name]
        kind = 'VEC4' if path_name == 'rotation' else 'VEC3'
        out = add(arr, kind)
        samplers.append({'input': time_acc, 'interpolation': 'LINEAR', 'output': out})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': clip.index[node_name], 'path': path_name}})
    doc['accessors'], doc['bufferViews'] = accessors, views
    doc['buffers'] = [{'byteLength': offset}]
    doc['animations'] = [{'name': name, 'channels': channels, 'samplers': samplers}]
    body = b''.join(chunks)
    js = json.dumps(doc, separators=(',', ':')).encode()
    js += b' ' * (-len(js) % 4)
    body += b'\0' * (-len(body) % 4)
    total = 12 + 8 + len(js) + 8 + len(body)
    Path(path).write_bytes(struct.pack('<4sII', b'glTF', 2, total) + struct.pack('<I4s', len(js), b'JSON') + js
                           + struct.pack('<I4s', len(body), b'BIN\0') + body)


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


def periodic(spec, frames, amp, slouch=0.0):
    u = np.arange(frames) / (frames - 1)        # the last sample closes the loop (same value as the first)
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
    """The driver's own axes, from the pose of frame 0: forward (head to eyes), up and left (up x forward)."""
    def __init__(self, clip):
        head = clip.world_pos0('head')
        eyes = (clip.world_pos0('eye.L') + clip.world_pos0('eye.R')) / 2 - head
        fwd = np.array([eyes[0], 0.0, eyes[2]])
        fwd /= np.linalg.norm(fwd)
        self.up = np.array([0.0, 1.0, 0.0])
        self.fwd = fwd
        self.left = np.cross(self.up, fwd)


def rotate_world(clip, name, delta):
    """Apply a world-space rotation (F,4) to a joint about its own head: L' = P^-1 * D * P * L."""
    if name not in clip.R:
        return
    p = clip.parent_world_rot(name)
    clip.R[name] = qcontinuous(qmul(qmul(qmul(qconj(p), delta), p), clip.R[name]))


def move_world(clip, name, offset):
    if name not in clip.T:
        return
    p = clip.parent_world_rot(name)
    clip.T[name] = clip.T[name] + qrot(qconj(p), offset)


def local_axis(clip, name, world_dir):
    """(axis index, sign) of the bone's local axis that points most along `world_dir`."""
    wr = clip.world_rot(name)[0]
    local = qrot(qconj(wr[None]), world_dir[None])[0]
    i = int(np.argmax(np.abs(local)))
    return i, 1.0 if local[i] >= 0 else -1.0


def rot3(axes, yaw=0.0, pitch=0.0, roll_left=0.0):
    """World rotation from driver-axis angles in degrees (arrays or scalars)."""
    q = qaxis(axes.up, yaw)                       # + yaw turns forward toward left
    q = qmul(q, qaxis(axes.left, pitch))          # + pitch tips the nose down
    q = qmul(q, qaxis(axes.fwd, -roll_left))      # + roll_left tips the top to the left shoulder
    return q


def apply_overlay(clip, axes, ch, style, face, frames):
    """ch: channel -> array (F,). Order chest -> neck -> head -> face so each child sees the moved parent."""
    amp, chest_k = style['amp'], style['chest']
    zero = np.zeros(frames)

    def get(name):
        return ch.get(name, zero)

    for joint, share in (('spine', chest_k), ('chest', chest_k)):
        if joint in clip.R:
            rotate_world(clip, joint, rot3(axes, get(f'{joint}_yaw') * amp * share, get(f'{joint}_pitch') * amp * share, get(f'{joint}_roll_left') * amp * share))
    for joint in ('neck', 'head'):
        if joint in clip.R:
            roll = get(f'{joint}_roll_left') * amp
            if joint == 'head':
                roll = roll + style['tilt'] * bell(frames) * (1 if 'head_roll_left' in ch or 'head_yaw' in ch else 0) * .6
            rotate_world(clip, joint, rot3(axes, get(f'{joint}_yaw') * amp, get(f'{joint}_pitch') * amp, roll))
    if not face:
        return
    b, m, e = style['brow'], style['mouth'], style['eyes']
    up, left = axes.up, axes.left
    brow_up, anger, asym = get('brow_up') * b, get('brow_anger') * b, get('brow_asym') * b * style['asym']
    for side, sign in (('L', 1.0), ('R', -1.0)):
        name = 'brow.' + side
        lift = brow_up + (np.maximum(asym, 0) if side == 'L' else np.maximum(-asym, 0))
        move_world(clip, name, up[None] * lift[:, None])
        rotate_world(clip, name, qaxis(axes.fwd, sign * anger))
        for eye in ('eye.' + side,) + (('lid.' + side,) if ('lid.' + side) in clip.S else ()):
            if eye in clip.S:
                ax, _ = local_axis(clip, eye, up)
                scale = 1 + get('eye_open') * e * (1.0 if eye.startswith('eye') else .6)
                clip.S[eye] = clip.S[eye].copy()
                clip.S[eye][:, ax] = clip.S[eye][:, ax] * scale
    smile, frown, opened = get('smile') * m, get('frown') * m, get('open') * m
    if 'mouth' in clip.S:
        ax_w, _ = local_axis(clip, 'mouth', left)
        ax_h, _ = local_axis(clip, 'mouth', up)
        clip.S['mouth'] = clip.S['mouth'].copy()
        clip.S['mouth'][:, ax_w] *= 1 + .16 * smile - .10 * frown
        clip.S['mouth'][:, ax_h] *= 1 + .60 * opened
        move_world(clip, 'mouth', up[None] * (.002 * smile - .003 * frown - .002 * opened)[:, None])
    for side, sign in (('L', 1.0), ('R', -1.0)):
        name = 'mouth.' + side
        if name in clip.T:
            move_world(clip, name, up[None] * (.008 * smile - .007 * frown)[:, None] + left[None] * (sign * .003 * smile)[:, None])
    if 'mouth.C' in clip.T:
        move_world(clip, 'mouth.C', up[None] * (.002 * smile - .001 * frown - .003 * opened)[:, None])
    if 'mouth.D' in clip.T:
        move_world(clip, 'mouth.D', up[None] * (-.008 * opened - .001 * frown)[:, None])
    if 'jaw' in clip.R:
        rotate_world(clip, 'jaw', qaxis(left, 8.0 * opened))


# ----------------------------------------------------------------------------------------------------------------------------------------------

def build_driver(driver_id, data, source_dir, out_dir):
    profile = data['profiles'][driver_id]
    style = dict(profile['style'])
    face = profile.get('face', 'open') != 'closed'
    clips = data['clips']
    seated = Clip(source_dir / 'drive_idle.glb')
    standing = Clip(source_dir / 'stand_idle.glb')
    written = {}

    def make(base, frames, channels_fn):
        clip = base.cyclic(frames)
        axes = Axes(base)
        ch = channels_fn(frames)
        apply_overlay(clip, axes, ch, style, face, frames)
        return clip

    plan = []
    for key, name in clips['seated'].items():
        kind, _, side = key.partition('_')
        plan.append((name, seated, False, kind, side or 'left'))
    for key, name in clips['standing'].items():
        kind, _, side = key.partition('_')
        plan.append((name, standing, True, kind, side or 'left'))
    for name, base, is_standing, kind, side in plan:
        frames = clips['frames'][name]
        snap = style['snap']

        def channels(frames, kind=kind, is_standing=is_standing, side=side, snap=snap):
            spec = gesture(kind, 1.0 if is_standing else 0.0, side)
            return {c: curve(keys, frames, snap) for c, keys in spec.items()}
        clip = make(base, frames, channels)
        path = out_dir / f'{name}.glb'
        write_clip(path, clip)
        written[name] = clip
    idle_spec = profile['idle']
    frames = standing.period() + 1                # one full turn of the base loop, last sample equal to the first like the shipped loops
    idle = make(standing, frames, lambda f: periodic(IDLES[idle_spec['kind']], f, idle_spec['amp'] * style['amp'], idle_spec.get('slouch', 0)))
    write_clip(out_dir / f'{clips["select"]}.glb', idle)
    written[clips['select']] = idle
    return written


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--driver', action='append', help='driver id (default: all twelve)')
    parser.add_argument('--out', type=Path, help='write below this folder instead of the shipped <slug>-animations folders (QA)')
    args = parser.parse_args()
    data = json.loads(DATA.read_text())
    for driver_id in args.driver or list(data['profiles']):
        folder = ROOT / 'assets/processed/drivers' / f"{driver_id.replace('_', '-')}-animations"
        target = (args.out / driver_id) if args.out else folder
        target.mkdir(parents=True, exist_ok=True)
        written = build_driver(driver_id, data, folder, target)
        print(f'{driver_id}: {len(written)} clips -> {target}')


if __name__ == '__main__':
    main()
