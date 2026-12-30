"""CATWALK CUT (Polish 3): the optional Razorline shortcut: a short technical line, a climb, the RISK JUMP and a clean re-entry.

Distances are metres along the chord from the fork (`cut_entry`) to the merge (`cut_exit`, 123 m away). The route data (here) and the dressing
(razorline_dress_cut.py) read the same numbers, so retuning the cut moves its deck, ramp and kit modules together.

  chord s   0 ... 12      mouth: flared entry on the road level, gate at 10.2 m
           15 / 22        two small kinks (the technical line: 0.8 and 0.7 m, under 20 degrees, so the deck pieces and their kerbs join without a visible corner), deck still flush with the road
           24 ... 44      climb to the deck (3 m, two 10 m modules)
           44 ... 52      the ramp (1.7 m high), lip at 52
           52 ... 74      THE GAP, 22 m of nothing: a kart needs about 17 m/s at the lip, the infield (fire, machinery) is 3 m below
           74 ... 87      landing platform, flat, the same 5.8 m as the deck
           87 ... 104     descent back to the road level (two 8.5 m modules)
          104 ... L       flush with the main road: the merge (barrier openings are cut by Ctx.corridor_walls)

The deck is 5.8 m wide (the safe loop is 14 m). Flight time over the gap is about 1.2 s (impulse 9.0 at the kart's 1.65 g): a kart at 22 m/s
lands at s = 73 + 22 = 95 - 22 + ... on the platform; at the 38 m/s boost cap it still lands on the descent deck, so overshooting is never a fall;
below about 16 m/s the kart falls short, lands in the walled pit and is recovered by the shared off-road watchdog or the human's recover key.

Rule that shaped the numbers: the deck is at road level (y = 0) wherever it comes near the main road (fork and merge), otherwise a deck
that stands above the road would trap karts of the main line beneath it. The safe loop (`DETOUR` in razorline_riot.py) bulges outward so that the
chord stays 5.7 m or more clear of the road between s = 23 and s = 100: the whole elevated part (climb ... descent) lies inside that window.
"""
import math
from layout_path import distance

CUT = dict(width=5.8, entry_width=9.0, gate=10.2, mouth=12.0, kink=((15.0, .8), (22.0, -.7)), climb=(24.0, 44.0), deck=3.0,
           ramp=(44.0, 52.0), ramp_height=1.7, ramp_width=5.0, impulse=9.0, gap=(52.0, 74.0), platform=(74.0, 87.0), descent=17.0,
           # the gap needs about 15 m/s at the lip and the 30 m of climb and ramp add speed; a bot slower than this at the fork stays on the loop
           ai_min_speed=16.0,
           # the route gate whose crossing announces the entry: gate 4 stands at the second kink (22 m), 11 m from the safe loop, so a kart that only drives the loop
           # through the shared first metres never enters the route (no cue, no attempt, no failure). Gate 1 is the mouth, gate 2 the end of the flare, gate 3 the first kink
           # (which stands only 6.9 m from the loop since the kinks were eased to 0.8 m: a kart on the outer lane of the loop could still cross it).
           confirm_gate=4)
ROUTE_ID = 'catwalk_cut'                          # the stable id (tests, nav pin, results, saves); the driver sees OVERDRIVE DECK, on the signs and in the section banner
DISPLAY_NAME = 'OVERDRIVE DECK'                  # what the driver sees for the route (R02-T06): the raised deck with the risk jump
MERGE_TAIL = 8                # nodes before the merge where the route leaves its straight chord and follows the road (R02-T06): a deck that stays straight meets the right-hand sweeper at 20 degrees
FLUSH = .025                  # height of the deck over the asphalt where it lies on the road (mouth, kinks, merge)


