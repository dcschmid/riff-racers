"""THUNDERFORGE shortcuts, each described once (the route data here, the dressing in machine_reign_dress*.py reads the same numbers).

ANVIL PASSAGE (route id `furnace_cut`, `corridor`, forge level, 113 m chord): through the furnace hall instead of around its loop. Sprint 6 T04-T05: it was a free bonus (a nearly straight
line with +-2 m kinks, 6.2 m wide, a wall had to be hit from 6.5 m/s to count; 512 of 512 AI entries completed, every gamepad run at 14 to 25 m/s, too). It now runs straight at a giant anvil:
35 m of sight to brake, one tight bend of 47 degrees to the left in front of the anvil (radius 12 m), an open right-hander around its horn (radius 18 m) and a run back onto the chord, the last 20 m straight.
6.0 m wide. A kart that brakes to 16-18 m/s drives through cleanly and gets the exit boost, which is most of the reward (12 m/s for 1.6 s); one that keeps 22 m/s hits the wall, and a hit from 5.5 m/s (a slightly unsteady hand at 16 m/s
scrapes with up to 5.1, a kart without braking hits with 5.8 to 9) forfeits the cut, takes 80 % of the speed (the most the validator allows) and damages the tyres (the shared rules of pit/damage.lua). The first version had a right-hander of 11 m radius: every engine run that braked for the signed bend crashed at the
unsigned one behind it. The legs of the arcs are about 5 m long, 23 degrees at most between two of them: 95 % of the race AI's entries failed on a plain 51 degree kink.
`fall_node`: a kart that falls off the bridge rolls on through the gorge under the loop; without the field it was set back beside the place where it came to rest and was 1.2 to 2 s faster than on the road.
`exit_width`: behind the walls the last 20 m lie on the road, a kart that runs wide there (clean runs are carried up to 2 m, an unsteady one 3 m) has driven the cut and keeps it.
`brake_for` (first point, last point, m/s) is read by the calibration driver of the reference laps only (ai/navigation.lua), which cannot brake for a bend by itself. The old name stays as the route id (tests, telemetry, results, challenge `furnace_runner`); the display name is ANVIL PASSAGE.

MAINTENANCE TUNNEL (`corridor`, 12 m level, 52 m chord): the hairpin has a 26 m radius and is the slowest corner of the lap; the tunnel is a 5.6 m wide gallery through its
neck with a slight S, dark but lit by lamps. About 1.5 s faster than the hairpin, and the least forgiving cut of the lap.

STORMWALK CONNECTOR (route id `broken_bridge`, `bridge` with a route ramp, 142 m chord): the old gorge bridge is cut in two, and the storm blows across it. Sprint 6 T04-T06: it was a free
bonus of about 3 s (417 of 417 AI entries completed, every gamepad run from 16 m/s); a crosswind field now lies on its climb (machine_reign_hazards.WIND). The route id stays (tests,
telemetry, results, saves). Distances are metres along the chord from the fork (`bridge_entry`) to the merge
(`bridge_exit`):

  chord s -30 ... 0      the lead: the route starts two nodes up the road, on its centre line (Sprint 6 T04-T15, `Ctx.start_earlier`)
            0 ... 9.9    mouth: flared entry on the road level, gate at 7.9 m (2 m before the next one: two gates closer than a step of driving are crossed at once and the second is missed)
           17 / 24       two small kinks away from the safe loop, deck still flush with the road; 8 degrees at most (T04-T15): with 19 degrees 4 m behind the mouth the AI braked and the kart behind ran into it
           30 ... 52     the climb onto the bridge deck (2 m above the plateau)
           33.5 ... 41.5 the crosswind (hazard H4), on a cycle of 6 s
           52 ... 60     the ramp (1.9 m high), lip at 60: the end of the intact bridge
           60 ... 80     THE GAP, 20 m of nothing: the collapsed bays of the bridge, the gorge is 22 m deep under it
           80 ... 96     landing platform, flat, the deck height, 1.9 m below the lip; under its front edge the ABUTMENT, a wall down to the gorge
           96 ... 113    descent back to the road level
          113 ... L      flush with the main road: the merge (barrier openings are cut by Ctx.corridor_walls)

WHERE THE CUTS LEAVE AND REJOIN THE ROAD (Sprint 6 T04-T15, twelve karts). The Anvil Passage and the tunnel come back on the outside of a bend, where the road karts drive up to 3.5 m outside, and ran on to
the centre of the road. `merge` = the points that replace the rest of the line from number `merge_from` on, [(nodes after the exit mark, metres to the driver's left)]: the first one stands where the walls end
at the edge of the asphalt (before, wall pieces stood up to .9 m on the road), the second one on the outer lane, parallel to the road and .4 m inside its edge, so the lane is painted there and has no kerbs.
At the bridge the karts of two lanes both steered for the mouth right in front of it; with the route two nodes longer (`lead`) they come together on the straight, and the first kink is gentle enough not to brake for.
The end of the bridge stays in the middle of the road: two other ends gained nothing. The numbers: docs/worlds/machine-reign.md, "Twelve karts at the cuts".

THUNDER DROP (jump J1, ramp id `bridge_kicker`, Sprint 6 T04-T07): this jump. The ground model puts a kart that is up to 1 m below a surface on top of it, so with the edge at 82 m and
nothing under it a kart with 16.4 to 17.5 m/s at the lip was lifted up to 1.2 m onto the platform in one step, and a slower one flew through the platform and its pier. Now the edge stands where
a kart with 16.4 m/s arrives at deck height (80 m, the same speed is needed as before) and the abutment under it stops whoever comes in lower: it falls in front of the pier.
A kart needs about 16.5 m/s at the lip; the 22 m of climb and ramp add speed. Below that it falls into the gorge and is recovered by the shared watchdog. The loop bulges
outward (the arcs in machine_reign.py) so the elevated part of the chord stays more than 5.7 m clear of the main road.
"""
import math
from layout_path import distance

