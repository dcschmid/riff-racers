#!/usr/bin/env python3
"""Generic lap assembler for generated tracks.

A track spec (tools/asset_import/tracks/<id>.py) describes its lap with the same Line/Path primitives the
Iron Chorus layout uses and returns gameplay features; this module closes the loop (position and heading),
derives gates, respawns, spawns, chunks and art zones, dresses the road-side with the shared Placer and
returns the track.json / life.json content. `layout.py --track <id> [--write] [--plot out.svg]` is the CLI.

Spec contract (module attributes):
  META      id, world_id, laps, max_grid_size, width, shoulder
  SECTIONS  {section id: (display name, idea)}   every Path section id must appear here
  START     (x, z, heading degrees) of node 1 (the finish line); GUESS/BOUNDS: three free closure params
  build(free) -> layout_path.Path ending where the lap closes
  gate_nodes(ctx) -> ascending node numbers, first == 1
  features(ctx) -> dict of track.json feature lists (+ optional 'extra_respawns', 'palette', ...)
  dress(placer, ctx), life(placer, ctx) -> list, light_pools(placer, ctx) -> list
  KIT (extra visual-kit module names), SKY (presentation sky asset id), SKYLINE (bool)
"""
import importlib, json, math, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import track_paths
from layout_closure import solve
from layout_features import chunk_list, ground_extents, node_at_distance, point_to_route
from layout_path import length_between, total_length, clearance_report, svg, distance

ROOT = Path(__file__).resolve().parents[2]
KIT_DIR = 'assets/processed/metal/'
BASE_KIT = ('metal-barrier-a', 'metal-barrier-b')


def load(track_id):
    return importlib.import_module('tracks.' + track_id)


def lerp(a, b, t):
    return a + (b - a) * t


ENTRY_CLEAR = 1.6                # metres the entry gate of a route keeps from the gate at its second point (tests/route_progress.lua: a kart must not cross two of them in one step)


