"""CATHEDRAL CIRCUIT shortcuts, each described once (the route data here, the dressing in cathedral_dress_cuts.py reads the same numbers).

CRYPT PASSAGE (route id `cloister_cut`, `corridor`, ground level, 91 m chord): straight through the courtyard instead of around its ring. Sprint 6 C03-T05: it was a free bonus
(a nearly straight line with +-1.6 m kinks over 16 m legs, 6 m wide, a wall had to be hit from 6.5 m/s to count; 395 of 395 entries completed in Sprint 5, no AI failure in the C03-T05
baseline census). It is now a narrow vaulted service passage: 5.2 m wide, one S of +-2.9 m on 5.5-6 m legs (kinks to 20 degrees, a line of its own, no longer a continuation of the
road), a wall touch from 4 m/s counts (a hit costs half the speed and forfeits the cut), the AI's line slips reach it (`ai_line_mistakes`).
The old name stays as the route id (tests, telemetry, results, challenge `cloister_runner`); the display name is CRYPT PASSAGE.

CHOIR GALLERY (route id `broken_gallery`, `bridge` with a route ramp, 142 m chord; display name since Sprint 6 C03-T06, the old name Broken Gallery stays the route id in tests, telemetry,
results and challenge `gallery_leap`): the upper gallery of the ruined chapel stands 4 m above the road. Its risk is a commitment, not a squeeze: the 22 m gap needs about 17 m/s at the lip,
a kart that arrives slower falls into the flooded yard (the opposite of the Crypt Passage, whose risk is the walls). Four pointed stone arches (`cath-choir-arch`, scenery, `GALLERY['arches']`)
frame the way up and the end of the landing platform, so the gallery reads from the road as a gothic gate and the climb is a row of openings the width of the deck. Distances are metres along the chord from the
fork (`gallery_entry`) to the merge (`gallery_exit`):

  chord s   0 ... 12     mouth: flared entry on the road level, gate at 10.2 m
           16 / 24       two small kinks away from the safe loop (the technical line), deck still flush with the road
           30 ... 52     the climb up the broken stairs to the gallery deck (4 m)
           52 ... 60     the ramp (1.9 m high), lip at 60
           60 ... 82     THE GAP, 22 m of nothing: the collapsed bay of the gallery; 17 m below lies the flooded yard
           82 ... 96     landing platform, flat, the deck height
           96 ... 113    descent back to the road level (the chapel stair)
          113 ... L      flush with the main road: the merge into the outer lane (`GALLERY['merge']`; barrier openings are cut by Ctx.corridor_walls)

THE MERGES (Sprint 6 C03-T15). Both cuts come back on the OUTSIDE of a bend. Their last leg used to run straight to the centre of the road: it crossed the lane of the road karts at 20 to 30 degrees
and 23 m/s (twelve 12-kart engine races: 31 collisions of a cut kart with a road kart, 27 of them heavy). The AI has no rule for a merge, so the line itself has to do it: it ends on the outer lane,
4 to 6 m beside the centre (`merge`: nodes relative to the exit mark, metres beside the centre), like the routes of Frostfire Run, and the exit node is the node it ends beside. The lane change back to
the racing line is ordinary traffic then (side by side, checked by the driver AI). The gallery line ends as soon as it is on the asphalt: a longer outer lane only moved the collisions behind the exit
boost, and a driver who lands and goes straight on would have lost the clean run.
THE MOUTHS (same package). A corridor wall runs up to the asphalt and its end stood 0.9 m (fork) and 1.1 m (merge) ON the road. The S moved 1.7 m away from the fork as a whole, so both wall ends stand
beside the asphalt now. Its shape is untouched on purpose: a point more, or a softer first bend, made the AI hit the walls in 6 to 12 of 86 runs instead of 1 or 2.

A kart needs about 17 m/s at the lip; the 22 m of climb and ramp add speed. Below that it falls into the flooded yard and is recovered by the shared watchdog. The loop bulges
outward (the arcs in cathedral_of_ash.py) so the elevated part of the chord stays more than 5.7 m clear of the main road.
"""
import math
from layout_path import distance