# The lane of the Anvil Passage: corners in chord coordinates (metres from the fork, metres to the right of the chord = the driver's left), each driven as an arc of `radius` with legs of about 5 m.
ANVIL = dict(id='furnace_cut', name='ANVIL PASSAGE', width=6.0, entry_width=9.5, entry_u=.85, confirm_gate=3, corners=((40.0, 0.0), (53.0, 14.0), (87.5, 0.0)), radius=(12.0, 18.0, 28.0), leg=5.0,
             mouth=16.0, straight=99.0, exit_width=13.0, bend_speed=17.0, exit_speed=20.0, brake_for=[3, 8, 16.0],
             merge_from=12, merge=((-2.4, 7.6), (-1, 4.5)))
TUNNEL = dict(id='maintenance_cut', width=5.6, entry_width=9.0, entry_u=.8, confirm_gate=3, kink=((.36, 1.0), (.64, -1.0)),
              speeds=(20, 19, 17.5, 17.5, 18.5, 19.5, 20.5, 21), merge_from=5, merge=((-2.2, 6.0), (-1, 3.7)))
BRIDGE = dict(id='broken_bridge', name='STORMWALK CONNECTOR', width=5.8, entry_width=9.0, gate=7.9, mouth=9.9, kink=((17.0, -1.0), (24.0, -.5)), climb=(30.0, 52.0), deck=2.0,
              ramp=(52.0, 60.0), ramp_height=1.9, ramp_width=5.0, impulse=9.2, gap=(60.0, 80.0), platform=(80.0, 96.0), descent=17.0,
              fall_back=66.0,                           # who falls off is set back to the loop this many metres behind the fork, no further on (Sprint 6 T04-T06, `fall_node`)
              abutment=dict(width=7.0, below=.2, depth=.4),   # the wall under the landing edge: its face where the road surface begins (.4 m before the edge), its top this far under the deck plane. Lower or farther out, a kart that scrapes over it is lifted .8 m
              ai_min_speed=17.0, lead=2, confirm_gate=6)        # gate 6 is the first one wholly beside the road: gate 4 reached 3.9 m and gate 5 1.0 m onto it, a kart that ran wide on the loop
                                                       # crossed them, "entered" the cut and got the tyre damage of a failed one (rework package after C03-T16; the rule: tests/track_elements.lua)


