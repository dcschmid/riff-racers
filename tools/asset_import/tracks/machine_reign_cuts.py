"""THUNDERFORGE shortcuts, each described once (the route data here, the dressing in machine_reign_dress*.py reads the same numbers).

FURNACE CUT (`corridor`, forge level, 113 m chord): straight through the furnace hall instead of around its loop. A flared mouth between two crucibles, a short slalom between
the machines (three kinks), a hard exit. About 1.2 s faster than the loop when driven cleanly; 6.2 m wide against the loop's 16 m, a hard wall hit costs half the speed and
forfeits the cut.

MAINTENANCE TUNNEL (`corridor`, 12 m level, 52 m chord): the hairpin has a 26 m radius and is the slowest corner of the lap; the tunnel is a 5.6 m wide gallery through its
neck with a slight S, dark but lit by lamps. About 1.5 s faster than the hairpin, and the least forgiving cut of the lap.

BROKEN BRIDGE (`bridge` with a route ramp, 142 m chord): the old gorge bridge is cut in two. Distances are metres along the chord from the fork (`bridge_entry`) to the merge
(`bridge_exit`):

  chord s   0 ... 12     mouth: flared entry on the road level, gate at 10.2 m
           16 / 24       two small kinks away from the safe loop (the technical line), deck still flush with the road
           30 ... 52     the climb onto the bridge deck (2 m above the plateau)
           52 ... 60     the ramp (1.9 m high), lip at 60: the end of the intact bridge
           60 ... 82     THE GAP, 22 m of nothing: the collapsed bays of the bridge, the gorge is 22 m deep under it
           82 ... 96     landing platform, flat, the deck height: the far abutment
           96 ... 113    descent back to the road level
          113 ... L      flush with the main road: the merge (barrier openings are cut by Ctx.corridor_walls)

A kart needs about 17 m/s at the lip; the 22 m of climb and ramp add speed. Below that it falls into the gorge and is recovered by the shared watchdog. The loop bulges
outward (the arcs in machine_reign.py) so the elevated part of the chord stays more than 5.7 m clear of the main road.
"""
import math
from layout_path import distance

FURNACE = dict(id='furnace_cut', width=6.2, entry_width=9.5, entry_u=.85, confirm_gate=3, kink=((.28, 2.0), (.46, -2.0), (.64, 1.6)),
               speeds=(21, 19.5, 18, 17.5, 18, 19.5, 20.5, 21))
TUNNEL = dict(id='maintenance_cut', width=5.6, entry_width=9.0, entry_u=.8, confirm_gate=3, kink=((.36, 1.0), (.64, -1.0)),
              speeds=(20, 19, 17.5, 17.5, 18.5, 19.5, 20.5, 21))
BRIDGE = dict(id='broken_bridge', width=5.8, entry_width=9.0, gate=10.2, mouth=12.0, kink=((16.0, -1.4), (24.0, -.6)), climb=(30.0, 52.0), deck=2.0,
              ramp=(52.0, 60.0), ramp_height=1.9, ramp_width=5.0, impulse=9.2, gap=(60.0, 82.0), platform=(82.0, 96.0), descent=17.0,
              ai_min_speed=17.0, confirm_gate=6)        # gate 6 is the first one wholly beside the road: gate 4 reached 3.9 m and gate 5 1.0 m onto it, a kart that ran wide on the loop
                                                       # crossed them, "entered" the cut and got the tyre damage of a failed one (rework package after C03-T16; the rule: tests/track_elements.lua)


