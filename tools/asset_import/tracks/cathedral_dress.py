"""CATHEDRAL CIRCUIT dressing: the orchestration (landmarks first, then the filler rules), shared helpers, animated life and light pools.

Every placement is node-relative (P.at_node / P.line / P.put through a node frame), so retuning the lap moves the scenery with it. The modules are authored in the live
Blender session (assets/blender/metal/README.md, "Cathedral Circuit kit"); the footprints below are what the Placer reserves for each of them.
"""
import json
import math
from pathlib import Path
import layout_props
from layout_features import at
from layout_life import entry, flag_entries

SIZE = {
    'cath-nave-bay-a': (14, 3.6), 'cath-nave-bay-b': (14, 3.6), 'cath-nave-bay-c': (14, 3.6), 'cath-nave-arch': (34, 5), 'cath-torch': (1.2, 1.2), 'cath-brazier': (2.7, 2.7),
    'cath-barrier-a': (.6, 4.5), 'cath-barrier-b': (.6, 4.5), 'cath-start-gantry': (35, 4), 'cath-banner-a': (3, .4), 'cath-stand-a': (20.2, 12.6), 'cath-stand-b': (20.2, 12.6),
    'cath-rose-wall': (73, 13), 'cath-statue': (40, 40), 'cath-apse-bay-a': (23, 6.5), 'cath-apse-bay-b': (23, 6.5), 'cath-apse-bay-c': (23, 6.5),
    'cath-cloister-bay-a': (8, 2.6), 'cath-cloister-bay-b': (8, 2.6), 'cath-well': (6, 6), 'cath-cloister-gate': (11, 3), 'cath-tree-a': (4.4, 4.4), 'cath-tree-b': (4.4, 4.4), 'cath-bush': (3.4, 3),
    'cath-viaduct-05': (12, 25), 'cath-viaduct-08': (12, 25), 'cath-viaduct-11': (12, 25), 'cath-viaduct-14': (12, 25), 'cath-viaduct-17': (12, 25),
    'cath-ruin-wall-a': (14, 3), 'cath-ruin-wall-b': (14, 3), 'cath-ruin-wall-c': (14, 3), 'cath-arch-gate-a': (36, 5), 'cath-arch-gate-b': (36, 5),
    'cath-water-a': (30, 30), 'cath-water-b': (70, 18), 'cath-bell-tower': (28, 28),
    'cath-pit-wall-a': (6, 1.1), 'cath-pit-wall-b': (6, 1.1), 'cath-pit-wall-c': (6, 1.1), 'cath-pit-wall-nose': (4, 1.2),     'cath-pit-bay-end': (.8, 8.2), 'cath-pit-gantry-entry': (13, 2), 'cath-pit-gantry-exit': (13, 2), 'cath-pit-sign-entry': (6, 1.2),
    'cath-pit-sign-lane': (3.6, .6), 'cath-pit-lamp': (3, 1.6), 'cath-pit-post': (.5, .5), 'cath-pit-crew-a': (1, 1), 'cath-pit-crew-b': (1, 1),
    'cath-far-tower-a': (11, 11), 'cath-far-tower-b': (9, 9), 'cath-far-nave-a': (70, 6), 'cath-far-nave-b': (70, 6), 'cath-far-spire': (12, 12), 'cath-chevron-l': (2.6, .9),
    'cath-chevron-r': (2.6, .9),
    'cath-ground-plate-a': (28, 28), 'cath-ground-plate-b': (28, 28),
    'cath-ruin-pier-a': (4.2, 4.2), 'cath-ruin-pier-b': (4.2, 4.2), 'cath-ruin-pier-c': (4.2, 4.2),
    'cath-balcony-a': (18.4, 7.1), 'cath-balcony-b': (18.4, 7.1),
    'cath-organ-shutter-frame': (7.4, 1.1), 'cath-organ-shutter': (5.0, .6),
    'cath-crypt-rib': (6.8, 2.5), 'cath-choir-arch': (7.9, 1.4), 'cath-vault-leap': (8.2, 0.5), 'cath-gallery-step': (8.2, 0.5), 'cath-landing-perfect': (6.8, 22.0), 'cath-landing-clean': (7.6, 22.0), 'cath-choir-stage': (23.2, 11.9), 'cath-speaker-niche': (3.7, 2.1),
    'cath-stand-arcade-a': (13.1, 4.1), 'cath-stand-arcade-b': (13.1, 4.1), 'cath-stand-arcade-c': (13.1, 4.1),
    'cath-pit-cart': (1.1, .7), 'cath-pit-tyres': (1.7, 1.0), 'cath-pit-display': (1.6, .5),
}
layout_props.SIZE.update(SIZE)
FLAME_ASSET = 'flame-nave'