def chord(ctx):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks['cut_entry'] - 1], ctx.nodes[ctx.marks['cut_merge'] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def tail(ctx):
    """[(s, lateral, y, ai speed, flags)]: the last MERGE_TAIL nodes of the route in chord coordinates. The chord is straight, the road bends right behind the hairpin of the loop, so a straight
    deck would reach the merge node at the bend angle (20 degrees at node 263). From the node where the chord lies on the road's right half the route follows the road instead: its lateral offset from
    the road centre eases (smoothstep) from the chord's own offset to zero at the merge, so it joins tangent and the closing angle never exceeds about 14 degrees."""
    ax, az, heading, _ = chord(ctx)
    ux, uz = math.sin(heading), math.cos(heading)
    rx, rz = uz, -ux
    merge = ctx.marks['cut_merge']
    first = merge - MERGE_TAIL
    x, z, yaw = ctx.frame(first, 0, 0)
    base = -((x - ax) * rx + (z - az) * rz) / (math.cos(yaw) * rx - math.sin(yaw) * rz)         # lateral of the chord line along the road normal at `first`
    rows = []
    for k in range(first, merge):
        f = (k - first) / (merge - first)
        x, z, _ = ctx.frame(k, 0, base * (1 - f * f * (3 - 2 * f)))
        rows.append(((x - ax) * ux + (z - az) * uz, (x - ax) * rx + (z - az) * rz, FLUSH, 22, {}))
    return rows


def profile(length, ending=()):
    """[(s, lateral, y, ai speed, flags)]: the route polyline in chord coordinates (y above the main road, which is flat here). The deck lies FLUSH (y = FLUSH, 2.5 cm above the asphalt) wherever it overlaps
    the road: the painted lane of the fork and the deck pieces that straddle the road edge then never share a plane with the asphalt (no z-fighting; a kart rides over 2.5 cm without noticing)."""
    c = CUT
    deck, lip = c['deck'], c['ramp'][1]
    out = [(0.0, 0.0, FLUSH, 22, {}), (c['mouth'], 0.0, FLUSH, 22, {})]
    out += [(s, v, FLUSH, 22, {}) for s, v in c['kink']]
    out += [(c['climb'][0], 0.0, FLUSH, 23, {}), (c['climb'][1], 0.0, deck, 25, {}),
            (sum(c['ramp']) / 2, 0.0, deck, 25, dict(air=True)),                # ramp centre: the ramp box is the surface, no generated deck
            (lip, 0.0, deck + c['ramp_height'], 25, dict(air=True)),            # lip: everything beyond it up to the landing is airborne
            (c['gap'][1], 0.0, deck, 23, {}), (c['platform'][1], 0.0, deck, 22, {}),
            (c['platform'][1] + c['descent'], 0.0, FLUSH, 21, {})] + list(ending) + [(length, 0.0, FLUSH, 22, {})]
    return out


def route(ctx):
    _, _, _, length = chord(ctx)
    rows = [(s / length, v, y, speed, flags) for s, v, y, speed, flags in profile(length, tail(ctx))]
    r = ctx.route(ROUTE_ID, DISPLAY_NAME, 'cut_entry', 'cut_merge', rows, CUT['width'], kind='bridge', timeout=10,
                  exit_strength=9, exit_duration=1.0, reward='catwalk', label=DISPLAY_NAME, ai_trait='shortcut_usage',
                  entry_u=CUT['gate'] / CUT['mouth'], entry_width=CUT['entry_width'], ai_min_speed=CUT['ai_min_speed'],
                  confirm_gate=CUT['confirm_gate'])
    r['openings'] = ctx.corridor_walls(r, 1.4)
    return r


def ramps(r):
    """The risk ramp: a route ramp whose frame is the route point at its centre (the first `air` point)."""
    index = next(i for i, p in enumerate(r['points']) if p.get('air'))
    return [dict(id='cut_kicker', variant='risk', route=r['id'], point=index, offset=0, length=CUT['ramp'][1] - CUT['ramp'][0],
                 width=CUT['ramp_width'], height=CUT['ramp_height'], impulse=CUT['impulse'])]


def frame(ctx, s, lateral=0.0):
    """World (x, z, heading) at `s` metres along the chord and `lateral` metres to its right."""
    x, z, heading, _ = chord(ctx)
    return (x + math.sin(heading) * s + math.cos(heading) * lateral, z + math.cos(heading) * s - math.sin(heading) * lateral, heading)


def deck_y(ctx, s):
    """Deck height above the road at chord distance `s`, interpolated on the route profile (the gap interpolates the lip to the landing)."""
    rows = profile(chord(ctx)[3], tail(ctx))
    s = max(0.0, min(rows[-1][0], s))
    for (s0, _, y0, _, _), (s1, _, y1, _, _) in zip(rows, rows[1:]):
        if s0 <= s <= s1 and s1 > s0:
            return y0 + (y1 - y0) * (s - s0) / (s1 - s0)
    return 0.0


def keep_out(track, x, z, before=48.0, after=30.0, left=-2.0, right=18.0):
    """True when (x, z) lies in the mouth cone of the cut: the right of the road from `before` m ahead of the fork to `after` m past it.
    Boards, walls and pylons stay out of it, so the gate and the aprons are the first thing a driver reads at the fork."""
    r = next((q for q in track.get('shortcuts', []) if q['id'] == ROUTE_ID), None)
    if r is None:
        return False
    a, b = r['points'][0], r['points'][-1]
    h = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    dx, dz = x - a['x'], z - a['z']
    s, v = dx * math.sin(h) + dz * math.cos(h), dx * math.cos(h) - dz * math.sin(h)
    return -before <= s <= after and left <= v <= right
