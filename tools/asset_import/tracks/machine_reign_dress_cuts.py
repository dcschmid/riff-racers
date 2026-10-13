"""THE THREE SET PIECES: the BROKEN BRIDGE (side trusses on the intact deck, two broken ends, piers, a lava lake in the gorge), THE HAMMER (the RISK / SAFE gantry before the twin ramps and the
trestles under the plateau) and the MAINTENANCE TUNNEL (the entrance portal and the roofed gallery of segments). Everything is placed from the chord frames of the routes."""
import math
from track_geometry import main_distance
from tracks import machine_reign_cuts as cuts
from tracks.machine_reign_dress import stations

PIER_H = 22.05


def clear_station(P, ctx, s, reach=4.8):
    """First chord distance at or after `s` where all posts of a side truss (3.9 m either side of the chord, 6 m either end) stand `reach` m clear of the main road: the loop bulges away from the
    chord, but near the fork the first truss used to stand on the shoulder of the road."""
    while s < 60.0:
        x, z, h = cuts.frame(ctx, 'bridge_entry', 'bridge_exit', s, 0.0)
        posts = [(x + math.sin(h) * a + math.cos(h) * b, z + math.cos(h) * a - math.sin(h) * b) for a in (-6.0, 0.0, 6.0) for b in (-3.9, 3.9)]
        if all(main_distance(P.track, px, pz) >= reach for px, pz in posts):
            return s
        s += 1.0
    return s


def bridge(P, ctx):
    m = ctx.marks
    base = P.node_y(m['bridge_entry'])

    def f(s, v=0.0):
        return cuts.frame(ctx, 'bridge_entry', 'bridge_exit', s, v)

    def y(s):
        return base + cuts.deck_y(ctx, s)
    for s in (clear_station(P, ctx, 41.0), 99.0):
        x, z, h = f(s)
        P.put('bridge_truss', 'tf-bridge-truss', x, z, h, y(min(s, 90.0)) if s < 90 else y(94.0), [1.12, 1.0, 1.0], spans=True)      # x 1.12: the posts stand 0.35 m clear of the deck edge
    x, z, h = f(56.0)
    P.put('bridge_lip', 'tf-bridge-broken-b', x, z, h, y(56.0), spans=True)         # the tip reaches into the gap
    x, z, h = f(86.0)
    P.put('bridge_far', 'tf-bridge-broken-a', x, z, h, y(86.0), spans=True)
    for s in (46.0, 57.0, 85.0, 95.0):
        x, z, h = f(s)
        P.put('bridge_pier', 'tf-bridge-pier', x, z, h, 0.0, [1.0, max(.2, (y(s) - .5) / PIER_H), 1.0], spans=True)
    x, z, h = f(71.0)
    P.put('gorge_lava', 'tf-lava-pool-a', x, z, h, 0.0, [1.15, 1.15, 1.15], spans=True)
    P.occupied.append((x, z, 24.0))
    x, z, h = f(71.0, 17.0)
    P.put('gorge_fall', 'tf-lava-fall', x, z, h, 0.0, [1.0, .5, 1.0], spans=True)


def hammer(P, ctx):
    m = ctx.marks
    r = m['hammer_ramp']
    P.at_node('hammer_gantry', 'tf-hammer-gantry', ctx.node_before(r, 30.0), 0, face='back', spans=True, scale=[1.2, 1.0, 1.0])
    lo, hi = ctx.zone('hammer')
    for k, (node, along) in enumerate(stations(ctx, lo + 12, hi - 2, 26.0, first=0.0)):
        y = P.node_y(node, along)
        if y > 8:
            P.at_node('trestle', 'tf-trestle', node, 0, along=along, face='forward', ground=True, spans=True, scale=[1.0, (y - .5) / 10.74, 1.0])
    P.at_node('hammer_beacon', 'tf-beacon', r, -P.edge(r) + .6, along=-8.0, face='road', spans=True)
    P.at_node('hammer_beacon', 'tf-beacon', r, P.edge(r) - .6, along=-8.0, face='road', spans=True)


def tunnel(P, ctx):
    """The Maintenance Tunnel: a roofed gallery of three segments behind one entrance portal (the hazard frame with the crew-only sign). There is deliberately no hill over it and no portal at
    the exit: the chase camera trails about 8 m behind the kart and 5 m above the road, so a solid slab or a hill around the ends of the tunnel swallowed the camera (found with real-GPU captures)."""
    y = P.node_y(ctx.marks['tunnel_entry'])

    def f(s, v=0.0):
        return cuts.frame(ctx, 'tunnel_entry', 'tunnel_exit', s, v)
    x, z, h = f(41.0)
    P.occupied.append((x, z, 18.0))                          # the gallery keeps its surroundings free of fillers
    for s in (31.0, 41.0, 51.0):
        x, z, h = f(s)
        P.put('tunnel_segment', 'tf-tunnel-segment', x, z, h, y, spans=True)
    x, z, h = f(28.9)
    P.put('tunnel_portal', 'tf-tunnel-portal', x, z, h + math.pi, y, [.66, 1.0, 1.0], spans=True)
