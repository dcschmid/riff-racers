"""IRON CHORUS: Heavy-Metal festival x steelworks x arcade arena, a ring around the Main Stage (about 1.96 km, ~78 s).

The lap follows the track map of the Iron Chorus concept card (docs/worlds/iron-chorus.md, "Layout V6"): the Main Stage stands at the end of the start
straight and every section circles it. ARENA (start straight, left sweep under the LED wall) -> AMP CANYON (west bank: amp hairpin, a long run north,
the big S with the Amp Cut) -> GUITAR BRIDGE (north-west: loading spiral over the canyon exit, then body, neck and headstock run east along the top, a
curving descent on piers around the north-east corner) -> STEELWORKS (a long diagonal south-west across the infield: presses, slag belt, forge twist) ->
BACKSTAGE (left turn at the centre, loop around the crew compound with the Backstage Bridge) -> SPEAKER JUMP (an outer sweep and the long diagonal
back to the south-west, twin ramps on a plateau) -> MAIN STAGE FINALE (the U-turn at the bottom onto the start straight in front of the stands).
"""
import math
from layout_path import Path as Line
import pit_data
from tracks import iron_chorus_pit
from tracks import iron_chorus_hazards as traps

META = dict(id='iron_chorus', world_id='metal', laps=3, max_grid_size=12, width=16, shoulder=4)
SECTIONS = {
    'arena': ('FESTIVAL ARENA', 'Packed stands, flame towers and the LED wall of the Main Stage'),
    'canyon': ('AMP CANYON', 'A hairpin, a fast run and a big S between towering amplifier walls'),
    'guitar': ('GUITAR BRIDGE', 'Climb over the giant guitar and race along its neck'),
    'forge': ('STEELWORKS', 'Forge presses, conveyor lanes and a technical twist'),
    'backstage': ('BACKSTAGE', 'A loop around the crew compound and an open service bridge across it'),
    'jump': ('SPEAKER JUMP', 'Twin ramps between giant speaker towers'),
    'finale': ('MAIN STAGE FINALE', 'The closing sweep back onto the Main Stage straight'),
    'pit': ('START GRID', 'Grid in front of the Main Stage'),
}
LOOP_R = 27.0                                   # radius of the loading spiral around the guitar body
PIT_RUN = 42.0                                  # run from the finale sweep to the finish line
# Sprint 6 I01-T16 (owner: "not too boring"): the kart turns hard enough to take any bend flat out whose driven line is wider than ~18 m (25 m/s at
# steering_strength x steering_high_speed = 1.4 rad/s), and every bend of the lap was 22-44 m on a 14-18 m road. Two bends now TIGHTEN: they keep their
# opening radius, close to 13 m and hold it on a road narrowed to 13 m at the apex (outer line 19.5 m) that opens to 15 m at the exit (in a lap-1 pack the AI was pushed
# onto the shoulder of a 13 m exit and recovered), so a kart off the perfect line has to drift or lift; the AI
# brakes to ~20 m/s there. Both keep their end point and heading (the straight before and after absorb the difference, solved numerically),
# so the rest of the ring does not move: the ARENA sweep under the Main Stage (was 165 deg at r 42) and the top of the loading spiral (was 280 deg at r 27).
# (angle deg, radius, radius at the end, width, AI speed, node step m); the straights before/after: arena `straight`/`lead`, spiral RUN_UP/OVERPASS.
# The tight pieces are sampled every 2.4 m (at the default 4.8 m a 13 m bend would be drawn in 20-degree facets).
SWEEP = ((105.0, 50.0, 50.0, 16, 19, 4.8), (20.0, 50.0, 13.0, (16, 13), (19, 18), 2.4), (40.0, 13.0, 13.0, (13, 15), 18, 2.4))
SPIRAL = ((220.0, 27.0, 27.0, 16, 22, 4.8), (20.0, 27.0, 13.0, (16, 13), (22, 18), 2.4), (40.0, 13.0, 13.0, (13, 15), 18, 2.4))
RUN_UP = 26.7831                                # run-up before the loading spiral (the canyon exit it later crosses; was 32 m before I01-T16)
OVERPASS = 35.4676                              # deck from the spiral over the canyon exit (was 24 m before I01-T16), then 16 m to the guitar body
# Connecting geometry between the feature kernels, fitted to the track map of the concept card (angles in degrees, + right; lengths and radii in m).
# The kernels themselves (spiral, S, twist, bulge, ramps) are written out in build(); a retune of this table moves the whole ring and the closure
# solver re-closes it with the three free lengths/angle in GUESS. I01-T16: `straight` was 108 and `lead` 20 with the plain 165-degree sweep.
LAYOUT = dict(straight=99.0619, sweep=165.0, lead=37.4110, hairpin=174.3, run=70.2, descent=37.3, bend=21.0, corner=118.1, corner_r=30.0, left=75.9,
              left_r=26.0, outer=104.2, outer_r=30.0, finale=100.0, finale_r=34.9, finale_run=0.0)
