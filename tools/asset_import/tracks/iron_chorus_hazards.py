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

  HOT GRATES (`grate`, Sprint 6 I01-T10 H2, GUITAR BRIDGE, the gentle S of the descent on piers right after the fire fret pads, one on the outside of each bend, half a cycle
    apart): three steel grating plates of the A07 kit lie one behind the other in the road, 16 m long, from the barrier to 3.75 m beside the centre line, hazard-striped frames,
    their slots lit by a glow layer. Through the cooldown the slots are dark; the beacon on the barrier lights and the slots pulse dull red for 1.2 s, then the grating glows
    full orange for about 1.4 s and cools down. Not solid and never a hit: while it glows a kart on it has 65 % of its grip, 75 % of its traction, a slightly nervous
    steering and at most 7 m/s^2 of lateral acceleration (the grip window, game/core/track/zones.lua), so it runs wide and is caught again as soon as it leaves the plate. The second fret pad (+4 m) points straight
    onto the first grate; the middle 7.5 m of the road are never hot.

  SCAFFOLD SWEEPS (`sweep`, Sprint 6 I01-T11 H3, GUITAR BRIDGE, the body straight after the loading spiral, both on the outside of the spiral exit, two beats apart): the first two
    light masts of the body each have a low light truss (the A07 kit) on a hub in the shoulder just before the mast. Through the cooldown the truss lies parked along the barrier,
    pointing back up the road (on the shoulder only, a kart fits between it and the wall). Its beacon lights and an amber light fan spreads from the hub over the marked lane while
    the truss creeps (1.2 s), then it swings 85 degrees out across the shoulder and 6 m of asphalt, stands there and swings back. Solid: a kart it meets is pushed off and loses
    30 % of its speed; the parked truss is a fixture like the barrier. The second truss (57 m on, at the third mast) follows six beats later, the time a kart at the 24 m/s pace needs
    between them: the wave runs down the straight with the pack. The other 10 m of the road are never touched.

  FORGE GRATES (`grate` with `cue='forge'`, Sprint 6 I01-T12 H4, MAIN STAGE FINALE, the apex of the closing U in front of the stands, on its inside): six plates of the
    A07 brushed-steel lattice (two across, three one behind the other) lie in the road from the inside barrier to 3.5 m past the centre line, 16.25 m along it, between the pit
    lane mouth and the finale boost pad. Through the cooldown the steel lies still; the beacon on the inside barrier lights, an outline grows round every plate, pulsing dull red, and the
    lattice starts to tremble (1.2 s), then the outlines turn full amber and the plates shake hard for about 1.5 s and settle. Not solid and never a hit: while it shakes a kart on it has 40 % of its steering (the chattering
    wheels will not bite, the kart runs straight on) and 85 % of its top speed; grip, traction and drift are untouched, so it is no slide (the Hot Grates) but a lock: turn in
    before the plates or take the outside of the apex; 5.5 m of the road on the outside are never shaken.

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
# a hot grate (the heat slalom of the guitar S): two plates of the A07 kit (iron-hot-grate + iron-hot-grate-glow, one behind the other) cover the footprint, 12.375 m
# across from the barrier face (the apex lanes and the middle, the kart's centre is on it from 1.05 m past the middle) and 16.5 m along the road. One grate lies on each
# apex of the S, 47 m apart (two rows of the hazard contract, room to change sides between them), the outside of each bend stays cold. Twelve beats, a 3-beat warning,
# live about 1.4 s; the second runs 5 beats (2.03 s, the time a kart at racing speed takes between them) behind the first: the heat runs down the S with the pack, so a kart
# that meets the first one dark can cut both apexes and one that meets it glowing has to slalom.
# The multipliers (owner 2026-12-13: 'stärker, spannend'): grip .55, traction .65, lat 6, the slide scrubs 15 % off the top speed (`speed`, the slush interface) and the hot
# tyres charge a drift 1.5 times as fast (`charge`, the zone interface). Line probe (I01_T10_evidence/probe/slalom_probe.lua, behind the fret pads): cold, the apex line takes
# 4.20 s through the S; with the heat wave it takes 4.48 s, the tight dodge round both plates 4.45 s: dark means cut the apexes, glowing means dodge, and a driver who dares to
# drift across a glowing apex gets boost for it. At .95 or .90 the hot apex stayed faster than any dodge (4.28 / 4.38 s), so the warning changed nothing.
GRATE = dict(kind='grate', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.30, extended=1.10, retract=.45, creep=0.0, solid=.7, length=16.5,
             reach=12.375, grip=.55, traction=.65, steer=1.08, lat=6.0, speed=.85, charge=1.5)
