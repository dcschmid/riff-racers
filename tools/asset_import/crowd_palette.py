#!/usr/bin/env python3
"""C03-T04: the Cathedral grandstand crowd in the track's own colours, and no two stands alike.

The five stands of the start / finish straight carried a rainbow crowd (red, green, teal, blue, ochre shirts) and only two different crowds (`crowd-cath-stand-a` / `-b`, three and two times).
The clothing of the Cathedral Circuit is Indigo / Amethyst / Cold Silver / Candle Gold (docs/art-style.md, ART_DIRECTION World 1) with the dark robes and the ivory of the pilgrims kept.

1. `crowd-cath-stand-a` / `-b` and the baked structures `cath-stand-a` / `-b` (their banners): the saturated cloth colours become the four family colours in place; b is shifted by one family step.
   Skin, hair, shoes, stone, iron and the candle lamps are not touched. Idempotent: a model that no longer holds the old saturated colours is left alone.
2. Variants written from the converted a / b (always overwritten, so the result depends only on a / b): `crowd-cath-stand-a2` / `-b2` mirrored along the stand (x -> -x, winding and
   normals follow) and shifted by two further steps, `crowd-cath-stand-a3` unmirrored and shifted by one more step. Same triangles as their source, same origin.
Usage: crowd_palette.py [--check]"""
import json, struct, sys
from pathlib import Path

KIT = Path(__file__).resolve().parents[2] / 'assets/processed/metal'
CLOTH = 49151, 49087                                   # vertex alpha .75 (satin / paint) of the two files


def rgb(r, g, b):
    return round(r * 65535), round(g * 65535), round(b * 65535)


GOLD, AMETHYST, SILVER, INDIGO = rgb(.66, .50, .20), rgb(.40, .22, .62), rgb(.60, .64, .76), rgb(.12, .15, .42)
FAMILY = (GOLD, AMETHYST, SILVER, INDIGO)
# the saturated cloth colours of the old crowd and banners (rounded /65535), and the family they join
OLD = {rgb(.6, .2, .16): GOLD, rgb(.46, .34, .16): GOLD, rgb(.55, .42, .18): GOLD,
       rgb(.4, .1, .2): AMETHYST, rgb(.3, .14, .44): AMETHYST,
       rgb(.16, .34, .2): SILVER, rgb(.1, .32, .3): SILVER,
       rgb(.12, .2, .46): INDIGO}


def split(data):
    jl = struct.unpack('<I', data[12:16])[0]
    return json.loads(data[20:20 + jl]), 20 + jl + 8


def accessor_at(j, bin0, acc, k, size):
    bv = j['bufferViews'][acc['bufferView']]
    return bin0 + bv.get('byteOffset', 0) + acc.get('byteOffset', 0) + k * (bv.get('byteStride') or size)


def near(a, b, tol=330):
    return all(abs(x - y) <= tol for x, y in zip(a, b))


def match(colour, table):
    for old, new in table.items():
        if near(colour[:3], old):
            return new
    return None


def shift(colour, steps):
    for k, f in enumerate(FAMILY):
        if near(colour[:3], f, 40):
            return FAMILY[(k + steps) % 4]
    return None


def recolour(data, j, bin0, mapper):
    """Apply mapper(rgb) -> new rgb or None to every cloth vertex; returns how many vertices changed."""
    ca = j['accessors'][j['meshes'][0]['primitives'][0]['attributes']['COLOR_0']]
    changed = 0
    for k in range(ca['count']):
        at = accessor_at(j, bin0, ca, k, 8)
        r, g, b, a = struct.unpack_from('<4H', data, at)
        if a in CLOTH:
            new = mapper((r, g, b))
            if new and new != (r, g, b):
                struct.pack_into('<4H', data, at, *new, a)
                changed += 1
    return changed


def mirror(data, j, bin0):
    """x -> -x on POSITION and NORMAL, the winding of every triangle reversed, POSITION min / max swapped."""
    prim = j['meshes'][0]['primitives'][0]
    pa, na, ia = (j['accessors'][prim['attributes']['POSITION']], j['accessors'][prim['attributes']['NORMAL']], j['accessors'][prim['indices']])
    for k in range(pa['count']):
        at = accessor_at(j, bin0, pa, k, 12)
        x, y, z = struct.unpack_from('<3f', data, at)
        struct.pack_into('<3f', data, at, -x, y, z)
        at = accessor_at(j, bin0, na, k, 12)
        x, y, z = struct.unpack_from('<3f', data, at)
        struct.pack_into('<3f', data, at, -x, y, z)
    fmt, size = {5123: ('H', 2), 5125: ('I', 4)}[ia['componentType']]
    for t in range(ia['count'] // 3):
        at = accessor_at(j, bin0, ia, t * 3, size)
        a, b, c = struct.unpack_from('<3' + fmt, data, at)
        struct.pack_into('<3' + fmt, data, at, a, c, b)
    lo, hi = pa['min'], pa['max']
    pa['min'], pa['max'] = [-hi[0], lo[1], lo[2]], [-lo[0], hi[1], hi[2]]


def pack(data, j):
    """The GLB bytes with the (changed) JSON chunk written back."""
    text = json.dumps(j, separators=(',', ':')).encode()
    text += b' ' * (-len(text) % 4)
    old_jl = struct.unpack('<I', data[12:16])[0]
    out = bytearray(data[:12]) + struct.pack('<I', len(text)) + data[16:20] + text + bytes(data[20 + old_jl:])
    struct.pack_into('<I', out, 8, len(out))
    return bytes(out)


def load(name):
    data = bytearray((KIT / (name + '.glb')).read_bytes())
    j, bin0 = split(data)
    return data, j, bin0


def convert(name, steps, check):
    """Old saturated cloth -> family colours, shifted by `steps` family steps. Returns the number of vertices changed."""
    data, j, bin0 = load(name)

    def mapper(c):
        new = match(c, OLD)
        return FAMILY[(FAMILY.index(new) + steps) % 4] if new else None
    changed = recolour(data, j, bin0, mapper)
    if changed and not check:
        (KIT / (name + '.glb')).write_bytes(pack(data, j))
    return changed


def variant(source, target, steps, flip, check):
    data, j, bin0 = load(source)
    if steps:
        recolour(data, j, bin0, lambda c: shift(c, steps))
    if flip:
        mirror(data, j, bin0)
    out = pack(data, j)
    path = KIT / (target + '.glb')
    same = path.exists() and path.read_bytes() == out
    if not same and not check:
        path.write_bytes(out)
    return not same


if __name__ == '__main__':
    check = '--check' in sys.argv
    for name, steps in (('crowd-cath-stand-a', 0), ('crowd-cath-stand-b', 1), ('cath-stand-a', 0), ('cath-stand-b', 1)):
        print(name, convert(name, steps, check), 'cloth vertices converted')
    for source, target, steps, flip in (('crowd-cath-stand-a', 'crowd-cath-stand-a2', 2, True), ('crowd-cath-stand-b', 'crowd-cath-stand-b2', 2, True),
                                        ('crowd-cath-stand-a', 'crowd-cath-stand-a3', 1, False)):
        print(target, 'written' if variant(source, target, steps, flip, check) else 'unchanged')
