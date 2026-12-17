"""RAZORLINE RIOT hazards beside the six Core Pit presses: the riot pyro of Knife Alley. The lap stays a race, not an obstacle course: two characteristic mechanisms
(the presses of the Core Pit and these jets), every cycle a whole number of beats of the 176 BPM grid (one beat is 0.341 s), each announced before it moves and always with a wide free lane.

  RIOT PYRO (`burst`, cue `flame`, KNIFE ALLEY, the two short links between the flicks, one on the INSIDE of the following left bend, one on its OUTSIDE, half a cycle apart): a floor nozzle plate
    with a hazard-striped frame sits in the edge of the road and is fed by a gas rack behind the barrier. A pilot flame, the beacon and the painted footprint announce it for a second, then a
    column of fire stands on the plate for about a second. Not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road. The first jet guards the apex of
    the next flick (cutting it is the risk), the second one stands on the line a driver takes into the flick (the answer is the late apex that the alley asks for anyway).

  RAZORLINE SHUTTERS (H1, `gate`, RING, Sprint 6 R02-T09, the straight after the Cutline Alley rejoins): two industrial sliding gates, one on each side of the road, 47 m apart and half a cycle apart. Each is a steel leaf in a
    pocket behind the barrier, hung from a cantilever beam; it creeps out over the shoulder while the beacon and the painted footprint announce it (1.36 s), then slams across the outer 6.25 m of the asphalt, stands there for
    1.4 s and slides back. It never closes more than 7 m from the wall (one side lane of a 15 m road), and the other side is always open: the answer is to take the open side or to wait for the retract. Solid like the press (a
    contact, never a stop); the AI reads its reach through the shared `hazard_lane` rule.

  GRAVEL & DUST (H2, `grate` with `cue='gravel'`, Sprint 6 R02-T10, RAZOR BRIDGE, the gentle S of the deck at 28 m/s, one field on the OUTSIDE of the exit of each bend, half a cycle apart): a field of loose
    gravel and dust, 6 m across from the barrier (the shoulder and the outer 4.85 m of the asphalt) and 12 m along the road, spills onto the edge of the deck. Through the cooldown the deck is clean
    (the slab lies under the road). The beacon lights and an amber outline grows on the road, pulsing dull red (1.36 s); then the slab surges up out of the deck and the outline turns full amber for
    about 1.3 s, then it is swept away. Not solid and never a hit: while it lies there a kart on it has 72 % of its grip, 80 % of its traction, at most 9 m/s^2 of lateral acceleration (it runs wide
    and is caught again as soon as it leaves the field) and 93 % of its top speed (the grip window, game/core/track/zones.lua, the Hot Grates' row of docs/grip-contract.md). The racing line of the
    S and 6 m of the road stay clean: the bend asks for the inside, the gravel punishes the wide exit (the kart that carries its speed out to the barrier).

  CARGO SLIDERS (H3, `gate` with a long, slow cycle, Sprint 6 R02-T11, the long left bend of the Driftwall before the Overdrive Deck, 17 m/s, the one place of the lap that is slow, wide and on the ground): the harbour's own
    freight. A crimson cargo container waits in a pocket behind the barrier and slides out across a marked rail field (a floor rail with hazard-striped end zones) onto the edge of the road: it creeps out over the
    shoulder while the beacon lights (1.36 s, nothing solid), then crawls on for 2 s (a walking pace for a kart at 17 m/s: you SEE it coming and choose), stands for half a second and crawls back (2.4 s). One slider guards the INSIDE of
    the bend (the line a driver wants), the next one the OUTSIDE (where the bend throws him), half a cycle apart: the container slalom of the lap. A container is 2.4 m deep along the road, so it is a stopper you pass in front of
    or behind (timing), not a wall you wait out like the Shutters' leaf, and it never covers more than a third of the road. Solid like the press (a contact, never a stop of the race); the AI reads its reach through the shared `hazard_lane`.

  DECK RIVETS (H4, `grate` with `cue='rivets'`, Sprint 6 R02-T12, THE FINALE: the long left bend that leads onto the start-finish straight, 20 m/s, one field on the OUTSIDE at the entry of the bend and one at its exit, half a
    cycle apart): riveted steel deck plates with crimson edge lines, laid across the outer 6 m of the road like the expansion joints of the finale's deck: five seams in a row, 9 m long. They are the one hazard of the lap that
    is always on show (the seams lie flush in the deck, nothing hides under the road), and they bite only while they are live: a 12-beat cycle (the fastest of the lap), a 3-beat warning in which the red outline pulses, then the seams stand up out
    of the deck for about 1.5 s. Not solid and never a hit: it taxes the DRIFT, not the speed. A grounded kart on a live seam field has 85 % of its grip (the drift slides looser), 88 % of its steering and only 30 % of its
    drift charge (a drift across the seams builds no mini-turbo for the straight) while traction and top speed are untouched (the Gravel field is the other way round: a drag, grip and traction, no charge). The inside of
    the bend, the racing line, is clean: the seams punish the wide entry that a driver takes to swing in, and the wide exit that he takes to carry the boost onto the straight.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the nozzle plate, the gas rack and the blinking
beacon. The visuals sample the same race clock as the gameplay (environment/life.lua). Painted footprints come from tools/blender/circuit_masonry.hazard_marks (palette.masonry = 'steel').
Colour language of the lap: red-orange = danger (the footprints, the flames, the risky ramp), yellow and black = a warning or a shortcut, blue = the safe ramp.
"""
from layout_features import at
from layout_life import entry
from layout_props import SIZE, turn_at

