"""THE THREE ROUTES: the HIGH ROAD (portals, posts and timber trestles under the ledge), the HELLFIRE LEAP (the lava arch, torches at the lip, landing lights, piers and the stands on the
canyon rim) and the GLACIER CUT (the ice gate and the walls of the crevasse). Everything is placed from the route polylines of `track['shortcuts']`, which `frostfire_run_cuts.py` wrote, so a retune
of the routes moves the dressing with them."""
import math
from layout_props import SIZE
from track_geometry import main_distance
from tracks import frostfire_run_cuts as cuts


def route(P, rid):
    return next(r for r in P.track['shortcuts'] if r['id'] == rid)


def length(r):
    return sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(r['points'], r['points'][1:]))


def on_route(r, s):
    """(x, z, y, yaw, air) at arclength `s` along the route polyline."""
    pts = r['points']
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if s <= seg or b is pts[-1]:
            u = max(0.0, min(1.0, s / seg)) if seg else 0.0
            return (a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u,
                    math.atan2(b['x'] - a['x'], b['z'] - a['z']), bool(a.get('air')))
        s -= seg
    return pts[-1]['x'], pts[-1]['z'], pts[-1].get('y', 0), 0.0, False


def side(x, z, yaw, lateral):
    return x + math.cos(yaw) * lateral, z - math.sin(yaw) * lateral


def clear_of_road(P, x, z, margin=2.0):
    return main_distance(P.track, x, z) >= margin


def first_clear(P, r, lo, hi, half, step=2.0, margin=2.5):
    """First chord position in [lo, hi] where both ends of a `half` wide gate stand clear of the main road; falls back to `hi`."""
    s = lo
    while s <= hi:
        x, z, y, yaw, air = on_route(r, s)
        if all(clear_of_road(P, *side(x, z, yaw, v), margin) for v in (-half, half)):
            return s
        s += step
    return hi


def last_clear(P, r, lo, hi, half, step=2.0, margin=2.5):
    """Last chord position in [lo, hi] (searching down from hi) where both ends of a `half` wide gate stand clear of the main road; None when there is none."""
    s = hi
    while s >= lo:
        x, z, y, yaw, air = on_route(r, s)
        if all(clear_of_road(P, *side(x, z, yaw, v), margin) for v in (-half, half)):
            return s
        s -= step
    return None


def high_road(P, ctx):
    r = route(P, 'high_road')
    L = length(r)
    # the portals: the mouth and the merge, facing the oncoming deck
    s_in = first_clear(P, r, 26.0, 70.0, 9.0)
    x, z, y, yaw, _ = on_route(r, s_in)
    P.put('high_portal', 'ff-high-portal', x, z, yaw + math.pi, y, spans=True)
    s_out = last_clear(P, r, L - 130.0, L - 30.0, 9.0)      # the merge portal stands where the legs are clear of the Low Road (the deck is flush with the road in the last 40 m)
    if s_out is not None:
        x, z, y, yaw, _ = on_route(r, s_out)
        P.put('high_portal', 'ff-high-portal', x, z, yaw + math.pi, y, spans=True)
    # lantern posts on both edges of the ledge, a timber trestle under it every 15 m
    s = 12.0
    k = 0
    while s < L - 10.0:
        x, z, y, yaw, air = on_route(r, s)
        if not air:
            for v in (-3.7, 3.7):
                px, pz = side(x, z, yaw, v)
                P.put('high_post', 'ff-high-post', px, pz, yaw, y, spans=True)
        s += 9.0
        k += 1
    s = 38.0
    while s < L - 36.0:
        x, z, y, yaw, air = on_route(r, s)
        if y > 4.2 and not air:
            P.put('trestle', 'ff-trestle', x, z, yaw, 0.0, [1.0, max(.3, (y - .45) / 10.9), 1.0], spans=True)
        s += 15.0
    m = ctx.marks
    # rune monoliths at the fork: the fork is the first thing the driver reads from afar
    for sgn, name in ((1, 'ff-rune-monolith-a'), (-1, 'ff-rune-monolith-a')):
        P.at_node('fork_monolith', name, m['split_entry'], sgn * (P.edge(m['split_entry']) + 8.0), along=-6.0, face='road', spans=True)
    node = ctx.node_after(m['split_exit'], 10)
    P.at_node('merge_monolith', 'ff-rune-monolith-a', node, P.edge(node) + 8.0, face='road', spans=True)