# a scaffold sweep (iron-scaffold-sweeper, origin = hub on the ground, the truss along +x to 6.86 m, 0.41-1.1 m above the road; Sprint 6 I01-T11 centred the truss on the hub and put
# the counterweight on top of the hub, so nothing swings toward the barrier): sixteen beats, a 3-beat warning (beacon, light fan, a 6 degree creep), the swing out takes 1.5 beats,
# it stands out 3 beats and swings back in 2; `open` 85 degrees. `arm` is the collision length (the bumper's front), `radius` the truss's half depth, `hub` the column.
SWEEP = dict(kind='sweep', period=round(16 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=round(1.5 * BEAT, 3), extended=round(3 * BEAT, 3), retract=round(2 * BEAT, 3),
             creep=.1, open=round(math.radians(85), 4), arm=6.75, radius=.4, hub=.55, top=1.1, penalty=.7)
# a forge grate (Sprint 6 I01-T12, the closing hazard; owner 2026-12-14: the inside of the finale, the steering lock): ten beats (the Hot Grates have twelve), a 3-beat warning,
# live about 1.5 s. `steer` .4 and `speed` .85 go through the Hot Grates' slots (zones.grates), grip and traction stay 1: the cost is a line the kart cannot tighten, not a slide.
# The footprint covers the line the AI drives here (-2.6 m at the apex, I01_T12_evidence/probe/finale_lines.txt): 16.25 m from the inside barrier face, so a kart's
# centre is on it from 3.93 m left of the centre line; the outside 5.5 m of asphalt stay free (the pit lane has left the road there: its inner edge is beyond -6.5 m from node 351).
FORGE = dict(kind='grate', cue='forge', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.30, extended=1.20, retract=.40, creep=0.0, solid=.7,
             grip=1.0, traction=1.0, steer=.4, speed=.85)
FORGE_COLUMNS, FORGE_ROWS = 2, 3   # the A07 module iron-forge-grate is 6 m across and 4 m along the road: at FORGE_SCALE six plates cover 16.25 x 16.25 m (= `reach` x `length`)
FORGE_SCALE = round(16.25 / (6 * FORGE_COLUMNS), 5)
FORGE_WARN_UP = .062           # the outline's origin above the base (README placement rules: above the lattice), scaled with the plate
SWEEP_HUB_IN = 2.6             # metres from the barrier face to the hub's axis: the column (2.05-3.15 m) and the parked truss (2.2-3.0 m) stay on the 4 m shoulder, 2.2 m free behind it
SWEEP_MAST_GAP = 2.35          # the hub stands this far before the centre of its light mast (bridge_mast, collision box 3 x 3 m) along the road
GRATE_SCALE = 2.0625           # the A07 module iron-hot-grate is 6 m across and 4 m along the road (bars across it): a plate is 12.375 m (= `reach`) by 8.25 m
GRATE_COLUMNS, GRATE_ROWS = 1, 2   # one plate across, two one behind the other (16.5 m = `length`): the race collection had room for 256 model components then (test_collision_audit, 320 since I01-T11)
# metres from a beacon to its plate: the first grate lies just behind the headstock crest, where the road falls away at 9 % and a kart sees the plate only about 25 m (1 s) ahead
# (engine pictures, I01-T10): its beacon stands on the flat headstock, where it shows from the neck; the second is seen from the first
BEACON_AHEAD = {'hot_grate_1': 26.0}
GLOW_UP = .035                 # the glow layer's origin above the base (assets/blender/metal/README.md, placement rules), scaled with the plate
HAMMER_IN = 3.40               # metres from the barrier face to the hammer's axis: the head (radius 1.75) leaves no gap a kart (radius .85) fits through at the wall
                               # I01-T16: was 3.45 = 1.75 + 2 x .85, a gap of exactly zero; the lap re-solve moved the hammer 7 cm and float noise opened it (tests/iron_chorus.lua). 5 cm of overlap now
BOOM_COLUMN = 5.8              # metres from the pivot out to the boom's column


# hardware measured from the modules (assets/blender/metal/README.md, "Iron Chorus gameplay kit")
NOZZLE_TOP = .23               # height of the nozzle caps of iron-flame-grate above the road (floor nozzles, nothing a kart can hit): the flame starts there
FLAME_SCALE = .8               # flame-big is 6 m tall and 3 m wide; at .8 the column is 4.8 m, with the core inside it
LIFT_HEIGHT = 1.6              # iron-lift-barrier is 1.6 m tall: it hides with its top 0.15 m under the road and rises by `LIFT_TRAVEL`
LIFT_TRAVEL = 1.7
BARRIER_TOP = 1.3              # iron-barrier-a is 1.3 m tall: a grate's beacon stands on it, because the descent runs on piers with nothing beside the barrier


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
    # the sweep: the jets stand 43 m apart, the interval's gate behind the first and the next gate beyond the second are clear. In metres since I01-T16 (they were 15 and 6
    # nodes = 72 and 29 m before the end of the sweep; the tightening exit is sampled finer): the second guards the turn-in of the tight exit from the inside.
    return dict(jet_a=ctx.node_before(m['arena_end'], 72.0), jet_b=ctx.node_before(m['arena_end'], 29.0),
                lift_a=ctx.node_before(m['cut_a_entry'], 45.0), lift_b=ctx.node_before(m['cut_a_entry'], 25.0),
                hammer_a=ctx.node_after(m['cut_exit'], 25.0), hammer_b=ctx.node_after(m['cut_exit'], 55.0),      # the backstage sweep: outside at its entry, inside at its exit, the boost pad between
                # the descent S after the headstock: the middle of each bend's second half (the crest lies behind, the grade is even there, so the plate lies flat on it)
                grate_a=ctx.node_after(m['headstock'], 40.0), grate_b=ctx.node_after(m['headstock'], 87.0),     # the apexes of the S (nodes 194 and 204)
                # the first and the third light mast of the body (iron_chorus_dress places them every 24 m from body_start + 2): each truss's footprint is centred on the node before
                # its mast. Not the second: its truss would stand right after gate 167, whose recovery point (a gate always has one) must not lie right before a hazard
                mast_a=m['body_start'] + 2, mast_b=ctx.node_after(ctx.node_after(m['body_start'] + 2, 24.0), 24.0),
                # the apex of the finale U's first arc, 37 m into it (node 353; owner 2026-12-14: the apex, the gate moves): behind the pit lane mouth (the marked lane covers the middle
                # of the road up to node 349 and has left it by node 351) and before the finale_boost pad (node 357). The gate that stood at node 352 moves out of the footprint
                # (iron_chorus.gate_nodes, like the press rows: tests/iron_chorus.lua forbids a recovery point in or right before a footprint); the landing zones of the Speaker
                # Jump end 66-74 m before the plates
                forge=ctx.node_after(m['jump_end'], 37.0))


def hazards(ctx):
    s = sites(ctx)
    return [dict(id='stage_jet_1', node=s['jet_a'], side=inside_of(ctx, s['jet_a']), offset=0.0, reach=REACH['jet'], **JET),
            dict(id='stage_jet_2', node=s['jet_b'], side=inside_of(ctx, s['jet_b']), offset=round(5 * BEAT, 3), reach=REACH['jet'], **JET),
            dict(id='canyon_lift_1', node=s['lift_a'], side=1, offset=0.0, reach=REACH['lift'], **LIFT),
            dict(id='canyon_lift_2', node=s['lift_b'], side=-1, offset=round(4 * BEAT, 3), reach=REACH['lift'], **LIFT),
            hammer(ctx, 'resonance_hammer_1', s['hammer_a'], -inside_of(ctx, s['hammer_a']), 0.0),
            hammer(ctx, 'resonance_hammer_2', s['hammer_b'], inside_of(ctx, s['hammer_b']), round(8 * BEAT, 3)),
            dict(id='hot_grate_1', node=s['grate_a'], side=inside_of(ctx, s['grate_a']), offset=0.0, **GRATE),
            dict(id='hot_grate_2', node=s['grate_b'], side=inside_of(ctx, s['grate_b']), offset=round(5 * BEAT, 3), **GRATE),
            sweep(ctx, 'scaffold_sweep_1', s['mast_a'], 0.0),
            sweep(ctx, 'scaffold_sweep_2', s['mast_b'], round(6 * BEAT, 3)),
            dict(id='forge_grate', node=s['forge'], side=inside_of(ctx, s['forge']), offset=0.0, reach=round(6 * FORGE_SCALE * FORGE_COLUMNS, 3),
                 length=round(4 * FORGE_SCALE * FORGE_ROWS, 3), **FORGE)]


def sweep(ctx, ident, mast, offset):
    """A Scaffold Sweep at the light mast of node `mast`, on the outside of the spiral exit: the hub stands SWEEP_MAST_GAP before the mast, SWEEP_HUB_IN inside the barrier face;
    the hazard's node is the node before the mast, so its footprint (`length`, centred on the node) covers the truss's whole arc over the asphalt."""
    node = mast - 1
    side = -inside_of(ctx, ctx.marks['spiral_end'] - 3)
    nx, nz, yaw = at(ctx.nodes, node)
    mx, mz, _ = at(ctx.nodes, mast)
    along = round((mx - nx) * math.sin(yaw) + (mz - nz) * math.cos(yaw) - SWEEP_MAST_GAP, 3)
    h = dict(id=ident, node=node, side=side, offset=offset, lateral=round(side * (wall(ctx, node) - SWEEP_HUB_IN), 3), along=along, hub_in=SWEEP_HUB_IN, **SWEEP)
    h['reach'] = round(SWEEP_HUB_IN + SWEEP['arm'] * math.sin(SWEEP['open']) + SWEEP['radius'], 2)
    back, front = along - SWEEP['arm'] - SWEEP['radius'], along + SWEEP['hub']
    h['length'] = math.ceil(20 * max(-back, front)) / 10
    return h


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


def road_y(P, node, along):
    """Road height `along` metres past a node, across as many segments as it takes (Placer.node_y stays inside one)."""
    n = len(P.nodes)
    while True:
        p, q = P.nodes[(node - 1) % n], P.nodes[node % n]
        run = math.hypot(q['x'] - p['x'], q['z'] - p['z'])
        if along < 0:
            node, along = (node - 2) % n + 1, along + math.hypot(p['x'] - P.nodes[(node - 2) % n]['x'], p['z'] - P.nodes[(node - 2) % n]['z'])
        elif along > run:
            node, along = node % n + 1, along - run
        else:
            return p.get('y', 0) + (q.get('y', 0) - p.get('y', 0)) * (along / run if run else 0)


def hot_grate(P, ctx, h, out):
    """A Hot Grate from the A07 kit: GRATE_COLUMNS x GRATE_ROWS plates (iron-hot-grate, static), each with its glow layer (iron-hot-grate-glow, unlit, tinted by the
    cycle, `glow`), cover exactly the footprint the grip window uses (`reach` from the barrier face, `length` along the road). Every plate lies on the grade at its own
    middle (the descent falls about 9 %); the beacon stands on the barrier 8 m before the first plate (BEACON_AHEAD)."""
    node, side, ident, half = h['node'], h['side'], h['id'], h['length'] / 2
    across, tile = h['reach'] / GRATE_COLUMNS, h['length'] / GRATE_ROWS
    k = 0
    for row in range(GRATE_ROWS):
        along = -half + (row + .5) * tile
        front, back = road_y(P, node, along + tile / 2), road_y(P, node, along - tile / 2)
        y, pitch = (front + back) / 2 + .005, round(math.atan2(back - front, tile), 4)
        for column in range(GRATE_COLUMNS):
            k += 1
            x, z, heading = at(ctx.nodes, node, along, side * (wall(ctx, node) - (column + .5) * across))
            cycle = dict(type='timed', hazard=ident, fixed=True)
            out.append(entry(f'{ident}_plate_{k}', 'iron-hot-grate', x, round(y, 3), z, heading, scale=GRATE_SCALE, pitch=pitch, environment_animation=cycle))
            out.append(entry(f'{ident}_glow_{k}', 'iron-hot-grate-glow', x, round(y + GLOW_UP * GRATE_SCALE, 3), z, heading, scale=GRATE_SCALE, pitch=pitch, unlit=True,
                             environment_animation=dict(cycle, lamp=True, glow=True)))
    # the beacon's own node (the road bends between it and the plate, a straight offset along the plate's heading would leave it beside the barrier)
    there = ctx.node_before(node, half + BEACON_AHEAD.get(ident, 8.0))
    bx, bz, heading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .35))
    out.append(entry(ident + '_beacon', 'iron-beacon', bx, round(P.node_y(there) + BARRIER_TOP, 3), bz, heading, scale=1.5,
                     environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def forge_grate(P, ctx, h, out):
    """A Forge Grate from the A07 kit: FORGE_COLUMNS x FORGE_ROWS plates (iron-forge-grate, `judder`: still through the cooldown, trembling while it warns, shaking while it is live)
    cover exactly the footprint the grip window uses, each with its amber outline (iron-forge-grate-warn, emissive, `shadow`: it grows while the grate warns and stays while it
    shakes; `lamp` + `glow`: a dull red pulse while it warns, full amber while it shakes, the Hot Grates' colour language, because a still picture shows no shake).
    The beacon stands on the inside barrier 8 m before the first plate."""
    node, side, ident, half = h['node'], h['side'], h['id'], h['length'] / 2
    across, tile = h['reach'] / FORGE_COLUMNS, h['length'] / FORGE_ROWS
    k = 0
    for row in range(FORGE_ROWS):
        along = -half + (row + .5) * tile
        front, back = road_y(P, node, along + tile / 2), road_y(P, node, along - tile / 2)
        y, pitch = (front + back) / 2 + .005, round(math.atan2(back - front, tile), 4)
        tip = dict(pitch=pitch) if abs(pitch) > 1e-3 else {}
        for column in range(FORGE_COLUMNS):
            k += 1
            x, z, heading = at(ctx.nodes, node, along, side * (wall(ctx, node) - (column + .5) * across))
            out.append(entry(f'{ident}_plate_{k}', 'iron-forge-grate', x, round(y, 3), z, heading, scale=FORGE_SCALE,
                             environment_animation=dict(type='timed', hazard=ident, fixed=True, judder=True), **tip))
            out.append(entry(f'{ident}_warn_{k}', 'iron-forge-grate-warn', x, round(y + FORGE_WARN_UP * FORGE_SCALE, 3), z, heading, scale=FORGE_SCALE, unlit=True,
                             environment_animation=dict(type='timed', hazard=ident, shadow=True, fixed=True, lamp=True, glow=True), **tip))
    there = ctx.node_before(node, half + 8.0)
    bx, bz, heading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .35))
    out.append(entry(ident + '_beacon', 'iron-beacon', bx, round(P.node_y(there) + BARRIER_TOP, 3), bz, heading, scale=1.5,
                     environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def scaffold_sweep(P, ctx, h, out):
    """A Scaffold Sweep from the A07 kit: the truss (iron-scaffold-sweeper, turned about y by the sweep angle; its +x points back up the road while parked, `sign` = side turns it
    toward the middle) and the light fan (iron-sweeper-warn, emissive, `shadow`: it grows from the hub while the hazard warns, stays while it is out). The fan's quarter lies on
    the model's -z side (side +1); for side -1 it is turned back by the open angle (a turn, not a mirror). Each sweep has its beacon on the barrier 8 m before its footprint: the
    second one's fan lies on the painted fretboard of the neck and reads only faintly from 30 m (warning_shots, I01-T11; owner 2026-12-14: a beacon each, the race collection is then
    at 256 model components, and its test budget went from 256 to 320 the same day)."""
    node, side, ident = h['node'], h['side'], h['id']
    hx, hz, _ = at(ctx.nodes, node, h['along'], h['lateral'])
    heading = at(ctx.nodes, node, 0, 0)[2]
    y = round(road_y(P, node, h['along']), 3)
    base = heading + math.pi / 2
    # on a grade (the second truss stands where the neck rises 3 %) truss and fan lie in the road's plane: `roll` tips the model's +x end, `pitch` its +z end; the truss then
    # turns about the road's normal and stays at its height over the asphalt
    grade = (road_y(P, node, h['along']) - road_y(P, node, h['along'] - 6.0)) / 6.0
    def tilt(yaw):
        roll, pitch = math.atan(grade * math.sin(heading - yaw)), -math.atan(grade * math.cos(heading - yaw))
        return {k: round(v, 4) for k, v in (('roll', roll), ('pitch', pitch)) if abs(v) > 1e-3}
    out.append(entry(ident, 'iron-scaffold-sweeper', hx, y, hz, round(base, 4), environment_animation=dict(type='timed', hazard=ident, swing=True, axis='y', sign=side), **tilt(base)))
    fan = base if side == 1 else base - h['open']
    out.append(entry(ident + '_warn', 'iron-sweeper-warn', hx, round(y + .05, 3), hz, round(fan, 4), environment_animation=dict(type='timed', hazard=ident, shadow=True, fixed=True), **tilt(fan)))
    there = ctx.node_before(node, h['length'] / 2 + 8.0)
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .35))
    out.append(entry(ident + '_beacon', 'iron-beacon', bx, round(P.node_y(there) + BARRIER_TOP, 3), bz, bheading, scale=1.5,
                     environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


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
        elif h['kind'] == 'grate' and h.get('cue') == 'forge':
            forge_grate(P, ctx, h, life)
        elif h['kind'] == 'grate':
            hot_grate(P, ctx, h, life)
        elif h['kind'] == 'sweep':
            scaffold_sweep(P, ctx, h, life)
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
