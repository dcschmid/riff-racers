#!/usr/bin/env python3
"""The spectators of World 1 (owner decision 2026-12-23: more detailed people, dressed for their track, and no stand that jumps as one block).

People are put together from the parts of `assets/blender/metal/crowd-figures.glb` (exported from crowd-figures.blend, modelled in the live Blender session): a body in one of nine outfits,
a head with a face, hair, headgear, two arms in one of eight poses and sometimes something in the hand. COLOR_0 of a part is not a colour but an address: R = colour slot / 32, G = part / 8
(0 body, 1 left arm, 2 right arm, 3 head), B = shade (.5 = as it is), A = the surface code of docs/3d-asset-standard.md. This module gives every slot a colour of the track's clothing family.

TEXCOORD_0 is read by game/render/crowd.vp and moves every person on their own beat, on the GPU, without an object or a draw call more:
    u = facing (0..15, sixteenths of a turn, for people baked in world space) + the person's own number in (.02, .98); exactly 0 = does not move (steps, rails, lamps)
    v = 0..0.99 height of the vertex in the body | 1 + how far down the LEFT arm | 2 + how far down the RIGHT arm
Everything is drawn from the block's name: the same file every time.
Usage: crowd_build.py [--check] [name ...]"""
import json
import math
import random
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import skins                                                            # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
KIT = ROOT / 'assets/processed/metal'
LIBRARY = ROOT / 'assets/blender/metal/crowd-figures.glb'
MODULES = ROOT / 'assets/blender/metal/track-modules.glb'            # garages, team stands, the statue and the choir stage: no people, same way into the kit
SLOTS = ('skin', 'hair', 'top', 'under', 'legs', 'shoes', 'metal', 'patch', 'white', 'dark', 'mouth', 'teeth', 'glow', 'gear', 'pole', 'cloth', 'fore', 'glove', 'trim', 'lip')
HEAD, HEIGHT = (0.0, 1.485, .012), 1.86                     # neck joint and height of the library figure (y up, facing +z)
GRIP = {'hold': (.32, 1.545, .316), 'tool': (.298, 1.161, .316)}
SKIN = ((.86, .60, .44), (.78, .50, .34), (.62, .36, .22), (.42, .23, .13), (.26, .14, .08))
SKIN_WEIGHT = (30, 28, 18, 14, 10)
FORMAT = {5126: ('f', 4), 5123: ('H', 2), 5125: ('I', 4), 5121: ('B', 1)}
COUNT = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}


def read(path):
    """{node name: (positions, normals, colours 0..1, triangles)} of a GLB with one mesh per node."""
    data = path.read_bytes()
    size = struct.unpack('<I', data[12:16])[0]
    doc, start = json.loads(data[20:20 + size]), 20 + size + 8

    def column(index):
        acc = doc['accessors'][index]
        view = doc['bufferViews'][acc['bufferView']]
        kind, width = FORMAT[acc['componentType']]
        n = COUNT[acc['type']]
        at, step = start + view.get('byteOffset', 0) + acc.get('byteOffset', 0), view.get('byteStride') or width * n
        scale = 1 / 65535 if kind == 'H' and acc.get('normalized') else 1
        return [tuple(x * scale for x in struct.unpack_from('<%d%s' % (n, kind), data, at + k * step)) if scale != 1 else struct.unpack_from('<%d%s' % (n, kind), data, at + k * step) for k in range(acc['count'])]

    out = {}
    for node in doc['nodes']:
        if 'mesh' not in node:
            continue
        prim = doc['meshes'][node['mesh']]['primitives'][0]
        idx = [i[0] for i in column(prim['indices'])]
        out[node['name']] = (column(prim['attributes']['POSITION']), column(prim['attributes']['NORMAL']), column(prim['attributes']['COLOR_0']), [idx[k:k + 3] for k in range(0, len(idx), 3)])
    return out


