"""FROSTFIRE RUN alternative routes, each described once (the route data here, the dressing in frostfire_run_dress*.py reads the same numbers).

HIGH ROAD (`bridge`, 8 m wide ledge, 182 m chord): the Low Road is the main line, a 22 m wide bulge around the waterfall; the High Road is a narrow timber-and-ice ledge over the
inside of that bulge. The road swings away to the right, so the ledge peels off its left-hand lane (lane +8, it never crosses the Low Road), runs flush on the road level for 30 m while the
road's edge turns away, climbs 9 m above the road, kinks left and right on its trestles and comes back down to the road level at about s = 136, 46 m before the merge: from there the deck
lies flush over the inner edge of the road and follows its height, so a kart on the Low Road never runs under a descending deck (a deck that is still above the road where the two overlap in
plan view is a ceiling). It has no walls, so a mistake is a fall. About 1.5 s faster than the Low Road for a clean drive, the small time advantage the brief asks for; aggressive and strong
drivers take it more often (`ai_trait` risk_tolerance).

FROSTFIRE LEAP (jump J1, `bridge` with a route ramp, 152 m chord; id `hellfire_leap`, its name until Sprint 6 F05-T07): the main road bulges around the lava rift; the chord is a straight 78 m run to a ramp on the
FIRE PLATFORM, a 30 m gap over the lava and a long landing on the FROST PLATFORM (44 m, long enough for a boosted jump) that runs flush into the road. The whole deck is at the road level (it spans the rift on piers): the
chord leaves the road at 14 degrees, so for its last 30 m it lies over the inner edge of the road in plan view and any deck above the road there would be a ceiling over the Low Road's inside lane. Distances are metres along
the chord from the fork (`leap_entry`) to the merge (`leap_exit`):

  chord s    0 ... 16     mouth: flared entry on the road level (it lies in a lane 8 m beside the road's centre line; the route itself begins 11 m before it, see LEADS), gate at 14 m
            12 ... 66     the straight on the road level (nothing to dodge: the ramp is in sight from the fork), a parapet on both sides from where the barrier of the road ends (`rails`)
            66 ... 78     the ramp (2.6 m high), lip at 78
            78 ... 108    THE GAP, 30 m over the lava; the lip is 2.6 m above the landing; under the landing edge the ABUTMENT, a wall down to the lava
           108 ... 152    landing platform, flat and flush with the road, then the merge

A kart needs about 21 m/s at the lip (`ai_min_speed` 22.2 leaves a margin); below that the abutment stops it, it drops into the rift and the shared recovery puts it back at the start of the loop (`leap_mid`). Top speed plus a
boost pad overshoots nothing: the platform catches 33 m/s. Until F05-T07 the edge lay at 110 m with nothing solid under it: the ground rule of the controller lifts a kart up to 1.28 m onto a surface, so karts with 21.0 to
21.6 m/s were put up to 1.19 m higher in one tick and slower ones flew through the masonry. The edge came 2 m nearer, so the wall under it does not make the jump harder.

GLACIER CUT (`corridor`, 5.6 m wide, 119 m, glacier shelf level): through the glacier instead of around its loop, in an ice tunnel. Sprint 6 F05-T05: it was a free bonus (four kinks every kart
drove at full throttle without touching a wall, 1.9 s faster than the loop, 602 of 602 AI entries). Now it is a question of grip: a straight funnel, a gentle bend to the right into the tunnel, then
ONE long left-hander of 60 degrees whose floor is ice (`ice`, read by game/core/track/zones.lua: the ice holds a kart up to `lat` m/s^2 and no more), a bend to the right and a straight run-out beside
the road. Braked to about 16 m/s it is driven clean and pays with a strong exit boost (18 is the limit); from 20 m/s on the kart slides into the outer wall, a hit of `min_severity` and more loses the cut and its boost.
The opposite of the Frostfire Leap: there a kart has to be fast enough, here slow enough.

LAVA VENT BYPASS (`corridor`, 8 m wide, 91 m, rift level, Sprint 6 F05-T06): the short service way beside the lava kettle, inside the loop the Frostfire Leap jumps over. It leaves the road 40 m behind the fork of the leap,
turns right by 60 degrees, runs straight along the kettle and turns right by 68 degrees back into the road, 45 m before the leap merges. Its risk is reading, not grip or speed: two heat fields (`VENT_HEAT`,
grates with `route`, frostfire_run_hazards.py) cover one half of the lane each, the first one the left half in the first bend, the second one the right half before the second bend, and they glow half a cycle apart. The
other half is never hot, so the way is always open: whoever reads the glow keeps the pace of the road and gains about 1.2 s, whoever drives through a hot field loses his speed and slides wide into the wall, and
the boost with it. Rolling through at 18 m/s and less gains nothing. No checkpoint stands on it or on the road it cuts off (gates 12 and 13 lie before the leap's fork and behind its merge).
"""
import math
from layout_path import distance

