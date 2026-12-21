"""CATHEDRAL CIRCUIT traps: three kinds, five hazards, every cycle a whole number of beats of the 74 BPM Doom Metal (one beat is 0.811 s). The lap stays a race.

  RUBBLE FALL (`press`, North Transept, two stones on the inside of the S): a loose block of a ruined gallery hangs over the road edge, shakes and sheds dust while a shadow patch grows
  under it (2 beats) and a warning beacon on the barrier before it lights, then drops; it lies there for a second and crumbles. It covers the outer 6 m of the road beside its wall; the rest of the road stays open.
  GARGOYLE JETS (`piston`, South Transept, one pair on opposite walls, half a cycle apart): a pilot flame glows in a stone beast's mouth, grows for a second while a warning beacon on the
  barrier before it lights, then a jet spits across the outer 7 m of the road. Contact scorches (speed x .75) and pushes the kart out.
  BELL PENDULUM (`swing`, Bell Tower, after the Ruin Gap): a bronze bell on an 8 m chain hangs from a stone portal over the left lane and swings along the road every four beats. Only the
  middle of the arc is low enough to hit a kart (about 40 % of the time), and the other 9 m of the road is always free. It has no telegraph, the bell itself is the warning, and since
  Sprint 6 C03-T09 two more cues that need no sound: a beacon on the barrier before the portal that is lit while the bell is low and for half a beat before it comes down (`lead`), and the
  patch of its footprint on the road that rides under the bell and is full size from the moment the bell can hurt.

  STAGE FOG (`grate` with `cue='fog'`, Sprint 6 C03-T10, Ruined Gallery, one field on the OUTSIDE of two bends, 900 m apart): a stone-housed fog machine on the verge behind the barrier breathes a bank of
  haze over the outer 7.5 m of the road (the shoulder and the outer 3.75 m of the asphalt) for 12 m along it. A beacon on the barrier before it lights and the footprint patch gathers on the road for
  three beats, then the field is live for about 1.6 s (a little less grip and traction, a looser top speed: never a hit, never a stop) and thins out. Through the cooldown the road is clean. The other
  11 m of the road stay clear all the time.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the dressing here is the hardware you can read from the road: the ledge a block falls
from, the shadow patch, the gargoyle, the portal and the bell. The visuals sample the same race clock as the gameplay (environment/life.lua).
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at

BEAT = 60.0 / 74
SIZE.update({'cath-rubble-pile-a': (6.3, 4.7), 'cath-rubble-pile-b': (7.8, 3.5), 'cath-fallen-column': (10.5, 3.7), 'cath-pew-wreck': (5.9, 5.2), 'cath-rubble-ledge': (9.9, 8.1), 'cath-rubble-block': (7.2, 5.9), 'cath-rubble-shadow': (5.7, 4.8), 'cath-gargoyle-jet': (4.1, 5.2), 'cath-bell-beam': (31.2, 3.6), 'cath-fog-machine': (2.6, 2.8), 'cath-fog-patch': (7.5, 12.0)})

RUBBLE = dict(kind='press', period=round(8 * BEAT, 3), telegraph=round(2 * BEAT, 3), strike=.5, extended=1.0, retract=.6, creep=.4, length=5.0, solid=.9)
JET = dict(kind='piston', period=round(4 * BEAT, 3), telegraph=1.0, strike=.2, extended=.75, retract=.4, creep=.6, length=2.0, penalty=.75)
BELL = dict(kind='swing', period=round(4 * BEAT, 3), arm=8.0, pivot=9.85, drop=1.4, radius=1.7, amplitude=.96, clear=1.4, penalty=.7, lead=round(.5 * BEAT, 3))
# Stage Fog (C03-T10): twelve beats (9.73 s), a three beat warning; live about 1.6 s with the gravel field's timing (strike .30, extended 1.30, retract .45) and a milder surface than gravel: the haze is a damp film,
# not stones (grip .78, traction .85, steering .95, lateral limit 9.5 m/s^2, top speed .96). Every number is inside the grate validator's ranges (tools/validation/expanded.py).
FOG = dict(kind='grate', cue='fog', period=round(12 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.30, extended=1.30, retract=.45, creep=0.0, solid=.7, length=12.0, reach=7.5,
           grip=.78, traction=.85, steer=.95, lat=9.5, speed=.96, charge=1.0)
FOG_AFTER = (('cloister_exit', 114.0), ('gallery_exit', 79.0))   # metres after the marks: node 170 (a right-hand bend of the ruined gallery's first run, the field on its outside, the left edge as driven) and node 243 (a left-hand bend before the Ruin Gap's plateau gate, the field on the right edge)
FOG_OFFSETS = (0.0, round(6 * BEAT, 3))
FOG_MACHINE_SCALE = (.85, .85, .85)         # cath-fog-machine is 2.6 x 2.8 x 2.7 m; at .85 its plinth is 1.7 m deep and 2.2 m wide
FOG_MACHINE_BACK = 1.3            # metres from the barrier's inner face to the origin of the machine: its plinth (1.7 m deep, centred on the origin) starts 0.45 m behind the barrier line and rests on the
                                  # 0.7 m verge of the deck (the viaduct ends 1 m behind the barrier, so the rest of it is a bracket over the drop), its horn (1.4 m in front of the origin) reaches over the barrier top
FOG_PATCH_LIFT = .07              # the patch of the field lies this far over the road (the gravel slabs of Razorline lie .05 over it)
FOG_LEAD = 14.0                   # the beacon stands this far before the field (3 beats of warning are 2.4 s: 50 m at 21 m/s; the gravel field's 14 m put it at the edge of the first reading)
LEDGE_SEAT = 2.4                  # metres from the origin of cath-rubble-ledge to the middle of its seat (the model's front is the road)
LEDGE_HEIGHT = 9.8                # height of the seat floor: the block hangs this far above its resting place
BLOCK_SCALE = .75                 # the block's 7.2 x 5.9 m cluster scaled to the 6 x 5 m footprint of the hazard
BELL_LATERAL = 4.2                # the pendulum's lane: its axis hangs this far from the middle of the road, on the side of the hazard
SHADOW_LIFT = .04                 # the footprint patch of the bell rides this far over the road


def sites(ctx):
    """Nodes of the five hazards (found by marks and metres, so retuning the lap moves them)."""
    m = ctx.marks
    jet = ctx.node_after(m['apse_end'], 107.0)
    return dict(rubble_a=ctx.node_after(m['nave_end'], 75.0), rubble_b=ctx.node_after(m['nave_end'], 122.0), jet_a=jet, jet_b=jet + 1,
                bell=ctx.node_after(m['gap_end'], 68.0))


def wall(ctx, node):
    """Metres from the middle of the road to the inner face of its barrier (where the hazards' reach is measured from)."""
    n = ctx.nodes[node - 1]
    return n.get('width', ctx.meta['width']) / 2 + n.get('shoulder', ctx.meta['shoulder']) - .25


def hazards(ctx):
    s = sites(ctx)
    out = [dict(id='ruin_fall_1', node=s['rubble_a'], side=1, offset=0.0, reach=6.0, **RUBBLE),
           dict(id='ruin_fall_2', node=s['rubble_b'], side=-1, offset=round(4 * BEAT, 3), reach=6.0, **RUBBLE),
           dict(id='gargoyle_1', node=s['jet_a'], side=1, offset=0.0, reach=7.0, **JET),
           dict(id='gargoyle_2', node=s['jet_b'], side=-1, offset=round(2 * BEAT, 3), reach=7.0, **JET)]
    bell = dict(id='bell_pendulum', node=s['bell'], side=1, offset=0.0, lateral=BELL_LATERAL, **BELL)
    bell['reach'] = round(wall(ctx, bell['node']) - (BELL_LATERAL - BELL['radius']), 2)
    bell['length'] = round(2 * (BELL['arm'] * math.sin(math.acos((BELL['pivot'] - BELL['drop'] - BELL['clear']) / BELL['arm'])) + BELL['radius']), 1)
    for k, (mark, metres) in enumerate(FOG_AFTER):
        node = ctx.node_after(ctx.marks[mark], metres)
        bend = sum(turn_at(ctx.nodes, i) for i in range(node - 3, node + 4))        # > 0: the bend turns toward +lateral, so the outside is the other side
        fog = dict(id=f'stage_fog_{k + 1}', node=node, side=-1 if bend > 0 else 1, offset=FOG_OFFSETS[k], **FOG)
        out.append(fog)
    return out + [bell]


def beacon(ctx, h, y):
    """A warning post on the barrier line 8 m ahead of the footprint, lit while the hazard warns and is live. At night a pilot flame looked like one of the track's
    torches and a shadow patch on the road was faint (Sprint 6, G04 and G05)."""
    x, z, heading = at(ctx.nodes, h['node'], -(h['length'] / 2 + 8.0), h['side'] * (wall(ctx, h['node']) + .1))
    return entry(h['id'] + '_beacon', 'cath-beacon-lamp', x, y, z, heading, scale=1.5, environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True))


