#!/usr/bin/env python3
"""C03-T02: swap the cross on the Cathedral banners and flags for an abstract organ-pipe mark ("keine realen sakralen Symbole", Sprint 6 world-1 art rule).

The cross of `cath-banner-a` (three boxes: stem, arm, finial) and of `cath-flag-a/-b` (two boxes: stem, arm) is the only gold / silver geometry of that colour on the cloth, in one run of 24-vertex
boxes. Each box is moved to a new axis-aligned extent in place: vertex count, indices, normals, colours, materials, node names and every other box stay as they were, so the placement, the sway animation and the
footprint tables are unaffected. Three pipes of rising and falling height on the banner, two on the flag; the mark stays inside the old cross' bounding box.
Usage: emblem_swap.py [--check]   (idempotent: a box maps onto its target extent whatever it is now)"""
import json, struct, sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / 'assets/processed/metal'
# asset -> (colour of the mark, first vertex, [(x0, x1, y0, y1) per box])
PIPE = .34
TARGETS = {
    'cath-banner-a': ((65535, 45875, 19661, 0), 102,
                      [(-.48 - PIPE / 2, -.48 + PIPE / 2, 5.10, 6.80), (-PIPE / 2, PIPE / 2, 5.10, 7.75), (.48 - PIPE / 2, .48 + PIPE / 2, 5.10, 6.80)]),
    'cath-flag-a': ((56360, 53739, 45875, 49151), 150, [(1.05 - .14, 1.05 + .14, 6.15, 7.15), (1.40 - .14, 1.40 + .14, 6.15, 7.75)]),
    'cath-flag-b': ((56360, 47185, 26214, 49151), 150, [(1.05 - .14, 1.05 + .14, 6.15, 7.15), (1.40 - .14, 1.40 + .14, 6.15, 7.75)]),
}


def split(data):
    jl = struct.unpack('<I', data[12:16])[0]
    j = json.loads(data[20:20 + jl])
    off = 20 + jl
    return j, off + 8                       # the BIN chunk payload starts after its 8-byte header


def swap(name, check=False):
    path = KIT / (name + '.glb')
    data = bytearray(path.read_bytes())
    j, bin0 = split(data)
    prim = j['meshes'][0]['primitives'][0]
    pa, ca = j['accessors'][prim['attributes']['POSITION']], j['accessors'][prim['attributes']['COLOR_0']]

    def at(acc, k, comps, fmt):
        bv = j['bufferViews'][acc['bufferView']]
        stride = bv.get('byteStride') or comps * struct.calcsize(fmt)
        return bin0 + bv.get('byteOffset', 0) + acc.get('byteOffset', 0) + k * stride
    color, first, boxes = TARGETS[name]
    for b, (x0, x1, y0, y1) in enumerate(boxes):
        ids = range(first + 24 * b, first + 24 * b + 24)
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
            for a in (0, 1):
                q[a] = target[a][0] if abs(p[a] - lo[a]) < abs(p[a] - hi[a]) else target[a][1]
            struct.pack_into('<3f', data, at(pa, k, 3, 'f'), *q)
    if not check:
        path.write_bytes(bytes(data))
    return len(boxes)


if __name__ == '__main__':
    for asset in TARGETS:
        print(asset, swap(asset, '--check' in sys.argv), 'boxes')