BEAT = 60.0 / 176
SIZE.update({'iron-flame-grate': (4.6, 5.2), 'iron-pyro-rack': (3.1, 1.9), 'razor-beacon': (.8, .8), 'razor-shutter-gantry': (2.8, 20.9)})   # gantry: origin at the barrier line, beam from 8.8 m behind to 11.2 m in front of it (R02-T09 follow-up: it spans the 9 m leaf)

JET = dict(kind='burst', cue='flame', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=.85, retract=.45, creep=.9, length=6.0, penalty=.85, push=3.0)
REACH = 7.0
SHUTTER = dict(kind='gate', period=round(16 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.30, extended=1.50, retract=.60, creep=2.0, length=1.0, reach=9.0)   # 16 beats = 5.45 s, closed about 2.3 s; the leaf reaches 9 m from the wall, 42 % of the asphalt (R02-T09 follow-up: the first 7 m version stayed clear of the racing line); creep 2 m stays over the shoulder
SHUTTER_AFTER = (36.0, 84.0)   # metres after the rejoin of the Cutline Alley (mark `cutline_exit`): nodes 314 and 324, 47 m apart; the gate 21 is at 328. The interval recovery point of gate 20 (+40 m, node 317) lies between their respawn windows
SHUTTER_SIDES = (1, -1)
SHUTTER_OFFSETS = (0.0, 8 * BEAT)        # strictly alternating: a leaf is out about 2.3 s of 5.45 s, so the two are never out together (each one covers more than the middle: both out would be a full closure)
# Gravel & Dust (R02-T10): sixteen beats like the shutters (the lap's rhythm), a 4-beat warning; the second field runs half a cycle behind the first (8 beats = 2.7 s, a kart at 25 m/s needs 1.9 s between them)
GRAVEL = dict(kind='grate', cue='gravel', period=round(16 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=.30, extended=1.30, retract=.45, creep=0.0, solid=.7, length=12.0,
              reach=6.0, grip=.72, traction=.80, steer=1.0, lat=9.0, speed=.93, charge=1.0)
GRAVEL_AFTER = (95.0, 165.0)   # metres after the mark `bridge_top` (node 98): the exits of the two bends of the S, nodes 116 and 129 (the gates 112 and 126 and their recovery points stay outside the footprints: tests/razorline_circuit.lua)
GRAVEL_OFFSETS = (0.0, 8 * BEAT)
# Cargo Sliders (R02-T11): the slowest, longest cycle of the lap (28 beats = 9.5 s, the container is out about 4.5 s of it: crawl in 2.0 s, stand 0.5 s, crawl back 2.4 s, never faster than 4.5 m/s), a 4-beat warning in which it only creeps over the shoulder
SLIDER = dict(kind='gate', period=round(28 * BEAT, 3), telegraph=round(4 * BEAT, 3), strike=2.0, extended=.5, retract=2.4, creep=1.8, length=2.4)
SLIDER_SCALE = 1.15            # razor-cargo-slider 2.86 x 1.48 x 2.12 m and razor-slider-track 9.0 x 0.1 x 2.8 m at 1.15: a 3.3 x 1.7 x 2.4 m container on a 10.35 m rail, its travel (6.0 x 1.15 = 6.9 m) is the reach
SLIDER_REACH = round(6.0 * SLIDER_SCALE, 3)
SLIDER_AFTER = (54.0, 96.0)    # metres after the mark `cut_entry` (node 221): the middle of the long left bend of the Driftwall, 19 nodes behind the last press (214, as far as the Core Pit rows are from each other)
SLIDER_OFFSETS = (0.0, 14 * BEAT)      # half a cycle apart: while one container crawls out the other one crawls back
SLIDER_LEAD = 24.0             # the beacon stands this far before the container (1.36 s of warning are 23 m at 17 m/s)
# Deck Rivets (R02-T12): twelve beats (the fastest cycle of the lap), a 3-beat warning; the second field runs half a cycle behind the first. `charge` .3: a drift across the seams builds almost no mini-turbo
RIVETS = dict(kind='grate', cue='rivets', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=1.10, retract=.35, creep=0.0, solid=.7, length=9.0,
              reach=6.0, grip=.85, traction=1.0, steer=.88, speed=1.0, charge=.30)
RIVETS_AFTER = (23.0, 48.0)    # metres after the mark `finale_chicane` (node 360): the entry and the exit of the long left bend onto the start-finish straight
RIVETS_OFFSETS = (0.0, 6 * BEAT)
LINKS = (40.0, 115.0)          # metres after the first Knife Alley mark: the two short links between the flicks (nodes 46 and 61, four nodes from the gates 42 and 57)
OFFSETS = (0.0, 6 * BEAT)      # the second jet burns half a cycle later

# hardware measured from the modules (assets/blender/metal/README.md, "Iron Chorus gameplay kit"; the plate and the rack are shared)
NOZZLE_TOP = .23               # height of the nozzle caps of iron-flame-grate above the road (floor nozzles, nothing a kart can hit): the flame starts there
RACK_GAP = 4.1                 # the gas rack stands this far outside the barrier face (the Placer keeps filler props 1.3 m + the shoulder clear of the asphalt edge)
FLAME_SCALE = .65              # flame-riot is 7.4 m tall: the column is 4.8 m, with the bright core inside it


def wall(ctx, node):
    """Metres from the middle of the road to the inner face of its barrier (where the hazards' reach is measured from)."""
    n = ctx.nodes[node - 1]
    return n.get('width', ctx.meta['width']) / 2 + n.get('shoulder', ctx.meta['shoulder']) - .25


def sites(ctx):
    """Nodes of the jets, found by marks and metres so retuning the lap moves them: the straightest node of each link, and the side that the following left bend turns toward (+1: right)."""
    out = []
    for k, metres in enumerate(LINKS):
        centre = ctx.node_after(ctx.marks['alley_start'], metres)
        node = min(range(centre - 2, centre + 3), key=lambda i: abs(turn_at(ctx.nodes, i)))
        nxt = turn_at(ctx.nodes, node + 3)                                       # the bend that follows the link
        inside = 1 if nxt > 0 else -1
        out.append((node, inside if k == 0 else -inside))
    return out


def hazards(ctx):
    out = [dict(id=f'alley_jet_{k + 1}', node=node, side=side, offset=round(OFFSETS[k], 3), reach=REACH, **JET) for k, (node, side) in enumerate(sites(ctx))]
    for k, metres in enumerate(SHUTTER_AFTER):
        out.append(dict(id=f'razor_shutter_{k + 1}', node=ctx.node_after(ctx.marks['cutline_exit'], metres), side=SHUTTER_SIDES[k], offset=round(SHUTTER_OFFSETS[k], 3), **SHUTTER))
    for k, metres in enumerate(GRAVEL_AFTER):
        node = ctx.node_after(ctx.marks['bridge_top'], metres)
        bend = sum(turn_at(ctx.nodes, i) for i in range(node - 3, node + 4))         # > 0: the bend turns toward +lateral, so the outside is the other side
        out.append(dict(id=f'gravel_dust_{k + 1}', node=node, side=-1 if bend > 0 else 1, offset=round(GRAVEL_OFFSETS[k], 3), **GRAVEL))
    for k, metres in enumerate(RIVETS_AFTER):
        node = ctx.node_after(ctx.marks['finale_chicane'], metres)
        bend = sum(turn_at(ctx.nodes, i) for i in range(node - 3, node + 4))         # > 0: the bend turns toward +lateral, so the outside is the other side
        out.append(dict(id=f'deck_rivets_{k + 1}', node=node, side=-1 if bend > 0 else 1, offset=round(RIVETS_OFFSETS[k], 3), **RIVETS))
    for k, metres in enumerate(SLIDER_AFTER):
        node = ctx.node_after(ctx.marks['cut_entry'], metres)
        bend = sum(turn_at(ctx.nodes, i) for i in range(node - 5, node + 6))          # > 0: the long bend turns toward +lateral (left): its inside is +1
        inside = 1 if bend > 0 else -1
        out.append(dict(id=f'cargo_slider_{k + 1}', node=node, side=inside if k == 0 else -inside, offset=round(SLIDER_OFFSETS[k], 3), reach=SLIDER_REACH, **SLIDER))
    return out


def beacon(ctx, h, y, out):
    """A blinking beacon post just behind the barrier, 8 m ahead of the footprint: it lights while the hazard telegraphs and while it is live. One per hazard (the race collection has a budget of
    256 model components, tools/asset_import/presentation_assets.py), the cheapest of the telegraphs (beacon, painted field, the pilot flame of the column)."""
    x, z, heading = at(ctx.nodes, h['node'], -(h['length'] / 2 + 8.0), h['side'] * (wall(ctx, h['node']) + .8))
    out.append(entry(f"{h['id']}_beacon", 'razor-beacon', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


PANEL_WIDTH = 5.0              # razor-shutter (the A07 kit leaf, GLB untouched): 5.0 x 2.8 x 0.38, origin at the foot of its middle
SHUTTER_LEAD = 16.0            # the beacon of a shutter stands this far before it (0.6 s of warning at 27 m/s is 16 m; the whole telegraph is 1.36 s)
SHUTTER_BEACON_SCALE = 2.2


def dress_shutter(P, ctx, h, life):
    """Hardware of one Razorline Shutter: the cantilever gantry (a landmark behind the barrier), the leaf in its pocket (a life entry that slides on the hazard's own clock, its travel and its reach are
    the same number) and the beacon. The leaf is scaled to the reach, so closed it fills the footprint exactly and parked it lies behind the barrier line."""
    node, side, ident, reach = h['node'], h['side'], h['id'], h['reach']
    y = round(P.node_y(node), 3) if P.elev else 0
    w = wall(ctx, node)
    if not P.at_node(f'{ident}_gantry', 'razor-shutter-gantry', node, side * w, face='road', spans=True):
        raise RuntimeError(f'{ident}: the gantry has no room')
    x, z, heading = at(ctx.nodes, node, 0, side * (w + reach / 2))                       # the leaf parked: its width lies beyond the wall line
    life.append(entry(ident + '_leaf', 'razor-shutter', x, y, z, heading, scale=round(reach / PANEL_WIDTH, 4),
                      environment_animation=dict(type='timed', hazard=ident, axis='x', sign=-side, travel=reach)))
    bx, bz, bheading = at(ctx.nodes, node, -SHUTTER_LEAD, side * (w + .8))
    life.append(entry(f'{ident}_beacon', 'razor-beacon', bx, y, bz, bheading, scale=SHUTTER_BEACON_SCALE,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


RAIL_SINK = .06                # razor-slider-track is 0.1 m thick: its top lies 4 cm over the deck (it reads as a rail, a kart does not feel it: nothing here has a collider)
CARGO_FOOT = .06               # razor-cargo-slider stands on the rail floor (README, kit y offsets)


def dress_slider(P, ctx, h, life):
    """Hardware of one Cargo Slider from the A07 kit, GLBs untouched: the floor rail (razor-slider-track, the marked side field, static, 10.35 m across the road with hazard-striped end zones) and the cargo
    container on it (razor-cargo-slider, a life entry that slides on the hazard's own clock: parked behind the barrier line, its travel is the reach). Both are scaled by SLIDER_SCALE. One beacon each."""
    node, side, ident, k = h['node'], h['side'], h['id'], SLIDER_SCALE
    y = round(P.node_y(node), 3) if P.elev else 0
    w = wall(ctx, node)
    park = w + 1.43 * k                                                              # container centre parked: its inner edge on the barrier line
    x, z, heading = at(ctx.nodes, node, 0, side * (park - 3.0 * k))                  # the rail's middle: the container travels from -3 k to +3 k on it
    life.append(entry(f'{ident}_rail', 'razor-slider-track', x, round(y - RAIL_SINK, 3), z, heading, scale=k))
    x, z, heading = at(ctx.nodes, node, 0, side * park)
    life.append(entry(f'{ident}_cargo', 'razor-cargo-slider', x, round(y - RAIL_SINK + CARGO_FOOT * k, 3), z, heading, scale=k,
                      environment_animation=dict(type='timed', hazard=ident, axis='x', sign=-side, travel=h['reach'])))
    there = ctx.node_before(node, h['length'] / 2 + SLIDER_LEAD)
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) - .5))
    life.append(entry(f'{ident}_beacon', 'razor-beacon', bx, round(P.node_y(there), 3), bz, bheading, scale=SHUTTER_BEACON_SCALE,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


RIVET_SCALE = .6               # razor-deck-rivets is 10 x 0.1 x 1.6 m (x across the road): at .6 one strip is 6 m across (= `reach`) and 0.96 m along, five of them 1.8 m apart make the 9 m
RIVET_STRIPS = 5
RIVET_SINK = .05               # the strip lies inlaid, its top 1 cm over the deck, and stands up by RIVET_RISE while the field is live
RIVET_RISE = .07
RIVET_WARN = .095              # razor-deck-rivets-warn lies over the raised strips
RIVET_LEAD = 22.0              # the first beacon stands this far before its field (1.0 s of warning is 20 m at 20 m/s)
RIVET_LEAD_NEAR = 6.0          # the second field starts only 14 m after the first ends: its beacon stands in that gap, 6 m before ITS field, so that it is never read as the warning of the first one


def dress_rivets(P, ctx, h, life):
    """Deck Rivets from the A07 kit, GLBs untouched: RIVET_STRIPS seam strips (razor-deck-rivets, a life entry that lies flush in the deck through the cooldown and stands up on the hazard's own clock) and their
    red outlines (razor-deck-rivets-warn, `shadow`: grows while the field warns; `lamp` + `glow`: a red pulse while it warns, full glow while it is live) cover exactly the footprint the grip window uses
    (`reach` from the barrier face, `length` along the road). One beacon each, on the shoulder."""
    node, side, ident, half = h['node'], h['side'], h['id'], h['length'] / 2
    pitch = h['length'] / RIVET_STRIPS
    y = round(P.node_y(node), 3) if P.elev else 0
    for row in range(RIVET_STRIPS):
        along = -half + (row + .5) * pitch
        x, z, heading = at(ctx.nodes, node, along, side * (wall(ctx, node) - h['reach'] / 2))
        life.append(entry(f'{ident}_seam_{row + 1}', 'razor-deck-rivets', x, round(y - RIVET_SINK, 3), z, heading, scale=RIVET_SCALE,
                          environment_animation=dict(type='timed', hazard=ident, axis='y', sign=1, travel=RIVET_RISE)))
        life.append(entry(f'{ident}_warn_{row + 1}', 'razor-deck-rivets-warn', x, round(y + RIVET_WARN, 3), z, heading, scale=RIVET_SCALE, unlit=True,
                          environment_animation=dict(type='timed', hazard=ident, shadow=True, fixed=True, lamp=True, glow=True)))
    there = ctx.node_before(node, half + (RIVET_LEAD if ident.endswith('_1') else RIVET_LEAD_NEAR))
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) - .5))
    life.append(entry(f'{ident}_beacon', 'razor-beacon', bx, round(P.node_y(there), 3), bz, bheading, scale=SHUTTER_BEACON_SCALE,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


SLAB_SCALE = .75               # razor-gravel-patch is 8 x 4 m (x across the road, z along it): at .75 one slab is 6 m across (= `reach`) and 3 m along, four of them make the 12 m
SLAB_ROWS = 4
SLAB_SINK = .30                # the slab lies this far under the road while the deck is clean (its top 6 cm, the stones 20 cm, so it is hidden) and surges up by the same distance
WARN_UP = .07                  # razor-gravel-warn lies above the slab (README, kit y offsets)
GRAVEL_LEAD = 14.0             # the beacon stands this far before the field (1.36 s of warning are 34 m at 25 m/s)


def dress_gravel(P, ctx, h, life):
    """Gravel & Dust from the A07 kit: SLAB_ROWS slabs (razor-gravel-patch, GLB untouched, a life entry that sinks under the road through the cooldown and rises on the hazard's own clock) and
    their amber outlines (razor-gravel-warn, emissive, `shadow`: it grows while the field warns and stays while it lies there; `lamp` + `glow`: a dull red pulse while it warns, full amber
    live) cover exactly the footprint the grip window uses (`reach` from the barrier face, `length` along the road). The deck of the bridge is level there. One beacon each, on the shoulder."""
    node, side, ident, half = h['node'], h['side'], h['id'], h['length'] / 2
    tile = h['length'] / SLAB_ROWS
    y = round(P.node_y(node), 3)
    for row in range(SLAB_ROWS):
        along = -half + (row + .5) * tile
        x, z, heading = at(ctx.nodes, node, along, side * (wall(ctx, node) - h['reach'] / 2))
        life.append(entry(f'{ident}_slab_{row + 1}', 'razor-gravel-patch', x, round(y - SLAB_SINK, 3), z, heading, scale=SLAB_SCALE,
                          environment_animation=dict(type='timed', hazard=ident, axis='y', sign=1, travel=SLAB_SINK)))
        life.append(entry(f'{ident}_warn_{row + 1}', 'razor-gravel-warn', x, round(y + WARN_UP * SLAB_SCALE, 3), z, heading, scale=SLAB_SCALE, unlit=True,
                          environment_animation=dict(type='timed', hazard=ident, shadow=True, fixed=True, lamp=True, glow=True)))
    there = ctx.node_before(node, half + GRAVEL_LEAD)
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) - .5))
    life.append(entry(f'{ident}_beacon', 'razor-beacon', bx, round(P.node_y(there), 3), bz, bheading, scale=SHUTTER_BEACON_SCALE,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every jet: the static plate and rack through the Placer, the flame and the beacon as life entries (returned)."""
    life = []
    for h in track_hazards:
        if h['kind'] == 'gate':
            (dress_slider if h['id'].startswith('cargo_slider') else dress_shutter)(P, ctx, h, life)
            continue
        if h['kind'] == 'grate':
            (dress_rivets if h.get('cue') == 'rivets' else dress_gravel)(P, ctx, h, life)
            continue
        node, side, ident = h['node'], h['side'], h['id']
        y = round(P.node_y(node), 3) if P.elev else 0
        w = wall(ctx, node)
        middle = w - h['reach'] / 2
        x, z, _ = at(ctx.nodes, node, 0, side * middle)
        if not P.at_node(f'{ident}_grate', 'iron-flame-grate', node, side * middle, face='road', spans=True):
            raise RuntimeError(f'{ident}: the nozzle plate has no room')
        if not P.at_node(f'{ident}_rack', 'iron-pyro-rack', node, side * (w + RACK_GAP), face='road'):
            raise RuntimeError(f'{ident}: the gas rack has no room behind the barrier')
        # the flame: the outer tongues and the bright core inside it, both stretched with the hazard's extension (a pilot flame while it telegraphs)
        life.append(entry(ident + '_flame', 'flame-riot', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=FLAME_SCALE, unlit=True,
                          environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
        life.append(entry(ident + '_core', 'flame-riot-core', x, round(y + NOZZLE_TOP, 3), z, 0.0, scale=round(FLAME_SCALE * 1.05, 3), unlit=True,
                          environment_animation=dict(type='timed', hazard=ident, grow=True, up=True, min=.001, travel=1.0)))
        beacon(ctx, h, y, life)
    return life
