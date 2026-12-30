"""CATHEDRAL CIRCUIT pit lane: the Sacristy Service Lane beside the nave straight, as data (infrastructure for later pit stops).

The lane leaves the racing line on the Final Nave run (`PIT['entry_before']` m before the knife chicane), loops OUTSIDE the last right-hander through the old sacristy
passage, runs parallel to the nave straight on its west side (twelve service bays under the arcade) and merges into the left edge of the straight only after the grid, past the
start sector (`merge_start` / `merge_end`).

The bay row grows towards the loop, not towards the merge: the nave straight climbs from the finish line on, the lane is flat, and a later merge would meet the road at a step.

It is deliberately not a route: routes never straddle a checkpoint gate, a pit lane has to. The lane crosses the planes of the gates it passes
instead, so those gates carry a lateral `span` that covers the lane (`pit_data.gate_spans`); the racing line and the lane share
the checkpoints, there is no second finish line and no way to count a lap twice. The outside loop makes the lane longer than the racing line
(`PIT['min_ratio']` is a validator rule), so the lane can never be the shortcut. Everything is derived from the lap: retuning the finale moves the lane.

Centre line = layout_path.Path nodes {x, z, speed, left, right}: `left` / `right` are the drivable metres on each side of the centre line (the
apron in front of the bays widens `left`). The same polyline is the future AI pit line.
"""
import math
from layout_path import Path
from pit_data import funnel_in, funnel_out, lane_extents, merge

PIT = dict(id='cathedral_pit', entry_before=90.0, lane=8.0, offset=26.2, apron=5.2, wall=.9, stop=6.0, stop_depth=3.8,
           radius=40.0, loop=36.0, south=-139.0, diversion=24.0,
           bays=12, pitch=10.0, first_bay=-100.0, merge_start=20.0, merge_end=94.0, merge_radius=50.0, merge_lateral=-4.0,
           flare=(7.0, 6.0, 5.2, 4.6), min_ratio=1.1,
           taper=(16.0, 12.0), taper_step=1.5)      # the apron opens before bay 01 and closes behind bay 12 in a funnel (pit_data.lane_extents), no 90-degree step
SPEEDS = dict(entry=19.0, lane=15.0, bay=12.5, merge=16.0, exit=21.0)
STEP = 4.0


def entry_node(ctx):
    """The lane leaves the racing line this far before the finale chicane: early enough to read the mouth after the Bell Tower landing and the south-east corner."""
    return ctx.node_before(ctx.marks['finale_chicane'], PIT['entry_before'])


def heading_deg(ctx, node):
    x, z, yaw = ctx.frame(node)
    return x, z, math.degrees(yaw)


def new_path(x, z, h):
    p = Path(x, z, h, 'pit')
    p.start(width=PIT['lane'], speed=SPEEDS['entry'])
    return p


def diversion(x, z, h0, a1):
    """Left arc a1, straight s1, right arc a2 that ends heading west (-90 deg) at z = PIT['south']; s1 is solved by bisection."""
    R, w = PIT['radius'], PIT['lane']
    a2 = a1 - (h0 + 90.0)

    def run(s1):
        p = new_path(x, z, h0)
        p.arc(-a1, R, w, SPEEDS['entry'], step=STEP)
        p.straight(s1, w, SPEEDS['lane'], step=STEP)
        p.arc(a2, R, w, SPEEDS['lane'], step=STEP)
        return p
    lo, hi = 0.0, 400.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if run(mid).z > PIT['south'] else (lo, mid)
    return a2, (lo + hi) / 2


def centreline(ctx):
    """The lane as Path nodes (first node on the racing line), with `left` / `right` extents and the named s positions."""
    c = PIT
    x0, z0, h0 = heading_deg(ctx, entry_node(ctx))
    a2, s1 = diversion(x0, z0, h0, c['diversion'])
    lane_x = -c['offset']
    x_loop = lane_x + c['loop']                       # the 90-degree loop starts here, heading west, and ends on the lane axis heading north
    p = new_path(x0, z0, h0)
    w = c['lane']
    p.arc(-c['diversion'], c['radius'], w, SPEEDS['entry'], step=STEP)
    p.straight(s1, w, SPEEDS['lane'], step=STEP)
    p.arc(a2, c['radius'], w, SPEEDS['lane'], step=STEP)
    p.mark('diversion_end')
    p.straight(p.x - x_loop, w, SPEEDS['lane'], step=STEP)
    bay0, bay1 = c['first_bay'], c['first_bay'] + c['bays'] * c['pitch']
    funnel_in(p, 90.0, c['loop'], SPEEDS['lane'], c, STEP, bay0 - c['south'] - c['loop'])      # the entry funnel begins on the last of the loop
    p.mark('loop_end')
    p.straight(bay0 - p.z, w, SPEEDS['lane'], step=c['taper_step'])
    p.mark('bays_start')
    p.straight(bay1 - bay0, w, SPEEDS['bay'], step=c['pitch'] / 2)
    p.mark('bays_end')
    gap = c['merge_start'] - bay1
    if gap > .1:
        p.straight(gap, w, SPEEDS['merge'], step=c['taper_step'])
    p.mark('merge_start')
    shift = -c['offset'] - c['merge_lateral']
    angle, s3 = merge(c['merge_end'] - c['merge_start'], -shift, c['merge_radius'])
    funnel_out(p, angle, c['merge_radius'], SPEEDS['merge'], c, STEP, gap)                    # the exit funnel reaches into the merge arc
    p.straight(s3, w, SPEEDS['merge'], step=STEP)
    p.arc(-angle, c['merge_radius'], w, (SPEEDS['merge'], SPEEDS['exit']), step=STEP)
    p.mark('exit')
    return p


def extents(ctx, path):
    """Drivable metres left / right of the centre line per node (pit_data.lane_extents): the flared mouth, the apron in front of the garages and its two funnels."""
    return lane_extents(path, PIT)
