#!/usr/bin/env python3
"""C03-T02 (owner go-ahead): "Kerzenlicht-Aequivalente ohne echtes Feuer nahe Strecke". The flames of the Cathedral torch stands, braziers and the animated nave flame are squashed in place into a low, steady candle-gold glow:
the tall orange teardrops become a squat lamp-like lens in Candle Gold with a pale core (the lamp shape stays emissive, vertex alpha 0). Vertex count, indices, normals, node names and the stone parts are untouched,
so placement, light rules and footprints keep working.
For each flame run (the three fire colours, in place): y' = base + (y - base) * HEIGHT, x/z' = centre + (x/z - centre) * WIDTH, colours remapped. Idempotent: a model that no longer holds the fire colours is reported as done.
Usage: candle_swap.py [--check]"""
import json, struct, sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / 'assets/processed/metal'
ORANGE, YELLOW, CORE, COALS = (65535, 34078, 11796, 0), (65535, 43253, 17039, 0), (65535, 56360, 32768, 0), (65535, 30146, 10486, 0)
GOLD, PALE, WHITE = (65535, 47800, 19300, 0), (65535, 54500, 28500, 0), (65535, 61500, 45500, 0)
REMAP = {ORANGE: GOLD, YELLOW: PALE, CORE: WHITE, COALS: GOLD}
HEIGHT, WIDTH = .40, .85
ASSETS = ('cath-torch', 'cath-brazier', 'flame-nave')


def split(data):
    jl = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + jl]), 20 + jl + 8


def bounds(data, j, bin0, pa, at):
    """Recompute the POSITION accessor's min / max from the (patched) data; returns the rewritten GLB bytes, or None when they already match."""
    pts = [struct.unpack_from('<3f', data, at(pa, k, 3, 'f')) for k in range(pa['count'])]
    lo, hi = [min(p[a] for p in pts) for a in range(3)], [max(p[a] for p in pts) for a in range(3)]
    if all(abs(a - b) < 1e-6 for a, b in zip(lo + hi, pa['min'] + pa['max'])):
        return None
    pa['min'], pa['max'] = [float(v) for v in lo], [float(v) for v in hi]
    text = json.dumps(j, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    old_jl = struct.unpack('<I', data[12:16])[0]
    rest = bytes(data[20 + old_jl:])
    out = bytearray(data[:12]) + struct.pack('<I', len(text)) + data[16:20] + text + rest
    struct.pack_into('<I', out, 8, len(out))
    return out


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
    cols = [struct.unpack_from('<4H', data, at(ca, k, 4, 'H')) for k in range(ca['count'])]
    fire = [k for k, c in enumerate(cols) if c in (ORANGE, YELLOW, CORE)]
    fixed = bounds(data, j, bin0, pa, at)                 # the glTF validator (and the Defold build) rejects stale min / max: recompute them whatever the colours say
    if not fire:
        if fixed and not check:
            path.write_bytes(bytes(fixed))
        return 0
    pos = {k: struct.unpack_from('<3f', data, at(pa, k, 3, 'f')) for k in fire}
    base = min(p[1] for p in pos.values())
    cx = (min(p[0] for p in pos.values()) + max(p[0] for p in pos.values())) / 2
    cz = (min(p[2] for p in pos.values()) + max(p[2] for p in pos.values())) / 2
    for k, p in pos.items():
        struct.pack_into('<3f', data, at(pa, k, 3, 'f'), cx + (p[0] - cx) * WIDTH, base + (p[1] - base) * HEIGHT, cz + (p[2] - cz) * WIDTH)
    for k, c in enumerate(cols):
        if c in REMAP and (c != COALS or name == 'cath-brazier'):
            struct.pack_into('<4H', data, at(ca, k, 4, 'H'), *REMAP[c])
    if not check:
        path.write_bytes(bytes(bounds(data, j, bin0, pa, at) or data))
    return len(fire)


if __name__ == '__main__':
    for asset in ASSETS:
        print(asset, swap(asset, '--check' in sys.argv), 'flame vertices')
