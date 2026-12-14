"""IRON CHORUS dressing: node-relative scenery rules, animated life and practical light pools.

Every placement is derived from the lap (nodes, marks, route polylines); nothing is hand-positioned except the
far-field ring. Kit assets live in assets/processed/metal and are authored in Blender (assets/blender/metal).
"""
import math
import random
from layout_features import at
from layout_props import KIT, SIZE, face_yaw, turn_at
from layout_life import entry
from track_geometry import main_distance, pit_clearance
from track_mouths import mouth_walls
from tracks.iron_chorus_dress_pit import dress_pit, pit_light_pools
from tracks import iron_chorus_hazards as traps

SIZE.update({
    'amp-wall-a': (16.0, 7.0), 'amp-wall-b': (16.0, 7.0), 'amp-wall-c': (8.0, 6.0), 'amp-rack-tower': (3.4, 2.8),
    'speaker-tower-giant-a': (6.2, 4.2), 'speaker-tower-giant-b': (8.4, 3.8), 'speaker-tower-giant-c': (9.6, 4.6),
    'giant-guitar': (56.0, 76.0),
    'flame-torch-tower': (3.4, 3.4), 'flame-brazier-tower': (3.4, 3.4),
    'chevron-board-r': (9.0, .5), 'chevron-board-l': (9.0, .5), 'forge-furnace': (13.0, 13.0), 'forge-crane': (34.0, 8.0),
    'forge-gantry': (32.0, 4.0), 'forge-press-frame': (9.4, 8.0), 'lava-pool': (18.0, 16.0), 'jump-arch': (44.0, 4.0),
    'backstage-hall': (16.0, 44.0), 'flight-case-stack-a': (3.4, 2.4), 'stage-crate': (3.4, 2.3), 'flight-case-stack-b': (6.2, 2.4),
    'rock-mesa-a': (60.0, 30.0), 'rock-spire-cluster': (30.0, 30.0), 'rock-butte': (36.0, 28.0), 'start-grid': (12.0, 14.0), 'vent-rotor': (3.2, 3.2), 'ferris-base': (36.0, 20.0), 'festival-tent-a': (17.0, 17.0),
    'festival-tent-b': (17.0, 17.0), 'festival-tent-c': (17.0, 17.0), 'tour-bus': (3.4, 12.0), 'ground-yard': (70.0, 46.0), 'ground-dirt': (64.0, 50.0),
    'forge-gear': (13.0, 2.0), 'finish-gantry': (41.0, 6.0), 'forge-silo': (22.0, 11.2), 'backstage-cases': (6.6, 4.0), 'backstage-rack-wall': (6.8, 3.8), 'backstage-truss-lights': (7.8, 3.4), 'backstage-wagon': (3.6, 2.2), 'foundry-lane-board': (8.4, .7), 'forge-pipe-bridge': (32.0, 4.0), 'forge-conveyor': (5.2, 30.0), 'forge-ladle': (21.6, 8.0), 'shortcut-board': (8.4, .6),
    'main-stage-titan': (124.0, 34.0), 'amp-gantry': (38.0, 4.0), 'grandstand-tall-a': (16.6, 14.5), 'grandstand-tall-b': (16.6, 14.5),
    'guitar-monolith': (26.0, 26.0),
    'bridge-pier': (24.0, 5.2), 'iron-leap-board': (5.0, .7), 'backstage-step-board': (8.4, .7), 'grandstand-lite-a': (16.6, 14.5), 'grandstand-lite-b': (16.6, 14.5), 'container-stack-a': (16.6, 3.6), 'container-stack-b': (16.6, 3.6), 'forge-wall-a': (16.0, 9.0), 'forge-wall-b': (16.0, 9.0), 'stage-crate': (3.4, 2.3), 'metal-banner-c': (3.4, 1.6), 'metal-banner-d': (3.4, 1.6), 'light-mast': (6.6, 1.2),
})
PA_WING = (84.0, 241.0)     # hung PA array at each end of the stage front (x mirrored, z); the stack wall runs outward from it
PA_SCALE = 1.6              # the modules are 3-8 m: scaled up to read against the 85 m stage from the grid
SIZE.update({'iron-pa-truss': (4.0, 2.0), 'iron-pa-stack': (3.1, 1.3)})
# Sprint 6 I01-T04: every stand is the Iron Chorus module (A04) with its spectators as a second landmark at the same origin. The
# module keeps the footprint of the old grandstand-lite/-tall stands, so the clearance rules place it exactly where they stood.
# Three spectator layers with the same 103 people (A: as built, B: mirrored, C: other clothing) alternate along a row, so two
# neighbouring stands never show the same crowd.
SIZE.update({'grandstand-iron': (16.6, 14.5), 'crowd-iron-group': (4.2, 1.7), 'crowd-iron-group-b': (4.2, 1.7)})
FAN_GROUPS = ('crowd-iron-group', 'crowd-iron-group-b')      # A as built, B mirrored with tops and hair swapped between the six fans: they alternate
STAND = ('grandstand-iron', 16.6, 14.5)
STAND_CROWDS = ('grandstand-iron-crowd', 'grandstand-iron-crowd-b', 'grandstand-iron-crowd-c')
NEIGHBOUR = 24.0            # stands closer than this (centre to centre; a row repeats every 17-19 m) never share a spectator layer
FAN_ZONES = (('arena', 2), ('canyon', 2), ('backstage', 2), ('jump', 2), ('finale', 2))      # standing fan groups on the inside of bends: zone, how many
FAN_SPACING = 30.0          # metres between two groups at least
FAN_GAP = 5.5               # metres behind the barrier line: clear of the torches (3.8) and banners (2.6), group depth 1.7 m
STAGE_SCALE = 1.3           # the stage is scaled up so the LED wall and the skull dominate the start straight
STAGE = (0.0, 252.0)        # Main Stage front-centre origin; the LED wall faces south toward the start straight and the sweep
# Flame burners on the Main Stage model (model x, depth y, height z, flame scale, inner core): tower tops, outer stacks, deck-front jets.
STAGE_BURNERS = [(-45, 14, 46.34, 2.1, True), (45, 14, 46.34, 2.1, True), (-58, 12, 34.08, 1.5, True), (58, 12, 34.08, 1.5, True),
                 (-26, -4.5, 6.52, .9, False), (-9, -4.5, 6.52, .9, False), (9, -4.5, 6.52, .9, False), (26, -4.5, 6.52, .9, False)]
FERRIS = (86.0, 60.0)         # Ferris wheel in the infield pocket east of the start straight: visible from the grid, the bridge and the jump


def along(ctx, lo, hi, spacing):
    """Node numbers about `spacing` metres apart inside lo..hi."""
    out, node = [], lo
    while node <= hi:
        out.append(node)
        nxt = ctx.node_after(node, spacing)
        if nxt <= node:
            break
        node = nxt
    return out


def straight_nodes(ctx, spacing, back=0, forward=24, shift=0.0):
    """The start straight across the finish line: the last pit nodes, then the first arena nodes (the lap wraps there)."""
    pit_lo, pit_hi = ctx.zone('pit')
    lo, _ = ctx.zone('arena')
    a = ctx.node_after(pit_lo - back - 6, shift) if shift else pit_lo - back - 6
    b = ctx.node_after(lo, shift) if shift else lo
    return along(ctx, a, pit_hi, spacing) + along(ctx, b, lo + forward, spacing)


def bends(ctx, lo, hi, spacing, minimum=.012):
    """Nodes about `spacing` m apart that sit in a real bend (heading change per node above `minimum` rad)."""
    return [n for n in along(ctx, lo, hi, spacing) if abs(turn_at(ctx.nodes, n)) > minimum]


