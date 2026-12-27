"""THE TWIN DRAGON STAGE (Sprint 6 F05-T03): the one hero setpiece of the Frostfire Run. A longship lies across a block of ice and a field of basalt columns like a bridge; its hull is the stage, its bow
and stern grow into two dragon necks, ice on the driver's left and basalt with ember seams on the right, and the two heads face each other over the split sail: the show arch. Between the necks hangs a
lighting truss that carries the sail (snowflake and flame), in front stand two speaker stacks, crystal and basalt, and two war drums.

The site is measured (docs/worlds/frostfire-run.md, "The Twin Dragon Stage"): straight ahead of the start straight, framed by the war horns at its end, where the picture had no landmark; the Split Rune
Pass scored higher but the stage would have stood in front of the grand icefall, the Maw and the volcanoes. It stands on the snow field at least a road width beyond the edge of the road, so it has no
collider. Static and baked into the chunks: no life entry, no flicker, no music. No letters, no runes, no crosses; the shields are plain discs.
"""
import math
from layout_features import at

AHEAD, LEFT, TURN, SCALE = 143.0, 12.0, -18.0, 1.4              # metres straight on and to the left of the last node before the bend, degrees added to "facing back", size
HALF = (28.0, 11.0)                                             # half width and half depth of the module (56.2 x 37.3 x 16.8 m)
FILLER, RESERVE = ('pine', 'fang_crystal', 'icefall', 'wall_frost'), 4.0     # what makes room, and how many metres round the footprint
VIEW = 40.0                                                     # metres in front of the stage without a tree, an icefall, a crystal or a cliff
FROST, EMBER = [.42, .76, 1], [1, .46, .18]


def site(ctx):
    """(x, z, yaw) of the stage: straight ahead of the start straight, the front turned to the oncoming field."""
    x, z, heading = at(ctx.nodes, ctx.marks['start_end'] - 1, AHEAD, LEFT)
    return x, z, heading + math.pi + math.radians(TURN)


def world(ctx, side, front):
    """Plan position of a point in the stage's own frame: metres to the driver's right of its middle, metres toward the road (before SCALE)."""
    x, z, yaw = site(ctx)
    c, s = math.cos(yaw), math.sin(yaw)
    side, front = side * SCALE, front * SCALE
    return x + side * c + front * s, z - side * s + front * c


def stage(P, ctx):
    """Last of all: the filler rules draw from seeded streams, so a claim made before them would move rocks and trees on the whole track. The few pieces on the site give way instead."""
    x, z, yaw = site(ctx)
    c, s = math.cos(yaw), math.sin(yaw)

    def in_the_way(item):
        if not item['id'].startswith(FILLER):
            return False
        dx, dz = item['position']['x'] - x, item['position']['z'] - z
        side, front = dx * c - dz * s, dx * s + dz * c
        reach = RESERVE + (14.0 if item['id'].startswith('wall') else 0.0)      # a cliff is 34 m wide
        return abs(side) < HALF[0] * SCALE + reach and -HALF[1] * SCALE - reach < front < VIEW
    P.items[:] = [item for item in P.items if not in_the_way(item)]
    P.put('dragon_stage', 'ff-dragon-stage', x, z, yaw, 0.0, [SCALE] * 3, spans=True)


def stage_pools(P, ctx):
    """One steady light in front of each half, low priority: they never take a slot from a sign, a gate or a warning (F05_T03_evidence/light_slots.py)."""
    out = []
    for side, color in ((-13.0, FROST), (13.0, EMBER)):
        x, z = world(ctx, side, 13.0)
        out.append(dict(position=[round(x, 2), 20.0, round(z, 2)], color=color, radius=24, intensity=1.5, priority=1.2))
    return out