class Mesh:
    """Vertices without duplicates, one primitive, the attributes the crowd material reads."""

    def __init__(self):
        self.index, self.rows, self.tris = {}, [], []

    def add(self, corners):
        ids = []
        for p, n, c, uv in corners:
            # steps of 1/1024 m, 1/128 and 1/255: nothing anybody sees, and the many zero bits pack to a much smaller download
            row = (tuple(round(x * 1024) / 1024 for x in p), tuple(round(x * 128) / 128 for x in n), tuple(min(255, max(0, round(x * 255))) * 257 for x in c), tuple(round(x * 1024) / 1024 for x in uv))
            if row not in self.index:
                self.index[row] = len(self.rows)
                self.rows.append(row)
            ids.append(self.index[row])
        if len(set(ids)) == 3:
            self.tris.append(ids)

    def write(self, name, people=True):
        """The GLB as bytes; without `people` the model is plain (no TEXCOORD_0), like every other prop."""
        n, t = len(self.rows), len(self.tris)
        wide = n > 65535
        blobs = [b''.join(struct.pack('<3f', *r[0]) for r in self.rows), b''.join(struct.pack('<3f', *r[1]) for r in self.rows), b''.join(struct.pack('<4H', *r[2]) for r in self.rows),
                 *([b''.join(struct.pack('<2f', *r[3]) for r in self.rows)] if people else []), b''.join(struct.pack('<3' + ('I' if wide else 'H'), *i) for i in self.tris)]
        views, body = [], b''
        for k, b in enumerate(blobs):
            views.append({'buffer': 0, 'byteOffset': len(body), 'byteLength': len(b), 'target': 34963 if k == len(blobs) - 1 else 34962})
            body += b + b'\0' * (-len(b) % 4)
        low, high = ([f(r[0][a] for r in self.rows) for a in range(3)] for f in (min, max))
        doc = {'asset': {'version': '2.0', 'generator': 'Riff Racers crowd_build.py'}, 'scene': 0, 'scenes': [{'name': 'Scene', 'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': name}],
               'materials': [{'name': 'Surface', 'doubleSided': False, 'pbrMetallicRoughness': {'metallicFactor': 0, 'roughnessFactor': .8}}],
               'meshes': [{'name': name, 'primitives': [{'attributes': {'POSITION': 0, 'NORMAL': 1, 'COLOR_0': 2, **({'TEXCOORD_0': 3} if people else {})}, 'indices': 4 if people else 3, 'material': 0}]}],
               'accessors': [{'bufferView': 0, 'componentType': 5126, 'count': n, 'type': 'VEC3', 'min': [round(x, 6) for x in low], 'max': [round(x, 6) for x in high]},
                             {'bufferView': 1, 'componentType': 5126, 'count': n, 'type': 'VEC3'}, {'bufferView': 2, 'componentType': 5123, 'normalized': True, 'count': n, 'type': 'VEC4'},
                             *([{'bufferView': 3, 'componentType': 5126, 'count': n, 'type': 'VEC2'}] if people else []),
                             {'bufferView': len(blobs) - 1, 'componentType': 5125 if wide else 5123, 'count': 3 * t, 'type': 'SCALAR'}],
               'bufferViews': views, 'buffers': [{'byteLength': len(body)}]}
        # the exact bounds of what was written (the validators compare them)
        packed = [struct.unpack('<3f', struct.pack('<3f', *r[0])) for r in self.rows]
        doc['accessors'][0]['min'], doc['accessors'][0]['max'] = ([f(p[a] for p in packed) for a in range(3)] for f in (min, max))
        text = json.dumps(doc, separators=(',', ':')).encode()
        text += b' ' * (-len(text) % 4)
        data = struct.pack('<III', 0x46546C67, 2, 28 + len(text) + len(body)) + struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(body), 0x004E4942) + body
        return data


# ---------------------------------------------------------------- what the audience of a track wears
def rgb(*v):
    return v