def road_y_before(P, node, back):
    """Road height `back` metres before a node (the nodes of a descent are 9 m apart, the barrier line before the bell is on the previous segment)."""
    while back > 0:
        a, b = P.nodes[node - 2], P.nodes[node - 1]
        run = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        if back <= run:
            return P.node_y(node - 1, run - back)
        back -= run
        node -= 1
    return P.node_y(node)


def grade_pitch(P, node, half=3.0):
    """Angle (rad) that tips the +z end of a plate down to lie on the road around a node: positive on a descent (the entry `pitch` of the scene module)."""
    a, b = P.nodes[node - 2], P.nodes[node - 1]
    run = math.hypot(b['x'] - a['x'], b['z'] - a['z'])
    return round(math.atan2(P.node_y(node - 1, run - half) - P.node_y(node, half), 2 * half), 4)


def fog_run_node(hazards):
    """The node of the run-up respawn before the LAST Stage Fog field: the generator drops the interval respawns inside a field's window (node - 6 .. node + 2), which left gate interval 15 (231 -> 247) with no mid
    respawn (validator: `gate interval ... is long with no mid respawn`); this one stands 8 nodes (51 m) before the field, outside the window and outside the heavy barrier zone that starts 6 nodes before it."""
    return [h['node'] for h in hazards if h['id'].startswith('stage_fog')][-1] - 8


