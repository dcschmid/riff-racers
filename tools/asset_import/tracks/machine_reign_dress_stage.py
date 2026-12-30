"""THE FORGE STAGE (Sprint 6 T04-T03): the one hero setpiece of the Forge Drop. A war hammer stands on its handle in the valley straight ahead of the descent: the head is the roof of a concert stage, the
handle its back wall, with speaker walls, a box truss with lamps and an anvil as drum riser. A shield arch over a fan platform stands on either side, a storm coil behind each arch.

The site is measured, not guessed (docs/worlds/machine-reign.md, "The Forge Stage"): from the chase camera it is in full view, close to the middle of the picture, for 195 m of road that had no
landmark and no decision. Everything stands on the valley floor (the road is 12-30 m up), at least a road width beyond the edge of the road, so nothing here has a collider. Static and baked into the
chunks: no life entry, no flicker, no music. The gold is the forge, the blue the storm, as on the masts. One hammer only: two crossed hammers are the sign of a far-right group. The shields are kites
without a bolt, the ornaments plain shapes, never letters or runes.
"""
import math
from layout_features import at
from layout_props import SIZE

DROP_NODE, AHEAD, LEFT, TURN, SCALE = 10, 177.0, 11.0, 15.0, 1.2     # nodes after `drop_start`; metres ahead and to the left of it (the descent still bends there), degrees added to "facing back"; size of the group
# (module, metres to the driver's right of the middle, metres toward the road, degrees turned), all in the stage's own frame before SCALE
# The coils stand behind the arches: beside them the right one hid the tunnel portal across the valley from the whole descent (T04_T03_evidence/followup/portal_free.py).
GROUP = (('tf-forge-stage', 0.0, 0.0, 0.0), ('tf-shield-arch', -30.0, -3.0, 10.0), ('tf-shield-arch', 30.0, -3.0, -10.0), ('tf-storm-coil', -39.0, -18.0, 0.0), ('tf-storm-coil', 39.0, -18.0, 0.0))
FILLER, RESERVE = ('spire', 'rock_pillar'), 9.0                 # what makes room, and how many metres round the footprint of a module it has to


def site(ctx):
    """(x, z, yaw) of the stage: straight ahead of the descent, the front turned to the oncoming driver."""
    x, z, heading = at(ctx.nodes, ctx.marks['drop_start'] + DROP_NODE, AHEAD, LEFT)
    return x, z, heading + math.pi + math.radians(TURN)


def stage(P, ctx):
    """Last of all: the filler rules draw from seeded streams, so a claim made before them would move rocks and far buildings on the whole track. The few rock needles on the site give way instead."""
    x, z, yaw = site(ctx)
    c, s = math.cos(yaw), math.sin(yaw)
    for asset, side, front, turn in GROUP:
        side, front = side * SCALE, front * SCALE
        px, pz = x + side * c + front * s, z - side * s + front * c
        reach = max(SIZE[asset]) / 2 * SCALE + RESERVE
        P.items[:] = [i for i in P.items if not (i['id'].startswith(FILLER) and math.hypot(i['position']['x'] - px, i['position']['z'] - pz) < reach)]
        P.put('forge_stage' if asset == 'tf-forge-stage' else asset[3:].replace('-', '_'), asset, px, pz, yaw + math.radians(turn), 0.0, [SCALE] * 3, spans=True)