BLACK, CHAR, DENIM, DARKDENIM, LEATHER, STEEL = (.045, .045, .055), (.13, .13, .16), (.10, .17, .33), (.05, .08, .17), (.17, .08, .04), (.50, .53, .60)
NATURAL = [(.05, .035, .03), (.10, .055, .03), (.20, .10, .045), (.45, .26, .09), (.80, .58, .24), (.42, .13, .05), (.55, .54, .56)]
# an outfit: weight, body, sleeves, whose colour the sleeve takes, {slot: colours to draw from}, hair, headgear (None = bare head), things to hold
TRACKS = {
    'iron': dict(hair=NATURAL, stickers=[(.95, .75, .10), (.95, .42, .05), (.88, .86, .82)], poses='metal', outfits=[
        (30, 'vest', 'tee', 'under', dict(top=[BLACK, DARKDENIM, LEATHER], under=[(.95, .75, .10), (.95, .42, .05), (.85, .10, .08), (.60, .05, .12), (.88, .86, .82)], legs=[DENIM, BLACK, DARKDENIM]),
         ['long', 'long', 'short', 'curls', 'pony'], [None, None, None, 'bandana', 'cap'], ['flag', None, None, None, None, 'scarf']),
        (26, 'tee', 'tee', 'top', dict(top=[(.95, .42, .05), (.85, .10, .08), (.95, .75, .10), BLACK, (.60, .05, .12), (.88, .86, .82)], under=[BLACK], legs=[DENIM, BLACK, CHAR]),
         ['long', 'short', 'pony', 'bob', 'curls', 'spiky'], [None, None, 'cap', 'bandana'], [None, None, None, 'phone', 'scarf']),
        (16, 'jacket', 'long', 'top', dict(top=[BLACK, LEATHER, (.30, .03, .04)], under=[(.88, .86, .82), (.85, .10, .08), (.95, .75, .10)], legs=[BLACK, DENIM]),
         ['long', 'short', 'bob', 'spiky'], [None, None, 'bandana'], [None, None, 'flag', 'phone'])],
        gear=[(.60, .05, .12), (.85, .10, .08), BLACK, (.95, .75, .10)], cloth=[(.85, .10, .08), (.95, .42, .05), (.60, .05, .12)], trim=[STEEL], glow=[(1.0, .72, .25)], beard=.45),
    'riot': dict(hair=NATURAL + [(.95, .78, .03), (.85, .10, .08), (.88, .86, .82), (.95, .78, .03)], stickers=[(.95, .78, .03), (.88, .86, .82)], poses='metal', outfits=[
        (40, 'riot', 'bare', 'under', dict(top=[BLACK, CHAR, (.30, .02, .05)], under=[(.95, .78, .03), (.85, .10, .08), (.60, .05, .12), (.88, .86, .82), (.50, .56, .64)], legs=[BLACK, CHAR, DARKDENIM]),
         ['mohawk', 'mohawk', 'spiky', 'long', 'short'], [None, None, None, 'hardhat', 'bandana'], ['stick', 'megaphone', None, None, None]),
        (28, 'tee', 'bare', 'top', dict(top=[(.95, .78, .03), (.60, .05, .12), BLACK, (.50, .56, .64), (.85, .10, .08)], under=[BLACK], legs=[BLACK, CHAR, DENIM]),
         ['spiky', 'short', 'mohawk', 'pony', 'bob'], [None, None, 'hardhat', 'cap'], [None, None, 'stick', 'megaphone']),
        (16, 'jacket', 'long', 'top', dict(top=[BLACK, (.60, .05, .12), CHAR], under=[(.95, .78, .03), (.88, .86, .82)], legs=[BLACK, CHAR]),
         ['long', 'mohawk', 'spiky'], [None, 'bandana', 'hardhat'], [None, None, 'flag'])],
        gear=[(.95, .78, .03), (.95, .78, .03), (.85, .10, .08), (.88, .86, .82)], cloth=[(.95, .78, .03), (.60, .05, .12), BLACK], trim=[(.50, .56, .64)], glow=[(1.0, .85, .12), (1.0, .16, .10)], beard=.3),
    'cath': dict(hair=[(.035, .03, .045), (.035, .03, .045), (.10, .06, .05), (.62, .66, .75), (.86, .86, .90), (.30, .10, .45), (.30, .05, .08)], stickers=[(.95, .68, .20), (.62, .66, .75)], poses='choir', outfits=[
        (40, 'robe', 'robe', 'top', dict(top=[(.12, .10, .42), (.28, .06, .30), (.07, .06, .16), (.45, .20, .70), (.05, .04, .08)], under=[(.95, .68, .20), (.62, .66, .75), (.45, .20, .70)], legs=[BLACK]),
         ['long', 'bob', 'long', 'short'], ['hood', 'hood', None], ['lantern', 'lantern', None, None]),
        (24, 'gown', 'bare', 'top', dict(top=[(.05, .04, .08), (.28, .06, .30), (.12, .10, .42)], under=[(.45, .20, .70), (.28, .06, .30), (.62, .66, .75)], legs=[BLACK]),
         ['long', 'long', 'pony', 'bob'], [None], ['lantern', None, None]),
        (20, 'jacket', 'long', 'top', dict(top=[(.05, .04, .08), (.12, .10, .42), (.28, .06, .30)], under=[(.62, .66, .75), (.95, .68, .20)], legs=[BLACK, (.07, .06, .16)]),
         ['long', 'short', 'bob'], [None, None, 'bandana'], [None, None, 'lantern'])],
        gear=[(.28, .06, .30), (.12, .10, .42)], cloth=[(.45, .20, .70), (.28, .06, .30)], trim=[(.95, .68, .20), (.62, .66, .75)], glow=[(1.0, .74, .30)], beard=.25),
    'tf': dict(hair=NATURAL + [(.55, .22, .06)], stickers=[(.95, .36, .03), (.90, .93, 1.0)], poses='metal', outfits=[
        (30, 'smith', 'tee', 'top', dict(top=[(.10, .22, .50), (.95, .36, .03), (.25, .45, .75), CHAR], under=[LEATHER, (.10, .06, .045), BLACK], legs=[BLACK, DARKDENIM, CHAR]),
         ['short', 'long', 'pony', 'curls'], [None, 'bandana', 'horned', None], ['hammer', 'hammer', None, None]),
        (30, 'cape', 'bare', 'under', dict(top=[(.10, .22, .50), (.95, .36, .03), (.04, .07, .18), (.25, .45, .75)], under=[CHAR, (.25, .45, .75), BLACK, (.90, .93, 1.0)], legs=[BLACK, LEATHER, CHAR]),
         ['long', 'long', 'pony', 'curls'], ['horned', 'horned', None], ['flag_tf', 'hammer', None, None]),
        (22, 'tee', 'tee', 'top', dict(top=[(.95, .36, .03), (.10, .22, .50), (.90, .93, 1.0), BLACK], under=[BLACK], legs=[BLACK, DENIM]),
         ['long', 'short', 'spiky', 'bob'], [None, None, 'horned', 'cap'], [None, None, 'stick'])],
        gear=[(.95, .36, .03), (.10, .22, .50)], cloth=[(.10, .22, .50), (.95, .36, .03)], trim=[(.62, .64, .70), (.35, .24, .15), (.90, .93, 1.0)], glow=[(.70, .88, 1.0), (1.0, .62, .20)], beard=.7),
    'ff': dict(hair=NATURAL + [(.80, .82, .88)], stickers=[(.95, .30, .03), (.65, .88, .95)], poses='winter', outfits=[
        (74, 'parka', 'puffy', 'top', dict(top=[(.25, .75, .90), (.45, .82, .92), (.03, .07, .22), (.95, .30, .03), (.90, .93, .95), (.09, .09, .10)], under=[(.95, .30, .03), (.03, .07, .22), (.25, .75, .90)],
                                           legs=[(.03, .07, .22), BLACK, CHAR]),
         ['long', 'short', 'bob', 'curls'], ['beanie', 'beanie', 'furhood', 'furhood', 'muffs'], [None, None, None, 'flag', 'scarf', 'stick'])],
        gear=[(.95, .30, .03), (.25, .75, .90), (.90, .93, .95), (.03, .07, .22)], cloth=[(.95, .30, .03), (.25, .75, .90)], trim=[(.90, .93, .95), (.90, .93, .95), (.70, .62, .52)], glow=[(1.0, .50, .12), (.45, .95, 1.0)], beard=.3),
}
# The audience of Frostfire Run since Sprint 6 F05-T04: two camps, frost on the driver's left and fire on the right, as the lights and emblems of the track (docs/worlds/frostfire-run.md). In each camp a few people wear
# the other camp's colour. ('ff' above dresses the pit crews.) Everybody wears a coat; the dragon hat is the souvenir of the Twin Dragon Stage, the horn that of the war horns.
SNOWFUR, BONE, DEEP = [(.90, .93, .95), (.90, .93, .95), (.72, .78, .86)], [(.80, .72, .60), (.62, .50, .40), (.90, .88, .84)], (.03, .07, .22)
WARM = ['beanie', 'beanie', 'furhood', 'muffs', 'dragon', 'goggles', 'horned']
TRACKS['ff-frost'] = dict(hair=NATURAL + [(.80, .82, .88)], stickers=[(.90, .93, .95), (.95, .30, .03)], poses='winter', scarf=.45, outfits=[
    (46, 'parka', 'puffy', 'top', dict(top=[(.25, .75, .90), (.25, .75, .90), (.45, .82, .92), DEEP, (.10, .30, .62), (.90, .93, .95), (.95, .30, .03)], under=[DEEP, (.90, .93, .95), (.25, .75, .90)], legs=[DEEP, BLACK, CHAR]),
     ['long', 'short', 'bob', 'curls'], WARM, [None, None, None, 'flag_frost', 'scarf', 'stick']),
    (34, 'furcoat', 'puffy', 'top', dict(top=[DEEP, (.10, .30, .62), (.28, .40, .55), (.25, .75, .90), (.07, .11, .20)], under=[(.45, .82, .92), (.62, .66, .75), LEATHER], legs=[DEEP, BLACK]),
     ['long', 'long', 'bob', 'short'], ['horned', 'furhood', 'dragon', None, 'beanie'], ['horn', 'flag_frost', None, None, None])],
    gear=[(.25, .75, .90), (.90, .93, .95), DEEP, (.10, .30, .62)], cloth=[(.12, .45, .80), (.25, .75, .90), DEEP], trim=SNOWFUR, glow=[(.45, .95, 1.0)], beard=.35)
