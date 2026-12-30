"""THE SET PIECES, one per section: DRAGON'S MAW (the skull on the road, bone ribs, braziers and totems on the approach), the VALHALLA hall on its mesa above the summit, the frozen waterfalls
of the Fang and the Split, the INFERNO RIFT (the lava lake under the Hellfire gap, lava falls, stands on the rim), the FROSTFIRE COLLAPSE (ice walls with lava behind them, slabs, crystals, vents),
the FROZEN FANG (crystals, slabs, the frozen lake) and the crowds. Props that stand beyond the shoulder of a raised road get a plinth (a flat-topped mesa scaled to the road height).
"""
import math
from layout_features import at
from tracks import frostfire_run_cuts as cuts
from tracks.frostfire_run_dress import stations, walk, flame, big, heat
from tracks.frostfire_run_dress_start import local_to_world
from tracks.frostfire_run_dress_cuts import route, on_route, side, clear_of_road, route_distance


def plinth(P, x, z, y, w, d, yaw=0.0):
    """A flat-topped rock under a prop that stands beyond the shoulder of a raised road (top at height y, flat top about w x d, its foot a third wider). `yaw` is the yaw of the prop: its long side then runs
    along the road. Without it the rock lay along the world axes and three of them reached over the asphalt (F05-T01)."""
    if y > 1.5:
        P.put('plinth', 'ff-mesa-b', x, z, yaw, 0.0, [w / 69.0, max(.1, (y - .3) / 22.0), d / 48.0], spans=True)


