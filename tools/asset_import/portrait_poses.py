#!/usr/bin/env python3
"""Static, posed copies of the game's own driver and kart models, the input of the roster portraits and the co-op pictures (docs/forma-racers.md).

    python3 tools/asset_import/portrait_poses.py OUT_DIR

Writes one GLB per driver (standing, first frame of `standing_idle`) and one per starter pair (`coop-1`, `coop-2`: seated, first frame of `drive_idle`, kart body, four wheels), plus
info.json with the figure heights. Colours are converted to linear light, and the parts are split into `lit`, `glow` (surface code 0) and `glass`, so the live Blender session needs only
three materials. The render recipe (camera, lights, samples) is in assets/processed/ui/career-art.json and coop-previews.json. Nothing in assets/ is written.
"""
import json, struct, sys
from pathlib import Path

import numpy as np

import forma_racers as F

ROOT = Path(__file__).resolve().parents[2]
WHEELS = ('fr', 'fl', 'rr', 'rl')          # the order of `wheels` in racers.json


def linear(c):
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def pose(model, clip, t):
    """World matrix of every node of `model` with `clip` (a Source with one clip) at time t, and the morph weights."""
    values = {}
    if clip:
        for c in clip.doc['animations'][0]['channels']:
            s = clip.doc['animations'][0]['samplers'][c['sampler']]
            times, v, path = clip.read(s['input'])[:, 0].astype(float), clip.read(s['output']), c['target']['path']
            if path == 'weights': v = v.reshape(len(times), -1)
            values[('' if path == 'weights' else clip.names[c['target']['node']], path)] = F.sample(times - times[0], v, np.array([t]), path == 'rotation')[0]
    done = {}

    def world(i):
        if i not in done:
            node = dict(model.nodes[i])
            for path in ('translation', 'rotation', 'scale'):
                if (model.names[i], path) in values: node[path] = values[(model.names[i], path)]
            parent = model.parent.get(i)
            done[i] = (world(parent) if parent is not None else np.eye(4)) @ F.local_matrix(node)
        return done[i]
    return world, values.get(('', 'weights'))