TRACKS['ff-fire'] = dict(hair=NATURAL + [(.55, .20, .05)], stickers=[(1.0, .66, .16), (.90, .93, .95)], poses='winter', scarf=.45, outfits=[
    (46, 'parka', 'puffy', 'top', dict(top=[(.95, .30, .03), (.95, .30, .03), (.62, .08, .03), (.96, .55, .10), (.10, .08, .085), (.90, .86, .80), (.25, .75, .90)], under=[(.10, .08, .085), (.96, .55, .10), (.62, .08, .03)], legs=[BLACK, CHAR, (.12, .07, .05)]),
     ['long', 'short', 'bob', 'curls'], WARM, [None, None, None, 'flag_fire', 'scarf', 'stick']),
    (34, 'furcoat', 'puffy', 'top', dict(top=[(.62, .08, .03), (.10, .08, .085), (.95, .30, .03), (.30, .12, .06), (.17, .15, .16)], under=[(.96, .55, .10), LEATHER, (.95, .30, .03)], legs=[BLACK, (.12, .07, .05)]),
     ['long', 'long', 'bob', 'short'], ['horned', 'furhood', 'dragon', None, 'beanie'], ['horn', 'flag_fire', None, None, None])],
    gear=[(.95, .30, .03), (.62, .08, .03), (.10, .08, .085), (.96, .55, .10)], cloth=[(.90, .22, .02), (.62, .08, .03), (.12, .09, .09)], trim=BONE, glow=[(1.0, .50, .12)], beard=.5)
POSES = {'metal': [('horns', 'open'), ('horns', 'horns'), ('fist', 'fist'), ('fist', 'pump'), ('open', 'open'), ('clap', 'clap'), ('shout', 'shout'), ('pump', 'pump'), ('horns', 'down'), ('fist', 'down')],
         'choir': [('open', 'open'), ('clap', 'clap'), ('down', 'open'), ('fist', 'down'), ('clap', 'clap'), ('down', 'down'), ('horns', 'down'), ('open', 'down')],
         'winter': [('open', 'open'), ('clap', 'clap'), ('fist', 'fist'), ('open', 'down'), ('pump', 'pump'), ('shout', 'shout'), ('clap', 'clap'), ('fist', 'open')]}