START = (0.0, 0.0, 0.0)
GUESS = (10.0, 10.0, -65.7)
BOUNDS = [(0, 300), (0, 300), (-90, 90)]


# (u along the chord, v lateral right+, y, AI speed) of the Foundry Lane (Amp Cut) corridor, Sprint 6 I01-T05 follow-up: behind the 29 m mouth leg
# (unchanged, so the entry gate stays put) an S of 5-8 m legs swings 4.5 m east, 3 m west and back onto the chord 25 m before the merge.
FOUNDRY_LANE = [(0, 0, 0, 21), (0.25, 0, 0, 21), (0.318, 1.5, 0, 21), (0.386, 4.0, 0, 20), (0.455, 4.5, 0, 20), (0.524, 2.0, 0, 20), (0.584, -1.5, 0, 20), (0.635, -2.9, 0, 20), (0.687, -2.9, 0, 20), (0.73, -1.7, 0, 20), (0.781, -0.3, 0, 20.5), (0.876, 0, 0, 21), (1, 0, 0, 21)]
# Sprint 6 I01-T06, BACKSTAGE BRIDGE (route id backstage_cut, the chord is 100.2 m): (s m, v m right+, y m, AI speed[, flags]). Walled mouth, a solid
# 14 % ramp (s 26-36), the OPEN deck over the crew yard (s 36-66, a 2.3 m crest, a gentle 0.7 m bend), a solid ramp down (66-76) and a walled run
# into the merge. Off the open deck the kart falls into a closed pit: the route fails (routes.lua "deck") and the kart is recovered.
BACKSTAGE_BRIDGE_M = [(0, 0, 0, 21), (16, 0, 0, 21), (26, 0, 0, 20.5), (31, 0, .4, 20), (36, 0, 1.1, 19.5, dict(open=True)),
                      (41, .3, 1.75, 19.5, dict(open=True)), (46, .6, 2.15, 19.5, dict(open=True)), (51, .7, 2.3, 19.5, dict(open=True)),
                      (56, .6, 2.15, 19.5, dict(open=True)), (61, .3, 1.75, 19.5, dict(open=True)), (66, 0, 1.1, 19.5), (71, 0, .4, 19.5),
                      (76, 0, 0, 19), (84, 0, 0, 19), (92, 0, 0, 20), (100.2, 0, 0, 21)]


# IRON LEAP (Sprint 6 I01-T07): the deck gap behind the risk ramp of the Speaker Jump, in nodes after the ramp node (the plateau nodes are 6 m apart there: the lip of
# the 12 m ramp is node +1, the gap ends 30 m after the ramp centre, node +5), `inner` = where the safe bridge ends (metres from the centre line toward the infield),
# `funnel` = the infield barrier comes in to the road edge from node -3 (full shoulder) to node -1 (road edge), so nobody drives past the ramp into the pit.
# Engine-measured (I01-T07, tools/validation/ramp_probe.py): at 14 m/s the kart drops into the 24 m pit, from 15 m/s it reaches the far deck (air time 1.57 s);
# the AI takes the risk ramp only from IRON_LEAP_AI_MIN_SPEED, with margin for a slower kart in the flight.
IRON_LEAP_PIT = dict(nodes=(1, 5), inner=4.0, funnel=(-3, -1))
IRON_LEAP_AI_MIN_SPEED = 19.0

# BACKSTAGE STEP (Sprint 6 I01-T08, J2): a small service jump of its own, a bridge route beside the forge twist (the rhythm chicane of the Steelworks, the last
# section before the Backstage). The twist bulges 9.6 m to the left; the route forks at `twist_start` (the road starts its left bend, the route leaves it at
# 10 degrees to the right), jumps where it is furthest from the road and merges at `press_b`, in front of the second press row. (s m along the chord, v m right+,
# y m, AI speed[, flags]): flat mouth, a 6 m kicker straight from the ground (1.4 m, lip at s 27.5), a 7.5 m gap over the low CABLE TRENCH (a closed pit,
# `deck_pit`: walls on the ground beside the airborne legs), a 3 m landing platform at the lip's height, down (22 %) and back onto the road in a long flat S
# (no kink over 10 degrees, the last leg meets the road at 7 degrees). Falling short lands in the trench: the route fails, the platform's face is a wall across the
# trench (track_geometry.route_walls) and the off-track watchdog recovers the kart. The platform stands 1.4 m over the trench floor: the ground model lifts a
# kart onto any deck less than 1 m above it (engine-measured: at 0.8 m a kart in the trench was put back onto the platform).
# The twist is shallow: along the raised part the route edge stays at least 2.3 m from the road edge, so the main barrier opens there and the route's own walls
# (and the trench walls) are the run-off edge of the twist's first bend.
BACKSTAGE_STEP = dict(entry='twist_start', exit='press_b', width=5.6, entry_width=8.0, gate=7.0, mouth=8.0, ramp=(21.5, 27.5), ramp_height=1.4, ramp_width=5.0,
                      impulse=5.0, gap=(27.5, 35.0), ai_min_speed=18.0, pit=dict(offset=1.0, height=1.4))
