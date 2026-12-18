"""CATHEDRAL CIRCUIT dressing: the orchestration (landmarks first, then the filler rules), shared helpers, animated life and light pools.

Every placement is node-relative (P.at_node / P.line / P.put through a node frame), so retuning the lap moves the scenery with it. The modules are authored in the live
Blender session (assets/blender/metal/README.md, "Cathedral Circuit kit"); the footprints below are what the Placer reserves for each of them.
"""
import math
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
    'cath-pit-cart': (1.1, .7), 'cath-pit-tyres': (1.7, 1.0), 'cath-pit-display': (1.6, .5),
}
layout_props.SIZE.update(SIZE)
FLAME_ASSET = 'flame-nave'
FLARE_RADIUS, FLARE_GAIN = 34.0, 2.0         # a flame within this many metres of the kart flares up as it passes (life.lua: `cheer`)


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
        for base, pieces in (('mouth_wall', seals), ('mouth_link', mouth_connectors(P.track, seals))):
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
        out.append(entry(f'flame_{k}', FLAME_ASSET, x, round(y, 3), z, round(k * .9, 3), scale=round(s, 3), unlit=True,
                         environment_animation=dict(type='flicker', speed=round(1.0 + (k % 5) * .09, 3), amplitude=.17, squash=.5, music_gain=.5,
                                                    phase=round((k % 7) * .137, 3), cheer=FLARE_RADIUS, cheer_gain=FLARE_GAIN)))
    return out


def light_pools(P, ctx):
    from tracks import cathedral_dress_pit as pit
    return pit.pit_light_pools(P, ctx)