class Crowd:
    def __init__(self, library):
        self.lib = library

    def person(self, mesh, rng, track, at, yaw, facing=0, lite=False, look=None):
        """One spectator at `at` (feet), turned by `yaw`; `lite` = the same person from the simple parts (about 215 instead of 600 triangles, for the rows further up). Returns the number of triangles.
        `look` = a fixed look instead of a drawn one (the pit crews): outfit, hair, gear, poses, prop, colours, woman."""
        T = TRACKS[track]
        weights = [o[0] for o in T['outfits']]
        _, body, sleeve, arm_top, wear, hairs, gears, props = rng.choices(T['outfits'], weights)[0]
        woman = body == 'gown' or rng.random() < .45
        size = rng.uniform(.92, 1.0) if woman else rng.uniform(.97, 1.08)
        gear, hair = rng.choice(gears), rng.choice(hairs)
        if gear in ('hardhat', 'horned', 'beanie', 'cap', 'muffs', 'dragon') and hair in ('mohawk', 'spiky', 'curls', 'pony'):
            hair = rng.choice(('long', 'short', 'bob')) if gear != 'muffs' else 'short'
        if gear in ('hood', 'furhood'):
            hair = rng.choice(('bob', None)) if gear == 'hood' else None
        prop = rng.choice(props)
        right, left = rng.choice(POSES[T['poses']])
        if prop == 'scarf':
            right = left = 'fist'
        elif prop:
            right, left = 'hold', rng.choice(('down', 'open', 'fist', 'down'))
        if sleeve == 'puffy':
            right, left = ('fist' if q == 'horns' else q for q in (right, left))
        if look:
            body, sleeve, arm_top, hair, gear, (right, left), prop, wear, woman = look
        skin = rng.choices(SKIN, SKIN_WEIGHT)[0]
        colour = {k: rng.choice(v) for k, v in wear.items()}
        colour.update(skin=skin, fore=skin, hair=rng.choice(T['hair']), shoes=rng.choice((BLACK, CHAR, LEATHER)), metal=STEEL, patch=rng.choice(T['stickers']), white=(.88, .88, .90), dark=(.03, .025, .035),
                      mouth=(.20, .03, .035), teeth=(.90, .88, .82), glow=rng.choice(T['glow']), gear=rng.choice(T['gear']), pole=(.16, .16, .18), cloth=rng.choice(T['cloth']), glove=rng.choice((BLACK, LEATHER, colour['under'])),
                      trim=rng.choice(T['trim']), lip=tuple(x * k for x, k in zip(skin, (.85, .55, .55))))
        if gear == 'horned':
            colour['patch'] = (.80, .74, .60)
        if look:
            colour.update({k: v[0] for k, v in wear.items() if k in SLOTS})
        seed = round(rng.uniform(.03, .97), 3)
        nod, turn = rng.uniform(-.10, .12), rng.uniform(-.35, .35)
        wide = rng.uniform(.94, 1.08)
        parts = [('body_' + body, None, 0, {}), ('head_%s_%s' % ('f' if woman else 'm', rng.choice(('cheer', 'cheer', 'shout', 'grin'))), 'head', 0, {})]
        if hair:
            parts.append(('hair_' + hair, 'head', 0, {}))
        if gear:
            parts.append(('gear_' + gear, 'head', 0, {}))
        if not woman and gear != 'furhood' and rng.random() < T['beard']:
            parts.append(('beard', 'head', 0, {}))
        if (track == 'ff' or 'scarf' in T) and gear != 'furhood' and body != 'furcoat' and rng.random() < T.get('scarf', .45):
            parts.append(('gear_scarf', 'head', 0, {}))
        sleeves = {'top': colour[arm_top]}
        parts += [('arm_%s_%s' % (sleeve, right), 'arm', 1, sleeves), ('arm_%s_%s' % (sleeve, left), 'arm', -1, sleeves)]
        if prop == 'scarf':
            parts.append(('prop_scarf', 'scarf', 1, {}))
        elif prop == 'wheel':
            parts.append(('prop_wheel', None, 0, {}))                 # modelled in its place between the two hands
        elif prop:
            parts.append(('prop_' + prop, 'grip', 1, {}))
        cn, sn, ct, st = math.cos(nod), math.sin(nod), math.cos(turn), math.sin(turn)
        cy, sy = math.cos(yaw), math.sin(yaw)
        before = len(mesh.tris)
        for name, joint, side, own in parts:
            P, N, C, F = self.lib['lite_' + name if lite and 'lite_' + name in self.lib else name]
            done = []
            for p, n, c in zip(P, N, C):
                slot = SLOTS[round(c[0] * 32)]
                base, shade = own.get(slot) or colour[slot], c[2] * 2
                x, y, z = p
                a, b, d = n
                part = round(c[1] * 8)
                if joint == 'head':
                    y, z, b, d = y * cn - z * sn, y * sn + z * cn, b * cn - d * sn, b * sn + d * cn          # nod
                    x, z, a, d = x * ct + z * st, z * ct - x * st, a * ct + d * st, d * ct - a * st          # turn
                    x, y, z = x + HEAD[0], y + HEAD[1], z + HEAD[2]
                elif joint == 'grip':
                    grip = GRIP.get(right, GRIP['hold'])
                    x, y, z = x + grip[0], y + grip[1], z + grip[2]
                elif joint == 'scarf':
                    x, y, z = x, y + 1.88, z + .135
                elif joint == 'arm' and side < 0:
                    x, a = -x, -a
                if joint in ('arm', 'grip'):
                    reach = min(1, math.dist((abs(x), y, z), (.2, 1.365, 0)) / .62) if joint == 'arm' else 1.0
                    v = (1 if side < 0 else 2) + round(reach * .98, 3)
                else:
                    v = min(.99, max(0, y / HEIGHT))
                x *= wide
                X, Z, A, D = x * cy + z * sy, z * cy - x * sy, a * cy + d * sy, d * cy - a * sy
                done.append(((at[0] + X * size, at[1] + y * size, at[2] + Z * size), (A, b, D), (*(min(1, q * shade) for q in base), c[3]), (facing + seed, v)))
            for i, j, k in F:
                mesh.add((done[i], done[k], done[j]) if joint == 'arm' and side < 0 else (done[i], done[j], done[k]))
        return len(mesh.tris) - before


