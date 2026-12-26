"""THUNDERFORGE pit lane: the Foundry Service Lane beside the start straight, as data (infrastructure for later pit stops).

The lane leaves the racing line on the grid straight `PIT['entry_before']` m before the first bay, swings out to the left of the straight (plan-left, the driver's right, where the
concept card has its garages), runs along the straight past twelve service bays and merges into the left edge of the straight again after the start sector. Garages on the
outer side, the pit wall in the pocket between the racing barrier and the lane.

It is deliberately not a route: routes never straddle a checkpoint gate, a pit lane has to. The lane crosses the planes of the gates it passes instead, so those gates carry a
lateral `span` that covers the lane (`pit_data.gate_spans`); the racing line and the lane share the checkpoints, there is no second finish line and no way to count a lap twice.
The two swings make the lane longer than the racing line (`PIT['min_ratio']` is a validator rule), so it can never be the shortcut. Everything is derived from the lap.

Centre line = layout_path.Path nodes {x, z, speed, left, right}: `left` / `right` are the drivable metres on each side of the centre line (the apron in front of the bays widens
`left`). The same polyline is the future AI pit line. Shared builder: tools/asset_import/pit_data.py.
"""
import math
from layout_path import Path
from pit_data import funnel_in, funnel_out, lane_extents, merge

# The shape of the lane is bound by the anti-shortcut rule of tools/validation/pitlane.py (the lane must be at least 110 % as long as the racing line it replaces): a shallower swing than this
# one (it was tried: 30 degrees on 75 m, 1.05) would make the pit lane a shortcut. What is gentle instead: the mouth is a long widening of the road (eight nodes, 9 m either side of the line
# narrowing to 4.8 m, so the lane begins as a second lane) and the lane merges back over 80 m on a 50 m radius (it was 74 m on 45 m; the lane ends two nodes behind the gate 3, ratio 1.12: a longer merge moved its end onto the gate and the lane no longer credited it).
PIT = dict(id='forge_pit', entry_before=70.0, lane=8.0, offset=44.0, apron=5.2, wall=.9, stop=6.0, stop_depth=3.8,
           radius=30.0, angle=58.0,
           bays=12, pitch=10.0, first_bay=-46.0, merge_gap=8.0, merge_extent=80.0, merge_radius=50.0, merge_lateral=-4.0,
           flare=(9.0, 8.4, 7.8, 7.2, 6.6, 6.0, 5.4, 4.8), min_ratio=1.1, markers_extended=True,
           taper=(16.0, 12.0), taper_step=1.5)      # the apron opens before bay 01 and closes behind bay 12 in a funnel (pit_data.lane_extents), no 90-degree step
SPEEDS = dict(entry=19.0, lane=14.0, bay=11.0, merge=15.0, exit=21.0)
STEP = 4.0


def entry_node(ctx):
    """The lane leaves the racing line `entry_before` m before the first bay, on the grid straight (flat, nothing else happens there): room for the swing and the flared mouth."""
    return ctx.node_before(1, PIT['entry_before'] - PIT['first_bay'])


def new_path(x, z, h):
    p = Path(x, z, h, 'pit')
    p.start(width=PIT['lane'], speed=SPEEDS['entry'])
    return p


def diversion_straight():
    """Straight between the two arcs of the entry swing so that the lane reaches its axis x = -offset exactly (lateral = 2 R (1 - cos a) + s sin a)."""
    c = PIT
    a = math.radians(c['angle'])
    s = (c['offset'] - 2 * c['radius'] * (1 - math.cos(a))) / math.sin(a)
    if s < 0:
        raise ValueError('pit lane: the entry swing is too steep for its offset: lower `angle` or `radius`')
    return s


def centreline(ctx):
    """The lane as Path nodes (first node on the racing line), with `left` / `right` extents and the named s positions."""
    c = PIT
    n = entry_node(ctx)
    x0, z0, yaw0 = ctx.frame(n)
    p = new_path(x0, z0, math.degrees(yaw0))
    w = c['lane']
    s1 = diversion_straight()
    p.arc(-c['angle'], c['radius'], w, SPEEDS['entry'], step=STEP)         # plan-left: toward the garages' side
    p.straight(s1, w, SPEEDS['lane'], step=STEP)
    bay0, bay1 = c['first_bay'], c['first_bay'] + c['bays'] * c['pitch']
    line_z = ctx.frame(1)[1]                                                 # the straight runs along +z through node 1
    turn = math.radians(c['angle'])
    swing_end = z0 + 2 * c['radius'] * math.sin(turn) + s1 * math.cos(turn)  # z where the second arc ends, on the lane axis
    funnel_in(p, c['angle'], c['radius'], SPEEDS['lane'], c, STEP, bay0 - (swing_end - line_z))      # the entry funnel begins on the last of the swing
    p.mark('diversion_end')
    z_here = p.z - line_z                                                    # metres along the straight from the line
    if bay0 - z_here > .1:
        p.straight(bay0 - z_here, w, SPEEDS['lane'], step=c['taper_step'])
    p.mark('bays_start')
    p.straight(bay1 - bay0, w, SPEEDS['bay'], step=c['pitch'] / 2)
    p.mark('bays_end')
    p.straight(c['merge_gap'], w, SPEEDS['merge'], step=c['taper_step'])
    p.mark('merge_start')
    shift = c['offset'] + c['merge_lateral']
    angle, s3 = merge(c['merge_extent'], shift, c['merge_radius'])
    funnel_out(p, angle, c['merge_radius'], SPEEDS['merge'], c, STEP, c['merge_gap'])       # the exit funnel reaches into the merge arc
    if s3 > .1:                                                              # the radius is tight enough that the two arcs alone reach the shift: no straight between them
        p.straight(s3, w, SPEEDS['merge'], step=STEP)
    p.arc(-angle, c['merge_radius'], w, (SPEEDS['merge'], SPEEDS['exit']), step=STEP)
    p.mark('exit')
    return p


def extents(ctx, path):
    """Drivable metres left / right of the centre line per node (pit_data.lane_extents): the flared mouth, the apron in front of the garages and its two funnels."""
    return lane_extents(path, PIT)
