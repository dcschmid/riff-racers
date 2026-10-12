"""THE SET PIECES, one per section: DRAGON'S MAW (the skull on the road, bone ribs, braziers and totems on the approach), the VALHALLA hall on its mesa above the summit, the frozen waterfalls
of the Fang and the Split, the INFERNO RIFT (the lava lake under the Hellfire gap, lava falls, stands on the rim), the FROSTFIRE COLLAPSE (ice walls with lava behind them, slabs, crystals, vents),
the FROZEN FANG (crystals, slabs, the frozen lake) and the crowds. Props that stand beyond the shoulder of a raised road get a plinth (a flat-topped mesa scaled to the road height).
"""
import math
from layout_features import at
from tracks import frostfire_run_cuts as cuts
from tracks.frostfire_run_dress import stations, walk, flame, big, heat
from tracks.frostfire_run_dress_start import local_to_world
from tracks.frostfire_run_dress_cuts import route, on_route, side, clear_of_road


def plinth(P, x, z, y, w, d):
    """A flat-topped rock under a prop that stands beyond the shoulder of a raised road (top at height y, footprint about w x d)."""
    if y > 1.5:
        P.put('plinth', 'ff-mesa-b', x, z, 0.0, 0.0, [w / 69.0, max(.1, (y - .3) / 22.0), d / 48.0], spans=True)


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
        for lx in (-20.0, -10.0, 10.0, 20.0):
            fx, fy, fz = local_to_world(hall, lx, 17.2, 8.4)
            P.flames.append((fx, fy + .2, fz, 1.8))
        for lx in (-40.0, 40.0):
            fx, fy, fz = local_to_world(hall, lx, 76.0, -2.0)
            P.sparks.append((fx, fy, fz))
        for k in range(5):
            fx, fy, fz = local_to_world(hall, -26.0 + 13.0 * k, 46.0, 0.0)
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
            plinth(P, px, pz, y, 28.0, 18.0)
            P.put('descent_crowd', 'ff-stand-a' if k % 2 else 'ff-stand-b', px, pz, yaw - sg * math.pi / 2, y, spans=True)


def icefalls(P, ctx):
    m = ctx.marks
    node = (m['split_entry'] + m['split_exit']) // 2
    item = big(P, 'icefall_grand', 'ff-icefall-grand', *at(ctx.nodes, node, 0.0, -(P.edge(node) + 64.0))[:2], at(ctx.nodes, node, 0, -1)[2] + math.pi / 2, 0.0, None, 50.0)
    lo, hi = ctx.zone('fang')
    for k, (nd, a) in enumerate(stations(ctx, lo + 3, hi - 3, 96.0, first=40.0)):
        px, pz, yaw = at(ctx.nodes, nd, a, -(P.edge(nd) + 30.0))
        P.put('icefall', 'ff-icefall-a' if k % 2 == 0 else 'ff-icefall-b', px, pz, yaw + math.pi / 2, 0.0, [1.4, 1.0, 1.4], spans=True)
        P.occupied.append((px, pz, 14.0))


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
        vx, vy, vz = at(ctx.nodes, nd, a + 18.0, -sg * (P.edge(nd) + 24.0))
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
            plinth(P, px, pz, y, 16.0, 11.0)
            P.put('split_crowd', 'ff-platform-a' if k == 0 else 'ff-platform-b', px, pz, yaw + math.pi / 2, y, spans=True)
