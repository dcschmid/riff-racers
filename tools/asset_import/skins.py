#!/usr/bin/env python3
"""2026-12-29: surfaces that are missing from the side a driver sees. `wind_outward.py` turns what is wrong for certain; what is left needs a look at the model, so it stands in the table below: a wall that looks into
its own tent, a cloth with one side, a rock without an end. Every entry was found with a drawing of the back faces and checked with one afterwards (docs/worlds/metal-world-1.md, "Models wound inside out").
  out   (box, most)   an open part inside the box and not larger than `most` square metres looks away from its own middle
  face  (way, box)    a flat part inside the box looks along `way`
  both  (box)         every triangle inside the box has a second one for the other side
  cap   (box, back)   the open end of a part inside the box is closed with a lid, `back` metres behind the edge
A number after that: `both` only parts with so many triangles, `cap` only lids of so many square metres, `out` how much of a body the part has to be (a sphere has .094).
  behind (z, box)     a part inside the box that stands out in front of `z` moves back to it (teeth that came through the jaw once they were solid)
  colour (rgb, box)   the triangles inside the box get this colour, 0..1; the surface code in alpha stays (cloths in the bands of a national flag)
Boxes are ((x, y, z), (x, y, z)) in the space of the GLB. Idempotent: a surface that is already right is left alone, so `--check` ends with 1 only when something is to be done.
Usage: skins.py [--check] [name ...]"""
import json
import math
import struct
import sys
from collections import defaultdict

from wind_outward import KIT, open_glb, reader

FAR = 1e4
ALL = ((-FAR,) * 3, (FAR,) * 3)
UP, FRONT, BACK = (0, 1, 0), (0, 0, 1), (0, 0, -1)
WALL = [('cap', ((12.9, -1, -20), (13.1, 60, 20)), 0), ('cap', ((-13.1, -1, -20), (-12.9, 60, 20)), 0)]
TENT = [('out', ((-8.1, -.1, -8.1), (8.1, 4.5, 8.1)), FAR)]
HALL = [('both', ((-10.6, -.1, -5.25), (10.6, 11.9, -5.15))), ('both', ((-10.6, 1.4, -4.9), (10.6, 6.6, 4.7)), 30), ('both', ((-10.6, 8.6, -6), (10.6, 12.4, 5.3)), 48)]
FLAG = [('both', ((-6, 5, -3), (-3.8, 9.1, -2.8)))]
TABLE = {
    'festival-tent-a': TENT, 'festival-tent-b': TENT, 'festival-tent-c': TENT,
    'amp-wall-b': [('both', ((-8, .8, 3.5), (8, 13.9, 4.2)), 24)], 'amp-wall-c': [('both', ((-8, .8, 3.1), (8, 16, 3.8)), 24)],
    'iron-pa-stack': [('face', FRONT, ((-1.1, 1.6, .2), (1.1, 2.1, .45))), ('face', (1, 0, 0), ((1.2, .5, -.5), (1.4, 2.1, .5))), ('face', (-1, 0, 0), ((-1.4, .5, -.5), (-1.2, 2.1, .5)))],
    'riot-plaza': [('face', UP, ALL)],
    'riot-citadel': [('out', ((-48.1, 68, 1.2), (-20, 119, 1.6)), FAR, 1e-4)],
    'riot-banner-a': [('both', ((-1.7, 3.3, -.33), (1.7, 12.5, .4)), 72)], 'riot-banner-b': [('both', ((-1.7, 3.3, -.33), (1.7, 12.5, .4)), 72)],
    'razor-garage': [('face', BACK, ((-5.1, 0, -4.3), (5.1, 11, -3.9))), ('both', ((-5.1, 0, -4.3), (5.1, 11, -3.9)), 10), ('both', ((-5.1, 4.4, 3.1), (5.1, 7.5, 3.98))),
                     ('both', ((-5, 3.4, 1.75), (5, 4.2, 1.85)))],
    'cath-speaker-niche': [('cap', ((-1.7, .4, .45), (1.7, 6.1, .55)), .05, 10)],
    'tf-rock-wall-a': WALL, 'tf-rock-wall-b': WALL, 'tf-rock-wall-c': WALL,
    'ff-dragon-maw': [('out', ALL, 500), ('behind', 34.8, ((-39, 3.5, 31), (39, 19.1, 36.1))), ('both', ((-20, -.1, -40), (20, 17.1, 32)), 28), ('cap', ((-70, 38, -12), (70, 80, 30)), 0)],
    'ff-hall-a': HALL, 'ff-hall-b': HALL,
    'ff-longship': [('colour', (.32, .035, .03), ((-4.1, 6.5, -.1), (4.1, 8.45, .2))), ('both', ((-4.1, 4.7, -.1), (4.1, 10.3, .2)), 2), ('both', ((-2.7, .2, -11.1), (2.7, 4.3, 11.1)), 84)],
    'ff-platform-a': [('colour', (.30, .62, .85), ((-6, 6.35, -3), (-3.8, 7.75, -2.8))), *FLAG], 'ff-platform-b': FLAG,
    'ff-pit-canopy': [('both', ((-5.1, 7, -.1), (5.1, 7.9, 2.8)), 72)],
}