NAME = 'CRYPT PASSAGE'
GALLERY_NAME = 'CHOIR GALLERY'
# (u along the chord, v lateral right+ = away from the courtyard, AI speed). The chord is 91.3 m and runs almost parallel to the road at both ends (fork 2 deg, merge 1 deg off the heading
# of the road), so the S is the whole risk: 5.5-6 m legs, kinks to 20 degrees. The rows behind u .75 only carry the speeds of the merge: `merge_lane` moves their points onto the outer lane of the road.
CLOISTER_S = ((0.0, 0.0, 21), (.14, 0.0, 19.5), (.2686, 0.0, 19), (.3286, 1.4, 18.5), (.3886, 2.8, 18), (.4486, 2.9, 18), (.5086, 1.0, 18), (.5686, -1.4, 18), (.6286, -2.7, 18),
              (.6886, -2.7, 18), (.7486, -1.3, 18.5), (.79, -.2, 19.5), (.88, 0.0, 20.5), (1.0, 0.0, 21))
CLOISTER = dict(id='cloister_cut', width=5.2, entry_width=9.0, entry_u=.85, confirm_gate=3, rows=CLOISTER_S,
                merge=((-3, 6.0), (-2, 5.3)))
GALLERY = dict(id='broken_gallery', width=5.8, entry_width=9.0, gate=10.2, mouth=12.0, kink=((16.0, -1.4), (24.0, -.6)), climb=(30.0, 52.0), deck=4.0,
               ramp=(52.0, 60.0), ramp_height=1.9, ramp_width=5.0, impulse=9.2, gap=(60.0, 82.0), platform=(82.0, 96.0), descent=17.0,
               ai_min_speed=17.0, confirm_gate=5, merge=((-2.9, -4.3),),      # gate 5 is the first one wholly beside the road (C03-T16; gate 4 reached 2.4 m onto it: a kart that ran wide was charged with a failed shortcut)
               arches=(37.5, 42.0, 46.5, 93.5))      # chord metres of the choir arches: three on the climb (the last one 14 m before the lip; further up the right pier would stand on the main barrier line, the road bulges towards the chord there), one at the end of the landing platform (never over the descent: the merge stays in view)


