"""THUNDERFORGE dressing: the orchestration (landmarks first, then the filler rules), shared helpers, animated life and light pools.

Every placement is node-relative (P.at_node / P.line / P.put through a node frame), so retuning the lap moves the scenery with it. The modules (`tf-*`) are authored in the live
Blender session (assets/blender/metal/README.md, "Thunderforge kit"); the footprints below are what the Placer reserves for each of them.
"""
import math
import layout_props
from layout_features import at
from layout_life import entry, crowd_entries, flag_entries

SIZE = {
    'tf-start-gate': (44.6, 7.0), 'tf-barrier-a': (.6, 4.5), 'tf-barrier-b': (.6, 4.5),
    'tf-rock-column-a': (17.7, 19.2), 'tf-rock-column-b': (22.6, 24.7), 'tf-rock-column-c': (14.3, 13.5), 'tf-rock-wall-a': (26, 15.2), 'tf-rock-wall-b': (26, 18.9),
    'tf-rock-wall-c': (26, 13.7), 'tf-pit-wall-a': (6, 1.1), 'tf-pit-wall-b': (6, 3.3), 'tf-pit-wall-c': (6, 1.0), 'tf-pit-wall-nose': (4, 1.2),
    'tf-pit-bay-end': (1.0, 8.1), 'tf-pit-gantry-entry': (13.2, 2.0), 'tf-pit-gantry-exit': (13.2, 2.0),
    'tf-pit-sign-entry': (5.6, 1.0), 'tf-pit-sign-lane': (3.4, .7), 'tf-pit-lamp': (2.8, 1.2), 'tf-pit-post': (.3, .3), 'tf-pit-crew-a': (.9, .9), 'tf-pit-crew-b': (.9, 1.1),
    'tf-chevron-l': (3.3, .7), 'tf-chevron-r': (3.3, .7), 'tf-lamp-post': (1.0, 3.4), 'tf-pylon': (6.0, 6.0), 'tf-beacon': (.8, .8), 'tf-sign-jump': (4.3, .6),
    'tf-forge-portal': (36.8, 8.4), 'tf-forge-rib': (28.4, 2.4), 'tf-forge-wall-a': (1.8, 12.0), 'tf-cut-gate': (12.6, 4.0),
    'tf-forge-machine-a': (8.0, 6.0), 'tf-forge-machine-b': (10.0, 5.0), 'tf-forge-machine-c': (8.0, 5.0), 'tf-crucible': (25.4, 28.6), 'tf-blast-furnace': (45.0, 42.0),
    'tf-stack-a': (10.0, 10.0), 'tf-stack-b': (8.4, 8.4), 'tf-silo-cluster': (24.0, 12.0), 'tf-hall-block': (29.0, 21.0), 'tf-pipe-bridge': (53.0, 8.0), 'tf-crane-gantry': (46.4, 5.8),
    'tf-slag-heap': (20.0, 18.5), 'tf-lava-pool-a': (45.0, 34.0), 'tf-lava-pool-b': (32.0, 45.0), 'tf-lava-fall': (11.4, 12.0),
    'tf-far-forge-a': (30.0, 18.0), 'tf-far-forge-b': (30.0, 18.0), 'tf-far-crane': (60.0, 4.7), 'tf-foundry-deck': (60.0, 36.0),
    'tf-container-stack-a': (13.2, 9.0), 'tf-container-stack-b': (13.4, 6.8), 'tf-tank-farm': (25.0, 11.0), 'tf-floodlight-tower': (6.4, 3.8), 'tf-flare-stack': (5.6, 5.6),
    'tf-warehouse': (29.8, 14.0), 'tf-cooling-tower': (31.0, 31.3), 'tf-pipe-rack': (24.3, 2.4), 'tf-ground-slag-a': (80.0, 80.0), 'tf-ground-slag-b': (81.0, 80.0),
    'tf-ground-wet-a': (80.0, 80.0), 'tf-ground-wet-b': (80.0, 80.0),
    'tf-bridge-truss': (7.6, 12.4), 'tf-bridge-broken-a': (10.9, 12.8), 'tf-bridge-broken-b': (10.9, 12.6), 'tf-bridge-pier': (8.8, 8.8), 'tf-hammer-gantry': (37.0, 4.0),
    'tf-tunnel-portal': (20.0, 5.9), 'tf-tunnel-segment': (9.7, 10.0), 'tf-trestle': (17.0, 6.0),
    **{'tf-pit-bay-sign-%d' % i: (2.9, .4) for i in range(1, 13)}, 'tf-rock-boulder-b': (4.1, 4.2), 'tf-peak-a': (210, 210), 'tf-peak-b': (180, 180), 'tf-peak-c': (240, 240),
    # the integration kit (assets/blender/metal/README.md): bay props, the loading dock, the trestle under an observation terrace and the SECTOR boards
    'tf-pit-cart': (1.1, .6), 'tf-pit-tyres': (1.6, 1.0), 'tf-pit-display': (1.6, .5), 'tf-loading-dock': (24.6, 6.6), 'tf-deck-support': (18.1, 5.0),
    **{'tf-sector-sign-%d' % i: (3.0, .7) for i in range(1, 9)},
    'tf-axis-hammer': (6.1, 3.0), 'tf-axis-shield': (5.4, 3.0), 'tf-forge-crest': (37.4, .9),          # the light axes (Sprint 6 T04-T02)
    'tf-stand-a': (20.8, 10.8), 'tf-stand-b': (20.8, 10.5), 'tf-gallery': (21.3, 6.9),                       # the grandstands and the panorama gallery (Sprint 6 T04-T04)
    'tf-anvil': (12.6, 7.3), 'tf-anvil-wall': (9.2, 1.4), 'tf-lane-joint': (1.8, 3.0),                                                  # the Anvil Passage (Sprint 6 T04-T05)
    'tf-stormwalk-truss': (9.8, 12.8), 'tf-stormwalk-landing': (9.8, 12.6), 'tf-wind-field': (4.4, 7.8), 'tf-thunder-landing': (11.0, 19.0),                                       # the Stormwalk Connector (Sprint 6 T04-T06)
    'tf-anvil-hop': (12.5, 2.5), 'tf-hop-landing': (8.0, 24.0), 'tf-hop-landing-safe': (9.8, 24.0),                                      # the Anvil Hop (Sprint 6 T04-T08)
    'tf-pit-deck': (10.0, 4.3), 'tf-pit-plateau': (9.0, 8.5), **{'tf-pit-blade-%d' % i: (2.2, .2) for i in range(1, 13)},             # the steel plateau of the service lane (Sprint 6 T04-T13)
    'tf-forge-stage': (44.0, 15.8), 'tf-storm-coil': (7.9, 8.2), 'tf-shield-arch': (14.0, 8.1),         # the Forge Stage (Sprint 6 T04-T03)
}
layout_props.SIZE.update(SIZE)
FLAME_ASSET = 'flame-big'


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


