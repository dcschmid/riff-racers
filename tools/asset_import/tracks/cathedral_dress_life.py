"""CATHEDRAL CIRCUIT world life: what moves at the edge of the road and in the distance, beyond flags, flames and the crowd bob of the earlier passes.

  lanterns   hang from the bell portal and sway on their chains (a sweep about the chain, speed and phase differ per lantern)
  bats       a small flock circles the spire of the Bell Tower and the head of the guardian statue (one rotate entry each; thinned by the quality tier like the other deco)
  smoke      thin plumes rise from the burning ruins in the infields (the particle effect of fx.lua)
  water      the flooded yards and the reflecting pool breathe: a slow pulse of brightness, so the moon seems to move on them
  crowd      the terraces are no longer all the same bob: some jump, some rock from side to side, the rest bob on the beat; the jumpers jump higher when a kart comes by (`cheer`)
  stands     the grandstands of the start / finish straight carry their people as animated life entries (the structure stays baked); flames flare as a kart passes
  jump gates a ruined arch spans the plateau in front of both jumps (placed here, as it belongs to the approach)

Everything is a life entry or a landmark placed from the lap (node frames, marks), never by hand.
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE

WATER = ('cath-water-a', 'cath-water-b')
SIZE.update({'cath-bat-flock': (19, 19), 'cath-lantern-hang': (1.1, 1.1)})


def lanterns(P, ctx, hazards):
    """Four lanterns under the beam of the bell portal, either side of the pendulum, each on its own chain length and sway."""
    out = []
    for h in hazards:
        if h.get('kind') != 'swing':
            continue
        y = P.node_y(h['node']) + 10.0
        for k, lateral in enumerate((-10.5, -7.2, 8.4, 10.8)):
            x, z, heading = at(ctx.nodes, h['node'], 0, lateral)
            out.append(entry(f'lantern_{k}', 'cath-lantern-hang', x, round(y, 3), z, heading,
                             environment_animation=dict(type='sweep', axis='x' if k % 2 == 0 else 'z', amplitude=round(.10 + .03 * (k % 3), 3),
                                                        speed=round(.30 + .07 * k, 3), phase=round((k * .29) % 1, 3))))
    return out


def bats(P):
    """One flock around the tip of the Bell Tower and one around the guardian: a rotate entry on a ring of seven bats, slow and in opposite senses."""
    out = []
    for name, base, height, speed in (('bell_tower', 'tower', 52.0, .45), ('apse_statue', 'statue', 47.0, -.38)):
        item = next((i for i in P.items if i['id'].startswith(name)), None)
        if item is None:
            continue
        p = item['position']
        out.append(entry(f'bats_{base}', 'cath-bat-flock', p['x'], round(p['y'] + height, 3), p['z'], 0.0,
                         environment_animation=dict(type='rotate', axis='y', speed=speed, phase=0.0)))
    return out


def smoke(P, ctx):
    """Plumes from the ruins: beside the north transept, in the south transept's halls, over the ruined gallery and at the east flank (a few hundred metres apart, so one is nearly always in view)."""
    m = ctx.marks
    out = []
    for k, (mark, meters, lateral) in enumerate((('nave_end', 60.0, 38.0), ('apse_end', 70.0, -34.0), ('cloister_exit', 90.0, 40.0), ('gallery_exit', 40.0, -36.0), ('gap_end', 60.0, 40.0), ('jump_landing', 30.0, 36.0))):
        node = ctx.node_after(m[mark], meters)
        x, z, _ = at(ctx.nodes, node, 0, lateral)
        out.append(entry(f'smoke_{k}', 'smoke-plume', x, round(P.node_y(node) if P.elev else 0, 3), z, 0.0))
    return out


def water(P):
    """Turn the water landmarks into life entries with a slow pulse (the entries leave the baked chunks)."""
    out, keep = [], []
    for item in P.items:
        if item['asset'].rsplit('/', 1)[-1][:-4] in WATER:
            p = item['position']
            k = len(out)
            out.append(entry(f'water_{k}', item['asset'].rsplit('/', 1)[-1][:-4], p['x'], p['y'], p['z'], item['yaw'],
                             environment_animation=dict(type='pulse', speed=round(.16 + .04 * (k % 3), 3), min=.8, max=1.0, phase=round(k * .31 % 1, 3))))
        else:
            keep.append(item)
    P.items[:] = keep
    return out


