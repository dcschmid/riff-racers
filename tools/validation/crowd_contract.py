#!/usr/bin/env python3
"""Sprint 6 G09: no spectators where a kart can drive (docs/crowd-lod.md). Every crowd terrace of the life data and every stand among the landmarks, with the
surface of its real model (vertices and triangle edges, half a metre apart), against the road up to the barrier line, the shortcut routes and the pit lane, at
kart height; their triangle budgets; and that no block swings as a whole. The Placer of the layout generators looks at a prop's centre only, so a long terrace can reach into a bend or a lane it does not stand on.
Not covered: gameplay clearance (track_contract.py), pit crews (they belong in the lane's apron).
"""
import json
import math
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'tools/asset_import'), str(ROOT / 'tools/validation')]
import track_paths                                                    # noqa: E402
from glb import GLB                                                   # noqa: E402
from track_geometry import pit_clearance, segments                    # noqa: E402

SPECTATORS = re.compile(r'^(crowd-|grandstand-|riot-stand|riot-alley-stand|cath-stand|ff-stand|ff-hall-[ab]|ff-lookout|tf-stand|tf-gallery)')
SPACING, CELL = .5, 20.0
BELOW, ABOVE = .5, 3.0            # the height a corridor takes: from just under the road to above a kart and its driver
# Budgets per track (docs/crowd-lod.md): a little above the largest values of today's five tracks. A block of the moving crowd is one draw call, a built-in stand none. Raised on 2026-12-23, when the people left the
# baked stands (which cost 733 000 triangles on Razorline Riot, drawn by the chunk) for moving blocks of their own, drawn and hidden stand by stand; the frame rate was measured before and after (docs/crowd-lod.md).
BLOCK_TRIANGLES, BLOCKS, BLOCK_SUM, STAND_SUM = 48000, 56, 1250000, 200000
_surfaces, _shapes = {}, {}


