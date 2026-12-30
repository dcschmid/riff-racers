"""FROSTFIRE RUN dressing: the orchestration (landmarks first, then the filler rules), shared helpers, animated life and light pools.

Every placement is node-relative (P.at_node / P.line / P.put through a node frame), so retuning the lap moves the scenery with it. The modules (`ff-*`) are authored in the live
Blender session (assets/blender/metal/README.md, "Frostfire kit"); the footprints below are what the Placer reserves for each of them.

Lateral offsets: positive is the INSIDE of the ring (the driver's left: the lap runs counter-clockwise seen from above, the game mirrors the plan), negative the outside, where the
pit lane stands. `heat` runs from 0 (frost: the start, the Fang, the Split) through the Dragon's Maw to 1 (fire: the Inferno Rift) and back to 0 over the Collapse and the Descent.
"""
import math
import layout_props
from layout_features import at
from layout_life import entry, crowd_entries, flag_entries

SIZE = {
    'ff-banner-a': (3.2, 0.3), 'ff-banner-b': (3.2, 0.3), 'ff-banner-c': (3.2, 0.3), 'ff-barrier-a': (0.6, 4.5), 'ff-barrier-b': (0.6, 4.5),
    'ff-basalt-pillar-a': (19.6, 19.3), 'ff-basalt-pillar-b': (23.0, 26.9), 'ff-basalt-wall-a': (32.3, 15.6), 'ff-basalt-wall-b': (31.6, 16.7),
    'ff-basalt-wall-c': (32.1, 16.3), 'ff-beacon': (0.6, 0.6), 'ff-bone-arch': (12.8, 2.4), 'ff-boulder-a': (5.5, 4.1), 'ff-boulder-b': (4.3, 4.0),
    'ff-boulder-c': (5.2, 4.6), 'ff-brazier-big': (7.6, 7.6), 'ff-brazier': (1.6, 1.6), 'ff-bridge-broken-a': (7.2, 15.5), 'ff-bridge-broken-b': (7.2,
    11.4), 'ff-bridge-iron': (10, 40), 'ff-bridge-norse': (7.0, 30.4), 'ff-chevron-l': (3.4, 0.3), 'ff-chevron-r': (3.4, 0.3), 'ff-crystal-a': (7.4, 5.8),
    'ff-crystal-b': (6.7, 10.2), 'ff-crystal-c': (11.1, 12.7), 'ff-dragon-maw': (129.7, 97.1), 'ff-far-fortress-a': (82.4, 14.4), 'ff-far-tower-a': (13.0,
    13.0), 'ff-far-tower-b': (10.4, 10.4), 'ff-glacier-gate': (24.6, 64.0), 'ff-ground-basalt-a': (83.8, 80), 'ff-ground-basalt-b': (87.8, 80),
    'ff-ground-ice-a': (70, 70), 'ff-ground-ice-b': (70, 78.6), 'ff-ground-snow-a': (80, 80), 'ff-ground-snow-b': (80, 80), 'ff-ground-snow-c': (80, 80),
    'ff-high-portal': (19.9, 2.0), 'ff-high-post': (0.5, 0.6), 'ff-ice-slab-a': (26.4, 15.2), 'ff-ice-slab-b': (23.4, 15.1), 'ff-ice-slab-c': (26.7,
    18.4), 'ff-icefall-a': (19.2, 19.1), 'ff-icefall-b': (14.5, 18.5), 'ff-icefall-grand': (90.6, 52.8), 'ff-iceglow-wall-a': (35.0, 12.4),
    'ff-iceglow-wall-b': (33.7, 11.7), 'ff-landing-light': (1.3, 1.3), 'ff-lava-pool-a': (53.5, 41.6), 'ff-lava-pool-b': (39.4, 51.7), 'ff-lava-pool-c':
    (34.4, 34.9), 'ff-lavafall-a': (16.6, 12.9), 'ff-lavafall-b': (13.4, 12.9), 'ff-leap-gate': (21.8, 3.8), 'ff-leap-torch': (2.4, 2.4), 'ff-longship':
    (8.4, 26.0), 'ff-mesa-a': (162.3, 86.7), 'ff-mesa-b': (96.9, 62.6), 'ff-peak-a': (132.6, 109.6), 'ff-peak-b': (162.6, 113.6), 'ff-peak-c': (181.1,
    132.8), 'ff-pennant-line': (40.6, 0.6), 'ff-pine-a': (5.1, 5.1), 'ff-pine-b': (6.0, 6.0),     'ff-pit-bay-end': (1.1, 8.6), 'ff-pit-bay-sign-1': (2.9, 0.4), 'ff-pit-bay-sign-10': (2.9, 0.4), 'ff-pit-bay-sign-11':
    (2.9, 0.4), 'ff-pit-bay-sign-12': (2.9, 0.4), 'ff-pit-bay-sign-2': (2.9, 0.4), 'ff-pit-bay-sign-3': (2.9, 0.4), 'ff-pit-bay-sign-4': (2.9, 0.4),
    'ff-pit-bay-sign-5': (2.9, 0.4), 'ff-pit-bay-sign-6': (2.9, 0.4), 'ff-pit-bay-sign-7': (2.9, 0.4), 'ff-pit-bay-sign-8': (2.9, 0.4),
    'ff-pit-bay-sign-9': (2.9, 0.4), 'ff-pit-crew-a': (1.4, 0.7), 'ff-pit-crew-b': (1.1, 0.5), 'ff-pit-gantry-entry': (13.6, 2.3), 'ff-pit-gantry-exit':
    (13.6, 2.3), 'ff-pit-lamp': (3.1, 1.2), 'ff-pit-post': (0.3, 0.3), 'ff-pit-sign-entry': (5.8, 0.5), 'ff-pit-sign-lane': (3.2, 0.3), 'ff-pit-wall-a':
    (6.1, 1.2), 'ff-pit-wall-b': (6.2, 1.2), 'ff-pit-wall-c': (6, 1.1), 'ff-pit-wall-nose': (4, 1.2), 'ff-platform-a': (12.2, 6.6), 'ff-platform-b':
    (12.2, 6.6), 'ff-rock-pillar-a': (16.0, 13.1), 'ff-rock-pillar-b': (17.7, 15.4), 'ff-rock-pillar-c': (20.3, 15.9), 'ff-rock-wall-a': (34.7, 12.2),
    'ff-rock-wall-b': (33.8, 12.7), 'ff-rock-wall-c': (34.5, 11.7), 'ff-rune-monolith-a': (4.8, 2.8), 'ff-rune-monolith-b': (4.8, 2.8), 'ff-rune-post-a':
    (0.9, 0.9), 'ff-rune-post-b': (0.9, 0.9), 'ff-sign-glacier': (8.5, 0.7), 'ff-sign-ice': (4.0, 0.5), 'ff-sign-high': (8.3, 0.7), 'ff-sign-leap': (8.6, 0.7), 'ff-sign-low': (8.3,
    0.7), 'ff-snow-bank-a': (13.7, 4.2), 'ff-snow-bank-b': (14.5, 4.8), 'ff-spire-a': (9.5, 8.3), 'ff-spire-b': (10.1, 9.1), 'ff-stand-a': (22, 8.8),
    'ff-stand-b': (22, 8.8), 'ff-start-gate': (65.1, 11.2), 'ff-steam-vent-a': (7.3, 6.5), 'ff-steam-vent-b': (7.3, 6.6), 'ff-torch-post': (0.8, 3.6),
    'ff-totem-a': (2.2, 2.2), 'ff-totem-b': (2.2, 2.2), 'ff-trestle': (11.7, 2), 'ff-valhalla-hall': (114.0, 56.2), 'ff-volcano-a': (208.1, 149.1),
    'ff-volcano-b': (160.2, 163.8), 'ff-vspire-a': (8.3, 8.6), 'ff-vspire-b': (9.3, 8.1)
}
layout_props.SIZE.update(SIZE)
layout_props.SIZE.update({'ff-leap-takeoff': (14.9, 15.3), 'ff-leap-landing': (17.6, 15.1), 'ff-leap-rail': (.9, 4.0), 'ff-leap-rail-frost': (.9, 4.0), 'ff-valhalla-arch': (42.6, 7.4),
                          'ff-horn-frost': (11.5, 7.8), 'ff-horn-fire': (11.1, 7.8), 'ff-ember-wave': (21.9, 2.3), 'ff-dragon-stage': (56.2, 16.8),
                          'ff-hall-a': (21, 11.3), 'ff-hall-b': (21, 11.3), 'ff-hall-end': (1.1, 10.3), 'ff-ice-crown': (5.4, 5.4), 'ff-lookout': (13.9, 5.0)})      # the destroyed bridge of the Frostfire Leap (kit module, assets/blender/metal/README.md)
