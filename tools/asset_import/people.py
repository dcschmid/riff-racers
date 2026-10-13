"""Track staff shared by the generated tracks: marshal posts at the outside of corner exits.

A post is a small platform with two marshals and a flag (module `marshal-post-a`) that stands behind the barrier, facing the road, only where the road is at ground level (a post on
a raised deck would hang in the air). Spots come from the lap (bends measured per 4.8 m of road), never from hand coordinates, and a spot without room is skipped by the Placer.
"""
import math
from layout_props import SIZE, turn_at

SIZE.update({'marshal-post-a': (3.4, 2.0)})
GROUND_LIMIT = 1.6               # a road higher than this above the terrain gets no post


def seg_length(nodes, i):
    a, b = nodes[i - 1], nodes[i % len(nodes)]
    return math.hypot(b['x'] - a['x'], b['z'] - a['z']) or 4.8


def rate(nodes, i):
    return turn_at(nodes, i) * 4.8 / seg_length(nodes, i)


def corner_posts(P, ctx, count=6, gap=160.0, avoid=()):
    """Marshal posts at the exit of the sharpest bends on ground-level road: outside of the bend, a quarter of the way out of it. `avoid` is a list of (lo, hi) node ranges."""
    nodes, n = ctx.nodes, len(ctx.nodes)
    bends, node = [], 2
    while node < n - 2:
        t = rate(nodes, node)
        if abs(t) > .05:
            run = [node]
            while node + 1 < n - 2 and rate(nodes, node + 1) * t > 0 and abs(rate(nodes, node + 1)) > .035:
                node += 1
                run.append(node)
            total = abs(sum(rate(nodes, i) for i in run))
            if total > .6:
                bends.append((total, run, 1 if t > 0 else -1))
        node += 1
    placed = []
    for total, run, sign in sorted(bends, reverse=True):
        exit_node = run[min(len(run) - 1, int(len(run) * .8))]
        if any(lo <= exit_node <= hi for lo, hi in avoid) or P.node_y(exit_node) > GROUND_LIMIT:
            continue
        x, z = nodes[exit_node - 1]['x'], nodes[exit_node - 1]['z']
        if any(math.hypot(x - px, z - pz) < gap for px, pz in placed):
            continue
        side = -sign                                            # the outside of the bend
        item = P.at_node('marshal_post', 'marshal-post-a', exit_node, side * (P.edge(exit_node) + 2.4), face='road', ground=True, y=0.0)
        if item:
            placed.append((x, z))
            if len(placed) >= count:
                break
    return placed
