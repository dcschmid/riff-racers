"""FAR FIELD and ROAD SIGNS: a ring of ruined towers, broken naves and spire clusters 90-190 m outside the road, so the horizon has real parallax and lit windows
(the cubemap supplies the depth behind them), and the stone chevron boards on the outside of every tight corner."""
import math
from layout_features import at
from layout_props import turn_at
from track_geometry import main_distance

FAR = ('cath-far-tower-a', 'cath-far-nave-a', 'cath-far-spire', 'cath-far-tower-b', 'cath-far-nave-b', 'cath-far-spire')
STEPS = 30


def far_ring(P, ctx):
    nodes = ctx.nodes
    cx = sum(n['x'] for n in nodes) / len(nodes)
    cz = sum(n['z'] for n in nodes) / len(nodes)
    placed = 0
    for k in range(STEPS):
        a = k * math.tau / STEPS + .11
        dx, dz = math.sin(a), math.cos(a)
        reach = max((n['x'] - cx) * dx + (n['z'] - cz) * dz for n in nodes)
        for extra in (120.0, 150.0, 185.0):
            x, z = cx + dx * (reach + extra), cz + dz * (reach + extra)
            if main_distance(P.track, x, z) < 90.0:
                continue
            if P.put('far', FAR[(k * 5 + k // 2) % len(FAR)], x, z, a + math.pi + ((k % 5) - 2) * .12, y=0.0, spans=False, claim=True):
                placed += 1
                break


def seg_length(nodes, i):
    a, b = nodes[i - 1], nodes[i % len(nodes)]
    return math.hypot(b['x'] - a['x'], b['z'] - a['z']) or 4.8


def rate(nodes, i):
    """Heading change at node i per 4.8 m of road (the step the thresholds below were tuned for): a coarser node step must not turn a gentle sweep into a tight corner."""
    return turn_at(nodes, i) * 4.8 / seg_length(nodes, i)


def chevrons(P, ctx):
    nodes, n = ctx.nodes, len(ctx.nodes)
    node = 2
    while node < n - 2:
        t = rate(nodes, node)
        if abs(t) > .075:
            run = [node]
            while node + 1 < n - 2 and rate(nodes, node + 1) * t > 0 and abs(rate(nodes, node + 1)) > .05:
                node += 1
                run.append(node)
            total = abs(sum(rate(nodes, i) for i in run))
            if total > .5 and sum(seg_length(nodes, i) for i in run) >= 19.0:
                name = 'cath-chevron-r' if t > 0 else 'cath-chevron-l'
                side = -1 if t > 0 else 1                       # the outside of the bend
                for frac in (.3, .7):
                    i = run[int(len(run) * frac)]
                    P.at_node('chevron', name, i, side * (P.edge(i) + 2.2), face='road')
        node += 1
