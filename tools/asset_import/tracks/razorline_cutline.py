"""CUTLINE ALLEY (R02-T05): the first optional Razorline shortcut, a narrow container service lane across the yard that the Driftwall Ring's safe loop swings around.

The safe route is the loop `CUTLINE_LOOP` of razorline_riot.py (out left 100 degrees, round 166, in 100: 119 m at 17 to 20 m/s AI speed). Both start (`cutline_entry`) and end (`cutline_exit`) on the pose
of the old counter-curve, 87.7 m apart on the chord, so nothing after the ring moves. The alley runs between those two marks on the chord:

  s 0 ... 24      the mouth: a flared entry (9.0 m gate) that leaves the road tangent to the ring sweeper (8 degrees off the chord) and settles into the lane
  s 24 ... 64     the precise part: one S of 1.7 m to either side of the line, 5.6 m between the walls (a kart is 1.6 m wide), the walls are container stacks
  s 64 ... L      the exit leg, straight, merging with the loop at the same pose (8 degrees)

Between the two walls only the walled lane exists; the yard on both sides of it is closed by the barrier line of the loop. The risk is the line: a hit on the container wall at speed (wall_penalty) takes
the route away and 45 % of the speed, so a late or crooked entry costs more than the 3 s the lane saves.
"""
import math
from layout_path import distance

LANE = dict(width=5.6, entry_width=9.0, entry_u=.8,
            sag=.153,                       # slope of the base parabola at both ends (8.7 degrees): the lane leaves and rejoins the road tangent to it
            s_start=24.0, s_period=40.0, s_amp=1.7,
            step=8.0, speed=24, timeout=8)
ROUTE_ID = 'cutline_alley'


def chord(ctx):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks['cutline_entry'] - 1], ctx.nodes[ctx.marks['cutline_exit'] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def lateral(s, length):
    """Lateral offset (metres right of the chord) of the lane centre line at chord distance s."""
    c = LANE
    v = c['sag'] * s * (1 - s / length)
    if c['s_start'] <= s <= c['s_start'] + c['s_period']:
        v += c['s_amp'] * math.sin(2 * math.pi * (s - c['s_start']) / c['s_period'])
    return v


def profile(length):
    c = LANE
    count = round(length / c['step'])
    return [(length * k / count, lateral(length * k / count, length), 0.0, c['speed']) for k in range(count + 1)]


def route(ctx):
    _, _, _, length = chord(ctx)
    c = LANE
    rows = [(s / length, v, y, speed) for s, v, y, speed in profile(length)]
    r = ctx.route(ROUTE_ID, 'CUTLINE ALLEY', 'cutline_entry', 'cutline_exit', rows, c['width'], kind='corridor', timeout=c['timeout'], exit_strength=6, exit_duration=.6,
                  reward='cutline', label='CUTLINE ALLEY', ai_trait='drift_skill', entry_width=c['entry_width'], entry_u=c['entry_u'], ai_line_mistakes=2.0,
                  wall_penalty=dict(min_severity=4.0, speed_factor=.55, cooldown=1.0))
    return r


def frame(ctx, s, lat=0.0):
    """World (x, z, heading) on the lane at chord distance s, `lat` metres to its right (heading = the lane's own direction there)."""
    x, z, heading, length = chord(ctx)
    ds = .5
    v0, v1 = lateral(max(0.0, s - ds), length), lateral(min(length, s + ds), length)
    h = heading + math.atan2(v1 - v0, min(length, s + ds) - max(0.0, s - ds))
    v = lateral(s, length) + lat
    return (x + math.sin(heading) * s + math.cos(heading) * v, z + math.cos(heading) * s - math.sin(heading) * v, h)


def keep_out(track, x, z, before=40.0, after=20.0, left=-14.0, right=14.0):
    """True when (x, z) lies in the mouth cone of the alley: 40 m ahead of the fork to 20 m past it, on both sides. Boards, walls and pylons stay out of it."""
    r = next((q for q in track.get('shortcuts', []) if q['id'] == ROUTE_ID), None)
    if r is None:
        return False
    a, b = r['points'][0], r['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    s, v = dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)
    return -before <= s <= after and left <= v <= right