def dress_fog(P, ctx, h, life, y):
    """Stage Fog: the fog machine (a static landmark on the verge behind the barrier, its horn over the barrier top), the patch of the field (a life entry that gathers while the field warns, lies there
    while it is live and thins out, `shadow`) laid on the road grade over exactly the footprint the grip window uses (`reach` from the barrier face, `length` along the road), and the beacon on the barrier
    before it. Through the cooldown the patch is gone: the road is clean."""
    node, side, ident = h['node'], h['side'], h['id']
    w = wall(ctx, node)
    P.at_node('fog_machine', 'cath-fog-machine', node, side * (w + FOG_MACHINE_BACK), face='road', scale=FOG_MACHINE_SCALE, spans=True)
    x, z, heading = at(ctx.nodes, node, 0, side * (w - h['reach'] / 2))
    life.append(entry(ident + '_patch', 'cath-fog-patch', x, round(y + FOG_PATCH_LIFT, 3), z, heading, pitch=grade_pitch(P, node, h['length'] / 2),
                      environment_animation=dict(type='timed', hazard=ident, shadow=True)))
    there = ctx.node_before(node, h['length'] / 2 + FOG_LEAD)
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .1))
    life.append(entry(ident + '_beacon', 'cath-beacon-lamp', bx, round(P.node_y(there), 3), bz, bheading, scale=1.5,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def dress_hazards(P, ctx, track_hazards):
    """Hardware of every hazard: static landmarks through the Placer, animated parts as life entries (returned)."""
    life = []
    for h in track_hazards:
        node, side = h['node'], h['side']
        x0, z0, heading = at(ctx.nodes, node, 0, 0)
        y = round(P.node_y(node), 3) if P.elev else 0
        w = wall(ctx, node)
        yaw = face_yaw(heading, side, 'road')
        if h['kind'] == 'press':
            # the ledge stands on the barrier line with its seat over the middle of the footprint; the block and its shadow are life entries on the road
            middle = w - h['reach'] / 2
            P.at_node('rubble_ledge', 'cath-rubble-ledge', node, side * (middle + LEDGE_SEAT), face='road', spans=True)
            x, z, _ = at(ctx.nodes, node, 0, side * middle)
            life.append(entry(h['id'] + '_shadow', 'cath-rubble-shadow', x, round(y + .04, 3), z, yaw, environment_animation=dict(type='timed', hazard=h['id'], shadow=True)))
            life.append(entry(h['id'] + '_block', 'cath-rubble-block', x, y, z, yaw, scale=BLOCK_SCALE,
                              environment_animation=dict(type='timed', hazard=h['id'], fall=True, travel=LEDGE_HEIGHT)))
            life.append(beacon(ctx, h, y))
        elif h['kind'] == 'piston':
            # the gargoyle sits behind the barrier with its jaw over the barrier top; the flame is a life entry that grows along the road
            P.at_node('gargoyle', 'cath-gargoyle-jet', node, side * (w + .25), face='road', spans=True)
            x, z, _ = at(ctx.nodes, node, 0, side * (w - .9))
            life.append(entry(h['id'] + '_flame', 'flame-jet', x, round(y + 2.45, 3), z, yaw, scale=1.0,
                              environment_animation=dict(type='timed', hazard=h['id'], grow=True, min=.05)))
            life.append(beacon(ctx, h, y))
        elif h['kind'] == 'grate':
            dress_fog(P, ctx, h, life, y)
        else:
            # the portal spans the road and its beam carries the pendulum's axle over the bell lane
            P.at_node('bell_portal', 'cath-bell-beam', node, 0, face='forward', spans=True)
            x, z, _ = at(ctx.nodes, node, 0, side * h['lateral'])
            # the bell faces forward, so a positive swing angle of the scene module would carry it BACK; `sign` -1 turns it so that a positive angle moves the bell forward, as gimmicks.swing_state
            # (and with it the collision, the AI and the toll) has it. Until Sprint 6 C03-T09 the sign was missing and the visible bell swung against the one that hit.
            life.append(entry(h['id'], 'cath-bell-pendulum', x, round(y + h['pivot'], 3), z, heading,
                              environment_animation=dict(type='timed', hazard=h['id'], swing=True, axis='x', sign=-1)))
            # the footprint patch rides under the bell (the scene module moves it), the beacon stands on the barrier before the portal like the beacons of the other traps
            life.append(entry(h['id'] + '_shadow', 'cath-rubble-shadow', x, round(y + SHADOW_LIFT, 3), z, heading, pitch=grade_pitch(P, node),
                              environment_animation=dict(type='timed', hazard=h['id'], shadow=True, lift=SHADOW_LIFT)))
            life.append(beacon(ctx, h, round(road_y_before(P, node, h['length'] / 2 + 8.0), 3)))
    return life


def climb_node(ctx):
    """The middle node of the long straight climb of the ruined gallery (11 m node step, the longest such run)."""
    lo, hi = ctx.zone('ruined_gallery')
    best, run = (0, lo), []
    for i in range(lo, hi):
        a, b = ctx.nodes[i - 1], ctx.nodes[i]
        if abs(math.hypot(b['x'] - a['x'], b['z'] - a['z']) - 11.0) < .2:
            run.append(i)
        else:
            run = []
        if len(run) > best[0]:
            best = (len(run), run[len(run) // 2])
    return best[1]


def dress_debris(P, ctx):
    """Fallen masonry on the shoulder where the ruin is: obstacles with collision (ghost_colliders.OBSTACLE gives them a box), each beside the road, none in the racing line.
    The column pokes about a metre onto the asphalt edge; everything else stays on the shoulder."""
    m = ctx.marks
    half = lambda node: ctx.nodes[node - 1].get('width', ctx.meta['width']) / 2
    node = ctx.node_after(m['nave_end'], 40.0)                               # the left bend of the north transept: a heap on the outside wall
    P.at_node('debris', 'cath-rubble-pile-b', node, P.outside(node) * (half(node) + 2.95), face='forward', extra_yaw=math.pi / 2, spans=True)
    node = ctx.node_after(m['apse_end'], 30.0)                               # the first bend of the south transept
    P.at_node('debris', 'cath-rubble-pile-a', node, P.outside(node) * (half(node) + 4.8), face='forward', extra_yaw=.4, spans=True)     # S5-23/O-96: 3.1 let the 7 x 5 m collision box reach 1.4 m onto the asphalt (it stopped a kart on lane +6.0); 4.8 puts its nearest corner on the shoulder
    node = climb_node(ctx)                                                   # the climb of the gallery: a column of the colonnade lies across the left shoulder
    P.at_node('debris', 'cath-fallen-column', node, (half(node) + 3.0), face='forward', extra_yaw=math.pi / 2 + .2, spans=True)
    node = m['cloister_entry'] + 11                                          # the ring of the cloister: toppled pews from the courtyard chapel
    P.at_node('debris', 'cath-pew-wreck', node, P.outside(node) * (half(node) + 4.9), face='forward', extra_yaw=.2, spans=True)     # S5-23/O-96: 3.0 let the box reach 1.6 m onto the asphalt; 4.9 keeps it on the shoulder
