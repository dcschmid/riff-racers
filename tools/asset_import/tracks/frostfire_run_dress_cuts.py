"""THE ROUTES: the HIGH ROAD (portals, posts and timber trestles under the ledge), the FROSTFIRE LEAP (id `hellfire_leap`: the lava arch, the fire platform with the ramp and its
torches, the frost platform of the landing, the parapets, piers) and the GLACIER CUT (the ice tunnel, its crystals and its ice sign). Everything is placed from the route polylines of `track['shortcuts']`, which `frostfire_run_cuts.py` wrote, so a retune
of the routes moves the dressing with them. The LAVA VENT BYPASS has only its guide wall here (`vent_funnel`); its causeway, kettle, heat plates and lamps are in `frostfire_run_dress_vents.py`."""
import math
from layout_life import entry
from layout_props import SIZE
from track_geometry import main_distance
from tracks import frostfire_run_cuts as cuts


def route(P, rid):
    """The route from its fork on: every distance in the dressing counts from there (the lead on the straight before it, `cuts.LEADS`, carries no dressing)."""
    return cuts.from_fork(next(r for r in P.track['shortcuts'] if r['id'] == rid))


def length(r):
    return sum(math.hypot(b['x'] - a['x'], b['z'] - a['z']) for a, b in zip(r['points'], r['points'][1:]))


def on_route(r, s):
    """(x, z, y, yaw, air) at arclength `s` along the route polyline."""
    pts = r['points']
    for a, b in zip(pts, pts[1:]):
        seg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if s <= seg or b is pts[-1]:
            u = max(0.0, min(1.0, s / seg)) if seg else 0.0
            return (a['x'] + (b['x'] - a['x']) * u, a['z'] + (b['z'] - a['z']) * u, a.get('y', 0) + (b.get('y', 0) - a.get('y', 0)) * u,
                    math.atan2(b['x'] - a['x'], b['z'] - a['z']), bool(a.get('air')))
        s -= seg
    return pts[-1]['x'], pts[-1]['z'], pts[-1].get('y', 0), 0.0, False


def route_distance(P, x, z):
    """Metres from (x, z) to the nearest shortcut polyline (infinity without routes)."""
    best = math.inf
    for r in P.track.get('shortcuts', []):
        for a, b in zip(r['points'], r['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0.0, min(1.0, ((x - a['x']) * dx + (z - a['z']) * dz) / (dx * dx + dz * dz or 1.0)))
            best = min(best, math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u))
    return best


def side(x, z, yaw, lateral):
    return x + math.cos(yaw) * lateral, z - math.sin(yaw) * lateral


def clear_of_road(P, x, z, margin=2.0):
    return main_distance(P.track, x, z) >= margin


def first_clear(P, r, lo, hi, half, step=2.0, margin=2.5):
    """First chord position in [lo, hi] where both ends of a `half` wide gate stand clear of the main road; falls back to `hi`."""
    s = lo
    while s <= hi:
        x, z, y, yaw, air = on_route(r, s)
        if all(clear_of_road(P, *side(x, z, yaw, v), margin) for v in (-half, half)):
            return s
        s += step
    return hi


def last_clear(P, r, lo, hi, half, step=2.0, margin=2.5):
    """Last chord position in [lo, hi] (searching down from hi) where both ends of a `half` wide gate stand clear of the main road; None when there is none."""
    s = hi
    while s >= lo:
        x, z, y, yaw, air = on_route(r, s)
        if all(clear_of_road(P, *side(x, z, yaw, v), margin) for v in (-half, half)):
            return s
        s -= step
    return None


GLACIER_SIGN = 17.0                           # metres along the cut where the snowflake sign stands (the ice begins 22 m further on)
GLACIER_FUNNEL = ((-14.0, -15.0), 10.5)          # the guide wall in chord coordinates of the Glacier Cut: where it leaves the barrier of the road (metres from the fork, metres beside the chord), where the wall of the cut begins


def seal_mouths(P, ctx):
    """Close the pocket beside every shortcut mouth, every merge and the pit lane's mouth and tail. An opening removes whole barrier segments (about 5 m), so between the end of the main barrier
    and the side wall of a corridor, the narrow deck of a bridge route or the pit wall a free pocket of 2-4 m remained, and a kart that bounced along the barrier into it left the road (the destructive
    collision probe of 2026-10-14 drove 11 of 24 opening trials of this track off its road, the kart ended 1-2 m below it at the mouths of the High Road, the Frostfire Leap and the Glacier Cut). The
    seals are barrier landmarks with a collision box, exactly where the removed barrier lies outside the corridor, the deck or the lane (`track_mouths`)."""
    from track_mouths import mouth_walls, mouth_connectors
    P.pit = True                              # the seals at the pit lane's mouth and tail stand right beside its reserved footprint on purpose
    try:
        nodes = ctx.nodes
        seals = mouth_walls(P.track, True, ('corridor', 'bridge'))
        for base, pieces in (('mouth_wall', seals), ('mouth_link', mouth_connectors(P.track, seals))):
            for x, _y, z, _w, _h, length, yaw, _pitch in pieces:
                node = min(range(len(nodes)), key=lambda i: (nodes[i]['x'] - x) ** 2 + (nodes[i]['z'] - z) ** 2)
                P.put(base, 'ff-barrier-a', x, z, yaw, nodes[node].get('y', 0.0), scale=[1.0, 1.0, round(length / 4.5, 3)], spans=True,
                      boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(length + .3, 3)])])
    finally:
        P.pit = False