def rows(rng, mesh, crowd, track, tiers, spacing, half, yaw=0.0, gaps=.10, at=(0.0, 0.0)):
    """People on the steps of a stand. tiers: (height, front z, back z, 'full' or 'lite', half width when it is another one)."""
    n = 0
    for k, (y, front, back, detail, *own) in enumerate(tiers):
        wide = own[0] if own else half
        x = -wide + rng.uniform(.0, .4) + (k % 2) * spacing * .5
        while x < wide:
            if rng.random() > gaps:
                crowd.person(mesh, rng, track, (at[0] + x, y, at[1] + rng.uniform(back, front)), yaw + rng.uniform(-.28, .28), lite=detail == 'lite')
                n += 1
            x += spacing * rng.uniform(.84, 1.18)
    return n


def group(rng, mesh, crowd, track, spots):
    """A few people who stand together, (x, z, yaw) each."""
    for x, z, yaw in spots:
        crowd.person(mesh, rng, track, (x, 0.0, z), yaw)
    return len(spots)


# (height, front z, back z, detail) of the steps, measured on the models the people stand on
TERRACE = [(.4, 1.25, 1.05, 'full'), (.8, .12, -.10, 'full'), (1.2, -1.02, -1.25, 'lite')]                                    # the free-standing terrace: 16 m, three steps
CATH_STAND = [(1.0, 1.75, 1.45, 'full'), (2.0, .15, -.15, 'full'), (3.0, -1.45, -1.75, 'lite'), (4.0, -3.05, -3.35, 'lite')]  # Cathedral grandstand, 20 m
CATH_ARCADE = [(.68, .75, .45, 'full'), (1.12, -.80, -1.10, 'lite')]                                                          # the pilgrims behind the nave's arcade
IRON_STAND = [(.96 + k, 1.70 - 1.55 * k, 1.66 - 1.55 * k, 'full' if k == 0 else 'lite') for k in range(9)]                    # Iron Chorus grandstand, nine rows in front of their benches
RIOT_STAND = [(.65 + .85 * k, 2.72 - .95 * k, 2.52 - .95 * k, 'full' if k == 0 else 'lite', *([6.0] if k == 0 else [])) for k in range(6)]
RIOT_SMALL = [(.65 + .85 * k, 2.72 - .95 * k, 2.52 - .95 * k, 'full' if k == 0 else 'lite', *([4.2] if k == 0 else [])) for k in range(4)]
RIOT_ALLEY = [(2.7, 2.35, 2.05, 'full', 6.4), (3.2, .35, .05, 'lite', 6.8), (3.2, -.95, -1.25, 'lite', 6.8)]
FF_STAND = [(1.0, 2.45, 2.15, 'full'), (2.1, .65, .35, 'full'), (3.2, -1.15, -1.45, 'lite'), (4.3, -2.95, -3.25, 'lite')]     # Frostfire thermal station, 20 m
FF_HALL = [(1.75 + .8 * k, 3.55 - 1.25 * k, 3.3 - 1.25 * k, 'full' if k == 0 else 'lite') for k in range(7)]                     # Frostfire thermal hall on the start straight, 21 m, seven rows
FF_LOOKOUT = [(.95, 1.8, 1.55, 'full'), (1.75, .55, .3, 'lite'), (2.55, -.75, -1.0, 'lite')]                                # Frostfire lookout behind stone and glass, 13 m
FF_FANS = [(0, 3.9, 3.4, 'lite'), (0, 2.6, 2.1, 'lite', 7.2), (0, 1.3, .8, 'lite', 6.4), (0, 0, -.5, 'lite', 5.2)]            # on the snow in front of the Twin Dragon Stage, 20 m and more from the road
TF_STAND = [(2.4 + k, 3.35 - 1.55 * k, 3.0 - 1.55 * k, 'full' if k == 0 else 'lite') for k in range(5)]                        # Thunderforge grandstand on its steel plateau, 20 m, five rows
TF_GALLERY = [(.02, 2.5, 2.2, 'lite'), (.9, .85, .5, 'lite'), (1.8, -.85, -1.2, 'lite')]                                     # the panorama gallery over the gorge: never nearer than 40 m to a camera
TF_DECK = [(0, 3.9, 3.5, 'lite'), (0, 2.6, 2.2, 'lite'), (0, 1.3, .9, 'lite'), (0, 0, -.4, 'lite', 5.6)]                      # the fans on the platforms beside the Forge Stage, 88 m and more from the road
FANS = [(-1.62, .18, .22), (-.98, -.42, .10), (-.34, .30, -.08), (.36, -.30, .06), (1.0, .26, -.16), (1.66, -.34, -.24)]
# name: (track, steps, metres from person to person, half width, the terrace model under them or None, for two stands: metres from one to the other along x and z)
BLOCKS = {
    'crowd-riot-a': ('riot', TERRACE, 1.02, 7.5, 'riot'), 'crowd-riot-b': ('riot', TERRACE, 1.04, 7.5, 'riot'),
    'crowd-cath-a': ('cath', TERRACE, 1.04, 7.4, 'cath'), 'crowd-cath-b': ('cath', TERRACE, 1.08, 7.4, 'cath'),
    'crowd-tf-a': ('tf', TERRACE, 1.06, 7.4, 'tf'), 'crowd-tf-b': ('tf', TERRACE, 1.10, 7.4, 'tf'),
    **{'crowd-ff-' + k: ('ff-' + camp, TERRACE, 1.05, 7.5, 'ff') for k, camp in (('a', 'frost'), ('b', 'fire'), ('c', 'frost'), ('d', 'fire'))},
    'crowd-block-a': ('iron', TERRACE, 1.04, 7.5, 'iron'), 'crowd-block-b': ('iron', TERRACE, 1.06, 7.5, 'iron'),
    'crowd-iron-group': ('iron', FANS, None, None, None), 'crowd-iron-group-b': ('iron', FANS, None, None, None),
    **{'crowd-iron-stand-' + k: ('iron', IRON_STAND, 1.12, 7.6, None) for k in 'abc'},
    **{'crowd-cath-stand-' + k: ('cath', CATH_STAND, 1.16, 8.7, None) for k in ('a', 'a2', 'a3', 'b', 'b2')},
    **{'crowd-cath-arcade-' + k: ('cath', CATH_ARCADE, 1.06, 5.7, None) for k in 'abc'},
    **{'crowd-riot-stand-' + k: ('riot', RIOT_STAND, 1.02, 7.5, None) for k in 'abc'},
    'crowd-riot-stand-small': ('riot', RIOT_SMALL, 1.02, 5.5, None),
    **{'crowd-riot-pair-' + k: ('riot', RIOT_STAND, 1.02, 7.5, None, (17.8, z)) for k, z in (('a', .42), ('a2', .42), ('b', -.42))},     # two stands of a straight row in one model
    **{'crowd-riot-alley-' + k: ('riot', RIOT_ALLEY, 1.0, 6.8, None) for k in 'ab'},
    **{'crowd-ff-stand-' + k: ('ff-' + camp, FF_STAND, 1.14, 9.2, None) for k, camp in (('a', 'frost'), ('b', 'fire'), ('c', 'frost'), ('d', 'fire'))},
    **{'crowd-ff-hall-' + k: ('ff-frost', FF_HALL, 1.04, 9.4, None) for k in 'abcd'},
    **{'crowd-ff-lookout-' + k: ('ff-fire', FF_LOOKOUT, 1.06, 6.0, None) for k in 'ab'},
    'crowd-ff-fans-a': ('ff-frost', FF_FANS, 1.10, 7.8, None), 'crowd-ff-fans-b': ('ff-fire', FF_FANS, 1.10, 7.8, None),
    **{'crowd-tf-stand-' + k: ('tf', TF_STAND, 1.10, 8.9, None) for k in 'abcd'},
    **{'crowd-tf-gallery-' + k: ('tf', TF_GALLERY, 1.12, 9.2, None) for k in 'ab'},
    **{'crowd-tf-deck-' + k: ('tf', TF_DECK, 1.10, 7.3, None) for k in 'ab'},
}