def dress(P, ctx):
    from tracks import machine_reign_dress_start as start
    from tracks import machine_reign_dress_mountain as mountain
    P.flames = []
    P.smoke = []
    P.sparks = []
    P.deco = []
    P.hardware = []
    start.start(P, ctx)
    from tracks import machine_reign_hazards as traps
    P.hardware += traps.dress_hazards(P, ctx, P.track['timed_hazards'])        # first: the hazards keep their ground, the filler rules work around them
    from tracks import machine_reign_dress_forge as forge
    from tracks import machine_reign_dress_cuts as cuts
    from tracks import machine_reign_dress_road as road
    from tracks import machine_reign_dress_far as far
    forge.forge(P, ctx)                                        # the landmarks first, so every filler rule keeps clear of them
    cuts.bridge(P, ctx)
    cuts.hammer(P, ctx)
    cuts.tunnel(P, ctx)
    from tracks import machine_reign_dress_pit as pit
    pit.dress_pit(P, ctx)
    cuts.seal_mouths(P, ctx)                                   # the barrier closes around the mouths and merges (the pockets beside them led off the plateau)
    from tracks import machine_reign_dress_yard as yard
    yard.observation_decks(P, ctx)                             # the crowds on their trestles take their ground before the mountain and the works
    from tracks import machine_reign_dress_axis as axis
    axis.crest(P)
    axis.axes(P, ctx)                                          # the hammer and shield masts between the terraces: before the lamps and the yards
    road.pylons(P, ctx)
    mountain.mountain(P, ctx)
    road.road(P, ctx)
    yard.sector_signs(P, ctx)                                  # after the bend boards: they have the first claim on the barrier line, the SECTOR boards take what is left
    far.gorge(P, ctx)
    mountain.spires(P, ctx)
    mountain.peaks(P, ctx)
    far.far_ring(P, ctx)
    from tracks import machine_reign_dress_yard as yard
    yard.dress_yard(P, ctx)                                    # the works: last, so it only takes the room the landmarks and the mountain left
    from tracks import machine_reign_dress_life as background
    background.machines(P, ctx)                                # the cargo train and the ingot carts: far from the road, on whatever room is left
    from tracks import machine_reign_dress_stage as hero
    hero.stage(P, ctx)                                         # the Forge Stage in the valley ahead of the Forge Drop: last, so the seeded filler rules stay where they are
    from tracks import machine_reign_dress_stands as audience
    audience.stands(P, ctx)                                    # the main grandstand, the panorama gallery and the fans at the stage: after everything, for the same reason
    forge.channel(P, ctx)                                      # the anvil and the channel walls of the Anvil Passage: last as well
    pit.service_deck(P, ctx)                                   # the steel floor, the number shields and the end platforms of the service lane: last as well
    return P


