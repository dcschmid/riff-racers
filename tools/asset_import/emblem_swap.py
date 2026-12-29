#!/usr/bin/env python3
"""C03-T02: swap the cross on the Cathedral banners and flags for an abstract organ-pipe mark ("keine realen sakralen Symbole", Sprint 6 world-1 art rule).

The cross of `cath-banner-a` (three boxes: stem, arm, finial) and of `cath-flag-a/-b` (two boxes: stem, arm) is the only gold / silver geometry of that colour on the cloth, in one run of 24-vertex
boxes. Each box is moved to a new axis-aligned extent in place: vertex count, indices, normals, colours, materials, node names and every other box stay as they were, so the placement, the sway animation and the
footprint tables are unaffected. Three pipes of rising and falling height on the banner, two on the flag; the mark stays inside the old cross' bounding box.
(C03-T16) The gable end `cath-pit-bay-end` of C03-T13 had a glowing mullion and transom in its lancet window, which is a cross again: the two bars become three pipes, so one box is appended (a copy of
the first one, 24 vertices and 12 triangles, at the end of the file). `tests/test_cathedral_emblems.py` searches every Cathedral module for a glowing or woven cross.
(F05-T16) The pennants `ff-flag-a/-b` carried a long and a short pale bar, on red cloth nearly the flag of Denmark, and the long bar stuck out into the notch of the swallowtail: each bar becomes a lozenge, the
mark of the snow barriers of that track. A lozenge is the same 24-vertex box with its corners in the middle of the old sides (`LOZENGES`, centre and half size along x and y, thickness kept).
`tests/test_frostfire_emblems.py` holds them inside the cloth.
(F05-T16) The name on the back of `ff-start-gate` lay across the emblem and hung into the opening under the arch, so that a driver on the grid saw pale splinters of it, mirrored: its two words move beside
the emblem, onto the wall between the ribs, like FROST and FIRE on the front (`WORDS`).
Usage: emblem_swap.py [--check]   (idempotent: a box maps onto its target extent whatever it is now)"""
import json, struct, sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / 'assets/processed/metal'
# asset -> (colour of the mark, first vertex of each box, [(across0, across1, y0, y1) per box], the axis across the mark: 0 = x, 2 = z)
PIPE = .34
TARGETS = {
    'cath-banner-a': ((65535, 45875, 19661, 0), (102, 126, 150),
                      [(-.48 - PIPE / 2, -.48 + PIPE / 2, 5.10, 6.80), (-PIPE / 2, PIPE / 2, 5.10, 7.75), (.48 - PIPE / 2, .48 + PIPE / 2, 5.10, 6.80)], 0),
    'cath-flag-a': ((56360, 53739, 45875, 49151), (150, 174), [(1.05 - .14, 1.05 + .14, 6.15, 7.15), (1.40 - .14, 1.40 + .14, 6.15, 7.75)], 0),
    'cath-flag-b': ((56360, 47185, 26214, 49151), (150, 174), [(1.05 - .14, 1.05 + .14, 6.15, 7.15), (1.40 - .14, 1.40 + .14, 6.15, 7.75)], 0),
    'cath-pit-bay-end': ((65535, 49344, 23038, 0), (630, 654, 846), [(-.64, -.36, 1.45, 4.10), (-.14, .14, 1.45, 5.15), (.36, .64, 1.45, 4.10)], 2),
}

# asset -> (colour of the mark, first vertex of each box, [(middle x, middle y, half width, half height) per box])
LOZENGES = {name: ((58982, 57671, 52428, 49151), (102, 126), [(1.15, 6.90, .50, .64), (2.12, 6.90, .24, .31)]) for name in ('ff-flag-a', 'ff-flag-b')}

# asset -> (behind this z, the words from the left end of the model: [(model x up to which the word reaches, middle x, middle y, height)])
WORDS = {'ff-start-gate': (-3.3, [(-5., -12.75, 31.5, 1.55), (99., 15.75, 31.5, 1.55)])}