class Ctx:
    """What a spec sees while assembling: nodes, marks and helpers that need the finished lap."""

    def __init__(self, spec, nodes, marks):
        self.spec, self.nodes, self.marks = spec, nodes, marks
        self.meta = spec.META
        self.gate_list = []
        self.crossings = []

    def zone(self, section):
        """(first, last) node numbers of a section."""
        hits = [i for i, n in enumerate(self.nodes, 1) if n['section'] == section]
        if not hits:
            raise KeyError('no nodes in section ' + section)
        return hits[0], hits[-1]

    def y(self, node):
        return self.nodes[node - 1].get('y', 0)

    def entry_gate(self, node):
        return next(i + 1 for i, g in enumerate(self.gate_list) if g['node'] > node)

    def frame(self, node, along=0.0, lateral=0.0):
        from layout_features import at
        return at(self.nodes, node, along, lateral)

    def node_after(self, node, meters):
        return node_at_distance(self.nodes, node, meters)

    def node_before(self, node, meters):
        """Node about `meters` behind `node` along the lap."""
        n, i, total = len(self.nodes), node, 0.0
        while total < meters:
            i = (i - 2) % n + 1
            total += distance(self.nodes[(i - 1) % n], self.nodes[i % n])
        return i

    def route(self, ident, name, entry_key, exit_key, profile, width, **extra):
        """profile rows (u along chord, v lateral right+, y relative to the main surface, AI speed[, flags]).

        Deck height = main-road height blended entry->exit + the relative value; end points sit on the main nodes.
        """
        entry, exit_ = self.marks[entry_key], self.marks[exit_key]
        a, b = self.nodes[entry - 1], self.nodes[exit_ - 1]
        length = distance(a, b)
        ux, uz = (b['x'] - a['x']) / length, (b['z'] - a['z']) / length
        rx, rz = uz, -ux
        ya, yb = a.get('y', 0), b.get('y', 0)
        pts = []
        for row in profile:
            u, v, rel, speed = row[:4]
            point = dict(x=round(a['x'] + ux * length * u + rx * v, 3), z=round(a['z'] + uz * length * u + rz * v, 3),
                         y=round(lerp(ya, yb, u) + rel, 3), speed=speed)
            if len(row) > 4:
                point.update(row[4])
            pts.append(point)
        pts[0].update(x=a['x'], z=a['z'], y=ya)
        pts[-1].update(x=b['x'], z=b['z'], y=yb)
        route = dict(id=ident, name=name, node=entry, exit_node=exit_, width=width, points=pts,
                     entry_gate=self.entry_gate(entry), **extra)
        if route.get('kind') in ('corridor', 'drop') and 'openings' not in route:
            route['openings'] = self.corridor_walls(route, 2.4 if route['kind'] == 'corridor' else 1.4)
        return route

    def start_earlier(self, route, count, lane=0.0):
        """Move the first point of `route` `count` nodes up the road, onto its centre line or into the lane `lane` metres beside it (+ = left of the heading; the road must run straight at the first leg there). The entry gate
        keeps its place on the ground, so the cut is entered where it was; the karts of two lanes only aim at the one mouth sooner, and meet beside each other instead of across each other (Sprint 6 T04-T15,
        with a lane F05-T15)."""
        old, second = route['points'][0], route['points'][1]
        node = route['node'] - count
        p = self.nodes[node - 1]
        x, z = p['x'], p['z']
        if lane:
            x, z, yaw = self.frame(node)
            x, z = round(x + math.cos(yaw) * lane, 3), round(z - math.sin(yaw) * lane, 3)
        start = dict(x=x, z=z, y=p.get('y', 0), speed=old['speed'])
        first, whole = distance(old, second), distance(start, second)
        route['entry_u'] = round(min(1 - (1 - route.get('entry_u', .5)) * first / whole, 1 - ENTRY_CLEAR / whole, .95), 4)
        route['points'][0] = start
        route['node'], route['entry_gate'] = node, self.entry_gate(node)

    def merge_lane(self, route, first, lane):
        """Replace the points of `route` from number `first` (1-based) on by points beside the road: `lane` = [(nodes after the exit mark, may be a fraction; metres beside the centre, right +)]. A cut that
        comes back on the outside of a bend meets the road karts there if it runs on to the centre (Cathedral C03-T15, Thunderforge T04-T15). The heading at a node is the mean of the legs around it, so the
        line stays parallel to the road through the bend; the speeds of the replaced points are kept (the last one repeats). Afterwards the openings must be computed again (`corridor_walls`)."""
        old, nodes, n = route['points'][first - 1:], self.nodes, len(self.nodes)
        points = []
        for k, (after, lateral) in enumerate(lane):
            node, f = divmod(route['exit_node'] + after, 1)
            ends = []
            for i in (int(node), int(node) + 1):
                a, p, b = nodes[(i - 2) % n], nodes[(i - 1) % n], nodes[i % n]
                yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
                ends.append((p['x'] + math.cos(yaw) * lateral, p['z'] - math.sin(yaw) * lateral, p.get('y', 0)))
            x, z, y = (u + (v - u) * f for u, v in zip(*ends))
            points.append(dict(x=round(x, 3), z=round(z, 3), y=round(y, 3), speed=old[min(k, len(old) - 1)]['speed']))
        route['points'] = route['points'][:first - 1] + points
        route['end_lane'] = lane[-1][1]                # the validator accepts an end this far from the centre line, inside the road (like `start_lane` of Frostfire Run)
        route['exit_node'] = round(node + f)          # the AI compares the cut with the road up to this node (route_cost.lua), so it is the node the line really ends beside

    def corridor_walls(self, route, margin=2.4):
        """Barrier gaps for a ground corridor: every main-barrier segment (either side) that crosses its path.

        Segment-accurate (not node-sampled): a wall piece between two nodes can cross the corridor without any node
        near it, which would leave a solid wall inside the shortcut."""
        n = len(self.nodes)
        half = route['width'] / 2 + margin
        shoulder = self.meta['shoulder']
        hits = {1: [], -1: []}
        for i in range(route['node'] - 3, route['exit_node'] + 4):
            node = (i - 1) % n + 1
            for side in (1, -1):
                pts = []
                for k in (node, node % n + 1):
                    x, z, yaw = self.frame(k, 0, 0)
                    w = self.nodes[k - 1].get('width', self.meta['width']) / 2 + shoulder
                    pts.append((x + math.cos(yaw) * side * w, z - math.sin(yaw) * side * w))
                for t in range(7):
                    px = pts[0][0] + (pts[1][0] - pts[0][0]) * t / 6
                    pz = pts[0][1] + (pts[1][1] - pts[0][1]) * t / 6
                    if min(point_to_route(px, pz, route)) < half:
                        hits[side].append(node)
                        break
        openings = []
        for side, nodes in hits.items():
            runs = []
            for node in sorted(set(nodes)):
                if runs and node - runs[-1][1] <= 1:
                    runs[-1][1] = node
                else:
                    runs.append([node, node])
            openings += [dict(side=side, **{'from': a_, 'to': b_}) for a_, b_ in runs]
        if not openings:
            raise ValueError('route corridor never crosses a barrier line: ' + route['id'])
        return openings