def walk(ctx, node, meters):
    """(node, along) of the point `meters` along the lap from `node`: feed it to P.at_node(..., node, lateral, along=along)."""
    nodes, n = ctx.nodes, len(ctx.nodes)
    i = node
    while True:
        a, b = nodes[(i - 1) % n], nodes[i % n]
        d = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if meters <= d:
            return i, meters
        meters -= d
        i = i % n + 1


def stations(ctx, lo, hi, meters, first=None):
    """(node, along) every `meters` of road between node `lo` and node `hi` (the node step differs between the sections, so spacing is always in metres)."""
    nodes = ctx.nodes
    total = sum(math.hypot(nodes[i]['x'] - nodes[i - 1]['x'], nodes[i]['z'] - nodes[i - 1]['z']) for i in range(lo, hi))
    s = meters / 2 if first is None else first
    while s < total:
        yield walk(ctx, lo, s)
        s += meters


def place(P, ctx, base, asset, node, meters, lateral, **kw):
    """P.at_node at `meters` after `node` (the arcs and straights of a section are placed by distance, not by node count)."""
    i, along = walk(ctx, node, meters)
    return P.at_node(base, asset, i, lateral, along=along, **kw)


def flame(P, item, lift, scale=1.0):
    """Register an animated flame (a life entry) above a placed prop."""
    if item is not None:
        p = item['position']
        P.flames.append((p['x'], p['y'] + lift, p['z'], scale))


GUIDE_RUN, GUIDE_PIECES = 12.0, 3         # metres of road before a corridor mouth over which the barrier comes in to the corridor wall, and the barrier pieces it takes


