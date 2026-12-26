"""CUTLINE ALLEY dressing (R02-T05): container stacks line the service lane, the shortcut boards stand at the fork, one hot light each at the mouth and in the S.

Everything is a kit module that already exists (riot-container-stack, riot-shortcut-board, no new asset, no download). The lane walls themselves are generated (track_geometry.route_walls, 1.5 m steel
plates 0.35 m outside the 5.6 m lane); the stacks stand behind them where the layout rules leave room (2.5 m clear of the lane walls, clear of the barrier line of the loop), so the lane reads as a
slot between two container rows. The generated walls stay the physics.
"""
import math
from tracks import razorline_cutline as cutline

STACK_AT = (33.0, 47.0, 61.0)         # chord distance of the stack centres on both sides of the S
STACK_LATERAL = 8.6                   # centre of a stack from the lane centre line (walls at 3.15, +2.5 m clearance, +2.95 m half depth)
BOARDS_BACK = (3, 7)                  # shortcut boards stand this many nodes (4.8 m) ahead of the fork, on the outside of the ring sweeper


def dress_cutline(P, ctx):
    track = P.track
    _, _, heading, length = cutline.chord(ctx)
    for back in BOARDS_BACK:
        node = ctx.node_before(ctx.marks['cutline_entry'], back * 4.8)
        P.at_node('cutline_board', 'riot-shortcut-board', node, -(P.edge(node) + 3.2), face='road', spans=True)
    for k, s in enumerate(STACK_AT):
        for side in (-1, 1):
            x, z, h = cutline.frame(ctx, s, side * STACK_LATERAL)
            lx, lz, lh = cutline.frame(ctx, s)
            yaw = lh - side * math.pi / 2                        # the front faces the lane
            P.put('cutline_stack', 'riot-container-stack', x, z, yaw)
    # footprint claims (after the stacks, which they would block): random scenery keeps out of the mouths and the lane
    for s in range(0, int(length) + 1, 6):
        x, z, _ = cutline.frame(ctx, s)
        P.occupied.append((x, z, 8.0))


def light_pools(ctx):
    """Hot orange like the Catwalk, the lane is the shortcut: a pool over the mouth and one over the middle of the S."""
    out = []
    for s, y, radius, intensity, energy in ((8.0, 5.5, 14, 2.2, .45), (44.0, 5.0, 13, 2.3, .5)):
        x, z, _ = cutline.frame(ctx, s)
        out.append(dict(position=[round(x, 2), round(y, 2), round(z, 2)], color=[1, .40, .13], radius=radius, intensity=intensity,
                        priority=2.8, music=dict(energy=energy, pulse=.3)))
    return out