def skinned(model, prim, world, weights):
    skin, a = model.doc['skins'][0], prim['attributes']
    bind = model.read(skin['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)
    joints = np.stack([world(j) @ bind[k] for k, j in enumerate(skin['joints'])])
    p = model.read(a['POSITION']).astype(float).copy()
    for target, w in zip(prim.get('targets', ()), weights if weights is not None else ()):
        if abs(w) > 1e-9: p += w * model.read(target['POSITION'])
    m = np.einsum('vk,vkab->vab', model.read(a['WEIGHTS_0']).astype(float), joints[model.read(a['JOINTS_0'])])
    return np.einsum('vab,vb->va', m, np.c_[p, np.ones(len(p))])[:, :3]


def corners(model, prim, points):
    """Flat-shaded triangle corners: positions, normals, colours."""
    index = model.read(prim['indices']).reshape(-1).astype(int)
    t = points[index].reshape(-1, 3, 3)
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); size = np.linalg.norm(n, axis=1); ok = size > 1e-12
    n = np.repeat((n[ok] / size[ok, None])[:, None], 3, 1).reshape(-1, 3)
    c = model.read(prim['attributes']['COLOR_0']).astype(float)
    if c.max() > 1.5: c = c / (255 if c.max() < 256 else 65535)
    return t[ok].reshape(-1, 3), n, c[index].reshape(-1, 3, 4)[ok].reshape(-1, 4)


def driver(slug, name, t=0):
    base = ROOT / 'assets/processed/drivers'
    model, clip = F.Source(base / (slug + '.glb')), F.Source(base / (slug + '-animations') / (name + '.glb'))
    world, weights = pose(model, clip, t)
    prims = [(n['name'], model.doc['meshes'][n['mesh']]['primitives'][0]) for n in model.nodes if 'mesh' in n]
    return [(name,) + corners(model, p, skinned(model, p, world, weights)) for name, p in prims], world(model.index['head'])[:3, 3]


def rigid(path, matrix=np.eye(4), clip=None):
    model = F.Source(path)
    world, _ = pose(model, F.Source(clip) if clip else None, 0)
    out = []
    for i, node in enumerate(model.nodes):
        for prim in model.doc['meshes'][node['mesh']]['primitives'] if 'mesh' in node else ():
            p = model.read(prim['attributes']['POSITION']).astype(float)
            out.append(('kart',) + corners(model, prim, ((matrix @ world(i)) @ np.c_[p, np.ones(len(p))].T).T[:, :3]))
    return out


def groups(parts):
    out = {k: ([], [], []) for k in ('lit', 'glow', 'glass')}
    for name, p, n, c in parts:
        code, c = c[:, 3], np.c_[linear(c[:, :3]), np.ones(len(c))]
        glass = np.full(len(p), name == 'glass')
        for key, mask in (('glass', glass), ('glow', (code < .1) & ~glass), ('lit', (code >= .1) & ~glass)):
            for rows, values in zip(out[key], (p, n, c)): rows.append(values[mask])
    return {k: tuple(np.concatenate(x) for x in v) for k, v in out.items()}


def write(path, parts):
    doc = {'asset': {'version': '2.0'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'materials': [], 'accessors': [], 'bufferViews': []}
    data = bytearray()

    def add(a, kind, bounds=False):
        a = a.astype('<f4')
        doc['bufferViews'].append({'buffer': 0, 'byteOffset': len(data), 'byteLength': a.nbytes}); data.extend(a.tobytes())
        entry = {'bufferView': len(doc['bufferViews']) - 1, 'componentType': 5126, 'count': len(a), 'type': kind}
        if bounds: entry.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        doc['accessors'].append(entry)
        return len(doc['accessors']) - 1
    for name, (p, n, c) in groups(parts).items():
        if not len(p): continue
        doc['materials'].append({'name': name})
        attributes = {'POSITION': add(p, 'VEC3', True), 'NORMAL': add(n, 'VEC3'), 'COLOR_0': add(c, 'VEC4')}
        doc['meshes'].append({'name': name, 'primitives': [{'attributes': attributes, 'material': len(doc['materials']) - 1}]})
        doc['nodes'].append({'name': name, 'mesh': len(doc['meshes']) - 1}); doc['scenes'][0]['nodes'].append(len(doc['nodes']) - 1)
    doc['buffers'] = [{'byteLength': len(data)}]
    text = json.dumps(doc).encode(); text += b' ' * (-len(text) % 4)
    path.write_bytes(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(data)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(data), b'BIN\0') + bytes(data))


def main(out):
    out.mkdir(parents=True, exist_ok=True)
    racers, info = json.loads((ROOT / 'game/content/racers.json').read_text()), {}
    for d in json.loads(F.MANIFEST.read_text())['racers']:
        parts, head = driver(d.replace('_', '-'), 'standing_idle')
        write(out / (d + '.glb'), parts)
        info[d] = {'top': round(max(float(p[1][:, 1].max()) for p in parts), 4), 'head': round(float(head[1]), 4)}
    base = ROOT / 'assets/processed/karts'
    for n, entry in enumerate(racers['entries'][:2], 1):
        kart = entry['kart'].replace('_', '-')
        parts, _ = driver(entry['driver'].replace('_', '-'), 'drive_idle')
        parts += rigid(base / (kart + '.glb'), clip=base / (kart + '-animations') / 'drive_idle.glb')
        for wheel, at in zip(WHEELS, racers['karts'][entry['kart']]['wheels']):
            matrix = np.eye(4); matrix[:3, 3] = at
            parts += rigid(base / (kart + '-wheel-' + wheel + '.glb'), matrix)
        write(out / ('coop-%d.glb' % n), parts)
        info['coop-%d' % n] = [entry['driver'], entry['kart']]
    (out / 'info.json').write_text(json.dumps(info, indent=1) + '\n')
    print('PORTRAIT POSES %d drivers, 2 co-op pairs -> %s' % (len(info) - 2, out))


if __name__ == '__main__':
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    main(Path(sys.argv[1]))