def glacier_funnel(P, ctx):
    """The guide wall in front of the Glacier Cut (Sprint 6 F05-T05). The right-hand wall of the cut began with a blunt end inside the wide shoulder of the fork: a kart that came over from the racing line
    and slid on, on ice or in snow, hit it head-on (45 of the 63 hard hits of the snow races of F05-T00). A straight barrier leads from the barrier of the road, along the edge of the asphalt, to the end of that wall at about 11 degrees."""
    r, c = route(P, 'glacier_cut'), cuts.GLACIER
    inner = c['lane'] - c['width'] / 2 - .35                               # the line of the cut's own right-hand wall
    (s0, v0), s1 = GLACIER_FUNNEL
    v1 = inner
    count = max(1, round(math.hypot(s1 - s0, v1 - v0) / 4.5))
    for i in range(count):
        a, b = i / count, (i + 1) / count
        x0, z0, _ = cuts.frame(ctx, 'glacier_entry', 'glacier_exit', s0 + (s1 - s0) * a, v0 + (v1 - v0) * a)
        x1, z1, _ = cuts.frame(ctx, 'glacier_entry', 'glacier_exit', s0 + (s1 - s0) * b, v0 + (v1 - v0) * b)
        length = math.hypot(x1 - x0, z1 - z0)
        P.put('glacier_funnel', 'ff-barrier-a', (x0 + x1) / 2, (z0 + z1) / 2, math.atan2(x1 - x0, z1 - z0), r['points'][0]['y'], scale=[1.0, 1.0, round(length / 4.5, 3)], spans=True,
              boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(length + .3, 3)])])


def vent_funnel(P, ctx):
    """The guide wall in front of the Lava Vent Bypass (Sprint 6 F05-T06): its right-hand wall begins 2.4 m inside the barrier of the road, on the shoulder. The guide wall leads from the head of that barrier (behind the open side of
    the Frostfire Leap) to the head of the wall at about 12 degrees, on the shoulder all the way, so nobody meets a blunt end."""
    r, c = route(P, 'lava_vent_bypass'), cuts.VENTS
    a, b = r['points'][0], r['points'][1]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    x1, z1 = side(a['x'], a['z'], yaw, -(c['width'] / 2 + .35))
    seal = min((q for q in P.items if q['id'].startswith('mouth_wall')), key=lambda q: math.hypot(q['position']['x'] - x1 - 14.0 * math.sin(yaw + math.pi), q['position']['z'] - z1 - 14.0 * math.cos(yaw + math.pi)))
    x0, z0 = seal['position']['x'], seal['position']['z']
    total = math.hypot(x1 - x0, z1 - z0)
    count = max(1, round(total / 4.5))
    for i in range(count):
        P.put('vent_funnel', 'ff-barrier-a', x0 + (x1 - x0) * (i + .5) / count, z0 + (z1 - z0) * (i + .5) / count, math.atan2(x1 - x0, z1 - z0), a['y'], scale=[1.0, 1.0, round(total / count / 4.5, 3)], spans=True,
              boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(total / count + .3, 3)])])


SIZE.update({'ff-wind-field': (4.2, 11.9), 'ff-wind-fins': (1.7, 12.0), 'ff-wind-pole': (1.2, .5), 'ff-wind-sign': (11.6, 1.0)})
WIND_POLES = (-4.1, 3.4)                      # metres along the deck from the middle of the gust to the two masts on the lee side, between the lantern posts
WIND_MAST = 4.95                              # metres from the middle of the deck to a mast (its bracket ends at the edge of the deck)
WIND_HINGE = (4.0, -.3)                       # the arm of a mast: its height over the deck, and how far it reaches toward the driver
WIND_ARMS = (5.2, 7.95, -1.36)                # the arms on the portal (`ff-wind-sign`): metres to each side, height, in front of the portal