# `lane`: metres from the road's centre line (+ = the left of the road's heading, the sign of the route frame's lateral) where the route starts and ends.
# The main road is wide there (32 / 28 / 24 m: it widens before each fork and narrows after each merge) and the route begins in the lane on the OUTSIDE of the bend it cuts off, the side the
# straight line leaves the road toward (the road's own bend turns away from it), so the fork is a lane of the road that peels off and never crosses the road's centre line or its lane marks.
# HIGH ROAD: the Low Road bulges to the right of the chord, so the chord leaves the road over its inner (left-hand, +) edge: the lane is +8 and the deck never crosses the Low Road. The rows are
# (chord s, lateral from the chord, height above the blended road, AI speed); a height of None follows the main road under the deck (`road_height`), flush with it, where the deck lies over
# the road: the head (the lane peels off on the road level, the climb starts at s = 30 where the road's edge has turned away) and the tail (from s = 136 the deck runs flush over the road's
# inner lane into the merge). The climb and the descent are about 20 % grades, the same as before. Sprint 6 F05-T15: the tail keeps to the lane +8 from where it touches the road (it used to cut in to 4 m from the centre line and
# swing out again), so a kart from the deck and a kart from the Low Road run beside each other into the merge instead of across each other; and the AI drives the deck at 20.5 to 22 m/s (it was told 17.5 to 20 and lost time on a way that is meant to be the faster one).
# confirm_gate: gate 9 (s = 38 m) is the first one wholly beside the Low Road; gate 4 reached 9.8 m onto it, so a kart in the inner lanes of the wide fork "entered" the High Road and
# got the tyre damage of a failed shortcut (rework package after C03-T16; the rule: tests/track_elements.lua).
HIGH = dict(id='high_road', lane=8.0, width=8.0, entry_width=11.5, entry_u=.9, mouth=14.0, confirm_gate=9, flush_step=4.0,
            profile=((30.0, 10.0, None, 21.5), (38.0, 10.0, 1.5, 21.5), (54.0, 9.0, 4.8, 21.0), (78.0, 10.0, 9.6, 20.5), (90.0, 6.0, 8.2, 20.5), (102.0, 0.5, 6.0, 21.0), (114.0, -4.5, 3.7, 21.0),
                     (126.0, -6.0, 1.5, 21.0), (136.0, -5.5, None, 21.5), (146.0, -2.5, None, 21.5), (156.0, 1.8, None, 21.5), (166.0, 5.4, None, 22.0), (175.0, 7.6, None, 22.0)))
