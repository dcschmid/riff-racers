#!/usr/bin/env python3
"""F05-T16: turn the parts of a module that are wound inside out. The engine culls back faces, so such a part is a hole from the front and shows its far wall from inside.

A module is a set of parts; a part is CLOSED when every edge belongs to exactly two triangles. For a closed part "outward" is not a matter of taste: all neighbours have to run the shared edge in opposite
directions, and the enclosed volume has to be positive. Triangles that break this swap two indices, and the normals of their vertices are turned with them. Nothing else changes: positions, colours, triangle
counts, names and the order of everything stay as they are, so placement, colliders, animation and footprint tables are unaffected. A vertex that a turned and a kept triangle share gets a copy for the turned one.
An OPEN part (a mountain without a floor, a rock wall without a back) is only touched when its own triangles contradict each other: then some of them are wrong for certain. Its outside is the side that gives a
positive volume once the rim is closed with a lid. Flat sheets (decals, cloths, rays, cards with a front and a back) have no such volume and are left alone, and so is an open part that agrees with itself.
Usage: wind_outward.py [--check] [name ...]   default: every module of the kit; --check only reports and ends with 1 when a part is wrong. Idempotent. `tests/test_frostfire_winding.py`
and `tests/test_module_winding.py` use it. A module with a .blend master needs the same turn there (live Blender), a crowd model in the library `crowd_build.py` reads."""
import json
import struct
import sys
from collections import defaultdict
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / 'assets/processed/metal'


def open_glb(data):
    size = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + size]), 28 + size


