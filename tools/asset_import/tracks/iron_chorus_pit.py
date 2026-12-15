"""IRON CHORUS pit lane: the Festival Service Lane beside the start straight, as data (infrastructure for later pit stops).

The lane leaves the racing line right after the Speaker Jump landing (on the ground, `PIT['entry_after']` nodes behind the jump's end), runs around the OUTSIDE of the finale U-turn
and up the west side of the start straight (twelve service bays on its outer side) and merges into the left edge of the straight before the arena sweep. Main grandstand on the
east side, then the racing road, the pit wall, the lane and the bays: the service area gives the start arena more depth.

It is deliberately not a route: routes never straddle a checkpoint gate, a pit lane has to. The lane crosses the planes of the gates it passes (`pit_data.gate_spans` makes those
gates wider than their road), so the racing line and the lane share the checkpoints, there is no second finish line and no way to count a lap twice. The outside loop makes the
lane much longer than the racing line (`PIT['min_ratio']` is a validator rule), so it can never be the shortcut. Everything is derived from the lap: retuning the finale moves the lane.

Centre line = layout_path.Path nodes {x, z, speed, left, right}: `left` / `right` are the drivable metres on each side of the centre line (the apron in front of the bays widens
`left`). The same polyline is the future AI pit line. Shared builder: tools/asset_import/pit_data.py.
"""
import math
from layout_path import Path
from pit_data import merge

PIT = dict(id='iron_pit', entry_after=2, lane=8.0, offset=27.2, apron=5.2, wall=.9, stop=6.0, stop_depth=3.8,
           radius=40.0, diversion=20.0, loop=30.0, south=-100.0,
           bays=12, pitch=10.0, merge_gap=8.0, merge_extent=62.0, merge_radius=45.0, merge_lateral=-4.0, exit_z=124.0,
           flare=(7.0, 6.0, 5.2, 4.6), min_ratio=1.1, markers_extended=True,
           # Sprint 6 I01-T16: the apron opens and closes in a funnel instead of a 90-degree step at the ends of the garage row. The step stood 5 m before the stop of bay 01 and
           # 5 m behind bay 12: a hand-steered kart had 6 m to turn into bay 01 (a 56-degree jink) and 8.5 m to leave bay 12 (47 degrees), every other bay 27-40 m (bay_room.py).
           # `taper` = metres of the entry funnel (the last of the loop arc and the run-in) and of the exit funnel (the merge gap and the start of the merge arc), sampled every
           # `taper_step` metres; `taper_walls` makes pit_data.wall_runs follow the funnel (no step vertex, the wall hides the slab edge of each sample).
           taper=(16.0, 12.0), taper_step=1.5, taper_walls=True)
SPEEDS = dict(entry=19.0, lane=15.0, bay=12.5, merge=16.0, exit=21.0)
STEP = 4.0


def entry_node(ctx):
    """The lane leaves the racing line on the ground just after the jump landing deck has come down (the plateau and its descent are raised)."""
    return ctx.marks['jump_end'] + PIT['entry_after']


def heading_deg(ctx, node):
    x, z, yaw = ctx.frame(node)
    return x, z, math.degrees(yaw)


def new_path(x, z, h):
    p = Path(x, z, h, 'pit')
    p.start(width=PIT['lane'], speed=SPEEDS['entry'])
    return p


def diversion(x, z, h0, a1, south):
    """Left arc a1, straight s1, right arc a2 that ends heading west (-90 deg) at z = south; s1 is solved by bisection."""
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
        lo, hi = (mid, hi) if run(mid).z > south else (lo, mid)
    return a2, (lo + hi) / 2


def layout(c=PIT):
    """z of the merge, the bay zone and the loop end: the bay row sits right before the merge; the loop ends at `south` + its radius and a straight run-in leads to the bays."""
    merge_start = c['exit_z'] - c['merge_extent']
    bays_end = merge_start - c['merge_gap']
    bays_start = bays_end - c['bays'] * c['pitch']
    return dict(merge_start=merge_start, bays_end=bays_end, bays_start=bays_start, loop_end=c['south'] + c['loop'])