def hellfire(P, ctx):
    r = route(P, 'hellfire_leap')
    c = cuts.LEAP
    s = first_clear(P, r, 30.0, 64.0, 9.5)
    x, z, y, yaw, _ = on_route(r, s)
    gate = P.put('leap_gate', 'ff-leap-gate', x, z, yaw + math.pi, y, spans=True)
    if gate is not None:
        P.occupied.append((x, z, 14.0))
        for sg in (-1, 1):
            gx, gz = side(x, z, yaw, sg * 9.0)
            P.flames.append((gx, y + 15.5, gz, 2.6))
            P.sparks.append((gx, y + 18.0, gz))
    deck = r['points'][4]['y'] if False else None
    # torches at the lip, lights on the landing platform
    for s_, name in ((c['ramp'][0] - 2.0, 'ff-leap-torch'), (c['ramp'][1] + 1.0, 'ff-leap-torch'), (c['platform'][0] + 6.0, 'ff-landing-light'), (c['platform'][1] - 2.0, 'ff-landing-light')):
        x, z, y, yaw, _ = on_route(r, s_)
        yy = y if s_ < c['ramp'][1] else on_route(r, c['gap'][1] + 1.0)[2]
        for sg in (-1, 1):
            px, pz = side(x, z, yaw, sg * 4.6)
            item = P.put('leap_marker', name, px, pz, yaw, yy, spans=True)
            if item is not None and name == 'ff-leap-torch':
                P.flames.append((px, yy + 6.9, pz, 2.2))
    # piers under the climb and the landing platform (basalt, scaled to the deck height)
    for s_ in (46.0, 58.0, 114.0, 126.0):
        x, z, y, yaw, air = on_route(r, s_)
        if y > 3.0:
            P.put('leap_pier', 'ff-basalt-pillar-a', x, z, yaw, 0.0, [.55, max(.2, (y - .5) / 24.0), .55], spans=True)
    # the canyon rim: stands and viewing platforms on the outside of the chord, looking at the jump
    for s_, name in ((90.0, 'ff-stand-b'), (118.0, 'ff-platform-b')):
        x, z, y, yaw, _ = on_route(r, s_)
        px, pz = side(x, z, yaw, -17.0)
        base = ctx.nodes[ctx.marks['leap_entry'] - 1].get('y', 0)
        if clear_of_road(P, px, pz, 3.0):
            P.put('leap_bed', 'ff-basalt-pillar-b', px, pz, yaw, 0.0, [.7 if name == 'ff-stand-b' else .55, max(.2, (base - .4) / 24.0), .7 if name == 'ff-stand-b' else .55], spans=True)
            P.put('leap_crowd', name, px, pz, yaw + math.pi / 2, base, spans=True)
            P.occupied.append((px, pz, 14.0))


def glacier(P, ctx):
    r = route(P, 'glacier_cut')
    L = length(r)
    c = cuts.GLACIER
    s = first_clear(P, r, 24.0, 58.0, 6.6)
    x, z, y, yaw, _ = on_route(r, s)
    gate = P.put('glacier_gate', 'ff-glacier-gate', x, z, yaw + math.pi, y, spans=True)
    if gate is not None:
        P.occupied.append((x, z, 12.0))
    # the crevasse: ice walls with lava behind them on both sides of the corridor, crystal clusters in the mouths
    s = 30.0
    k = 0
    while s < L - 10.0:
        x, z, y, yaw, _ = on_route(r, s)
        for sg in (-1, 1):
            px, pz = side(x, z, yaw, sg * 10.0)
            P.put('crevasse', ('ff-iceglow-wall-a', 'ff-iceglow-wall-b')[k % 2], px, pz, yaw - sg * math.pi / 2 + (math.pi if False else 0.0), y, [.42, .5, 1.0], spans=True)
        s += 15.0
        k += 1
    for s_, name in ((8.0, 'ff-crystal-a'), (L - 8.0, 'ff-crystal-b'), (L * .5, 'ff-crystal-c')):
        x, z, y, yaw, _ = on_route(r, s_)
        for sg in (-1, 1):
            for reach in (3.4, 5.2, 7.0, 9.0, 12.0, 15.0):                    # the cluster stands beside the mouth, never in it: clear of the corridor walls and of the main road
                px, pz = side(x, z, yaw, sg * (c['width'] / 2 + reach))
                if clear_of_road(P, px, pz, max(SIZE.get(name, (8, 8))) / 2 + 1.0) and P.put('mouth_crystal', name, px, pz, yaw + sg * .8, y, spans=True):
                    break
