#!/usr/bin/env python3
"""Generates the GPU weather meshes: static clouds of camera-facing quads whose motion is computed entirely in the vertex shader.

The meshes carry no geometry of their own. Every quad stands for one rain streak, snowflake or spray droplet, and carries the random numbers
that the vertex program (game/render/wx_*.vp) turns into a position, a size and a lifetime. Nothing is simulated on the CPU and nothing is
allocated per frame: the engine draws one static mesh per effect.

Vertex layout (GLB, one primitive, one material named "Weather"):
  POSITION   x, y = the corner of the quad (-1 or +1; rain: x = side, y = 0 head / 1 tail)   z = random number r5
  TEXCOORD_0 the corner mapped to 0..1 (u, v)
  COLOR_0    r, g, b, a = random numbers r1..r4 of the quad (all four corners agree)

Output (beneath assets/processed/weather/): wx_rain.glb, wx_snow.glb, wx_spray.glb, wx_burst.glb, wx_steam.glb, wx_spindrift.glb, wx_cinders.glb. Deterministic: the same script always writes the same bytes.

The spray meshes use TEXCOORD_0 as an index instead of a corner: wx_spray = (kart 0..11, wheel 0..3), wx_burst = (event slot 0..7, droplet number); the corner is
then the sign pair of POSITION.xy (the vertex program derives the quad coordinates from it).

  python3 tools/asset_import/weather_volumes.py [--check]
"""
import json, random, struct, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/processed/weather'

RAIN_STREAKS = 6144
SNOW_FLAKES = 5120
KARTS, WHEELS, PER_WHEEL = 12, 4, 40          # wheel spray: particles per wheel (steady emission, the vertex program ages them)
BURSTS, PER_BURST = 8, 56                     # puddle splashes: event slots and droplets per splash
STEAM_WISPS, STEAM_PUFFS = 32, 128            # a steam vent (Sprint 6 T04-T10), per nozzle: wisps of the warning and puffs of the blast
STEAM_NOZZLES = (-3.0, 3.0)                   # where the nozzles stand (x in the frame of tf-vent-stack), the field is 12 m long and ends 9.7 m from the origin
STEAM_BOX = ((-8.0, 0.0, 1.0), (8.0, 6.5, 21.0))      # everything a puff can reach: the culling box of the mesh

DRIFT_SNAKES, DRIFT_STREAKS, DRIFT_PUFFS = 90, 380, 120         # the gust of the Ice Bridge Winds (Sprint 6 F05-T10): snow that creeps over the deck while it warns, streaks and torn clouds of the blast
DRIFT_LENGTH = 12.0                           # metres of the deck it blows over (the length of the hazard), centred on the origin of ff-wind-field
DRIFT_BOX = ((-3.0, -6.0, -8.0), (11.0, 4.0, 8.0))          # everything a flake can reach: the culling box of the mesh
CINDER_SNAKES, CINDER_EMBERS, CINDER_PUFFS = 90, 150, 190       # the gust of the Cinder Drifts (Sprint 6 F05-T12): ash that trickles over the shoulder while it warns, embers and torn clouds of ash of the blast
CINDER_LENGTH, CINDER_WALL = 16.0, -4.5       # metres of the road it blows over (the length of the hazard) and where the barrier stands (x); the frame has its origin in the middle of ff-cinder-bed, +x into the road
CINDER_BOX = ((-7.0, -1.0, -9.5), (8.5, 5.0, 9.5))

