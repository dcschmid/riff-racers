"""THE THREE SET PIECES: the STORMWALK CONNECTOR, the broken bridge (the torn truss with the wind signal on the climb, a side truss behind the landing, two broken ends, piers, a lava lake in the gorge), THE HAMMER (the RISK / SAFE gantry before the twin ramps and the
trestles under the plateau) and the MAINTENANCE TUNNEL (the entrance portal and the roofed gallery of segments). Everything is placed from the chord frames of the routes."""
import math
from layout_features import at
from layout_life import entry
from layout_props import face_yaw
from track_geometry import main_distance
from tracks import machine_reign_cuts as cuts
from tracks.machine_reign_dress import stations, walk

PIER_H = 22.05


def clear_station(P, ctx, s, reach=4.8):
    """First chord distance at or after `s` where all posts of a side truss (3.9 m either side of the chord, 6 m either end) stand `reach` m clear of the main road: the loop bulges away from the
    chord, but near the fork the first truss used to stand on the shoulder of the road."""
    while s < 60.0:
        x, z, h = cuts.frame(ctx, 'bridge_entry', 'bridge_exit', s, 0.0)
        posts = [(x + math.sin(h) * a + math.cos(h) * b, z + math.cos(h) * a - math.sin(h) * b) for a in (-6.0, 0.0, 6.0) for b in (-3.9, 3.9)]
        if all(main_distance(P.track, px, pz) >= reach for px, pz in posts):
            return s
        s += 1.0
    return s


def bridge(P, ctx):
    m = ctx.marks
    base = P.node_y(m['bridge_entry'])

    def f(s, v=0.0):
        return cuts.frame(ctx, 'bridge_entry', 'bridge_exit', s, v)

    def y(s):
        return base + cuts.deck_y(ctx, s)
    stormwalk(P, ctx, f, y)
    x, z, h = f(102.5)
    P.put('stormwalk_landing', 'tf-stormwalk-landing', x, z, h, y(102.5), spans=True)             # T04-T06: on the slope down to the merge, open to the loop so that a driver sees the karts he will join
    x, z, h = f(56.0)
    P.put('bridge_lip', 'tf-bridge-broken-b', x, z, h, y(56.0), spans=True)         # the tip reaches into the gap
    thunder_drop(P, f, y)
    for s in (46.0, 57.0, cuts.BRIDGE['platform'][0] + 3.5, 95.0):     # the third one carries the landing edge: its head (3.5 m deep) ends flush with the deck
        x, z, h = f(s)
        P.put('bridge_pier', 'tf-bridge-pier', x, z, h, 0.0, [1.0, max(.2, (y(s) - .5) / PIER_H), 1.0], spans=True)
    x, z, h = f(71.0)
    P.put('gorge_lava', 'tf-lava-pool-a', x, z, h, 0.0, [1.15, 1.15, 1.15], spans=True)
    P.occupied.append((x, z, 24.0))
    x, z, h = f(71.0, 17.0)
    P.put('gorge_fall', 'tf-lava-fall', x, z, h, 0.0, [1.0, .5, 1.0], spans=True)


def thunder_drop(P, f, y):
    """THUNDER DROP, the jump J1 (Sprint 6 T04-T07): the landing. The old far truss carried a striped bar 1 m high and two lamps across the front edge of the platform, without colliders: they hid
    the landing from the lip and slow jumps went through them. The new module has nothing above the deck where a kart flies: a painted landing field in storm blue, a white touch-down line, a
    lightning bolt on each side of the edge and the name on a gate behind the field. Its collision box is the abutment under the edge (machine_reign_cuts: why)."""
    a, (edge, end) = cuts.BRIDGE['abutment'], cuts.BRIDGE['platform']
    s = (edge + end) / 2
    x, z, h = f(s)
    tall = y(s) - a['below']                                 # down to the floor of the gorge
    wall = [dict(id='abutment', position=dict(x=0, y=round(-a['below'] - tall / 2, 3), z=edge - a['depth'] / 2 - s), size=[a['width'], round(tall, 3), a['depth']])]
    P.put('thunder_landing', 'tf-thunder-landing', x, z, h, y(s), boxes=wall, spans=True)


SOCK_HINGE = (4.87, 9.71, -6.35)          # the hinge of a windsock in the frame of tf-stormwalk-truss (metres to the side, up, along the deck)
GUST = (5.5, 11.0)                        # the gust starts this far on the windward side of the middle and reaches this far across


