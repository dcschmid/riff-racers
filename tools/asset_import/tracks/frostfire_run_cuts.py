"""FROSTFIRE RUN alternative routes, each described once (the route data here, the dressing in frostfire_run_dress*.py reads the same numbers).

HIGH ROAD (`bridge`, 8 m wide ledge, 182 m chord): the Low Road is the main line, a 22 m wide bulge around the waterfall; the High Road is a narrow timber-and-ice ledge over the
inside of that bulge. It climbs 10 m above the road, kinks left and right on its trestles and comes back down onto the road level at about s = 140, 40 m before the merge: from there the deck
lies flush over the inner edge of the road, so a kart on the Low Road never runs under a descending deck (a deck that is still above the road where the two overlap in plan view
is a ceiling). It has no walls, so a mistake is a fall. About 1.5 s faster than the Low Road for a clean drive, the small time advantage the brief asks for; aggressive and strong
drivers take it more often (`ai_trait` risk_tolerance).

HELLFIRE LEAP (`bridge` with a route ramp, 152 m chord): the main road bulges around the lava rift; the chord is a straight 78 m run to a ramp, a 32 m gap over the lava and a long landing
platform (42 m, long enough for a boosted jump) that runs flush into the road. The whole deck is at the road level (it spans the rift on piers): the chord leaves the road at 14 degrees,
so for its last 30 m it lies over the inner edge of the road in plan view and any deck above the road there would be a ceiling over the Low Road's inside lane. Distances are metres along
the chord from the fork (`leap_entry`) to the merge (`leap_exit`):

  chord s    0 ... 12     mouth: flared entry on the road level, gate at 10.2 m
            12 ... 66     the straight on the road level (nothing to dodge: the ramp is in sight from the fork)
            66 ... 78     the ramp (2.6 m high), lip at 78
            78 ... 110    THE GAP, 32 m over the lava; the lip is 2.6 m above the landing
           110 ... 152    landing platform, flat and flush with the road, then the merge

A kart needs about 21.5 m/s at the lip (`ai_min_speed`); below that it drops into the rift and the shared recovery puts it back (`leap_landing` respawn). Top speed plus a boost pad overshoots
nothing: the platform and its descent catch 33 m/s.

GLACIER CUT (`corridor`, 5.6 m wide, 116 m chord, glacier shelf level): straight through the crevasse instead of around the glacier's loop: a flared mouth, four kinks between ice walls, a hard
exit. About 1.2 s faster than the loop when driven cleanly, and the opposite of the Hellfire Leap: precision and a racing line, no speed requirement. A hard wall hit costs speed and forfeits the cut.
"""
import math
from layout_path import distance

HIGH = dict(id='high_road', width=8.0, entry_width=11.5, entry_u=.9, mouth=14.0, confirm_gate=4,
            profile=((34.0, 2.5, 2.0, 19.5), (54.0, 7.5, 5.4, 18.5), (72.0, 10.0, 8.9, 17.5), (86.0, 6.0, 9.6, 17.5), (100.0, -1.0, 7.2, 18.0), (114.0, -5.0, 4.7, 18.5),
                     (128.0, -8.0, 2.2, 18.5), (140.0, -6.0, 0.2, 19.0), (150.0, -4.0, 0.0, 19.5), (162.0, -1.5, 0.0, 20.0), (172.0, 0.0, 0.0, 20.5)))
LEAP = dict(id='hellfire_leap', width=9.0, entry_width=12.0, gate=10.2, mouth=12.0, flush=30.0, climb=(30.0, 66.0), deck=0.0, ramp=(66.0, 78.0), ramp_height=2.6,
            ramp_width=7.0, impulse=10.5, gap=(78.0, 110.0), platform=(110.0, 128.0), descent=146.0, ai_min_speed=21.5, confirm_gate=4)
GLACIER = dict(id='glacier_cut', width=6.0, entry_width=9.5, entry_u=.85, confirm_gate=4, kink=((.2, 1.8), (.36, -2.0), (.52, 2.0), (.68, -1.8), (.84, 1.0)),
               speeds=(21, 19.5, 18.5, 18, 18, 18, 18.5, 20, 21))