# v of the straight body: the mouth leaves the road at 10 degrees (6 to the chord, the road turns 4.4 the other way there), the body runs at 12 degrees
_V = lambda s: round(8 * math.tan(math.radians(6.0)) + (s - 8) * math.tan(math.radians(12.0)), 3)
BACKSTAGE_STEP_M = [(0, 0, 0, 21), (8, _V(8), 0, 21), (16, _V(16), 0, 20.5), (21.5, _V(21.5), 0, 20),
                    (24.5, _V(24.5), 0, 20, dict(air=True, open=True)),   # kicker centre: the ramp box is the surface, the trench starts under its high half
                    (27.5, _V(27.5), 1.4, 20, dict(air=True, open=True)), # lip: airborne up to the landing platform
                    (35, _V(35), 1.4, 20), (38, _V(38), 1.4, 20.5),
                    # down and the S back to the road: headings 9, -1, -11, -21, -25, -16, -7 degrees to the chord, no kink over 10 degrees. The descent keeps
                    # nearly the line of the flight (3 degrees at the platform's end): a kart that lands fast has the descent to steer, the S starts on the ground
                    # (census, AI on worn tyres: a 9 degree kink at the platform's end put four landings into the outer wall)
                    (44.5, 8.247, 0, 21), (50.07, 8.15, 0, 21), (55.65, 7.066, 0, 20.5), (61.22, 4.926, 0, 20.5), (66.8, 2.327, 0, 21), (72.37, .729, 0, 21),
                    (None, 0, 0, 21)]


def step_window(ctx):
    """(fork, merge) nodes of the Backstage Step."""
    return ctx.marks[BACKSTAGE_STEP['entry']], ctx.marks[BACKSTAGE_STEP['exit']]


def backstage_step(ctx):
    """The BACKSTAGE STEP route (bridge with a route ramp) and its kicker."""
    entry, exit_ = step_window(ctx)
    a, b = ctx.nodes[entry - 1], ctx.nodes[exit_ - 1]
    length = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
    c = BACKSTAGE_STEP
    rows = chord_rows([(length if s is None else s,) + tuple(row) for s, *row in BACKSTAGE_STEP_M], length)
    # ctx.route adds the main-road height blended from fork to merge: the flat rows lie on the ground or on the asphalt, 2.5 cm above it (no shared plane
    # with the road, no step a kart of the main line could feel)
    rise = b.get('y', 0) - a.get('y', 0)
    rows = [row if row[2] or k in (0, len(rows) - 1) else (row[0], row[1], round(.025 - rise * row[0], 3)) + tuple(row[3:]) for k, row in enumerate(rows)]
    route = ctx.route('backstage_step', 'BACKSTAGE STEP', c['entry'], c['exit'], rows, c['width'],
                      kind='bridge', timeout=8, exit_strength=6, exit_duration=.6, reward='step', label='BACKSTAGE STEP', ai_trait='jump_confidence',
                      entry_width=c['entry_width'], entry_u=c['gate'] / c['mouth'], ai_min_speed=c['ai_min_speed'], deck_pit=dict(c['pit']))
    route['openings'] = ctx.corridor_walls(route, 1.4)
    route['confirm_gate'] = confirm_gate(ctx, route)
    index = next(i for i, p in enumerate(route['points']) if p.get('air'))
    kicker = dict(id='step_kicker', variant='risk', route=route['id'], point=index, offset=0, length=c['ramp'][1] - c['ramp'][0], width=c['ramp_width'],
                  height=c['ramp_height'], impulse=c['impulse'])
    return route, kicker


def chord_rows(rows_m, length):
    """Profile rows in metres along a chord -> ctx.route rows (u = s / length); the last row is pinned to u = 1."""
    out = [(round(s / length, 4),) + tuple(row) for s, *row in rows_m]
    out[-1] = (1,) + out[-1][1:]
    return out


