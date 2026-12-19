"""ROAD FURNITURE: bend boards, torch posts, rune posts, the route boards at every fork and the beacons at the mouths of the three alternative routes."""
import math
from layout_features import at
from layout_props import turn_at
from tracks.frostfire_run_dress import stations, heat, flame, walk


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
        if abs(t) > .07:
            run = [node]
            while node + 1 < n - 2 and rate(nodes, node + 1) * t > 0 and abs(rate(nodes, node + 1)) > .05:
                node += 1
                run.append(node)
            total = abs(sum(rate(nodes, i) for i in run))
            if total > .6 and sum(seg_length(nodes, i) for i in run) >= 20.0:
                name = 'ff-chevron-r' if t > 0 else 'ff-chevron-l'
                side = -1 if t > 0 else 1                       # the outside of the bend
                for frac in (.3, .7):
                    i = run[int(len(run) * frac)]
                    P.at_node('chevron', name, i, side * (P.edge(i) + 2.6), face='road')
        node += 1


def torches(P, ctx):
    """Torch posts along the fast stretches (their arms reach over the barrier): the grid straight, the descent, the Frozen Fang and the Rift run-up."""
    for zone, pitch in (('start', 40.0), ('pit', 40.0), ('valhalla', 44.0), ('fang', 46.0), ('rift', 52.0), ('maw', 40.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 2)):
            side = 1 if k % 2 == 0 else -1
            if zone in ('start', 'pit') and abs(P.nodes[node - 1]['x']) < 1 and -140 < P.nodes[node - 1]['z'] < 200 and side < 0:
                continue                                          # the pit lane stands there: its own floodlight masts light it
            item = P.at_node('torch', 'ff-torch-post', node, side * (P.edge(node) + .9), along=along, face='road', spans=True)
            if item is not None and heat(ctx, node) > .5 and k % 2 == 0:                 # every second fire torch throws sparks (the model-component budget of the race collection is the limit)
                P.sparks.append((item['position']['x'], item['position']['y'] + 7.7, item['position']['z']))


def runes(P, ctx):
    """Rune posts in pairs every 36 m: frost-blue in the cold sections, ember-orange in the fire."""
    for zone, pitch in (('fang', 36.0), ('split', 40.0), ('maw', 36.0), ('rift', 40.0), ('collapse', 38.0), ('valhalla', 42.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo + 1, hi - 1, pitch, first=pitch / 3)):
            name = 'ff-rune-post-b' if heat(ctx, node) > .55 else 'ff-rune-post-a'
            for side in (1, -1):
                P.at_node('rune_post', name, node, side * (P.edge(node) + 2.3), along=along, face='road')


def ice_signs(P, ctx):
    """A warning triangle with a snowflake on both sides, about 45 m before every frost zone: the ice on the road is hard to tell from the asphalt (docs/visibility.md).
    A sign keeps its distance from the warning lamps and the tall posts, so it neither hides one nor stands inside one."""
    posts = []
    for i in P.items + P.hardware:                              # landmarks carry {x,y,z}, the hazard hardware (life entries) a list
        if any(k in i['asset'] for k in ('beacon', 'torch', 'banner', 'rune', 'chevron', 'sign')):
            q = i['position']
            x, z = (q[0], q[2]) if isinstance(q, list) else (q['x'], q['z'])
            posts.append((x, z, 6.0 if 'beacon' in i['asset'] else 4.0))
    for zone in P.track['grip_zones']:
        node = ctx.node_before(zone['from'], 45.0)
        for along in (0.0, 4.0, -4.0, 8.0, -8.0, 12.0):
            spots = [at(ctx.nodes, node, along, side * (P.edge(node) + 2.6))[:2] for side in (-1, 1)]
            if all(math.hypot(x - px, z - pz) >= gap for x, z in spots for px, pz, gap in posts):
                break
        else:
            raise AssertionError(f"no clear spot for the ice signs of {zone['id']}")
        for side in (-1, 1):
            P.at_node('sign_ice', 'ff-sign-ice', node, side * (P.edge(node) + 2.6), along=along, face='back', spans=True)


def mouths(P, ctx):
    """The route boards 56 m before each fork (HIGH ROAD and LOW ROAD at the Split) and the beacons at the mouths."""
    m = ctx.marks
    node = ctx.node_before(m['split_entry'], 56.0)
    P.at_node('sign_high', 'ff-sign-high', node, P.edge(node) + 3.4, face='back', spans=True)
    P.at_node('sign_low', 'ff-sign-low', node, -(P.edge(node) + 3.4), face='back', spans=True)
    node = ctx.node_before(m['leap_entry'], 62.0)
    P.at_node('sign_leap', 'ff-sign-leap', node, -(P.edge(node) + 3.4), face='back', spans=True)
    node = ctx.node_before(m['glacier_entry'], 46.0)
    P.at_node('sign_glacier', 'ff-sign-glacier', node, -(P.edge(node) + 3.4), face='back', spans=True)
    for key in ('split_entry', 'leap_entry', 'glacier_entry'):
        node = m[key]
        for side in (-1, 1):
            P.at_node('beacon', 'ff-beacon', node, side * (P.edge(node) - .2), face='road', spans=True)


def pennants(P, ctx):
    """Pennant strings across the road (poles beyond the barriers, 11-13 m above the road) on the event stretches: the grid, the Maw approach, the Rift run-up, the summit and the descent."""
    m = ctx.marks
    spots = [(1, 100.0), (1, 175.0), (ctx.node_before(1, 70.0), 0.0), (ctx.node_before(1, 110.0), 0.0), (m['fang_start'], 40.0), (ctx.node_before(m['maw_entry'], 96.0), 0.0),
             (ctx.node_before(m['leap_entry'], 100.0), 0.0), (m['summit'], 6.0)]
    lo, hi = ctx.zone('valhalla')
    spots += [(node, along) for node, along in stations(ctx, m['summit'] + 8, hi - 4, 88.0, first=60.0)]
    for k, (node, along) in enumerate(spots):
        n, a = (node, along) if along == 0.0 or node != 1 else walk(ctx, 1, along)
        if node != 1 and along:
            n, a = walk(ctx, node, along)
        P.at_node('pennants', 'ff-pennant-line', n, 0.0, along=a, face='forward', spans=True)


def road(P, ctx):
    chevrons(P, ctx)
    pennants(P, ctx)
    torches(P, ctx)
    runes(P, ctx)
    mouths(P, ctx)