def pit_crew(P):
    """The mechanics of the pit bays (`cath-pit-crew-a`, one per bay) turn to watch the karts: they leave the baked chunks and become sweep entries about their own axis, each with its
    own speed and phase. The second crew figure of every bay stays static (a model per life entry is the budget)."""
    out, keep = [], []
    for item in P.items:
        if item['asset'].endswith('cath-pit-crew-a.glb'):
            p = item['position']
            k = len(out)
            out.append(entry(item['id'], 'cath-pit-crew-a', p['x'], p['y'], p['z'], item['yaw'],
                             environment_animation=dict(type='sweep', axis='y', amplitude=round(.5 + .08 * (k % 3), 3), speed=round(.26 + .05 * (k % 4), 3), phase=round((k * .23) % 1, 3))))
        else:
            keep.append(item)
    P.items[:] = keep
    return out


LANDING_MARK = {'perfect': 'cath-landing-perfect', 'clean': 'cath-landing-clean'}      # 22 m long models (the zones of the Ruin Gap are 22 m); the width stays inside the zone and the deck


def landing_marks(P, ramps):
    """Sprint 6 C03-T07 (Ruin Gap) and C03-T08 (Bell Tower Jump): the landing zones of a twin ramp, painted on the deck. The generic strips of `circuit_features.landing_strips` stand at a fixed 5 cm over the ground and so lie 15 m
    (Ruin Gap, deck 15.4 m) or 9.8 m (Bell Tower Jump, deck 9.8 m) below these raised roads; these are scenery models (no collision box) at the road height, centred on each zone: a dark plate with a candle-gold frame and five
    forward chevrons for the perfect zone (boost), two cold-silver lines and corner brackets for the clean one."""
    nodes = P.nodes
    for z in P.track.get('landing_zones', []):
        if z['ramp'] not in ramps:
            continue
        centre, node, run = (z['start'] + z['finish']) / 2, z['node'], 0.0
        while True:                                   # the node whose segment holds the centre of the zone (the road is straight and flat there: tests/test_vault_leap.py)
            a, b = nodes[(node - 1) % len(nodes)], nodes[node % len(nodes)]
            seg = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
            if run + seg > centre:
                break
            run, node = run + seg, node % len(nodes) + 1
        half = a.get('width', 12) / 2 - .1             # a zone can reach past the deck edge (the risk zone is 1.5 to 9.5 m on a deck that ends at 9): the plate is centred on the part that can be driven
        lo, hi = max(z['offset'] - z['width'] / 2, -half), min(z['offset'] + z['width'] / 2, half)
        P.at_node('landing_mark', LANDING_MARK[z['quality']], node, round((lo + hi) / 2, 3), along=round(centre - run, 3), face='forward', spans=True)


BOARD = {'gap_ramp': 'cath-vault-leap', 'jump_ramp': 'cath-gallery-step'}      # name boards: J1 VAULT LEAP (Ruin Gap, C03-T07) and J2 GALLERY STEP (Bell Tower Jump, C03-T08)


def jump_gates(P, ctx):
    """A stone portal over the road in front of each jump (the bell portal's frame without its bell), so the leap is announced and the ramps stand inside a frame; two lanterns
    hang from its beam, one over each ramp lane. Returns the lantern life entries."""
    m, out = ctx.marks, []
    for k, (mark, ramps) in enumerate((('gap_ramp', ('gap_normal', 'gap_risk')), ('jump_ramp', ('bell_normal', 'bell_risk')))):
        lanes = [r for r in P.track['ramps'] if r['id'] in ramps]
        tail = max(r['length'] for r in lanes) / 2
        node = ctx.node_before(m[mark], tail + 16.0)
        # J1 has its own lintel (`cath-vault-beam`: the bell portal's frame with a cold-silver stone crossbeam and a candle-gold inlay instead of brown timber, Sprint 6 C03-T07); J2 keeps the timber one
        P.at_node('jump_gate', 'cath-vault-beam' if mark == 'gap_ramp' else 'cath-bell-beam', node, 0, face='forward', spans=True)
        landing_marks(P, ramps)
        # Sprint 6 C03-T07 / C03-T08: the name board of the jump (J1 VAULT LEAP on the Ruin Gap portal, J2 GALLERY STEP on the Bell Tower portal) hangs on two chains from the timber crossbeam (underside 10.0 m),
        # centred between the two lanterns (they hang over the ramp lanes, so the middle is the mean of the two offsets), its lettering towards the kart coming up the approach (`face='back'`, as the start gantry's banner).
        # Scenery only: nothing but its chains reaches the beam, the board's underside is 7.0 m (J1) / 6.4 m (J2) over the deck.
        P.at_node('jump_board', BOARD[mark], node, round(sum(r['offset'] for r in lanes) / len(lanes), 3), face='back', spans=True)
        y = P.node_y(node) + 10.0
        for j, r in enumerate(lanes):
            x, z, heading = at(ctx.nodes, node, 0, r['offset'])
            out.append(entry(f'jump_lantern_{k}_{j}', 'cath-lantern-hang', x, round(y, 3), z, heading,
                             environment_animation=dict(type='sweep', axis='x' if j % 2 == 0 else 'z', amplitude=.11, speed=round(.33 + .06 * j + .03 * k, 3), phase=round((j * .37 + k * .21) % 1, 3))))
    return out