def bridge_wind(P, ctx, portal):
    """The Ice Bridge Winds on the climb of the High Road (Sprint 6 F05-T10). Static: the blown ice with its arrows and the red and black kerb of the endangered edge (`ff-wind-field`), the ice blades that keep the right half calm
    (`ff-wind-fins`), two masts, the board under the lintel of the portal. On the clock of the hazard: the arrows of that board, the lamps in the kerb, four streamers that lift, the snow that is blown over the lee half
    (`ff-spindrift`, a GPU field: game/render/spindrift.vp). Nothing here has a collider: the deck has open edges, as before."""
    from tracks import frostfire_run_hazards as traps
    wind = next(h for h in P.track['timed_hazards'] if h.get('cue') == 'icewind')

    def timed(**animation):
        return dict(type='timed', hazard=wind['id'], **animation)
    x0, z0, y0, h, grade = cuts.high_station(ctx, traps.WIND_AT)
    pitch, lee = round(-grade, 5), h + math.pi / 2          # the plates lie on the climb; +Z of a streamer points across the deck to the lee side, the driver's left

    def on_deck(along, left):
        x, z = side(x0, z0, h, left)
        return x + math.sin(h) * along, z + math.cos(h) * along, y0 + math.tan(grade) * along
    for base, asset in (('wind_field', 'ff-wind-field'), ('wind_fins', 'ff-wind-fins')):
        P.put(base, asset, x0, z0, h, y0, spans=True)['pitch'] = pitch
    y0r = round(y0, 3)
    P.hardware.append(entry('bridge_wind_edge', 'ff-wind-edge', x0, y0r, z0, h, pitch=pitch, unlit=True, environment_animation=timed(lamp=True, fixed=True, glow=True)))
    P.hardware.append(entry('bridge_wind_snow', 'ff-spindrift', x0, y0r, z0, h, pitch=pitch, environment_animation=timed(steam=True)))
    hinges = []
    for along in WIND_POLES:
        x, z, y = on_deck(along, WIND_MAST)
        P.put('wind_pole', 'ff-wind-pole', x, z, h, y, spans=True)
        hinges.append((x + math.sin(h) * WIND_HINGE[1], z + math.cos(h) * WIND_HINGE[1], y + WIND_HINGE[0]))
    px, pz, py, ph = portal
    P.put('wind_sign', 'ff-wind-sign', px, pz, ph, py, spans=True)
    P.hardware.append(entry('bridge_wind_arrows', 'ff-wind-rune', px, round(py, 3), pz, ph, unlit=True, environment_animation=timed(lamp=True, fixed=True)))
    for left in (-WIND_ARMS[0], WIND_ARMS[0]):
        x, z = side(px, pz, ph, left)
        hinges.append((x + math.sin(ph) * WIND_ARMS[2], z + math.cos(ph) * WIND_ARMS[2], py + WIND_ARMS[1]))
    for k, (x, z, y) in enumerate(hinges):
        P.hardware.append(entry(f'bridge_wind_streamer_{k + 1}', 'ff-wind-pennant', x, round(y, 3), z, lee, environment_animation=timed(swing=True, axis='x', sign=wind['side'])))


def high_road(P, ctx):
    r = route(P, 'high_road')
    L = length(r)
    # the portals: the mouth and the merge, facing the oncoming deck
    s_in = first_clear(P, r, 26.0, 70.0, 9.0)
    x, z, y, yaw, _ = on_route(r, s_in)
    P.put('high_portal', 'ff-high-portal', x, z, yaw + math.pi, y, spans=True)
    bridge_wind(P, ctx, (x, z, y, yaw))
    s_out = last_clear(P, r, L - 130.0, L - 30.0, 9.0)      # the merge portal stands where the legs are clear of the Low Road (the deck is flush with the road in the last 40 m)
    if s_out is not None:
        x, z, y, yaw, _ = on_route(r, s_out)
        P.put('high_portal', 'ff-high-portal', x, z, yaw + math.pi, y, spans=True)
    # lantern posts on both edges of the ledge, a timber trestle under it every 15 m
    s = 12.0
    k = 0
    while s < L - 10.0:
        x, z, y, yaw, air = on_route(r, s)
        if not air:
            for v in (-4.65, 4.65):                                         # bolted to the outside of the deck edge (half width 4.0), so no lantern stands on the road a kart drives on
                px, pz = side(x, z, yaw, v)
                if clear_of_road(P, px, pz, 1.2):                           # where the deck still lies on the main road the lane is painted, not lined with posts
                    P.put('high_post', 'ff-high-post', px, pz, yaw, y, spans=True)
        s += 9.0
        k += 1
    s = 38.0
    while s < L - 36.0:
        x, z, y, yaw, air = on_route(r, s)
        if y > 4.2 and not air and clear_of_road(P, x, z, -1.0):                    # no trestle where the deck lies on the road (the road's own foundation carries it)
            P.put('trestle', 'ff-trestle', x, z, yaw, 0.0, [1.0, max(.3, (y - .45) / 10.9), 1.0], spans=True)
        s += 15.0
    m = ctx.marks
    # rune monoliths at the fork: the fork is the first thing the driver reads from afar
    for sgn, name in ((1, 'ff-rune-monolith-a'), (-1, 'ff-rune-monolith-a')):
        P.at_node('fork_monolith', name, m['split_entry'], sgn * (P.edge(m['split_entry']) + 8.0), along=-6.0, face='road', spans=True)
    node = ctx.node_after(m['split_exit'], 10)
    P.at_node('merge_monolith', 'ff-rune-monolith-a', node, P.edge(node) + 8.0, face='road', spans=True)