def reader(data, j, bin0, index):
    """(offset of element k, struct format) of an accessor."""
    acc = j['accessors'][index]
    view = j['bufferViews'][acc['bufferView']]
    fmt = '<%d%s' % ({'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[acc['type']], {5121: 'B', 5123: 'H', 5125: 'I', 5126: 'f'}[acc['componentType']])
    start, stride = bin0 + view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride') or struct.calcsize(fmt)
    return (lambda k: start + k * stride), fmt, acc['count']


BODY = .02                                                              # volume / area^1.5 of an open part that has an outside: a sphere has .094, a flat sheet 0


def flips(points, triangles):
    """The numbers of the triangles that have to be turned, and the number of parts they belong to."""
    key = {}
    spot = [key.setdefault(tuple(round(c, 4) for c in p), len(key)) for p in points]
    edges = defaultdict(list)
    for t, tri in enumerate(triangles):
        a, b, c = (spot[i] for i in tri)
        for u, v in ((a, b), (b, c), (c, a)):
            edges[min(u, v), max(u, v)].append((t, u < v))
    group = list(range(len(triangles)))                                 # triangles joined over the edges that only two of them use: one part each

    def root(t):
        while group[t] != t:
            group[t] = group[group[t]]
            t = group[t]
        return t
    for users in edges.values():
        if len(users) == 2:
            group[root(users[0][0])] = root(users[1][0])
    near = defaultdict(list)                                            # neighbour, and whether the two agree on the shared edge
    loose = set()
    for users in edges.values():
        mine = defaultdict(list)                                        # parts that only touch along an edge (the rays of a snowflake) are looked at one by one
        for t, way in users:
            mine[root(t)].append((t, way))
        for pair in mine.values():
            if len(pair) == 2:
                (s, one), (t, two) = pair
                near[s].append((t, one != two))
                near[t].append((s, one != two))
            else:
                loose.update(t for t, _ in pair)
    rim = defaultdict(set)                                              # the points of the open edges of a triangle
    for (u, v), users in edges.items():
        if len(users) == 1:
            rim[users[0][0]] |= {u, v}
    place = {k: points[i] for i, k in enumerate(spot)}
    seen, turn, count = {}, set(), 0
    for first in range(len(triangles)):
        if first in seen:
            continue
        seen[first] = False
        part, sound = [first], True
        for t in part:                                                  # grows while it is walked
            for other, agree in near[t]:
                want = seen[t] if agree else not seen[t]
                if other not in seen:
                    seen[other] = want
                    part.append(other)
                elif seen[other] != want:
                    sound = False                                       # a one-sided surface: no outside
        if not sound or len(part) < 4:
            continue
        lid = {k for t in part for k in rim[t]}
        is_open = bool(lid) or any(t in loose for t in part)
        if is_open and all(agree for t in part for _, agree in near[t]):
            continue
        o = [sum(place[k][c] for k in lid) / len(lid) for c in range(3)] if lid else points[triangles[first][0]]   # seen from the middle of the lid, the lid itself adds nothing
        volume = area = 0.0
        for t in part:
            a, b, c = ([points[i][k] - o[k] for k in range(3)] for i in triangles[t])
            v = a[0] * (b[1] * c[2] - b[2] * c[1]) + a[1] * (b[2] * c[0] - b[0] * c[2]) + a[2] * (b[0] * c[1] - b[1] * c[0])
            volume += -v if seen[t] else v
            p, q = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
            area += ((p[1] * q[2] - p[2] * q[1]) ** 2 + (p[2] * q[0] - p[0] * q[2]) ** 2 + (p[0] * q[1] - p[1] * q[0]) ** 2) ** .5 / 2
        if is_open and abs(volume) / 6 < BODY * area ** 1.5:
            continue
        wrong_ones = {t for t in part if seen[t] != (volume < 0)}
        if wrong_ones and abs(volume) > 1e-6:
            turn |= wrong_ones
            count += 1
    return turn, count


def with_copies(data, prim, copies, corners):
    """The file with a copy of the vertices `copies` at the end of a primitive, and `corners` {place in the index list: vertex} written. Every accessor gets a view of its own, tightly packed."""
    j, bin0 = open_glb(data)
    if len(j['meshes']) != 1 or {'images', 'skins', 'animations'} & set(j) or any('sparse' in a for a in j['accessors']):
        raise SystemExit('only plain models can get new vertices')
    prim = j['meshes'][0]['primitives'][prim]
    blob, views = b'', []
    for number, acc in enumerate(j['accessors']):
        at, fmt, n = reader(data, j, bin0, number)
        rows = [bytes(data[at(k):at(k) + struct.calcsize(fmt)]) for k in range(n)]
        if number in prim['attributes'].values():
            rows += [rows[i] for i in copies]
            if len(rows) > 65535:
                raise SystemExit('too many vertices for 16 bit indices')
        elif number == prim['indices']:
            for k, i in corners.items():
                rows[k] = struct.pack(fmt, i)
        old = j['bufferViews'][acc['bufferView']]
        part = b''.join(rows)
        views.append({'buffer': 0, 'byteLength': len(part), 'byteOffset': len(blob), **({'target': old['target']} if 'target' in old else {})})
        blob += part + bytes(-len(part) % 4)
        acc.update(bufferView=number, count=len(rows))
        acc.pop('byteOffset', None)
    j['bufferViews'], j['buffers'] = views, [{'byteLength': len(blob)}]
    head = json.dumps(j, separators=(',', ':')).encode()
    head += b' ' * (-len(head) % 4)
    return struct.pack('<4sIIII', b'glTF', 2, 28 + len(head) + len(blob), len(head), 0x4E4F534A) + head + struct.pack('<II', len(blob), 0x004E4942) + blob


def turned(data):
    """(the file with every part wound outward, number of parts turned, number of triangles turned)."""
    data = bytearray(data)
    j, bin0 = open_glb(data)
    parts = triangles_turned = 0
    for mesh in j['meshes']:
        for p_number, prim in enumerate(mesh['primitives']):
            at_p, fp, n = reader(data, j, bin0, prim['attributes']['POSITION'])
            at_n, fn, _ = reader(data, j, bin0, prim['attributes']['NORMAL'])
            at_i, fi, m = reader(data, j, bin0, prim['indices'])
            points = [struct.unpack_from(fp, data, at_p(k)) for k in range(n)]
            index = [struct.unpack_from(fi, data, at_i(k))[0] for k in range(m)]
            triangles = [tuple(index[k:k + 3]) for k in range(0, m, 3)]
            turn, count = flips(points, triangles)
            if not turn:
                continue
            both = sorted({i for t in turn for i in triangles[t]} & {i for t, tri in enumerate(triangles) if t not in turn for i in tri})
            if both:
                new = {i: n + k for k, i in enumerate(both)}
                split = with_copies(data, p_number, both, {3 * t + k: new[i] for t in turn for k, i in enumerate(triangles[t]) if i in new})
                done, more, faces = turned(split)                       # the same places, so the same triangles; now none of them shares a vertex
                return done, parts + more, triangles_turned + faces
            for t in turn:
                a, b, c = triangles[t]
                struct.pack_into(fi, data, at_i(3 * t + 1), c)
                struct.pack_into(fi, data, at_i(3 * t + 2), b)
            for t in turn:                                              # a normal that looked along the old, wrong side turns with the face; one that was right already stays
                a, b, c = triangles[t]
                p, q, r = points[a], points[c], points[b]
                u, v = [q[k] - p[k] for k in range(3)], [r[k] - p[k] for k in range(3)]
                face = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
                for i in (a, b, c):
                    normal = struct.unpack_from(fn, data, at_n(i))
                    if sum(x * y for x, y in zip(normal, face)) < 0:
                        struct.pack_into(fn, data, at_n(i), *(-x for x in normal))
            parts += count
            triangles_turned += len(turn)
    return bytes(data), parts, triangles_turned


def wrong(path):
    """Number of parts of a module that are wound inside out."""
    return turned(Path(path).read_bytes())[1]


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or [p.stem for p in sorted(KIT.glob('*.glb'))]
    total = 0
    for name in names:
        file = KIT / (name + '.glb')
        new, parts, triangles = turned(file.read_bytes())
        if parts:
            total += parts
            print(f'{name}: {parts} parts, {triangles} triangles')
            if '--check' not in sys.argv:
                file.write_bytes(new)
    sys.exit(1 if total and '--check' in sys.argv else 0)