def chord(ctx, a_key, b_key):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks[a_key] - 1], ctx.nodes[ctx.marks[b_key] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def frame(ctx, a_key, b_key, s, lateral=0.0):
    """World (x, z, heading) at `s` metres along the chord and `lateral` metres to its right."""
    x, z, heading, _ = chord(ctx, a_key, b_key)
    return (x + math.sin(heading) * s + math.cos(heading) * lateral, z + math.cos(heading) * s - math.sin(heading) * lateral, heading)


def keep_out(track, route_id, x, z, before=40.0, after=26.0, left=-2.0, right=16.0):
    """True when (x, z) lies in the mouth cone of a route: from `before` m ahead of the fork to `after` m past it, to the right of the road. Props stay out of it."""
    r = next((q for q in track.get('shortcuts', []) if q['id'] == route_id), None)
    if r is None:
        return False
    a, b = r['points'][0], r['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    s, v = dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)
    return -before <= s <= after and left <= v <= right


# ---------------------------------------------------------------------------------------------------------------- HIGH ROAD


def high_profile(ctx):
    """[(s, lateral, y relative to the road, ai speed, flags)] along the Split chord. The deck height is the road height blended from the fork to the merge plus the relative value."""
    c = HIGH
    length = chord(ctx, 'split_entry', 'split_exit')[3]
    y0, y1 = ctx.y(ctx.marks['split_entry']), ctx.y(ctx.marks['split_exit'])
    rows = [(0.0, 0.0, 0.0, 21, {}), (c['mouth'], 0.0, 0.0, 21, {})]
    rows += [(s, v, y, speed, {}) for s, v, y, speed in c['profile']]
    rows.append((length, 0.0, 0.0, 21, {}))
    return rows, length, (y0, y1)


def high_road(ctx):
    rows, length, _ = high_profile(ctx)
    c = HIGH
    r = ctx.route(c['id'], 'HIGH ROAD', 'split_entry', 'split_exit', [(s / length, v, y, speed, flags) for s, v, y, speed, flags in rows], c['width'], kind='bridge', timeout=18,
                  exit_strength=6, exit_duration=.7, reward='high_road', label='HIGH ROAD', ai_trait='risk_tolerance', entry_u=c['entry_u'], entry_width=c['entry_width'],
                  confirm_gate=c['confirm_gate'], ai_hint=dict(risk=.4, time_gain=1.1))
    r['openings'] = ctx.corridor_walls(r, 1.4)
    return r


def high_y(ctx, s):
    """Absolute High Road deck height at chord distance `s`: the road height blended from the fork to the merge plus the relative profile."""
    rows, length, (y0, y1) = high_profile(ctx)
    s = max(0.0, min(length, s))
    rel = 0.0
    for (s0, _, a, _, _), (s1, _, b, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            rel = a + (b - a) * (s - s0) / (s1 - s0)
            break
    return y0 + (y1 - y0) * s / length + rel


def high_lateral(ctx, s):
    rows, length, _ = high_profile(ctx)
    s = max(0.0, min(length, s))
    for (s0, a, _, _, _), (s1, b, _, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            return a + (b - a) * (s - s0) / (s1 - s0)
    return 0.0


# ---------------------------------------------------------------------------------------------------------------- HELLFIRE LEAP


def leap_profile(length):
    """[(s, lateral, y, ai speed, flags)]: the route polyline in chord coordinates (y above the main road)."""
    c = LEAP
    deck, lip = c['deck'], c['ramp'][1]
    return [(0.0, 0.0, 0.0, 23, {}), (c['mouth'], 0.0, 0.0, 24, {}), (c['flush'], 0.0, 0.0, 25, {}),
            (c['climb'][1], 0.0, deck, 26, {}),
            (sum(c['ramp']) / 2, 0.0, deck, 26, dict(air=True)),                      # ramp centre: the ramp box is the surface, no generated deck
            (lip, 0.0, deck + c['ramp_height'], 26, dict(air=True)),                  # lip: everything beyond it up to the landing is airborne
            (c['gap'][1], 0.0, deck, 24, {}), (c['platform'][1], 0.0, deck, 22, {}),
            (c['descent'], 0.0, 0.0, 21, {}), (length, 0.0, 0.0, 22, {})]


def hellfire(ctx):
    _, _, _, length = chord(ctx, 'leap_entry', 'leap_exit')
    c = LEAP
    rows = [(s / length, v, y, speed, flags) for s, v, y, speed, flags in leap_profile(length)]
    r = ctx.route(c['id'], 'HELLFIRE LEAP', 'leap_entry', 'leap_exit', rows, c['width'], kind='bridge', timeout=12, exit_strength=7, exit_duration=.8,
                  reward='leap', label='HELLFIRE LEAP', ai_trait='jump_confidence', entry_u=c['gate'] / c['mouth'], entry_width=c['entry_width'],
                  ai_min_speed=c['ai_min_speed'], confirm_gate=c['confirm_gate'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    return r


def hellfire_ramps(r):
    """The risk ramp: a route ramp whose frame is the route point at its centre (the first `air` point)."""
    index = next(i for i, p in enumerate(r['points']) if p.get('air'))
    c = LEAP
    return [dict(id='leap_kicker', variant='risk', route=r['id'], point=index, offset=0, length=c['ramp'][1] - c['ramp'][0], width=c['ramp_width'],
                 height=c['ramp_height'], impulse=c['impulse'])]


def leap_y(ctx, s):
    """Hellfire deck height above the road at chord distance `s` (the gap interpolates the lip to the landing)."""
    length = chord(ctx, 'leap_entry', 'leap_exit')[3]
    rows = leap_profile(length)
    s = max(0.0, min(rows[-1][0], s))
    for (s0, _, y0, _, _), (s1, _, y1, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            return y0 + (y1 - y0) * (s - s0) / (s1 - s0)
    return 0.0


# ---------------------------------------------------------------------------------------------------------------- GLACIER CUT


def glacier(ctx):
    c = GLACIER
    s = c['speeds']
    rows = [(0.0, 0, 0, s[0]), (.12, 0, 0, s[1])] + [(u, v, 0, s[2 + k]) for k, (u, v) in enumerate(c['kink'])] + [(.92, 0, 0, s[2 + len(c['kink'])]), (1.0, 0, 0, s[-1])]
    return ctx.route(c['id'], 'GLACIER CUT', 'glacier_entry', 'glacier_exit', rows, c['width'], kind='corridor', timeout=10, exit_strength=5, exit_duration=.5,
                     reward='glacier', label='GLACIER CUT', ai_trait='drift_skill', entry_width=c['entry_width'], entry_u=c['entry_u'],
                     wall_penalty=dict(min_severity=6.0, speed_factor=.45, cooldown=1.0), confirm_gate=c['confirm_gate'])