def split(data):
    jl = struct.unpack('<I', data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    off = 20 + jl
    return j, off + 8                       # the BIN chunk payload starts after its 8-byte header


def append_box(data, first):
    """The file with a copy of the box whose 24 vertices start at `first`, at the end of its only primitive: every attribute and the 12 triangles."""
    j, bin0 = split(data)
    prim, blob = j['meshes'][0]['primitives'][0], bytearray()
    count = j['accessors'][prim['attributes']['POSITION']]['count']
    for index, acc in enumerate(j['accessors']):
        bv = j['bufferViews'][acc['bufferView']]
        size = bv['byteLength'] // acc['count']
        start = bin0 + bv.get('byteOffset', 0)
        part = bytes(data[start:start + bv['byteLength']])
        if index == prim['indices']:
            assert size == 2, 'expected 16-bit indices'
            every = struct.unpack('<%dH' % acc['count'], part)
            box = [i for t in range(0, len(every), 3) if all(first <= i < first + 24 for i in every[t:t + 3]) for i in every[t:t + 3]]
            assert len(box) == 36, 'the 24 vertices are not one box'
            part += struct.pack('<36H', *(i - first + count for i in box))
            acc['count'] += 36
        else:
            part += part[first * size:(first + 24) * size]
            acc['count'] += 24
        blob += b'\0' * (-len(blob) % 4)
        bv['byteOffset'], bv['byteLength'] = len(blob), len(part)
        blob += part
    blob += b'\0' * (-len(blob) % 4)
    j['buffers'][0]['byteLength'] = len(blob)
    text = json.dumps(j, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    return bytearray(struct.pack('<4sII', b'glTF', 2, 28 + len(text) + len(blob)) + struct.pack('<I4s', len(text), b'JSON') + text + struct.pack('<I4s', len(blob), b'BIN\0') + blob)


def swap(name, check=False):
    path = KIT / (name + '.glb')
    data = bytearray(path.read_bytes())
    color, firsts, boxes, across = TARGETS[name]
    j, bin0 = split(data)
    while j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['POSITION']]['count'] < max(firsts) + 24:
        data = append_box(data, firsts[0])
        j, bin0 = split(data)
    prim = j['meshes'][0]['primitives'][0]
    pa, ca = j['accessors'][prim['attributes']['POSITION']], j['accessors'][prim['attributes']['COLOR_0']]

    def at(acc, k, comps, fmt):
        bv = j['bufferViews'][acc['bufferView']]
        stride = bv.get('byteStride') or comps * struct.calcsize(fmt)
        return bin0 + bv.get('byteOffset', 0) + acc.get('byteOffset', 0) + k * stride
    for first, (x0, x1, y0, y1) in zip(firsts, boxes):
        ids = range(first, first + 24)
        for k in ids:                                                       # the run must be the mark, or something else changed since this script was written
            got = struct.unpack_from('<4H', data, at(ca, k, 4, 'H'))
            if got != color:
                raise SystemExit(f'{name}: vertex {k} is not the emblem colour {color}, got {got}')
        pos = [struct.unpack_from('<3f', data, at(pa, k, 3, 'f')) for k in ids]
        lo = [min(p[a] for p in pos) for a in range(3)]
        hi = [max(p[a] for p in pos) for a in range(3)]
        target = ((x0, x1), (y0, y1))
        for k, p in zip(ids, pos):
            q = list(p)
            for a, (t0, t1) in zip((across, 1), target):
                q[a] = t0 if abs(p[a] - lo[a]) < abs(p[a] - hi[a]) else t1
            struct.pack_into('<3f', data, at(pa, k, 3, 'f'), *q)
    if not check:
        path.write_bytes(bytes(data))
    return len(boxes)


def lozenge(name, check=False):
    """Turn each box of the mark into a lozenge in the plane of the cloth (x, y); z, colours, indices and every other part stay, the normals of the box follow its faces."""
    path = KIT / (name + '.glb')
    data = bytearray(path.read_bytes())
    color, firsts, shapes = LOZENGES[name]
    j, bin0 = split(data)
    prim = j['meshes'][0]['primitives'][0]

    def start(index):
        acc = j['accessors'][index]
        return bin0 + j['bufferViews'][acc['bufferView']].get('byteOffset', 0) + acc.get('byteOffset', 0)
    pos, normal, col, ind = (start(i) for i in (*(prim['attributes'][k] for k in ('POSITION', 'NORMAL', 'COLOR_0')), prim['indices']))
    every = struct.unpack_from('<%dH' % j['accessors'][prim['indices']]['count'], data, ind)
    for first, (x, y, rx, ry) in zip(firsts, shapes):
        ids = range(first, first + 24)
        if any(struct.unpack_from('<4H', data, col + 8 * k) != color for k in ids):
            raise SystemExit(f'{name}: the box at vertex {first} is not the mark')
        old = {k: struct.unpack_from('<3f', data, pos + 12 * k) for k in ids}
        lo, hi = ([side(p[a] for p in old.values()) for a in (0, 1)] for side in (min, max))
        new = {}
        for k, p in old.items():
            u, v = (round((2 * p[a] - lo[a] - hi[a]) / (hi[a] - lo[a])) for a in (0, 1))                       # -1, 0, 1: a corner of a box has two of them, a corner of a lozenge one
            if u and v:
                u, v = (u if u == v else 0), (0 if u == v else v)                                               # an eighth of a turn: every corner moves to the next side
            new[k] = (x + u * rx, y + v * ry, p[2])
            struct.pack_into('<3f', data, pos + 12 * k, *new[k])
        for t in range(0, len(every), 3):
            a, b, c = every[t:t + 3]
            if a in new:
                e, f = [new[b][i] - new[a][i] for i in range(3)], [new[c][i] - new[a][i] for i in range(3)]
                n = (e[1] * f[2] - e[2] * f[1], e[2] * f[0] - e[0] * f[2], e[0] * f[1] - e[1] * f[0])
                size = sum(i * i for i in n) ** .5
                for k in (a, b, c):
                    struct.pack_into('<3f', data, normal + 12 * k, *(i / size for i in n))
    if not check:
        path.write_bytes(bytes(data))
    return len(shapes)


def words(name, check=False):
    """Move and scale the pale words on the back of a gate (evenly, so the normals stay); the upright rib of the emblem has the same colour and stays."""
    path = KIT / (name + '.glb')
    data = bytearray(path.read_bytes())
    j, bin0 = split(data)
    behind, places = WORDS[name]
    prim = j['meshes'][0]['primitives'][0]
    acc = {key: j['accessors'][prim['attributes'][key]] for key in ('POSITION', 'COLOR_0')}
    start = {key: bin0 + j['bufferViews'][a['bufferView']].get('byteOffset', 0) + a.get('byteOffset', 0) for key, a in acc.items()}
    points = list(struct.iter_unpack('<3f', data[start['POSITION']:start['POSITION'] + 12 * acc['POSITION']['count']]))
    colours = list(struct.iter_unpack('<4H', data[start['COLOR_0']:start['COLOR_0'] + 8 * acc['COLOR_0']['count']]))
    pale = [k for k, (p, c) in enumerate(zip(points, colours)) if min(c[:3]) > 45000 and c[3] == 0 and p[2] < behind and 27.7 < p[1] < 38.3]
    first = -99.
    for reach, x, y, height in places:
        ids = [k for k in pale if first < points[k][0] <= reach]
        (x0, x1), (y0, y1) = ((min(points[k][a] for k in ids), max(points[k][a] for k in ids)) for a in (0, 1))
        size = height / (y1 - y0)
        if abs(size - 1) > 1e-4 or abs((x0 + x1) / 2 - x) > 1e-3 or abs((y0 + y1) / 2 - y) > 1e-3:
            for k in ids:
                px, py, pz = points[k]
                struct.pack_into('<3f', data, start['POSITION'] + 12 * k, x + (px - (x0 + x1) / 2) * size, y + (py - (y0 + y1) / 2) * size, pz)
        first = reach
    if not check:
        path.write_bytes(bytes(data))
    return len(places)


if __name__ == '__main__':
    for asset in TARGETS:
        print(asset, swap(asset, '--check' in sys.argv), 'boxes')
    for asset in LOZENGES:
        print(asset, lozenge(asset, '--check' in sys.argv), 'lozenges')
    for asset in WORDS:
        print(asset, words(asset, '--check' in sys.argv), 'words')