LEAP = dict(id='hellfire_leap', lane=-8.0, width=9.0, entry_width=12.0, gate=14.0, mouth=16.0, flush=30.0, climb=(30.0, 66.0), deck=0.0, ramp=(66.0, 78.0), ramp_height=2.6,
            ramp_width=7.0, impulse=10.5, gap=(78.0, 108.0), platform=(108.0, 128.0), descent=146.0, ai_min_speed=22.2, confirm_gate=4,      # 22.2: what the AI asked for when the gap was 32 m (it works the speed out from the gap, now 30 m, and would send a set of worn tyres that reaches 20.9 m/s into the abutment)
            # the wall under the landing edge: its top `below` the deck plane, its face `inset` behind the route point of the edge (the road surface begins .2 m before that point). Computed tick by tick and then driven: a face
            # that stands as far out as the road surface lets a scraping kart roll onto the wall first and lifts it .5 m, this one never more than .25 m.
            abutment=dict(width=9.6, below=.2, inset=.12, depth=.4),
            # The parapets of the deck: (from s, from v, to s, to v), s metres along the route from its first point, v metres to its right: the middle of a wall of .5 m. Without them a kart that slid wide on the loop in snow crossed the open deck and fell off its far
            # edge (8 of the 13 recoveries in the races of F05-T00 lay beside it). Before the gap they stand so close that the middle of a kart is always in front of the plank; at the landing they open like a funnel.
            # A funnel is 2.2 m long and no more: every tick of contact costs a tenth of the speed (controller.contact), so a kart that rides along a wall which closes in slowly (8 m in the first version) stood still at its end.
            rails=((19.0, 5.2, 21.2, 4.55), (21.2, 4.55, 64.0, 4.55), (64.0, 4.55, 77.4, 4.55), (34.3, -4.95, 36.5, -4.55), (36.5, -4.55, 64.0, -4.55), (64.0, -4.55, 77.4, -4.55),
                   (107.5, 5.4, 109.7, 4.95), (109.7, 4.95, 133.6, 4.95), (107.5, -5.4, 109.7, -4.95), (109.7, -4.95, 117.4, -4.95)))
# The lane of the Glacier Cut in chord coordinates: `radius` of the three arcs (in, the ice bend, out), `angle` of the first and the last one in degrees (the ice bend turns by twice that), `start` of the first
# arc, legs of about `leg` metres. `nose`: the wall pieces of a corridor are cut per leg, a point there lets the right-hand wall begin where the barrier of the road crosses it, not inside the shoulder.
# The numbers of the ice: `lat` decides which speed holds the bend, `traction` what a mistake costs. At .85 a kart that hit the wall flat out was away again so quickly that it lost nothing against the road; at .25 it loses
# one to two seconds, a clean run nothing. A kart that came flat out scraped along the wall of the first bend at 1.6 to 2.7, was braked to the speed of the ice for nothing and beat every clean run: from 20 m/s along the wall a touch of 1.0 loses the cut (`fast`). A kart that did brake may brush the wall (2.3 at 16 m/s with a weaving hand), it loses the cut from 3.0. AI speeds: `bend_speed` from the first arc on (a faster approach put every third AI kart into the wall), `exit_speed` behind the ice, `gain`: what a clean run was measured to be worth.
# `brake_for` (first point, last point, m/s) is read by the calibration driver of the reference laps only (ai/navigation.lua). `exit_width`: the last two legs lie beside or on the road.
GLACIER = dict(id='glacier_cut', lane=-7.0, width=5.6, entry_width=9.5, entry_u=.8, confirm_gate=4, nose=16.0, start=22.0, radius=(34.0, 46.0, 32.0), angle=30.0, leg=4.8, bend_speed=17.0,
               open_speed=21.0, exit_speed=24.0, gain=.6, exit_width=13.0, ice=dict(id='glacier_ice', lat=9.5, grip=.7, traction=.25, steer=1.0, charge=1.4))