def stormwalk(P, ctx, f, y):
    """The first truss of the bridge, torn open by the storm on the lee side (Sprint 6 T04-T06): it lies on the slope of the climb (the beams of the old straight one hung across the deck), carries the name
    and the wind signal, and has nothing where a kart that is blown off the deck goes over the edge. The signal, the two windsocks and the gust follow the clock of the hazard (machine_reign_hazards.WIND);
    the red-orange rungs and the white arrows mark where it blows. No colliders: the deck has open edges, as before."""
    from tracks import machine_reign_hazards as traps
    wind = next(h for h in P.track['timed_hazards'] if h.get('cue') == 'wind')

    def timed(**animation):
        return dict(type='timed', hazard=wind['id'], **animation)
    s = clear_station(P, ctx, 41.0)
    x, z, h = f(s)
    P.put('stormwalk_truss', 'tf-stormwalk-truss', x, z, h, y(s), spans=True)
    P.hardware.append(entry('stormwalk_signal', 'tf-wind-lamp', x, round(y(s), 3), z, h, environment_animation=timed(lamp=True, fixed=True)))
    across = h + math.pi / 2                                 # +Z across the deck to the lee side, the driver's left
    for k, side in enumerate((-1, 1)):
        x, z, _ = f(s + SOCK_HINGE[2], side * SOCK_HINGE[0])
        P.hardware.append(entry(f'stormwalk_sock_{k}', 'tf-wind-sock', x, round(y(s) + SOCK_HINGE[1], 3), z, across, environment_animation=timed(swing=True, axis='x', sign=wind['side'])))
    x, z, _ = f(traps.WIND_AT)
    P.put('stormwalk_marks', 'tf-wind-field', x, z, h, y(traps.WIND_AT), spans=True)
    x, z, _ = f(traps.WIND_AT, wind['side'] * GUST[0])
    P.hardware.append(entry('stormwalk_gust', 'tf-wind-gust', x, round(y(traps.WIND_AT), 3), z, across, environment_animation=timed(grow=True, min=.001, travel=GUST[1])))


def hammer(P, ctx):
    m = ctx.marks
    r = m['hammer_ramp']
    P.at_node('hammer_gantry', 'tf-hammer-gantry', ctx.node_before(r, 30.0), 0, face='back', spans=True, scale=[1.2, 1.0, 1.0])
    lo, hi = ctx.zone('hammer')
    for k, (node, along) in enumerate(stations(ctx, lo + 12, hi - 2, 26.0, first=0.0)):
        y = P.node_y(node, along)
        if y > 8:
            P.at_node('trestle', 'tf-trestle', node, 0, along=along, face='forward', ground=True, spans=True, scale=[1.0, (y - .5) / 10.74, 1.0])
    P.at_node('hammer_beacon', 'tf-beacon', r, -P.edge(r) + .6, along=-8.0, face='road', spans=True)
    P.at_node('hammer_beacon', 'tf-beacon', r, P.edge(r) - .6, along=-8.0, face='road', spans=True)
    loading_docks(P, ctx, r)
    anvil_hop(P, ctx, r)


DOCK_FRONT = 4.3               # metres from the origin of tf-loading-dock to its front edge (measured from the GLB: +Z is the front)
DOCK_GAP = 1.8                 # the front edge of the dock stands this far beyond the barrier line
DOCK_DEPTH = 6.6
TRESTLE_REACH = 10.74          # height of tf-trestle at scale 1


def loading_docks(P, ctx, r):
    """Why the twin ramps are there: they are the loading ramps of an old transport yard. A raised steel dock with roller doors stands beside them on each side of the road, its deck at the height of the
    ramp lips, so the two steel bodies read as the ramps that trucks used to reach it. The Hammer plateau is a viaduct 12 m above the ground: each dock stands on two trestles (`tf-trestle`, rotated
    to run along the road and shortened to the dock's length) that reach down to the ground. Beyond the barrier, so nothing here has a collider."""
    y = P.node_y(r)
    for side in (-1, 1):
        lateral = side * (P.edge(r) + DOCK_GAP + DOCK_FRONT)
        x, z, heading = at(ctx.nodes, r, 2.0, lateral)
        item = P.put('loading_dock', 'tf-loading-dock', x, z, face_yaw(heading, side, 'road'), y - .5, spans=True)
        if item is None:
            continue
        P.occupied.append((x, z, 16.0))
        for along in (-4.5, 8.5):
            P.at_node('dock_trestle', 'tf-trestle', r, side * (P.edge(r) + DOCK_GAP + DOCK_DEPTH / 2 - 1.2), along=along, face='road', ground=True, spans=True,
                      scale=[.75, (y - .5) / TRESTLE_REACH, 1.0])


