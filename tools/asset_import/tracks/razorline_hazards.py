"""RAZORLINE RIOT hazards beside the six Core Pit presses: the riot pyro of Knife Alley. The lap stays a race, not an obstacle course: two characteristic mechanisms
(the presses of the Core Pit and these jets), every cycle a whole number of beats of the 176 BPM grid (one beat is 0.341 s), each announced before it moves and always with a wide free lane.

  RIOT PYRO (`burst`, cue `flame`, KNIFE ALLEY, the two short links between the flicks, one on the INSIDE of the following left bend, one on its OUTSIDE, half a cycle apart): a floor nozzle plate
    with a hazard-striped frame sits in the edge of the road and is fed by a gas rack behind the barrier. A pilot flame, the beacon and the painted footprint announce it for a second, then a
    column of fire stands on the plate for about a second. Not solid: a hit costs 15 % of the speed and kicks the kart 3 m/s toward the middle of the road. The first jet guards the apex of
    the next flick (cutting it is the risk), the second one stands on the line a driver takes into the flick (the answer is the late apex that the alley asks for anyway).

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the hardware here is what you read from the road: the nozzle plate, the gas rack and the blinking
beacon. The visuals sample the same race clock as the gameplay (environment/life.lua). Painted footprints come from tools/blender/circuit_masonry.hazard_marks (palette.masonry = 'steel').
Colour language of the lap: red-orange = danger (the footprints, the flames, the risky ramp), yellow and black = a warning or a shortcut, blue = the safe ramp.
"""
from layout_features import at
from layout_life import entry
from layout_props import SIZE

BEAT = 60.0 / 176
SIZE.update({'iron-flame-grate': (4.6, 5.2), 'iron-pyro-rack': (3.1, 1.9), 'razor-beacon': (.8, .8)})

JET = dict(kind='burst', cue='flame', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.25, extended=.85, retract=.45, creep=.9, length=6.0, penalty=.85, push=3.0)
REACH = 7.0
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
    from layout_props import turn_at
    out = []
    for k, metres in enumerate(LINKS):
        centre = ctx.node_after(ctx.marks['alley_start'], metres)
        node = min(range(centre - 2, centre + 3), key=lambda i: abs(turn_at(ctx.nodes, i)))
        nxt = turn_at(ctx.nodes, node + 3)                                       # the bend that follows the link
        inside = 1 if nxt > 0 else -1
        out.append((node, inside if k == 0 else -inside))
    return out


def hazards(ctx):
    return [dict(id=f'alley_jet_{k + 1}', node=node, side=side, offset=round(OFFSETS[k], 3), reach=REACH, **JET) for k, (node, side) in enumerate(sites(ctx))]


def beacon(ctx, h, y, out):
    """A blinking beacon post just behind the barrier, 8 m ahead of the footprint: it lights while the hazard telegraphs and while it is live. One per hazard (the race collection has a budget of
    256 model components, tools/asset_import/presentation_assets.py), the cheapest of the telegraphs (beacon, painted field, the pilot flame of the column)."""
    x, z, heading = at(ctx.nodes, h['node'], -(h['length'] / 2 + 8.0), h['side'] * (wall(ctx, h['node']) + .8))
    out.append(entry(f"{h['id']}_beacon", 'razor-beacon', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every jet: the static plate and rack through the Placer, the flame and the beacon as life entries (returned)."""
    life = []
    for h in track_hazards:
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
