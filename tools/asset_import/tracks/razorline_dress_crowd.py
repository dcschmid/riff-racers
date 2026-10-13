"""RIOT CROWDS: animated terraces of punks, leather and neon, flares and phones in the air, where the Razorline Riot already has a crowd or a spectacle: the finale straight, the
driftwall ring's infield and the Catwalk Cut loop. They bob on the beat (the grandstands of the arena and Knife Alley keep their own static crowd). Spots are given by zone and
metres from the road; a spot without room is skipped by the Placer."""
from tracks.iron_chorus_dress import along as stations_between


def terrace(P, node, side, variant, along=0.0, reaches=(5.0, 11.0, 18.0, 26.0)):
    for reach in reaches:
        if P.spot_at_node('crowd', 'crowd-riot-' + variant, node, side * (P.edge(node) + reach), along=along, face='road', ground=True, y=0.0):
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