def confirm_gate(ctx, route):
    """The first route gate (1-based, gate i stands on point i) wholly beyond the main road: the rule routes.lua applies to corridors, written into the
    data for a bridge (a kart that only passes the mouth on the road never starts the route)."""
    for i in range(2, len(route['points']) + 1):
        q = route['points'][i - 1]
        best, width = math.inf, None
        for k, a in enumerate(ctx.nodes):
            b = ctx.nodes[(k + 1) % len(ctx.nodes)]
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((q['x'] - a['x']) * dx + (q['z'] - a['z']) * dz) / (dx * dx + dz * dz)))
            d = math.hypot(q['x'] - a['x'] - dx * u, q['z'] - a['z'] - dz * u)
            if d < best:
                best, width = d, a.get('width', ctx.meta['width'])
        if best > (width + route['width']) / 2:
            return i
    return None
DESCENT_EASE = 24.0                             # m of grade ramp at the top and at the foot of the descent (the grade used to jump 0 -> -8.3 % in one node)


def descent(p, total=13.0):
    """The guitar leaves the headstock (13 m) in a straight, an S on piers and the north-east corner. The plan view is unchanged; the height follows one
    grade profile: it ramps in over DESCENT_EASE metres, holds (about 9 %) and ramps out onto the forge straight, so that neither end has a grade step."""
    first = len(p.nodes)                                       # the headstock's last node (y = total) is p.nodes[first - 1]
    pieces = [('straight', LAYOUT['descent'] * .22), ('arc', -LAYOUT['bend'], 90, 'bend'), ('straight', LAYOUT['descent'] * .12), ('arc', LAYOUT['bend'], 90, 'bend'), ('straight', LAYOUT['descent'] * .46),
              ('arc', LAYOUT['corner'], LAYOUT['corner_r'], 'corner')]
    lengths = [piece[1] if piece[0] == 'straight' else math.radians(abs(piece[1])) * piece[2] for piece in pieces]
    fall, run = 0.0, sum(lengths)
    for k, (piece, length) in enumerate(zip(pieces, lengths)):
        drop = -(total - fall) if k == len(pieces) - 1 else -round(total * length / run, 3)
        fall -= drop
        if piece[0] == 'straight':
            p.straight(length, 16, 24, rise=drop)
        elif piece[3] == 'bend':
            p.arc(piece[1], piece[2], 16, 23, rise=drop, drift=True)
        else:
            p.arc(piece[1], piece[2], 16, 22, rise=drop, drift=True)
    ease_grade(p.nodes[first - 1:], total, DESCENT_EASE)