def maw(P, ctx):
    m = ctx.marks
    a, b = ctx.nodes[m['maw_entry'] - 1], ctx.nodes[m['maw_exit'] - 1]
    cx, cz = (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2
    heading = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    item = big(P, 'dragon_maw', 'ff-dragon-maw', cx, cz, heading + math.pi, 0.0, None, 78.0)
    if item is not None:
        for sg in (-1, 1):
            x, y, z = local_to_world(item, sg * 25.0, 38.0, 36.0)       # the eyes glow; smoke curls out of the nostrils
            P.sparks.append((x, y + 2.0, z))
            x, y, z = local_to_world(item, sg * 5.5, 27.0, 36.5)
            P.smoke.append((x, y + 3.0, z, 1.0))
    edge = P.edge(m['maw_entry'])
    for k, back in enumerate((16.0, 42.0, 68.0)):
        node = ctx.node_before(m['maw_entry'], back)
        for sg in (1, -1):
            P.at_node('bone_rib', 'ff-bone-arch', node, sg * (edge + 11.0), face='forward', spans=True)
    node = ctx.node_before(m['maw_entry'], 10.0)
    for sg in (1, -1):
        item = P.at_node('maw_brazier', 'ff-brazier-big', node, sg * (edge + 8.0), face='forward', spans=True)
        flame(P, item, 9.8, 3.4)
    for k, back in enumerate((30.0, 56.0)):
        node = ctx.node_before(m['maw_entry'], back)
        for sg in (1, -1):
            P.at_node('maw_totem', 'ff-totem-b', node, sg * (edge + 4.4), face='road', spans=True)
    node = ctx.node_before(m['maw_entry'], 50.0)
    P.at_node('maw_stand', 'ff-stand-b', node, edge + 13.0, face='road', spans=True)
    P.at_node('maw_stand', 'ff-stand-a', ctx.node_before(m['maw_entry'], 82.0), edge + 13.0, face='road', spans=True)
    # the throat opens into the rift: lava glows at both sides of the road past the skull
    for sg, name in ((1, 'ff-lava-pool-c'), (-1, 'ff-lava-pool-c')):
        node = ctx.node_after(m['maw_exit'], 30.0)
        P.at_node('maw_lava', name, node, sg * (edge + 34.0), face='forward', ground=True, y=.15, spans=True)
    node = ctx.node_after(m['maw_exit'], 18.0)
    for sg in (1, -1):
        item = P.at_node('maw_vent', 'ff-steam-vent-a', node, sg * (edge + 10.0), face='forward', ground=True, y=0.0, spans=True)
        if item is not None:
            P.smoke.append((item['position']['x'], 8.0, item['position']['z'], 1.8))


def valhalla(P, ctx):
    m = ctx.marks
    node = m['summit']
    x, z, hd = at(ctx.nodes, node, 70.0, 104.0)
    P.put('valhalla_mesa', 'ff-mesa-a', x, z, hd, 0.0, [1.0, 26.8 / 28.0, 1.0], spans=True)
    hall = P.put('valhalla_hall', 'ff-valhalla-hall', x, z, hd - math.pi / 2, 27.0, spans=True)
    if hall is not None:
        P.occupied.append((x, z, 82.0))
        for k, lx in enumerate((-20.0, -10.0, 10.0, 20.0)):             # the braziers of the hall's stair burn in a wave that runs along it, on the beat of the music
            fx, fy, fz = local_to_world(hall, lx, 17.2, 8.4)
            P.deco.append(('flame-big', fx, fy + .2, fz, round(k * .9, 3), dict(type='pulse', speed=.25, bpm_sync=True, min=.3, max=1.0, phase=round(k * .25, 2)), dict(scale=1.8, unlit=True)))
        for lx in (-40.0, 40.0):
            fx, fy, fz = local_to_world(hall, lx, 76.0, -2.0)
            P.sparks.append((fx, fy, fz))
        fx, fy, fz = local_to_world(hall, 0.0, 46.0, 0.0)               # one more over the middle of the roof: the race collection holds 256 model components, the hall had seven
        P.sparks.append((fx, fy, fz))
        # the stranded longship before the hall and braziers either side of the stair
        lx, ly, lz = local_to_world(hall, -64.0, 0.0, 38.0)
        P.put('longship', 'ff-longship', lx, lz, hd + .6, 26.5, spans=True)
        for sg in (-1, 1):
            bx, by, bz = local_to_world(hall, sg * 14.0, 0.0, 46.0)
            P.put('hall_totem', 'ff-totem-a' if sg < 0 else 'ff-totem-b', bx, bz, hd - math.pi / 2, 26.8, spans=True)
    edge = P.edge(node)
    for k in range(6):
        along = -24.0 + k * 22.0
        for sg in (-1, 1):
            nd, a = walk(ctx, node, max(0.0, along)) if along >= 0 else (ctx.node_before(node, -along), 0.0)
            P.at_node('summit_banner', ('ff-banner-a', 'ff-banner-b', 'ff-banner-c')[(k + (0 if sg > 0 else 1)) % 3], nd, sg * (edge + 1.8), along=a, face='road', spans=True)
    for k, along in enumerate((-30.0, 14.0)):
        nd = ctx.node_before(node, -along) if along < 0 else walk(ctx, node, along)[0]
        item = P.at_node('summit_brazier', 'ff-brazier-big', nd, -(edge + 6.0), face='forward', spans=True)
        flame(P, item, 9.8, 3.4)
    # the great descent: stands and viewing platforms on plinths where the road swings wide
    lo, hi = ctx.zone('valhalla')
    for k, (nd, a) in enumerate(stations(ctx, lo + 8, hi - 6, 74.0, first=20.0)):
        sg = -1 if k % 2 == 0 else 1
        px, pz, yaw = at(ctx.nodes, nd, a, sg * (P.edge(nd) + 14.0))
        y = P.node_y(nd, a)
        if clear_of_road(P, px, pz, 8.0):
            plinth(P, px, pz, y, 28.0, 18.0, yaw - sg * math.pi / 2)
            P.put('descent_crowd', 'ff-stand-a' if k % 2 else 'ff-stand-b', px, pz, yaw - sg * math.pi / 2, y, spans=True)


ARCH_SCALE = 1.3                 # the towers of ff-valhalla-arch stand 17.5 m from its middle: scaled across, they clear the barrier of a 24 m road (barrier face at 16.3 m) with the inner face of the tower at 17.8 m
ARCH_HALF = 17.5 * ARCH_SCALE
ARCH_PITCH = 112.0               # metres between the gates of Valhalla: the next one is always in sight over the bend
ARCH_LINTEL = 12.0               # height of the underside of the lintel (measured from the module)
CHAIN_SCALE = .75                # ff-chain-bowl hangs 7 m from its pivot: scaled, the bowl swings 6.7 m over the road, above the chase camera


def valhalla_arches(P, ctx):
    """THE GATES OF VALHALLA: rune arches over the great descent, 112 m apart (the first 57 m past the first stand), each two stepped towers with a brazier bowl, banners, a lintel with
    glowing runes and the Frostfire sigil. The finale announces itself: the driver passes under a gate and the next one stands ahead on the next bend. **The fire of the gates runs**: the brazier
    flames pulse on the beat of the music (140 BPM), a quarter of a cycle apart from gate to gate, so a wave of light runs down the descent toward the line; from the first three lintels hangs
    a chain with a fire bowl that swings slowly across the road. The towers stand beyond the barrier (solid, with boxes), the flames and the bowls are life entries. They claim their ground before the filler rules."""
    lo, hi = ctx.zone('valhalla')
    count = 0
    for k, (nd, a) in enumerate(stations(ctx, lo + 8, hi - 6, ARCH_PITCH, first=57.0)):
        y = P.node_y(nd, a)
        item = P.at_node('valhalla_arch', 'ff-valhalla-arch', nd, 0.0, along=a, face='back', scale=[ARCH_SCALE, 1.0, 1.0], spans=True,
                         boxes=[dict(id=f'tower_{i}', position=dict(x=round(sg * 17.5, 3), y=8.0, z=0.0), size=[5.6 / 1.0, 16.0, 5.4]) for i, sg in enumerate((-1, 1))])
        if item is None:
            continue
        P.occupied.append((item['position']['x'], item['position']['z'], 30.0))
        for sg in (-1, 1):
            fx, fy, fz = local_to_world(item, sg * ARCH_HALF, 17.6, 0.0)
            P.deco.append(('flame-big', fx, fy, fz, round((2 * count + (sg > 0)) * .9, 3),
                           dict(type='pulse', speed=.25, bpm_sync=True, min=.3, max=1.0, phase=round((count * .25) % 1, 2)), dict(scale=2.4, unlit=True)))
        if count < 3:
            cx, cy, cz = local_to_world(item, 0.0, ARCH_LINTEL - .05, 0.0)
            P.deco.append(('ff-chain-bowl', cx, cy, cz, item['yaw'], dict(type='sweep', axis='z', amplitude=round(.2 + .04 * count, 2), speed=round(.2 + .03 * count, 2), phase=round(.35 * count, 2)),
                           dict(scale=CHAIN_SCALE)))
        P.sparks.append(local_to_world(item, 0.0, 20.0, 0.0)) if count == 1 else None
        count += 1


def icefalls(P, ctx):
    m = ctx.marks
    node = (m['split_entry'] + m['split_exit']) // 2
    item = big(P, 'icefall_grand', 'ff-icefall-grand', *at(ctx.nodes, node, 0.0, -(P.edge(node) + 64.0))[:2], at(ctx.nodes, node, 0, -1)[2] + math.pi / 2, 0.0, None, 50.0)
    if item is not None:                                         # the meltwater of the grand icefall turns to mist where it hits the ground: a slow white cloud at its foot, seen across the whole Split
        mx, my, mz = at(ctx.nodes, node, 0.0, -(P.edge(node) + 44.0))[0], 2.5, at(ctx.nodes, node, 0.0, -(P.edge(node) + 44.0))[1]
        P.smoke.append((mx, my, mz, 3.2))
    lo, hi = ctx.zone('fang')
    for k, (nd, a) in enumerate(stations(ctx, lo + 3, hi - 3, 96.0, first=40.0)):
        px, pz, yaw = at(ctx.nodes, nd, a, -(P.edge(nd) + 30.0))
        placed = P.put('icefall', 'ff-icefall-a' if k % 2 == 0 else 'ff-icefall-b', px, pz, yaw + math.pi / 2, 0.0, [1.4, 1.0, 1.4], spans=True)
        P.occupied.append((px, pz, 14.0))
        if placed is not None and k == 1:                        # and the frozen waterfall of the Fang that stands closest to the lake
            P.smoke.append((px, 2.0, pz, 2.2))


def rift(P, ctx):
    r = route(P, 'hellfire_leap')
    m = ctx.marks
    for s_, lat, name, sc in ((94.0, 22.0, 'ff-lava-pool-a', 1.35), (40.0, 6.0, 'ff-lava-pool-c', .62), (130.0, 6.0, 'ff-lava-pool-c', .62)):
        x, z, y, yaw, _ = on_route(r, s_)
        px, pz = side(x, z, yaw, lat)
        item = P.put('rift_lava', name, px, pz, yaw, .15, [sc, 1.0, sc], spans=True)
        if item is not None:
            P.occupied.append((px, pz, 20.0))
            P.smoke.append((px, 9.0, pz, 2.0))
            P.sparks.append((px, 4.0, pz))
    lo, hi = ctx.zone('rift')
    for k, (nd, a) in enumerate(stations(ctx, lo + 2, hi - 2, 66.0, first=20.0)):
        px, pz, yaw = at(ctx.nodes, nd, a, -(P.edge(nd) + 26.0))
        if k % 2 == 0:
            if route_distance(P, px, pz) >= 26.0:                  # a lava fall is a 17 m wide body of basalt: none where the Hellfire deck passes (it has no collision box, the deck would run through it)
                P.put('lavafall', 'ff-lavafall-a' if k % 4 == 0 else 'ff-lavafall-b', px, pz, yaw + math.pi / 2, 0.0, [1.5, 1.2, 1.5], spans=True)
        else:
            P.put('rift_boulder', 'ff-boulder-c', px + 4.0, pz + 3.0, k * .9, 0.0, [3.0, 3.0, 3.0], spans=True)
    node = ctx.node_before(m['leap_entry'], 20.0)
    for sg in (1, -1):
        P.at_node('rift_totem', 'ff-totem-b', node, sg * (P.edge(node) + 4.4), face='road', spans=True)


def collapse(P, ctx):
    m = ctx.marks
    lo, hi = ctx.zone('collapse')
    for k, (nd, a) in enumerate(stations(ctx, lo + 2, hi - 2, 40.0, first=12.0)):
        y = P.node_y(nd, a)
        for sg in (1, -1):
            px, pz, yaw = at(ctx.nodes, nd, a, sg * (P.edge(nd) + 10.5 + (k % 2) * 3.0))
            if clear_of_road(P, px, pz, 5.0):
                P.put('collapse_crystal', ('ff-crystal-a', 'ff-crystal-b', 'ff-crystal-c')[(k + (0 if sg > 0 else 1)) % 3], px, pz, yaw + k, y, spans=True) if k % 3 == 0 else None
    for k, (nd, a) in enumerate(stations(ctx, lo + 2, hi - 2, 56.0, first=30.0)):
        sg = 1 if k % 2 == 0 else -1
        px, pz, yaw = at(ctx.nodes, nd, a, sg * (P.edge(nd) + 30.0))
        y = P.node_y(nd, a)
        P.put('collapse_slab', 'ff-ice-slab-' + 'abc'[k % 3], px, pz, yaw + k * 1.3, 0.0, [1.0, max(1.0, y / 3.2), 1.0], spans=True)
        vx, vz, _ = at(ctx.nodes, nd, a + 18.0, -sg * (P.edge(nd) + 24.0))                # `at` returns (x, z, heading): read as (x, y, z) all six vents and their steam stood in the infield of the start straight (F05-T01)
        if not clear_of_road(P, vx, vz, 9.0):
            continue
        item = P.put('collapse_vent', 'ff-steam-vent-a' if k % 2 else 'ff-steam-vent-b', vx, vz, k * 1.1, 0.0, [1.0, max(1.0, y / 3.0), 1.0], spans=True)
        if item is not None:
            P.smoke.append((vx, y + 6.0, vz, 2.0))
    node = ctx.node_after(m['glacier_exit'], 40.0)
    for sg, name in ((1, 'ff-lava-pool-b'), (-1, 'ff-lava-pool-a')):
        px, pz, yaw = at(ctx.nodes, node, 0.0, sg * (P.edge(node) + 56.0))
        item = P.put('collapse_lava', name, px, pz, yaw, .15, spans=True)
        if item is not None:
            P.occupied.append((px, pz, 26.0))
            P.smoke.append((px, 9.0, pz, 2.2))
    # the old Norse bridge: two broken ends over the crevasse beyond the road
    node = ctx.node_after(m['shelf_start'], 4.0)
    px, pz, yaw = at(ctx.nodes, node, 0.0, P.edge(node) + 86.0)
    y = P.node_y(node)
    plinth(P, px - 14.0, pz, y, 24.0, 20.0)
    plinth(P, px + 14.0, pz, y, 24.0, 20.0)
    P.put('norse_bridge', 'ff-bridge-broken-a', px - 14.0, pz, yaw, y, spans=True)
    P.put('norse_bridge', 'ff-bridge-broken-b', px + 14.0, pz, yaw + math.pi, y, spans=True)


def fang(P, ctx):
    m = ctx.marks
    lo, hi = ctx.zone('fang')
    for k, (nd, a) in enumerate(stations(ctx, lo + 1, hi - 1, 34.0, first=14.0)):
        y = P.node_y(nd, a)
        for sg in (1, -1):
            px, pz, yaw = at(ctx.nodes, nd, a, sg * (P.edge(nd) + 7.0 + (k % 3) * 2.0))
            if (k + (0 if sg > 0 else 1)) % 3 == 0 and clear_of_road(P, px, pz, 3.0):
                P.put('fang_crystal', ('ff-crystal-a', 'ff-crystal-b', 'ff-crystal-c')[k % 3], px, pz, yaw + k * .7, y, spans=True)
    for k, (nd, a) in enumerate(stations(ctx, lo + 4, hi - 6, 52.0, first=26.0)):
        px, pz, yaw = at(ctx.nodes, nd, a, P.edge(nd) + 24.0)
        P.put('fang_slab', 'ff-ice-slab-' + 'abc'[k % 3], px, pz, yaw + k, 0.0, [1.0, max(1.0, P.node_y(nd, a) / 3.5), 1.0], spans=True)
    node = m['lake_start']
    for sg, name in ((1, 'ff-ground-ice-a'), (-1, 'ff-ground-ice-b')):
        px, pz, yaw = at(ctx.nodes, node, 18.0, sg * 46.0)
        P.put('frozen_lake', name, px, pz, yaw, 0.08, spans=True)


def crowds(P, ctx):
    """Spectators where the lap has an event: the Split (platforms on the outer rim of the Low Road), the grid and the Valhalla descent are placed above."""
    m = ctx.marks
    node = (m['split_entry'] + m['split_exit']) // 2
    for k, along in enumerate((-22.0, 22.0)):
        px, pz, yaw = at(ctx.nodes, node, along, -(P.edge(node) + 17.0))
        y = P.node_y(node)
        if clear_of_road(P, px, pz, 6.0):
            plinth(P, px, pz, y, 16.0, 11.0, yaw + math.pi / 2)
            P.put('split_crowd', 'ff-platform-a' if k == 0 else 'ff-platform-b', px, pz, yaw + math.pi / 2, y, spans=True)


def glaze(P, ctx):
    """The mouth of the ICE GLAZE on the Valhalla Descent: two crystal clusters on the shoulder beside the first node of the zone and a flat ice slab at each verge, so the frozen stretch is announced before the painted patch (frost_blend) is under the wheels."""
    zone = next((z for z in P.track.get('grip_zones', []) if z['id'] == 'ice_glaze'), None)
    if zone is None:
        return
    node = zone['from']
    edge = P.edge(node)
    for sg, name in ((-1, 'ff-crystal-b'), (1, 'ff-crystal-c')):
        P.at_node('glaze_crystal', name, node, sg * (edge + 4.0), along=-8.0, face='road', spans=True)
    for sg in (-1, 1):
        P.at_node('glaze_slab', 'ff-ice-slab-a', node, sg * (edge + 11.0), along=8.0, face='forward', spans=True)
