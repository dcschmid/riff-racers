"""THUNDERFORGE hazards: six staged danger spots on the road and one on a shortcut, every cycle a whole number of beats of the 120 BPM Industrial Metal (one beat is 0.5 s). The lap stays a race, not an obstacle course.

  THUNDER COILS (`burst`, cue `arc`, hazard H1, Sprint 6 T04-T09; the first one was the "lightning arc"): three coils, each beside a line the race does not need. Two on the Lightning Climb, one on the
    outside of each bend of the S and half a cycle apart, so the straight cut through the S is always free; one on the outside of the last left-hander of Thunder Run. The core of the coil fills
    in four steps, one window per beat (2 s), the beacon is lit and small arcs crackle over the field; then the arc strikes the whole painted field for under a second. A hit costs a quarter of the speed.
    Six seconds a cycle, not five: with five the strike of one coil of the pair lay 0.5 s before the warning of the other, and the zap (0.56 s) of the second was refused (audio rule R11).
    The offsets let the field of the first lap, the densest traffic of a race, pass the climb between two strikes (seconds 17 to 19).
  ROCKFALL (`press`, Cliff Run, the sweeper, two rocks on the inside under the rock wall): a loose cluster of rocks sits on an outcrop of the wall, shakes and sheds dust while a shadow patch
    grows on the road (1.5 s), drops, lies there for a second and crumbles. Solid; it covers the 8 m next to the wall, the rest of the road stays open.
  STEAM VENTS (`grate`, cue `steam`, hazard H2, Sprint 6 T04-T10; before that a `burst` whose column stood in the road): two vents on the outside of the big left arc of The Forge. The lamps of a
    12 m field and the beacon light up and a first wisp leaves the nozzles (2 s), then steam shoots from the barrier across the field for a second and a half, rises, tears apart and is gone. Never a hit: the wet field
    is slick (grip and drive) and the jet blows a kart off the barrier toward the middle, so it is thrown off its line instead of into the wall; at the edge of the field the grip is back.
    The numbers are those of the shared surface interface (zones.M.grates, docs/grip-contract.md row 3b). Eleven of the road's metres stay dry on the inside; the Anvil Passage never meets the vents.
    Eight seconds a cycle, and the SECOND vent of the bend blows one second before the first: a kart that met the first one live finds the second at rest, and the hiss (0.8 s) of one is over
    before the other begins (audio rule R11). The offsets let the field of the first lap through between two blows.
  HAMMER SWEEPERS (`sweep`, hazard H3, Sprint 6 T04-T11, the S of the Forge Drop): two war hammers lie along the barrier, the first on the left where the S changes direction, the second on the inside of the
    long right-hander. Head and handle heat up from dull red to orange, a fan of light opens over the ground the hammer will take and the beacon is lit (2 s, nothing can hurt yet); then the hammer turns out over
    its own half of the road at walking pace (2.5 s) to a slant of 60 degrees, stands for two beats and swings back with the traffic (1.5 s). It never passes the middle line. Solid: a hit takes a third of the
    speed, once, and the slant of the handle leads the kart off toward the free half, like a boom. What a driver reads is the ANGLE of the handle. The hammers take turns on the two sides, so with both out the way
    is a wide slalom of 96 m. Twelve seconds a cycle: seven of them quiet.
  THE HAMMER (`press`, the straight before the left U-turn, one press on each side, half a cycle apart): the hammer head hangs high with its lamp blinking, comes down, stays down for
    under a second and is hauled up again. Solid; each covers the 8 m next to its wall, so the road always has more than 4 m free and the two together force a gentle S.

  STORM CROSSWIND (`grate`, cue `wind`, hazard H4, Sprint 6 T04-T06 and T04-T12, on the deck of the Stormwalk Connector, route `broken_bridge`): a crosswind from the open valley on the driver's right, over 8 m of the climb.
    Four beats of warning lamps and lifting windsocks, then a gust carries the kart toward the torn side of the bridge. It takes no grip, no steering and no speed and is never a hit: a driver who keeps
    to the windward side or steers against it gets over, one who lets it happen loses the deck. It stands on the route (`route`, own frame), so the main road never meets it.
    T04-T12 made it shorter and moved it away from the jump (33.5 to 41.5 m behind the fork, before: 34 to 48): a kart that steered back against the longer gust was still going sideways at the lip, 12 m later, flew
    slantwise and missed the landing on the WINDWARD side; 119 of 120 falls of the race AI in the engine were of that kind. Now 18.5 m lie between the end of the field and the lip. It also makes the signal a
    promise: dark at the fork = no gust on the way (from 18 m/s, the jump needs 16.5 at the lip; tests/thunderforge_stormwalk.lua).

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the frame, the hammer, the vent stack and
its grate, the coil and its bolt, the ledge and its rocks, the blinking beacons. The visuals sample the same race clock as the gameplay (environment/life.lua). Painted footprints are drawn by
tools/blender/circuit_masonry.hazard_marks (red-orange hatch on a dark field: red and orange always mean danger on this track, yellow a shortcut, blue the safe route).
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at
from tracks import machine_reign_cuts as cuts

BEAT = 60.0 / 120
SIZE.update({'tf-hammer-frame': (4.4, 10.8), 'tf-hammer-head': (5.1, 8.1), 'tf-vent-stack': (9.4, 3.4), 'tf-vent-grate': (12.0, 7.2), 'tf-steam-jet': (12.0, 9.7),
             'tf-hammer-sweeper': (1.8, 9.9), 'tf-sweeper-heat': (1.8, 9.9), 'tf-sweeper-warn': (8.3, 9.1),
             'tf-arc-coil': (4.0, 8.6), 'tf-arc-bolt': (7.0, 5.1), 'tf-rock-ledge': (9.4, 14.2), 'tf-rock-fall': (8.1, 5.1), 'tf-fall-shadow': (8.0, 5.2)})

STEAM = dict(kind='grate', cue='steam', period=round(16 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.3, extended=1.2, retract=.5, creep=.9, length=12.0, grip=.6, traction=.75, steer=1.0, carry=5.0)          # `carry` as for the wind: the jet comes over the barrier, so it blows a kart off the wall
ARC = dict(kind='burst', cue='arc', period=round(12 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.2, extended=.6, retract=.4, creep=.8, length=5.0, penalty=.75, push=0.0)
ROCK = dict(kind='press', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.5, extended=1.0, retract=.6, creep=.4, length=5.0, solid=.9, penalty=.7)
HAMMER = dict(kind='press', period=round(8 * BEAT, 3), telegraph=round(2 * BEAT, 3), strike=.35, extended=.8, retract=.6, creep=.5, length=5.0, solid=.85, penalty=.7)
# A Hammer Sweeper (tf-hammer-sweeper: the origin is the axis of the hub on the ground, the handle runs along +x, `arm` metres to the middle of the head): `radius` half the handle, `head` half the head, `hub` the
# pedestal, `top` the height a kart in the air clears. SWEEP_HUB_IN metres from the barrier face to the axis: hammer and hub stay on the 4 m shoulder and a kart fits between them and the wall. SWEEP_ALONG metres
# from the node back to the axis (the hammer lies `ahead` of it, down the road): the swept quarter lies centred on the node, where the footprint of the AI and of the painted field is centred. `park`: beside a bend the hammer lies along the curve of the wall.
SWEEPER = dict(kind='sweep', cue='hammer', ahead=True, period=round(24 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=round(5 * BEAT, 3), extended=round(2 * BEAT, 3), retract=round(3 * BEAT, 3),
               creep=.015, arm=8.3, radius=.3, head=.8, hub=.6, top=1.3, penalty=.7)
SWEEP_OUT = math.radians(60)
SWEEP_FAN = math.radians(66)   # the angle of the fan tf-sweeper-warn
SWEEP_HUB_IN = 2.75
SWEEP_ALONG = 4.25
# The wind of the Stormwalk Connector: where it blows (metres along the chord of the route: middle and length; the foot of the climb, as near to the fork as the main road allows, so that a driver is straight again at the ramp) and how.
# `side` -1: it comes from the driver's right; `carry` m/s sideways at full strength (tools/validation and tests/thunderforge_cuts.lua hold the limits); `open` rad: how far the windsocks lift.
WIND_AT = 37.5
WIND = dict(kind='grate', cue='wind', period=round(12 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.5, extended=1.2, retract=.5, creep=.9, open=1.35, length=8.0, carry=4.8)
REACH = dict(steam=7.5, arc=7.0, rock=8.0, hammer=8.0)

# hardware measured from the modules (assets/blender/metal/README.md, "Thunderforge hazard kit")
HEAD_REST = 6.0              # height of the hammer head's underside when it is up
HEAD_TRAVEL = 5.8            # how far it comes down: the underside stops 0.2 m above the road
HEAD_WIDE = 8.0              # width of the head across the road (the reach of the hazard)
LEDGE_HEIGHT = 9.4           # height of the seat of the rocks on the ledge: the cluster hangs this far above the road
COIL_TIP = 9.0               # height of the arc's origin under the coil boom (above the painted field)
ARC_LIFT = .05               # the arcs start above the painted field (its hatch is 4 cm over the road)
COIL_BACK = 2.7              # the axis of the coil stands this far behind the inner face of the barrier, its boom reaches 6.2 m out: over the middle of the field, clear of the barrier with its foot
COIL_CORE = (1.0, 6.0)       # the core inside the coil: foot height and length (tf-arc-charge is 1 m tall); its four windows fill one per beat of the telegraph
STACK_BACK = 2.2             # the origin of the vent stack stands this far behind the inner face of the barrier; its model carries the painted field, so field and hazard share one frame


def inside_of(ctx, node):
    """Lateral sign of the inside of the bend at this node (the rock wall of the cliff, the apex): the opposite of Placer.outside."""
    return 1 if turn_at(ctx.nodes, node) > .01 else -1 if turn_at(ctx.nodes, node) < -.01 else -1


def outside_of(ctx, node):
    return -inside_of(ctx, node)


def sites(ctx):
    """Nodes of the hazards, found by marks and metres so retuning the lap moves them."""
    m = ctx.marks
    climb_lo, _ = ctx.zone('climb')
    return dict(arc=ctx.node_after(climb_lo, 190.0), arc_b=ctx.node_after(climb_lo, 212.0), arc_run=m['thunder_straight'] + 1,
                rock_a=ctx.node_after(m['cliff_straight'], 55.0), rock_b=ctx.node_after(m['cliff_straight'], 85.0),
                steam_a=ctx.node_after(m['furnace_entry'], 50.0), steam_b=ctx.node_after(m['furnace_entry'], 94.0),
                # the S of the Forge Drop: the 16 m of straight, even grade where the left bend turns into the long right one, and the inside of that right bend on the level floor before The Hammer
                sweep_a=ctx.node_after(m['drop_start'], 143.0), sweep_b=ctx.node_after(m['drop_start'], 239.0),
                hammer_a=ctx.node_before(m['hammer_ramp'], 170.0))


def wall(ctx, node):
    """Metres from the middle of the road to the inner face of its barrier (where the hazards' reach is measured from)."""
    n = ctx.nodes[node - 1]
    return n.get('width', ctx.meta['width']) / 2 + n.get('shoulder', ctx.meta['shoulder']) - .25


def wind(ctx):
    """The wind field on the deck of the Stormwalk Connector: a hazard with its own frame on a route. `node` is the road node beside it (sound, reports), the reach is the width of the deck."""
    r = cuts.BRIDGE
    x, z, yaw = cuts.frame(ctx, 'bridge_entry', 'bridge_exit', WIND_AT)
    y = ctx.nodes[ctx.marks['bridge_entry'] - 1]['y'] + cuts.deck_y(ctx, WIND_AT)
    node = min(range(len(ctx.nodes)), key=lambda i: (ctx.nodes[i]['x'] - x) ** 2 + (ctx.nodes[i]['z'] - z) ** 2) + 1
    return dict(id='stormwalk_wind', node=node, side=-1, offset=0.0, reach=r['width'], width=r['width'], route=r['id'], x=round(x, 3), y=round(y, 3), z=round(z, 3), yaw=round(yaw, 5), **WIND)


def hazards(ctx):
    s = sites(ctx)
    return [dict(id='arc_climb', node=s['arc'], side=outside_of(ctx, s['arc']), offset=round(4 * BEAT, 3), reach=REACH['arc'], **ARC),
            dict(id='arc_climb_2', node=s['arc_b'], side=outside_of(ctx, s['arc_b']), offset=round(10 * BEAT, 3), reach=REACH['arc'], **ARC),
            dict(id='arc_run', node=s['arc_run'], side=outside_of(ctx, s['arc_run'] - 1), offset=0.0, reach=REACH['arc'], **ARC),
            dict(id='rockfall_1', node=s['rock_a'], side=inside_of(ctx, s['rock_a']), offset=0.0, reach=REACH['rock'], **ROCK),
            dict(id='rockfall_2', node=s['rock_b'], side=inside_of(ctx, s['rock_b']), offset=round(6 * BEAT, 3), reach=REACH['rock'], **ROCK),
            steam(ctx, 'steam_vent_1', s['steam_a'], round(2 * BEAT, 3)),
            steam(ctx, 'steam_vent_2', s['steam_b'], 0.0),
            sweeper(ctx, 'hammer_sweeper_1', s['sweep_a'], 1, round(0 * BEAT, 3)),
            sweeper(ctx, 'hammer_sweeper_2', s['sweep_b'], inside_of(ctx, s['sweep_b']), round(8 * BEAT, 3)),
            dict(id='hammer_1', node=s['hammer_a'], side=1, offset=0.0, reach=REACH['hammer'], **HAMMER),
            dict(id='hammer_2', node=s['hammer_a'] + 1, side=-1, offset=round(4 * BEAT, 3), reach=REACH['hammer'], **HAMMER),
            wind(ctx)]


def steam(ctx, ident, node, offset):
    """A Steam Vent on the outside of the bend at a node; the point and the heading of the node are the frame its side force is worked out in (gimmicks.blow, as for the wind)."""
    x, z, yaw = at(ctx.nodes, node, 0, 0)
    return dict(id=ident, node=node, side=outside_of(ctx, node), offset=offset, reach=REACH['steam'], x=round(x, 3), z=round(z, 3), yaw=round(yaw, 5), **STEAM)


def from_wall(ctx, node, along, lateral):
    """Metres from the barrier face to a point in the road frame of a node, along the bent middle line and not along the straight line of the node's segment."""
    x, z, _ = at(ctx.nodes, node, along, lateral)
    best, n = math.inf, len(ctx.nodes)
    for k in range(node - 4, node + 4):
        p, q = ctx.nodes[(k - 1) % n], ctx.nodes[k % n]
        dx, dz = q['x'] - p['x'], q['z'] - p['z']
        u = min(1.0, max(0.0, ((x - p['x']) * dx + (z - p['z']) * dz) / (dx * dx + dz * dz)))
        best = min(best, math.hypot(x - p['x'] - dx * u, z - p['z'] - dz * u))
    return wall(ctx, node) - best


def sweeper(ctx, ident, node, side, offset):
    """A Hammer Sweeper with its hub on the shoulder of `side`. Beside a bend the wall runs away from the straight line of the node's segment, in which the hazard thinks: the hub is moved (`lateral`) and the parked
    hammer turned (`park`) until axis and head are both SWEEP_HUB_IN from the real wall. `open` counts from the parked line; standing out, every hammer slants 60 degrees across the road."""
    arm = SWEEPER['arm']

    def solve(f, a, b):                                          # f falls or rises evenly over [a, b]: halving is exact enough
        up = f(b) > f(a)
        for _ in range(40):
            m = (a + b) / 2
            a, b = (a, m) if (f(m) > SWEEP_HUB_IN) == up else (m, b)
        return (a + b) / 2
    lateral = solve(lambda v: from_wall(ctx, node, -SWEEP_ALONG, side * v), wall(ctx, node) - 5, wall(ctx, node) - 1)
    park = solve(lambda a: from_wall(ctx, node, -SWEEP_ALONG + math.cos(a) * arm, side * (lateral - math.sin(a) * arm)), -.25, .25)
    lateral, park = round(lateral, 3), round(park, 4) + 0.0
    h = dict(id=ident, node=node, side=side, offset=offset, lateral=round(side * lateral, 3), along=-SWEEP_ALONG, hub_in=round(wall(ctx, node) - lateral, 3), open=round(SWEEP_OUT - park, 4), park=park, **SWEEPER)
    h['reach'] = round(h['hub_in'] + arm * math.sin(SWEEP_OUT) + h['head'], 2)
    h['length'] = round(2 * max(arm + h['head'] - SWEEP_ALONG, SWEEP_ALONG + h['hub']), 1)
    return h


def beacons(ctx, h, y, out, ahead=8.0):
    """A blinking beacon post on the barrier line `ahead` metres before the footprint (the warning lamp of the brief): it lights while the hazard telegraphs and while it is live. One per hazard: the race
    collection has a budget of 256 model components (tools/asset_import/presentation_assets.py), and this is the cheapest of the three telegraphs (beacon, grate or head, painted field)."""
    node, side = h['node'], h['side']
    w = wall(ctx, node) + .1
    x, z, heading = at(ctx.nodes, node, -(h['length'] / 2 + ahead), side * w)
    out.append(entry(f"{h['id']}_beacon", 'tf-beacon', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


def slope(P, node, half):
    """Angle (rad) that lays the +z end of a life entry on the road around a node: positive on a descent (the entry `pitch` of game/core/environment/life.lua)."""
    before, after = P.node_y(node - 1, math.hypot(P.nodes[node - 1]['x'] - P.nodes[node - 2]['x'], P.nodes[node - 1]['z'] - P.nodes[node - 2]['z']) - half), P.node_y(node, half)
    return round(math.atan2(before - after, 2 * half), 4)


def road_y(P, node, along):
    """Height of the road `along` metres before (-) or behind (+) a node, on the grade of the segments beside it."""
    if along >= 0:
        return P.node_y(node, along)
    p, q = P.nodes[node - 2], P.nodes[node - 1]
    return P.node_y(node - 1, math.hypot(q['x'] - p['x'], q['z'] - p['z']) + along)


def hammer_sweeper(P, ctx, h, out):
    """The hardware of a Hammer Sweeper: the iron (tf-hammer-sweeper) and its hot parts (tf-sweeper-heat, `lamp`: they follow the state of the hazard) turn together by the sweep angle; the fan of light
    (tf-sweeper-warn, `shadow`) opens over the ground the hammer will take. On the descent all three lie in the plane of the road (`roll` lifts the model's +x end, `pitch` lowers its +z end). The +x of the models
    points down the road while the hammer is parked and `sign` = -side turns it toward the middle; the fan covers SWEEP_FAN on the model's -z side: its far edge lies where the head ends when
    the hammer stands out, its near edge on the shoulder."""
    node, side, ident = h['node'], h['side'], h['id']
    hx, hz, heading = at(ctx.nodes, node, h['along'], h['lateral'])
    y = round(road_y(P, node, h['along']), 3)
    grade = (road_y(P, node, h['along'] + h['arm']) - y) / h['arm']

    def lay(ident_, asset, lift, yaw, **motion):
        roll, pitch = math.atan(grade * math.sin(heading - yaw)), -math.atan(grade * math.cos(heading - yaw))
        tilt = {k: round(v, 4) for k, v in (('roll', roll), ('pitch', pitch)) if abs(v) > 1e-3}
        out.append(entry(ident_, asset, hx, round(y + lift, 3), hz, yaw, environment_animation=dict(type='timed', hazard=ident, **motion), **tilt))
    base = heading - math.pi / 2 - side * h['park']
    lay(ident + '_iron', 'tf-hammer-sweeper', 0, base, swing=True, axis='y', sign=-side)
    lay(ident + '_heat', 'tf-sweeper-heat', 0, base, swing=True, axis='y', sign=-side, lamp=True)
    far = h['open'] + math.asin(h['head'] / h['arm'])
    lay(ident + '_warn', 'tf-sweeper-warn', .055, base - far if side == 1 else base + far - SWEEP_FAN, shadow=True, fixed=True)
    there = ctx.node_before(node, h['length'] / 2 + 6.0)          # the beacon at the near end of the field, on the line of the barrier as it bends
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .1))
    out.append(entry(ident + '_beacon', 'tf-beacon', bx, round(P.node_y(there), 3), bz, bheading, scale=1.5, environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def close_barrier(P, h):
    """The shared barrier builder leaves out every barrier module within 3.4 m of a hazard (tools/blender/metal_props.piston_mouths: made for pistons whose housing stands in the wall). The coils, the hammers
    of The Hammer and the rock ledges stand behind the barrier, so the wall a kart hits there was invisible for up to 13 m: the missing modules come back as landmarks, same place, size and look. Only the picture, the collision never had a gap."""
    from track_geometry import geometry
    n = len(P.nodes)
    p, q = P.nodes[h['node'] - 1], P.nodes[h['node'] % n]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    edge = P.edge(h['node'])
    mx, mz = p['x'] + math.cos(yaw) * h['side'] * edge, p['z'] - math.sin(yaw) * h['side'] * edge
    for x, y, z, w, tall, length, turn, pitch in geometry(P.track)[1]:
        count = max(1, math.ceil(length / 6.75))
        part = length / count
        for j in range(count):
            along = (j + .5) * part - length / 2
            flat = along * math.cos(pitch) if pitch else along
            px, pz = x + math.sin(turn) * flat, z + math.cos(turn) * flat
            if math.hypot(px - mx, pz - mz) < 3.4:
                item = P.put('coil_barrier', 'tf-barrier-a', px, pz, turn, y - tall / 2 - along * math.sin(pitch), scale=[round(w / .5, 4), round(tall / 1.5, 4), round(part / 4.5, 4)], spans=True)
                if pitch:
                    item['pitch'] = round(pitch, 5)


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every hazard: static landmarks through the Placer, animated parts as life entries (returned)."""
    life = []
    for h in track_hazards:
        if h.get('route'):
            continue                                         # the wind of the Stormwalk Connector: dressed with its bridge (machine_reign_dress_cuts.stormwalk)
        node, side, ident = h['node'], h['side'], h['id']
        x0, z0, heading = at(ctx.nodes, node, 0, 0)
        y = round(P.node_y(node), 3) if P.elev else 0
        w = wall(ctx, node)
        middle = w - h['reach'] / 2
        x, z, _ = at(ctx.nodes, node, 0, side * middle)
        yaw = face_yaw(heading, side, 'road')
        if h['kind'] == 'sweep':
            hammer_sweeper(P, ctx, h, life)
        elif ident.startswith('hammer'):
            # the frame stands on the barrier line with its arm over the footprint; the head hangs under the arm and comes down on the strike
            P.at_node('hammer_frame', 'tf-hammer-frame', node, side * (w + 2.8), face='road', spans=True)
            close_barrier(P, h)
            life.append(entry(ident + '_head', 'tf-hammer-head', x, round(y + HEAD_REST, 3), z, yaw, scale=round(h['reach'] / HEAD_WIDE, 3),
                              environment_animation=dict(type='timed', hazard=ident, axis='y', sign=-1, travel=HEAD_TRAVEL)))
            beacons(ctx, h, y, life)
        elif ident.startswith('steam'):
            P.at_node('vent_stack', 'tf-vent-stack', node, side * (w + STACK_BACK), face='road', spans=True)
            life.append(entry(ident + '_grate', 'tf-vent-grate', x, round(y + .03, 3), z, yaw, environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))
            sx, sz, _ = at(ctx.nodes, node, 0, side * (w + STACK_BACK))
            life.append(entry(ident + '_steam', 'tf-steam-jet', sx, y, sz, yaw, environment_animation=dict(type='timed', hazard=ident, steam=True)))          # in the frame of the stack: game/render/steam.vp knows its two nozzles
            beacons(ctx, h, y, life, ahead=.5)                    # at the near corner of the field: 8 m ahead the leg of a crane hides the lamp from 35 m out, and the corner board stands in front of the second one
        elif ident.startswith('arc'):
            P.at_node('arc_coil', 'tf-arc-coil', node, side * (w + COIL_BACK), face='road', spans=True)
            close_barrier(P, h)
            cx, cz, _ = at(ctx.nodes, node, 0, side * (w + COIL_BACK))
            life.append(entry(ident + '_charge', 'tf-arc-charge', cx, round(y + COIL_CORE[0], 3), cz, yaw,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, fill=round(h['telegraph'] / BEAT), hide=True, min=.001, travel=COIL_CORE[1])))
            life.append(entry(ident + '_bolt', 'tf-arc-bolt', x, round(y + ARC_LIFT, 3), z, heading, pitch=slope(P, node, h['length'] / 2),       # on the grade of the climb: its outline lies on the road, not in it
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, hide=True, min=.001, travel=COIL_TIP)))
            beacons(ctx, h, y, life)
        else:                                                # rockfall
            P.at_node('rock_ledge', 'tf-rock-ledge', node, side * (w + 2.4), face='road', spans=True)
            close_barrier(P, h)
            life.append(entry(ident + '_shadow', 'tf-fall-shadow', x, round(y + .04, 3), z, yaw, scale=round(h['reach'] / 8.0, 3), environment_animation=dict(type='timed', hazard=ident, shadow=True)))
            life.append(entry(ident + '_rock', 'tf-rock-fall', x, y, z, yaw, scale=round(h['reach'] / 8.0, 3),
                              environment_animation=dict(type='timed', hazard=ident, fall=True, travel=LEDGE_HEIGHT)))
            beacons(ctx, h, y, life)
    return life