def mouth_guides(track):
    """[(x, z, yaw, length)]: the barrier in front of every corridor mouth (Sprint 6 C03-T15). The corridor crosses the shoulder on the outside of a bend, so a kart that ran wide met the end of its near
    wall, or slipped into the dead end between that wall and the barrier and stood there until it was reset (the two resets at node 124 in the engine races). The barrier now leaves its line GUIDE_RUN
    metres before the wall that is reached first and comes in to the end of that wall (about 17 degrees against the road): a wide kart slides along it back to the road or into the corridor."""
    from track_geometry import route_walls
    nodes, n, out = track['points'], len(track['points']), []

    def spot(s):
        """(x, z, side unit, half width + shoulder) `s` nodes along the lap (fractional, 1-based), the side vector blended between the nodes."""
        i, f = int(s) - 1, s - int(s)
        def frame(k):
            a, p, b = nodes[(k - 1) % n], nodes[k % n], nodes[(k + 1) % n]
            yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
            return p['x'], p['z'], math.cos(yaw), -math.sin(yaw), p.get('width', track['width']) / 2 + p.get('shoulder', track['shoulder'])
        return [a + (b - a) * f for a, b in zip(frame(i), frame(i + 1))]

    def project(x, z):
        """(fractional node, lateral right +) of a point beside the road."""
        best = None
        for i, (a, b) in enumerate(zip(nodes, nodes[1:]), 1):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
            d = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
            if best is None or d < best[0]:
                best = (d, i + u, math.copysign(d, (x - a['x']) * dz - (z - a['z']) * dx))
        return best[1:]

    for route in track.get('shortcuts', []):
        if route.get('kind') != 'corridor':
            continue
        ends = []
        for x, _y, z, _w, _h, length, yaw, _pitch in route_walls(dict(track, shortcuts=[route])):
            ends += [(x + math.sin(yaw) * s * (length / 2 - .15), z + math.cos(yaw) * s * (length / 2 - .15)) for s in (-1, 1)]
        for gap in route.get('openings', []):
            near = []
            for x, z in ends:
                s, lateral = project(x, z)
                half = spot(s)[4] - track['shoulder']
                if gap['from'] - 1 <= s <= gap['to'] + 2 and gap['side'] * lateral < half + 2.0:          # a wall end at the edge of the road
                    near.append((s, lateral, x, z))
            s1, inner, x1, z1 = min(near)                           # the wall a kart on the road reaches first
            s0, left = s1, GUIDE_RUN
            while left > 0:
                a, b = spot(s0), spot(s0 - .1)
                left -= math.hypot(b[0] - a[0], b[1] - a[1]); s0 -= .1
            line = []
            for k in range(GUIDE_PIECES):
                f = k / GUIDE_PIECES
                x, z, ux, uz, edge = spot(s0 + (s1 - s0) * f)
                lateral = gap['side'] * edge * (1 - f) + inner * f
                line.append((x + ux * lateral, z + uz * lateral))
            line.append((x1, z1))
            out += [((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, math.atan2(b[0] - a[0], b[1] - a[1]), math.hypot(b[0] - a[0], b[1] - a[1]) + .3) for a, b in zip(line, line[1:])]
    return out


def seal_mouths(P, ctx):
    """Close the pocket beside every shortcut mouth, every merge and the pit lane's mouth and tail. An opening removes whole barrier segments (about 5 m), so between the end of the main barrier and the
    side wall of a corridor, the narrow deck of a bridge route or the pit wall a free pocket of 2-4 m remained, and a kart that slid along the barrier into it left the road (the end trials of the
    Thunderforge integration pass found 5 of 18 on this track, the probe of 2026-10-15 still 3: the Cloister Cut's mouths at nodes 124 and 142 and the pit lane's tail at 357). The seals are barrier
    landmarks with a collision box, exactly where the removed barrier lies outside the corridor, the deck or the lane (`track_mouths`), in the barrier style of that stretch (`barrier_zones`)."""
    from track_mouths import mouth_walls, mouth_connectors
    from tracks.cathedral_of_ash import BARRIER_STYLES
    zones = P.track.get('barrier_zones', [])
    nodes = ctx.nodes
    P.pit = True                              # the seals at the pit lane's mouth and tail stand right beside its reserved footprint on purpose
    try:
        seals = mouth_walls(P.track, True, ('corridor', 'bridge'))
        guides = [(x, .65, z, .5, 1.5, length, yaw, 0) for x, z, yaw, length in mouth_guides(P.track)]
        for base, pieces in (('mouth_wall', seals), ('mouth_link', mouth_connectors(P.track, seals)), ('mouth_guide', guides)):
            for x, _y, z, _w, _h, length, yaw, _pitch in pieces:
                node = min(range(len(nodes)), key=lambda i: (nodes[i]['x'] - x) ** 2 + (nodes[i]['z'] - z) ** 2)
                style = None
                for zone in zones:                                           # later entries win, as in the builder
                    if zone['nodes'][0] <= node + 1 <= zone['nodes'][1]:
                        style = zone['style']
                P.put(base, BARRIER_STYLES.get(style, 'cath-barrier-a'), x, z, yaw, nodes[node].get('y', 0.0), scale=[1.0, 1.0, round(length / 4.5, 3)], spans=True,
                      boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(length + .3, 3)])])
    finally:
        P.pit = False


