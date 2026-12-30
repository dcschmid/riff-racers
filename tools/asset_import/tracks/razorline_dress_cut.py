"""CATWALK CUT dressing (Polish 3): the hero structure of the risk shortcut, placed from the route's own numbers (razorline_cut.CUT).

From the fork: the SHORTCUT gate gantry, two climb modules, the ramp with the hydraulic trestles, THE GAP over a machinery pit (a walled
bay with a slag channel, wrecked conveyors and a collapsed press) crossed by a crane gantry with hanging loads, the landing platform with
its torn rim and the two descent modules. Everything is a Blender-modelled kit module (assets/blender/metal/razor-cut-*.blend) that sits
on top of the generated route deck (the generic deck stays the physics surface; kit plates lie 4 cm above it). Where the deck still lies on the road (the mouth, the last metres of
the merge) there is no kit plate at all: the road is painted (circuit_masonry.fork_marks) and the deck starts where it leaves the asphalt.

Orientation: the climb/landing/ramp modules are modelled with the travel direction as glTF +Z, so yaw = chord heading; the gate faces the
oncoming racers (heading + pi) and the descent modules are the climb turned 180 degrees (their low end then points down the route). Collision: the pit walls only (decoration
carries none), so a kart that falls short stays in the bay until the shared off-road watchdog recovers it.
"""
import math
from layout_props import SIZE
from tracks import razorline_cut as cut

SIZE.update({'razor-cut-gate': (12.5, 3.0), 'razor-cut-ramp': (5.3, 8.6), 'razor-cut-climb': (6.0, 11.2), 'razor-cut-landing': (6.0, 13.4),
             'razor-cut-pit': (14.2, 24.1), 'razor-cut-crane': (21.0, 2.6), 'razor-riot-gap': (7.7, 14.8)})
LIFT = .04                  # kit plates sit this far above the generated deck (no z-fighting)
GATE_SIDE = 11.5            # lateral offset of the gate mast: 6 m outside the road edge, beyond the barrier line and the mouth flare
GATE_STRETCH = 1.35         # the gate arm is stretched (10.4 m x 1.35) so it reaches over the flared mouth from there
PIT_SQUASH = .875           # the pit module (24.1 m) is squeezed to the gap (22 m) minus the trestles of the ramp and the landing
PIT_HALF = 6.5              # lateral position of the pit side walls
STACKS = ((-5.8, 5.45), (5.8, 5.45))      # flame stacks of the pit (lateral, height) at its far end
# RIOT GAP (R02-T07): the abutment under the landing platform (collider and visual 6 x 2.4 x 1.2 m), its face `recess` m beyond the pit's end wall, 1.4 m inside the deck. Without it a kart at
# 16-16.7 m/s cleared the 1.8 m pit wall and drove on UNDER the 3 m platform. A kart that lands the jump is already up on the deck before its collision sphere can reach the face, so the
# block can never touch a good jump. A block at the pit wall did: any contact costs speed (controller.contact), and the 17 m/s arc runs 0.4 m above the 16.6 m/s one
ABUTMENT = dict(width=6.0, height=2.4, recess=2.36, depth=1.2)
FLAME = .55                 # their flames: tall enough to read over the pit, small enough to leave the landing in view
PIT_FLAME = .5              # flames in the channel stay below the deck (the tongues are 3.7 m tall, the kart passes 3 m up)