def auto_gates(ctx, spacing=75.0, keep=(), avoid=()):
    """Gate node numbers about `spacing` metres apart (node 1 first).

    `keep` nodes are always gates; `avoid` is a list of (entry, exit) route windows: no gate may sit strictly inside
    one, so a shortcut can never skip a mandatory checkpoint. A candidate inside a window moves to its exit node.
    """
    nodes, n = ctx.nodes, len(ctx.nodes)
    gates, node = [1], 1
    while True:
        node = node_at_distance(nodes, node, spacing)
        if node <= gates[-1] or length_between(nodes, node, 1) < spacing * .6:
            break
        for entry, exit_ in avoid:
            if entry < node < exit_:
                node = exit_
        if node > gates[-1] and length_between(nodes, node, 1) >= spacing * .6:
            gates.append(node)
    result = sorted(set(gates) | set(keep))
    for entry, exit_ in avoid:
        result = [g for g in result if not entry < g < exit_]
    return result


def respawn_list(nodes, gate_list, extras, spacing=40.0, avoid=()):
    """Every gate plus a recovery point about every 40 m inside its interval; `extras` {kind: node} are added.

    `avoid` lists inclusive (first, last) node windows (hazard footprints) that never receive an interval recovery point."""
    picked = {}
    count = len(gate_list)
    for k, g in enumerate(gate_list):
        nxt = gate_list[(k + 1) % count]['node']
        node = g['node']
        picked[node] = 'gate'
        while True:
            node = node_at_distance(nodes, node, spacing)
            span = length_between(nodes, g['node'], node)
            if span >= length_between(nodes, g['node'], nxt) - spacing * .5 or node == nxt:
                break
            if not any(lo <= node <= hi for lo, hi in avoid):
                picked[node] = 'interval'
    for name, node in extras.items():
        picked[node] = name
    return [dict(id=f'respawn_{node}', node=node, kind=kind) for node, kind in sorted(picked.items())]


def spawn_list(n):
    slots = [(n, -2.1), (n, 2.1), (n - 1, -2.1), (n - 1, 2.1), (n - 2, -2.1), (n - 2, 2.1),
             (n, -4.9), (n, 4.9), (n - 1, -4.9), (n - 1, 4.9), (n - 2, -4.9), (n - 2, 4.9)]
    return [dict(id=f'driver_{k}', node=node, lane=lane) for k, (node, lane) in enumerate(slots, 1)]


def section_list(nodes, table):
    runs = []
    for i, node in enumerate(nodes, 1):
        if runs and runs[-1][0] == node['section']:
            runs[-1][2] = i
        else:
            runs.append([node['section'], i, i])
    return [dict(id=s, name=table[s][0], nodes=[a, b], idea=table[s][1]) for s, a, b in runs]


