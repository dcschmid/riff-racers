"""FROSTFIRE RUN hazards: three staged danger spots, one per climate, every cycle a whole number of beats of the 140 BPM Folk Metal grid (one beat is 0.4286 s). The lap stays a race, not an obstacle course:
the frost, the fire and the place where they meet each get one characteristic mechanism, announced before it moves and always with a wide free lane.

  FALLING ICE (`press`, FROZEN FANG, the bend after the frozen lake, two ledges on the cliff side, half a cycle apart): an ice shelf hangs from the rock wall 9 m over the road edge. A blue beacon
    blinks, the shelf sheds snow and the ice on it shakes while a pale patch grows on the road (1.7 s), then the cluster drops, lies there for a second and crumbles. Solid; it covers the 8 m next to
    the wall, the rest of the road stays open.
  LAVA VENTS (`burst`, cue `flame`, INFERNO RIFT, the run-up to the Frostfire Leap, one vent on each side, half a cycle apart): a fissure plate with a hazard border in the road edge glows and
    spits embers while a beacon blinks (1.3 s), then a column of fire stands on it for about a second. Not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road.
  STEAM VENTS (`burst`, cue `steam`, FROSTFIRE COLLAPSE, the climb to the glacier shelf, two vents on the outside of the bend): where lava meets ice. The grate shows orange and cyan slots and a
    beacon blinks (1.3 s), then a column of steam stands on the road edge. Not solid: a hit costs 15 % of the speed and kicks the kart toward the middle of the road.
  HEAT FIELDS (`grate`, cue `heat`, on the LAVA VENT BYPASS, two fields half a cycle apart, Sprint 6 F05-T06): the kettle breathes through the floor of the service way. The slots of a field glow up for 1.1 s, then it is hot
    for 1.9 s: half the grip, half the traction, hardly any steering, and the top speed falls to 55 %. Each covers one half of the lane, never the other. They stand on the route (`route`, own frame), so the road never meets them.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the shelf, the cluster and its warning
patch, the fissure plates, the stacks, the jets and the blinking beacons. The visuals sample the same race clock as the gameplay (environment/life.lua). The painted footprints come from
tools/blender/circuit_masonry.hazard_marks (palette.masonry = 'steel'). Colour language of the lap: red-orange = danger, yellow and black = a warning or a shortcut, ice blue = the safe ramp.
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at

BEAT = 60.0 / 140
SIZE.update({'ff-ice-ledge': (10.6, 13.9), 'ff-ice-fall': (8.0, 4.4), 'ff-ice-shadow': (7.3, 4.8), 'ff-vent-grate': (6.0, 7.5), 'ff-steam-grate': (6.0, 7.5), 'ff-vent-stack': (3.0, 2.9)})

ICE = dict(kind='press', period=round(12 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.5, extended=1.0, retract=.6, creep=.4, length=5.0, solid=.9, penalty=.7)
FIRE = dict(kind='burst', cue='flame', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=.85, retract=.45, creep=.9, length=6.0, penalty=.85, push=3.0)
STEAM = dict(kind='burst', cue='steam', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.3, extended=.9, retract=.5, creep=.9, length=6.0, penalty=.85, push=3.0)
HEAT = dict(kind='grate', cue='heat', period=round(10 * BEAT, 3), telegraph=round(2.5 * BEAT, 3), strike=.25, extended=1.7, retract=.25, creep=.9, length=9.0, grip=.5, traction=.25, lat=3.5, speed=.5)
HEAT_WIDTH = 4.0             # of the 8 m of the lane: exactly one half, the other half is never hot
REACH = dict(ice=8.0, fire=7.0, steam=7.5)

# hardware measured from the modules (assets/blender/metal/README.md, "Frostfire gameplay kit")
LEDGE_HEIGHT = 9.0           # height of the seat of the ice on the shelf: the cluster hangs this far above the road
LEDGE_BEHIND = 2.4           # the ledge's origin stands this far behind the barrier face (its shelf reaches 8 m toward the road)
FLAME_SCALE = .65            # flame-riot is 7.4 m tall: the column is 4.8 m, with the bright core inside it
NOZZLE_TOP = .15             # height of the fissure plate's slots above the road
STEAM_RISE = 3.0             # steam column: the model is 1 m tall, `travel` x scale gives its height at full extension
STEAM_SCALE = 2.0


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
    return dict(ice_a=ctx.node_after(m['lake_end'], 34.0), ice_b=ctx.node_after(m['lake_end'], 64.0),
                fire_a=ctx.node_after(m['maw_exit'], 33.0), fire_b=ctx.node_after(m['maw_exit'], 53.0),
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


def hazards(ctx):
    s = sites(ctx)
    return [dict(id='ice_fall_1', node=s['ice_a'], side=inside_of(ctx, s['ice_a']), offset=0.0, reach=REACH['ice'], **ICE),
            dict(id='ice_fall_2', node=s['ice_b'], side=inside_of(ctx, s['ice_b']), offset=round(6 * BEAT, 3), reach=REACH['ice'], **ICE),
            dict(id='lava_vent_1', node=s['fire_a'], side=1, offset=0.0, reach=REACH['fire'], **FIRE),
            dict(id='lava_vent_2', node=s['fire_b'], side=-1, offset=round(6 * BEAT, 3), reach=REACH['fire'], **FIRE),
            dict(id='steam_vent_1', node=s['steam_a'], side=outside_of(ctx, s['steam_a']), offset=0.0, reach=REACH['steam'], **STEAM),
            dict(id='steam_vent_2', node=s['steam_b'], side=outside_of(ctx, s['steam_b']), offset=round(5 * BEAT, 3), reach=REACH['steam'], **STEAM)] + heat(ctx)


def beacon(ctx, h, y, out):
    """A blinking beacon post on the barrier line 8 m ahead of the footprint: it lights while the hazard telegraphs and while it is live. One per hazard, the cheapest of the telegraphs (the race
    collection has a budget of 256 model components, tools/asset_import/presentation_assets.py)."""
    node, side = h['node'], h['side']
    w = wall(ctx, node) + .1
    x, z, heading = at(ctx.nodes, node, -(h['length'] / 2 + 8.0), side * w)
    out.append(entry(f"{h['id']}_beacon", 'ff-beacon-lamp', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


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
        yaw = face_yaw(heading, side, 'road')
        if ident.startswith('ice'):
            if not P.at_node('ice_ledge', 'ff-ice-ledge', node, side * (w + LEDGE_BEHIND), face='road', spans=True):
                raise RuntimeError(f'{ident}: the ice ledge has no room')
            life.append(entry(ident + '_shadow', 'ff-ice-shadow', x, round(y + .04, 3), z, yaw, scale=round(h['reach'] / 8.0, 3), environment_animation=dict(type='timed', hazard=ident, shadow=True)))
            life.append(entry(ident + '_ice', 'ff-ice-fall', x, y, z, yaw, scale=round(h['reach'] / 8.0, 3),
                              environment_animation=dict(type='timed', hazard=ident, fall=True, travel=LEDGE_HEIGHT)))
            beacon(ctx, h, y, life)
        elif ident.startswith('lava'):
            if not P.at_node(f'{ident}_grate', 'ff-vent-grate', node, side * middle, face='road', spans=True):
                raise RuntimeError(f'{ident}: the fissure plate has no room')
            P.at_node(f'{ident}_stack', 'ff-vent-stack', node, side * (w + 2.4), face='road', spans=True)
            life.append(entry(ident + '_flame', 'ff-flame-jet', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=FLAME_SCALE, unlit=True,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
            life.append(entry(ident + '_core', 'ff-flame-jet-core', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=round(FLAME_SCALE * 1.05, 3), unlit=True,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
            beacon(ctx, h, y, life)
        else:                                                    # steam
            if not P.at_node(f'{ident}_grate', 'ff-steam-grate', node, side * middle, face='road', spans=True):
                raise RuntimeError(f'{ident}: the grate has no room')
            P.at_node(f'{ident}_stack', 'ff-vent-stack', node, side * (w + 2.4), face='road', spans=True)
            life.append(entry(ident + '_jet', 'ff-steam-jet', x, round(y + .1, 3), z, heading, scale=STEAM_SCALE,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=STEAM_RISE)))
            beacon(ctx, h, y, life)
    return life