def life(P, ctx):
    from tracks import machine_reign_dress_far as far
    from tracks import machine_reign_dress_stands as audience
    out = list(P.hardware) + crowd_entries(P) + audience.people(P) + flag_entries(P, amplitude=.26, speed=.5)
    far.bolts(P, ctx, out)
    for k, (x, y, z, s) in enumerate(P.flames):
        out.append(entry(f'flame_{k}', FLAME_ASSET, x, round(y, 3), z, round(k * .9, 3), scale=round(s, 3), unlit=True,
                         environment_animation=dict(type='flicker', speed=round(1.0 + (k % 5) * .09, 3), amplitude=.17, squash=.5, music_gain=.5,
                                                    phase=round((k % 7) * .137, 3))))
    for k, (x, y, z, s) in enumerate(P.smoke):                      # a scrolling plume (the fx rule adds the particles)
        out.append(entry(f'smoke_{k}', 'smoke-plume', x, round(y, 3), z, round(k * .8, 3), scale=round(s, 3),
                         environment_animation=dict(type='scroll', axis='y', speed=.08, distance=5, phase=round(.5 + k * .37, 2), min=.6)))
    for k, (x, y, z) in enumerate(P.sparks):
        out.append(entry(f'sparks_{k}', 'ambient-sparks', x, round(y, 3), z, 0.0))
    for k, (asset, x, y, z, yaw, anim) in enumerate(P.deco):
        anim, extra = dict(anim), {}
        for key, name in (('rank', 'deco_rank'), ('scale', 'scale')):      # the quality-tier rank and the size of an animated prop ride in its animation dict
            if key in anim:
                extra[name] = anim.pop(key)
        out.append(entry(f'deco_{k}', asset, x, round(y, 3), z, yaw, environment_animation=anim, **extra))
    return out


def light_pools(P, ctx):
    from tracks import machine_reign_dress_pit as pit
    from tracks import machine_reign_dress_axis as axis
    return pit.pit_light_pools(P, ctx) + axis.story_pools(P, ctx) + axis.puddle_pools(P, ctx)
