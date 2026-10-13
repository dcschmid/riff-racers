"""FAR FIELD and WEATHER: industrial silhouettes and cranes on the horizon, lava lakes and waterfalls in the gorge, and the lightning (emissive bolt sheets that blink at irregular intervals,
in pairs so a strike flickers twice). The sky itself is the generated `thunder-sky` cubemap."""
import math
import random
from layout_life import entry
from layout_props import turn_at
from track_geometry import main_distance

FAR = ('tf-far-forge-a', 'tf-far-crane', 'tf-far-forge-b', 'tf-far-crane')
BOLTS = ('tf-bolt-a', 'tf-bolt-b', 'tf-bolt-c')


def far_ring(P, ctx):
    """Forge silhouettes and cranes 90-200 m from the road (they stand on the ground, 30-40 m below the plateau, and rise above it)."""
    from tracks.machine_reign_dress_mountain import band
    rnd = random.Random(11)
    k = cranes = 0
    for px, pz, d in band(P, 90.0, 200.0, 58.0, 18.0, 5):
        asset = FAR[k % len(FAR)]
        if asset == 'tf-far-crane' and cranes < 4 and P.free(px, pz, 34.0, False, 3.5):
            # four of the cranes work: the jib slews (a yaw sweep about the tower, one swing every 30-60 s; rank = from which quality tier on: the first ones from LOW)
            P.deco.append(('tf-far-crane', px, 0.0, pz, rnd.uniform(0, math.tau), dict(type='sweep', axis='y', amplitude=.55, speed=round(.022 + .004 * cranes, 3), phase=round(cranes * .21, 2),
                                                                                        scale=1.5, rank=round(.10 + .04 * cranes, 2))))
            P.occupied.append((px, pz, 34.0))
            cranes += 1
            k += 1
        elif P.put('far', asset, px, pz, rnd.uniform(0, math.tau), 0.0, [1.5, 1.5, 1.5], spans=False):
            k += 1
        if k >= 22:
            break


def gorge(P, ctx):
    """Lava lakes in the gorge floors beside the raised roads and waterfalls on the rock walls: the colour the road is lit by from below."""
    for zone, pitch, size in (('climb', 120.0, 'tf-lava-pool-b'), ('cliff', 110.0, 'tf-lava-pool-a'), ('drop', 110.0, 'tf-lava-pool-b'), ('thunder', 130.0, 'tf-lava-pool-a')):
        lo, hi = ctx.zone(zone)
        from tracks.machine_reign_dress import stations
        for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2)):
            side = P.outside(node)
            if P.node_y(node, along) > 6:
                P.at_node('gorge_lava', size, node, side * (P.edge(node) + 34.0), along=along, face='forward', extra_yaw=k * 1.3, ground=True, spans=False)


def bolts(P, ctx, out):
    """Lightning: bolts 130-260 m from the road (the camera sees 300 m); each is blinked on for ~0.4 s every 8-20 s, a second entry on the same spot flickers it again."""
    from tracks.machine_reign_dress_mountain import band
    rnd = random.Random(19)
    pts = band(P, 130.0, 260.0, 120.0, 30.0, 9)
    rnd.shuffle(pts)
    for k, (x, z, d) in enumerate(pts[:12]):
        asset = BOLTS[k % 3]
        period = 8.0 + (k * 3.7) % 11.0
        yaw = rnd.uniform(0, math.tau)
        for j, delay in enumerate((0.0, .9)):
            out.append(entry(f'bolt_{k}_{j}', asset, x, 0.0, z, yaw, scale=round(1.0 + (k % 3) * .15, 2),
                             environment_animation=dict(type='blink', speed=round(1.0 / period, 4), duty=.045, min=0, max=1, phase=round((k * .137 + delay / period) % 1, 4))))