layout_props.SIZE.update({'ff-pit-floor': (10, 4.3), 'ff-pit-canopy': (10, 2.7), 'ff-pit-stake': (.4, .4), 'ff-pit-edge-bed': (5, 1.2), 'ff-pit-warmer': (2.2, .9), 'ff-pit-boiler': (1.2, 1.2), 'ff-pit-sledge': (1.7, .8),
                          **{f'ff-pit-hex-{k}': (1.7, .2) for k in range(1, 13)}})      # the thermal service of the pit lane (Sprint 6 F05-T13)
FLAME_ASSET = 'flame-big'

# (node mark or None, heat): the climate along the lap, interpolated by node number
HEAT_MARKS = (('start_end', 0.0), ('fang_end', .04), ('split_exit', .12), ('maw_entry', .30), ('maw_exit', .92), ('leap_entry', 1.0), ('leap_exit', 1.0),
              ('shelf_start', .78), ('glacier_entry', .58), ('glacier_exit', .50), ('summit', .22), ('descent_end', .06), ('last_corner', .0))


def heat(ctx, node):
    """0 = frost ... 1 = fire at a node of the lap."""
    pts = [(1, 0.0)] + [(ctx.marks[k], v) for k, v in HEAT_MARKS]
    n = len(ctx.nodes)
    for (a, ha), (b, hb) in zip(pts, pts[1:]):
        if a <= node <= b:
            return ha + (hb - ha) * (node - a) / max(1, b - a)
    return 0.0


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