LEAP_TORCH = 6.1                              # metres from the middle of the ramp to the torches
RAIL = 4.0                                    # length of the parapet modules `ff-leap-rail` (embers, before the gap) and `ff-leap-rail-frost` (behind it)


def leap_rails(P, r, c):
    """The parapets of the Frostfire Leap (Sprint 6 F05-T07), one straight run after the other. The glowing slit of the module looks at the lane. Beside the ramp they climb with it in steps (the plinths
    under them belong to `ff-leap-takeoff`), so the wall stays .8 m or more above the plank up to the lip."""
    x0, z0, y, _, _ = on_route(r, 0.0)
    yaw = math.atan2(r['points'][-1]['x'] - x0, r['points'][-1]['z'] - z0)          # the chord, not its first metres (they bend by a millimetre a metre)
    edge = c['gap'][1] - 1.0
    for s0, v0, s1, v1 in c['rails']:
        a, b = (tuple(p + d * s_ for p, d in zip(side(x0, z0, yaw, -v), (math.sin(yaw), math.cos(yaw)))) for s_, v in ((s0, v0), (s1, v1)))
        total = math.dist(a, b)
        count = max(1, round(total / RAIL))
        turn = math.atan2(b[0] - a[0], b[1] - a[1]) + (math.pi if v0 < 0 else 0.0)
        for i in range(count):
            u = (i + .5) / count
            on_ramp = (s0 + (s1 - s0) * u - c['ramp'][0]) / (c['ramp'][1] - c['ramp'][0])
            step = round(max(0.0, on_ramp * c['ramp_height'] - .25), 2) if on_ramp < 1 else 0.0
            P.put('leap_rail', 'ff-leap-rail' if s0 < edge else 'ff-leap-rail-frost', a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u, turn, y + step, scale=[1.0, 1.0, round(total / count / RAIL, 3)], spans=True,
                  boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(total / count + .1, 3)])])