def glb(positions, uvs, colors, indices, material='Weather'):
    """Minimal binary glTF 2.0: one mesh, one triangle primitive, float attributes, 16-bit indices."""
    pos = b''.join(struct.pack('<3f', *p) for p in positions)
    uv = b''.join(struct.pack('<2f', *u) for u in uvs)
    col = b''.join(struct.pack('<4f', *c) for c in colors)
    idx = struct.pack('<%dH' % len(indices), *indices)
    chunks, views = [], []
    offset = 0
    for data, target in ((pos, 34962), (uv, 34962), (col, 34962), (idx, 34963)):
        pad = (-len(data)) % 4
        views.append({'buffer': 0, 'byteOffset': offset, 'byteLength': len(data), 'target': target})
        chunks.append(data + b'\0' * pad)
        offset += len(data) + pad
    blob = b''.join(chunks)
    lo = [min(p[i] for p in positions) for i in range(3)]
    hi = [max(p[i] for p in positions) for i in range(3)]
    doc = {
        'asset': {'version': '2.0', 'generator': 'riff-racers weather_volumes.py'},
        'scene': 0, 'scenes': [{'nodes': [0]}], 'nodes': [{'mesh': 0, 'name': 'Weather'}],
        'meshes': [{'name': 'Weather', 'primitives': [{'attributes': {'POSITION': 0, 'TEXCOORD_0': 1, 'COLOR_0': 2}, 'indices': 3, 'material': 0, 'mode': 4}]}],
        'materials': [{'name': material, 'pbrMetallicRoughness': {'baseColorFactor': [1, 1, 1, 1], 'metallicFactor': 0, 'roughnessFactor': 1}}],
        'accessors': [
            {'bufferView': 0, 'componentType': 5126, 'count': len(positions), 'type': 'VEC3', 'min': lo, 'max': hi},
            {'bufferView': 1, 'componentType': 5126, 'count': len(uvs), 'type': 'VEC2'},
            {'bufferView': 2, 'componentType': 5126, 'count': len(colors), 'type': 'VEC4'},
            {'bufferView': 3, 'componentType': 5123, 'count': len(indices), 'type': 'SCALAR'}],
        'bufferViews': views, 'buffers': [{'byteLength': len(blob)}]}
    text = json.dumps(doc, separators=(',', ':')).encode()
    text += b' ' * ((-len(text)) % 4)
    body = struct.pack('<II', len(text), 0x4E4F534A) + text + struct.pack('<II', len(blob), 0x004E4942) + blob
    return struct.pack('<III', 0x46546C67, 2, 12 + len(body)) + body


def quads(count, seed, corners):
    """count quads with `corners` = [(x, y, u, v)] (4 corners); returns the attribute lists and the triangle indices."""
    rnd = random.Random(seed)
    positions, uvs, colors, indices = [], [], [], []
    for i in range(count):
        r = [rnd.random() for _ in range(5)]
        r[4] = r[4] ** (1 / 3)         # the layer: more quads in the wide, far volumes (their volume grows with the square of the span), so the rain looks evenly dense in depth
        base = len(positions)
        for x, y, u, v in corners:
            positions.append((x, y, r[4]))
            uvs.append((u, v))
            colors.append((r[0], r[1], r[2], r[3]))
        indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    assert len(positions) <= 65535
    return positions, uvs, colors, indices


def indexed(groups, per_group, seed, wheels=None):
    """Quads addressed by (group, member): TEXCOORD_0 = the index pair, POSITION.xy = the corner sign, POSITION.z = r5, COLOR_0 = r1..r4."""
    rnd = random.Random(seed)
    positions, uvs, colors, indices = [], [], [], []
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for g in range(groups):
        for w in range(wheels or 1):
            for j in range(per_group):
                r = [rnd.random() for _ in range(5)]
                base = len(positions)
                member = w if wheels else j
                for x, y in corners:
                    positions.append((x, y, r[4]))
                    uvs.append((float(g), float(member)))
                    colors.append((r[0], r[1], r[2], r[3]))
                indices += [base, base + 1, base + 2, base, base + 2, base + 3]
    assert len(positions) <= 65535
    return positions, uvs, colors, indices


def steam(seed):
    """The puffs of a steam vent (game/render/steam.vp): POSITION = where a puff of the blast comes to rest (y = 0: a wisp of the warning), TEXCOORD_0 = the corner sign, COLOR_0 = r1..r4. Two empty quads span the box."""
    rnd = random.Random(seed)
    positions, uvs, colors, indices = [], [], [], []

    def quad(place, r, corners=((-1, -1), (1, -1), (1, 1), (-1, 1))):
        base = len(positions)
        for corner in corners:
            positions.append(place)
            uvs.append(corner)
            colors.append(tuple(r))
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    for corner in STEAM_BOX:
        quad(corner, (0, 0, 0, 0), ((0, 0),) * 4)
    for x in STEAM_NOZZLES:
        for i in range(STEAM_WISPS):
            quad((x, 0.0, 2.5), [(i + rnd.random()) / STEAM_WISPS, rnd.random(), rnd.random(), rnd.random()])
        order = list(range(STEAM_PUFFS))
        rnd.shuffle(order)
        for i, k in enumerate(order):
            far = ((k + rnd.random()) / STEAM_PUFFS) ** .72                  # more puffs at the far edge of the field: it is wider there and it is the line a driver must see
            z = 3.4 + 6.0 * far
            across = (i * .618034 + rnd.random() * .1) % 1 * 2 - 1
            quad((x + across * (1.3 + 1.6 * far), .38 + .42 * rnd.random(), z), [(i + rnd.random()) / STEAM_PUFFS, rnd.random(), rnd.random(), rnd.random()])
    return positions, uvs, colors, indices


