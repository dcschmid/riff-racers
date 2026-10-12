"""MOUNTAIN: cliff walls hugging the inside of the climb and the cliff run, rock pillars rising out of the gorge beside every raised road, and the far peaks.

The road is a ledge on a mountain: where it turns, the inside of the bend is the rock face (walls, ground level to above the road) and the outside is the gorge (pillars that
reach from the ground to just below the deck, so the depth is readable from the car). Walls and pillars are scaled vertically to the road height at their station.
"""
import math
import random
from track_geometry import main_distance
from tracks.machine_reign_dress import stations

WALL = ('tf-rock-wall-a', 'tf-rock-wall-b', 'tf-rock-wall-c')
WALL_H = (34.0, 30.0, 38.0)
COLUMN = ('tf-rock-column-a', 'tf-rock-column-b', 'tf-rock-column-c')
PEAKS = ('tf-peak-a', 'tf-peak-b', 'tf-peak-c')


def mountain(P, ctx):
    for zone, pitch, rise in (('climb', 24.0, 16.0), ('cliff', 26.0, 14.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, pitch, first=0.0)):
            i = k % 3
            y = P.node_y(node, along)
            P.at_node('rock_wall', WALL[i], node, -P.outside(node) * (P.edge(node) + 11.0), along=along, face='road', ground=True, scale=[1.0, (y + rise) / WALL_H[i], 1.0])
    for zone in ('climb', 'bridge', 'cliff', 'forge', 'drop', 'hammer', 'tunnel', 'thunder'):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, 30.0)):
            y = P.node_y(node, along)
            if y < 4.0:
                continue
            side = P.outside(node) if k % 4 else -P.outside(node)
            i = k % 3
            P.at_node('rock_pillar', COLUMN[i], node, side * (P.edge(node) + 14.0 + (k % 3) * 6.0), along=along, face='forward', extra_yaw=k * .9, ground=True,
                      scale=[1.0, max(.15, (y - 2.5) / 24.0), 1.0])


def band(P, lo, hi, step=70.0, jitter=22.0, seed=1):
    """Ground points whose distance to the road edge lies in [lo, hi] m, on a jittered grid over the ground: the chase camera sees 300 m, so the far field is placed from the road, not from the lap's extent."""
    g = P.track['ground']
    rnd = random.Random(seed)
    out = []
    z = g['z'] - g['depth'] / 2
    row = 0
    while z < g['z'] + g['depth'] / 2:
        x = g['x'] - g['width'] / 2 + (step / 2 if row % 2 else 0.0)
        while x < g['x'] + g['width'] / 2:
            px, pz = x + rnd.uniform(-jitter, jitter), z + rnd.uniform(-jitter, jitter)
            d = main_distance(P.track, px, pz)
            if lo <= d <= hi:
                out.append((px, pz, d))
            x += step
        z += step
        row += 1
    return out


def spires(P, ctx):
    """Rock needles rising out of the gorge floors 30-150 m from the road, 30-75 m tall: the road runs along a canyon of stone, not across a plain."""
    rnd = random.Random(5)
    k = 0
    for px, pz, d in band(P, 30.0, 150.0, 44.0, 16.0, 11):
        h = rnd.uniform(30.0, 75.0)
        sx = rnd.uniform(1.0, 1.6)
        if P.put('spire', COLUMN[k % 3], px, pz, rnd.uniform(0, math.tau), 0.0, [sx, h / 24.0, sx], spans=False):
            k += 1
        if k >= 70:
            break


PEAK_R = (105.0, 90.0, 120.0)        # half the footprint: the radius of the mountain with its satellites


def peaks(P, ctx):
    """Storm mountains 60-260 m from the road, around the lap and inside its loop (no collision): the horizon the cubemap sky sits behind. Each is scaled so its foot stays clear of the road."""
    rnd = random.Random(7)
    k = 0
    for px, pz, d in band(P, 60.0, 260.0, 70.0, 22.0, 3):
        i = k % 3
        s = min(1.5, (d - 8.0) / PEAK_R[i])
        if s < .4:
            continue
        s *= .85 + .15 * rnd.random()
        if P.put('peak', PEAKS[i], px, pz, rnd.uniform(0, math.tau), 0.0, [s, s, s], spans=False):
            k += 1