def wall_seq(P, ctx, base, seq, lo, hi, gap, sides=(-1, 1), pitch=.4, ground=False):
    """Back-to-back modules (asset, width, depth) cycled along a section, fronts facing the road."""
    placed = []
    for si, side in enumerate(sides):
        node, k = lo, si*2
        while node <= hi:
            asset, w, d = seq[k % len(seq)]
            item = P.at_node(base, asset, node, side*(P.edge(node) + gap + d/2), face='road', ground=ground)
            if item:
                placed.append(item)
            nxt = ctx.node_after(node, w + pitch)
            if nxt <= node:                                  # wrapped past the finish line
                break
            node, k = nxt, k + 1
    return placed


FIRE_TOP = 10.4              # burner height of flame-brazier-tower; the animated flame starts at the nozzle crown


def chevron(side):
    """Outside-of-bend board. The camera mirrors the plan view (+lateral is the driver's left): the board on the negative side is
    on the driver's right and must show the arrow that points to the left, so the glyph always points into the bend."""
    return 'chevron-board-l' if side < 0 else 'chevron-board-r'


def near_pit(P, node, lateral, margin):
    """True when the spot at `lateral` from `node` lies within `margin` metres of the service lane footprint (lane plus apron): the pocket, the garages and the yard belong to the pit dressing."""
    x, z, _ = at(P.nodes, node, 0, lateral)
    return pit_clearance(P.track, x, z) < margin


def moving(P, base, asset, node, lateral, animation, face='road', y=0.0, extra_yaw=0.0, **extra):
    """A prop that moves (a life entry) instead of a static landmark: placed with the clearance rules of Placer.put, so it still respects every other prop and the road. Returns the entry id or None."""
    x, z, heading = at(P.nodes, node, 0, lateral)
    yaw = face_yaw(heading, lateral, face) + extra_yaw
    w, d = SIZE.get(asset, (3, 3))
    radius = math.hypot(w, d) / 2 * .75
    if not P.free(x, z, radius, False, min(w, d) / 2):
        P.skipped += 1
        P.skips[base] = P.skips.get(base, 0) + 1
        return None
    ident = P.name(base)
    P.moving.append((ident, asset, x, round(y + (P.node_y(node) if P.elev else 0), 3), z, yaw, animation, extra))
    P.occupied.append((x, z, radius + animation.get('amplitude', 0) * 1.1))
    return ident


def fire_tower(P, base, node, lateral, k=1.0, core=True, **kw):
    """Burner tower with its animated flame: every flame on the circuit stands on a visible emitter."""
    item = P.at_node(base, 'flame-brazier-tower', node, lateral, face='road', scale=[k, k, k] if k != 1.0 else None, **kw)
    if item:
        pos = item['position']
        P.flames.append((pos['x'], pos['y'] + FIRE_TOP*k, pos['z'], k, core))
    return item


def vary(rng, low=.9, high=1.2):
    """Deterministic size and heading variation for repeated towers (own generator: no other placement shifts)."""
    size = round(rng.uniform(low, high), 3)
    return dict(scale=[size]*3, extra_yaw=round(rng.uniform(-.1, .1), 3))


CANYON_MODULES = [          # (asset, width, depth, weight, scale range): guitar amp stacks, sub walls, bass towers, PA towers, leaning stacks
    ('amp-wall-a', 16.0, 7.0, 3, (.95, 1.25)), ('amp-wall-b', 16.0, 7.0, 3, (.9, 1.2)), ('amp-wall-c', 8.0, 6.0, 2, (1.0, 1.35)),
    ('speaker-tower-giant-a', 6.7, 5.6, 2, (1.0, 1.5)), ('speaker-tower-giant-b', 8.9, 4.5, 2, (1.1, 1.6)),
    ('speaker-tower-giant-c', 13.5, 6.4, 2, (.9, 1.2))]


def canyon_walls(P, ctx, lo, hi, rng, gap=2.2):
    """Amp Canyon sides: a different module, size, angle and depth for almost every step, towers standing behind low walls."""
    for side in (-1, 1):
        node, last = lo, None
        while node <= hi:
            pool = [m for m in CANYON_MODULES if m[0] != last]
            asset, w, d, _, (s0, s1) = rng.choices(pool, weights=[m[3] for m in pool])[0]
            size = rng.uniform(s0, s1)
            angle = rng.choice((.32, -.32, .45, -.45)) if rng.random() < .28 else rng.uniform(-.09, .09)
            reach = d*size/2 + w*size*abs(math.sin(angle))/2
            item = P.at_node('canyon_amp', asset, node, side*(P.edge(node) + gap + reach + rng.uniform(0, 1.4)), face='road',
                             scale=[round(size, 3)]*3, extra_yaw=angle)
            if item and rng.random() < .3:           # a taller tower rises behind the wall for depth and skyline
                P.at_node('canyon_back', 'speaker-tower-giant-c', node, side*(P.edge(node) + gap + reach*2 + 10.0), face='road',
                          scale=[round(rng.uniform(1.1, 1.5), 3)]*3, extra_yaw=rng.uniform(-.2, .2))
            last = asset
            nxt = ctx.node_after(node, w*size + .4)
            if nxt <= node:
                break
            node = nxt


def seal_mouths(P, track, pit=False, kinds=('corridor',), connectors=False, asset='iron-barrier-a'):
    """Close the pocket beside every shortcut mouth of the given route `kinds` and, with `pit`, at the mouth and tail of the pit lane: barrier landmarks with collision where the opening is wider than the
    corridor or the lane. Iron Chorus seals ground corridors only (the default, its data is unchanged); a track with a bridge route (Razorline Riot's Catwalk Cut) asks for `kinds` with 'bridge' too, and with
    `connectors` the seam between a seal and the barrier beside it is closed as well (on the outside of a bend the two do not meet and a kart that slid along the barrier drove through the seam)."""
    from track_mouths import mouth_connectors
    P.pit = pit                        # the seals at the pit lane mouth and tail stand right beside its reserved footprint on purpose
    try:
        seals = mouth_walls(track, pit, kinds)
        pieces = [('mouth_wall', seals)] + ([('mouth_link', mouth_connectors(track, seals))] if connectors else [])
        for base, group in pieces:
            for x, _y, z, _w, _h, length, yaw, _pitch in group:
                P.put(base, asset, x, z, yaw, scale=[1.0, 1.0, round(length/4.5, 3)], spans=True,
                      boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(length + .3, 3)])])
    finally:
        P.pit = False


def route_frame(route, u):
    pts = route['points']
    lengths = [math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(pts, pts[1:])]
    target, run = u*sum(lengths), 0.0
    for a, b, ln in zip(pts, pts[1:], lengths):
        if run + ln >= target:
            t = (target - run)/ln
            return (a['x'] + (b['x'] - a['x'])*t, a['z'] + (b['z'] - a['z'])*t, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0))*t,
                    math.atan2(b['x'] - a['x'], b['z'] - a['z']))
        run += ln
    b = pts[-1]
    return b['x'], b['z'], b.get('y', 0), math.atan2(b['x'] - pts[-2]['x'], b['z'] - pts[-2]['z'])