def chord(ctx, a_key, b_key):
    """(x, z, heading, length) of the straight from the fork to the merge."""
    a, b = ctx.nodes[ctx.marks[a_key] - 1], ctx.nodes[ctx.marks[b_key] - 1]
    return a['x'], a['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), distance(a, b)


def merged(ctx, r, c):
    """The corridor `r` with its points from number `merge_from` on moved to the outer lane of the road (`merge` of the cut), and the openings of the barrier that belong to the moved line."""
    ctx.merge_lane(r, c['merge_from'], c['merge'])
    r['openings'] = ctx.corridor_walls(r, 2.4)          # the margin Ctx.route uses for a corridor
    return r


def corridor(ctx, c, name, entry, exit_, label, reward, trait, wall):
    s = c['speeds']
    rows = [(0.0, 0, 0, s[0]), (.14, 0, 0, s[1])] + [(u, v, 0, s[2 + k]) for k, (u, v) in enumerate(c['kink'])] + [(.82, 0, 0, s[2 + len(c['kink'])]), (.92, 0, 0, s[3 + len(c['kink'])]), (1.0, 0, 0, s[-1])]
    r = ctx.route(c['id'], name, entry, exit_, rows, c['width'], kind='corridor', timeout=9, exit_strength=5, exit_duration=.5,
                  reward=reward, label=label, ai_trait=trait, entry_width=c['entry_width'], entry_u=c['entry_u'],
                  wall_penalty=wall, confirm_gate=c['confirm_gate'])
    return merged(ctx, r, c)


def anvil_lane(length):
    """[(s, lateral, AI speed)] of the Anvil Passage: every corner of ANVIL as an arc, the two tight ones at `bend_speed`, the last one (22 degrees) at `exit_speed`."""
    c = ANVIL
    corners = [(0.0, 0.0), *c['corners'], (length, 0.0)]
    rows = [(0.0, 0.0, 21.0), (c['mouth'], 0.0, 21.0)]
    for a, b, d, radius in zip(corners, corners[1:], corners[2:], c['radius']):
        before, after = math.atan2(b[1] - a[1], b[0] - a[0]), math.atan2(d[1] - b[1], d[0] - b[0])
        turn, side = after - before, 1 if after > before else -1
        reach = radius * math.tan(abs(turn) / 2)                         # the arc starts and ends this far from the corner
        s0, v0 = b[0] - math.cos(before) * reach, b[1] - math.sin(before) * reach
        cs, cv = s0 - math.sin(before) * radius * side, v0 + math.cos(before) * radius * side
        steps = max(1, round(radius * abs(turn) / c['leg']))
        for i in range(steps + 1):
            yaw = before + turn * i / steps
            rows.append((cs + math.sin(yaw) * radius * side, cv - math.cos(yaw) * radius * side, c['bend_speed'] if abs(turn) > .5 else c['exit_speed']))
    return rows + [(c['straight'], 0.0, 21.0), (length, 0.0, 21.0)]


def furnace(ctx):
    c = ANVIL
    _, _, _, length = chord(ctx, 'furnace_entry', 'furnace_exit')
    rows = [(s / length, v, 0, speed) for s, v, speed in anvil_lane(length)]
    r = ctx.route(c['id'], c['name'], 'furnace_entry', 'furnace_exit', rows, c['width'], kind='corridor', timeout=9, exit_strength=12, exit_duration=1.6, reward='furnace', label=c['name'],
                  ai_trait='drift_skill', entry_width=c['entry_width'], entry_u=c['entry_u'], ai_line_mistakes=3.0, wall_penalty=dict(min_severity=5.5, speed_factor=.2, cooldown=1.0),
                  confirm_gate=c['confirm_gate'], brake_for=c['brake_for'], exit_width=c['exit_width'])
    return merged(ctx, r, c)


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
    r = ctx.route(c['id'], c['name'], 'bridge_entry', 'bridge_exit', rows, c['width'], kind='bridge', timeout=10, exit_strength=7, exit_duration=.8,
                  reward='bridge', label=c['name'], ai_trait='shortcut_usage', entry_u=c['gate'] / c['mouth'], entry_width=c['entry_width'],
                  ai_min_speed=c['ai_min_speed'], confirm_gate=c['confirm_gate'], fall_node=ctx.node_after(ctx.marks['bridge_entry'], c['fall_back']))
    ctx.start_earlier(r, c['lead'])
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