# The lane of the Lava Vent Bypass: it starts `fork` nodes behind the fork of the leap and ends `merge` nodes behind it, on the lane `lane` of the road at both ends. `mouth`: the straight first leg, beside the road's own bend, `radius` of the two
# bends, `turn` of the first one in degrees (the second one takes what is left). `exit_width`: the last two legs lie on the open road.
VENTS = dict(id='lava_vent_bypass', fork=8, merge=30, lane=-6.5, width=8.0, entry_width=11.0, entry_u=.8, confirm_gate=5, mouth=10.0, radius=(20.0, 18.0), turn=60.0, leg=5.0, speed=24.0, exit_width=13.0, gain=.9)
# The heat fields: (metres along the lane, side: + = the left half, share of the cycle by which it lags)
VENT_HEAT = ((27.0, 1, 0.0), (50.0, -1, .5))


# THE LEADS of the three wide forks (Sprint 6 F05-T15): the route begins `nodes` further up the straight, in the lane `lane` there, so its first metres bring a driver over into the mouth. The mark of the fork, the entry
# gate, the deck, the walls and the dressing stay where they are (`from_fork`). Why: the AI turns towards the first point of a route some 25 m before it. That point used to lie AT the fork, 7 to 8 m beside the racing
# line: half the field crossed the road on the last 20 m, met in the mouth or slid on into its outer wall, and on snow the swing cost the speed the leap needs (a kart that gives the leap up there drives into its rail).
# `straight`: so many points of the mouth lie on the line from the new start to the next one. `mouth`: the lane of the second point, the swing ends one leg later (at 24 to 30 m/s on snow the last bend was too tight).
LEADS = dict(high_road=dict(mark='split_entry', nodes=3, lane=2.0, straight=2), hellfire_leap=dict(mark='leap_entry', nodes=2, lane=-4.0, mouth=-6.5), glacier_cut=dict(mark='glacier_entry', nodes=5, lane=-2.5))
UNLED = {}                              # the points of the routes as they were laid out from the fork on, for the dressing


def lead_in(ctx, r):
    """Start the route `r` earlier on the straight (LEADS). It still ends in the lane it was laid out for."""
    lead = LEADS[r['id']]
    UNLED[r['id']] = [dict(p) for p in r['points']]
    r['end_lane'] = r['start_lane']
    if 'mouth' in lead:
        a, b = r['points'][0], r['points'][-1]
        h, shift, p = math.atan2(b['x'] - a['x'], b['z'] - a['z']), lead['mouth'] - r['end_lane'], r['points'][1]
        p['x'], p['z'] = round(p['x'] + math.cos(h) * shift, 3), round(p['z'] - math.sin(h) * shift, 3)
    ctx.start_earlier(r, lead['nodes'], lead['lane'])
    r['start_lane'] = lead['lane']
    n = lead.get('straight', 0)
    a, b = r['points'][0], r['points'][n + 1]
    whole = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
    for p in r['points'][1:n + 1]:
        u = ((p['x'] - a['x']) * (b['x'] - a['x']) + (p['z'] - a['z']) * (b['z'] - a['z'])) / whole ** 2
        p['x'], p['z'] = round(a['x'] + (b['x'] - a['x']) * u, 3), round(a['z'] + (b['z'] - a['z']) * u, 3)
        p['y'] = round(road_height(ctx, p['x'], p['z'], ctx.marks[lead['mark']] - lead['nodes'], r['exit_node']), 3)


def from_fork(r):
    """The route as it was laid out from the fork on: the dressing measures its metres from there, the lead on the straight before it carries none."""
    return dict(r, points=UNLED[r['id']]) if r['id'] in UNLED else r


def lane_ends(ctx, r, lane):
    """`ctx.route` pins the first and the last point of a route to the centre line of the road at its fork and merge nodes; move both into the route's lane (the profile rows carry the same offset)."""
    pts = r['points']
    for p, node in ((pts[0], r['node']), (pts[-1], r['exit_node'])):
        x, z, yaw = ctx.frame(node)
        p['x'], p['z'] = round(x + math.cos(yaw) * lane, 3), round(z - math.sin(yaw) * lane, 3)
    r['start_lane'] = lane                                    # the validator accepts an end point this far from the road's centre line, inside the road
    return r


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