# the stands themselves, without people: baked into the circuit like every other landmark
STANDS = {'cath-stand-a': 'stand_cath_a', 'cath-stand-b': 'stand_cath_b', 'cath-stand-arcade-a': 'stand_cath_arcade_a', 'cath-stand-arcade-b': 'stand_cath_arcade_b', 'cath-stand-arcade-c': 'stand_cath_arcade_c',
          'ff-stand-a': 'stand_ff_a', 'ff-stand-b': 'stand_ff_b', 'ff-hall-a': 'stand_ff_hall_a', 'ff-hall-b': 'stand_ff_hall_b', 'ff-hall-end': 'stand_ff_hall_end', 'ff-ice-crown': 'stand_ff_ice_crown', 'ff-lookout': 'stand_ff_lookout',
          'tf-stand-a': 'stand_tf_a', 'tf-stand-b': 'stand_tf_b', 'tf-gallery': 'stand_tf_gallery'}
# the service buildings of the pit lanes and two landmarks of Cathedral Circuit, from track-modules.glb
STANDS.update({f'{track}-{asset}': f'{node}_{track}' for asset, node in (('garage', 'garage'), ('pit-stand', 'pitstand')) for track in ('iron', 'cath', 'tf', 'ff')})
STANDS.update({f'{track}-pit-bay-end': f'bayend_{track}' for track in ('iron', 'tf', 'ff')})
STANDS.update({'cath-statue': 'statue_cath', 'cath-choir-stage': 'stage_cath_choir', 'grandstand-iron': 'grandstand_iron', 'iron-pit-stand-deck': 'pitdeck_iron'})
# the pit crews of Cathedral, Thunderforge and Frostfire (Iron Chorus and Razorline Riot have their own): one person each from the same parts, `a` with a tool, `b` with a kart wheel; plain models, they do not cheer
CREW = {
    'cath-pit-crew-a': ('cath', ('robe', 'robe', 'top', None, 'hood', ('tool', 'down'), 'wrench', dict(top=[(.12, .10, .42)], under=[(.95, .68, .20)], legs=[BLACK], gear=[(.28, .06, .30)], trim=[(.95, .68, .20)], glove=[LEATHER]), False)),
    'cath-pit-crew-b': ('cath', ('robe', 'robe', 'top', 'bob', 'hood', ('carry', 'carry'), 'wheel', dict(top=[(.28, .06, .30)], under=[(.62, .66, .75)], legs=[BLACK], gear=[(.12, .10, .42)], trim=[(.62, .66, .75)], glove=[LEATHER], patch=[(.95, .68, .20)]), True)),
    'tf-pit-crew-a': ('tf', ('smith', 'tee', 'top', 'long', 'horned', ('tool', 'down'), 'hammer', dict(top=[(.10, .22, .50)], under=[LEATHER], legs=[BLACK], glove=[LEATHER]), False)),
    'tf-pit-crew-b': ('tf', ('smith', 'tee', 'top', 'pony', 'bandana', ('carry', 'carry'), 'wheel', dict(top=[(.95, .36, .03)], under=[(.10, .06, .045)], legs=[DARKDENIM], gear=[(.10, .22, .50)], glove=[LEATHER], patch=[(.95, .36, .03)]), True)),
    'ff-pit-crew-a': ('ff', ('parka', 'puffy', 'top', 'short', 'beanie', ('tool', 'down'), 'wrench', dict(top=[(.25, .75, .90)], under=[(.03, .07, .22)], legs=[(.03, .07, .22)], gear=[(.95, .30, .03)], trim=[(.90, .93, .95)], glove=[(.03, .07, .22)]), False)),
    'ff-pit-crew-b': ('ff', ('parka', 'puffy', 'top', None, 'furhood', ('carry', 'carry'), 'wheel', dict(top=[(.95, .30, .03)], under=[(.03, .07, .22)], legs=[BLACK], gear=[(.95, .30, .03)], trim=[(.90, .93, .95)], glove=[(.03, .07, .22)], patch=[(.45, .82, .92)]), True)),
}