def cross(a, b, c):
    u, v = [b[k] - a[k] for k in range(3)], [c[k] - a[k] for k in range(3)]
    return u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]


def dot(a, b):
    return sum(x * y for x, y in zip(a, b))


def ring(places):
    """A triangle by its places alone; the other side of the same triangle has another name."""
    k = [tuple(round(x, 4) for x in p) for p in places]
    s = k.index(min(k))
    return tuple(k[s:] + k[:s])


class Skin:
    """The one mesh of a plain model as lists: a row of raw values per vertex and attribute, and triangles."""

    def __init__(self, data):
        self.j, bin0 = open_glb(data)
        prims = [p for m in self.j['meshes'] for p in m['primitives']]
        if len(prims) != 1 or {'images', 'skins', 'animations'} & set(self.j) or len(self.j['accessors']) != len(prims[0]['attributes']) + 1:
            raise SystemExit('only plain models with one mesh')
        self.prim, self.rows, self.form = prims[0], {}, {}
        for name, number in {**self.prim['attributes'], 'index': self.prim['indices']}.items():
            at, fmt, n = reader(data, self.j, bin0, number)
            self.rows[name], self.form[name] = [struct.unpack_from(fmt, data, at(k)) for k in range(n)], fmt
        flat = [i for i, in self.rows.pop('index')]
        self.tris, self.changed = [tuple(flat[k:k + 3]) for k in range(0, len(flat), 3)], 0

    def points(self, tri):
        return [self.rows['POSITION'][i] for i in tri]

    def add(self, tri, places, colours=None):
        """A new triangle that takes everything but place and normal from the vertices of `tri`."""
        n = cross(*places)
        size = math.sqrt(dot(n, n)) or 1
        new = []
        for i, p in zip(tri, places):
            for name, rows in self.rows.items():
                rows.append(tuple(p) if name == 'POSITION' else tuple(x / size for x in n) if name == 'NORMAL' else rows[i])
            new.append(len(self.rows['POSITION']) - 1)
        self.changed += 1
        return tuple(new)

    def turn(self, part):
        used = defaultdict(int)
        for t in self.tris:
            for i in t:
                used[i] += 1
        mine = defaultdict(int)
        for t in part:
            for i in self.tris[t]:
                mine[i] += 1
        copy = {}
        for i in [i for i, n in mine.items() if used[i] != n]:          # another part uses this vertex too: the turned one gets its own
            copy[i] = len(self.rows['POSITION'])
            for rows in self.rows.values():
                rows.append(rows[i])
        for t in part:
            a, b, c = (copy.get(i, i) for i in self.tris[t])
            self.tris[t] = (a, c, b)
        for i in {i for t in part for i in self.tris[t]}:
            self.rows['NORMAL'][i] = tuple(-x for x in self.rows['NORMAL'][i])
        self.changed += len(part)

    def parts(self):
        """(triangle numbers, places on its open edges) of every part; joined over edges that two triangles use."""
        key, edges = {}, defaultdict(list)
        spot = [key.setdefault(tuple(round(c, 4) for c in p), len(key)) for p in self.rows['POSITION']]
        place = {k: self.rows['POSITION'][i] for i, k in enumerate(spot)}
        for t, tri in enumerate(self.tris):
            a, b, c = (spot[i] for i in tri)
            for u, v in ((a, b), (b, c), (c, a)):
                edges[min(u, v), max(u, v)].append(t)
        near, rim = defaultdict(list), defaultdict(set)
        for (u, v), users in edges.items():
            if len(users) == 2:
                near[users[0]].append(users[1])
                near[users[1]].append(users[0])
            elif len(users) == 1:
                rim[users[0]] |= {u, v}
        seen = set()
        for first in range(len(self.tris)):
            if first not in seen:
                seen.add(first)
                part = [first]
                for t in part:
                    fresh = [o for o in near[t] if o not in seen]
                    seen.update(fresh)
                    part += dict.fromkeys(fresh)
                yield part, [place[k] for k in sorted({k for t in part for k in rim[t]})]

    def inside(self, places, box):
        return all(lo <= x <= hi for p in places for lo, x, hi in zip(box[0], p, box[1]))

    def out(self, box, most, least=.02):
        for part, lid in list(self.parts()):
            corners = [p for t in part for p in self.points(self.tris[t])]
            area = sum(math.sqrt(dot(n, n)) / 2 for n in (cross(*self.points(self.tris[t])) for t in part))
            if len(part) < 4 or area > most or not self.inside(corners, box):
                continue
            lid = lid or corners[:1]
            o = [sum(p[k] for p in lid) / len(lid) for k in range(3)]
            volume = sum(dot([x - y for x, y in zip(self.points(self.tris[t])[0], o)], cross(*self.points(self.tris[t]))) for t in part) / 6
            if volume < -least * area ** 1.5:
                self.turn(part)

    def names(self):
        return {ring(self.points(t)) for t in self.tris}

    def face(self, way, box):
        there = self.names()
        for part, _ in list(self.parts()):
            if all(ring(self.points(self.tris[t])[::-1]) in there for t in part):
                continue                                                # it has two sides already
            if self.inside([p for t in part for p in self.points(self.tris[t])], box):
                n = [cross(*self.points(self.tris[t])) for t in part]
                if sum(dot(x, way) for x in n) < -.6 * sum(math.sqrt(dot(x, x)) for x in n):
                    self.turn(part)

    def both(self, box, size=0):
        there = self.names()
        for part in [p for p, _ in self.parts() if len(p) == size] if size else [range(len(self.tris))]:
            if size and not self.inside([p for t in part for p in self.points(self.tris[t])], box):
                continue
            for t in [t for t in part if self.inside(self.points(self.tris[t]), box)]:
                a, b, c = self.tris[t]
                if ring(self.points((a, c, b))) not in there:
                    self.tris.append(self.add((a, c, b), self.points((a, c, b))))

    def behind(self, z, box):
        for part, _ in list(self.parts()):
            mine = {i for t in part for i in self.tris[t]}
            front = max(self.rows['POSITION'][i][2] for i in mine)
            if front > z + 1e-3 and self.inside([self.rows['POSITION'][i] for i in mine], box):
                for i in mine:
                    x, y, old = self.rows['POSITION'][i]
                    self.rows['POSITION'][i] = (x, y, old + z - front)
                self.changed += len(part)

    def colour(self, rgb, box):
        new = tuple(round(x * 65535) for x in rgb)
        for t in self.tris:
            if self.inside(self.points(t), box) and any(self.rows['COLOR_0'][i][:3] != new for i in t):
                for i in t:
                    self.rows['COLOR_0'][i] = new + self.rows['COLOR_0'][i][3:]
                self.changed += 1

    def cap(self, box, back, least=0):
        for part, rim in list(self.parts()):
            rim = [p for p in rim if self.inside([p], box)]
            if len(rim) < 4:
                continue
            corners = [p for t in part for p in self.points(self.tris[t])]
            mid = [sum(p[k] for p in rim) / len(rim) for k in range(3)]
            body = [sum(p[k] for p in corners) / len(corners) for k in range(3)]
            e = [x - y for x, y in zip(rim[0], mid)]
            n = max((cross(mid, rim[0], p) for p in rim), key=lambda v: dot(v, v))
            if dot(n, [x - y for x, y in zip(mid, body)]) < 0:
                n = [-x for x in n]
            long = math.sqrt(dot(n, n))
            n = [x / long for x in n]
            if max(abs(dot(n, [x - y for x, y in zip(p, mid)])) for p in rim) > .05 * math.sqrt(dot(e, e)):
                continue                                                # not the rim of a flat end
            side = cross((0, 0, 0), n, e)
            rim.sort(key=lambda p: math.atan2(dot(side, [x - y for x, y in zip(p, mid)]), dot(e, [x - y for x, y in zip(p, mid)])))
            if sum(math.sqrt(dot(v, v)) / 2 for v in (cross(mid, p, q) for p, q in zip(rim, rim[1:] + rim[:1]))) < least:
                continue
            index = {self.rows['POSITION'][i]: i for t in part for i in self.tris[t]}
            shift = [-back * x for x in n]
            there = {tuple(round(x, 3) for x in p) for t in self.tris for p in self.points(t)} if back else set()
            if back and tuple(round(x + y, 3) for x, y in zip(mid, shift)) in there:
                continue                                                # the lid is there already
            near = index[min(rim, key=lambda p: (abs(p[1] - mid[1]), p))]   # one colour for the lid, from half its height
            for p, q in zip(rim, rim[1:] + rim[:1]):
                places = [[x + y for x, y in zip(v, shift)] for v in (mid, p, q)]
                self.tris.append(self.add((near,) * 3, places))

    def file(self):
        blob, views, j = b'', [], self.j
        order = sorted([(number, name) for name, number in self.prim['attributes'].items()] + [(self.prim['indices'], 'index')])
        if len(self.rows['POSITION']) > 65535:
            raise SystemExit('too many vertices for 16 bit indices')
        for number, name in order:
            rows = [(i,) for t in self.tris for i in t] if name == 'index' else self.rows[name]
            acc = j['accessors'][number]
            old = j['bufferViews'][acc['bufferView']]
            part = b''.join(struct.pack(self.form[name], *r) for r in rows)
            views.append({'buffer': 0, 'byteLength': len(part), 'byteOffset': len(blob), **({'target': old['target']} if 'target' in old else {})})
            blob += part + bytes(-len(part) % 4)
            acc.update(bufferView=number, count=len(rows))
            acc.pop('byteOffset', None)
        spots = j['accessors'][self.prim['attributes']['POSITION']]
        spots['min'], spots['max'] = [[f(struct.unpack('<f', struct.pack('<f', p[k]))[0] for p in self.rows['POSITION']) for k in range(3)] for f in (min, max)]
        j['bufferViews'], j['buffers'] = views, [{'byteLength': len(blob)}]
        head = json.dumps(j, separators=(',', ':')).encode()
        head += b' ' * (-len(head) % 4)
        return struct.pack('<4sIIII', b'glTF', 2, 28 + len(head) + len(blob), len(head), 0x4E4F534A) + head + struct.pack('<II', len(blob), 0x004E4942) + blob


def mended(name, data):
    """(the file with the entries of the table carried out, number of triangles turned or added)."""
    skin = Skin(data)
    for kind, *what in TABLE[name]:
        getattr(skin, kind)(*what)
    return (skin.file() if skin.changed else data), skin.changed


if __name__ == '__main__':
    todo = 0
    for name in [a for a in sys.argv[1:] if not a.startswith('--')] or sorted(TABLE):
        file = KIT / (name + '.glb')
        new, changed = mended(name, file.read_bytes())
        if changed:
            todo += 1
            print(f'{name}: {changed} triangles turned or added')
            if '--check' not in sys.argv:
                file.write_bytes(new)
    sys.exit(1 if todo and '--check' in sys.argv else 0)