def chord(ctx, a_key, b_key):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks[a_key] - 1], ctx.nodes[ctx.marks[b_key] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def merge_lane(ctx, r, first, lane):
    """Replace the points of route `r` from number `first` (1-based) on by points beside the road: `lane` = [(nodes after the exit mark, may be a fraction; metres beside the centre, right +)]. The heading at a node is the
    mean of the legs around it, so the line stays parallel to the road through the bend; the speeds of the replaced points are kept (the last one repeats)."""
    old, nodes, n = r['points'][first - 1:], ctx.nodes, len(ctx.nodes)
    points = []
    for k, (after, lateral) in enumerate(lane):
        node, f = divmod(r['exit_node'] + after, 1)
        ends = []
        for i in (int(node), int(node) + 1):
            a, p, b = nodes[(i - 2) % n], nodes[(i - 1) % n], nodes[i % n]
            yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
            ends.append((p['x'] + math.cos(yaw) * lateral, p['z'] - math.sin(yaw) * lateral, p.get('y', 0)))
        x, z, y = (u + (v - u) * f for u, v in zip(*ends))
        points.append(dict(x=round(x, 3), z=round(z, 3), y=round(y, 3), speed=old[min(k, len(old) - 1)]['speed']))
    r['points'] = r['points'][:first - 1] + points
    r['end_lane'] = lane[-1][1]                # the validator accepts an end this far from the centre line, inside the road (like `start_lane` of Frostfire Run)
    r['exit_node'] = round(node + f)          # the AI compares the cut with the road up to this node (route_cost.lua), so it is the node the line really ends beside


def cloister(ctx):
    c = CLOISTER
    rows = [(u, v, 0, speed) for u, v, speed in c['rows']]
    r = ctx.route(c['id'], NAME, 'cloister_entry', 'cloister_exit', rows, c['width'], kind='corridor', timeout=9, exit_strength=9, exit_duration=1.1,
                  reward='cloister', label=NAME, ai_trait='drift_skill', entry_width=c['entry_width'], entry_u=c['entry_u'], ai_line_mistakes=3.0,
                  wall_penalty=dict(min_severity=4.0, speed_factor=.4, cooldown=1.0), confirm_gate=c['confirm_gate'])
    merge_lane(ctx, r, next(i for i, row in enumerate(c['rows'], 1) if row[0] > .75), c['merge'])
    r['openings'] = ctx.corridor_walls(r, 2.4)          # the points moved after ctx.route had computed the openings (its margin for a corridor)
    return r


def gallery_profile(length):
    """[(s, lateral, y, ai speed, flags)]: the route polyline in chord coordinates (y above the main road)."""
    c = GALLERY
    deck, lip = c['deck'], c['ramp'][1]
    out = [(0.0, 0.0, 0.0, 22, {}), (c['mouth'], 0.0, 0.0, 22, {})]
    out += [(s, v, 0.0, 22, {}) for s, v in c['kink']]
    out += [(c['climb'][0], 0.0, 0.0, 23, {}), (c['climb'][1], 0.0, deck, 25, {}),
            (sum(c['ramp']) / 2, 0.0, deck, 25, dict(air=True)),                # ramp centre: the ramp box is the surface, no generated deck
            (lip, 0.0, deck + c['ramp_height'], 25, dict(air=True)),            # lip: everything beyond it up to the landing is airborne
            (c['gap'][1], 0.0, deck, 23, {}), (c['platform'][1], 0.0, deck, 22, {}),
            (c['platform'][1] + c['descent'], 0.0, 0.0, 21, {}), (length, 0.0, 0.0, 22, {})]
    return out


def gallery(ctx):
    _, _, _, length = chord(ctx, 'gallery_entry', 'gallery_exit')
    c = GALLERY
    rows = [(s / length, v, y, speed, flags) for s, v, y, speed, flags in gallery_profile(length)]
    r = ctx.route(c['id'], GALLERY_NAME, 'gallery_entry', 'gallery_exit', rows, c['width'], kind='bridge', timeout=10, exit_strength=9, exit_duration=1.1,
                  reward='gallery', label=GALLERY_NAME, ai_trait='shortcut_usage', entry_u=c['gate'] / c['mouth'], entry_width=c['entry_width'],
                  ai_min_speed=c['ai_min_speed'], confirm_gate=c['confirm_gate'])
    merge_lane(ctx, r, len(r['points']), c['merge'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    return r


def gallery_ramps(r):
    """The risk ramp: a route ramp whose frame is the route point at its centre (the first `air` point)."""
    index = next(i for i, p in enumerate(r['points']) if p.get('air'))
    c = GALLERY
    return [dict(id='gallery_kicker', variant='risk', route=r['id'], point=index, offset=0, length=c['ramp'][1] - c['ramp'][0], width=c['ramp_width'],
                 height=c['ramp_height'], impulse=c['impulse'])]


def frame(ctx, a_key, b_key, s, lateral=0.0):
    """World (x, z, heading) at `s` metres along the chord and `lateral` metres to its right."""
    x, z, heading, _ = chord(ctx, a_key, b_key)
    return (x + math.sin(heading) * s + math.cos(heading) * lateral, z + math.cos(heading) * s - math.sin(heading) * lateral, heading)


def deck_y(ctx, s):
    """Gallery deck height above the road at chord distance `s`, interpolated on the route profile (the gap interpolates the lip to the landing)."""
    rows = gallery_profile(chord(ctx, 'gallery_entry', 'gallery_exit')[3])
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