def road_height(ctx, x, z, first, last):
    """Height of the main road at the point of its centre line nearest to (x, z), searched between nodes `first` and `last` (road nodes are numbered from 1)."""
    best = None
    for i in range(max(1, first - 3), min(len(ctx.nodes) - 1, last + 3)):
        a, b = ctx.nodes[i - 1], ctx.nodes[i]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz or 1.0)))
        d = math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u)
        if best is None or d < best[0]:
            best = (d, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u)
    return best[1]


def high_profile(ctx):
    """[(s, lateral, y relative to the blended road, ai speed, flags)] along the Split chord. The deck height is the road height blended from the fork to the merge plus the relative value;
    the flush rows (profile height None) take the height of the road under them, so a deck that lies over the road is level with it to the centimetre (the blend of the end points is not
    the road: the nodes are not spaced evenly along the chord) and no corner of it floats above or sinks into the surface."""
    c = HIGH
    length = chord(ctx, 'split_entry', 'split_exit')[3]
    first, last = ctx.marks['split_entry'], ctx.marks['split_exit']
    y0, y1 = ctx.y(first), ctx.y(last)
    lane = c['lane']
    rows = [(0.0, lane, None, 21), (c['mouth'], lane, None, 21)] + list(c['profile']) + [(length, lane, None, 21)]

    def flush(s, v):
        x, z, _ = frame(ctx, 'split_entry', 'split_exit', s, v)
        return round(road_height(ctx, x, z, first, last) - (y0 + (y1 - y0) * s / length), 3)

    out = []
    for k, (s, v, y, speed) in enumerate(rows):
        if k and y is None and rows[k - 1][2] is None:                    # a flush run: a row every few metres, so the deck follows the road's own slope
            s0, v0 = rows[k - 1][:2]
            n = max(1, int((s - s0) // c['flush_step']))
            out += [(s0 + (s - s0) * j / n, v0 + (v - v0) * j / n, flush(s0 + (s - s0) * j / n, v0 + (v - v0) * j / n), rows[k - 1][3], {}) for j in range(1, n)]
        out.append((s, v, flush(s, v) if y is None else y, speed, {}))
    return out, length, (y0, y1)


def high_road(ctx):
    rows, length, _ = high_profile(ctx)
    c = HIGH
    r = ctx.route(c['id'], 'HIGH ROAD', 'split_entry', 'split_exit', [(s / length, v, y, speed, flags) for s, v, y, speed, flags in rows], c['width'], kind='bridge', timeout=18,
                  exit_strength=6, exit_duration=.7, reward='high_road', label='HIGH ROAD', ai_trait='risk_tolerance', entry_u=c['entry_u'], entry_width=c['entry_width'],
                  confirm_gate=c['confirm_gate'], ai_hint=dict(risk=.4, time_gain=1.1))
    lane_ends(ctx, r, c['lane'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    lead_in(ctx, r)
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


def high_station(ctx, s):
    """(x, z, y, yaw, grade) of the middle of the High Road deck at chord distance `s`: the frame of the leg `s` lies on, as the deck slab lies there (the Ice Bridge Winds, F05-T10)."""
    rows, length, _ = high_profile(ctx)
    lo, hi = next((a[0], b[0]) for a, b in zip(rows, rows[1:]) if a[0] <= s <= b[0] and b[0] > a[0])
    (x0, z0, _), (x1, z1, _) = (frame(ctx, 'split_entry', 'split_exit', q, high_lateral(ctx, q)) for q in (lo, hi))
    y0, y1, u = high_y(ctx, lo), high_y(ctx, hi), (s - lo) / (hi - lo)
    return x0 + (x1 - x0) * u, z0 + (z1 - z0) * u, y0 + (y1 - y0) * u, math.atan2(x1 - x0, z1 - z0), math.atan2(y1 - y0, math.hypot(x1 - x0, z1 - z0))


# ---------------------------------------------------------------------------------------------------------------- FROSTFIRE LEAP


def leap_profile(length):
    """[(s, lateral, y, ai speed, flags)]: the route polyline in chord coordinates (y above the main road)."""
    c = LEAP
    deck, lip, v = c['deck'], c['ramp'][1], c['lane']
    return [(0.0, v, 0.0, 23, {}), (c['mouth'], v, 0.0, 24, {}), (c['flush'], v, 0.0, 25, {}),
            (c['climb'][1], v, deck, 26, {}),
            (sum(c['ramp']) / 2, v, deck, 26, dict(air=True)),                        # ramp centre: the ramp box is the surface, no generated deck
            (lip, v, deck + c['ramp_height'], 26, dict(air=True)),                    # lip: everything beyond it up to the landing is airborne
            (c['gap'][1], v, deck, 24, {}), (c['platform'][1], v, deck, 22, {}),
            (c['descent'], v, 0.0, 21, {}), (length, v, 0.0, 22, {})]


def hellfire(ctx):
    _, _, _, length = chord(ctx, 'leap_entry', 'leap_exit')
    c = LEAP
    rows = [(s / length, v, y, speed, flags) for s, v, y, speed, flags in leap_profile(length)]
    r = ctx.route(c['id'], 'FROSTFIRE LEAP', 'leap_entry', 'leap_exit', rows, c['width'], kind='bridge', timeout=12, exit_strength=7, exit_duration=.8,
                  reward='leap', label='FROSTFIRE LEAP', ai_trait='jump_confidence', entry_u=c['gate'] / c['mouth'], entry_width=c['entry_width'],
                  ai_min_speed=c['ai_min_speed'], confirm_gate=c['confirm_gate'])
    lane_ends(ctx, r, c['lane'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    lead_in(ctx, r)
    return r


def hellfire_ramps(r):
    """The risk ramp: a route ramp whose frame is the route point at its centre (the first `air` point)."""
    index = next(i for i, p in enumerate(r['points']) if p.get('air'))
    c = LEAP
    return [dict(id='leap_kicker', variant='risk', route=r['id'], point=index, offset=0, length=c['ramp'][1] - c['ramp'][0], width=c['ramp_width'],
                 height=c['ramp_height'], impulse=c['impulse'], body=False)]      # body=False: the ramp stands on the take-off abutment of the destroyed bridge (kit module `ff-leap-takeoff`)


def leap_y(ctx, s):
    """Deck height of the Frostfire Leap above the road at chord distance `s` (the gap interpolates the lip to the landing)."""
    length = chord(ctx, 'leap_entry', 'leap_exit')[3]
    rows = leap_profile(length)
    s = max(0.0, min(rows[-1][0], s))
    for (s0, _, y0, _, _), (s1, _, y1, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            return y0 + (y1 - y0) * (s - s0) / (s1 - s0)
    return 0.0


# ---------------------------------------------------------------------------------------------------------------- GLACIER CUT


def glacier_lane(length):
    """([(s, lateral, AI speed)], first ice point, last ice point): the Glacier Cut in chord coordinates, the points counted from 1. The three arcs turn right, left and right again; what the last one
    lacks to come back to the lane is made up by its own radius, so the run-out lies exactly on the lane of the mouth."""
    c = GLACIER
    turn, lane, slow = math.radians(c['angle']), c['lane'], c['bend_speed']
    rows = [(0.0, lane, c['open_speed']), (c['nose'], lane, c['open_speed']), (c['start'], lane, slow)]
    s, v, yaw = c['start'], lane, 0.0
    ice = []
    for k, (radius, by) in enumerate(zip(c['radius'], (-turn, 2 * turn, -turn))):
        side = 1 if by > 0 else -1                                       # + = to the driver's left, the way the lateral grows
        if k == 2:
            radius = (lane - v) / (1 - math.cos(turn))
        steps = max(2, round(radius * abs(by) / c['leg']))
        if k == 1:
            ice.append(len(rows))
        for i in range(1, steps + 1):
            y = yaw + by * i / steps
            rows.append((s + (math.sin(y) - math.sin(yaw)) * radius * side, v + (math.cos(yaw) - math.cos(y)) * radius * side, slow))
        s, v, yaw = *rows[-1][:2], yaw + by
        if k == 1:
            ice.append(len(rows))
    assert rows[-1][0] < length - 8.0, 'the Glacier Cut has no run-out: its last arc ends at %.1f of %.1f m' % (rows[-1][0], length)
    rows.append((length, lane, slow))
    return [(s, v, c['exit_speed'] if i >= ice[1] - 1 else speed) for i, (s, v, speed) in enumerate(rows)], ice[0], ice[1]          # behind the ice the floor is dry: full throttle


def glacier(ctx):
    c = GLACIER
    _, _, _, length = chord(ctx, 'glacier_entry', 'glacier_exit')
    lane, first, last = glacier_lane(length)
    rows = [(s / length, v, 0, speed) for s, v, speed in lane]
    r = ctx.route(c['id'], 'GLACIER CUT', 'glacier_entry', 'glacier_exit', rows, c['width'], kind='corridor', timeout=10, exit_strength=11, exit_duration=1.6,
                  reward='glacier', label='GLACIER CUT', ai_trait='drift_skill', ai_hint=dict(time_gain=c['gain']), entry_width=c['entry_width'], entry_u=c['entry_u'], ai_line_mistakes=3.0,
                  wall_penalty=dict(min_severity=3.0, speed_factor=.2, cooldown=1.0, fast=dict(speed=20.0, severity=1.0)), confirm_gate=c['confirm_gate'], brake_for=[2, last + 1, c['bend_speed']], exit_width=c['exit_width'])
    r['ice'] = dict(c['ice'], **{'from': first, 'to': last}, width=c['width'] + .4)
    lane_ends(ctx, r, c['lane'])
    r['openings'] = ctx.corridor_walls(r, 2.4)          # a corridor's own walls: ctx.route computed the openings for the pinned end points, the lane moved them
    lead_in(ctx, r)
    return r


# ---------------------------------------------------------------------------------------------------------------- LAVA VENT BYPASS


def vent_lane(ctx):
    """[(x, z)]: the lane of the bypass in world coordinates, two arcs joined by a straight whose length, like the run-out behind the second arc, follows from the two ends."""
    c = VENTS
    a, b = ctx.marks['vent_entry'], ctx.marks['vent_exit']

    def start(node):
        x, z, yaw = ctx.frame(node)
        return x + math.cos(yaw) * c['lane'], z - math.sin(yaw) * c['lane'], yaw

    def along(yaw):
        return math.sin(yaw), math.cos(yaw)

    def arc(x, z, yaw, by, radius):                            # a bend to the right, from (x, z) and heading `yaw` on
        n = max(2, round(radius * by / c['leg']))
        cx, cz = x - math.cos(yaw) * radius, z + math.sin(yaw) * radius
        return [(cx + math.cos(yaw - by * i / n) * radius, cz - math.sin(yaw - by * i / n) * radius) for i in range(1, n + 1)]

    (x0, z0, y0), (x1, z1, y1) = start(a), start(b)
    turn = math.radians(c['turn'])
    rest = (y0 - y1) % (2 * math.pi) - turn
    middle = y0 - turn
    mouth = (x0 + along(y0)[0] * c['mouth'], z0 + along(y0)[1] * c['mouth'])
    one, two = arc(*mouth, y0, turn, c['radius'][0]), arc(0.0, 0.0, middle, rest, c['radius'][1])
    rx, rz = x1 - one[-1][0] - two[-1][0], z1 - one[-1][1] - two[-1][1]
    (ax, az), (bx, bz) = along(middle), along(y1)
    det = ax * bz - az * bx
    straight, out = (rx * bz - rz * bx) / det, (ax * rz - az * rx) / det
    assert straight > 12.0 and out > 4.0, 'the Lava Vent Bypass has no straight (%.1f m) or no run-out (%.1f m)' % (straight, out)
    n = max(1, round(straight / 8.0))
    line = [(one[-1][0] + ax * straight * i / n, one[-1][1] + az * straight * i / n) for i in range(1, n + 1)]
    return trim_nose(ctx, [(x0, z0), mouth] + one + line + [(line[-1][0] + x, line[-1][1] + z) for x, z in two] + [(x1, z1)])


def beyond_road(ctx, x, z):
    """Metres from (x, z) to the edge of the asphalt between the fork and the merge of the bypass (negative on the road)."""
    best = math.inf
    for i in range(ctx.marks['vent_entry'] - 4, ctx.marks['vent_exit'] + 3):
        a, b = ctx.nodes[i - 1], ctx.nodes[i]
        dx, dz = b['x'] - a['x'], b['z'] - a['z']
        u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) - (a['width'] + (b['width'] - a['width']) * u) / 2)
    return best


def trim_nose(ctx, points):
    """The left-hand wall of the bypass ends where it meets the asphalt of the road it comes back to. Walls are cut per leg: the point of the second bend behind that place moves back onto it, or the last piece
    would reach 1.4 m onto the road, across the way of the karts that hug the inside of the loop."""
    beside = VENTS['width'] / 2 + .35
    for i in range(len(points) // 2, len(points) - 1):
        (ax, az), (bx, bz) = points[i], points[i + 1]
        yaw = math.atan2(bx - ax, bz - az)
        for k in range(1, 41):
            u = k / 40
            x, z = ax + (bx - ax) * u, az + (bz - az) * u
            if beyond_road(ctx, x + math.cos(yaw) * beside, z - math.sin(yaw) * beside) < .25:
                return points[:i + 1] + [(x, z)] + points[i + 2:]
    raise ValueError('the bypass never comes back to the road')


def on_lane(points, s):
    """(x, z, heading) at `s` metres along a polyline."""
    for (ax, az), (bx, bz) in zip(points, points[1:]):
        leg = math.hypot(bx - ax, bz - az)
        if s <= leg:
            return ax + (bx - ax) * s / leg, az + (bz - az) * s / leg, math.atan2(bx - ax, bz - az)
        s -= leg
    raise ValueError('beyond the end of the lane')


def vents(ctx):
    c = VENTS
    ctx.marks['vent_entry'], ctx.marks['vent_exit'] = ctx.marks['leap_entry'] + c['fork'], ctx.marks['leap_entry'] + c['merge']
    x, z, heading, length = chord(ctx, 'vent_entry', 'vent_exit')
    s, k = math.sin(heading), math.cos(heading)
    rows = [(((px - x) * s + (pz - z) * k) / length, (px - x) * k - (pz - z) * s, 0, c['speed']) for px, pz in vent_lane(ctx)]
    r = ctx.route(c['id'], 'LAVA VENT BYPASS', 'vent_entry', 'vent_exit', rows, c['width'], kind='corridor', timeout=14, exit_strength=6, exit_duration=.8, reward='vents', label='LAVA VENT BYPASS',
                  ai_trait='risk_tolerance', ai_hint=dict(time_gain=c['gain']), entry_width=c['entry_width'], entry_u=c['entry_u'], confirm_gate=c['confirm_gate'], exit_width=c['exit_width'],
                  wall_penalty=dict(min_severity=3.0, speed_factor=.2, cooldown=1.0))
    lane_ends(ctx, r, c['lane'])
    r['openings'] = ctx.corridor_walls(r, 2.4)
    return r
