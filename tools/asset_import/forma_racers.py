#!/usr/bin/env python3
"""Imports the twelve approved drivers and karts of the Forma production package (docs/forma-racers.md).

    python3 tools/asset_import/forma_racers.py [--package DIR] [--driver mika_blaze] [--check]

The package (`<package>/NN-slug/exports/*.glb`) is only ever read. Geometry, normals, weights, morph targets and motion are taken over unchanged, except that
`steering_grip.py` lays the hands on the steering wheel anew (arms, hands and fingers of the seated clips), `gestures.py` puts the gestures right that are listed there and `likeness.py`
brings four karts closer to their reference sheets. What else changes is the packaging the engine and this project's shader need:

* driver mesh   one skin, all material slots merged; colour and surface response code go to COLOR_0 (docs/3d-asset-standard.md). The triangles that any morph
                target moves are a mesh of their own (`face`, material `SurfaceFace`), so only 5 to 15 % of the vertices need a morph texture. Transparent
                slots (Luca's lenses) keep their own material (`Glass`).
* skeleton      the bones that move vertices and their parents. The production rig's IK handles and poles are baked into the clips and are not exported.
* clips         one GLB per clip, 30 keys a second (the engine's importer samples at exactly that rate), a bone that rests gets two equal keys if
                another clip of the model moves it, otherwise no track (see `moving`). Morph weights live on a stub mesh with the same node name and target count.
* kart          rigid parts on five bones (root, chassis, steering_column, steer_fl, steer_fr). The steering bones hang on the root, so the front wheels stay on
                the road while the chassis works. The four wheels are models of their own: the game spins, steers and swaps them.
"""
import argparse
import hashlib
import json
import math
import struct
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import likeness

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = ROOT.parent / 'forma-test/drivers'
MANIFEST = ROOT / 'assets/forma-racers.json'
FPS = 30
# folder in the package, driver id, kart id
RACERS = (('01-mika-blaze', 'mika_blaze', 'hard_rock_kart'), ('02-daniel-stormforge', 'daniel_stormforge', 'iron_valkyrie'),
          ('03-tex-rivers', 'tex_rivers', 'backroad_kart'), ('04-nia-solara', 'nia_solara', 'indie_pop_kart'),
          ('05-rhythm-kaur', 'rhythm_kaur', 'dance_fusion_kart'), ('06-zoe-volt', 'zoe_volt', 'drum_bass_kart'),
          ('07-jax-monroe', 'jax_monroe', 'punk_rock_kart'), ('08-luca-moretti', 'luca_moretti', 'italo_disco_kart'),
          ('09-leo-cruz', 'leo_cruz', 'latin_pop_kart'), ('10-sage-chen', 'sage_chen', 'lofi_kart'),
          ('11-valen-koa', 'valen_koa', 'percussion_kart'), ('12-imani-reed', 'imani_reed', 'neo_soul_kart'))
DRIVING = ('drive_idle', 'accelerate', 'steer_left', 'steer_right', 'brake', 'drift_left', 'drift_right', 'bump_left', 'bump_right',
           'jump_airborne', 'jump_landing', 'boost', 'reverse')
SEATED = ('seated_victory', 'seated_defeat', 'seated_frustration', 'seated_pre_race')
STANDING = ('standing_idle', 'victory_podium', 'victory_jubilation', 'victory_idle', 'defeat', 'defeat_idle', 'angry_reaction', 'character_select')
CLIPS = DRIVING + SEATED + STANDING                       # the 25 clips every driver ships
KART_CLIPS = DRIVING + SEATED                             # the 17 clips of the same names every kart ships
WHEELS = ('wheel_fr', 'wheel_fl', 'wheel_rr', 'wheel_rl')  # the order of racers.json: right (-x) before left (+x), front before rear
STEER_SAMPLES = 64

COMPONENT = {5120: ('i1', 127), 5121: ('u1', 255), 5122: ('<i2', 32767), 5123: ('<u2', 65535), 5125: ('<u4', 1), 5126: ('<f4', 1)}
WIDTH = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}


# ---------------------------------------------------------------------------------------------------------------------------------------- glTF
class Source:
    """Reads a GLB of the package (sparse accessors included)."""
    def __init__(self, path):
        self.path = Path(path)
        raw = self.path.read_bytes()
        self.sha256 = hashlib.sha256(raw).hexdigest()
        size = struct.unpack_from('<I', raw, 12)[0]
        self.doc = json.loads(raw[20:20 + size])
        self.binary = raw[28 + size:]
        self.nodes = self.doc['nodes']
        self.names = [n.get('name') for n in self.nodes]
        self.index = {n: i for i, n in enumerate(self.names)}
        self.index.update({self.names[j]: j for skin in self.doc.get('skins', []) for j in skin['joints']})   # some karts name a mesh like a bone
        self.parent = {c: i for i, n in enumerate(self.nodes) for c in n.get('children', [])}
        self.clips = {a['name']: a for a in self.doc.get('animations', [])}

    def _view(self, view, offset, component, count, width):
        v = self.doc['bufferViews'][view]
        dtype = COMPONENT[component][0]
        stride = v.get('byteStride')
        if stride and stride != np.dtype(dtype).itemsize * width:
            raise ValueError('interleaved buffers are not used by the package')
        return np.frombuffer(self.binary, dtype=dtype, count=count * width, offset=v.get('byteOffset', 0) + offset).reshape(count, width)

    def read(self, i):
        a = self.doc['accessors'][i]
        width = WIDTH[a['type']]
        if 'bufferView' in a:
            out = self._view(a['bufferView'], a.get('byteOffset', 0), a['componentType'], a['count'], width)
        else:
            out = np.zeros((a['count'], width), dtype='<f4')
        if 'sparse' in a:
            s, out = a['sparse'], out.copy()
            at = self._view(s['indices']['bufferView'], s['indices'].get('byteOffset', 0), s['indices']['componentType'], s['count'], 1)[:, 0]
            out[at] = self._view(s['values']['bufferView'], s['values'].get('byteOffset', 0), a['componentType'], s['count'], width)
        return out

    def world(self, i):
        m = np.eye(4)
        while i is not None:
            m = local_matrix(self.nodes[i]) @ m
            i = self.parent.get(i)
        return m


