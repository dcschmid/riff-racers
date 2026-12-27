"""VIKING CROWDS AND FLAGS: where something happens on the Frostfire Run, a cheering terrace of clansfolk stands behind the barrier (animated on the beat), on a rock plinth where the
road is raised, and pennants snap in the mountain wind along the road. The spots are given in metres from a mark, so retuning the lap moves them with it; a spot without room is
skipped by the Placer."""
import people
from layout_features import at
from layout_path import total_length
from tracks.frostfire_run_dress import stations, walk
from tracks.frostfire_run_dress_set import plinth

# (mark, metres along the lap from the mark, side: +1 the driver's left / -1 right, crowd variant: a and c the frost camp on the left, b and d the fire camp on the right). None on the start straight: the grandstands of frostfire_run_dress_start.py fill that side.
SPOTS = (
    ('split_entry', -36.0, 1, 'a'), ('split_entry', -36.0, -1, 'b'), ('split_exit', 8.0, -1, 'd'),
    ('maw_entry', -64.0, -1, 'b'), ('maw_entry', -104.0, -1, 'd'),
    ('leap_entry', -80.0, 1, 'c'), ('leap_entry', -80.0, -1, 'd'), ('leap_exit', 40.0, 1, 'a'), ('leap_exit', 40.0, -1, 'b'),
    ('glacier_entry', -62.0, 1, 'c'), ('glacier_entry', -62.0, -1, 'd'),
    ('summit', -50.0, 1, 'a'), ('summit', -50.0, -1, 'b'), ('summit', 24.0, 1, 'c'), ('summit', 19.0, -1, 'd'),
    ('descent_end', -150.0, 1, 'a'), ('descent_end', -150.0, -1, 'b'), ('last_corner', -90.0, 1, 'c'), ('last_corner', -90.0, -1, 'd'),
)
OFFSET = 4.6                     # terrace centre beyond the barrier line


def crowds(P, ctx):
    m = ctx.marks
    lap = total_length(ctx.nodes)
    for mark, meters, side, variant in SPOTS:
        # along the LAP, also backwards: a straight line from the mark kept the height of the mark, so terraces before a climb stood 1.5 m too high and three beside the descent up to 12 m under the road (F05-T01)
        node, along = walk(ctx, m[mark], meters % lap)
        lateral = side * (P.edge(node) + OFFSET)
        ident = P.spot_at_node('crowd', 'crowd-ff-' + variant, node, lateral, along=along, face='road')
        if ident:
            _, _, _, y, _, yaw = P.spots[-1]
            x, z, _ = at(ctx.nodes, node, along, lateral + side * 1.0)
            plinth(P, x, z, y, 24.0, 9.0, yaw)                   # a raised road needs a footing under the terrace (a flat rock, nothing on the road level); its flat top ends behind the barrier


def staff(P, ctx):
    """Marshal posts at the exits of the sharpest bends at ground level (the start, the descent and the last corner)."""
    people.corner_posts(P, ctx, count=4)


def flags(P, ctx):
    """Pennants on timber poles at the barrier, the cloth pointing away from the road."""
    k = 0
    for zone, pitch in (('start', 70.0), ('fang', 76.0), ('split', 70.0), ('maw', 50.0), ('rift', 80.0), ('collapse', 80.0), ('valhalla', 84.0)):      # one pennant in four fewer than the first pass: the race collection holds 256 model components
        lo, hi = ctx.zone(zone)
        for node, along in stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2):
            side = 1 if k % 2 == 0 else -1
            P.flag_at_node('ff-flag-' + 'ab'[(k // 2) % 2], node, side * (P.edge(node) + 1.0), along=along, face='forward' if side > 0 else 'back')
            k += 1
