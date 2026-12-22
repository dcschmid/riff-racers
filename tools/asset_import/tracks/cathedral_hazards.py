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

  ORGAN SHUTTERS (`gate`, Sprint 6 C03-T11, the west run of the final nave, one pair on ONE node, one shutter on each side of the road): two organ cases stand on stone lofts on the verge behind the barrier,
  each with a bank of nine silver organ pipes on a stone rail parked in front of it. They close TOGETHER, every 16 beats (12.97 s): the lamps on the barrier before them light and the pipes creep out over the
  shoulder for three beats (2.43 s, nothing solid), then slide across the outer 7.5 m of the road in 1.2 s, stand for 1.6 s and slide back in 1.2 s. Closed, the pair narrows the 18 m road to a marked corridor
  of 10.5 m in the middle (the footprints are painted on the asphalt, the corridor stays bare). It is the only hazard of the lap that closes from both sides, and the only one that narrows the road for a
  whole field at once: the answer is the middle, which the racing line holds anyway. Solid like the other gates (a contact, never a stop of the race); the AI keeps to the middle through the shared `hazard_lane`.

  STONE DRIPS (`grate` with `cue='drips'`, Sprint 6 C03-T12, the last bend of the lap, one field on the INSIDE edge, the apex): a ruined gutter gallery behind the barrier lets three stalactite spouts hang over the road edge. Every 10 beats
  (8.11 s) a lamp on the barrier before the bend lights and rings of water gather on the road for three beats (2.43 s), then the flagstones of the apex stand up wet and dark for about 1.6 s (a slick, not a drag: grip x.62,
  traction x.72, steering x.92, cornering cap 8 m/s^2, no loss of top speed: never a hit, never a stop) and dry again. The other 12 m of the 20 m road stay clear all the time. It is the only hazard of the lap that lies on the racing line,
  the only one that costs grip and not speed, and the last thing before the start straight. Silent, like the fog and the shutters.

