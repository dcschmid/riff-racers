#!/usr/bin/env python3
"""C03-T02: swap the cross on the Cathedral banners and flags for an abstract organ-pipe mark ("keine realen sakralen Symbole", Sprint 6 world-1 art rule).

The cross of `cath-banner-a` (three boxes: stem, arm, finial) and of `cath-flag-a/-b` (two boxes: stem, arm) is the only gold / silver geometry of that colour on the cloth, in one run of 24-vertex
boxes. Each box is moved to a new axis-aligned extent in place: vertex count, indices, normals, colours, materials, node names and every other box stay as they were, so the placement, the sway animation and the
footprint tables are unaffected. Three pipes of rising and falling height on the banner, two on the flag; the mark stays inside the old cross' bounding box.
(C03-T16) The gable end `cath-pit-bay-end` of C03-T13 had a glowing mullion and transom in its lancet window, which is a cross again: the two bars become three pipes, so one box is appended (a copy of
the first one, 24 vertices and 12 triangles, at the end of the file). `tests/test_cathedral_emblems.py` searches every Cathedral module for a glowing or woven cross.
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


if __name__ == '__main__':
    for asset in TARGETS:
        print(asset, swap(asset, '--check' in sys.argv), 'boxes')
