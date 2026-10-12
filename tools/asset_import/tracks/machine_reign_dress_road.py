"""ROAD FURNITURE: bend boards, lamp posts, power pylons on the cliff tops, hazard beacons and warning boards at the shortcut mouths and the Hammer."""
import math
from layout_props import turn_at
from tracks.machine_reign_dress import stations


def seg_length(nodes, i):
    a, b = nodes[i - 1], nodes[i % len(nodes)]
    return math.hypot(b['x'] - a['x'], b['z'] - a['z']) or 4.8


def rate(nodes, i):
    """Heading change at node i per 4.8 m of road (the step the thresholds were tuned for): a coarse node step must not turn a gentle sweep into a tight corner."""
    return turn_at(nodes, i) * 4.8 / seg_length(nodes, i)


def chevrons(P, ctx):
    """Chevron boards on the outside of every tight bend: two per bend, at a third and two thirds."""
    nodes, n = ctx.nodes, len(ctx.nodes)
    node = 2
    while node < n - 2:
        t = rate(nodes, node)
        if abs(t) > .06:
            run = [node]
            while node + 1 < n - 2 and rate(nodes, node + 1) * t > 0 and abs(rate(nodes, node + 1)) > .04:
                node += 1
                run.append(node)
            total = abs(sum(rate(nodes, i) for i in run))
            if total > .55 and sum(seg_length(nodes, i) for i in run) >= 20.0:
                name = 'tf-chevron-r' if t > 0 else 'tf-chevron-l'
                side = -1 if t > 0 else 1                       # the outside of the bend
                for frac in (.3, .7):
                    i = run[int(len(run) * frac)]
                    P.at_node('chevron', name, i, side * (P.edge(i) + 2.6), face='road')
        node += 1


def lamps(P, ctx):
    """Industrial lamp posts along the fast stretches (their arms reach over the barrier): the start straight, the grid straight, the thunder run and the drop."""
    for zone, pitch in (('start', 40.0), ('pit', 40.0), ('thunder', 44.0), ('drop', 44.0), ('cliff', 52.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2)):
            if zone in ('start', 'pit') and abs(P.nodes[node - 1]['x']) < 1 and -140 < P.nodes[node - 1]['z'] < 200:
                continue                                          # the pit lane stands there: its own floodlight masts light it
            side = 1 if k % 2 == 0 else -1
            P.at_node('lamp', 'tf-lamp-post', node, side * (P.edge(node) + .9), along=along, face='forward' if side > 0 else 'back', spans=True)


def pylons(P, ctx):
    """Power pylons on the outer cliff tops, like a line crossing the mountain: the lightning rods the storm is aiming at."""
    for zone, pitch in (('climb', 70.0), ('bridge', 90.0), ('cliff', 80.0), ('drop', 90.0), ('thunder', 90.0), ('hammer', 100.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 3)):
            y = P.node_y(node, along)
            side = P.outside(node)
            P.at_node('pylon', 'tf-pylon', node, side * (P.edge(node) + 22.0 + (k % 2) * 14.0), along=along, face='forward', extra_yaw=k * .6, ground=True,
                      scale=[1.0, max(.7, (y + 14.0) / 34.0), 1.0])


def mouths(P, ctx):
    """Beacons and warning boards where a shortcut leaves the road, and the board before the Hammer."""
    m = ctx.marks
    for key in ('bridge_entry', 'furnace_entry', 'tunnel_entry'):
        node = m[key]
        for side in (-1, 1):
            P.at_node('beacon', 'tf-beacon', node, side * (P.edge(node) - .2), face='road', spans=True)
    P.at_node('sign_bridge', 'tf-sign-jump', ctx.node_before(m['bridge_entry'], 36.0), P.outside(m['bridge_entry'] - 3) * (P.edge(m['bridge_entry']) + 3.0), face='back')
    P.at_node('sign_hammer', 'tf-sign-jump', ctx.node_before(m['hammer_ramp'], 90.0), 1 * (P.edge(m['hammer_ramp']) + 3.0), face='back')


def road(P, ctx):
    chevrons(P, ctx)
    lamps(P, ctx)
    mouths(P, ctx)