def build(name, library):
    if name in STANDS:
        P, N, C, F = library[STANDS[name]]
        mesh = Mesh()
        for f in F:
            mesh.add([(P[i], N[i], C[i], (0, 0)) for i in f])
        return mesh, 0
    if name in CREW:
        track, look = CREW[name]
        mesh = Mesh()
        Crowd(library).person(mesh, random.Random('riff-crew:' + name), track, (0.0, 0.0, 0.0), 0.0, look=look)
        return mesh, 1
    track, tiers, spacing, half, terrace, *pair = BLOCKS[name]
    rng, mesh, crowd = random.Random('riff-crowd:' + name), Mesh(), Crowd(library)
    if terrace:
        P, N, C, F = library['terrace_' + terrace]
        for f in F:
            mesh.add([(P[i], N[i], C[i], (0, 0)) for i in f])
    if spacing is None:
        n = group(rng, mesh, crowd, track, tiers)
    else:
        n = 0
        for side in (-.5, .5) if pair else (0,):
            n += rows(rng, mesh, crowd, track, tiers, spacing, half, at=(side * pair[0][0], side * pair[0][1]) if pair else (0.0, 0.0))
    return mesh, n


def main():
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or [*BLOCKS, *STANDS, *CREW]
    library = read(LIBRARY) | read(MODULES)
    bad = 0
    for name in names:
        mesh, n = build(name, library)
        data, path = mesh.write(name, name in BLOCKS), KIT / (name + '.glb')
        if name in skins.TABLE:                                         # the library has the stand with one side only
            data = skins.mended(name, data)[0]
        if '--check' in sys.argv:
            same = path.is_file() and path.read_bytes() == data
            bad += not same
            print(name, 'ok' if same else 'DIFFERS')
        else:
            path.write_bytes(data)
            print('%-22s %3d people %6d triangles %6d vertices %7.0f KiB' % (name, n, len(mesh.tris), len(mesh.rows), len(data) / 1024))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