def centreline(ctx):
    """The lane as Path nodes (first node on the racing line), with `left` / `right` extents and the named s positions."""
    c = PIT
    z = layout(c)
    x0, z0, h0 = heading_deg(ctx, entry_node(ctx))
    south = c['south']
    if z['bays_start'] - z['loop_end'] < 4.0:
        raise ValueError(f"pit lane: the loop ends at z {z['loop_end']:.1f}, the bay row starts at z {z['bays_start']:.1f}: lower `south` or the bay count")
    a2, s1 = diversion(x0, z0, h0, c['diversion'], south)
    lane_x = -c['offset']
    x_loop = lane_x + c['loop']                       # the 90-degree loop starts here, heading west, and ends on the lane axis heading north
    p = new_path(x0, z0, h0)
    w = c['lane']
    p.arc(-c['diversion'], c['radius'], w, SPEEDS['entry'], step=STEP)
    p.straight(s1, w, SPEEDS['lane'], step=STEP)
    p.arc(a2, c['radius'], w, SPEEDS['lane'], step=STEP)
    p.mark('diversion_end')
    if p.x - x_loop < 0:
        raise ValueError(f'pit lane diversion ends {x_loop - p.x:.1f} m west of the loop start: move `south`, `radius` or `diversion`')
    if p.x - x_loop > .1:
        p.straight(p.x - x_loop, w, SPEEDS['lane'], step=STEP)
    bay0, bay1 = z['bays_start'], z['bays_end']
    t_in, t_out = c['taper']
    fine = c['taper_step']
    run_in = bay0 - z['loop_end']                                       # the straight between the loop and the first garage
    funnel = math.degrees(max(0.0, t_in - run_in) / c['loop'])          # the entry funnel begins this far before the end of the loop (same circle, finer samples)
    p.arc(90.0 - funnel, c['loop'], w, SPEEDS['lane'], step=STEP)
    p.arc(funnel, c['loop'], w, SPEEDS['lane'], step=fine)
    p.mark('loop_end')
    if bay0 - p.z > .1:
        p.straight(bay0 - p.z, w, SPEEDS['lane'], step=fine)
    p.mark('bays_start')
    p.straight(bay1 - bay0, w, SPEEDS['bay'], step=c['pitch'] / 2)
    p.mark('bays_end')
    gap = z['merge_start'] - bay1
    if gap > .1:
        p.straight(gap, w, SPEEDS['merge'], step=fine)
    p.mark('merge_start')
    shift = -c['offset'] - c['merge_lateral']
    angle, s3 = merge(c['exit_z'] - z['merge_start'], -shift, c['merge_radius'])
    tail = min(angle, math.degrees(max(0.0, t_out - gap) / c['merge_radius']))   # the exit funnel reaches into the merge arc (same circle, finer samples)
    p.arc(tail, c['merge_radius'], w, SPEEDS['merge'], step=fine)
    p.arc(angle - tail, c['merge_radius'], w, SPEEDS['merge'], step=STEP)
    p.straight(s3, w, SPEEDS['merge'], step=STEP)
    p.arc(-angle, c['merge_radius'], w, (SPEEDS['merge'], SPEEDS['exit']), step=STEP)
    p.mark('exit')
    return p


def extents(ctx, path):
    """Drivable metres left / right of the centre line per node: the mouth is flared, the bay zone has the apron on its outer side, and the apron
    opens before the first garage and closes behind the last one in a straight funnel (I01-T16, `PIT['taper']`)."""
    c = PIT
    half = c['lane'] / 2
    nodes = path.nodes
    first, last = path.marks['bays_start'], path.marks['bays_end']
    s = [0.0]
    for a, b in zip(nodes, nodes[1:]):
        s.append(s[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    s_first, s_last = s[first - 1], s[last - 1]
    t_in, t_out = c['taper']
    for i, n in enumerate(nodes, 1):
        n['left'] = n['right'] = half
        if i <= len(c['flare']):
            n['left'] = n['right'] = c['flare'][i - 1]
        si = s[i - 1]
        if first <= i <= last:
            n['left'] = half + c['apron']
        elif s_first - t_in < si < s_first:                             # full width one sample before the garage row: the wall there is drawn at the narrower neighbour
            n['left'] = half + c['apron'] * min(1.0, (si - (s_first - t_in)) / (t_in - c['taper_step']))
        elif s_last < si < s_last + t_out:
            n['left'] = half + c['apron'] * (1.0 - (si - s_last) / t_out)
    return nodes