def closed_path(spec):
    x, z, heading = spec.START
    start = (x, z, math.radians(heading))
    free = solve(spec.build, spec.GUESS, start, spec.BOUNDS)
    path = spec.build(free)
    first, last = path.nodes[0], path.nodes[-1]
    if math.hypot(first['x'] - last['x'], first['z'] - last['z']) > 1e-3:
        raise ValueError('lap does not close on node 1')
    if path.elevation and abs(path.y) > 1e-3:
        raise ValueError(f'lap height does not close: net rise {path.y:.3f} m')
    return path, free


DECK_THICKNESS = .6       # deck slab under an elevated road (track_geometry.deck_geometry)
OVERPASS_CLEARANCE = 7.0  # free height between the lower road and the underside of the deck above it
CROSSING_MARGIN = 10      # nodes added on each side of a crossing so level matching has context


def find_crossings(nodes, shoulder):
    """Overpasses: node pairs far apart along the lap whose roads (surface plus barrier line) overlap in plan.

    Returns [dict(id, upper=[first, last], lower=[first, last], clearance)] (1-based node ranges, padded by CROSSING_MARGIN).
    Raises when two overlapping roads are not separated by OVERPASS_CLEARANCE: a flat crossing is never allowed.
    """
    n = len(nodes)
    cumulative, run = [], 0.0
    for i in range(n):
        cumulative.append(run)
        run += distance(nodes[i], nodes[(i + 1) % n])
    pairs = []
    for i in range(n):
        for j in range(i + 1, n):
            along = min(cumulative[j] - cumulative[i], run - (cumulative[j] - cumulative[i]))
            if along < 60:
                continue
            reach = (nodes[i].get('width', 12) + nodes[j].get('width', 12)) / 2 + 2 * shoulder + 3.0
            if distance(nodes[i], nodes[j]) < reach:
                pairs.append((i, j))
    if not pairs:
        return []
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for i, j in pairs:
        parent[find(i)] = find(j)
    clusters = {}
    for i, j in pairs:
        group = clusters.setdefault(find(i), dict(upper=set(), lower=set(), gap=1e9))
        hi, lo = (i, j) if nodes[i].get('y', 0) >= nodes[j].get('y', 0) else (j, i)
        group['upper'].add(hi)
        group['lower'].add(lo)
        group['gap'] = min(group['gap'], nodes[hi].get('y', 0) - nodes[lo].get('y', 0) - DECK_THICKNESS)
    out = []
    for k, group in enumerate(sorted(clusters.values(), key=lambda g: min(g['upper'])), 1):
        if group['gap'] < OVERPASS_CLEARANCE or group['upper'] & group['lower']:
            raise ValueError(f"roads overlap with only {group['gap']:.1f} m clearance (need {OVERPASS_CLEARANCE} m) near node {min(group['upper']) + 1}")
        pad = lambda ids: [max(1, min(ids) + 1 - CROSSING_MARGIN), min(n, max(ids) + 1 + CROSSING_MARGIN)]
        out.append(dict(id=f'overpass_{k}', upper=pad(group['upper']), lower=pad(group['lower']), clearance=round(group['gap'], 2)))
    return out


track_skipped = {}
track_skips = {}
track_ghosts = {}