def chord(ctx, a_key, b_key):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks[a_key] - 1], ctx.nodes[ctx.marks[b_key] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def corridor(ctx, c, name, entry, exit_, label, reward, trait, wall):
    s = c['speeds']
    rows = [(0.0, 0, 0, s[0]), (.14, 0, 0, s[1])] + [(u, v, 0, s[2 + k]) for k, (u, v) in enumerate(c['kink'])] + [(.82, 0, 0, s[2 + len(c['kink'])]), (.92, 0, 0, s[3 + len(c['kink'])]), (1.0, 0, 0, s[-1])]
    return ctx.route(c['id'], name, entry, exit_, rows, c['width'], kind='corridor', timeout=9, exit_strength=5, exit_duration=.5,
                     reward=reward, label=label, ai_trait=trait, entry_width=c['entry_width'], entry_u=c['entry_u'],
                     wall_penalty=wall, confirm_gate=c['confirm_gate'])


def furnace(ctx):
    return corridor(ctx, FURNACE, 'FURNACE CUT', 'furnace_entry', 'furnace_exit', 'FURNACE CUT', 'furnace', 'drift_skill', dict(min_severity=6.5, speed_factor=.5, cooldown=1.0))


def tunnel(ctx):
    return corridor(ctx, TUNNEL, 'MAINTENANCE TUNNEL', 'tunnel_entry', 'tunnel_exit', 'MAINTENANCE TUNNEL', 'tunnel', 'shortcut_usage', dict(min_severity=6.0, speed_factor=.45, cooldown=1.0))


def bridge_profile(length):
    """[(s, lateral, y, ai speed, flags)]: the route polyline in chord coordinates (y above the main road)."""
    c = BRIDGE
    deck, lip = c['deck'], c['ramp'][1]
    out = [(0.0, 0.0, 0.0, 22, {}), (c['mouth'], 0.0, 0.0, 22, {})]
    out += [(s, v, 0.0, 22, {}) for s, v in c['kink']]
    out += [(c['climb'][0], 0.0, 0.0, 23, {}), (c['climb'][1], 0.0, deck, 25, {}),
            (sum(c['ramp']) / 2, 0.0, deck, 25, dict(air=True)),                # ramp centre: the ramp box is the surface, no generated deck
            (lip, 0.0, deck + c['ramp_height'], 25, dict(air=True)),            # lip: everything beyond it up to the landing is airborne
            (c['gap'][1], 0.0, deck, 23, {}), (c['platform'][1], 0.0, deck, 22, {}),
            (c['platform'][1] + c['descent'], 0.0, 0.0, 21, {}), (length, 0.0, 0.0, 22, {})]
    return out


def bridge(ctx):
    _, _, _, length = chord(ctx, 'bridge_entry', 'bridge_exit')
    c = BRIDGE
    rows = [(s / length, v, y, speed, flags) for s, v, y, speed, flags in bridge_profile(length)]
    r = ctx.route(c['id'], 'BROKEN BRIDGE', 'bridge_entry', 'bridge_exit', rows, c['width'], kind='bridge', timeout=10, exit_strength=7, exit_duration=.8,
                  reward='bridge', label='BROKEN BRIDGE', ai_trait='shortcut_usage', entry_u=c['gate'] / c['mouth'], entry_width=c['entry_width'],
                  ai_min_speed=c['ai_min_speed'], confirm_gate=c['confirm_gate'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    return r


def bridge_ramps(r):
    """The risk ramp: a route ramp whose frame is the route point at its centre (the first `air` point)."""
    index = next(i for i, p in enumerate(r['points']) if p.get('air'))
    c = BRIDGE
    return [dict(id='bridge_kicker', variant='risk', route=r['id'], point=index, offset=0, length=c['ramp'][1] - c['ramp'][0], width=c['ramp_width'],
                 height=c['ramp_height'], impulse=c['impulse'])]


def frame(ctx, a_key, b_key, s, lateral=0.0):
    """World (x, z, heading) at `s` metres along the chord and `lateral` metres to its right."""
    x, z, heading, _ = chord(ctx, a_key, b_key)
    return (x + math.sin(heading) * s + math.cos(heading) * lateral, z + math.cos(heading) * s - math.sin(heading) * lateral, heading)


def deck_y(ctx, s):
    """Bridge deck height above the road at chord distance `s`, interpolated on the route profile (the gap interpolates the lip to the landing)."""
    rows = bridge_profile(chord(ctx, 'bridge_entry', 'bridge_exit')[3])
    s = max(0.0, min(rows[-1][0], s))
    for (s0, _, y0, _, _), (s1, _, y1, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            return y0 + (y1 - y0) * (s - s0) / (s1 - s0)
    return 0.0


def keep_out(track, route_id, x, z, before=40.0, after=26.0, left=-2.0, right=16.0):
    """True when (x, z) lies in the mouth cone of a cut: the right of the road from `before` m ahead of the fork to `after` m past it. Props stay out of it."""
    r = next((q for q in track.get('shortcuts', []) if q['id'] == route_id), None)
    if r is None:
        return False
    a, b = r['points'][0], r['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    s, v = dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)
    return -before <= s <= after and left <= v <= right