CHEER_RADIUS, CHEER_GAIN = 55.0, 1.6            # a kart this close makes a crowd jump higher (life.lua: `cheer`): full strength at the crowd, none at the radius
STANDS = {'cath-stand-a.glb': ('crowd-cath-stand-a', 'crowd-cath-stand-a2', 'crowd-cath-stand-a3'), 'cath-stand-b.glb': ('crowd-cath-stand-b', 'crowd-cath-stand-b2')}   # C03-T04: the n-th stand of a kind takes the n-th crowd (palette shift / mirrored), so no two stands are alike


def stand_crowds(P):
    """The grandstands along the start / finish straight keep their stone structure as a baked landmark (`cath-stand-a/-b`); the people on the tiers are a life entry per stand
    (`crowd-cath-stand-a/-b`, the same origin as the structure), so the stands jump to the beat like the terraces do, each at its own speed, height and phase, and harder
    when a kart comes by. The entry sits one amplitude above the tier so the bob never sinks the feet into the steps."""
    out = []
    items = [i for i in P.items if i['asset'].rsplit('/', 1)[-1] in STANDS]
    seen = {}
    for k, item in enumerate(items):
        p = item['position']
        amplitude = (.06, .085, .07, .10, .065)[k % 5]
        kind = item['asset'].rsplit('/', 1)[-1]
        asset = STANDS[kind][seen.get(kind, 0) % len(STANDS[kind])]
        seen[kind] = seen.get(kind, 0) + 1
        out.append(entry(f'stand_crowd_{k}', asset, p['x'], round(p['y'] + amplitude, 3), p['z'], item['yaw'],
                         environment_animation=dict(type='oscillate', axis='y', speed=round(.82 + (k % 4) * .05, 3), bpm_sync=True, amplitude=amplitude, music_gain=1.8,
                                                    phase=round((k * .371) % 1, 3), cheer=CHEER_RADIUS, cheer_gain=CHEER_GAIN)))
    return out


def crowd_entries(P):
    """The crowd terraces of Placer.spot with three kinds of motion: jumping fans, fans that rock from side to side, and the bob on the beat of the earlier passes."""
    out = []
    for k, (ident, asset, x, y, z, yaw) in enumerate(P.spots):
        phase = round((k * .371) % 1, 3)
        kind = k % 3
        if kind == 0:
            motion = dict(type='oscillate', axis='y', speed=round(.82 + (k % 5) * .04, 3), bpm_sync=True, amplitude=.075, music_gain=1.5, phase=phase, cheer=CHEER_RADIUS, cheer_gain=CHEER_GAIN)
        elif kind == 1:
            motion = dict(type='oscillate', axis='y', speed=round(.9 + (k % 4) * .05, 3), bpm_sync=True, amplitude=.17, music_gain=2.2, phase=phase, cheer=CHEER_RADIUS, cheer_gain=CHEER_GAIN)
        else:
            motion = dict(type='sweep', axis='z', amplitude=round(.035 + (k % 3) * .01, 3), speed=round(.45 + (k % 4) * .06, 3), phase=phase)
        out.append(entry(ident, asset, x, y, z, yaw, environment_animation=motion))
    return out