def big(P, base, asset, x, z, yaw, y, scale, radius, spans=True):
    """A landmark that stands where nothing else may: it claims `radius` m of ground for the filler rules that run after it."""
    item = P.put(base, asset, x, z, yaw, y, scale, spans=spans)
    if item is not None:
        P.occupied.append((x, z, radius))
    return item


def dress(P, ctx):
    from tracks import frostfire_run_dress_start as start
    from tracks import frostfire_run_dress_pit as pit
    from tracks import frostfire_run_dress_set as sets
    from tracks import frostfire_run_dress_cuts as cuts
    from tracks import frostfire_run_dress_vents as vent_kit
    from tracks import frostfire_run_dress_road as road
    from tracks import frostfire_run_dress_world as world
    from tracks import frostfire_run_dress_crowd as crowd
    P.flames = []
    P.smoke = []
    P.sparks = []
    P.deco = []
    P.hardware = []
    start.start(P, ctx)                                          # the landmarks first, so every filler rule keeps clear of them
    from tracks import frostfire_run_hazards as traps
    P.hardware += traps.dress_hazards(P, ctx, P.track['timed_hazards'])      # the hazards keep their ground, the filler rules work around them
    sets.maw(P, ctx)
    sets.valhalla(P, ctx)
    sets.valhalla_arches(P, ctx)
    sets.glaze(P, ctx)
    sets.icefalls(P, ctx)
    cuts.high_road(P, ctx)
    cuts.hellfire(P, ctx)
    cuts.glacier(P, ctx)
    pit.dress_pit(P, ctx)
    cuts.glacier_funnel(P, ctx)                                # the guide wall in front of the Glacier Cut, before the seals fill the pocket behind it
    cuts.seal_mouths(P, ctx)                                   # the barrier closes around the mouths and merges (the pockets beside them led off the road)
    cuts.vent_funnel(P, ctx)                                   # the guide wall in front of the Lava Vent Bypass, from one of the seals
    vent_kit.vents(P, ctx)                                     # the Lava Vent Bypass: causeway, portal, kettle, heat plates
    sets.rift(P, ctx)
    sets.collapse(P, ctx)
    sets.fang(P, ctx)
    sets.crowds(P, ctx)
    crowd.crowds(P, ctx)
    crowd.flags(P, ctx)
    crowd.staff(P, ctx)
    road.road(P, ctx)
    world.walls(P, ctx)
    world.pillars(P, ctx)
    world.ground(P, ctx)
    world.pines(P, ctx)
    world.banks(P, ctx)
    world.spires(P, ctx)
    world.peaks(P, ctx)
    import collision_audit
    gone = {hit[0] for hit in collision_audit.route_intruders(dict(landmarks=P.items, shortcuts=P.track['shortcuts']))}
    if gone:                                                     # a mesh that reaches into the kart volume of a deck or a corridor (a peak's flank, an ice slab, a crystal) is not drawn
        P.items = [item for item in P.items if item['id'] not in gone]
        P.skips['route_intruder'] = len(gone)
    gone = {hit[0] for hit in collision_audit.pit_intruders(dict(P.track, landmarks=P.items), own=('ff-pit-', 'tf-pit-', 'ff-garage', 'ff-barrier-a'))}
    if gone:                                                     # a ground plate or a peak whose body reaches over the pit lane (its centre stood 40 m away, which the placer's clearance does not see): the kart drove through a mountain
        P.items = [item for item in P.items if item['id'] not in gone]
        P.skips['pit_intruder'] = len(gone)
    road.ice_signs(P, ctx)                                       # last: they take a gap between what stands there and move nothing else
    from tracks import frostfire_run_dress_horns as horns
    horns.horns(P, ctx)                                          # last as well: the war horns and the ember wave
    horns.ember_wave(P, ctx)
    from tracks import frostfire_run_dress_stage as show
    show.stage(P, ctx)                                           # the Twin Dragon Stage takes the place of a few trees and rocks (F05-T03)
    from tracks import frostfire_run_dress_stands as audience
    audience.stands(P, ctx)                                      # last too: the Thermal Hall on the start straight, the lookouts; nobody stands on the volcano any more (F05-T04)
    from tracks import frostfire_run_dress_life as background
    from tracks import frostfire_run_dress_hop as hop
    hop.shelf_hop(P, ctx)                                        # last too: it moves the nodes of the summit, and nothing that stands there already may move with them (F05-T08)
    traps.cinders(P, ctx)                                        # last too: the fields, the screes and the gusts of the Cinder Drifts; the barrier at the steam vents is closed again (F05-T12)
    traps.close_barrier(P, ('steam_vent_1', 'steam_vent_2'))
    background.life_background(P, ctx)                           # the far field moves: the dragon's eyes, avalanches, the plumes of the volcanoes
    pit.thermal_service(P, ctx)                                  # last of all: pictures only, nothing else moves with them (F05-T13)
    return P


