"""RIOT CROWDS: animated terraces of punks, leather and neon, flares and phones in the air, where the Razorline Riot already has a crowd or a spectacle: the finale straight, the
driftwall ring's infield and the Catwalk Cut loop. They bob on the beat (the grandstands of the arena and Knife Alley keep their own static crowd). Spots are given by zone and
metres from the road; a spot without room is skipped by the Placer."""
import math
from layout_features import at
from layout_props import face_yaw
from track_geometry import main_distance
from tracks.iron_chorus_dress import along as stations_between


def behind_the_barrier(P, node, lateral, along):
    """The whole terrace (16.4 m by 4.8 m), not only its centre, stays behind the barrier line (G09: crowd_4 reached 0.9 m onto the road at the Catwalk Cut mouth)."""
    x, z, heading = at(P.nodes, node, along, lateral)
    yaw = face_yaw(heading, lateral, 'road')
    s, c = math.sin(yaw), math.cos(yaw)
    return all(main_distance(P.track, x + c * lx + s * lz, z - s * lx + c * lz) >= P.track['shoulder'] for lx in [i - 8.0 for i in range(17)] for lz in (-2.4, 2.4))


def terrace(P, node, side, variant, along=0.0, reaches=(5.0, 11.0, 18.0, 26.0)):
    for reach in reaches:
        x, z, _ = at(P.nodes, node, along, side * (P.edge(node) + reach))
        if not P.free(x, z, math.hypot(16.4, 3.8) / 2 * .75, False, 1.9):          # the same centre test as Placer.spot
            continue
        # the place nearest to the wanted one (slid along the road, a little further back) where the whole terrace is behind the barrier
        for slide, back in sorted(((a, b) for a in range(-12, 13) for b in range(7)), key=lambda c: (abs(c[0]) + c[1], c[1], c[0])):
            lateral = side * (P.edge(node) + reach + back)
            if behind_the_barrier(P, node, lateral, along + slide) and P.spot_at_node('crowd', 'crowd-riot-' + variant, node, lateral, along=along + slide, face='road', ground=True, y=0.0):
                return True
    return False


LIMIT = 4                        # the model-component budget of this track (134 life entries and 19 chunks of 256) leaves room for a few terraces


def crowds(P, ctx):
    k = 0
    for zone, pitch, first in (('finale', 52.0, 14.0), ('detour', 40.0, 10.0), ('ring', 64.0, 20.0)):
        lo, hi = ctx.zone(zone)
        for node in stations_between(ctx, lo + int(first / 5), hi - 2, pitch):
            for side in (1, -1):
                if k < LIMIT and terrace(P, node, side, 'ab'[(k + (side > 0)) % 2]):
                    k += 1