def foundry_lane(P, cut):
    """Sprint 6 I01-T05: the FOUNDRY LANE (route amp_cut) dressing. A name board spans the corridor where the first leg ends (posts on the walls,
    3 m clearance), and an amp rack tower stands behind the outside wall of each bend of the S with its lit front to the lane, so the
    turns read from far and a kart running wide sees what it would hit. No collision boxes: the towers stand behind the corridor walls."""
    pts = cut['points']
    a, b, c = pts[0], pts[1], pts[2]
    h0, h1 = math.atan2(b['x'] - a['x'], b['z'] - a['z']), math.atan2(c['x'] - b['x'], c['z'] - b['z'])
    half = math.atan2(math.sin(h1 - h0), math.cos(h1 - h0))/2      # along the mitre of the first kink, so both posts stand on the wall joints
    reach = (cut['width']/2 + .35)/math.cos(half)/3.36              # board posts stand 3.36 m off its centre: scale them onto the wall centre lines
    P.put('foundry_gate', 'foundry-lane-board', b['x'], b['z'], h0 + half + math.pi, y=b.get('y', 0), spans=True, scale=[round(reach, 3), 1, 1])
    turns = []                                           # (point index, signed turn) at every inner point of the polyline
    for i in range(1, len(pts) - 1):
        p, q, r = pts[i - 1], pts[i], pts[i + 1]
        h0, h1 = math.atan2(q['x'] - p['x'], q['z'] - p['z']), math.atan2(r['x'] - q['x'], r['z'] - q['z'])
        turns.append((i, math.atan2(math.sin(h1 - h0), math.cos(h1 - h0)), h0, h1))
    arcs, run = [], []                                   # runs of kinks turning the same way are one bend; its tower stands where half of the bend is turned
    for t in turns:
        if abs(t[1]) < .1:
            continue
        if run and (run[-1][1] > 0) != (t[1] > 0):
            arcs.append(run); run = []
        run.append(t)
    arcs += [run] if run else []
    for arc in arcs:
        if abs(sum(t[1] for t in arc)) < .3:
            continue
        total, acc = sum(t[1] for t in arc), 0.0
        for t in arc:
            acc += t[1]
            if abs(acc) >= abs(total)/2 - 1e-6:
                break
        i, turn, h0, h1 = t
        q = pts[i]
        side = 1 if turn < 0 else -1                     # the outside of a left turn is the right wall
        mid = h0 + turn/2
        lat = side*(cut['width']/2 + 2.5 + 1.4 + .15)           # the layout keeps props 2.5 m beyond the corridor half width plus their own half depth
        P.put('foundry_rack', 'amp-rack-tower', q['x'] + math.cos(mid)*lat, q['z'] - math.sin(mid)*lat, face_yaw(mid, side, 'road'), y=q.get('y', 0))


def backstage_step_board(P, step):
    """Sprint 6 I01-T08: the BACKSTAGE STEP name board spans the route 1 m up the kicker (its posts on the route walls, 3 m over the deck, both walls
    stand there), facing the karts that take the fork: the chevrons on it point up, the jump follows."""
    a, b = step['points'][3], step['points'][4]                 # the kicker leg (iron_chorus.BACKSTAGE_STEP_M: s 21.5 -> 24.5)
    t = 1/3
    heading = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    reach = (step['width']/2 + .35)/3.36                          # the posts stand 3.36 m off the board centre: onto the wall centre lines
    P.put('step_board', 'backstage-step-board', a['x'] + (b['x'] - a['x'])*t, a['z'] + (b['z'] - a['z'])*t, heading + math.pi,
          y=a.get('y', 0) + (b.get('y', 0) - a.get('y', 0))*t, spans=True, scale=[round(reach, 3), 1, 1])


def chord_frame(route, u):
    """Point and heading on the straight corridor centre line between the first and last route points."""
    a, b = route['points'][0], route['points'][-1]
    return (a['x'] + (b['x'] - a['x'])*u, a['z'] + (b['z'] - a['z'])*u, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0))*u,
            math.atan2(b['x'] - a['x'], b['z'] - a['z']))


def forge_presses(track):
    """The Steelworks presses (a C-frame, a ram and a lamp each); the stage pyro and the canyon lifts bring their own hardware (iron_chorus_hazards.py)."""
    return [h for h in track['timed_hazards'] if h['id'].startswith('forge_press')]


def press_hardware(P, track, nodes):
    """C-frame, animated plunger and telegraph lamp for every forge press (visuals share the hazard clock)."""
    out = []
    for h in forge_presses(track):
        wall = P.edge(h['node']) - .25
        y = round(P.node_y(h['node']), 3) if P.elev else 0
        lateral = h['side']*(wall - h['reach']/2.0)
        P.at_node('press_frame', 'forge-press-frame', h['node'], lateral, face='road', spans=True)
        x, z, heading = at(nodes, h['node'], 0, lateral)
        out.append(entry(h['id'] + '_ram', 'forge-press-head', x, round(y + 6.4, 3), z, face_yaw(heading, h['side'], 'road'),
                         scale=round(h['reach']/6.2, 3),
                         environment_animation=dict(type='timed', hazard=h['id'], axis='y', sign=-1, travel=5.9)))
        lx, lz, lheading = at(nodes, h['node'], -7.0, lateral)
        out.append(entry(h['id'] + '_lamp', 'gate-lamp', lx, round(y + 4.3, 3), lz, lheading + math.pi,
                         environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))
    return out


def far_field(P, track, rng):
    """Red rock ring just inside the ground edge plus mesas inside the infield; always well clear of the road."""
    g = track['ground']
    rocks = ('rock-mesa-a', 'rock-spire-cluster', 'rock-butte')
    for k in range(22):
        a = k*math.tau/22 + rng.uniform(-.08, .08)
        reach = .50
        while reach < 1.0:
            x = g['x'] + math.sin(a)*g['width']*reach/2
            z = g['z'] + math.cos(a)*g['depth']*reach/2
            if main_distance(track, x, z) >= 170:
                break
            reach += .03
        s = rng.uniform(2.0, 2.6)
        P.put('far_rock', rocks[k % 3], x, z, rng.uniform(0, math.tau), scale=[s, s, s], spans=True)
    taken = []
    for _ in range(600):
        x = rng.uniform(g['x'] - g['width']*.36, g['x'] + g['width']*.36)
        z = rng.uniform(g['z'] - g['depth']*.36, g['z'] + g['depth']*.36)
        if main_distance(track, x, z) < 110 or any(math.hypot(x - tx, z - tz) < 140 for tx, tz in taken):
            continue
        if math.hypot(x - STAGE[0], z - STAGE[1]) < 150:
            continue
        taken.append((x, z))
        s = rng.uniform(1.3, 1.9)
        P.put('infield_rock', rocks[len(taken) % 3], x, z, rng.uniform(0, math.tau), scale=[s, s, s], spans=True)
        if len(taken) >= 8:
            break


def infield(P, track, rng):
    """Festival infield: ferris wheel, tents, buses and yards inside the loop; mid-field rocks outside it."""
    g = track['ground']
    P.put('ferris_base', 'ferris-base', FERRIS[0], FERRIS[1], 1.05, spans=True)
    P.occupied.append((FERRIS[0], FERRIS[1], 30))
    P.ferris = (FERRIS[0], 30.0, FERRIS[1], 1.05)
    placed = []
    for _ in range(900):
        x = rng.uniform(g['x'] - g['width']*.30, g['x'] + g['width']*.30)
        z = rng.uniform(g['z'] - g['depth']*.34, g['z'] + g['depth']*.34)
        if main_distance(track, x, z) < 55 or any(math.hypot(x - tx, z - tz) < 44 for tx, tz in placed) or math.hypot(x - FERRIS[0], z - FERRIS[1]) < 50:
            continue
        if math.hypot(x - STAGE[0], z - STAGE[1]) < 120:
            continue
        placed.append((x, z))
        if len(placed) >= 7:
            break
    for k, (x, z) in enumerate(placed):
        P.put('tent', ['festival-tent-a', 'festival-tent-b', 'festival-tent-c'][k % 3], x, z, rng.uniform(0, math.tau), spans=True)
        P.occupied.append((x, z, 13))
        for j in range(2):
            ang = rng.uniform(0, math.tau)
            P.put('bus', 'tour-bus', x + math.cos(ang)*16, z + math.sin(ang)*16, rng.uniform(0, math.tau), spans=True) if (k + j) % 3 == 0 else None
    for x, z, kind in ((190.0, 70.0, 'ground-dirt'), (70.0, 150.0, 'ground-yard')):
        if main_distance(track, x, z) > 20:
            P.put('patch', kind, x, z, rng.uniform(0, math.tau), spans=True)
    rocks = ('rock-mesa-a', 'rock-spire-cluster', 'rock-butte')
    mids = []
    for _ in range(1800):
        x = rng.uniform(g['x'] - g['width']*.42, g['x'] + g['width']*.42)
        z = rng.uniform(g['z'] - g['depth']*.42, g['z'] + g['depth']*.42)
        d = main_distance(track, x, z)
        if d < 60 or d > 150 or any(math.hypot(x - tx, z - tz) < 55 for tx, tz in mids + placed):
            continue
        if any(math.hypot(x - mx, z - mz) < 62 for _, _, mx, _, mz, *_ in P.moving):         # a mesa (30 m of radius) stays clear of a gantry that rolls on its rails
            continue
        if math.hypot(x - STAGE[0], z - STAGE[1]) < 120 or math.hypot(x - FERRIS[0], z - FERRIS[1]) < 50:
            continue
        mids.append((x, z))
        s = rng.uniform(.8, 1.3)
        P.put('mid_rock', rocks[len(mids) % 3], x, z, rng.uniform(0, math.tau), scale=[s, s, s], spans=True)
        if len(mids) >= 34:
            break