def life(P, ctx):
    from tracks import frostfire_run_dress_stands as audience
    out = list(P.hardware) + crowd_entries(P) + audience.people(P) + flag_entries(P, amplitude=.32, speed=.6)
    for k, (x, y, z, s) in enumerate(P.flames):
        out.append(entry(f'flame_{k}', FLAME_ASSET, x, round(y, 3), z, round(k * .9, 3), scale=round(s, 3), unlit=True,
                         environment_animation=dict(type='flicker', speed=round(1.0 + (k % 5) * .09, 3), amplitude=.17, squash=.5, music_gain=.5,
                                                    phase=round((k % 7) * .137, 3))))
    for k, (x, y, z, s) in enumerate(P.smoke):                      # a scrolling plume (the fx rule adds the particles)
        out.append(entry(f'smoke_{k}', 'smoke-plume', x, round(y, 3), z, round(k * .8, 3), scale=round(s, 3),
                         environment_animation=dict(type='scroll', axis='y', speed=.08, distance=5, phase=round(.5 + k * .37, 2), min=.6)))
    for k, (x, y, z) in enumerate(P.sparks):
        out.append(entry(f'sparks_{k}', 'ambient-sparks', x, round(y, 3), z, 0.0))
    for k, item in enumerate(P.deco):
        asset, x, y, z, yaw, anim = item[:6]
        out.append(entry(f'deco_{k}', asset, x, round(y, 3), z, yaw, environment_animation=anim, **(item[6] if len(item) > 6 else {})))
    # the three layers of wind-sculpted snowdrifts (docs/weather.md section 11, tools/asset_import/snowdrift_plan.py): one model each, built in world coordinates
    out += [dict(id='snowdrift_' + k, asset='ff-snowdrift-' + k, position=[0, 0, 0], yaw=0) for k in ('fang', 'split', 'valhalla')]
    return out


def light_pools(P, ctx):
    from tracks import frostfire_run_dress_pit as pit
    from tracks import frostfire_run_dress_horns as horns
    from tracks import frostfire_run_dress_stage as show
    return pit.pit_light_pools(P, ctx) + horns.story_pools(P, ctx) + show.stage_pools(P, ctx)