def assemble(track_id):
    """Returns (track dict, life list) exactly as they are written to track.json / life.json."""
    spec = load(track_id)
    path, free = closed_path(spec)
    nodes = path.nodes[:-1]                       # the last node coincides with node 1
    ctx = Ctx(spec, nodes, path.marks)
    n, meta = len(nodes), spec.META
    points = []
    for node in nodes:
        point = {k: node[k] for k in ('x', 'z', 'speed', 'width')}
        for k in ('x', 'z'):
            point[k] = round(point[k], 4)
        if 'y' in node:
            point['y'] = node['y']
        if node.get('drift'):
            point['drift'] = True
        if 'shoulder' in node:
            point['shoulder'] = node['shoulder']
        points.append(point)
    ctx.crossings = find_crossings(nodes, meta['shoulder'])
    gate_nodes = spec.gate_nodes(ctx)
    if gate_nodes[0] != 1 or gate_nodes != sorted(set(gate_nodes)):
        raise ValueError('gate nodes must be unique, ascending and start at node 1')
    ctx.gate_list = [dict(id=f'gate_{k}', order=k, node=node) for k, node in enumerate(gate_nodes, 1)]
    features = dict(spec.features(ctx))
    extras = features.pop('extra_respawns', {})
    for gate in ctx.gate_list:                    # a gate may be wider than its road: lateral [lo, hi] metres around the node (a pit lane crosses it)
        if gate['order'] in features.get('gate_spans', {}):
            gate['span'] = features['gate_spans'][gate['order']]
    features.pop('gate_spans', None)
    avoid = features.pop('respawn_avoid', [])
    track = dict(id=meta['id'], world_id=meta['world_id'], laps=meta['laps'], max_grid_size=meta['max_grid_size'],
                 width=meta['width'], shoulder=meta['shoulder'], points=points,
                 checkpoints=ctx.gate_list, finish='gate_1', spawns=spawn_list(n))
    for key in ('boost_pads', 'ramps', 'landing_zones', 'timed_hazards', 'pulse_lanes', 'shortcuts'):
        track[key] = features.pop(key, [])
    track['respawns'] = respawn_list(nodes, ctx.gate_list, extras, avoid=avoid)
    if ctx.crossings:                             # only overpass tracks carry the key, so other tracks stay byte-identical
        track['crossings'] = ctx.crossings
    track['music_triggers'] = features.pop('music_triggers', [])
    track['remix_triggers'] = []
    track['art_zones'] = section_list(nodes, spec.SECTIONS)
    track.update(features)                        # grip_zones, conveyors, palette, ...
    track.update(landmarks=list(getattr(spec, 'LANDMARKS', [])), marks=path.marks, assets=[],
                 visual_kit={}, skyline_compounds=[], ground=ground_extents(nodes, getattr(spec, 'GROUND_MARGIN', 110.0)),
                 chunks=chunk_list(nodes))
    from layout_props import Placer
    from layout_life import skyline, distant_rigs
    placer = Placer(track, nodes, path.marks)
    spec.dress(placer, ctx)
    if getattr(spec, 'SKYLINE', False):
        track['skyline_compounds'] = skyline(placer, track, nodes, getattr(spec, 'SKYLINE_COUNT', 16))
    track['landmarks'] = track['landmarks'] + placer.items
    import ghost_colliders
    track_ghosts[track_id] = ghost_colliders.add(track)         # solid props that stand where a kart can drive get their collision (see ghost_colliders.py)
    track_skipped[track_id] = placer.skipped
    track_skips[track_id] = dict(placer.skips)
    if getattr(spec, 'DISTANT_RIGS', False):
        track['landmarks'] = track['landmarks'] + distant_rigs(placer, track, nodes, track['skyline_compounds'])
    if getattr(spec, 'SHARED_MODELS', ()):         # only tracks that use it carry the key, so the others stay byte-identical
        track['shared_parts'] = shared_parts(track['landmarks'], spec.SHARED_MODELS)
    prune_far_chunks(track)
    track['light_pools'] = spec.light_pools(placer, ctx)
    kit = {name: f'{KIT_DIR}{name}.glb' for name in (*BASE_KIT, *getattr(spec, 'KIT', ()))}
    for base, variant in zip(BASE_KIT, getattr(spec, 'BARRIER_KIT', ())):    # per-track barrier look
        kit[base] = f'{KIT_DIR}{variant}.glb'
    for style, variant in getattr(spec, 'BARRIER_STYLES', {}).items():      # barrier variants a track may use per stretch (track['barrier_zones'])
        kit['barrier-' + style] = f'{KIT_DIR}{variant}.glb'
    track['visual_kit'] = kit
    used = {i['asset'] for i in track['landmarks'] if i.get('asset')} | set(kit.values())
    paths = track_paths.for_id(track_id)
    chunks = [str(paths.glb(c['id'])) for c in track['chunks']]
    track['assets'] = sorted(used) + chunks + ['assets/processed/kart.glb']
    sky = [dict(id='night_sky', asset=spec.SKY, position=[0, 0, 0], yaw=0)]
    life = sky + list(spec.life(placer, ctx))
    return track, life