def dress_cut(P, ctx):
    c = cut.CUT
    _, _, heading, length = cut.chord(ctx)

    def put(base, asset, s, lateral=0.0, y=0.0, yaw=None, scale=None, boxes=None):
        x, z, _ = cut.frame(ctx, s, lateral)
        return P.put(base, asset, x, z, heading if yaw is None else yaw, y=round(y, 3), scale=scale, boxes=boxes, spans=True)

    # footprint claims: random scenery (containers, scaffolds, plazas) keeps out of the cut's corridor and its pit/crane
    for s in range(0, int(length) + 1, 8):
        x, z, _ = cut.frame(ctx, s)
        P.occupied.append((x, z, 13.0 if c['ramp'][0] - 2 <= s <= c['platform'][1] + 8 else 8.0))
    # No aprons: the generated deck (circuit_masonry.gallery: kerbs, glow lines, steel plate) is the floor where the route has left the road, and where it still lies on the asphalt the road is painted
    # instead (circuit_masonry.fork_marks). The old kit plates lay on top of both and doubled every kerb.
    # entrance: the gate gantry stands outside the mouth flare, its arm reaches over the deck and turns its face to the oncoming racers
    put('cut_gate', 'razor-cut-gate', c['gate'], GATE_SIDE, yaw=heading + math.pi, scale=[GATE_STRETCH, 1.0, 1.0])
    # the climb: two modules (rise 1.5 m each, built 11 m long) squeezed to the stretch; origin = module centre at the deck height of its low end
    lo, hi = c['climb']
    step = (hi - lo) / 2
    for k in range(2):
        s0 = lo + k * step
        put('cut_climb', 'razor-cut-climb', s0 + step / 2, y=cut.deck_y(ctx, s0) + LIFT, scale=[1.0, 1.0, round(step / 11.0, 4)])
    # the risk ramp (ground origin; deck level 3.0 is built in) and the lip at its nose
    put('cut_ramp', 'razor-cut-ramp', sum(c['ramp']) / 2)
    # the pit under the gap, walled so a short jump ends in the bay (the ground collider underneath is the terrain)
    gap_mid = sum(c['gap']) / 2
    half = 12.05 * PIT_SQUASH - .5
    boxes = [dict(id='wall_l', position=dict(x=-PIT_HALF, y=.9, z=0), size=[1.0, 1.8, round(2 * half, 2)]),
             dict(id='wall_r', position=dict(x=PIT_HALF, y=.9, z=0), size=[1.0, 1.8, round(2 * half, 2)]),
             dict(id='end_near', position=dict(x=0, y=.9, z=round(-half, 2)), size=[round(2 * PIT_HALF - 1.0, 2), 1.8, 1.0]),
             dict(id='end_far', position=dict(x=0, y=.9, z=round(half, 2)), size=[round(2 * PIT_HALF - 1.0, 2), 1.8, 1.0])]
    put('cut_pit', 'razor-cut-pit', gap_mid, scale=[1.0, 1.0, PIT_SQUASH], boxes=boxes)
    for lateral, height in STACKS:
        x, z, _ = cut.frame(ctx, gap_mid + 10.8 * PIT_SQUASH, lateral)
        P.flames.append((x, height, z, FLAME, True))
        P.embers.append((x, height, z, FLAME))
    for ds, lateral in ((-7.0, -1.2), (-2.5, 1.2), (2.5, -1.2), (7.0, 1.2)):          # fire in the slag channel: the glow under the gap that sells the risk
        x, z, _ = cut.frame(ctx, gap_mid + ds, lateral)
        P.flames.append((x, .3, z, PIT_FLAME, True))
        P.embers.append((x, .3, z, PIT_FLAME))
    # the crane gantry straddles the gap beside the flight path (towers 9.2 m off the centre line, the beam 17 m up)
    put('cut_crane', 'razor-cut-crane', gap_mid)
    # the RIOT GAP module: placed at the pit's end wall (z 0), the abutment under the platform behind it and the name board hung from the crane (11 m before it, 13.2 m up: above the chase camera, which reaches 11.7 m over the gap)
    a = ABUTMENT
    face = [dict(id='face', position=dict(x=0, y=a['height'] / 2, z=a['recess'] + a['depth'] / 2), size=[a['width'], a['height'], a['depth']])]
    put('cut_riot_gap', 'razor-riot-gap', gap_mid + half, boxes=face)
    # the landing platform and the descent (the climb turned around: low end ahead)
    put('cut_landing', 'razor-cut-landing', sum(c['platform']) / 2, y=LIFT)
    start = c['platform'][1]
    step = c['descent'] / 2
    for k in range(2):
        s0 = start + k * step
        put('cut_descent', 'razor-cut-climb', s0 + step / 2, y=cut.deck_y(ctx, s0 + step) + LIFT, yaw=heading + math.pi, scale=[1.0, 1.0, round(step / 11.0, 4)])


def light_pools(ctx):
    """Hazard light of the shortcut: hot orange at the gate, the ramp, over the pit and on the landing (the safe loop keeps the neutral light)."""
    c = cut.CUT
    gap_mid = sum(c['gap']) / 2
    out = []
    for s, y, radius, intensity, energy in ((c['gate'] + 2, 5.5, 15, 2.3, .5), (c['ramp'][0] - 2, c['deck'] + 3.0, 14, 2.3, .55),
                                            (gap_mid, 6.0, 20, 2.6, .6), (sum(c['platform']) / 2, c['deck'] + 3.0, 14, 2.1, .5)):
        x, z, _ = cut.frame(ctx, s)
        out.append(dict(position=[round(x, 2), round(y, 2), round(z, 2)], color=[1, .40, .13], radius=radius, intensity=intensity,
                        priority=2.8, music=dict(energy=energy, pulse=.3)))
    return out