def dress(P, ctx):
    from tracks import cathedral_dress_nave as nave
    from tracks import cathedral_dress_start as start
    from tracks import cathedral_dress_apse as apse
    from tracks import cathedral_dress_cloister as cloister
    from tracks import cathedral_dress_ruins as ruins
    from tracks import cathedral_dress_crowd as crowd
    from tracks import cathedral_dress_fields as fields
    from tracks import cathedral_hazards as traps
    from tracks import cathedral_dress_life as life_dress
    import people
    P.flames = []
    P.hardware = []
    P.hardware += traps.dress_hazards(P, ctx, P.track['timed_hazards'])        # first: the traps keep their ground, the filler rules work around them
    traps.dress_debris(P, ctx)
    start.start(P, ctx)
    nave.organ(P, ctx)                                                         # the organ at the last corner, before the filler rules
    nave.nave(P, ctx)
    nave.arcade_crowd(P, ctx)                                                  # the pilgrim terraces behind the nave arcades (C03-T04)
    apse.apse(P, ctx)
    cloister.cloister(P, ctx)
    ruins.ruins(P, ctx)
    crowd.crowds(P, ctx)
    crowd.flags(P, ctx)
    crowd.plateau(P, ctx)
    people.corner_posts(P, ctx, count=3)
    fields.fields(P, ctx)
    from tracks import cathedral_dress_pit as pit
    from tracks import cathedral_dress_far as far
    pit.dress_pit(P, ctx)
    seal_mouths(P, ctx)                                                        # the barrier closes around the mouths and merges of the Cloister Cut and the Broken Gallery and the pit lane's mouth and tail
    far.chevrons(P, ctx)
    far.far_ring(P, ctx)
    from tracks import cathedral_dress_ground as ground
    ground.plates(P, ctx)
    P.hardware += (life_dress.jump_gates(P, ctx) + life_dress.lanterns(P, ctx, P.track['timed_hazards']) + life_dress.bats(P) + life_dress.smoke(P, ctx)
                   + life_dress.stand_crowds(P) + life_dress.pit_crew(P) + life_dress.water(P))      # last: the water and the crew leave the baked landmarks
    return P


def life(P, ctx):
    from tracks.cathedral_dress_life import crowd_entries as varied_crowd
    out = list(P.hardware) + varied_crowd(P) + flag_entries(P)
    for k, (x, y, z, s) in enumerate(P.flames):
        # C03-T02: candle light, not fire. The model is the low candle-gold lens of candle_swap.py; it breathes slowly (a 10 % swell, no flicker, no squash, no flare when a kart passes).
        out.append(entry(f'flame_{k}', FLAME_ASSET, x, round(y, 3), z, round(k * .9, 3), scale=round(s, 3), unlit=True,
                         environment_animation=dict(type='pulse', speed=round(.28 + (k % 5) * .03, 3), min=.9, max=1.0, phase=round((k % 7) * .137, 3))))
    return out


AMETHYST, GOLD, SILVER = [.62, .46, 1.0], [1.0, .74, .30], [.78, .84, .96]