def hellfire(P, ctx):
    r = route(P, 'hellfire_leap')
    c = cuts.LEAP
    s = first_clear(P, r, 30.0, 64.0, 9.5)
    x, z, y, yaw, _ = on_route(r, s)
    gate = P.put('leap_gate', 'ff-leap-gate', x, z, yaw + math.pi, y, spans=True)
    if gate is not None:
        P.occupied.append((x, z, 14.0))
        for sg in (-1, 1):
            gx, gz = side(x, z, yaw, sg * 9.0)
            P.flames.append((gx, y + 15.5, gz, 2.6))
            P.sparks.append((gx, y + 18.0, gz))
    # TWO PLATFORMS OVER THE LAVA (Sprint 6 F05-T07): the ramp stands on the fire platform (`ff-leap-takeoff`, origin on the deck at the foot of the ramp), the landing is the frost platform (`ff-leap-landing`, origin on the
    # deck under the landing edge). Until then the masonry of the old take-off stood 2.3 m high and level across the whole lane, from 3.5 m before the ramp to its lip: the driver saw a wall, drove through it and never saw the ramp.
    # Nothing of the two modules stands over the ramp plank or the deck now (tests/test_frostfire_leap.py). The box of the landing is the abutment under its edge (frostfire_run_cuts: why).
    pts = r['points']
    air = [i for i, p in enumerate(pts) if p.get('air')]
    x0, z0, y, yaw, _ = on_route(r, 0.0)
    edge = math.dist((x0, z0), (pts[air[-1] + 1]['x'], pts[air[-1] + 1]['z']))                      # metres along the route: the landing edge, the foot of the ramp (its frame is the first `air` point)
    foot = math.dist((x0, z0), (pts[air[0]]['x'], pts[air[0]]['z'])) - (c['ramp'][1] - c['ramp'][0]) / 2
    a = c['abutment']
    tall = y - a['below']                                        # down to the ground under the lava
    wall = [dict(id='abutment', position=dict(x=0, y=round(-a['below'] - tall / 2, 3), z=round(a['inset'] + a['depth'] / 2, 3)), size=[a['width'], round(tall, 3), a['depth']])]
    for s_, asset, boxes in ((foot, 'ff-leap-takeoff', None), (edge, 'ff-leap-landing', wall)):
        x, z, y, yaw, _ = on_route(r, s_)
        P.put('leap_ruin', asset, x, z, yaw, y, boxes=boxes, spans=True)
    for sg in (-1, 1):                                     # a torch on the outside of each parapet of the take-off
        x, z, y, yaw, _ = on_route(r, foot + 3.1)
        px, pz = side(x, z, yaw, sg * LEAP_TORCH)
        item = P.put('leap_marker', 'ff-leap-torch', px, pz, yaw, y, spans=True)
        if item is not None:
            P.flames.append((px, y + 6.9, pz, 2.2))
    leap_rails(P, r, c)
    # piers under the climb and the platform (basalt, scaled to the deck height); the landing abutment replaces the first pier of the platform
    for s_ in (46.0, 58.0, 126.0):
        x, z, y, yaw, air = on_route(r, s_)
        if y > 3.0:
            P.put('leap_pier', 'ff-basalt-pillar-a', x, z, yaw, 0.0, [.55, max(.2, (y - .5) / 24.0), .55], spans=True)
    # the canyon rim: stands and viewing platforms on the outside of the chord, looking at the jump
    for s_, name in ((90.0, 'ff-stand-b'), (118.0, 'ff-platform-b')):
        x, z, y, yaw, _ = on_route(r, s_)
        px, pz = side(x, z, yaw, -17.0)
        base = ctx.nodes[ctx.marks['leap_entry'] - 1].get('y', 0)
        if clear_of_road(P, px, pz, 3.0):
            P.put('leap_bed', 'ff-basalt-pillar-b', px, pz, yaw, 0.0, [.7 if name == 'ff-stand-b' else .55, max(.2, (base - .4) / 24.0), .7 if name == 'ff-stand-b' else .55], spans=True)
            P.put('leap_crowd', name, px, pz, yaw + math.pi / 2, base, spans=True)
            P.occupied.append((px, pz, 14.0))


def glacier(P, ctx):
    """The GLACIER CUT (Sprint 6 F05-T05): the fork is an ice tunnel. One kit module, modelled on the very line of the route (`ff-glacier-gate`: the shell with its openings towards the loop, the name over the
    mouth, the chevron boards on the outside of the bend, the ice floor of the rule `ice`), stands on the middle point of the ice; crystals mark the two mouths and a snowflake sign warns before the ice."""
    r = route(P, 'glacier_cut')
    L = length(r)
    c = cuts.GLACIER
    ice, a, b = r['ice'], r['points'][0], r['points'][-1]
    apex = r['points'][(ice['from'] + ice['to']) // 2 - 1]
    P.put('glacier_gate', 'ff-glacier-gate', apex['x'], apex['z'], math.atan2(b['x'] - a['x'], b['z'] - a['z']), apex['y'], spans=True)
    P.occupied.extend((p['x'], p['z'], 10.0) for p in r['points'][4:18])          # nothing of the later scatter stands in the shell
    x, z, y, yaw, _ = on_route(r, GLACIER_SIGN)
    x, z = side(x, z, yaw, -(c['width'] / 2 + 3.0))
    P.put('sign_ice', 'ff-sign-ice', x, z, yaw + math.pi, y, spans=True)
    for s_, name in ((8.0, 'ff-crystal-a'), (L - 8.0, 'ff-crystal-b')):
        x, z, y, yaw, _ = on_route(r, s_)
        for sg in (-1, 1):
            for reach in ((3.4, 5.2, 7.0) if s_ > 8.0 or sg > 0 else ()) + (10.5, 12.0, 15.0):                    # the cluster stands beside the mouth, never in it: clear of the corridor walls and of the main road
                px, pz = side(x, z, yaw, sg * (c['width'] / 2 + reach))
                if clear_of_road(P, px, pz, max(SIZE.get(name, (8, 8))) / 2 + 1.0) and P.put('mouth_crystal', name, px, pz, yaw + sg * .8, y, spans=True):
                    break
