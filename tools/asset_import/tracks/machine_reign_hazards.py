"""THUNDERFORGE hazards: four staged danger spots on the road and one on a shortcut, every cycle a whole number of beats of the 120 BPM Industrial Metal (one beat is 0.5 s). The lap stays a race, not an obstacle course.

  LIGHTNING ARC (`burst`, cue `arc`, Lightning Climb, straight between the first two S-bends, outside of the road): a coil on a pylon over the gorge edge crackles (the lamp blinks, a
    small bolt flickers), then the arc strikes a steel plate on the outer edge of the road for under a second. A hit costs a quarter of the speed.
  ROCKFALL (`press`, Cliff Run, the sweeper, two rocks on the inside under the rock wall): a loose cluster of rocks sits on an outcrop of the wall, shakes and sheds dust while a shadow patch
    grows on the road (1.5 s), drops, lies there for a second and crumbles. Solid; it covers the 8 m next to the wall, the rest of the road stays open.
  STEAM VENTS (`burst`, cue `steam`, The Forge, the big left arc, two vents on the outside): a vent grate glows and hisses (a small puff, the lamps blink), then a column of steam stands
    on the road edge for a second. Not solid: a hit costs a seventh of the speed and kicks the kart toward the middle of the road. The Anvil Passage (route `furnace_cut`) never meets them.
  THE HAMMER (`press`, the straight before the left U-turn, one press on each side, half a cycle apart): the hammer head hangs high with its lamp blinking, comes down, stays down for
    under a second and is hauled up again. Solid; each covers the 8 m next to its wall, so the road always has more than 4 m free and the two together force a gentle S.

  STORMWALK WIND (`grate`, cue `wind`, Sprint 6 T04-T06, on the deck of the Stormwalk Connector, route `broken_bridge`): a crosswind from the open valley on the driver's right, over 14 m of the climb.
    Four beats of warning lamps and lifting windsocks, then a gust carries the kart toward the torn side of the bridge. It takes no grip, no steering and no speed and is never a hit: a driver who keeps
    to the windward side or steers against it gets over, one who lets it happen loses the deck. It stands on the route (`route`, own frame), so the main road never meets it.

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
SIZE.update({'tf-hammer-frame': (4.4, 10.8), 'tf-hammer-head': (5.1, 8.1), 'tf-vent-stack': (3.2, 3.0), 'tf-vent-grate': (6.0, 7.7), 'tf-steam-jet': (1.7, 1.6),
             'tf-arc-coil': (3.6, 8.3), 'tf-arc-bolt': (1.4, .4), 'tf-rock-ledge': (9.4, 14.2), 'tf-rock-fall': (8.1, 5.1), 'tf-fall-shadow': (8.0, 5.2)})

STEAM = dict(kind='burst', cue='steam', period=round(8 * BEAT, 3), telegraph=round(2 * BEAT, 3), strike=.3, extended=.9, retract=.5, creep=.9, length=6.0, penalty=.85, push=3.0)
ARC = dict(kind='burst', cue='arc', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.2, extended=.6, retract=.4, creep=.8, length=5.0, penalty=.75, push=0.0)
ROCK = dict(kind='press', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.5, extended=1.0, retract=.6, creep=.4, length=5.0, solid=.9, penalty=.7)
HAMMER = dict(kind='press', period=round(8 * BEAT, 3), telegraph=round(2 * BEAT, 3), strike=.35, extended=.8, retract=.6, creep=.5, length=5.0, solid=.85, penalty=.7)
# The wind of the Stormwalk Connector: where it blows (metres along the chord of the route: middle and length; the climb of the deck, clear of the mouth, of the main road and of the ramp) and how.
# `side` -1: it comes from the driver's right; `carry` m/s sideways at full strength (tools/validation and tests/thunderforge_cuts.lua hold the limits); `open` rad: how far the windsocks lift.
WIND_AT = 41.0
WIND = dict(kind='grate', cue='wind', period=round(12 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.5, extended=1.2, retract=.5, creep=.9, open=1.35, length=14.0, carry=4.8)
REACH = dict(steam=7.5, arc=7.0, rock=8.0, hammer=8.0)

# hardware measured from the modules (assets/blender/metal/README.md, "Thunderforge hazard kit")
HEAD_REST = 6.0              # height of the hammer head's underside when it is up
HEAD_TRAVEL = 5.8            # how far it comes down: the underside stops 0.2 m above the road
HEAD_WIDE = 8.0              # width of the head across the road (the reach of the hazard)
LEDGE_HEIGHT = 9.4           # height of the seat of the rocks on the ledge: the cluster hangs this far above the road
COIL_TIP = 9.0               # height of the arc's origin under the coil boom
STEAM_RISE = 3.0             # steam column: the model is 1 m tall, `travel` x scale gives its height at full extension
STEAM_SCALE = 2.0


def inside_of(ctx, node):
    """Lateral sign of the inside of the bend at this node (the rock wall of the cliff, the apex): the opposite of Placer.outside."""
    return 1 if turn_at(ctx.nodes, node) > .01 else -1 if turn_at(ctx.nodes, node) < -.01 else -1


def outside_of(ctx, node):
    return -inside_of(ctx, node)


def sites(ctx):
    """Nodes of the hazards, found by marks and metres so retuning the lap moves them."""
    m = ctx.marks
    climb_lo, _ = ctx.zone('climb')
    return dict(arc=ctx.node_after(climb_lo, 190.0),
                rock_a=ctx.node_after(m['cliff_straight'], 55.0), rock_b=ctx.node_after(m['cliff_straight'], 85.0),
                steam_a=ctx.node_after(m['furnace_entry'], 50.0), steam_b=ctx.node_after(m['furnace_entry'], 94.0),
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
    return [dict(id='arc_climb', node=s['arc'], side=outside_of(ctx, s['arc']), offset=0.0, reach=REACH['arc'], **ARC),
            dict(id='rockfall_1', node=s['rock_a'], side=inside_of(ctx, s['rock_a']), offset=0.0, reach=REACH['rock'], **ROCK),
            dict(id='rockfall_2', node=s['rock_b'], side=inside_of(ctx, s['rock_b']), offset=round(6 * BEAT, 3), reach=REACH['rock'], **ROCK),
            dict(id='steam_vent_1', node=s['steam_a'], side=outside_of(ctx, s['steam_a']), offset=0.0, reach=REACH['steam'], **STEAM),
            dict(id='steam_vent_2', node=s['steam_b'], side=outside_of(ctx, s['steam_b']), offset=round(4 * BEAT, 3), reach=REACH['steam'], **STEAM),
            dict(id='hammer_1', node=s['hammer_a'], side=1, offset=0.0, reach=REACH['hammer'], **HAMMER),
            dict(id='hammer_2', node=s['hammer_a'] + 1, side=-1, offset=round(4 * BEAT, 3), reach=REACH['hammer'], **HAMMER),
            wind(ctx)]


def beacons(ctx, h, y, out):
    """A blinking beacon post on the barrier line 10 m ahead of the footprint (the warning lamp of the brief): it lights while the hazard telegraphs and while it is live. One per hazard: the race
    collection has a budget of 256 model components (tools/asset_import/presentation_assets.py), and this is the cheapest of the three telegraphs (beacon, grate or head, painted field)."""
    node, side = h['node'], h['side']
    w = wall(ctx, node) + .1
    x, z, heading = at(ctx.nodes, node, -(h['length'] / 2 + 8.0), side * w)
    out.append(entry(f"{h['id']}_beacon", 'tf-beacon', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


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
        if ident.startswith('hammer'):
            # the frame stands on the barrier line with its arm over the footprint; the head hangs under the arm and comes down on the strike
            P.at_node('hammer_frame', 'tf-hammer-frame', node, side * (w + 2.8), face='road', spans=True)
            life.append(entry(ident + '_head', 'tf-hammer-head', x, round(y + HEAD_REST, 3), z, yaw, scale=round(h['reach'] / HEAD_WIDE, 3),
                              environment_animation=dict(type='timed', hazard=ident, axis='y', sign=-1, travel=HEAD_TRAVEL)))
            beacons(ctx, h, y, life)
        elif ident.startswith('steam'):
            P.at_node('vent_stack', 'tf-vent-stack', node, side * (w + 2.2), face='road', spans=True)
            life.append(entry(ident + '_grate', 'tf-vent-grate', x, round(y + .03, 3), z, yaw, environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))
            for k, shift in enumerate((-1.8, 1.8)):
                jx, jz, _ = at(ctx.nodes, node, shift, side * middle)
                life.append(entry(f'{ident}_jet_{k}', 'tf-steam-jet', jx, round(y + .1, 3), jz, heading + k * 1.1, scale=STEAM_SCALE,
                                  environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=STEAM_RISE)))
            beacons(ctx, h, y, life)
        elif ident.startswith('arc'):
            P.at_node('arc_coil', 'tf-arc-coil', node, side * (w + 2.2), face='road', spans=True)
            life.append(entry(ident + '_bolt', 'tf-arc-bolt', x, round(y + .1, 3), z, yaw, environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=COIL_TIP)))
            beacons(ctx, h, y, life)
        else:                                                # rockfall
            P.at_node('rock_ledge', 'tf-rock-ledge', node, side * (w + 2.4), face='road', spans=True)
            life.append(entry(ident + '_shadow', 'tf-fall-shadow', x, round(y + .04, 3), z, yaw, scale=round(h['reach'] / 8.0, 3), environment_animation=dict(type='timed', hazard=ident, shadow=True)))
            life.append(entry(ident + '_rock', 'tf-rock-fall', x, y, z, yaw, scale=round(h['reach'] / 8.0, 3),
                              environment_animation=dict(type='timed', hazard=ident, fall=True, travel=LEDGE_HEIGHT)))
            beacons(ctx, h, y, life)
    return life
