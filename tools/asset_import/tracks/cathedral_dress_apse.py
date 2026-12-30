"""GRAND APSE: the road sweeps a half circle (a left-hand turn in the game: the centre lies on the left, the outside on the right) around the apse. Everything the driver is meant to see sits where the chase camera
looks: the apse wall of stained-glass bays stands on the OUTSIDE of the bend, so its lancets sweep past like the arcades of the nave and ends in a ruin shortly after the apex, and the winged
guardian stands on the sight line from the apex of the sweep, 200 m ahead, facing the road (the wall must not stand between the road and the statue). The inside of the bend is a ruined choir: a reflecting pool, broken piers and braziers.
The centre and radius come from the lap itself (the first and last node of the arc are opposite ends of its diameter), so retuning the sweep moves the apse with it."""
import math
from tracks.cathedral_dress import flame


def centre(ctx):
    m = ctx.marks
    a, b = ctx.nodes[m['transept_end'] + 3], ctx.nodes[m['apse_end'] - 1]
    return (a['x'] + b['x']) / 2, (a['z'] + b['z']) / 2, math.hypot(a['x'] - b['x'], a['z'] - b['z']) / 2


WALL_R = 132.0                   # radius of the apse wall bays on the outside of the bend (road edge at R + 12)
BAY_STEP = 11.0                  # degrees between two bays (25.3 m apart for 24.4 m bays)
BAY_COUNT = 15
BAY_LAST = -8.0                  # the wall ends here (degrees from north, towards the exit): from the apex on the apse is a ruin and the sight line to the statue is open
PIER_R = 70.0                    # broken piers inside the bend
RUIN_R = 128.0                   # the broken end of the wall: low piers where the bays stop (south of the sight line to the statue)
STATUE_AHEAD = 205.0             # metres east of the apex, on the sight line of the sweep
STATUE_SCALE = 1.6
STAGE_R = 62.0                   # the choir stage stands inside the bend at the apex, front towards the road (22 m from the road edge: more than a road width)
NICHE_DEGREES = (-38.0, -28.0, 28.0, 38.0)   # speaker niches on the same ring, either side of the stage
NICHE_SCALE = 1.3


def stage(P, cx, cz):
    """C03-T03: the choir stage (`cath-choir-stage`: stone deck with steps, three gothic niches with speaker stacks and stained-glass heads, a choir-gallery arcade with a crenellated parapet, an iron lighting
    traverse with candle-gold lenses) and four freestanding speaker niches. Props only: nothing stands on or beside the road, so none carries a collider. The stage is placed before the piers, which keep out of its footprint."""
    P.put('choir_stage', 'cath-choir-stage', cx, cz + STAGE_R, 0.0, y=0)
    for k, deg in enumerate(NICHE_DEGREES):
        a = math.radians(deg)
        P.put('speaker_niche', 'cath-speaker-niche', cx + STAGE_R * math.sin(a), cz + STAGE_R * math.cos(a), a, y=0, scale=[NICHE_SCALE] * 3)


def apse(P, ctx):
    cx, cz, R = centre(ctx)
    cz -= 6.0
    # the guardian faces the road (west): the driver meets its front from the apex on
    P.put('apse_statue', 'cath-statue', cx + STATUE_AHEAD, cz + R + 12.0, -math.pi / 2, y=0, scale=[STATUE_SCALE] * 3, claim=True)
    stage(P, cx, cz)
    variants = ('cath-apse-bay-a', 'cath-apse-bay-b', 'cath-apse-bay-a', 'cath-apse-bay-c')
    for k in range(BAY_COUNT):
        deg = (k - (BAY_COUNT - 1) / 2) * BAY_STEP
        if deg > BAY_LAST:
            break
        a = math.radians(deg)
        P.put('apse_bay', variants[k % len(variants)], cx + WALL_R * math.sin(a), cz + WALL_R * math.cos(a), math.pi + a, y=0)
    # the choir: a reflecting pool in the middle of the bend and broken piers around it, braziers at the pool's edge
    P.put('apse_pool', 'cath-water-a', cx, cz, 0.0, y=0.0)
    for k in range(10):
        a = math.radians(k * 36.0 + 12.0)
        P.put('apse_pier', ('cath-ruin-pier-b', 'cath-ruin-pier-c')[k % 2], cx + PIER_R * math.sin(a), cz + PIER_R * math.cos(a), a * 1.7, y=0)
    for k, deg in enumerate((-3.0, 7.0)):
        a = math.radians(deg)
        P.put('apse_ruin', ('cath-ruin-pier-c', 'cath-ruin-pier-b')[k], cx + RUIN_R * math.sin(a), cz + RUIN_R * math.cos(a), a * 1.7, y=0)
    for k in range(6):
        a = math.radians(k * 60.0 + 30.0)
        item = P.put('apse_brazier', 'cath-brazier', cx + 24.0 * math.sin(a), cz + 24.0 * math.cos(a), a + math.pi, y=0)
        flame(P, item, 3.1, 1.2)