def shared_parts(landmarks, names):
    """Ids of the landmarks that stay models of their own (track['shared_parts']) instead of being baked into a chunk: every copy of the kit modules `names`, so that all of them use
    one vertex buffer. A copy with an uneven scale or a pitch is baked as before: the engine turns normals with the plain world matrix, so it would be lit differently."""
    out = []
    for name in names:
        copies = [i for i in landmarks if i.get('asset') == f'{KIT_DIR}{name}.glb']
        if not copies:
            raise ValueError('SHARED_MODELS: no landmark uses ' + name)
        out += [i['id'] for i in copies if not i.get('pitch') and len(set(i.get('scale', [1]))) == 1]
    return out


FAR_DISTANCE = 70.0      # tools/blender/circuit_chunks.py: objects this far from the road go to a far quadrant


def prune_far_chunks(track):
    """Keep only far-field chunks that will hold objects (the Blender export rejects empty chunks)."""
    g, pts = track['ground'], track['points']
    used = set()
    objects = [(i['position']['x'], i['position']['z']) for i in track['landmarks'] if i['id'] not in track.get('shared_parts', ())]
    objects += [(h['x'], h['z']) for h in track.get('skyline_compounds', [])]
    for x, z in objects:
        if min(math.hypot(p['x'] - x, p['z'] - z) for p in pts) > FAR_DISTANCE:
            used.add('far_' + ('n' if z >= g['z'] else 's') + ('e' if x >= g['x'] else 'w'))
    track['chunks'] = [c for c in track['chunks'] if not c['id'].startswith('far_') or c['id'] in used]


def sections_report(nodes):
    seen, order = {}, []
    for i, node in enumerate(nodes, 1):
        s = node['section']
        if s not in seen:
            seen[s] = [i, i]
            order.append(s)
        seen[s][1] = i
    return [(s, seen[s][0], seen[s][1], length_between(nodes, seen[s][0], seen[s][1] % len(nodes) + 1)) for s in order]


def predicted_lap(nodes):
    """Seconds at the authored AI speeds (a lower bound for a normal bot; the lap harness measures the real value)."""
    return sum(distance(nodes[i], nodes[(i + 1) % len(nodes)]) / nodes[i]['speed'] for i in range(len(nodes)))