The timing, footprints and the AI's dodging are the shared gimmicks (game/core/track/gimmicks.lua); the dressing here is the hardware you can read from the road: the ledge a block falls
from, the shadow patch, the gargoyle, the portal and the bell, the fog machine, the organ case and the weeping gutter gallery. The visuals sample the same race clock as the gameplay (environment/life.lua).
"""
import math
from layout_features import at
from layout_life import entry
from layout_props import SIZE, face_yaw, turn_at

BEAT = 60.0 / 74
SIZE.update({'cath-rubble-pile-a': (6.3, 4.7), 'cath-rubble-pile-b': (7.8, 3.5), 'cath-fallen-column': (10.5, 3.7), 'cath-pew-wreck': (5.9, 5.2), 'cath-rubble-ledge': (9.9, 8.1), 'cath-rubble-block': (7.2, 5.9), 'cath-rubble-shadow': (5.7, 4.8), 'cath-gargoyle-jet': (4.1, 5.2), 'cath-bell-beam': (31.2, 3.6), 'cath-fog-machine': (2.6, 2.8), 'cath-fog-patch': (7.5, 12.0),
             'cath-organ-shutter-frame': (7.4, 1.1), 'cath-organ-shutter': (5.0, .6), 'cath-organ-loft': (9.8, 4.46),
             'cath-drip-cornice': (8.6, 4.55), 'cath-drip-spout': (1.2, .6), 'cath-stone-drip': (5.02, 3.46), 'cath-stone-drip-warn': (4.64, 4.64)})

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
# Organ Shutters (C03-T11): sixteen beats (12.97 s), a three beat warning in which the pipes only creep 1.5 m over the shoulder (nothing solid until they pass 2.2 m), then a heavy slide: 1.2 s in, 1.6 s out,
# 1.2 s back (never faster than 9.4 m/s, a leaf the size of a bank of pipes does not slam). `length` 1.0 = the 0.9 m depth of the pipes, `reach` 7.5 = 1.5 x the 5.0 m of the A07 module.
# `cue` 'organ' only marks the pair as silent (ambience.lua hazard_cues, world_mix.py, content.py): both close on one beat, and the Cathedral's bank has no cue for sliding pipes that two hazards may share (rule R11).
SHUTTER = dict(kind='gate', cue='organ', period=round(16 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=1.2, extended=1.6, retract=1.2, creep=1.5, length=1.0, reach=7.5)
SHUTTER_AFTER = ('jump_landing', 133.0)      # metres after the landing of the Bell Tower Jump: node 342, 6 nodes after the dive's 90-degree bend, 13 nodes (89 m of road) before the pit entry (355)
SHUTTER_SIDES = (1, -1)
SHUTTER_OFFSETS = (0.0, 0.0)                 # BOTH at once: they close together on a corridor, they do not alternate
SHUTTER_SCALE = round(SHUTTER['reach'] / 5.0, 4)   # cath-organ-shutter is 5.0 x 3.72 x 0.6 m: at 1.5 the bank is 7.5 m wide, 5.6 m tall and exactly fills the footprint when it is closed
SHUTTER_LEAD = 18.0                          # the lamp stands this far before the pipes (the 2.4 s of warning are 67 m at 28 m/s: the lamp is the second thing you see, the pipes the first)
LOFT_GAP = .2                                # metres from the barrier's inner face to the road-side edge of cath-organ-loft (the deck of the loft is the deck of the viaduct, 0.2 m behind the barrier line)
CASE_SCALE = 1.25                            # cath-organ-shutter-frame 7.4 x 5.7 x 1.1 m at 1.25: 9.25 m wide, so its road-side plinth stands 0.07 m inside the loft's edge and the pipes (7.5 m) stand in front of it
CASE_X = 4.7                                 # metres from the loft's road-side edge to the middle of the case
CASE_BACK = 1.3                              # metres the case stands behind the pipes (the A07 modules put the pipes 0.85 x scale in front of the posts)
# Stone Drips (C03-T12): ten beats (8.11 s), a three beat warning, live about 1.6 s with the fog's timing (strike .30, extended 1.30, retract .45), but the other kind of surface: a slick, not a film. Wet flagstones keep the
# speed and lose the grip: grip .62 (the lowest of the lap), traction .72, steering .92, lateral limit 8 m/s^2 (a kart at 22 m/s on the R 40 m bend asks for 12), top speed untouched, drift charge untouched. Every number is inside the
# grate validator's ranges (tools/validation/expanded.py), so a kart on the field stays drivable and nothing resets.
DRIP = dict(kind='grate', cue='drips', period=round(10 * BEAT, 3), telegraph=round(3 * BEAT, 3), strike=.30, extended=1.30, retract=.45, creep=0.0, solid=.7, length=11.0, reach=8.0,
            grip=.62, traction=.72, steer=.92, lat=8.0, speed=1.0, charge=1.0)
DRIP_AFTER = ('finale_chicane', 43.5)       # metres after the mark: node 381 of the last bend (88 degrees to the left, R 40 m, 20 m wide, ground level), 6 nodes after the final boost pad and 3 before the last respawn; the field lies on the inside
DRIP_SLAB_SCALE = round(DRIP['reach'] / 5.02, 4)   # cath-stone-drip is 5.02 x 3.46 x 0.07 m (twelve flagstones): at 1.594 one module across is the 8.0 m reach and two along are the 11 m of the field
DRIP_SLAB_SINK = .075                       # the slabs lie this far under the deck while the field is dry (their top is 0.067 over their origin) and stand up .02 over it while it is live: `timed`, `axis y`, travel .095
DRIP_RING_SCALE = round(DRIP['reach'] / 4.64, 4)    # cath-stone-drip-warn is 4.64 x 4.64 m: at 1.724 its three rings fill the 8.0 m reach
DRIP_RING_LIFT = .06                        # the rings lie this far over the road (the module's own placement rule: above the flagstones at 0.05)
DRIP_LEAD = 14.0                            # the beacon stands this far before the field, like the fog's
CORNICE_BACK = 1.6                          # metres from the barrier's inner face to the wall face of cath-drip-cornice (8.6 x 4.55 x 5.1 m, the gutter slab reaches 3.2 m in front of the wall and 4.2 to 4.7 m over the ground)
CORNICE_HOOK = 2.9                          # metres from the wall face to the iron hooks under the gutter lip (the spouts hang from them)
CORNICE_HOOK_Y = 4.2                        # height of the underside of the gutter slab: the origin of cath-drip-spout (the ceiling hook) goes here, its tip is 2.2 m over the road
SPOUT_ALONG = (-2.7, 0.0, 2.7)              # metres along the road from the middle of the gutter: the three hooks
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
    node = ctx.node_after(ctx.marks[SHUTTER_AFTER[0]], SHUTTER_AFTER[1])
    for k, side in enumerate(SHUTTER_SIDES):
        out.append(dict(id=f'organ_shutter_{k + 1}', node=node, side=side, offset=SHUTTER_OFFSETS[k], **SHUTTER))
    node = ctx.node_after(ctx.marks[DRIP_AFTER[0]], DRIP_AFTER[1])
    bend = sum(turn_at(ctx.nodes, i) for i in range(node - 3, node + 4))        # > 0: the bend turns toward +lateral, so the INSIDE is +lateral: the apex, where the racing line runs
    out.append(dict(id='stone_drips', node=node, side=1 if bend > 0 else -1, offset=0.0, **DRIP))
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


def shutter_run_node(hazards):
    """The node of the run-up respawn before the Organ Shutters: the generator drops the interval respawn inside the pair's window (node - 6 .. node + 2: 338), which left gate interval 330 -> 346
    (16 nodes) without a mid respawn (validator: `gate interval ... is long with no mid respawn`); this one stands 8 nodes before the pair, outside the window and the heavy barrier zone."""
    return [h['node'] for h in hazards if h['id'].startswith('organ_shutter')][0] - 8


def dress_shutter(P, ctx, h, life, y):
    """Organ Shutters: a stone loft on the verge behind the barrier (the viaduct deck ends at the barrier, a bank of pipes parked beside the road would hang in the air), the A07 organ case standing on it and
    the A07 bank of pipes (a life entry that slides on the hazard's own clock) parked in front of the case, behind the barrier line. Its travel is the reach, so closed it fills the footprint exactly
    (the solid is the same number). The pipes and the case face the traffic. The lamp stands on the barrier line before the pair."""
    node, side, ident, reach = h['node'], h['side'], h['id'], h['reach']
    w = wall(ctx, node)
    out = side * (w + LOFT_GAP)
    if not P.at_node(f'{ident}_loft', 'cath-organ-loft', node, out, face='forward' if side > 0 else 'back', spans=True):       # its +x runs away from the road on either side
        raise RuntimeError(f'{ident}: the organ loft has no room')
    if not P.at_node(f'{ident}_case', 'cath-organ-shutter-frame', node, side * (w + LOFT_GAP + CASE_X), along=CASE_BACK, face='back', scale=[CASE_SCALE] * 3, spans=True):
        raise RuntimeError(f'{ident}: the organ case has no room')
    x, z, heading = at(ctx.nodes, node, 0, side * (w + reach / 2))                       # the pipes parked: their width lies beyond the barrier line
    life.append(entry(ident + '_pipes', 'cath-organ-shutter', x, y, z, heading + math.pi, scale=SHUTTER_SCALE,
                      environment_animation=dict(type='timed', hazard=ident, axis='x', sign=side, travel=reach)))
    there = ctx.node_before(node, h['length'] / 2 + SHUTTER_LEAD)
    bx, bz, bheading = at(ctx.nodes, there, 0, side * (wall(ctx, there) + .1))
    life.append(entry(ident + '_beacon', 'cath-beacon-lamp', bx, round(P.node_y(there), 3), bz, bheading, scale=1.5,
                      environment_animation=dict(type='timed', hazard=ident, lamp=True, fixed=True)))


def drip_run_node(hazards):
    """Node of the run-up respawn before Stone Drips, if the layout generator drops the interval respawn inside the field's window (node - 6 .. node + 2); see `extra_respawns` in cathedral_of_ash.py."""
    return [h['node'] for h in hazards if h['id'] == 'stone_drips'][0] - 8


def dress_drips(P, ctx, h, life, y):
    """Stone Drips: a ruined gutter gallery (a stone wall with a corbelled, lead-lined cornice) behind the barrier, its slab reaching over the barrier line, three A07 stalactite spouts hanging from the iron hooks under its lip;
    on the road the field itself: the A07 wet flagstones (two modules, a life entry that lies under the deck while the field is dry and stands up .02 over it while it is live, the hazard's own `axis y` clock), the A07
    ring layer (`shadow`: the rings gather over the three beats of the warning, hold while the field is live, thin out and are gone in the cooldown) laid exactly over the footprint the grip window uses, and the beacon
    on the barrier before the bend. Through the cooldown the road is clean."""
    node, side, ident, reach, length = h['node'], h['side'], h['id'], h['reach'], h['length']
    w = wall(ctx, node)
    if not P.at_node('drip_cornice', 'cath-drip-cornice', node, side * (w + CORNICE_BACK), face='road', spans=True):
        raise RuntimeError(f'{ident}: the gutter gallery has no room')
    for k, along in enumerate(SPOUT_ALONG):
        if not P.at_node('drip_spout', 'cath-drip-spout', node, side * (w + CORNICE_BACK - CORNICE_HOOK), along=along, y=CORNICE_HOOK_Y, face='road', spans=True):
            raise RuntimeError(f'{ident}: spout {k + 1} has no room')
    middle = w - reach / 2
    half = 3.46 * DRIP_SLAB_SCALE / 2
    for k, along in enumerate((-half, half)):
        x, z, heading = at(ctx.nodes, node, along, side * middle)
        yk = round(P.node_y(node, along), 3)
        life.append(entry(f'{ident}_slab_{k + 1}', 'cath-stone-drip', x, round(yk - DRIP_SLAB_SINK, 3), z, heading, scale=DRIP_SLAB_SCALE,
                          pitch=grade_pitch(P, node, half),
                          environment_animation=dict(type='timed', hazard=ident, axis='y', travel=round(DRIP_SLAB_SINK + .02, 3))))
    x, z, heading = at(ctx.nodes, node, 0, side * middle)
    life.append(entry(ident + '_rings', 'cath-stone-drip-warn', x, round(y + DRIP_RING_LIFT, 3), z, heading, scale=DRIP_RING_SCALE, pitch=grade_pitch(P, node, length / 2),
                      environment_animation=dict(type='timed', hazard=ident, shadow=True)))
    there = ctx.node_before(node, length / 2 + DRIP_LEAD)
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
        elif h['kind'] == 'grate' and h.get('cue') == 'drips':
            dress_drips(P, ctx, h, life, y)
        elif h['kind'] == 'grate':
            dress_fog(P, ctx, h, life, y)
        elif h['kind'] == 'gate':
            dress_shutter(P, ctx, h, life, y)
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
    Everything stays on the shoulder (tests/test_mouths_and_merges.py: no wall collider except a ramp stands on the asphalt)."""
    m = ctx.marks
    half = lambda node: ctx.nodes[node - 1].get('width', ctx.meta['width']) / 2
    node = ctx.node_after(m['nave_end'], 40.0)                               # the left bend of the north transept: a heap on the outside wall
    P.at_node('debris', 'cath-rubble-pile-b', node, P.outside(node) * (half(node) + 2.95), face='forward', extra_yaw=math.pi / 2, spans=True)
    node = ctx.node_after(m['apse_end'], 30.0)                               # the first bend of the south transept
    P.at_node('debris', 'cath-rubble-pile-a', node, P.outside(node) * (half(node) + 4.8), face='forward', extra_yaw=.4, spans=True)     # S5-23/O-96: 3.1 let the 7 x 5 m collision box reach 1.4 m onto the asphalt (it stopped a kart on lane +6.0); 4.8 puts its nearest corner on the shoulder
    node = climb_node(ctx)                                                   # the climb of the gallery: a column of the colonnade lies across the left shoulder
    # C03-T15: at half + 3.0 with .2 of slant the plinth reached 1.1 m onto the asphalt (six hard hits at up to 33 m/s in twelve engine races). Now it lies almost along the rail, its box .5 m beside the road
    P.at_node('debris', 'cath-fallen-column', node, (half(node) + 3.95), face='forward', extra_yaw=math.pi / 2 + .07, spans=True)
    node = m['cloister_entry'] + 11                                          # the ring of the cloister: toppled pews from the courtyard chapel
    P.at_node('debris', 'cath-pew-wreck', node, P.outside(node) * (half(node) + 4.9), face='forward', extra_yaw=.2, spans=True)     # S5-23/O-96: 3.0 let the box reach 1.6 m onto the asphalt; 4.9 keeps it on the shoulder