def gust(seed, box, length, snakes, streaks, puffs, creep, blast, height):
    """A blown gust (game/render/gust.glsl): POSITION = where a flake is born (x with the wind, y over the road, 0 = what creeps while it warns, z along it), TEXCOORD_0 = the corner sign, COLOR_0 = r1..r4
    (r2 < 0.2: a torn cloud instead of a streak). `creep` and `blast` = (first x, width) of the strips they are born in, `height` = (lowest, range). Two empty quads span the box."""
    rnd = random.Random(seed)
    positions, uvs, colors, indices = [], [], [], []

    def quad(place, r, corners=((-1, -1), (1, -1), (1, 1), (-1, 1))):
        base = len(positions)
        for corner in corners:
            positions.append(place)
            uvs.append(corner)
            colors.append(tuple(r))
        indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
    for corner in box:
        quad(corner, (0, 0, 0, 0), ((0, 0),) * 4)
    for count, kind in ((snakes, 'snake'), (streaks, 'streak'), (puffs, 'puff')):
        for i in range(count):
            z = (((i * .618034) % 1 + rnd.random() * .06) % 1 - .5) * (length - .6)
            r2 = rnd.random() * .19 if kind == 'puff' else .21 + .79 * rnd.random()
            born = (creep[0] + creep[1] * rnd.random(), 0.0, z) if kind == 'snake' else (blast[0] + blast[1] * rnd.random(), height[0] + height[1] * rnd.random() ** 1.5, z)
            quad(born, [(i + rnd.random()) / count, r2, rnd.random(), rnd.random()])
    return positions, uvs, colors, indices


def spindrift(seed):
    """The blown snow of the Ice Bridge Winds: x across the deck to the lee."""
    return gust(seed, DRIFT_BOX, DRIFT_LENGTH, DRIFT_SNAKES, DRIFT_STREAKS, DRIFT_PUFFS, (.3, 2.2), (-.7, 1.5), (.25, 1.75))


def cinders(seed):
    """The embers and the ash of the Cinder Drifts: x from the barrier into the road."""
    return gust(seed, CINDER_BOX, CINDER_LENGTH, CINDER_SNAKES, CINDER_EMBERS, CINDER_PUFFS, (CINDER_WALL + .1, .9), (CINDER_WALL - .9, 1.8), (.25, 1.6))


def build():
    # rain: a streak is a thin strip, x = side (-1, +1), y = 0 at the head and 1 at the tail
    rain = quads(RAIN_STREAKS, 20261018, [(-1, 0, 0, 0), (1, 0, 1, 0), (1, 1, 1, 1), (-1, 1, 0, 1)])
    # snow: a flake is a square, both coordinates -1 / +1
    snow = quads(SNOW_FLAKES, 20261019, [(-1, -1, 0, 0), (1, -1, 1, 0), (1, 1, 1, 1), (-1, 1, 0, 1)])
    spray = indexed(KARTS, PER_WHEEL, 20261020, wheels=WHEELS)
    burst = indexed(BURSTS, PER_BURST, 20261021)
    return {'wx_rain.glb': glb(*rain), 'wx_snow.glb': glb(*snow), 'wx_spray.glb': glb(*spray), 'wx_burst.glb': glb(*burst),
            'wx_steam.glb': glb(*steam(20261225), material='Surface'), 'wx_spindrift.glb': glb(*spindrift(20261228), material='Surface'),
            'wx_cinders.glb': glb(*cinders(20261229), material='Surface')}


def main():
    files = build()
    if '--check' in sys.argv:
        bad = [name for name, data in files.items() if not (OUT / name).is_file() or (OUT / name).read_bytes() != data]
        if bad:
            print('weather volumes out of date: ' + ', '.join(bad))
            return 1
        print('weather volumes up to date')
        return 0
    OUT.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (OUT / name).write_bytes(data)
        print('wrote', (OUT / name).relative_to(ROOT), len(data), 'bytes')
    return 0


if __name__ == '__main__':
    sys.exit(main())
