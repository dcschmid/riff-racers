"""FROSTFIRE RUN hazards: staged danger spots, every cycle a whole number of beats of the 140 BPM Folk Metal grid (one beat is 0.4286 s). The lap stays a race, not an obstacle course:
the frost, the fire and the place where they meet each get one characteristic mechanism, announced before it moves and always with a wide free lane.

  ICEFALL SIGNALS (`grate`, cue `icefall`, FROZEN FANG, the left bend after the frozen lake, hazard H3, Sprint 6 F05-T11): three jaws of ice hang from the rock over the inside of the bend. A red crack runs through the shelf, a
    quarter further on every beat, a red ring grows on the marked zone below and the beacon blinks (4 beats, 1.7 s); then the ice falls, lies there for a second and crumbles. It is brittle: the first kart that drives into it smashes
    it, loses a good part of its speed once and drives on, and the zone is free for everybody behind it. The first jaw stands over the shoulder only (`verge`): the same signals with the whole road free, 21 m before the first one that
    reaches into the road, and its ice falls 4 beats earlier, so everybody whom the next one could catch has seen it happen.
  THERMAL VENT SEQUENCE (`grate`, cue `thermal`, INFERNO RIFT, the run-up to the Frostfire Leap, Sprint 6 F05-T09, the signature hazard of the track): four rows of two hatched basalt fields, one on each half of the road.
    The heat runs down one half of the road as a wave, field after field, about as fast as a kart, and half a cycle later down the other half: the slots of a field pulse dull red for 1.3 s, then they stand
    orange-hot for 1.6 s and a flame shoots from the stack behind the barrier. No hit, no kick, nothing solid: a hot field takes grip, traction and top speed. Whoever takes the cold half at the first row stays cold
    through all four, and the middle of the road (2.8 m between the fields) is never hot. The fire pads of the run-up lie left and right in turn, so the wave decides which of them a driver can have.
  STEAM VENTS (`burst`, cue `steam`, FROSTFIRE COLLAPSE, the climb to the glacier shelf, two vents on the outside of the bend): where lava meets ice. The grate shows orange and cyan slots and a
    beacon blinks (1.3 s), then a column of steam stands on the road edge. Not solid: a hit costs 15 % of the speed and kicks the kart toward the middle of the road.
  HEAT FIELDS (`grate`, cue `heat`, on the LAVA VENT BYPASS, two fields half a cycle apart, Sprint 6 F05-T06): the kettle breathes through the floor of the service way. The slots of a field glow up for 1.1 s, then it is hot
    for 1.9 s: half the grip, half the traction, hardly any steering, and the top speed falls to 55 %. Each covers one half of the lane, never the other. They stand on the route (`route`, own frame), so the road never meets them.
  ICE BRIDGE WINDS (`grate`, cue `icewind`, on the climb of the HIGH ROAD, hazard H2, Sprint 6 F05-T10): the gale from the frozen lake falls over the open ice bridge. It hits the left half of the deck, 12 m of it; the right half lies
    in the lee of a row of ice blades and is always calm. The arrows on the portal and the lamps of the left kerb light up, the streamers lift and snow creeps over the deck (1.7 s), then the gust blows for 2 s: it carries a kart toward the
    open edge, and the blown ice takes some grip and traction. No hit and nothing solid: whoever steers against it stays up, whoever drives on the right of the middle line never feels it.
  CINDER DRIFTS (`grate`, cue `cinder`, the end of the INFERNO RIFT, the basalt bend after the leap, hazard H4, Sprint 6 F05-T12): the lava scree behind the outer barrier sheds its hot ash. Two fields, both on one beat. The ash creeps
    over the shoulder and the beacon blinks (4 beats, 1.7 s), then the wind lays it over the outer 5 m of the road, bright dunes behind a burning front, for 1.7 s, and it thins out again. It takes side hold and nothing else: a kart that
    corners in it runs wide, a kart that drifts in it charges twice as fast. The middle and the inside, 12.75 m of road, are never touched.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the shelf, the cluster and its warning
patch, the fields, the stacks, the jets and the blinking beacons. The visuals sample the same race clock as the gameplay (environment/life.lua). The painted footprints come from
tools/blender/circuit_masonry.hazard_marks (palette.masonry = 'steel'). Colour language of the lap: red-orange = danger, yellow and black = a warning or a shortcut, ice blue = the safe ramp.
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at

BEAT = 60.0 / 140
SIZE.update({'ff-ice-ledge': (10.5, 16.0), 'ff-ice-field': (8.0, 6.4), 'ff-ice-field-verge': (3.2, 6.4), 'ff-thermal-field': (11.35, 9.0), 'ff-steam-grate': (6.0, 7.5), 'ff-vent-stack': (3.0, 2.9), 'ff-cinder-bed': (9.0, 16.0), 'ff-cinder-scree': (9.4, 6.9)})

ICE = dict(kind='grate', cue='icefall', brittle=True, period=round(14 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.5, extended=1.0, retract=.6, creep=.4, length=5.0, solid=.9, penalty=.35)          # .35: a hit costs 0.4 s, more than the 0.33 s the inside line gains on the free road (measured in the engine)
ICE_ZONES = (('ice_fall_v', 13.0, 0, 3.2), ('ice_fall_1', 34.0, 4, 8.0), ('ice_fall_2', 64.0, 13, 8.0))          # id, metres after the lake, beats into the cycle, metres from the barrier. The two that reach into the road are 27 m and
                             # 9 beats apart (and 5 to the next cycle): a kart needs 2 to 3 beats for that, 4 to 6 after a hit, so whoever is hit by the first one never drives into the second
                             # (every arrival is checked in tests/frostfire_icefall.lua), and their creaks do not swallow each other (rule R11 of tools/audio_pipeline/world_mix.py)
THERMAL = dict(kind='grate', cue='thermal', period=round(16 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=1.35, retract=.35, creep=.9, grip=.6, traction=.5, lat=7.0, speed=.6)
THERMAL_EDGE = 1.4           # a field begins this far from the middle of the road and ends at the barrier: 2.8 m of cold road lie between the two halves of a row, all the time
THERMAL_FIELD = (11.35, 9.0)     # the module ff-thermal-field, across and along the road: 2 m of cold road lie between two rows, and no field covers a fire pad
THERMAL_BEATS = (0, 1, 2, 4)     # beats from the first row to each row of one half: 11 m a beat, 26 m in two, the pace of a kart (26 to 30 m/s)
THERMAL_HALF = 8             # beats between the two halves of the road: half a cycle
STEAM = dict(kind='burst', cue='steam', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.3, extended=.9, retract=.5, creep=.9, length=6.0, penalty=.85, push=3.0)
HEAT = dict(kind='grate', cue='heat', period=round(10 * BEAT, 3), telegraph=round(2.5 * BEAT, 3), strike=.25, extended=1.7, retract=.25, creep=.9, length=9.0, grip=.5, traction=.25, lat=3.5, speed=.5)
# The gust on the High Road (F05-T10). `side` -1: the wind comes from the driver's right and carries to the left; `carry` m/s sideways at full strength; `open` rad: how far the streamers lift. It takes no steering, no top speed and
# caps no side force: those three are what a driver needs to come back. 14 beats, a cycle no other hazard of the lap has.
WIND = dict(kind='grate', cue='icewind', period=round(14 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.4, extended=1.2, retract=.4, creep=.9, open=1.35, length=12.0, carry=5.0, grip=.7, traction=.8)          # it speaks for itself (ambience.lua, cue set `gust`)
WIND_AT = 60.4               # chord metres of the middle of the field: on the straight climb, which the driver sees whole from the fork, and 11 m before the crest where the deck turns
WIND_FROM, WIND_TO = .4, 4.0         # metres to the left of the middle: from beside the line to the edge of the deck. A kart whose middle is on the right of the line is never in it (its footprint adds .43 m)
# The Cinder Drifts (F05-T12). `creep`: during the warning the drift pushes 2.6 m out of the barrier, that is over the shoulder and never onto the road; `solid` .9: the ground changes when the ash has arrived, not before. They take the
# side grip and nothing else: no drag, no lost traction, and a drift charges twice as fast on loose cinders. 12 beats, a cycle no other hazard of the lap has.
CINDER = dict(kind='grate', cue='cinder', period=round(12 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.35, extended=1.5, retract=.5, creep=2.6, solid=.9, length=16.0, grip=.5, traction=1.0, lat=5.0, charge=2.0)
CINDER_AT = (62.0, 122.0)    # metres after the merge of the Frostfire Leap: the way into the bend and the way out of it. Both lie down on the same beat: a kart needs about half a cycle from one to the other, so it meets one of them at most
CINDER_REACH = 9.0           # metres from the barrier: 5.25 m of the 18 m of road, and the shoulder. At 10.5 m the race AI, which swings out here, braked for the ash two or three times a lap in the snow; at 9 m it just goes round it
SCREE = (2.6, 1.0)           # the scree stands this far behind the face of the barrier and this far down the road from the middle of the field (a rune post and a torch stand on its other side)
PLATE = .03                 # the underside of ff-cinder-bed over its origin
HEAT_WIDTH = 4.0             # of the 8 m of the lane: exactly one half, the other half is never hot
REACH = dict(steam=7.5)

# hardware measured from the modules (assets/blender/metal/README.md, "Frostfire gameplay kit")
LEDGE_HEIGHT = 7.4           # the mass of ice hangs this far above the road, its head in the shelf (ff-ice-ledge, 9.6 to 11.4 m)
SHELF_EDGE = 9.4             # the snow it sheds while it warns starts under the edge of the shelf, clear of the camera of a kart that passes below (3 to 4 m)
LEDGE_BEHIND = 2.4           # the ledge's origin stands this far behind the barrier face (its shelf reaches 10.5 m from there toward the road)
ZONE_UP = .03                # the marked zone lies this much higher than its model: the paint of the frozen lake runs on through the bend and lies up to 4.6 cm over the road (measured in the track piece c04)
RING_UP = .095               # the red warning ring above the road, 2 cm over the paint of the zone
FLAME_SCALE = .65            # flame-riot is 7.4 m tall: the column is 4.8 m
STACK_TOP = 6.4              # the mouth of ff-vent-stack: the flame stands on it, behind the barrier and over the heads of the field
GLOW_UP = .075               # the glowing slots above the road (the basalt slabs of the field end at 0.052)
STEAM_RISE = 3.0             # steam column: the model is 1 m tall, `travel` x scale gives its height at full extension
STEAM_SCALE = 2.0
STEAM_LDR = 2.0              # brightness of the column on the quality tiers without a float scene target (PERFORMANCE, LOW), where the emissive gain does not lift its dark paint (F05-T14)
STACK_SHIFT = {'lava_vent_4': 16.0, 'lava_vent_6': 11.0}          # metres down the road: the name board of the leap stands beside the third row on the right, these two stacks stand behind it instead of in front of it


def inside_of(ctx, node):
    """Lateral sign of the inside of the bend at this node (the rock wall of the cliff, the apex): the opposite of Placer.outside."""
    return 1 if turn_at(ctx.nodes, node) > .01 else -1


def outside_of(ctx, node):
    return -inside_of(ctx, node)


def wall(ctx, node):
    """Metres from the middle of the road to the inner face of its barrier (where the hazards' reach is measured from)."""
    n = ctx.nodes[node - 1]
    return n.get('width', ctx.meta['width']) / 2 + n.get('shoulder', ctx.meta['shoulder']) - .25


def sites(ctx):
    """Nodes of the hazards, found by marks and metres so retuning the lap moves them."""
    m = ctx.marks
    return dict(ice=[ctx.node_after(m['lake_end'], zone[1]) for zone in ICE_ZONES],
                rows=[ctx.node_after(m['maw_exit'], d) for d in (33.0, 44.0, 55.0, 88.0)],          # between the fire pads and clear of the gates before and behind (nodes 129 and 141)
                cinder=[ctx.node_after(m['leap_exit'], d) for d in CINDER_AT],
                steam_a=ctx.node_before(m['shelf_start'], 66.0), steam_b=ctx.node_before(m['shelf_start'], 22.0))


def heat(ctx):
    """The heat fields of the Lava Vent Bypass: grates with their own frame on the route. `node` is the road node nearest to them (sound, reports)."""
    from tracks import frostfire_run_cuts as cuts
    lane, half, out = cuts.vent_lane(ctx), cuts.VENTS['width'] / 2, []
    y = ctx.y(ctx.marks['vent_entry'])
    for k, (s, side, lag) in enumerate(cuts.VENT_HEAT):
        x, z, yaw = cuts.on_lane(lane, s)
        beside = side * (half - HEAT_WIDTH / 2)
        x, z = x + math.cos(yaw) * beside, z - math.sin(yaw) * beside
        node = 1 + min(range(ctx.marks['vent_entry'] - 1, ctx.marks['vent_exit']), key=lambda i: math.hypot(ctx.nodes[i]['x'] - x, ctx.nodes[i]['z'] - z))
        out.append(dict(id=f'vent_heat_{k + 1}', node=node, side=side, offset=round(lag * HEAT['period'], 3), reach=HEAT_WIDTH, width=HEAT_WIDTH, route=cuts.VENTS['id'],
                        x=round(x, 3), y=round(y, 3), z=round(z, 3), yaw=round(yaw, 5), **HEAT))
    return out


def thermal(ctx, rows):
    """The eight fields of the Thermal Vent Sequence, row by row, the driver's left half first (odd numbers left, even numbers right). A field reaches from THERMAL_EDGE to the barrier; where the road widens toward the leap the
    whole field grows with it, so one model fits every row. Only the first row speaks (`silent`): one warning and one strike per wave, not eight voices on top of each other."""
    out = []
    for k, node in enumerate(rows):
        reach = wall(ctx, node) - THERMAL_EDGE
        for side in (1, -1):
            beats = THERMAL_BEATS[k] + (0 if side > 0 else THERMAL_HALF)
            out.append(dict(id=f'lava_vent_{len(out) + 1}', node=node, side=side, offset=round(beats * BEAT, 3), reach=round(reach, 3), length=round(THERMAL_FIELD[1] * reach / THERMAL_FIELD[0], 3), **THERMAL,
                            **(dict(silent=True) if k else {})))
    return out


def wind(ctx):
    """The gust of the Ice Bridge Winds: a grate with its own frame on the deck of the High Road, on the lee half only. `node` is the road node nearest to it (sound, reports)."""
    from tracks import frostfire_run_cuts as cuts
    x, z, y, yaw, _ = cuts.high_station(ctx, WIND_AT)
    middle, width = (WIND_FROM + WIND_TO) / 2, round(WIND_TO - WIND_FROM, 3)
    x, z = x + math.cos(yaw) * middle, z - math.sin(yaw) * middle
    node = 1 + min(range(ctx.marks['split_entry'] - 1, ctx.marks['split_exit']), key=lambda i: math.hypot(ctx.nodes[i]['x'] - x, ctx.nodes[i]['z'] - z))
    return dict(id='bridge_wind', node=node, side=-1, offset=0.0, reach=width, width=width, route=cuts.HIGH['id'], x=round(x, 3), y=round(y, 3), z=round(z, 3), yaw=round(yaw, 5), **WIND)


def hazards(ctx):
    s = sites(ctx)
    ice = [dict(id=ident, node=node, side=inside_of(ctx, node), offset=round(beats * BEAT, 3), reach=reach, **ICE, **(dict(verge=True, silent=True) if ident == 'ice_fall_v' else {}))
           for (ident, _, beats, reach), node in zip(ICE_ZONES, s['ice'])]
    cinder = [dict(id=f'cinder_drift_{k + 1}', node=node, side=outside_of(ctx, node), offset=0.0, reach=CINDER_REACH, **CINDER, **(dict(silent=True) if k else {})) for k, node in enumerate(s['cinder'])]          # one gust, one voice
    return [*ice,
            *thermal(ctx, s['rows']),
            *cinder,
            dict(id='steam_vent_1', node=s['steam_a'], side=outside_of(ctx, s['steam_a']), offset=0.0, reach=REACH['steam'], **STEAM),
            dict(id='steam_vent_2', node=s['steam_b'], side=outside_of(ctx, s['steam_b']), offset=round(5 * BEAT, 3), reach=REACH['steam'], **STEAM)] + heat(ctx) + [wind(ctx)]


def beacon(ctx, h, y, out, there=None):
    """A blinking beacon post on the barrier line 8 m ahead of the footprint: it lights while the hazard telegraphs and while it is live. One per hazard, the cheapest of the telegraphs (the race
    collection has a budget of 256 model components, tools/asset_import/presentation_assets.py)."""
    node, side = there or h['node'], h['side']          # `there`: the node the post stands at, for a long field in a bend, where the line of the barrier has left the tangent
    w = wall(ctx, node) + .1
    x, z, heading = at(ctx.nodes, node, 0 if there else -(h['length'] / 2 + 8.0), side * w)
    out.append(entry(f"{h['id']}_beacon", 'ff-beacon-lamp', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


def dress_field(P, ctx, h, heading, middle, w, y, life):
    """One field of the Thermal Vent Sequence: the basalt plate (static, on the grade of the road), its glowing slots, the stack behind the barrier with its flame, and a beacon at the first row."""
    node, side, ident = h['node'], h['side'], h['id']
    a, b = ctx.nodes[node - 1], ctx.nodes[node % len(ctx.nodes)]
    grade = math.atan2(b['y'] - a['y'], math.hypot(b['x'] - a['x'], b['z'] - a['z']))
    yaw, pitch = heading if side > 0 else heading + math.pi, round(-grade * side, 5)          # the model's +x points to the barrier, so the plate of the right half is turned round and its +z end is the near one
    scale = round(h['reach'] / THERMAL_FIELD[0], 4)
    plate = P.at_node(f'{ident}_field', 'ff-thermal-field', node, side * middle, face=yaw - heading, scale=[scale, 1.0, scale], spans=True)
    if not plate:
        raise RuntimeError(f'{ident}: the field has no room')
    x, z = plate['position']['x'], plate['position']['z']
    lit = dict(type='timed', hazard=ident, fixed=True, lamp=True, glow=True)
    glow = entry(ident + '_glow', 'ff-thermal-field-glow', x, round(y + GLOW_UP, 3), z, yaw, scale=scale, unlit=True, environment_animation=lit)
    if abs(pitch) > 1e-3:
        plate['pitch'] = glow['pitch'] = pitch
    life.append(glow)
    shift = STACK_SHIFT.get(ident, 0.0)
    stack = P.at_node(f'{ident}_stack', 'ff-vent-stack', node, side * (w + 2.4), along=shift, face='road', spans=True)
    if not stack:
        raise RuntimeError(f'{ident}: the stack has no room')
    life.append(entry(ident + '_flame', 'ff-flame-jet', stack['position']['x'], round(stack['position']['y'] + STACK_TOP, 3), stack['position']['z'], 0.0, scale=FLAME_SCALE, unlit=True,
                      environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, hide=True, min=.001, travel=1.0)))
    if not h.get('silent'):
        beacon(ctx, h, y, life)


def dress_icefall(P, ctx, h, heading, middle, w, y, life):
    """One jaw of the Icefall Signals: the marked zone on the road and the jaw over it (static), and four moving parts on the clock of the hazard: the crack in the shelf, the red ring, the mass of ice, the beacon."""
    node, side, ident, small = h['node'], h['side'], h['id'], '-verge' if h.get('verge') else ''
    if side != 1:
        raise RuntimeError(f'{ident}: the crack is modelled for a jaw on the left of the road')          # ff-ice-crack lies on the side of the shelf the driver comes from
    a, b = ctx.nodes[node - 1], ctx.nodes[node % len(ctx.nodes)]
    pitch = round(-math.atan2(b['y'] - a['y'], math.hypot(b['x'] - a['x'], b['z'] - a['z'])), 5)          # the zone lies on the grade of the road; the models have +x toward the barrier, +z down the road
    field = P.at_node(f'{ident}_field', 'ff-ice-field' + small, node, side * middle, face='forward', y=ZONE_UP, spans=True)
    ledge = P.at_node('ice_ledge', 'ff-ice-ledge', node, side * (w + LEDGE_BEHIND), face='road', spans=True)
    if not field or not ledge:
        raise RuntimeError(f'{ident}: no room')
    x, z, seat = field['position']['x'], field['position']['z'], ledge['position']
    ring = entry(ident + '_shadow', 'ff-ice-shadow' + small, x, round(y + RING_UP, 3), z, heading, environment_animation=dict(type='timed', hazard=ident, shadow=True))
    if abs(pitch) > 1e-3:
        field['pitch'] = ring['pitch'] = pitch
    life += [ring, entry(ident + '_ice', 'ff-ice-fall' + small, x, y, z, heading, environment_animation=dict(type='timed', hazard=ident, fall=True, travel=LEDGE_HEIGHT, dust=SHELF_EDGE)),
             entry(ident + '_crack', 'ff-ice-crack', seat['x'], round(seat['y'], 3), seat['z'], face_yaw(heading, side, 'road'), unlit=True,
                   environment_animation=dict(type='timed', hazard=ident, grow=True, fill=4, hide=True, min=.001, travel=1.0))]
    beacon(ctx, h, y, life)


def seat(P, ctx, h):
    """How a flat part lies on the asphalt of a field in a bend on a climb: (grade, lift). The outside of a bend is longer than its middle, so the climb is flatter there, and the slabs of the road meet in small steps: the grade is
    the one of the lap on the middle line of the field, the lift the least that keeps a plate 1 cm clear of every slab."""
    from track_geometry import box_top, road_slabs
    node, n = h['node'], len(ctx.nodes)
    beside = h['side'] * (wall(ctx, node) - h['reach'] / 2)
    a, b, c = (ctx.nodes[(node + k) % n] for k in (-2, -1, 0))
    before, after = (at(ctx.nodes, (node + k - 1) % n + 1, 0, beside)[:2] for k in (-1, 1))
    grade = (c['y'] - a['y']) / math.dist(before, after)
    slabs = [(x, y, z, w + 2 * P.track['shoulder'], tall, long, yaw, pitch) for (x, y, z, w, tall, long, yaw, pitch), _ in road_slabs(P.track) if math.dist((x, z), (b['x'], b['z'])) < 40]
    lift = 0.0
    for i in range(33):
        for j in range(19):
            along = (i / 32 - .5) * h['length']
            x, z, _ = at(ctx.nodes, node, along, h['side'] * (wall(ctx, node) - h['reach'] * j / 18))
            tops = [y for y in (box_top(s, x, z) for s in slabs) if y is not None]
            if tops:
                lift = max(lift, max(tops) - P.node_y(node) - along * grade)
    return math.atan(grade), round(lift + .01 - PLATE, 3)


def cinders(P, ctx):
    """The Cinder Drifts, dressed after everything else so that nothing that stands there already moves. Static: the ash bed on the road with its limit line and the picture of a sliding kart, and the scree of hot ash between basalt
    columns behind the barrier, where the ash comes from. On the clock of the hazard: the drift that creeps over the shoulder and sweeps out, the gust of embers, the beacon."""
    for h in (h for h in P.track['timed_hazards'] if h.get('cue') == 'cinder'):
        node, side, ident = h['node'], h['side'], h['id']
        w, heading = wall(ctx, node), at(ctx.nodes, node, 0, 0)[2]
        grade, lift = seat(P, ctx, h)
        y = round(P.node_y(node) + lift, 3)

        def tilt(yaw):                                           # how a part that faces `yaw` lies on the climb
            return {k: round(v, 5) for k, v in (('pitch', -grade * math.cos(heading - yaw)), ('roll', grade * math.sin(heading - yaw))) if abs(v) > 1e-3}

        def moving(name, asset, lateral, yaw, **animation):
            x, z, _ = at(ctx.nodes, node, 0, side * lateral)
            P.hardware.append(entry(f'{ident}_{name}', asset, x, y, z, yaw, **tilt(yaw), environment_animation=dict(type='timed', hazard=ident, **animation)))
        inward = heading if side < 0 else heading + math.pi          # +x of the gust points into the road, +x of the bed to the barrier
        bed = P.at_node(f'{ident}_bed', 'ff-cinder-bed', node, side * (w - h['reach'] / 2), face=inward + math.pi - heading, y=lift, spans=True)
        scree = P.at_node(f'{ident}_scree', 'ff-cinder-scree', node, side * (w + SCREE[0]), along=SCREE[1], face='road', spans=True)
        if not bed or not scree:
            raise RuntimeError(f'{ident}: no room')
        bed.update(tilt(inward + math.pi))
        moving('drift', 'ff-cinder-drift', w, face_yaw(heading, side, 'road'), grow=True, hide=True, settle=True, min=.001, travel=1.0)
        moving('gust', 'ff-cinder-gust', w - h['reach'] / 2, inward, steam=True)
        beacon(ctx, h, round(P.node_y(there := ctx.node_before(node, h['length'] / 2 + 8.0)), 3), P.hardware, there)


def close_barrier(P, idents):
    """The shared barrier builder leaves out the barrier modules within 3.4 m of a `burst` (tools/blender/metal_props.piston_mouths, made for pistons whose housing stands in the wall). The stacks of the steam vents stand behind the
    barrier, so the wall a kart hits there was invisible: the missing modules come back as landmarks, the same place, size and kit pattern. Only the picture, the collision never had a gap."""
    from track_geometry import geometry
    mouths = [at(P.nodes, h['node'], 0, h['side'] * P.edge(h['node']))[:2] for h in P.track['timed_hazards'] if h['id'] in idents]
    n = 0
    for x, y, z, w, tall, length, turn, pitch in geometry(P.track)[1]:
        count = max(1, math.ceil(length / 6.75))
        part = length / count
        for j in range(count):
            n += 1
            along = (j + .5) * part - length / 2
            flat = along * math.cos(pitch) if pitch else along
            px, pz = x + math.sin(turn) * flat, z + math.cos(turn) * flat
            if any(math.hypot(px - mx, pz - mz) < 3.4 for mx, mz in mouths):
                item = P.put('vent_barrier', 'ff-barrier-b' if n % 8 < 2 else 'ff-barrier-a', px, pz, turn, y - tall / 2 - (along * math.sin(pitch) if pitch else 0), scale=[round(w / .5, 4), round(tall / 1.5, 4), round(part / 4.5, 4)], spans=True)
                if not item:
                    raise RuntimeError('the barrier at a steam vent has no room')
                if pitch:
                    item['pitch'] = round(pitch, 5)


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every hazard: static landmarks through the Placer, animated parts as life entries (returned)."""
    life = []
    for h in track_hazards:
        if h.get('route'):
            continue
        node, side, ident = h['node'], h['side'], h['id']
        x0, z0, heading = at(ctx.nodes, node, 0, 0)
        y = round(P.node_y(node), 3) if P.elev else 0
        w = wall(ctx, node)
        middle = w - h['reach'] / 2
        x, z, _ = at(ctx.nodes, node, 0, side * middle)
        if ident.startswith('ice'):
            dress_icefall(P, ctx, h, heading, middle, w, y, life)
        elif ident.startswith('lava'):
            dress_field(P, ctx, h, heading, middle, w, y, life)
        elif ident.startswith('cinder'):
            continue                                             # `cinders`, at the very end of the dressing
        else:                                                    # steam
            if not P.at_node(f'{ident}_grate', 'ff-steam-grate', node, side * middle, face='road', spans=True):
                raise RuntimeError(f'{ident}: the grate has no room')
            P.at_node(f'{ident}_stack', 'ff-vent-stack', node, side * (w + 2.4), face='road', spans=True)
            life.append(entry(ident + '_jet', 'ff-steam-jet', x, round(y + .1, 3), z, heading, scale=STEAM_SCALE,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=STEAM_RISE, ldr=STEAM_LDR)))
            beacon(ctx, h, y, life)
    return life