def matrix(rotation):
    x, y, z, w = rotation
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def local_matrix(node):
    m = np.eye(4)
    m[:3, :3] = matrix(node.get('rotation', (0, 0, 0, 1))) * np.array(node.get('scale', (1, 1, 1)))
    m[:3, 3] = node.get('translation', (0, 0, 0))
    return m


class Writer:
    def __init__(self):
        self.doc = {'asset': {'version': '2.0', 'generator': 'forma_racers.py'}, 'accessors': [], 'bufferViews': []}
        self.chunks, self.offset = [], 0

    def view(self, data):
        raw = data.tobytes()
        self.doc['bufferViews'].append({'buffer': 0, 'byteOffset': self.offset, 'byteLength': len(raw)})
        raw += b'\0' * (-len(raw) % 4)
        self.chunks.append(raw)
        self.offset += len(raw)
        return len(self.doc['bufferViews']) - 1

    def add(self, array, kind, component=5126, normalized=False, bounds=False):
        data = np.ascontiguousarray(array, dtype=COMPONENT[component][0]).reshape(-1, WIDTH[kind])
        a = {'bufferView': self.view(data), 'componentType': component, 'count': len(data), 'type': kind}
        if normalized:
            a['normalized'] = True
        if bounds:
            a['min'], a['max'] = [float(v) for v in data.min(0)], [float(v) for v in data.max(0)]
        self.doc['accessors'].append(a)
        return len(self.doc['accessors']) - 1

    def add_sparse(self, delta):
        """A morph delta: only the vertices it moves are stored."""
        delta = np.asarray(delta, dtype='<f4')
        moved = np.flatnonzero(np.any(delta != 0, axis=1))
        a = {'componentType': 5126, 'count': len(delta), 'type': 'VEC3', 'min': [float(v) for v in delta.min(0)], 'max': [float(v) for v in delta.max(0)]}
        if len(moved):
            a['sparse'] = {'count': len(moved), 'indices': {'bufferView': self.view(moved.astype('<u2')), 'componentType': 5123},
                           'values': {'bufferView': self.view(delta[moved])}}
        self.doc['accessors'].append(a)
        return len(self.doc['accessors']) - 1

    def save(self, path):
        self.doc['buffers'] = [{'byteLength': self.offset}]
        text = json.dumps(self.doc, separators=(',', ':'), sort_keys=True).encode()
        text += b' ' * (-len(text) % 4)
        body = b''.join(self.chunks)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(body)) + struct.pack('<I4s', len(text), b'JSON') + text
                         + struct.pack('<I4s', len(body), b'BIN\0') + body)


def surface(name):
    return {'name': name, 'doubleSided': False, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': .9}}


# ------------------------------------------------------------------------------------------------------------------------------------- surface
# Response codes of game/render/riff_stylized.fp and lowpoly.fp: 0 emissive, .25 hair, .5 metal, .625 skin, .75 satin paint, 1 matte.
def srgb(linear):
    c = np.clip(np.asarray(linear, dtype=np.float64), 0, 1)
    return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)


def response(material, kart):
    name = material['name'].lower()
    if any(v > 0 for v in material.get('emissiveFactor', (0,))):
        return 0
    words = set(name.replace('.', '_').split('_'))
    if kart:
        if words & {'tyre', 'tire', 'dark', 'black', 'charcoal', 'chassis', 'seat'}:
            return 1
        if words & {'gold', 'silver', 'metal', 'grey', 'engine', 'pipe', 'steel', 'hoop'}:
            return .5
        return .75
    if words & {'skin', 'shade', 'lip'} and not words & {'hair', 'cream'}:
        return .625
    if words & {'hair', 'beard', 'streak'} or name in ('jd_red_lit',):
        return .25
    if words & {'gold', 'silver', 'steel', 'lens', 'glasses', 'star'}:
        return .75
    return 1


def colour_row(material, kart):
    base = material.get('pbrMetallicRoughness', {}).get('baseColorFactor', [1, 1, 1, 1])
    return np.concatenate([srgb(base[:3]), [response(material, kart)]])


# ------------------------------------------------------------------------------------------------------------------------------------- meshes
def weld(parts):
    """Drops the vertices that only differed in the texture coordinates nobody reads. `parts`: list of (columns, dtype) arrays sharing their rows."""
    keys = np.concatenate([np.ascontiguousarray(p).view('u1').reshape(len(p), -1) for p in parts], axis=1)
    _, first, inverse = np.unique(keys.view([('', keys.dtype)] * keys.shape[1]).reshape(-1), return_index=True, return_inverse=True)
    order = np.argsort(first)                              # keep the package's vertex order
    rank = np.empty_like(order)
    rank[order] = np.arange(len(order))
    return first[order], rank[inverse.reshape(-1)]