GANTRY_REACH = 19.3 + 3.0       # half the width of amp-gantry.glb plus a margin: the beam, legs and hanging arrays must clear any elevated road


def gateway_node(P, nodes, node, lowest):
    """First node at or before `node` where a ground-level gateway gantry (22.7 m tall, 38.6 m wide) stands clear of every road surface
    that lies more than 3 m above it. V6 moved the Guitar Bridge overpass across the Amp Canyon exit, and the gantry placed there
    stood through the deck (a scaffold on the bridge road); walking back along the lap finds the last free node before the underpass."""
    while node > lowest:
        x0, z0, _ = at(nodes, node, 0, 0.0)
        base = P.node_y(node)
        clear = True
        for lateral in range(-int(GANTRY_REACH), int(GANTRY_REACH) + 1, 3):
            x, z, _ = at(nodes, node, 0, float(lateral))
            for n in nodes:
                if n.get('y', 0) > base + 3 and math.hypot(n['x'] - x, n['z'] - z) < n.get('width', 12) / 2 + n.get('shoulder', P.track['shoulder']) + 1.5:
                    clear = False
                    break
            if not clear:
                break
        if clear:
            return node
        node -= 1
    return lowest


MONOLITH_AFTER = 9             # nodes past the headstock: the S-bend where the deck turns away from the guitar's axis
MONOLITH_GAP = 14.0             # metres from the barrier line to the edge of the plinth (25 m across at scale 1)
MONOLITH_SCALE = 1.5            # the model is 47 m tall: at 1.5 it stands 71 m above the infield, clear of the mesas behind it
MONOLITH_TORCH = 1.5            # scale of the four flame towers around the plinth
TORCH_CLEAR = 14.0              # metres from the road edge (plan) to the centre of a flame tower: the 4 m shoulder, the barrier and half the 5.1 m base, with room to spare


def guitar_monolith(P, ctx):
    """The Guitar Bridge's silhouette: a 47 m (scaled 1.5) upright electric guitar on a stage plinth, in the infield beside the S-bend after the headstock.
    From the 100 m of straight neck it stands almost dead ahead (a few degrees right of the road), so every driver on the bridge drives toward a
    guitar; its front faces the neck. Four flame towers stand at the corners of the plinth."""
    m, nodes = ctx.marks, ctx.nodes
    node = m['headstock'] + MONOLITH_AFTER
    tx, tz, _ = at(nodes, m['neck_start'] + 10, 0, 0)
    corners = ((-15.5, 15.5), (15.5, 15.5), (-15.5, -15.5), (15.5, -15.5))
    # The plinth moves out from the road until all four flame towers (15.6 m tall, 5.1 m across) stand clear of every road surface in plan: at the original 14 m gap the nearest one stood
    # on the ground under the edge of the neck's descent, 4.6 m from the asphalt, and rose through the barrier of the deck 11 m above it.
    for gap in range(int(MONOLITH_GAP), int(MONOLITH_GAP) + 25):
        x, z, _ = at(nodes, node, 0, P.edge(node) + gap + 12.5*MONOLITH_SCALE)
        yaw = math.atan2(tx - x, tz - z)
        c, s = math.cos(yaw), math.sin(yaw)
        spots = [(x + lx*MONOLITH_SCALE*c + lz*MONOLITH_SCALE*s, z - lx*MONOLITH_SCALE*s + lz*MONOLITH_SCALE*c) for lx, lz in corners]
        if all(main_distance(P.track, wx, wz) >= TORCH_CLEAR for wx, wz in spots):
            break
    else:
        raise RuntimeError('guitar monolith: no gap puts its flame towers clear of the road at node %d' % node)
    if not P.put('guitar_monolith', 'guitar-monolith', x, z, yaw, scale=[MONOLITH_SCALE]*3):
        raise RuntimeError('guitar monolith has no room at node %d' % node)
    for wx, wz in spots:
        if P.put('monolith_torch', 'flame-brazier-tower', wx, wz, yaw, scale=[MONOLITH_TORCH]*3, spans=True):
            P.flames.append((wx, FIRE_TOP*MONOLITH_TORCH, wz, MONOLITH_TORCH))
            P.occupied.append((wx, wz, 4.0))


def fill_stands(P):
    """I01-T04: the spectator layer of every Iron Chorus stand, a second landmark at the stand's origin and heading. It claims no
    ground (the stand did). A stand takes the next layer in turn that no stand within NEIGHBOUR metres already shows (placement order
    jumps between the two sides of a road, so a plain cycle would put the same crowd side by side)."""
    stand = KIT + STAND[0] + '.glb'
    done = []                                           # (x, z, layer index)
    for k, item in enumerate([i for i in P.items if i['asset'] == stand]):
        x, z = item['position']['x'], item['position']['z']
        taken = {j for (a, b, j) in done if math.hypot(a - x, b - z) < NEIGHBOUR}
        layer = next((j % 3 for j in range(k, k + 3) if j % 3 not in taken), k % 3)
        done.append((x, z, layer))
        P.items.append(dict(id=item['id'] + '_crowd', asset=KIT + STAND_CROWDS[layer] + '.glb',
                            position=dict(item['position']), yaw=item['yaw']))


def fan_groups(P, ctx):
    """I01-T04: small standing fan groups (crowd-iron-group A/B alternating, six fans each) on the safe infield, the inside of bends, behind the barrier
    line, at ground level only. They are moving crowd blocks (life entries `crowd-*`): they bob with the beat, answer race events
    with the stands near them and are culled by distance like every block. Placed with the clearance rules of every other prop."""
    spots = []                                          # groups already placed: two identical groups side by side would read as clones
    for zone, count in FAN_ZONES:
        lo, hi = ctx.zone(zone)
        placed = 0
        for node in bends(ctx, lo + 2, hi - 2, 8, .02):
            if placed >= count:
                break
            if abs(P.node_y(node)) > .3:                # beside a raised deck the group would float: skip
                continue
            side = -P.outside(node)
            x, z, _ = at(P.nodes, node, 0, side*(P.edge(node) + FAN_GAP + .85))
            if any(math.hypot(x - a, z - b) < FAN_SPACING for a, b in spots):
                continue
            if moving(P, 'fan_group', FAN_GROUPS[len(spots) % len(FAN_GROUPS)], node, side*(P.edge(node) + FAN_GAP + .85),
                      dict(type='oscillate', axis='y', speed=.9, bpm_sync=True, amplitude=.09, music_gain=1.6, phase=round((node*.37) % 1, 2))):
                spots.append((x, z))
                placed += 1