def story_pools(P, ctx):
    """Sprint 6 C03-T02, the light dramaturgy: two static pools per area in the palette Amethyst / Candle Gold / Cold Silver (the pools of the start line, the pit bays and the apse are warm orange or pit-blue, violet and silver were missing).
    Entrance: amethyst high in the nave between the portal and the rose wall. Mid-race setpiece (Ruin Gap): candle gold over the landing platform, amethyst outside the left edge of the gap. Finish: gold over the first organ bank, amethyst over the second,
    cold silver as the guide light of the pit entry. All of them stand high above the road or outside the barrier line, so no marking, ramp edge, landing chevron or pit sign is lit over; no blink, no strobe, the same restrained music shading as the older pools
    (energy .12-.2, pulse .05). Priorities stay under the start gantry (3.0) and the pit work lights (2.4-2.7)."""
    from layout_features import at
    m, nodes = ctx.marks, ctx.nodes
    out = []

    def pool(x, y, z, color, radius, intensity, priority, energy=.15, pulse=.05):
        out.append(dict(position=[round(x, 2), round(y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity, priority=priority, music=dict(energy=energy, pulse=pulse)))

    def on_road(node, meters, lateral, y):
        i, along = walk(ctx, node, meters) if meters >= 0 else (node, meters)
        x, z, _ = at(nodes, i, along, lateral)
        return x, (P.node_y(i, max(along, 0.0)) if P.elev else 0.0) + y, z
    x, y, z = on_road(m['nave_portal'], 40.0, 0.0, 11.0)
    pool(x, y, z, AMETHYST, 24, 1.6, 2.2, .18, .08)                                                # Entrance: the nave between the portal and the rose wall
    gap = m['gap_ramp']
    x, y, z = on_road(gap, 47.0, 0.0, 6.0)
    pool(x, y, z, GOLD, 20, 2.7, 2.3, .2, .1)                                                      # Setpiece: the landing platform (landing zones start 22 m after the ramp)
    x, y, z = on_road(gap, -6.0, -(P.edge(gap) + 4.0), 9.0)
    pool(x, y, z, AMETHYST, 20, 2.2, 2.1)                                                          # Setpiece: outside the left edge of the Ruin Gap
    from tracks import cathedral_dress_apse as apse                                                # Setpiece / apse: the choir stage inside the bend, violet light in front of it and candle gold over its traverse
    cx, cz, _ = apse.centre(ctx)
    sx, sz = cx, cz - 6.0 + apse.STAGE_R
    pool(sx, 15.0, sz + 12.0, AMETHYST, 22, 1.0, 1.5, .18, .08)
    pool(sx, 13.0, sz + 1.0, GOLD, 13, .9, 1.5, .2, .1)
    banks = [item for item in P.items if item['id'].startswith('organ_frame')]
    for item, color in zip(banks, (GOLD, AMETHYST)):
        p = item['position']
        pool(p['x'], 5.0, p['z'], color, 20, 2.6, 2.2)                                             # Finish: the organ banks (tuned for the two that fit beside the pit lane)
    pit = P.track.get('pitlane')
    if pit:
        lane = pit['points'][3]                                                                    # about 12 m into the lane, past the fork
        pool(lane['x'], 6.5, lane['z'], SILVER, 14, 2.0, 2.3, .1, .05)                                             # Finish: cold silver guide light at the mouth of the pit lane
    return out


ROOT = Path(__file__).resolve().parents[3]
GLINT_REACH = math.sqrt(2.6)              # how far a pool still reflects on the wet road, in radii (lowpoly.fp pool_spec: 1 - d2 / (2.6 r2))
PUDDLE_LIGHT = .5                         # m over the road: a mirror image lies between the eye and the light, so a light 3.2 m up glinted 8 m IN FRONT of the water (glint_place.py)
PUDDLE_SILVER = [.78, .84, .96]           # Cold Silver of the palette: the moon on wet stone, never a warning colour


def puddle_light_pools(P, ctx):
    """Sprint 6 C03-T14: a Cold Silver light pool over the puddles of the rain data (`weather.json` puddles.cathedral_of_ash). The road shader adds the reflection of a pool to standing water
    three times as strongly as to wet flagstone (lowpoly.fp `pool_spec`, factor .9 + 1.8 * puddle), so a puddle that is a dark patch on dark stone gets a glint a driver can read before the corner.
    `puddle` names the puddle a pool belongs to: lighting.lua gives the pool the light its puddle is filled (a dry road or an empty puddle: none, and no slot taken from a torch).
    A puddle that already lies in the coloured light of the apse windows (vfx.json `accents`, nodes 69-79) glows in it and gets no second pool."""
    content = ROOT / 'game/content/foundation'
    glass = json.loads((content / 'vfx.json').read_text())['tracks']['cathedral_of_ash']['atmosphere']['accents']
    windows = [(at(ctx.nodes, w['node'], 0.0, w['lateral'])[:2], w.get('radius', glass['radius'])) for w in glass['pools']]
    out = []
    for pu in json.loads((content / 'weather.json').read_text())['puddles']['cathedral_of_ash']:
        x, z, _ = at(ctx.nodes, pu['node'], 0.0, pu['lateral'])                                    # puddle nodes count from 1, like layout_features.at and puddles.build
        if any(math.hypot(x - wx, z - wz) < radius * GLINT_REACH for (wx, wz), radius in windows):
            continue
        y = (P.node_y(pu['node'], 0.0) if P.elev else 0.0) + PUDDLE_LIGHT
        out.append(dict(position=[round(x, 2), round(y, 2), round(z, 2)], color=PUDDLE_SILVER, radius=9.0, intensity=.40, priority=1.4,
                        music=dict(energy=0.0, pulse=0.0), puddle=pu['node']))
    return out


def light_pools(P, ctx):
    from tracks import cathedral_dress_pit as pit
    return pit.pit_light_pools(P, ctx) + story_pools(P, ctx) + puddle_light_pools(P, ctx)