HOP_ALONG = 10.6               # middle of the service platform behind the ramp node, 4.6 m behind the lip of the risk ramp
HOP_LATERAL = 9.7              # its middle, driver's left: the tip hangs 3.6 m from the middle of the road (free strip: up to 3.5 m), the foot stands behind the barrier at the front of the loading dock
LANDING_MARK = {'hammer_risk': 'tf-hop-landing', 'hammer_normal': 'tf-hop-landing-safe'}      # painted fields, 24 m long like the zones


def anvil_hop(P, ctx, r):
    """ANVIL HOP (Sprint 6 T04-T08), jump J2: the loading dock on the driver's left reaches over the risk lane with a service platform that carries an anvil, 3.4 m clear above the road, top of the
    anvil 5.5 m. Every kart that is thrown by the risk ramp flies over it (with throttle from 5.5 m/s, without from 6), so it needs no collider (tests/test_anvil_hop.py). The landing
    zones are painted on the deck (`landing_mark_*` replaces the generic strips of circuit_features.landing_strips): an anvil where the karts touch down, arrows, and brake bars before the hairpin."""
    P.at_node('anvil_hop', 'tf-anvil-hop', r, HOP_LATERAL, along=HOP_ALONG, face='forward', spans=True)
    for z in P.track['landing_zones']:
        if z['ramp'] in LANDING_MARK:
            node, along = walk(ctx, z['node'], (z['start'] + z['finish']) / 2)
            P.at_node('landing_mark', LANDING_MARK[z['ramp']], node, z['offset'], along=round(along, 3), face='forward', spans=True)


def seal_mouths(P, ctx):
    """Close the pocket beside every shortcut mouth, every merge and the pit lane's mouth and tail. An opening removes whole barrier segments, so between the end of the main barrier and the corridor's own
    side wall (or the pit wall, or the narrow bridge deck) a free pocket of 2-4 m remains, and a kart that bounced along the barrier into it left the plateau (the destructive collision probe of 2026-10-14
    drove one off the Furnace Cut's mouth). The seals are barrier landmarks with a collision box, exactly where the removed barrier lies outside the corridor, the deck or the lane (`track_mouths`)."""
    from track_mouths import mouth_walls, mouth_connectors
    P.pit = True                              # the seals at the pit lane's mouth and tail stand right beside its reserved footprint on purpose
    try:
        nodes = ctx.nodes
        seals = mouth_walls(P.track, True, ('corridor', 'bridge'))
        # the seam between a seal and the barrier beside it is closed too: on the outside of a bend the two do not meet (2.4-3 m), and a kart that slid along the barrier drove through it
        for base, pieces in (('mouth_wall', seals), ('mouth_link', mouth_connectors(P.track, seals))):
            for x, _y, z, _w, _h, length, yaw, _pitch in pieces:
                node = min(range(len(nodes)), key=lambda i: (nodes[i]['x'] - x) ** 2 + (nodes[i]['z'] - z) ** 2)
                P.put(base, 'tf-barrier-a', x, z, yaw, nodes[node].get('y', 0.0), scale=[1.0, 1.0, round(length / 4.5, 3)], spans=True,
                      boxes=[dict(id='body', position=dict(x=0.0, y=.65, z=0.0), size=[.5, 1.5, round(length + .3, 3)])])
    finally:
        P.pit = False


def tunnel(P, ctx):
    """The Maintenance Tunnel: a roofed gallery of three segments behind one entrance portal (the hazard frame with the crew-only sign). There is deliberately no hill over it and no portal at
    the exit: the chase camera trails about 8 m behind the kart and 5 m above the road, so a solid slab or a hill around the ends of the tunnel swallowed the camera (found with real-GPU captures)."""
    y = P.node_y(ctx.marks['tunnel_entry'])

    def f(s, v=0.0):
        return cuts.frame(ctx, 'tunnel_entry', 'tunnel_exit', s, v)
    x, z, h = f(41.0)
    P.occupied.append((x, z, 18.0))                          # the gallery keeps its surroundings free of fillers
    for s in (31.0, 41.0, 51.0):
        x, z, h = f(s)
        P.put('tunnel_segment', 'tf-tunnel-segment', x, z, h, y, spans=True)
    x, z, h = f(28.9)
    P.put('tunnel_portal', 'tf-tunnel-portal', x, z, h + math.pi, y, [.66, 1.0, 1.0], spans=True)
