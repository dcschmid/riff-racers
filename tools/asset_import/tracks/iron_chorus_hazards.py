"""IRON CHORUS hazards: stage pyro and lifting road barriers next to the five forge presses, every cycle a whole number of beats of the 148 BPM grid (one beat is 0.405 s).
The lap stays a race, not an obstacle course: each trap belongs to its zone, is announced before it moves and always leaves a wide free lane.

  STAGE PYRO (`burst`, cue `flame`, FESTIVAL ARENA, the left sweep in front of the Main Stage, two nozzle plates on the INSIDE of the sweep, half a cycle apart): a floor nozzle plate with a
    hazard-striped frame sits in the inner edge of the road and is fed by a gas rack behind the barrier. A pilot flame and the beacon announce it for 1.2 s, then a column of fire stands on the
    plate for about a second. Not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road. It guards the apex, so cutting the sweep tight is the risk.
  LIFTING ROAD BARRIERS (`press`, AMP CANYON, the straight before the big S: two hydraulic blockers rise out of the road edge, one on each side, half a cycle apart): a steel block with a danger-red
    bumper sinks flush into the road; its footprint is painted on the asphalt and the beacon blinks while it creeps up 0.3 m, then it rises in a fraction of a second, stays up and sinks again.
    Solid; each covers the 6.5 m next to its wall, so the road keeps more than 4.4 m free and the pair forces a gentle S that leads into the Amp Cut fork on the right.

  RESONANCE HAMMERS (`swing` with a telegraph, Sprint 6 I01-T09 H1, BACKSTAGE, the right sweep behind the Backstage Bridge merge, one on each side, half a cycle apart): a gallows boom
    stands behind the barrier and holds a bass-cabinet hammer over the outer lane. Through the cooldown the hammer hangs cocked forward, 3.4 m above the road; its beacon lights, the
    rigging creaks and it winds up a little further (1.2 s), then it makes one full swing along the road, down through the outer 5 m (shoulder and 2 m of asphalt), up behind the
    boom and down again, and is caught cocked. Solid only near the low point (about 1.2 s of the 6.5 s cycle); the middle 11 m of the road, with the boost pad, are never touched.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the nozzle plate, the gas rack, the lifts,
the hydraulic units and the blinking beacons. The visuals sample the same race clock as the gameplay (environment/life.lua). The painted footprints come from tools/blender/circuit_masonry.hazard_marks.
Colour language of the lap: red-orange = danger (the footprints, the flames, the risky ramp), yellow and black = a warning or a shortcut, blue = the safe ramp and the hydraulics.
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at

BEAT = 60.0 / 148
SIZE.update({'iron-hammer-boom': (3.0, 3.0), 'iron-flame-grate': (4.6, 5.2), 'iron-pyro-rack': (3.1, 1.9), 'iron-lift-pump': (2.7, 1.6), 'iron-lift-barrier': (4.8, 6.6), 'iron-beacon': (.8, .8)})

JET = dict(kind='burst', cue='flame', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=.85, retract=.45, creep=.9, length=6.0, penalty=.85, push=3.0)
LIFT = dict(kind='press', period=round(8 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.20, extended=.60, retract=.45, creep=1.2, length=4.6, solid=.9)
REACH = dict(jet=7.0, lift=6.5)
# the hammer (iron-resonance-hammer, origin = pivot): head 4.0 m across, 3.06 m along the road, 2.35 m tall, its bottom 9.78 m below the pivot; the boom (iron-hammer-boom, origin under
# the pivot) holds the pivot 10.16 m up and stands its column 5.8 m further out, so the plinth (out to 4.28 m from the pivot) stays behind the barrier
HAMMER = dict(kind='swing', period=round(16 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=round(2 * BEAT, 3), extended=round(4 * BEAT, 3), retract=round(2 * BEAT, 3),
              amplitude=.873, windup=.12, arm=8.6, pivot=10.16, drop=1.18, radius=1.75, clear=1.4, penalty=.7)
HAMMER_IN = 3.45               # metres from the barrier face to the hammer's axis: the head (radius 1.75) leaves no gap a kart (radius .85) fits through at the wall
BOOM_COLUMN = 5.8              # metres from the pivot out to the boom's column


# hardware measured from the modules (assets/blender/metal/README.md, "Iron Chorus gameplay kit")
NOZZLE_TOP = .23               # height of the nozzle caps of iron-flame-grate above the road (floor nozzles, nothing a kart can hit): the flame starts there
FLAME_SCALE = .8               # flame-big is 6 m tall and 3 m wide; at .8 the column is 4.8 m, with the core inside it
LIFT_HEIGHT = 1.6              # iron-lift-barrier is 1.6 m tall: it hides with its top 0.15 m under the road and rises by `LIFT_TRAVEL`
LIFT_TRAVEL = 1.7


def inside_of(ctx, node):
    """Lateral sign of the inside of the bend at this node: the opposite of Placer.outside."""
    t = turn_at(ctx.nodes, node)
    return 1 if t > .01 else -1


def wall(ctx, node):
    """Metres from the middle of the road to the inner face of its barrier (where the hazards' reach is measured from)."""
    n = ctx.nodes[node - 1]
    return n.get('width', ctx.meta['width']) / 2 + n.get('shoulder', ctx.meta['shoulder']) - .25


def sites(ctx):
    """Nodes of the hazards, found by marks and metres so retuning the lap moves them."""
    m = ctx.marks
    return dict(jet_a=m['arena_end'] - 15, jet_b=m['arena_end'] - 6,                   # the sweep: the jets stand 43 m apart, the interval's gate behind the first and the next gate beyond the second are clear
                lift_a=ctx.node_before(m['cut_a_entry'], 45.0), lift_b=ctx.node_before(m['cut_a_entry'], 25.0),
                hammer_a=ctx.node_after(m['cut_exit'], 25.0), hammer_b=ctx.node_after(m['cut_exit'], 55.0))      # the backstage sweep: outside at its entry, inside at its exit, the boost pad between


def hazards(ctx):
    s = sites(ctx)
    return [dict(id='stage_jet_1', node=s['jet_a'], side=inside_of(ctx, s['jet_a']), offset=0.0, reach=REACH['jet'], **JET),
            dict(id='stage_jet_2', node=s['jet_b'], side=inside_of(ctx, s['jet_b']), offset=round(5 * BEAT, 3), reach=REACH['jet'], **JET),
            dict(id='canyon_lift_1', node=s['lift_a'], side=1, offset=0.0, reach=REACH['lift'], **LIFT),
            dict(id='canyon_lift_2', node=s['lift_b'], side=-1, offset=round(4 * BEAT, 3), reach=REACH['lift'], **LIFT),
            hammer(ctx, 'resonance_hammer_1', s['hammer_a'], -inside_of(ctx, s['hammer_a']), 0.0),
            hammer(ctx, 'resonance_hammer_2', s['hammer_b'], inside_of(ctx, s['hammer_b']), round(8 * BEAT, 3))]


def hammer(ctx, ident, node, side, offset):
    """A Resonance Hammer: its axis hangs HAMMER_IN inside the barrier face; `reach` (metres from the wall to the inner edge of its head) and `length` (the stretch of road its low arc
    covers) are what the AI and the painted footprint use."""
    lateral = wall(ctx, node) - HAMMER_IN
    h = dict(id=ident, node=node, side=side, offset=offset, lateral=round(side * lateral, 3), **HAMMER)
    h['reach'] = round(HAMMER_IN + HAMMER['radius'], 2)
    h['length'] = round(2 * (HAMMER['arm'] * math.sin(math.acos((HAMMER['pivot'] - HAMMER['drop'] - HAMMER['clear']) / HAMMER['arm'])) + HAMMER['radius']), 1)
    return h


def beacon(ctx, h, y, out):
    """A blinking beacon post just behind the barrier, 8 m ahead of the footprint: it lights while the hazard telegraphs and while it is live. One per hazard (the race collection has a budget of
    256 model components, tools/asset_import/presentation_assets.py), the cheapest of the telegraphs (beacon, creep of the hardware, painted field)."""
    x, z, heading = at(ctx.nodes, h['node'], -(h['length'] / 2 + 8.0), h['side'] * (wall(ctx, h['node']) + .8))
    out.append(entry(f"{h['id']}_beacon", 'iron-beacon', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every new hazard: static landmarks through the Placer, animated parts as life entries (returned)."""
    life = []
    for h in track_hazards:
        node, side, ident = h['node'], h['side'], h['id']
        y = round(P.node_y(node), 3) if P.elev else 0
        w = wall(ctx, node)
        middle = w - h['reach'] / 2
        x, z, heading = at(ctx.nodes, node, 0, side * middle)
        if h['kind'] == 'swing':
            # the boom: its origin is under the pivot and its arm points at the middle of the road; the column's ground is claimed by hand, because the arm overhangs the road
            heading = at(ctx.nodes, node, 0, 0)[2]
            turn = math.pi if side == 1 else 0.0                     # the model's +x (column -> pivot) must point at the middle of the road
            px, pz, _ = at(ctx.nodes, node, 0, h['lateral'])
            cx, cz, _ = at(ctx.nodes, node, 0, side * (abs(h['lateral']) + BOOM_COLUMN))
            if any(math.hypot(cx - ox, cz - oz) < 2.2 + orad - 1.0 for ox, oz, orad in P.occupied):
                raise RuntimeError(f'{ident}: the boom column has no room behind the barrier')
            P.occupied.append((cx, cz, 2.2))
            P.put('hammer_boom', 'iron-hammer-boom', px, pz, heading + turn, y, spans=True)
            # the hammer swings about its own x axis; `sign` turns the model's swing so that a positive angle moves the head forward, as gimmicks.swing_state has it
            life.append(entry(ident, 'iron-resonance-hammer', px, round(y + h['pivot'], 3), pz, round(heading + turn, 4),
                              environment_animation=dict(type='timed', hazard=ident, swing=True, axis='x', sign=side)))
            beacon(ctx, h, y, life)
        elif ident.startswith('stage_jet'):
            if not P.at_node('jet_grate', 'iron-flame-grate', node, side * middle, face='road', spans=True):
                raise RuntimeError(f'{ident}: the nozzle plate has no room')
            if not P.at_node('jet_rack', 'iron-pyro-rack', node, side * (w + 2.9), face='road'):
                raise RuntimeError(f'{ident}: the gas rack has no room behind the barrier')
            # the flame: the outer tongues and the lighter core inside it, both stretched with the hazard's extension (a pilot flame while it telegraphs)
            life.append(entry(ident + '_flame', 'flame-big', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=FLAME_SCALE, unlit=True,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
            life.append(entry(ident + '_core', 'flame-core', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=round(FLAME_SCALE * 1.35, 3), unlit=True,
                              environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
            beacon(ctx, h, y, life)
        else:
            yaw = face_yaw(heading, side, 'road')
            if not P.at_node('lift_pump', 'iron-lift-pump', node, side * (w + 3.0), along=h['length'] / 2 + 2.0, face='road'):
                raise RuntimeError(f'{ident}: the hydraulic unit has no room behind the barrier')
            life.append(entry(ident + '_block', 'iron-lift-barrier', x, round(y - LIFT_HEIGHT - .15, 3), z, yaw,
                              environment_animation=dict(type='timed', hazard=ident, axis='y', sign=1, travel=LIFT_TRAVEL)))
            beacon(ctx, h, y, life)
    return life