def shape(path):
    """(triangles, primitives) of a model."""
    if path not in _shapes:
        doc = GLB(ROOT / path).doc
        prims = [p for mesh in doc['meshes'] for p in mesh['primitives']]
        _shapes[path] = (sum(doc['accessors'][p['indices'] if 'indices' in p else p['attributes']['POSITION']]['count'] // 3 for p in prims), len(prims))
    return _shapes[path]


def budgets(track, life):
    """Messages for a track whose spectators cost more than the budgets. `crowd-` assets are the moving blocks of the life data, the others stands baked into the circuit."""
    found, blocks, total, stands = [], 0, 0, 0
    for entry in life:
        if entry['asset'].startswith('crowd-') and entry.get('environment_animation'):
            found.append(f"{entry['id']} ({entry['asset']}) swings as one block: its people move on their own (game/render/crowd.vp), drop the environment_animation")
    for ident, asset, path, *_ in spectators(track, life):
        triangles, prims = shape(path)
        if not asset.startswith('crowd-'):
            stands += triangles
            continue
        blocks, total = blocks + 1, total + triangles
        if triangles > BLOCK_TRIANGLES or prims != 1:
            found.append(f'{ident} ({asset}) has {triangles} triangles in {prims} primitives, budget {BLOCK_TRIANGLES} in 1')
    for what, value, limit in (('crowd blocks', blocks, BLOCKS), ('crowd block triangles', total, BLOCK_SUM), ('stand triangles', stands, STAND_SUM)):
        if value > limit:
            found.append(f'{value} {what}, budget {limit}')
    return found


def surface(path):
    """Points on the model's surface, thinned to one per 0.4 m x 0.5 m x 0.4 m."""
    if path not in _surfaces:
        glb, kept = GLB(ROOT / path), {}

        def keep(p):
            kept.setdefault((round(p[0] / .4), round(p[1] / .5), round(p[2] / .4)), p)
        for mesh in glb.doc['meshes']:
            for prim in mesh['primitives']:
                points = list(glb.values(prim['attributes']['POSITION']))
                order = [i[0] for i in glb.values(prim['indices'], normalized=False)] if 'indices' in prim else list(range(len(points)))
                for t in range(0, len(order) - 2, 3):
                    corners = [points[order[t + k]] for k in range(3)]
                    for a, b in ((corners[0], corners[1]), (corners[1], corners[2]), (corners[2], corners[0])):
                        steps = max(1, int(math.dist(a, b) / SPACING))
                        for s in range(steps + 1):
                            keep([a[i] + (b[i] - a[i]) * s / steps for i in range(3)])
        _surfaces[path] = list(kept.values())
    return _surfaces[path]


def corridors(track):
    """Grid cell -> (name, ax, az, ay, bx, bz, by, half width) of every main segment (up to the barrier) and shortcut leg that reaches into the cell."""
    legs = [('the road', s['p'], s['q'], s['width'] / 2 + s['shoulder']) for s in segments(track)]
    legs += [('route ' + r['id'], a, b, r['width'] / 2) for r in track.get('shortcuts', []) for a, b in zip(r['points'], r['points'][1:])]
    grid = defaultdict(list)
    for name, a, b, half in legs:
        row = (name, a['x'], a['z'], a.get('y', 0), b['x'], b['z'], b.get('y', 0), half)
        for i in range(int((min(a['x'], b['x']) - half) // CELL), int((max(a['x'], b['x']) + half) // CELL) + 1):
            for j in range(int((min(a['z'], b['z']) - half) // CELL), int((max(a['z'], b['z']) + half) // CELL) + 1):
                grid[i, j].append(row)
    return grid


def spectators(track, life):
    """(id, asset name, model path, position, yaw, scale) of every spectator object of a track."""
    for entry in life:
        if SPECTATORS.match(entry['asset']):
            model = (ROOT / f"game/content/environment/{entry['asset']}.model").read_text()
            yield entry['id'], entry['asset'], model.split('mesh: "')[1].split('"')[0].lstrip('/'), entry['position'], entry.get('yaw', 0), entry.get('scale') or 1
    for item in track.get('landmarks', []):
        name = Path(item.get('asset', '')).stem
        if SPECTATORS.match(name):
            p, scale = item['position'], item.get('scale') or [1]
            yield item['id'], name, item['asset'].lstrip('/'), [p['x'], p.get('y', 0), p['z']], item.get('yaw', 0), max(scale)


def intrusions(track, life):
    """(id, asset, corridor, metres inside) for every spectator object that reaches into a corridor; the deepest point per corridor."""
    grid, pit = corridors(track), track.get('pitlane')
    pit_box = None
    if pit:
        xs, zs = [p['x'] for p in pit['points']], [p['z'] for p in pit['points']]
        pit_box = (min(xs) - 25, max(xs) + 25, min(zs) - 25, max(zs) + 25)
    found = []
    for ident, asset, path, position, yaw, scale in spectators(track, life):
        s, c = math.sin(yaw), math.cos(yaw)
        worst = {}
        for lx, ly, lz in surface(path):
            x = position[0] + (c * lx + s * lz) * scale
            y = position[1] + ly * scale
            z = position[2] + (c * lz - s * lx) * scale
            for name, ax, az, ay, bx, bz, by, half in grid.get((int(x // CELL), int(z // CELL)), ()):
                dx, dz = bx - ax, bz - az
                u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-9)))
                inside = half - math.hypot(x - ax - dx * u, z - az - dz * u)
                road = ay + (by - ay) * u
                if inside > worst.get(name, 0) and road - BELOW < y < road + ABOVE:
                    worst[name] = inside
            if pit_box and pit_box[0] < x < pit_box[1] and pit_box[2] < z < pit_box[3] and -BELOW < y < ABOVE and pit_clearance(track, x, z) <= 0:
                worst['the pit lane'] = max(worst.get('the pit lane', 0), .01)
        found += [(ident, asset, name, round(depth, 2)) for name, depth in worst.items()]
    return found


def check(track, life, track_id):
    return [f'spectators: {track_id}: {ident} ({asset}) reaches into {name}' + ('' if name == 'the pit lane' else f' by {depth} m')
            for ident, asset, name, depth in intrusions(track, life)] + [f'spectators: {track_id}: {message}' for message in budgets(track, life)]


def main():
    failed = False
    for paths in track_paths.tracks(ROOT):
        track = json.loads((ROOT / paths.track_json).read_text())
        life = json.loads((ROOT / paths.life_json).read_text())
        errors = check(track, life, paths.id)
        failed = failed or bool(errors)
        print(f"{paths.id}: {len(list(spectators(track, life)))} spectator objects: {'FAIL' if errors else 'PASS'}")
        for error in errors:
            print('  ' + error)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