def dress(P, ctx):
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    rng = random.Random(1977)
    var = random.Random(1987)                          # tower variation only, so no other rule's random draws move
    P.hardware = press_hardware(P, track, nodes)
    P.hazard_life = traps.dress_hazards(P, ctx, [h for h in track['timed_hazards'] if not h['id'].startswith('forge_press')])      # before the filler rules: the gas racks and hydraulic units claim their ground
    P.flames = []                                        # (x, y, z, scale) animated flame emitters
    P.moving = []                                        # (id, asset, x, y, z, yaw, animation, extra) props that move instead of standing as landmarks
    # --- landmarks first so every filler rule respects them
    k = STAGE_SCALE
    P.put('main_stage', 'main-stage-titan', STAGE[0], STAGE[1], math.pi, scale=[k, k, k], spans=True)
    # Sprint 6 I01-T03: PA wings at both ends of the Main Stage front (the prepared A03/A04 modules): a hung PA array with its amber
    # blinders at the deck corner and two bass stacks beside it, angled toward the start straight. Placed before the stage
    # footprint is reserved, about 30 m from the nearest road, so they never reach a driving surface or hide the stage from the grid.
    for sx in (-1, 1):
        P.put('pa_truss', 'iron-pa-truss', sx*PA_WING[0], PA_WING[1], math.pi + sx*.18, scale=[PA_SCALE]*3)
        for j in range(2):                              # two stacks per side: the east end stays at least one road width (16 m) from the road edge
            P.put('pa_stack', 'iron-pa-stack', sx*(PA_WING[0] + 5.5 + 3.9*PA_SCALE*j), PA_WING[1] + 1.5*j, math.pi + sx*.30, scale=[PA_SCALE]*3)
    P.occupied.append((STAGE[0], STAGE[1] + 14.0*k, 90))
    for xm, ym, zm, fs, core in STAGE_BURNERS:           # burners: model x mirrors under the yaw-pi placement, depth y maps to +z
        P.flames.append((STAGE[0] - xm*k, zm*k, STAGE[1] + ym*k, fs*k, core))
    P.pit_crowd = []                                    # animated fans in the pit between the sweep and the stage apron
    for j in range(-5, 6):
        P.pit_crowd.append(dict(kind='ab'[j % 2], position=dict(x=STAGE[0] + j*16.4, y=0.0, z=STAGE[1] - 11.4*k - 3.6), yaw=0.0))
    P.at_node('start_grid', 'start-grid', len(nodes), 0, face='forward', spans=True)
    P.at_node('finish_gantry', 'finish-gantry', 2, 0, face='back', spans=True)           # over the line: beam, start lights, burners
    for sx in (-1, 1):
        gx, gz, _ = at(nodes, 2, 0, sx*17.5)
        P.occupied.append((gx, gz, 7.0))
    P.at_node('giant_guitar', 'giant-guitar', m['body_start'], 0, face='forward', spans=True, ground=True)
    for off, r in ((20, 42), (60, 30), (100, 28), (140, 30)):        # keep fillers out of the guitar footprint
        n = nodes[ctx.node_after(m['body_start'], off) - 1]
        P.occupied.append((n['x'], n['z'], r))
    guitar_monolith(P, ctx)
    # --- ARENA / PIT: tall packed stands on both sides of the Main Stage straight, banners, light masts, speaker towers behind
    lo, hi = ctx.zone('arena')
    pit_lo, pit_hi = ctx.zone('pit')
    # Three entries so the two sides start on different variants: the slot at the line is taken by the pit stands, so the
    # left side places tall-b and the right side tall-a (both detailed near-field stands are used, the start is not a mirror image).
    stands = [STAND]*3                                             # I01-T04: was grandstand-tall-a/-b; the crowd layer is added by fill_stands
    P.crowds = []                                                  # the stands carry their fans as a baked layer
    lite = [STAND]*2                                               # I01-T04: was grandstand-lite-a/-b
    wall_seq(P, ctx, 'pit_stand', lite, pit_lo - 7, pit_hi, 6.5)
    wall_seq(P, ctx, 'arena_stand', stands, lo, lo + 5, 6.5)           # the two detailed pairs closest to the line
    wall_seq(P, ctx, 'arena_stand_far', lite, lo + 6, lo + 22, 6.5)
    wall_seq(P, ctx, 'sweep_stand', lite, lo + 25, lo + 40, 6.0, sides=(-1,))             # inside of the stage sweep
    for k, node in enumerate(straight_nodes(ctx, 32)):
        for side in (-1, 1):
            P.at_node('arena_mast', 'light-mast', node, side*(P.edge(node) + 6.5 + 14.5 + 4.2), face='road')
    for k, node in enumerate(straight_nodes(ctx, 44, 2)):
        for side in (-1, 1):
            if near_pit(P, node, side*(P.edge(node) + 6.5 + 14.5 + 9.0), 15.0):        # the garages and the yard of the service lane stand there: a speaker tower would stand inside a bay
                continue
            P.at_node('arena_tower', ['speaker-tower-giant-c', 'speaker-tower-giant-b'][k % 2], node, side*(P.edge(node) + 6.5 + 14.5 + 9.0), face='road')
    for k, node in enumerate(straight_nodes(ctx, 24, 6)):
        for side in (-1, 1):
            if near_pit(P, node, side*(P.edge(node) + 3.8), 11.0):                      # the pit wall pocket between the racing barrier and the lane has its own platforms and masts
                continue
            fire_tower(P, 'arena_torch', node, side*(P.edge(node) + 3.8), core=(k + (side > 0)) % 2 == 0)        # the lighter core inside the flame on every second tower: the budget of model components goes to the motion that matters
    for k, node in enumerate(straight_nodes(ctx, 24, 4, shift=12.0)):
        for side in (-1, 1):
            P.at_node('arena_banner', ['metal-banner-c', 'metal-banner-d'][(k + (side > 0)) % 2], node, side*(P.edge(node) + 2.6), face='road')
    # --- AMP CANYON: continuous amp walls, chevrons on the outside of every bend, the Amp Cut corridor lined with amps
    lo, hi = ctx.zone('canyon')
    for node in (lo + 2, gateway_node(P, nodes, m['cut_a_exit'] + 5, lo + 3)):   # gateway gantries span the road: truss, hanging line arrays and a skull banner
        P.at_node('amp_gantry', 'amp-gantry', node, 0, face='back', spans=True)
        for sx in (-1, 1):
            gx, gz, _ = at(nodes, node, 0, sx*17.0)
            P.occupied.append((gx, gz, 6.5))
    for entry_node in (m['cut_a_entry'], m['cut_entry'], m['twist_start']):     # SHORTCUT boards on the outside of the fork, facing oncoming karts: placed before the filler walls, so a wall never takes their spot (the last: the Backstage Step, I01-T08)
        for back in (3, 7):
            node = ctx.node_before(entry_node, back*4.8)
            P.at_node('shortcut_board', 'shortcut-board', node, (P.edge(node) + 3.4), face='back')
    foundry_lane(P, next(r for r in track['shortcuts'] if r['id'] == 'amp_cut'))      # before the filler walls, so they keep clear of its towers
    canyon_walls(P, ctx, lo + 1, hi - 1, random.Random(4711))
    cut = next(r for r in track['shortcuts'] if r['id'] == 'amp_cut')
    for side in (-1, 1):
        for k, u in enumerate((.34, .50, .66, .82)):
            x, z, y, heading = route_frame(cut, u)
            lat = side*(cut['width']/2 + .35 + 2.2 + 3.5)
            P.put('cut_amp', ['amp-wall-a', 'amp-wall-b'][(k + (side > 0)) % 2], x + math.cos(heading)*lat, z - math.sin(heading)*lat,
                  face_yaw(heading, side, 'road'), y=y)
    x, z, y, heading = route_frame(cut, .02)
    for side in (-1, 1):
        P.put('cut_mouth_rack', 'amp-rack-tower', x + math.cos(heading)*side*8.0, z - math.sin(heading)*side*8.0, face_yaw(heading, side, 'road'), y=y)
    for node in bends(ctx, lo + 2, hi - 2, 14):
        side = P.outside(node)
        P.at_node('canyon_chevron', chevron(side), node, side*(P.edge(node) + 2.2), face='road')
    # --- GUITAR BRIDGE: banners on the loading ramp, light masts along body and neck, fire towers on the headstock, giant speakers below
    lo, hi = ctx.zone('guitar')
    k = 0
    for node in along(ctx, m['guitar_start'] + 1, m['body_start'] - 3, 18):
        for side in (-1, 1):
            P.at_node('ramp_banner', ['metal-banner-c', 'metal-banner-d'][(k + (side > 0)) % 2], node, side*(P.edge(node) - 1.4), face='road', spans=True)
        k += 1
    for node in along(ctx, m['body_start'] + 2, m['headstock'] + 4, 24):
        for side in (-1, 1):
            P.at_node('bridge_mast', 'light-mast', node, side*(P.edge(node) - 1.5), face='road', spans=True)
    for node in (m['headstock'] + 1, m['headstock'] + 4):
        for side in (-1, 1):
            fire_tower(P, 'crest_torch', node, side*(P.edge(node) - 1.8), 1.0, spans=True)      # 1.0: the tower base (3.4 m) fits the 4 m shoulder, so its collision never reaches the asphalt
    for node in along(ctx, m['guitar_start'] + 3, m['body_start'], 22):                     # piers under the loading spiral, never on the road below
        top = P.node_y(node) - 0.7
        px, pz, _ = at(nodes, node)
        if top > 1.4 and P.clear_below(px, pz, P.node_y(node)):
            P.at_node('spiral_pier', 'bridge-pier', node, 0, face='forward', ground=True, spans=True, scale=[1.0, round(top/10.05, 3), 1.0])
    for node in along(ctx, m['headstock'] + 6, m['guitar_end'], 30):                        # piers under the curving descent
        top = P.node_y(node) - 0.7
        if top > 1.4:
            P.at_node('descent_pier', 'bridge-pier', node, 0, face='forward', ground=True, spans=True, scale=[1.0, round(top/10.05, 3), 1.0])
    for k, node in enumerate(along(ctx, m['guitar_start'] + 4, hi - 10, 40)):
        for side in (-1, 1):
            P.at_node('bridge_tower', ['speaker-tower-giant-c', 'speaker-tower-giant-b'][(k + (side > 0)) % 2], node, side*(P.edge(node) + 30.0),
                      face='road', ground=True, **vary(var))
    for k, node in enumerate(along(ctx, m['headstock'] + 8, hi - 4, 20)):
        for side in (-1, 1):
            P.at_node('descent_banner', ['metal-banner-d', 'metal-banner-c'][(k + (side > 0)) % 2], node, side*(P.edge(node) - 1.4), face='road', spans=True)
    for node in along(ctx, lo - 14, lo + 1, 15):
        P.at_node('ne_tower', 'speaker-tower-giant-b', node, P.outside(node)*(P.edge(node) + 12.0), face='road', **vary(var))
    # --- FORGE: continuous industrial walls first, then press gantries, furnaces behind them, crane, lava, chevrons
    lo, hi = ctx.zone('forge')
    lo_f, hi_f = lo, hi
    P.gears = []
    press_nodes = [h['node'] for h in forge_presses(track)]
    # Industrial set pieces first (the continuous walls and furnaces yield to them): pipe racks span the road on straights,
    # silo clusters, the molten-metal ladle crane and slag conveyors stand behind the barrier line on alternating sides.
    bridge_nodes = [ctx.node_before(m['twist_start'], 8), ctx.node_before(m['press_b'], 8)]
    for node in bridge_nodes:
        P.at_node('forge_pipe_bridge', 'forge-pipe-bridge', node, 0, face='back', spans=True)
        for sx in (-1, 1):
            gx, gz, _ = at(nodes, node, 0, sx*14.0)
            P.occupied.append((gx, gz, 5.0))
    set_nodes = along(ctx, lo + 3, hi - 3, 33)
    step = next((s for s in track['shortcuts'] if s['id'] == 'backstage_step'), None)
    for k, node in enumerate(set_nodes):
        side = 1 if k % 2 == 0 else -1
        if any(abs(node - bn) <= 1 for bn in bridge_nodes):
            continue
        asset, lat = [('forge-silo', 22.0), ('forge-ladle', 24.0), ('forge-conveyor', 18.0), ('forge-silo', 22.0)][k % 4]
        if asset == 'forge-conveyor' and step and step['node'] <= node <= step['exit_node']:
            lat += 5.0  # Sprint 6 I01-T08: its two head posts stood in the Backstage Step trench; 5 m out they clear the pit, the belt still spans the service road 6 m up
        if asset == 'forge-ladle' and moving(P, 'forge_set', asset, node, side*(P.edge(node) + lat), dict(type='oscillate', axis='z', local_axis=True, amplitude=3.5, speed=.035, phase=.55)):
            continue                                              # the ladle gantry rolls along its rails
        P.at_node('forge_set', asset, node, side*(P.edge(node) + lat), face='road')
    wall_skip = [(bn - 3, bn + 3) for bn in bridge_nodes]
    for si, side in enumerate((-1, 1)):
        node, k = lo + 1, si*2
        while node <= hi - 1:
            nxt = ctx.node_after(node, 16.6)
            if nxt <= node:
                break
            if not any(abs(node - pn) <= 2 for pn in press_nodes) and not any(a <= node <= b for a, b in wall_skip):
                P.at_node('forge_wall', ['forge-wall-a', 'forge-wall-b'][k % 2], node, side*(P.edge(node) + 3.0 + 4.6), face='road')
            node, k = nxt, k + 1
    P.at_node('forge_gantry', 'forge-gantry', ctx.node_before(track['timed_hazards'][0]['node'], 26), 0, face='back', spans=True)
    P.at_node('forge_gantry', 'forge-gantry', ctx.node_before(track['timed_hazards'][2]['node'], 26), 0, face='back', spans=True)
    chimneys = []
    for k, node in enumerate(along(ctx, lo + 6, hi - 6, 34)):
        side = 1 if k % 2 == 0 else -1
        item = P.at_node('forge_furnace', 'forge-furnace', node, side*(P.edge(node) + 24.0), face='road')
        if item:
            chimneys.append(item)
    crane_node = ctx.node_after(m['twist_start'], 16)
    # The gantry crane travels on its rails (across its span, 12 m over 50 s): a far background motion that costs one model component.
    if not moving(P, 'forge_crane', 'forge-crane', crane_node, P.outside(crane_node)*(P.edge(crane_node) + 52.0), dict(type='oscillate', axis='z', local_axis=True, amplitude=6.0, speed=.02, phase=.1)):
        P.at_node('forge_crane', 'forge-crane', crane_node, P.outside(crane_node)*(P.edge(crane_node) + 52.0), face='road')
    P.lavas = []
    for k, node in enumerate(along(ctx, lo + 10, hi - 4, 26)):
        item = P.at_node('lava', 'lava-pool', node, (-1 if k % 2 else 1)*(P.edge(node) + 40.0), face='road', spans=True)
        if item:
            P.lavas.append(item)
    for node in bends(ctx, m['twist_start'], m['twist_end'], 11, minimum=.1):        # real bends only: the S-twist inflection has no outside
        side = P.outside(node)
        P.at_node('twist_chevron', chevron(side), node, side*(P.edge(node) + 2.2), face='road')
    backstage_step_board(P, next(r for r in track['shortcuts'] if r['id'] == 'backstage_step'))
    P.chimneys = chimneys
    # --- BACKSTAGE: the hall over the BACKSTAGE BRIDGE (Sprint 6 I01-T06), the crew yard in it, case stacks and towers around the detour
    cut_b = next(r for r in track['shortcuts'] if r['id'] == 'backstage_cut')
    x, z, y, heading = chord_frame(cut_b, .5)                 # on the ground: the bridge deck runs through the hall above its floor
    P.put('backstage_hall', 'backstage-hall', x, z, heading, y=y, spans=True)
    # The crew yard: wagons and flight-case stacks along the hall walls, outside the pit walls under the open deck (route_walls: deck_pit).
    pit = cut_b['deck_pit']
    for k, u in enumerate((.30, .38, .46, .54, .62, .70)):
        rx, rz, _, rh = route_frame(cut_b, u)
        cy = chord_frame(cut_b, u)[2]
        for side in (-1, 1):
            asset = ('backstage-wagon', 'flight-case-stack-a')[(k + (side > 0)) % 2]
            lat = side*(cut_b['width']/2 + pit['offset'] + .25 + 1.6)
            gx, gz = rx + math.cos(rh)*lat, rz - math.sin(rh)*lat
            if main_distance(track, gx, gz) < track['shoulder'] + 1.0:           # the main road passes the hall: no case stack or wagon stands on its asphalt or shoulder
                continue
            P.put('hall_gear', asset, gx, gz, face_yaw(rh, side, 'road') + (k % 2 - .5)*.1, y=cy, spans=True)
    for u in (.34, .66):
        rx, rz, _, rh = route_frame(cut_b, u)
        lat = cut_b['width']/2 + pit['offset'] + .25 + 1.8
        P.put('hall_light', 'backstage-truss-lights', rx + math.cos(rh)*lat, rz - math.sin(rh)*lat, face_yaw(rh, 1, 'road'), y=chord_frame(cut_b, u)[2], spans=True)
    for u in (.05, .95):
        x, z, y, heading = route_frame(cut_b, u)
        for side in (-1, 1):
            P.put('cut_b_chevron', chevron(side), x + math.cos(heading)*side*7.5, z - math.sin(heading)*side*7.5,
                  face_yaw(heading, side, 'road'), y=y)
    lo, hi = ctx.zone('backstage')
    for k, node in enumerate(along(ctx, lo + 2, hi - 2, 12)):
        side = P.outside(node)
        P.at_node('stage_case', ['backstage-cases', 'flight-case-stack-b', 'backstage-rack-wall', 'backstage-wagon', 'amp-rack-tower'][k % 5], node,
                  side*(P.edge(node) + 4.5), face='road', extra_yaw=(k % 3 - 1)*.12)
        P.at_node('stage_case_in', ['flight-case-stack-a', 'backstage-cases', 'backstage-wagon', 'backstage-rack-wall'][k % 4], node,
                  -side*(P.edge(node) + 4.5), face='road', extra_yaw=(k % 3 - 1)*.1)
    for k, node in enumerate(along(ctx, lo + 5, hi - 5, 26)):             # free-standing truss light trees around the crew compound
        P.at_node('backstage_lights', 'backstage-truss-lights', node, (-1 if k % 2 else 1)*(P.edge(node) + 9.5), face='road')
    for k, node in enumerate(along(ctx, lo + 3, hi - 3, 20)):
        P.at_node('backstage_container', ['container-stack-a', 'container-stack-b'][k % 2], node, P.outside(node)*(P.edge(node) + 12.0), face='road')
    for k, node in enumerate(along(ctx, m['cut_exit'] + 4, hi - 6, 26)):
        for side in (-1, 1):
            P.at_node('backstage_tower', ['speaker-tower-giant-c', 'speaker-tower-giant-b'][(k + (side > 0)) % 2], node, side*(P.edge(node) + 10.0), face='road', **vary(var))
    for node in along(ctx, lo + 4, hi - 4, 18):
        P.at_node('backstage_banner', ['metal-banner-d', 'metal-banner-c'][(node // 18) % 2], node, P.outside(node)*(P.edge(node) + 3.8), face='road')
    # --- SPEAKER JUMP: monolith towers at the lips, the arch before the ramp, stands on the landing deck
    lo, hi = ctx.zone('jump')
    ramp = m['ramp']
    for side in (-1, 1):
        P.at_node('jump_monolith', 'speaker-tower-giant-c', ramp + 2, side*(P.edge(ramp + 2) + 9.0), face='road', ground=True)
        P.at_node('jump_monolith', 'speaker-tower-giant-c', ramp + 8, side*(P.edge(ramp + 8) + 9.0), face='road', ground=True)
    P.at_node('jump_arch', 'jump-arch', ramp - 9, 0, face='back', spans=True)
    for side in (-1, 1):                                       # fire towers flank the flight path between the monoliths, on the terrain beside the plateau
        fire_tower(P, 'jump_fire', ramp + 5, side*(P.edge(ramp + 5) + 4.4), 1.5, ground=True)
    gap = track['deck_gaps'][0]                               # Sprint 6 I01-T07: IRON LEAP, the pit behind the risk ramp (iron_chorus.IRON_LEAP_PIT)
    for node in along(ctx, m['jump_start'] - 4, m['jump_end'] - 2, 22):          # supports under the raised plateau, its climb and its descent
        if gap['from_node'] - 1 <= node <= gap['to_node'] + 1:                    # a 24 m pier would stand in the pit: under the solid deck before or behind it
            node = gap['from_node'] - 1 if node - gap['from_node'] < gap['to_node'] - node else gap['to_node'] + 1
        top = P.node_y(node) - 0.7
        if top > 1.4:
            deck = nodes[node - 1].get('width', track['width']) + 2*track['shoulder']
            P.at_node('plateau_pier', 'bridge-pier', node, 0, face='forward', ground=True, spans=True, scale=[round(deck/24.2, 3), round(top/10.05, 3), 1.0])
    # The IRON LEAP name board: on the dead deck behind the funnel (track_geometry.deck_gap_parts), its posts on the funnel wall and on the barrier, the
    # board 3.2 m over the deck, facing the karts that come up to the risk ramp (its panel reaches 0.45 m over the ramp's outer edge, 2.4 m above a kart there).
    board = (gap['funnel']['full'], 3.0)
    edge = nodes[board[0] - 1].get('width', track['width'])/2
    P.at_node('iron_leap_board', 'iron-leap-board', board[0], gap['side']*(edge + .25 + 1.875), along=board[1], face='back', spans=True)
    wall_seq(P, ctx, 'landing_stand', lite, ramp + 12, m['landing_end'] + 10, 6.5, ground=True)
    for node in along(ctx, lo + 2, ramp - 12, 16):
        for side in (-1, 1):
            fire_tower(P, 'jump_torch', node, side*(P.edge(node) + 3.8), 1.2, core=(node // 16 + (side > 0)) % 2 == 0)
    for node in along(ctx, m['landing_end'] + 4, hi - 2, 22):
        for side in (-1, 1):
            P.at_node('jump_tower', 'speaker-tower-giant-b', node, side*(P.edge(node) + 8.0), face='road', ground=True, **vary(var))
    # --- FINALE: outer chevrons, crowds, towers and banners lead back to the Main Stage
    lo, hi = ctx.zone('finale')
    for node in bends(ctx, lo + 1, hi, 11):
        side = P.outside(node)
        P.at_node('finale_chevron', chevron(side), node, side*(P.edge(node) + 2.2), face='road')
    for node in along(ctx, lo + 4, hi - 2, 16):
        fire_tower(P, 'finale_torch', node, P.outside(node)*(P.edge(node) + 3.8), 1.2, core=(node // 16) % 2 == 0)
        P.at_node('finale_banner', ['metal-banner-c', 'metal-banner-d'][(node // 16) % 2], node, -P.outside(node)*(P.edge(node) + 3.8), face='road')
    wall_seq(P, ctx, 'finale_stand', lite, lo + 3, hi - 1, 6.5)
    for k, node in enumerate(along(ctx, lo + 4, hi, 30)):
        P.at_node('finale_tower', ['speaker-tower-giant-a', 'speaker-tower-giant-c'][k % 2], node, P.outside(node)*(P.edge(node) + 16.0), face='road', **vary(var))
    for k, node in enumerate(along(ctx, lo_f + 8, hi_f - 8, 38)):
        item = P.at_node('forge_gear', 'forge-gear', node, (-1 if k % 2 else 1)*(P.edge(node) + 9.0), y=5.8, face='road')
        if item:
            P.gears.append(item)
    dress_pit(P, ctx)                                          # the Festival Service Lane: walls, bays, gantries, platforms, crew and props
    # (I01-T13) the old `pit_back_stand` row here never placed a stand (the pit zone 363-368 lies before the arena 1-53, so its node range
    # was empty); the stand row behind the bays is now `behind()` in iron_chorus_dress_pit.py, on raised decks.
    seal_mouths(P, track, pit=True, kinds=('corridor', 'bridge'))       # the Backstage Bridge (I01-T06) keeps its mouth seals
    fill_stands(P)
    infield(P, track, rng)
    far_field(P, track, rng)
    fan_groups(P, ctx)                                         # last, so the groups take only ground nothing else claimed (no other prop moves)
    return P


def light_pools(P, ctx):
    m, nodes = ctx.marks, ctx.nodes

    def pool(node, along_, lateral, y, color, radius, intensity, priority, energy=.35, pulse=.25):
        x, z, _ = at(nodes, node, along_, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    pools = [pool(1, 24, 0, 6.0, [1, .74, .42], 24, 2.6, 3.4, .3, .15),
             pool(m['arena_mid'], -2, 0, 5.0, [1, .52, .20], 18, 2.8, 3.0, .45, .3),
             pool(m['ramp'], 0, 0, 5.0, [1, .55, .2], 16, 2.4, 2.6, .4, .3),
             pool(m['jump_end'] + 6, 0, 0, 5.0, [.34, .72, 1], 14, 1.25, 2.0, .3, .3)]      # blue accent, kept below the white-out threshold of the lane markings
    for h in forge_presses(P.track)[::2]:
        pools.append(pool(h['node'], -4, 0, 5.0, [1, .45, .12], 13, 2.3, 2.3, .4, .3))
    for h in P.track['timed_hazards']:
        if h['id'].startswith('stage_jet'):                                    # the pyro lights the sweep: a warm accent over each nozzle plate
            pools.append(pool(h['node'], 0, h['side']*(P.edge(h['node']) - .25 - h['reach']/2), 5.5, [1, .50, .18], 12, 2.4, 2.2, .45, .35))
    pools.append(pool(ctx.node_after(m['cut_entry'], 40), 0, 0, 5.0, [1, .62, .22], 14, 2.2, 2.0, .3, .2))
    lane = next(r for r in P.track['shortcuts'] if r['id'] == 'amp_cut')['points'][4]     # Sprint 6 I01-T05: forge glow in the middle of the Foundry Lane S
    pools.append(dict(position=[round(lane['x'], 2), round(lane.get('y', 0) + 5.0, 2), round(lane['z'], 2)], color=[1, .45, .12], radius=14, intensity=2.0,
                      priority=2.0, music=dict(energy=.35, pulse=.2)))
    # Sprint 6 I01-T02: concert lighting in three places (data only, no geometry). Gold and amber, kept near the road edge or low
    # intensity so lane markings stay below the white-out threshold; no pulse stronger than the existing pools (.15 to .3).
    for side in (-1, 1):                                  # entrance: the two light axes of a double-guitar rig cross the start straight toward the stage
        pools.append(pool(1, 46, side*(P.edge(1) + 4.5), 6.5, [1, .80, .38], 16, 1.3, 2.5, .3, .15))
    pools.append(pool(m['neck_start'] + 8, 0, 0, 4.5, [1, .78, .30], 15, 1.4, 2.4, .25, .1))     # setpiece: gold light on the fretboard neck
    pools.append(pool(m['headstock'] + 3, 0, 0, 4.5, [1, .55, .18], 14, 1.5, 2.4, .3, .15))      # setpiece: amber over the crest, the brake point of the descent
    pools.append(pool(m['finale_end'] - 8, 0, 0, 5.0, [1, .74, .40], 18, 1.8, 2.6, .3, .15))      # finish: warm gold on the closing sweep into the line
    return pools + pit_light_pools(P, ctx)


def life(P, ctx):
    nodes = ctx.nodes
    out = list(P.hardware) + list(P.hazard_life)
    for k, (x, y, z, s, *rest) in enumerate(P.flames):
        # Layered flame: the outer tongues flicker (stretch/thin, music-deepened), the lighter core inside swirls on its own clock.
        out.append(entry(f'flame_{k}', 'flame-big', x, round(y, 3), z, round(k*.9, 3), scale=round(s, 3),
                         environment_animation=dict(type='flicker', speed=round(1.05 + (k % 5)*.08, 3), amplitude=.17, squash=.55,
                                                    music_gain=.6, phase=round((k % 7)*.137, 3)), unlit=True))
        if not rest or rest[0]:
            out.append(entry(f'flame_core_{k}', 'flame-core', x, round(y, 3), z, 0, scale=round(s*1.35, 3),
                             environment_animation=dict(type='rotate', axis='y', speed=round(.8 + (k % 4)*.12, 3), phase=round((k % 5)*.2, 3)), unlit=True))
    for k, item in enumerate(P.crowds + P.pit_crowd):
        p = item['position']
        out.append(entry(f'crowd_{k}', 'crowd-block-' + item['kind'], p['x'], p['y'], p['z'], item['yaw'],
                         environment_animation=dict(type='oscillate', axis='y', speed=.9, bpm_sync=True, amplitude=.09, music_gain=1.6,
                                                    phase=round((k*.19) % 1, 2))))
    for k, item in enumerate(P.chimneys):
        p = item['position']
        out.append(entry(f'vent_rotor_{k}', 'vent-rotor', p['x'], round(p['y'] + 27.2, 3), p['z'], item['yaw'],
                         environment_animation=dict(type='rotate', axis='y', speed=1.1, music_gain=.2)))
    for k, item in enumerate(P.lavas):
        p = item['position']
        out.append(entry(f'lava_sparks_{k}', 'ambient-sparks', p['x'], round(p['y'] + .8, 3), p['z'], item['yaw'], unlit=True, scale=2.4,
                         environment_animation=dict(type='scroll', axis='y', speed=.9, distance=4.5, phase=round(.17*k, 2), minimum_energy=.35)))
    for k, item in enumerate(P.chimneys[:5]):
        p = item['position']
        out.append(entry(f'furnace_smoke_{k}', 'smoke-plume', p['x'], round(p['y'] + 30.0, 3), p['z'], item['yaw'], scale=3.0,
                         environment_animation=dict(type='scroll', axis='y', speed=.07, distance=10, phase=round(.3 + k*.27, 2), min=.6)))
    for k, item in enumerate(P.gears):
        p = item['position']
        out.append(entry(f'forge_gear_{k}', 'forge-gear', p['x'], p['y'], p['z'], item['yaw'],
                         environment_animation=dict(type='rotate', axis='z', speed=(.32 if k % 2 else -.28), music_gain=.2)))
    for ident, asset, x, y, z, yaw, animation, extra in P.moving:
        out.append(entry(ident, asset, x, y, z, yaw, environment_animation=animation, **extra))
    fx, fy, fz, fyaw = P.ferris
    out.append(entry('ferris_wheel', 'ferris-wheel', fx, fy, fz, fyaw, environment_animation=dict(type='rotate', axis='z', speed=.07)))
    g = P.track['ground']
    out.append(entry('blimp', 'blimp', round(g['x'] - 40), 95, round(g['z'] + 40), 0,
                     environment_animation=dict(type='rotate', axis='y', speed=.035)))
    return out