def plot(track, nodes, out):
    from layout_features import at
    from layout_props import SIZE
    extras = []
    for r in track['shortcuts']:
        extras.append(('line', [(q['x'], q['z']) for q in r['points']], '#ff4fd8' if r['kind'] in ('bridge', 'drop') else '#7fffd4', r['width']))
    for ramp in track['ramps']:
        if ramp.get('route'):
            continue
        px, pz, yaw = at(nodes, ramp['node'], 0, ramp.get('offset', 0))
        extras.append(('box', px, pz, ramp['width'], ramp['length'], yaw, '#ffb020'))
    for g in track['checkpoints']:
        gx, gz, yaw = at(nodes, g['node'])
        extras.append(('text', gx + 3, gz + 3, 'G%d' % g['order'], '#ffffff'))
    for h in track['timed_hazards']:
        gx, gz, yaw = (h['x'], h['z'], h['yaw']) if h.get('route') else at(nodes, h['node'], 0, h['side'] * 4)
        extras.append(('box', gx, gz, h['reach'], h['length'], yaw, '#ff3030'))
    for pad in track['boost_pads']:
        if 'yaw' in pad:
            extras.append(('box', pad['x'], pad['z'], pad.get('width', 6), pad.get('length', 6), pad['yaw'], '#ff8a2a' if pad.get('kind') == 'fire' else '#40e0e0'))
            continue
        gx, gz, yaw = at(nodes, pad['node'], 0, pad.get('offset', 0))
        extras.append(('box', gx, gz, pad.get('width', 6), pad.get('length', 6), yaw, '#ff8a2a' if pad.get('kind') == 'fire' else '#40e0e0'))
    for zone in track.get('grip_zones', []):
        for node in range(zone['from'], zone['to'] + 1, 2):
            gx, gz, yaw = at(nodes, node, 0, zone.get('offset', 0))
            extras.append(('box', gx, gz, zone['width'], 6.0, yaw, '#9ad8ff'))
    for belt in track.get('conveyors', []):
        if 'yaw' in belt:
            extras.append(('box', belt['x'], belt['z'], belt['width'], belt['length'], belt['yaw'], '#ffcc33'))
        else:
            gx, gz, yaw = at(nodes, belt['node'], 0, belt.get('offset', 0))
            extras.append(('box', gx, gz, belt['width'], belt['length'], yaw, '#ffcc33'))
    for item in track['landmarks']:
        name = item['asset'].split('/')[-1][:-4]
        w, d = SIZE.get(name, (3, 3))
        p = item['position']
        extras.append(('box', p['x'], p['z'], w, d, item['yaw'], '#8899aa'))
    svg(nodes, out, extras, title=f"{track['id']}  {total_length(nodes):.0f} m")


def main(argv):
    track_id = argv[argv.index('--track') + 1]
    track, life = assemble(track_id)
    spec = load(track_id)
    nodes = [dict(n, section=None) for n in track['points']]
    path, free = closed_path(spec)
    real = path.nodes[:-1]
    print(f"{track_id}: nodes {len(real)}  length {total_length(real):.0f} m  predicted lap at AI speed {predicted_lap(real):.1f} s  free {[round(v, 2) for v in free]}")
    for s, a, b, ln in sections_report(real):
        print(f'  {s:14s} nodes {a:3d}-{b:3d}  {ln:6.1f} m')
    if any('y' in p for p in track['points']):
        ys = [p.get('y', 0) for p in track['points']]
        grade = max(abs(track['points'][(i + 1) % len(ys)].get('y', 0) - ys[i]) / max(1e-6, distance(real[i], real[(i + 1) % len(ys)])) for i in range(len(ys)))
        print(f'  elevation {min(ys):.1f}..{max(ys):.1f} m, steepest grade {grade * 100:.1f} %')
    print('  marks', track['marks'])
    for r in track['shortcuts']:
        print('  route', r['id'], r['kind'], 'entry_gate', r['entry_gate'], 'nodes', r['node'], '->', r['exit_node'], 'points', len(r['points']))
    tight = clearance_report(real, 14)
    print('  clearance (road-edge gap, node pairs):', [(round(g, 1), i, j) for g, i, j in tight])
    if track_skips.get(track_id):
        print('  skipped (no clearance):', ', '.join(f'{k} x{v}' for k, v in sorted(track_skips[track_id].items())))
    print(f"  landmarks {len(track['landmarks'])} (skipped, no room: {track_skipped.get(track_id)})  life {len(life)}  respawns {len(track['respawns'])}  chunks {len(track['chunks'])}")
    if '--write' in argv:
        paths = track_paths.for_id(track_id)
        (ROOT / paths.dir).mkdir(parents=True, exist_ok=True)
        (ROOT / paths.track_json).write_text(json.dumps(track, indent=1) + '\n')
        (ROOT / paths.life_json).write_text(json.dumps(life, indent=1) + '\n')
        print('wrote', paths.track_json, 'and', paths.life_json)
    if '--plot' in argv:
        out = Path(argv[argv.index('--plot') + 1])
        out.parent.mkdir(parents=True, exist_ok=True)
        plot(track, real, out)
        print('wrote', out)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