def ease_grade(nodes, total, ramp):
    """Re-profile the heights of a descent of `total` m: grade 0 -> G over `ramp` m, constant G, G -> 0 over `ramp` m (G = total / (length - ramp)).
    Only `y` changes; node positions, counts and numbers stay as they were."""
    cumulative = [0.0]
    for a, b in zip(nodes, nodes[1:]):
        cumulative.append(cumulative[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    length = cumulative[-1]
    grade = total / (length - ramp)
    top = nodes[0]['y']
    for node, s in zip(nodes[1:-1], cumulative[1:-1]):
        if s < ramp:
            drop = grade * s * s / (2 * ramp)
        elif s <= length - ramp:
            drop = grade * ramp / 2 + grade * (s - ramp)
        else:
            drop = total - grade * (length - s) ** 2 / (2 * ramp)
        node['y'] = round(top - drop, 3)


def build(free):
    east_run, south_run, closing = free
    p = Line(0, 0, 0, 'arena', elevation=True)
    p.start(width=18, speed=24)                                    # node 1: the finish line, heading north at the Main Stage
    # FESTIVAL ARENA: the long straight toward the Main Stage, then a wide left sweep in front of its LED wall.
    p.straight(56, 18, 24)
    p.mark('arena_mid')
    p.straight(LAYOUT['straight'], (18, 16), 24)                                   # second half of the start straight (the first 56 m lead from the grid)
    assert abs(sum(piece[0] for piece in SWEEP) - LAYOUT['sweep']) < 1e-6
    for angle, r0, r1, width, speed, step in SWEEP:                                # sweep under the stage, heading south-west; it tightens at its exit (I01-T16)
        p.arc(-angle, r0, width, speed, step=step, radius_end=r1, drift=True)
    p.mark('arena_end')
    # AMP CANYON (west bank): the amp hairpin out of the sweep, a fast run north between the amp walls, then the big rhythmic S
    # (the Amp Cut corridor cuts straight through it).
    p.straight(LAYOUT['lead'], (15, 14), (21, 24), section='canyon')
    p.mark('canyon_start')
    p.arc(LAYOUT['hairpin'], 32, 14, 19, drift=True)                                         # amp hairpin, heading north
    p.straight(LAYOUT['run'], 14, 24)
    p.mark('cut_a_entry')
    p.arc(-70, 31, 14, 20, drift=True)
    p.arc(140, 31, 14, 20, drift=True)
    p.arc(-70, 31, 14, 20, drift=True)
    p.mark('cut_a_exit')
    p.straight(24, 14, 24)
    p.mark('canyon_end')
    # GUITAR BRIDGE: the canyon exit runs north on the ground, then the road winds up the loading spiral around the guitar body and comes back
    # over its own canyon exit (the overpass), runs east along the flat body, the rising neck and the headstock, then curves down on piers
    # around the north-east corner into the steelworks.
    p.straight(RUN_UP, (14, 16), 24, section='guitar')                         # fast run-up north, later passed over (the road widens from the canyon's 14 m instead of stepping 2 m in one node)
    p.mark('guitar_start')
    # loading spiral, climbing 9 m around the guitar body; it tightens at the top (I01-T16). The climb is one smooth ease over the whole spiral, as it was
    # over the single arc: each piece is emitted with its share and the heights are then laid on the eased curve by arc length.
    y0, first = p.y, len(p.nodes)
    for angle, r0, r1, width, speed, step in SPIRAL:
        p.arc(-angle, r0, width, speed, step=step, radius_end=r1, rise=0.0, drift=True)
    p.y = y0 + 9.0
    spiral = p.nodes[first - 1:]
    run = [0.0]
    for a, b in zip(spiral, spiral[1:]):
        run.append(run[-1] + math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    for node, s in zip(spiral[1:], run[1:]):
        t = s / run[-1]
        node['y'] = round(y0 + 9.0 * t * t * (3 - 2 * t), 3)
    p.mark('spiral_end')
    p.straight(OVERPASS, (15, 16), 24, rise=1.0)                               # deck crosses over the canyon exit (clearance >= 8 m), widening back to 16 m
    p.mark('overpass')
    p.straight(16, 16, 24, rise=.5)
    p.mark('body_start')
    p.straight(40, 16, 24)                                                     # flat guitar body
    p.mark('neck_start')
    p.straight(100, 16, 24, rise=2.5, ease='smooth')                           # the neck rises, strings and frets on the road
    p.mark('headstock')
    p.straight(24, 16, 24)                                                     # flat headstock crest with the fire pads
    descent(p)
    p.mark('guitar_end')
    # STEELWORKS (south-west along the diagonal): press row, conveyor lane, the forge twist, second press row.
    p.straight(16, (16, 14), (24, 25), section='forge')
    p.mark('press_a')
    p.straight(44, 14, 25)
    p.mark('twist_start')
    p.arc(-35, 32, 13, 18, drift=True)
    p.arc(70, 22, 13, 16, drift=True)
    p.arc(-35, 32, 13, 18, drift=True)
    p.mark('twist_end')
    p.straight(16, 13, (18, 25))
    p.mark('press_b')
    p.straight(52, 14, 25)
    p.mark('forge_end')
    # BACKSTAGE: a left turn at the centre of the map, then the wide road loops out around the crew compound (south of the road);
    # the Backstage Bridge (Sprint 6 I01-T06) crosses it.
    p.arc(-LAYOUT['left'], LAYOUT['left_r'], 15, 21, section='backstage', drift=True)
    p.straight(14, 15, 21)
    p.mark('cut_entry')
    p.arc(90, 25, 15, 21, drift=True)
    p.arc(-180, 25, 15, 21, drift=True)
    p.arc(90, 25, 15, 21, drift=True)
    p.mark('cut_exit')
    p.straight(10, 15, (22, 25))
    p.straight(east_run, 15, 24)
    # SPEAKER JUMP: the outer sweep, a climb to a plateau on the long diagonal, twin ramps between the speaker towers.
    p.arc(LAYOUT['outer'], LAYOUT['outer_r'], 16, 21, section='jump', drift=True)
    p.straight(south_run, 16, 24)
    p.straight(54, (16, 20), (21, 24), rise=4.0, ease='smooth')
    p.mark('jump_start')
    p.straight(20, 20, 24)
    p.mark('ramp')
    p.straight(12, 20, 24)
    p.straight(30, (20, 24), 24)                                                # the landing deck widens over its first 30 m (a 4 m step right behind the ramp left a gap in the barrier and a hole in the deck)
    p.mark('landing_end')
    p.straight(52, (24, 18), (24, 22), rise=-4.0, ease='smooth')
    p.mark('jump_end')
    # MAIN STAGE FINALE: the U-turn at the bottom of the map climbs back onto the start straight in front of the stands.
    p.arc(LAYOUT['finale'], LAYOUT['finale_r'], 18, 22, section='finale', drift=True)
    if LAYOUT['finale_run'] > .5:                                              # a zero-length straight would add a duplicate node
        p.straight(LAYOUT['finale_run'], 18, 24)
    p.arc(90 + closing, 50, 18, 22, drift=True)
    p.mark('finale_end')
    p.straight(PIT_RUN, 18, 24, section='pit')
    return p


SKY = 'sky-iron-chorus'
KIT = ()
BARRIER_KIT = ('iron-barrier-a', 'iron-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 300.0
BPM = 148

PRESS = dict(kind='press', period=3.24, telegraph=.9, strike=.18, extended=.55, retract=.45, creep=.5, length=4.6, solid=.9)


def press(name, node, side, beat_offset, reach=6.5):
    """A forge press on the 8-beat (3.24 s) grid; offsets are whole beats (0.405 s each)."""
    return dict(id=name, node=node, side=side, offset=round(beat_offset * 60.0 / BPM, 3), reach=reach, **PRESS)


def press_rows(ctx):
    m = ctx.marks
    return [dict(node=ctx.node_after(m['press_a'], 8)), dict(node=ctx.node_after(m['press_b'], 4)), dict(node=ctx.node_after(m['press_b'], 26)),
            dict(node=ctx.node_after(m['press_b'], 48))]


# I01-T16: 80 m (was 90). With the hazard windows the 90 m grid of the reshaped lap gave 16 gates; 75-82 m give the 18 gates again (80 is the middle of
# that band), none within two nodes of a hazard or from four before it, and 11.7 m / 33.7 m between the gate before a route's entry gate and its mouth
# (tests/track_elements.lua wants 10 m).
GATE_SPACING = 80.0


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    windows = [(m['cut_a_entry'], m['cut_a_exit'] + 2), (m['cut_entry'], m['cut_exit'] + 2)]
    windows += [(h['node'] - 7, h['node'] + 3) for h in press_rows(ctx)]
    forge = traps.sites(ctx)['forge']                    # Sprint 6 I01-T12: no gate (and so no recovery point) in or right before the Forge Grate on the finale apex
    windows.append((forge - 7, forge + 3))
    # Sprint 6 I01-T16: no gate within two nodes of any timed hazard (tests/test_collision_audit.py). The 90 m grid kept clear of them by itself until the arena sweep
    # was reshaped: it then put a gate two nodes before the first stage jet and one between the canyon lifts. A candidate in a window moves just behind the hazard.
    windows += [(h['node'] - 5, h['node'] + 3) for h in traps.hazards(ctx)]   # a gate is a recovery point too: none from 4 nodes before a hazard (tests/iron_chorus.lua)
    windows += [(c[k][0] + 8, c[k][1] - 8) for c in ctx.crossings for k in ('upper', 'lower')]    # no gate inside an overpass footprint
    # Sprint 6 I01-T08: no gate inside the Backstage Step either. Its window lies between two press rows, where no gate may stand: the gate that stood in the
    # twist (node 236) moves to two nodes before the fork (12.6 m, the mouth keeps the AI's 10 m), every other gate stays where it was.
    fork, merge = step_window(ctx)
    return sorted({fork - 2 if fork - 2 < g < merge + 2 else g for g in auto_gates(ctx, GATE_SPACING, avoid=windows)})   # I01-T16: a gate on the fork itself (or one node before) moves too


def features(ctx):
    m = ctx.marks
    hazards = [
        press('forge_press_a1', ctx.node_after(m['press_a'], 8), 1, 0),
        press('forge_press_a2', ctx.node_after(m['press_a'], 8), -1, 4),
        press('forge_press_b1', ctx.node_after(m['press_b'], 4), -1, 2),
        press('forge_press_b2', ctx.node_after(m['press_b'], 26), 1, 6),
        press('forge_press_b3', ctx.node_after(m['press_b'], 48), -1, 0),
    ]
    hazards += traps.hazards(ctx)                    # stage pyro in the arena sweep and two lifting road barriers in the Amp Canyon (iron_chorus_hazards.py)
    pads = [dict(id='arena_boost', node=ctx.node_after(m['arena_mid'], 20), radius=4, strength=8, duration=1.0),
            dict(id='canyon_boost', node=m['cut_a_exit'] + 4, radius=4, strength=9, duration=1.1)]
    # Fire pads sit on the flat headstock (the validator wants near-flat road); the neck itself climbs at up to 11 %.
    for k, (meters, offset) in enumerate(((0, -4.0), (14, 4.0))):
        pads.append(dict(id=f'fret_pad_{k + 1}', node=ctx.node_after(m['headstock'], meters), offset=offset, length=9, width=4.6, radius=4,
                         kind='fire', strength=11, duration=1.3))
    pads.append(dict(id='forge_exit_boost', node=m['forge_end'] - 3, radius=4, strength=9, duration=1.1))
    pads.append(dict(id='backstage_boost', node=m['cut_exit'] + 8, radius=4, strength=9, duration=1.1))
    pads.append(dict(id='finale_boost', node=m['jump_end'] + 12, radius=4, strength=9, duration=1.1))
    ramp = m['ramp']
    # Sprint 6 I01-T07, IRON LEAP (J1): the risk ramp fills the inside lane from 4 m to the road edge and launches over a sunken concert pit (IRON_LEAP_PIT, a deck gap
    # behind its lip); the outer half of the plateau stays the safe bridge with the normal ramp. The normal ramp moved out (its inner cheek stood 0.25 m beside the centre
    # line, Sprint 6 G01 / I01-T00 finding 3): the line through the middle, between the ramps, is now 5.5 m wide.
    ramps = [dict(id='speaker_normal', variant='normal', node=ramp, offset=-5.75, length=10, width=8.5, height=2.6, impulse=8.0),
             dict(id='speaker_risk', variant='risk', node=ramp, offset=7.0, length=12, width=6.0, height=4.0, impulse=10.8,
                  ai_hint=dict(min_speed=IRON_LEAP_AI_MIN_SPEED))]
    landing = [dict(id='speaker_risk_landing', ramp='speaker_risk', node=ramp, offset=7.0, width=8.0, start=38.0, finish=58.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='speaker_normal_landing', ramp='speaker_normal', node=ramp, offset=-5.75, width=10.0, start=26.0, finish=50.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    gaps = [dict(id='iron_leap_pit', ramp='speaker_risk', side=1, inner=IRON_LEAP_PIT['inner'],
                 from_node=ramp + IRON_LEAP_PIT['nodes'][0], to_node=ramp + IRON_LEAP_PIT['nodes'][1],
                 funnel=dict(start=ramp + IRON_LEAP_PIT['funnel'][0], full=ramp + IRON_LEAP_PIT['funnel'][1]))]
    a, b = ctx.nodes[m['cut_entry'] - 1], ctx.nodes[m['cut_exit'] - 1]
    backstage = ctx.route('backstage_cut', 'BACKSTAGE BRIDGE', 'cut_entry', 'cut_exit', chord_rows(BACKSTAGE_BRIDGE_M, math.hypot(b['x'] - a['x'], b['z'] - a['z'])),
                          5.6, kind='bridge', timeout=9, exit_strength=6, exit_duration=.6, reward='backstage', label='BACKSTAGE BRIDGE',
                          ai_trait='shortcut_usage', entry_width=7.0, entry_u=.94, ai_line_mistakes=2.0,
                          # no gap, no launch: the deck is a road with open edges, its risk lies in the line (ai_line_mistakes), not in a jump
                          ai_hint=dict(risk=.5),
                          deck_pit=dict(offset=2.6, height=1.6),
                          wall_penalty=dict(min_severity=6.5, speed_factor=.5, cooldown=1.0))
    # the barrier openings of the old corridor (6.0 m with a 0.6 m slalom): margin 3.0 keeps nodes 270-273 / 294-296, so the main barrier and its module pattern stay as they were
    backstage['openings'] = ctx.corridor_walls(backstage, 3.0)
    backstage['confirm_gate'] = confirm_gate(ctx, backstage)
    # Sprint 6 I01-T05, FOUNDRY LANE (route id amp_cut): the corridor no longer continues the straight but runs the S of FOUNDRY_LANE (the walls
    # follow the points). A hit from 4 m/s fails the route and takes 45 % of the speed; ai_line_mistakes lets the AI's own line slips reach the
    # corridor (x3, game/core/ai/special.lua), so it fails now and then too (census: 2 of 418 entries, 0 before).
    amp = ctx.route('amp_cut', 'FOUNDRY LANE', 'cut_a_entry', 'cut_a_exit',
                    FOUNDRY_LANE,
                    6.4, kind='corridor', timeout=8, exit_strength=5, exit_duration=.5, reward='amp', label='FOUNDRY LANE',
                    ai_trait='drift_skill', entry_width=9.0, entry_u=.8, ai_line_mistakes=3.0,
                    wall_penalty=dict(min_severity=4.0, speed_factor=.55, cooldown=1.0))
    step, kicker = backstage_step(ctx)                  # Sprint 6 I01-T08: BACKSTAGE STEP (J2), the service jump over the cable trench
    ramps.append(kicker)
    lane_row = m['cut_a_exit'] + 3
    lanes = [dict(id=f'amp_lane_{k}', node=ctx.node_after(lane_row, meters), offset=off, width=3.4, length=6.0, period=4, phase=ph,
                  duty=.5, strength=10, duration=.9)
             for k, (meters, off, ph) in enumerate(((0, -3.4, 0.0), (0, 3.4, .5), (22, -3.4, .5), (22, 3.4, 0.0)), 1)]
    belt_node = ctx.node_after(m['press_a'], 28)
    belts = [dict(id='slag_belt', node=belt_node, offset=-4.2, length=26, width=4.4, push=7, rail='steel')]
    pit = pit_data.build(ctx, iron_chorus_pit)                       # the service lane beside the start straight (data only) and the spans of the gates it crosses
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[amp, backstage, step], conveyors=belts, pulse_lanes=lanes, deck_gaps=gaps,
        pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        music_triggers=[dict(id='stage_marker', node=m['jump_end'] + 20, event='stage_approach')],
        respawn_avoid=[(h['node'] - 6, h['node'] + 2) for h in hazards],
        corner_miter=True,                             # road, deck and barrier pieces reach to the mitre on the outside of a bend (no wedge-shaped holes, no gaps in the barrier)
        extra_respawns={'jump_landing': ramp + 9, 'backstage_mid': (m['cut_entry'] + m['cut_exit']) // 2,
                        'amp_mid': (m['cut_a_entry'] + m['cut_a_exit']) // 2, 'guitar_top': m['headstock'] + 2,
                        'forge_approach': m['guitar_end'] - 2, 'forge_gauntlet': m['press_b'] - 6,
                        # the pyro and the lifts clear the interval recovery points around them: a mid point for the two long intervals they sit in (between the jets, and before the first lift)
                        'sweep_mid': ctx.node_before(m['arena_end'], 57.6),   # I01-T16: in metres (was 12 nodes = 57.6 m; the tight exit is sampled finer)
                        # I01-T16: the tight exit behind the second jet is sampled every 2.4 m, so the gate after it is 11 nodes on: a point just behind the jet
                        'jet_exit': traps.sites(ctx)['jet_b'] + 4,
                        # I01-T16: the 80 m gate grid puts a gate in front of the first Hot Grate; the interval point of the next interval fell into the second grate's footprint
                        'grate_exit': traps.sites(ctx)['grate_b'] + 4,
                        'forge_exit': traps.sites(ctx)['forge'] + 4,          # likewise the Forge Grate on the finale apex
                         'canyon_run': ctx.node_after(m['canyon_start'], 82.0),
                        # Sprint 6 I01-T09: the Resonance Hammers clear the interval point of the backstage sweep; its mid point stands just behind the second hammer
                        'hammer_exit': traps.sites(ctx)['hammer_b'] + 3,
                        # Sprint 6 I01-T11: the Scaffold Sweeps clear the interval points of the body (158) and of the neck (174); their mid points stand at the spiral exit, before the
                        # first truss, and three nodes after the third mast, behind the second
                        'scaffold_entry': m['spiral_end'] + 1, 'scaffold_exit': traps.sites(ctx)['mast_b'] + 3},
        palette=dict(asphalt=[.48, .46, .49], curb_a=[.93, .17, .10], curb_b=[.94, .91, .86], ground=[.50, .34, .27],
                     ramp_deck=[.62, .17, .10], ramp_edge=[1.0, .80, .10], ramp_mark=[.96, .93, .86],
                     deck=[.36, .20, .14], dash=[.92, .88, .74], pier=[.46, .40, .40], fascia=[.66, .12, .09],
                     bridge_deck=[.40, .22, .15], bridge_edge=[1.0, .55, .10], bridge_center=[.94, .90, .80], bridge_post=[.46, .40, .40],
                     # the pit lane (circuit_features.pit_lane) is the racing asphalt; apron, hazard orange edges and painted white / yellow lines have their own colours
                     pit_apron=[.52, .43, .36], pit_edge=[1.0, .50, .08], pit_line=[.94, .91, .86], pit_box=[.97, .80, .22],
                     # steel architecture (tools/blender/circuit_masonry.py, 'steel'), the colour language of the lap: yellow and black = a shortcut or a warning (the painted lanes and arrows of a fork,
                     # the barrier terminals, the hatched gore), red-orange = danger (the press and flame footprints, the risky ramp), blue = the safe ramp. A shortcut corridor starts with a bolted
                     # threshold plate and its floor is not drawn where it still lies on the road; the twin ramps stand on a steel body and share one repaved approach.
                     masonry='steel', kerb_a=[.95, .74, .10], kerb_b=[.07, .07, .08], corridor_floor=[.17, .18, .22], corridor_sill=[.36, .38, .45], corridor_seam=[.09, .10, .13],
                     route_mark=[.95, .74, .10], route_glow=[1.0, .74, .12], plate_bolt=[.52, .54, .60], plate_light=[.36, .38, .45], approach=[.30, .31, .37],
                     ramp_body=[.17, .19, .24], ramp_safe=[.22, .58, 1.0], ramp_risk=[1.0, .26, .07], ramp_edge_normal=[.22, .58, 1.0], ramp_edge_risk=[1.0, .30, .08],
                     hazard_gold=[1.0, .30, .07], hazard_field=[.07, .065, .09],
                     wear_skip=['guitar']))        # the neck is painted as a fretboard by the look: no tyre marks on the strings


from tracks.iron_chorus_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