def driver_mesh(src):
    node = next(i for i, n in enumerate(src.nodes) if 'skin' in n)
    mesh = src.doc['meshes'][src.nodes[node]['mesh']]
    targets = mesh['extras']['targetNames']
    cols = {k: [] for k in ('POSITION', 'NORMAL', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0')}
    morph, triangles, glass, start = [], [], [], 0
    for p in mesh['primitives']:
        material = src.doc['materials'][p['material']]
        pos = src.read(p['attributes']['POSITION'])
        n = len(pos)
        for k in ('POSITION', 'NORMAL', 'JOINTS_0', 'WEIGHTS_0'):
            cols[k].append(np.array(src.read(p['attributes'][k])))
        cols['COLOR_0'].append(np.repeat(np.round(colour_row(material, False) * 65535).astype('<u2')[None], n, 0))
        still = np.zeros((n, 3), dtype='<f4')               # some targets carry no normals
        morph.append(np.stack([np.concatenate([src.read(t[k]) if k in t else still for k in ('POSITION', 'NORMAL')], axis=1) for t in p['targets']], axis=1))
        tri = src.read(p['indices']).reshape(-1, 3).astype(np.int64) + start
        triangles.append(tri)
        glass.append(np.full(len(tri), material.get('alphaMode') == 'BLEND'))
        start += n
    cols = {k: np.concatenate(v) for k, v in cols.items()}
    return cols, np.concatenate(morph).astype('<f4'), np.concatenate(triangles), np.concatenate(glass), targets


def open_parts(position, triangles):
    """True per triangle that belongs to a part with a free edge (a cuff, a sheet), i.e. one whose inside can be seen."""
    _, point = np.unique(np.round(position / 1e-5).astype(np.int64), axis=0, return_inverse=True)
    corner = point.reshape(-1)[triangles]
    label = np.arange(corner.max() + 1)
    while True:                                             # the smallest corner number of a part spreads over it
        low = label[corner].min(1)
        fresh = label.copy()
        for k in range(3):
            np.minimum.at(fresh, corner[:, k], low)
        if np.array_equal(fresh, label):
            break
        label = fresh
    solid = (corner[:, 0] != corner[:, 1]) & (corner[:, 1] != corner[:, 2]) & (corner[:, 2] != corner[:, 0])
    edge = np.concatenate([corner[solid][:, pair] for pair in ((0, 1), (1, 2), (2, 0))])
    size = len(label)
    key, count = np.unique(edge[:, 0] * size + edge[:, 1], return_counts=True)
    back = np.searchsorted(key, (key % size) * size + key // size).clip(0, len(key) - 1)
    paired = (key[back] == (key % size) * size + key // size) & (count[back] >= count)
    return np.isin(label[corner[:, 0]], np.unique(label[key[~paired] // size]))


def double_sided(src):
    mesh = src.doc['meshes'][next(n['mesh'] for n in src.nodes if 'skin' in n)]
    return np.concatenate([np.full(src.doc['accessors'][p['indices']]['count'] // 3, bool(src.doc['materials'][p['material']].get('doubleSided')))
                           for p in mesh['primitives']])


def deform_bones(src, cols):
    """The joints that move vertices plus their parents, in the package's order with the root first."""
    skin = src.doc['skins'][0]
    used = {skin['joints'][j] for j in np.unique(cols['JOINTS_0'][cols['WEIGHTS_0'] > 0])}
    keep = set()
    for i in used | {src.index[n] for n in ('root', 'head', 'hand.L', 'hand.R')}:
        while i is not None and i in skin['joints']:
            keep.add(i)
            i = src.parent.get(i)
    joints = [i for i in skin['joints'] if i in keep]
    joints.sort(key=lambda i: i != src.index['root'])      # stable: root first, the rest as authored
    return joints, skin


def skeleton_nodes(src, joints, name):
    """Nodes 0..n-1 are the joints, node n is the armature that holds the root."""
    at = {j: k for k, j in enumerate(joints)}
    nodes = []
    for j in joints:
        s = src.nodes[j]
        n = {'name': s['name']}
        for key in ('translation', 'rotation', 'scale'):
            if key in s:
                n[key] = [float(v) for v in s[key]]
        kids = [at[c] for c in s.get('children', []) if c in at]
        if kids:
            n['children'] = kids
        nodes.append(n)
    arm = src.parent[joints[0]]
    if not np.allclose(src.world(arm), np.eye(4), atol=1e-6):
        raise ValueError('the armature of ' + src.path.name + ' is not at the origin')
    nodes.append({'name': name, 'children': [0]})
    return nodes


def write_driver(src, path):
    cols, morph, triangles, glass, targets = driver_mesh(src)
    double = double_sided(src)
    joints, skin = deform_bones(src, cols)
    slot = {j: k for k, j in enumerate(joints)}
    remap = np.array([slot.get(j, 0) for j in skin['joints']], dtype='u1')
    cols['JOINTS_0'] = np.where(cols['WEIGHTS_0'] > 0, remap[cols['JOINTS_0']], 0).astype('u1')
    inverse = src.read(skin['inverseBindMatrices'])[[skin['joints'].index(j) for j in joints]]
    moved = np.any(morph != 0, axis=(1, 2))
    in_face = np.any(moved[triangles], axis=1) & ~glass
    if np.any(moved[triangles[glass]]):
        raise ValueError('a transparent part is moved by a morph target: ' + src.path.name)
    # the game draws front faces only: open parts that are approved as double-sided get their second side as real triangles
    source_triangles, count = int(len(triangles)), len(cols['POSITION'])
    second = double & open_parts(cols['POSITION'], triangles) & ~glass
    triangles = np.concatenate([triangles, triangles[second][:, ::-1] + count])
    in_face, glass = np.concatenate([in_face, in_face[second]]), np.concatenate([glass, glass[second]])
    cols = {k: np.concatenate([v, -v if k == 'NORMAL' else v]) for k, v in cols.items()}
    morph = np.concatenate([morph, morph * np.array([1, 1, 1, -1, -1, -1], dtype='<f4')])
    w = Writer()
    nodes = skeleton_nodes(src, joints, 'driver')
    w.doc.update(nodes=nodes, meshes=[], materials=[], scene=0)
    report = {}
    for name, material, mask in (('body', 'Surface', ~in_face & ~glass), ('face', 'SurfaceFace', in_face), ('glass', 'Glass', glass)):
        if not mask.any():
            continue
        tri = triangles[mask]
        used, local = np.unique(tri, return_inverse=True)
        parts = [cols[k][used] for k in ('POSITION', 'NORMAL', 'COLOR_0', 'JOINTS_0', 'WEIGHTS_0')]
        if name == 'face':
            parts.append(morph[used].reshape(len(used), -1))
        keep, rank = weld(parts)
        used, tri = used[keep], rank[local.reshape(-1)].reshape(-1, 3)
        position = cols['POSITION'][used]
        if name == 'glass':
            # Defold leaves out a mesh whose box of the standing rest pose is outside the picture, whatever the bones do. The box of two lenses is so small that it lies half a
            # metre above the head of a seated driver: close to the camera they vanished. Two corners that no triangle uses give them the box of the whole driver.
            position = np.concatenate([position, [cols['POSITION'].min(0), cols['POSITION'].max(0)]]).astype(position.dtype)
            used = np.concatenate([used, used[:1], used[:1]])
        attributes = {'POSITION': w.add(position, 'VEC3', bounds=True), 'NORMAL': w.add(cols['NORMAL'][used], 'VEC3'),
                      'COLOR_0': w.add(cols['COLOR_0'][used], 'VEC4', 5123, normalized=True), 'JOINTS_0': w.add(cols['JOINTS_0'][used], 'VEC4', 5121),
                      'WEIGHTS_0': w.add(cols['WEIGHTS_0'][used], 'VEC4')}
        primitive = {'attributes': attributes, 'indices': w.add(tri, 'SCALAR', 5123), 'material': len(w.doc['materials']), 'mode': 4}
        mesh = {'name': name, 'primitives': [primitive]}
        if name == 'face':
            primitive['targets'] = [{'POSITION': w.add_sparse(morph[used, t, :3]), 'NORMAL': w.add_sparse(morph[used, t, 3:])} for t in range(len(targets))]
            mesh.update(extras={'targetNames': targets}, weights=[0] * len(targets))
        w.doc['materials'].append(surface(material))
        w.doc['meshes'].append(mesh)
        nodes[len(joints)]['children'].append(len(nodes))
        nodes.append({'name': name, 'mesh': len(w.doc['meshes']) - 1, 'skin': 0})
        report[name] = {'triangles': int(len(tri)), 'vertices': int(len(used))}
    w.doc['skins'] = [{'name': 'driver', 'joints': list(range(len(joints))), 'skeleton': 0, 'inverseBindMatrices': w.add(inverse, 'MAT4')}]
    w.doc['scenes'] = [{'nodes': [len(joints)]}]
    w.save(path)
    if sum(r['triangles'] for r in report.values()) != source_triangles + int(second.sum()):
        raise ValueError('triangles were lost: ' + src.path.name)
    return joints, targets, {'triangles': source_triangles, 'second_side': int(second.sum()), 'joints': len(joints), 'targets': len(targets), 'parts': report}


# -------------------------------------------------------------------------------------------------------------------------------------- clips
def clip_frames(src, clip):
    a = src.clips[clip]
    times = max((src.read(a['samplers'][c['sampler']]['input'])[:, 0] for c in a['channels']), key=len).astype(np.float64)
    start, seconds = times[0], times[-1] - times[0]
    count = int(math.floor(seconds * FPS + 1e-4)) + 1
    grid = np.arange(count) / FPS
    if seconds - grid[-1] > 1e-4:
        grid = np.append(grid, seconds)
    return a, start, grid, float(seconds)


def sample(times, values, at, rotation):
    k = np.clip(np.searchsorted(times, at, side='right') - 1, 0, len(times) - 1)
    n = np.minimum(k + 1, len(times) - 1)
    span = np.where(times[n] > times[k], times[n] - times[k], 1)
    f = np.clip((at - times[k]) / span, 0, 1)
    f = np.where(f < 1e-3, 0, np.where(f > 1 - 1e-3, 1, f))[:, None]          # the package has a key on every sample: take it as it is
    a, b = values[k].astype(np.float64), values[n].astype(np.float64)
    if rotation:
        b = np.where(np.sum(a * b, axis=1, keepdims=True) < 0, -b, b)
    out = a + (b - a) * f
    return out / np.linalg.norm(out, axis=1, keepdims=True) if rotation else out


def tracks(src, clip, nodes):
    """{(source node, path): values per output frame} of one clip, only for `nodes`."""
    a, start, grid, seconds = clip_frames(src, clip)
    out = {}
    for c in a['channels']:
        node, path = c['target']['node'], c['target']['path']
        if node not in nodes:
            continue
        s = a['samplers'][c['sampler']]
        if s.get('interpolation', 'LINEAR') not in ('LINEAR', 'STEP'):
            raise ValueError('unexpected interpolation in ' + src.path.name)
        times, values = src.read(s['input'])[:, 0].astype(np.float64) - start, src.read(s['output'])
        if path == 'weights':
            values = values.reshape(len(times), -1)
        out[(node, path)] = sample(times, values, grid, path == 'rotation')
    return out, grid, seconds


REST = {'translation': (0, 0, 0), 'rotation': (0, 0, 0, 1), 'scale': (1, 1, 1)}


def rests(nodes, node, prop, values, tolerance=1e-6):
    """Whether a track only repeats the rest pose of its bone."""
    rest = np.array(nodes[node].get(prop, REST[prop]), dtype=np.float64)
    return np.ptp(values, axis=0).max() < tolerance and min(np.abs(values[0] - rest).max(), np.abs(values[0] + rest).max() if prop == 'rotation' else 9) < tolerance


def moving(nodes, motions):
    """The tracks that leave the rest pose in at least one clip of a model. Every clip has to carry them: where a track is missing, Defold (1.14.2) keeps the bone in
    the pose of the clip before until the cross-fade is over and then lets it jump (docs/engineering/defold-1.14.2/skinning-and-sync.md)."""
    return {(node, prop) for motion in motions for (node, prop), values in motion.items() if prop != 'weights' and not rests(nodes, node, prop, values, 1e-4)}        # a tenth of a millimetre, a hundredth of a degree


def write_clip(path, nodes, motion, grid, targets=0, needed=()):
    """`motion`: {(node index, path): values}. `targets`: morph targets of the `face` node (its stub mesh is the last node). `needed`: tracks that are written even if
    the bone rests in this clip (`moving`)."""
    w = Writer()
    nodes = json.loads(json.dumps(nodes))
    w.doc.update(nodes=nodes, scene=0, scenes=[{'nodes': [next(i for i, n in enumerate(nodes) if n['name'] in ('driver', 'kart'))]}])
    clock = w.add(grid, 'SCALAR', bounds=True)
    ends = w.add(grid[[0, -1]], 'SCALAR', bounds=True)
    samplers, channels = [], []
    still_poses = {key: np.repeat([np.array(nodes[key[0]].get(key[1], REST[key[1]]), dtype=np.float64)], len(grid), 0) for key in needed if key not in motion}
    for (node, prop), values in sorted({**motion, **still_poses}.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        still = np.ptp(values, axis=0).max() < 1e-6
        if prop != 'weights' and (node, prop) not in needed and rests(nodes, node, prop, values):
            continue                                        # no clip moves this bone: the skeleton already says where it is
        data = values[[0, -1]] if still else values
        output = w.add(data.reshape(-1), 'SCALAR') if prop == 'weights' else w.add(data, 'VEC4' if prop == 'rotation' else 'VEC3')
        samplers.append({'input': ends if still else clock, 'interpolation': 'LINEAR', 'output': output})
        channels.append({'sampler': len(samplers) - 1, 'target': {'node': node, 'path': prop}})
    if targets:
        zero = w.add(np.zeros((3, 3)), 'VEC3', bounds=True)
        up = w.add(np.repeat(np.array([[0, 1, 0]]), 3, 0), 'VEC3')
        w.doc['meshes'] = [{'name': 'face', 'weights': [0] * targets, 'primitives': [{'attributes': {'POSITION': zero, 'NORMAL': up},
                            'indices': w.add(np.arange(3), 'SCALAR', 5123), 'targets': [{'POSITION': zero}] * targets}]}]
    if not channels:                                        # a clip in which nothing moves still has its length
        samplers, channels = [{'input': ends, 'interpolation': 'LINEAR', 'output': w.add(np.array([REST['rotation']] * 2), 'VEC4')}], \
            [{'sampler': 0, 'target': {'node': 0, 'path': 'rotation'}}]
    w.doc['animations'] = [{'name': 'Animation', 'samplers': samplers, 'channels': channels}]
    w.save(path)


def write_driver_clips(src, joints, targets, folder):
    nodes = skeleton_nodes(src, joints, 'driver')
    face = len(nodes)
    nodes[len(joints)]['children'].append(face)
    nodes.append({'name': 'face', 'mesh': 0})
    mesh_node = next(i for i, n in enumerate(src.nodes) if 'skin' in n)
    at = {j: k for k, j in enumerate(joints)}
    seconds, clips = {}, {}
    for clip in CLIPS:
        motion, grid, seconds[clip] = tracks(src, clip, set(joints) | {mesh_node})
        clips[clip] = {(face if n == mesh_node else at[n], p): v for (n, p), v in motion.items()}, grid
    needed = moving(nodes, [motion for motion, _ in clips.values()])
    for clip, (motion, grid) in clips.items():
        write_clip(folder / (clip + '.glb'), nodes, motion, grid, len(targets), needed)
    return seconds


# --------------------------------------------------------------------------------------------------------------------------------------- kart
KART_BONES = ('root', 'chassis', 'steering_column', 'steer_fl', 'steer_fr')
KART_PARENT = {'chassis': 'root', 'steering_column': 'chassis', 'steer_fl': 'root', 'steer_fr': 'root'}


def kart_parts(src, driver):
    """{owner bone: (positions, normals, colours, triangles)} in kart space; a part belongs to the nearest bone above it. `likeness.py` may correct them for this driver."""
    owners = set(KART_BONES) | set(WHEELS)
    patches, out = [], {}
    for i, node in enumerate(src.nodes):
        if 'mesh' not in node:
            continue
        up = src.parent[i]
        while src.names[up] not in owners:
            up = src.parent[up]
        world = src.world(i)
        turn = np.linalg.inv(world[:3, :3]).T
        for p in src.doc['meshes'][node['mesh']]['primitives']:
            pos = src.read(p['attributes']['POSITION']) @ world[:3, :3].T + world[:3, 3]
            nor = src.read(p['attributes']['NORMAL']) @ turn.T
            nor /= np.linalg.norm(nor, axis=1, keepdims=True)
            tri = src.read(p['indices']).reshape(-1, 3).astype(np.int64)
            if np.linalg.det(world[:3, :3]) < 0:
                tri = tri[:, ::-1]
            material = src.doc['materials'][p['material']]
            if material.get('doubleSided'):                  # thin panels of the karts are drawn from both sides: the second side becomes real triangles
                tri = np.concatenate([tri, tri[:, ::-1] + len(pos)])
                pos, nor = np.concatenate([pos, pos]), np.concatenate([nor, -nor])
            row = np.round(colour_row(material, True) * 65535).astype('<u2')
            patches.append({'owner': src.names[up], 'node': node.get('name'), 'material': material['name'], 'pos': pos, 'nor': nor, 'col': np.repeat(row[None], len(pos), 0), 'tri': tri})
    corrected = likeness.correct(driver, patches)
    for p in patches:
        out.setdefault(p['owner'], []).append((p['pos'], p['nor'], p['col'], p['tri']))
    joined = {}
    for owner, parts in out.items():
        start = np.cumsum([0] + [len(p[0]) for p in parts])
        joined[owner] = tuple(np.concatenate([p[k] for p in parts]) for k in range(3)) + (np.concatenate([p[3] + s for p, s in zip(parts, start)]),)
    return joined, corrected


def add_rigid(w, name, part, frame):
    """A mesh in the space of `frame` (4x4 world matrix of its bone or hub)."""
    pos, nor, col, tri = part
    back = np.linalg.inv(frame)
    pos = (pos @ back[:3, :3].T + back[:3, 3]).astype('<f4')
    nor = (nor @ back[:3, :3].T).astype('<f4')
    keep, rank = weld([pos, nor, col])
    tri = rank[tri.reshape(-1)].reshape(-1, 3)
    w.doc['meshes'].append({'name': name, 'primitives': [{'mode': 4, 'material': 0, 'indices': w.add(tri, 'SCALAR', 5123), 'attributes': {
        'POSITION': w.add(pos[keep], 'VEC3', bounds=True), 'NORMAL': w.add(nor[keep], 'VEC3'), 'COLOR_0': w.add(col[keep], 'VEC4', 5123, normalized=True)}}]})
    return len(w.doc['meshes']) - 1, len(tri)


def kart_nodes(src):
    frames, nodes = {}, []
    for name in KART_BONES:
        world = src.world(src.index[name])
        frames[name] = world
        parent = KART_PARENT.get(name)
        local = np.linalg.inv(frames[parent]) @ world if parent else world
        node = {'name': name, 'translation': [round(float(v), 7) for v in local[:3, 3]]}
        if not np.allclose(local[:3, :3], np.eye(3), atol=1e-6):
            node['rotation'] = [float(v) for v in src.nodes[src.index[name]]['rotation']]
            if not np.allclose(matrix(node['rotation']), local[:3, :3], atol=1e-5):
                raise ValueError('unexpected rest pose of ' + name + ' in ' + src.path.name)
        nodes.append(node)
    for name, parent in KART_PARENT.items():
        nodes[KART_BONES.index(parent)].setdefault('children', []).append(KART_BONES.index(name))
    nodes.append({'name': 'kart', 'children': [0]})
    return nodes, frames


def write_kart(src, folder, slug, driver):
    parts, corrected = kart_parts(src, driver)
    nodes, frames = kart_nodes(src)
    clip_nodes = json.loads(json.dumps(nodes))
    w = Writer()
    w.doc.update(nodes=nodes, meshes=[], materials=[surface('Surface')], scene=0, scenes=[{'nodes': [len(KART_BONES)]}])
    count = {}
    for owner, name in (('chassis', 'body'), ('steering_column', 'steering'), ('steer_fl', 'knuckle_fl'), ('steer_fr', 'knuckle_fr')):
        if owner == 'chassis' and 'root' in parts:
            raise ValueError('a kart part without a chassis bone: ' + src.path.name)
        if owner in parts:
            mesh, count[name] = add_rigid(w, name, parts[owner], frames[owner])
            nodes[KART_BONES.index(owner)].setdefault('children', []).append(len(nodes))
            nodes.append({'name': name, 'mesh': mesh})
    w.doc['skins'] = [{'name': 'kart', 'joints': list(range(len(KART_BONES))), 'skeleton': 0,
                       'inverseBindMatrices': w.add(np.stack([np.linalg.inv(frames[b]).T.reshape(16) for b in KART_BONES]), 'MAT4')}]
    w.save(folder / (slug + '.glb'))
    hubs = {}
    for wheel in WHEELS:
        hub = src.world(src.index[wheel])
        if not np.allclose(hub[:3, :3], np.eye(3), atol=1e-5):
            raise ValueError('a wheel is turned in its rest pose: ' + src.path.name)
        hubs[wheel] = [round(float(v), 4) for v in hub[:3, 3]]
        w = Writer()
        w.doc.update(nodes=[{'name': wheel, 'mesh': 0}], meshes=[], materials=[surface('Surface')], scene=0, scenes=[{'nodes': [0]}])
        _, count[wheel] = add_rigid(w, wheel, parts[wheel], hub)
        w.save(folder / (slug + '-' + wheel.replace('_', '-') + '.glb'))
    # the clips: chassis and column as authored; the two steering bones turn about the vertical axis, so hanging them on the root changes nothing but the chassis' bounce
    seconds, steer, clips = {}, {}, {}
    ids = {src.index[b]: k for k, b in enumerate(KART_BONES)}
    for clip in KART_CLIPS:
        motion, grid, seconds[clip] = tracks(src, clip, set(ids))
        motion = {(ids[n], p): v for (n, p), v in motion.items() if not (KART_BONES[ids[n]].startswith('steer_') and p != 'rotation')}
        clips[clip] = motion, grid
        turn = motion.get((KART_BONES.index('steer_fl'), 'rotation'))
        if turn is not None:
            steer[clip] = (grid / grid[-1], 2 * np.arctan2(turn[:, 1], turn[:, 3]))
    needed = moving(clip_nodes, [motion for motion, _ in clips.values()])
    for clip, (motion, grid) in clips.items():
        write_clip(folder / (slug + '-animations') / (clip + '.glb'), clip_nodes, motion, grid, needed=needed)
    source = sum(src.doc['accessors'][p['indices']]['count'] // 3 for n in src.nodes if 'mesh' in n for p in src.doc['meshes'][n['mesh']]['primitives'])
    return hubs, seconds, steer_table(steer, src), {'triangles': source, 'parts': count, **({'likeness': True} if corrected else {})}


def rim(src):
    """Centre line of the steering wheel's rim in the space of `steering_column`, read from an imported kart; the wheel turns about that bone's Y axis."""
    mesh = next(m for m in src.doc['meshes'] if m['name'] == 'steering')
    v = np.concatenate([src.read(p['attributes']['POSITION']) for p in mesh['primitives']]).astype(float)
    radius, angle, line = np.hypot(v[:, 0], v[:, 2]), np.arctan2(v[:, 2], v[:, 0]), []
    for c in np.radians(np.arange(-175, 180, 10)):
        near = np.abs((angle - c + np.pi) % (2 * np.pi) - np.pi) < np.radians(15)
        if near.any() and radius[near].max() > .6 * radius.max():       # a wheel that is open at the bottom has no rim there
            ring = near & (radius > radius[near].max() - .035)
            r, h = (radius[ring].max() + radius[ring].min()) / 2, (v[ring, 1].max() + v[ring, 1].min()) / 2
            line.append((r * np.cos(c), h, r * np.sin(c)))
    return np.array(line)


def steer_table(steer, src):
    """Full lock in degrees and, per side, the clip cursor (0..1) at which the front wheels stand at 0, 1/64 .. 64/64 of it (the clips start gently:
    with 16 steps the wheels were up to 1.1 degrees behind the input close to the centre). `steer`: {clip: (cursor of every key,
    angle there)}; the last key of a clip can lie closer to its neighbour than the others, so a key's number does not tell its time."""
    lock = float(np.degrees(np.abs(steer['steer_left'][1]).max()))
    out = {'lock': round(lock, 2)}
    for side, sign in (('left', 1), ('right', -1)):
        at, curve = steer['steer_' + side]
        curve = sign * np.degrees(curve) / lock
        if curve[-1] < .98:
            raise ValueError('steer_%s does not end at full lock: %s' % (side, src.path.name))
        curve = np.maximum.accumulate(np.clip(curve, 0, 1))
        cursor = []
        for k in range(STEER_SAMPLES + 1):
            i = min(int(np.searchsorted(curve, min(k / STEER_SAMPLES, curve.max()) - 1e-9)), len(curve) - 1)
            f = 0 if i == 0 else 1 - (curve[i] - min(k / STEER_SAMPLES, curve[i])) / max(curve[i] - curve[i - 1], 1e-9)
            before = at[max(i - 1, 0)]
            cursor.append(round(float(np.clip(before + (at[i] - before) * f, 0, 1)), 4))
        out[side] = cursor
    return out


# --------------------------------------------------------------------------------------------------------------------------------------- main
def one(package, name):
    exports = sorted((package / name / 'exports').glob('*.glb'))
    find = lambda tail: next(p for p in exports if p.stem.endswith(tail))
    return find('_driver'), find('_kart')


def build(package, only=None, root=ROOT):
    import gestures                                          # it reads the clips written here with the tools of reaction_clips.py, which builds on this module
    manifest, hands = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {'racers': {}}, {}
    manifest['about'] = 'Written by tools/asset_import/forma_racers.py: the approved exports each driver and kart was built from, and what they contain.'
    for folder, driver, kart in RACERS:
        if only and driver not in only:
            continue
        driver_path, kart_path = one(package, folder)
        src, ksrc = Source(driver_path), Source(kart_path)
        for source, wanted in ((src, CLIPS), (ksrc, KART_CLIPS)):
            if set(source.clips) != set(wanted):
                raise ValueError('unexpected clips in ' + source.path.name)
        slug, kart_slug = driver.replace('_', '-'), kart.replace('_', '-')
        joints, targets, dreport = write_driver(src, root / 'assets/processed/drivers' / (slug + '.glb'))
        seconds = write_driver_clips(src, joints, targets, root / 'assets/processed/drivers' / (slug + '-animations'))
        hubs, kart_seconds, steer, kreport = write_kart(ksrc, root / 'assets/processed/karts', kart_slug, driver)
        hands[driver] = (driver, root / 'assets/processed/drivers' / (slug + '-animations'), root / 'assets/processed/karts' / (kart_slug + '.glb'),
                         root / 'assets/processed/karts' / (kart_slug + '-animations'), len(targets))
        for clip, length in kart_seconds.items():
            if abs(length - seconds[clip]) > 1e-3:
                raise ValueError('driver and kart clip differ in length: %s %s' % (driver, clip))
        manifest['racers'][driver] = {
            'kart': kart, 'source': {'driver': folder + '/exports/' + driver_path.name, 'driver_sha256': src.sha256,
                                     'kart': folder + '/exports/' + kart_path.name, 'kart_sha256': ksrc.sha256},
            'driver_mesh': dreport, 'kart_mesh': kreport, 'targets': targets, 'clips': {c: round(seconds[c], 4) for c in CLIPS},
            'wheels': hubs, 'steer': steer}
        print('%-18s %5d triangles (%d in the face), %d bones, %d targets | %-18s %5d triangles, lock %.1f deg' % (
            driver, dreport['triangles'], dreport['parts']['face']['triangles'], dreport['joints'], dreport['targets'], kart, kreport['triangles'], steer['lock']))
    with ProcessPoolExecutor() as pool:                       # one process per driver: laying the hands on the wheel takes two seconds each
        for driver, (grip, repaired) in zip(hands, pool.map(gestures.correct, *zip(*hands.values()))):
            manifest['racers'][driver].update(grip=grip, gestures=repaired)
    manifest['racers'] = {d: manifest['racers'][d] for _, d, _ in RACERS if d in manifest['racers']}
    return manifest


REACTIONS = ('react_gaze_left', 'react_gaze_right', 'react_nod', 'react_shake', 'react_surprise', 'react_confident', 'react_disappointed')
STEER_FIELDS = ('lock', 'left', 'right')


def wheel_radius(path):
    """The tyre's outer radius, measured on the imported wheel (its hub is the origin, its axle runs along X)."""
    src = Source(path)
    position = src.read(src.doc['meshes'][0]['primitives'][0]['attributes']['POSITION'])
    return round(float(np.hypot(position[:, 1], position[:, 2]).max()), 4)


def apply(manifest, root=ROOT):
    """Writes the numbers of the import into the hand-kept data: karts and driver figures in racers.json, their models in presentation.json.
    Names, handling, audio profiles, colours and pairings stay what they are."""
    racers_path, catalog_path = root / 'game/content/racers.json', root / 'assets/presentation.json'
    racers, catalog = json.loads(racers_path.read_text()), json.loads(catalog_path.read_text())
    models = {}
    for driver, entry in manifest['racers'].items():
        kart = entry['kart']
        slug, kart_slug = driver.replace('_', '-'), kart.replace('_', '-')
        mesh = 'assets/processed/drivers/' + slug + '.glb'
        models[slug] = {'category': 'drivers', 'model': mesh, 'factory': 'drivers_' + driver, 'materials': driver_materials(root / mesh), 'skeleton': mesh,
                        'animation_dir': 'assets/processed/drivers/' + slug + '-animations', 'clips': list(KART_CLIPS + REACTIONS), 'default_animation': 'drive_idle'}
        body = 'assets/processed/karts/' + kart_slug + '.glb'
        models[kart_slug] = {'category': 'karts', 'model': body, 'factory': 'karts_' + kart}
        models[kart_slug + '-body'] = {'category': 'wheels', 'model': body, 'factory': 'wheels_' + kart + '_body', 'skeleton': body,
                                       'animation_dir': 'assets/processed/karts/' + kart_slug + '-animations', 'clips': list(KART_CLIPS), 'default_animation': 'drive_idle'}
        for wheel in WHEELS:
            name = kart_slug + '-' + wheel.replace('_', '-')
            models[name] = {'category': 'wheels', 'model': 'assets/processed/karts/' + name + '.glb', 'factory': 'wheels_' + kart + '_' + wheel}
        radius = [wheel_radius(root / 'assets/processed/karts' / (kart_slug + '-' + w.replace('_', '-') + '.glb')) for w in WHEELS]
        old = racers['karts'][kart]
        new = {k: old[k] for k in ('id', 'display_name', 'model', 'factory')}
        new.update(body_factory='#wheels_' + kart + '_body', handling=old['handling'], seat=[0, 0, 0], wheels=[entry['wheels'][w] for w in WHEELS],
                   wheel_factories=['#wheels_' + kart + '_' + w for w in WHEELS], wheel_radius=radius[2], front_wheel_radius=radius[0],
                   steer={k: entry['steer'][k] for k in STEER_FIELDS}, audio_profile=old['audio_profile'], fixed_driver=old['fixed_driver'])
        racers['karts'][kart] = new
        figure = racers['driver_assets'][driver]
        figure.pop('animated', None)
        figure.update(motion_clips={r: r for r in REACTIONS}, clip_seconds=entry['clips'])
    # Every driver, kart and wheel model belongs to one of the twelve racers: an entry of a replaced racer goes, the environment stays.
    rest = {k: v for k, v in catalog.items() if v['category'] not in ('drivers', 'karts', 'wheels')}
    catalog_path.write_text(json.dumps({**models, **rest}, indent=2) + '\n')
    racers_path.write_text(json.dumps(racers, indent=2) + '\n')


def driver_materials(path):
    """Material slot -> material file, for the slots this driver has."""
    files = {'Surface': '/game/render/mika_skinned.material', 'SurfaceFace': '/game/render/driver_face.material', 'Glass': '/game/render/driver_glass.material'}
    return {m['name']: files[m['name']] for m in Source(path).doc['materials']}


def check(package):
    """The registered checksums still match the package (read only)."""
    manifest = json.loads(MANIFEST.read_text())
    bad = [d for d, r in manifest['racers'].items() for part in ('driver', 'kart')
           if hashlib.sha256((package / r['source'][part]).read_bytes()).hexdigest() != r['source'][part + '_sha256']]
    return bad


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('--package', type=Path, default=PACKAGE)
    parser.add_argument('--driver', action='append')
    parser.add_argument('--check', action='store_true', help='compare the package with the registered checksums, write nothing')
    args = parser.parse_args()
    if args.check:
        bad = check(args.package)
        print('FORMA RACERS ' + ('changed since the import: ' + ', '.join(sorted(set(bad))) if bad else 'match the registered exports'))
        raise SystemExit(bool(bad))
    manifest = build(args.package, args.driver)
    MANIFEST.write_text(json.dumps(manifest, indent=1) + '\n')
    apply(manifest)


if __name__ == '__main__':
    sys.exit(main())
