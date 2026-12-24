"""RAZORLINE RIOT dressing: node-relative scenery rules, animated life and practical light pools.

Every placement is derived from the lap (nodes, marks, route polylines); nothing is hand-positioned. The Razorline kit
(`riot-*`, `razor-*`, `flame-riot*`, `ember-riot`) is authored in Blender (assets/blender/metal); helpers shared with the
other generated tracks come from layout_props and the pure placement helpers of the Iron Chorus dressing.
"""
import json
import math
import random
from pathlib import Path
from layout_features import at
from layout_props import SIZE, face_yaw
from layout_life import entry, crowd_entries, flag_entries, stand_people
from track_geometry import main_distance, pit_clearance
from tracks.iron_chorus_dress import along, bends, wall_seq, seal_mouths, route_frame, straight_nodes       # noqa: F401  (pure placement helpers)
from tracks.razorline_dress_bridge import bridge, piers, arches
from tracks.razorline_dress_core import machine_walls, roof_rigging, wall_at, WALLS
from tracks.razorline_cut import keep_out as cut_keep_out
from tracks.razorline_cutline import keep_out as cutline_keep_out
from tracks import razorline_hazards as traps
from tracks import razorline_dress_life as background
from tracks.razorline_dress_cut import dress_cut, light_pools as cut_light_pools
from tracks.razorline_dress_cutline import dress_cutline, light_pools as cutline_light_pools
from tracks.razorline_dress_pit import dress_pit, pit_light_pools
from tracks.razorline_dress_outer import midground, trackside, overhead, breakneck, lamp_posts, ground_patches, skyline, route_clear, crowded

SIZE.update({'riot-gantry': (41.2, 5.9), 'riot-flame-pylon': (3.4, 3.4),
             'riot-speaker-tower': (6.4, 4.4), 'riot-banner-a': (3.8, 1.4), 'riot-banner-b': (3.8, 1.4), 'riot-chevron-l': (4.0, .6),
             'riot-chevron-r': (4.0, .6), 'riot-alley-stand': (16.4, 6.0), 'razor-bridge-pier': (24.3, 3.7), 'razor-bridge-arch': (18.2, 3.4),
             'riot-core-wall': (16.2, 3.5), 'riot-core-portal': (25.4, 5.7), 'razor-press-frame': (9.6, 9.7), 'razor-press-head': (4.7, 6.3),
             'riot-driftwall-l': (16.5, 3.3), 'riot-driftwall-r': (16.5, 3.3), 'riot-chevron-post-l': (4.7, 1.3), 'riot-chevron-post-r': (4.7, 1.3), 'riot-shortcut-board': (9.3, 1.2), 'riot-tower-a': (16.0, 13.0),
             'riot-crane': (14.0, 6.0), 'riot-core-roof': (26.0, 18.4), 'riot-plaza': (56.0, 42.0),
             'riot-stand-e': (14.0, 5.5), 'riot-stand-f': (14.0, 5.0), 'riot-stand-e-b': (14.0, 5.5), 'riot-stand-e-c': (14.0, 5.5), 'riot-stand-f-b': (14.0, 5.0),
             'riot-stand-f-c': (14.0, 5.0), 'riot-stand-e-d': (14.0, 5.5), 'riot-stand-f-d': (14.0, 5.0), 'riot-citadel': (122.0, 55.0),
             'riot-container-stage': (57.0, 23.0)})       # clearance footprints (the pylons stand in front of the terraces)
STANDS = [('riot-stand-e-c', 16.4, 8.6), ('riot-stand-f-c', 16.4, 7.9), ('riot-stand-e-b', 16.4, 8.6), ('riot-stand-f-b', 16.4, 7.9),
          ('riot-stand-e-d', 16.4, 8.6), ('riot-stand-f-d', 16.4, 7.9)]   # Polish 3 terraces: six tiers of 13 individual fans (stand-f is roofed). R02-T04: three meshes per type (-c as built, -b and -d mirrored), each with its own shirt colours inside the Razorline family; the rainbow originals are no longer placed
# The people of the stands (life entries, layout_life.stand_people). The race collection has room for 416 model components, so two stands of a straight row share one model where they fit (`-pair-a`: the stand to
# the right, seen from the road's side, stands .4 m nearer to the road, `-pair-b`: farther).
RIOTERS = ('crowd-riot-stand-a', 'crowd-riot-stand-b', 'crowd-riot-stand-c')
PEOPLE = {**{f'riot-stand-{k}-{v}': RIOTERS for k in 'ef' for v in 'bcd'}, 'riot-stand-g': ('crowd-riot-stand-small',), 'riot-alley-stand': ('crowd-riot-alley-a', 'crowd-riot-alley-b')}
PEOPLE_PAIRS = ((('crowd-riot-pair-a', 'crowd-riot-pair-a2'), 17.8, .42), (('crowd-riot-pair-b',), 17.8, -.42))
SIZE['razor-container-kick'] = (20.7, 6.8)          # origin = the mast foot; the arm reaches 17.8 m towards the road (-X), the board hangs at x -16.3 ... -9.3
SIZE['razor-kick-plates'] = (3.6, 6.7)           # three flat hazard-striped service plates, 3 cm high, visual only (no collider)
KICK_STRIP = 0.4            # lateral centre of the free strip between the ramp bodies (-1.9 ... +2.7 m, pinned S5-22); the plates lie 0.5 m inside it on both sides
KICK_PLATES_ALONG = 1.15    # plate group centre behind the ramps' node: the bodies' cheeks run 139.8-147.5 m, the group covers 140.3-147.0 m
KICK_MAST = 13.2            # CONTAINER KICK (R02-T08): lateral position of the container mast that carries the name board of the twin ramps (the barrier line is at 11.2 m)
KICK_BEFORE = 5             # nodes before the ramps (27-29 m ahead of the ramps' mouths): the pit exit merges on the other side, and the chase camera only rises with the kart in the air, far behind it
GANTRY_TOWER = 17.3          # lateral offset of the riot-gantry towers; burner nozzles stand 15.5 m above the road
PYLON_TOP = 9.2              # nozzle height of riot-flame-pylon
BRIDGE_PIER_SCALE = 24.2     # width of razor-bridge-pier as built (scaled to the deck width), height 10.05 m
WAVING = 3                   # banner pairs of the arena straight that wave in the wind (one model component each)



def keep_out(track, x, z):
    """The mouth cones of both shortcuts (Catwalk Cut, Cutline Alley) stay free of boards, walls and pylons."""
    return cut_keep_out(track, x, z) or cutline_keep_out(track, x, z)

def out_of_pit_lane(track, stands, half_width=9.0, half_depth=4.2):
    """A terrace whose real outline (18 m by 8.4 m) reaches the pit lane is pulled toward the road, its front, until it is clear (G09: finale_stand_4 stood 1.5 m
    inside the lane; the Placer checks the centre only). Its claim on the ground stays where it was, so nothing else moves."""
    edge = [(half_width * (i / 18 - 1), sz) for i in range(37) for sz in (-half_depth, half_depth)] + [(sx, half_depth * (j / 4 - 1)) for j in range(9) for sx in (-half_width, half_width)]
    for item in stands:
        p, s, c = item['position'], math.sin(item['yaw']), math.cos(item['yaw'])
        for step in range(9):
            x, z = p['x'] + s * step * .5, p['z'] + c * step * .5
            if all(pit_clearance(track, x + c * lx + s * lz, z - s * lx + c * lz) > .5 for lx, lz in edge):
                break
        p['x'], p['z'] = round(x, 3), round(z, 3)
CORE_MIN = .9                # flames at least this big keep their bright core model


def riot_chevron(side, post=False):
    """Outside-of-bend board: the board on the negative side is on the driver's right and shows the arrow pointing left."""
    return ('riot-chevron-post-l' if side < 0 else 'riot-chevron-post-r') if post else ('riot-chevron-l' if side < 0 else 'riot-chevron-r')


def chevron(P, base, node, side, gap, k):
    """Every third bend board is the compact post-mounted one, so a bend is not always one giant plate behind the barrier."""
    x, z, _ = at(P.nodes, node, 0, side * (P.edge(node) + gap))
    if keep_out(P.track, x, z) or crowded(P, x, z):               # never in the mouth cone of the Catwalk Cut, never inside another prop
        return None
    post = k % 3 == 1
    return P.at_node(base, riot_chevron(side, post), node, side * (P.edge(node) + (gap - 0.8 if post else gap)), face='road', spans=True)


def driftwall(side):
    return 'riot-driftwall-l' if side < 0 else 'riot-driftwall-r'


def pylon(P, base, node, lateral, k=1.0, **kw):
    """Burner pylon with its animated flame: every flame on the circuit stands on a visible emitter."""
    x, z, _ = at(P.nodes, node, 0, lateral)
    if keep_out(P.track, x, z) or crowded(P, x, z, 1.2):
        return None
    item = P.at_node(base, 'riot-flame-pylon', node, lateral, face='road', scale=[k, k, k] if k != 1.0 else None, **kw)
    if item:
        pos = item['position']
        P.flames.append((pos['x'], pos['y'] + PYLON_TOP * k, pos['z'], .62 * k, True))
    return item


def presses(track):
    """The six Core Pit presses (a cantilever frame, a ram and a lamp each); the riot pyro of Knife Alley brings its own hardware (razorline_hazards.py)."""
    return [h for h in track['timed_hazards'] if h['id'].startswith('core_press')]


def press_hardware(P, track, nodes):
    """Cantilever frame, animated ram and telegraph lamp for every Core Pit press (visuals share the hazard clock)."""
    out = []
    for h in presses(track):
        wall = P.edge(h['node']) - .25
        y = round(P.node_y(h['node']), 3) if P.elev else 0
        lateral = h['side'] * (wall - h['reach'] / 2.0)
        P.at_node('press_frame', 'razor-press-frame', h['node'], lateral, face='road', spans=True)
        x, z, heading = at(nodes, h['node'], 0, lateral)
        out.append(entry(h['id'] + '_ram', 'razor-press-head', x, round(y + 6.4, 3), z, face_yaw(heading, h['side'], 'road'),
                         scale=round(h['reach'] / 6.2, 3),
                         environment_animation=dict(type='timed', hazard=h['id'], axis='y', sign=-1, travel=5.9)))
        lx, lz, lheading = at(nodes, h['node'], -7.0, lateral)
        out.append(entry(h['id'] + '_lamp', 'gate-lamp', lx, round(y + 4.3, 3), lz, lheading + math.pi,
                         environment_animation=dict(type='timed', hazard=h['id'], lamp=True, fixed=True)))
    return out


def plazas(P, track, rng):
    """Painted asphalt plazas (skull, kerb blocks, hazard marks, barrels) on the infield floor, well clear of the road."""
    g = track['ground']
    taken = []
    for _ in range(800):
        x = rng.uniform(g['x'] - g['width'] * .30, g['x'] + g['width'] * .30)
        z = rng.uniform(g['z'] - g['depth'] * .30, g['z'] + g['depth'] * .30)
        d = main_distance(track, x, z)
        if d < 50 or d > 150 or any(math.hypot(x - tx, z - tz) < 80 for tx, tz in taken):
            continue
        if any(math.hypot(x - ox, z - oz) < orad + 40 for ox, oz, orad in P.occupied):
            continue
        nearest = min(track['points'], key=lambda p: math.hypot(p['x'] - x, p['z'] - z))
        yaw = round(math.atan2(nearest['x'] - x, nearest['z'] - z) / (math.pi / 2)) * (math.pi / 2)         # square to the nearest road
        P.put('plaza', 'riot-plaza', x, z, yaw, spans=True)
        P.occupied.append((x, z, 36))
        taken.append((x, z))
        if len(taken) >= 4:
            break


CITADEL = (78.0, 252.0)             # the Blade Line's destination: infield, just east of Knife Alley, 260 m from the grid (the chase camera sees 300 m)
CITADEL_SCALE = .5                  # 61 m wide and 59 m tall: the chase camera sees only 12 degrees above the horizon, so at 260 m a landmark must stay under about 55 m to show its skull
CITADEL_FACING = (0.0, 60.0)        # its front looks down the start straight
CITADEL_STACKS = (54.0, 14.0, 99.0)  # model x of the smokestacks (mirrored), depth behind the front, crown height
CITADEL_FLAME = 2.8


def riot_citadel(P):
    """The Riot Citadel (a 119 m model, scaled .5): a gothic-industrial fortress with a bone skull between two razor blades, flanking towers, cranes and two smokestacks
    that burn at the top. It closes the view down the 178 m Blade Line (the long start straight) and shows over the Knife Alley stands."""
    x, z = CITADEL
    yaw = math.atan2(CITADEL_FACING[0] - x, CITADEL_FACING[1] - z)
    if not P.put('riot_citadel', 'riot-citadel', x, z, yaw, scale=[CITADEL_SCALE] * 3, spans=True):
        raise RuntimeError('riot citadel has no room')
    P.occupied.append((x, z, 72.0 * CITADEL_SCALE))         # the stacks stand 54 m off the centre: keep every filler out of the whole compound
    c, s = math.cos(yaw), math.sin(yaw)
    sx_, depth, top = CITADEL_STACKS
    for side in (-1, 1):
        lx, lz = side * sx_ * CITADEL_SCALE, -depth * CITADEL_SCALE       # model depth +Y (behind the front) is glTF -Z
        wx, wz = x + lx * c + lz * s, z - lx * s + lz * c
        P.flames.append((wx, top * CITADEL_SCALE, wz, CITADEL_FLAME * CITADEL_SCALE, True))
        P.embers.append((wx, top * CITADEL_SCALE, wz, CITADEL_FLAME * CITADEL_SCALE))


STAGE = (160.0, -140.0)            # the container stage (R02-T03): outside the Driftwall Ring exit and the finale straight, 49 m from the road centre; the nearest corner of its footprint stands 38.5 m from the road edge, 41.8 m from the pit lane
STAGE_FACING = (160.0, -83.0)      # its front looks north at the road: from road level 54 nodes (269-324, about 265 m) see at least 35 % of its front face (REPORTS/R02_T03_evidence/visibility.py, the walls and stands count as blockers)
STAGE_SIZE = (57.0, 23.0)
STAGE_RADIUS = 31.0                # the footprint is 57 x 23 m: keep every filler out of the whole compound


def riot_stage(P):
    """The Riot Container Stage (57 x 23 x 23 m): stacked containers, asymmetric amp walls, a diagonal LED backdrop, a box-truss roof on two lattice towers, LED columns, static sirens and a fan zone.
    A landmark only (no collider: the nearest corner stands 38.5 m from the road edge), placed right after the citadel so every filler rule respects it."""
    x, z = STAGE
    yaw = math.atan2(STAGE_FACING[0] - x, STAGE_FACING[1] - z)
    c, s = math.cos(yaw), math.sin(yaw)
    inside = [item for item in P.items if abs((item['position']['x'] - x) * c - (item['position']['z'] - z) * s) < STAGE_SIZE[0] / 2
              and abs((item['position']['x'] - x) * s + (item['position']['z'] - z) * c) < STAGE_SIZE[1] / 2]
    # It is placed late so the random midground and skyline streams stay as they were; only those background fillers may be taken out of its footprint, anything else standing there is an error.
    for item in inside:
        if not item['id'].startswith(('mid_', 'skyline_')):
            raise RuntimeError('riot container stage footprint is taken by ' + item['id'])
    P.items[:] = [item for item in P.items if item not in inside]
    P.stage_cleared = [item['id'] for item in inside]
    if not P.put('riot_stage', 'riot-container-stage', x, z, yaw, spans=True):
        raise RuntimeError('riot container stage has no room')
    P.occupied.append((x, z, STAGE_RADIUS))


def dress(P, ctx):
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    rng = random.Random(2026)
    P.hardware = press_hardware(P, track, nodes)
    P.machines = []                                 # animated machine parts (fan rotors, hoist loads), filled by razorline_dress_core
    P.flames = []                                   # (x, y, z, scale, inner core)
    P.embers = []                                   # (x, y, z, scale)
    P.crowds = []
    P.pit_crowd = []
    P.moving = []                                   # animated background life (cranes, stage lights, pit crew), filled by razorline_dress_life and the pit dressing
    riot_citadel(P)                                                       # landmark first: every filler rule respects it
    P.hazard_life = traps.dress_hazards(P, ctx, [h for h in track['timed_hazards'] if not h['id'].startswith('core_press')])      # before the filler rules: the nozzle plates and gas racks claim their ground
    # --- RIOT ARENA: scaffold stands on both sides of the straight, burner pylons, banners, speaker towers, the RIFF RACERS gantry
    pit_lo, pit_hi = ctx.zone('pit')
    lo, hi = ctx.zone('arena')
    wall_seq(P, ctx, 'grid_stand', STANDS, pit_lo - 7, pit_hi, 6.0)
    wall_seq(P, ctx, 'arena_stand', STANDS, lo, m['arena_end'], 6.0)
    gantry = P.at_node('finish_gantry', 'riot-gantry', 2, 0, face='back', spans=True)
    if gantry:
        for side in (-1, 1):
            gx, gz, _ = at(nodes, 2, 0, side * GANTRY_TOWER)
            P.flames.append((gx, P.node_y(2) + 15.5, gz, 1.5, True))
            P.embers.append((gx, P.node_y(2) + 15.5, gz, 1.5))
    for node in along(ctx, lo + 6, m['arena_end'] - 4, 28):
        for side in (-1, 1):
            pylon(P, 'arena_pylon', node, side * (P.edge(node) + 3.4))
    kicker = track['ramps'][0]['node']
    for side in (-1, 1):                                                  # burner pylons flank the Riot Kicker's flight path
        pylon(P, 'kicker_pylon', kicker + 3, side * (P.edge(kicker + 3) + 3.4), 1.3, spans=True)
    # CONTAINER KICK: the name board hangs on an arm from a container mast on the driver's left of the straight (x +13.2, opposite the pit: beyond the barrier, so nothing of it stands on or beside the road); the
    # arm is 17.8 m long and carries the board over the free strip between the ramps, 6.9 m up (the chase camera rides at 5.5 m)
    kick_node = kicker - KICK_BEFORE
    if P.at_node('kick_board', 'razor-container-kick', kick_node, KICK_MAST, face='forward', spans=True):
        mx, mz, _ = at(nodes, kick_node, 0, KICK_MAST)
        P.occupied.append((mx, mz, 4.2))                                  # the mast's footprint (5.2 x 6.8 m plate): scenery keeps out
    # service plates flat on the road between the ramps (the bypass): the jump reads as "between service plates" without a single metre of collider, so the free strip stays what it was
    P.at_node('kick_plates', 'razor-kick-plates', kicker, KICK_STRIP, along=KICK_PLATES_ALONG, face='forward', spans=True)
    for k, node in enumerate(along(ctx, lo + 12, m['arena_end'] - 2, 28)):
        for side in (-1, 1):
            name = 'ab'[(k + (side > 0)) % 2]
            # the first three pairs of banners wave: they stand as flags (life entries, a yaw sweep about the pole, speed and phase differ per flag); the rest stay landmarks
            if k < WAVING and P.flag_at_node('riot-flag-' + name, node, side * (P.edge(node) + 2.4), face='road'):
                continue
            P.at_node('arena_banner', 'riot-banner-' + name, node, side * (P.edge(node) + 2.4), face='road')
    for node in straight_nodes(ctx, 46.0, back=0, forward=hi - lo):        # the start straight wraps over the finish line (pit nodes, then arena nodes)
        for side in (-1, 1):
            P.at_node('arena_tower', 'riot-speaker-tower', node, side * (P.edge(node) + 6.0 + 8.6 + 5.0), face='road')
    # --- KNIFE ALLEY: riot walls with crowd platforms on both sides, chevrons on the outside of every flick, burner pylons at the exits
    lo, hi = ctx.zone('alley')
    wall_seq(P, ctx, 'alley_wall', [('riot-alley-stand', 16.4, 6.0)], lo + 1, hi - 1, 5.0)
    for k, node in enumerate(bends(ctx, lo + 1, hi - 1, 15)):
        side = P.outside(node)
        chevron(P, 'alley_chevron', node, side, 2.4, k)
    # --- RAZOR BRIDGE: steel piers under the raised deck, the A-frame arches, chevrons on the kinks, banners
    piers(P, ctx, m['bridge_start'] + 2, m['bridge_end'])
    arches(P, ctx, (m['bridge_top'] + 3, m['razor_neck'] + 2, m['bridge_descent'] - 2))
    bridge(P, ctx)
    for k, node in enumerate(along(ctx, m['bridge_start'] + 3, m['bridge_descent'], 22)):        # flags along the deck edges give the raised road its silhouette
        for side in (-1, 1):
            P.at_node('bridge_flag', ['riot-banner-b', 'riot-banner-a'][(k + (side > 0)) % 2], node, side * (P.edge(node) + 1.6), face='road', spans=True)
    for k, node in enumerate(along(ctx, m['bridge_start'] + 8, m['bridge_descent'] - 6, 66)):   # small burners on the deck
        pylon(P, 'bridge_pylon', node, (1 if k % 2 else -1) * (P.edge(node) + .5), .7, spans=True)
    for k, node in enumerate(along(ctx, m['bridge_start'] - 8, m['bridge_end'], 54)):             # the city rises on the ground beside the bridge
        P.at_node('bridge_city', ['riot-tower-c', 'riot-crane', 'riot-stack', 'riot-stage-tower', 'riot-mast', 'riot-silos'][k % 6], node, (1 if k % 2 else -1) * (P.edge(node) + 40.0),
                  ground=True, face='road', scale=[round(1.0 + .08 * (k % 4), 3)] * 3)
    for k, node in enumerate(bends(ctx, m['bridge_start'], m['bridge_end'], 16, minimum=.02)):
        side = P.outside(node)
        chevron(P, 'bridge_chevron', node, side, 2.4, k)
    # --- CORE PIT: the portal, machine walls with pipes and chains, burner pylons at the exit
    lo, hi = ctx.zone('core')
    lo = m['core_start']                                           # the descent into the pit is part of the zone; the complex starts below it
    P.at_node('core_portal', 'riot-core-portal', lo + 1, 0, face='back', spans=True)
    press_nodes = [h['node'] for h in presses(track)]
    machine_walls(P, ctx, lo, hi, press_nodes)
    for si, side in enumerate((-1, 1)):                            # the descent into the pit runs between machine walls standing on the terrain
        node, k = m['bridge_descent'] + 8, si * 2
        while node < m['core_start']:
            wall_at(P, 'descent_wall', WALLS[k % len(WALLS)], node, side * (P.edge(node) + 5.0), ground=True)
            nxt = ctx.node_after(node, 16.6)
            if nxt <= node:
                break
            node, k = nxt, k + 1
    roof_rigging(P, ctx, lo, hi, press_nodes)
    for k, node in enumerate(bends(ctx, lo + 3, hi, 15, minimum=.02)):
        side = P.outside(node)
        if route_clear(P, node, side * (P.edge(node) + 2.4), 11.0):
            chevron(P, 'core_chevron', node, side, 2.4, k)
    for side in (-1, 1):
        if route_clear(P, hi - 2, side * (P.edge(hi - 2) + 4.4), 6.0):
            pylon(P, 'core_pylon', hi - 2, side * (P.edge(hi - 2) + 4.4), 1.1)
    # --- CATWALK CUT: SHORTCUT boards on the outside of the fork, then the hero structure of the risk jump (razorline_dress_cut)
    cut = next(r for r in track['shortcuts'] if r['id'] == 'catwalk_cut')
    for back in (3, 7):
        node = ctx.node_before(cut['node'], back * 4.8)
        P.at_node('shortcut_board', 'riot-shortcut-board', node, -(P.edge(node) + 3.2), face='road', spans=True)
    dress_cut(P, ctx)
    dress_cutline(P, ctx)                                                  # R02-T05: the container lane across the ring's yard
    lo, hi = ctx.zone('detour')
    for k, node in enumerate(bends(ctx, lo + 1, hi - 1, 14, minimum=.02)):
        side = P.outside(node)
        if route_clear(P, node, side * (P.edge(node) + 2.4), 11.0):          # the outside of the first bend is the mouth of the Catwalk Cut: boards never hide it
            chevron(P, 'detour_chevron', node, side, 2.4, k)
    for node in along(ctx, lo + 2, hi - 2, 26):
        if route_clear(P, node, P.outside(node) * (P.edge(node) + 4.6), 6.0):
            pylon(P, 'detour_pylon', node, P.outside(node) * (P.edge(node) + 4.6), 1.0)
    # --- DRIFTWALL RING: the painted driftwall on the outside of the sweepers, stands behind it, pylons
    lo, hi = ctx.zone('ring')
    for node in along(ctx, lo + 1, hi - 1, 17.0):
        side = P.outside(node)
        P.at_node('ring_wall', driftwall(side), node, side * (P.edge(node) + 1.6 + 1.7), face='road')
    wall_seq(P, ctx, 'ring_stand', STANDS, lo + 10, lo + 70, 6.0, sides=(1,))
    for node in along(ctx, lo + 4, hi - 4, 22):
        pylon(P, 'ring_pylon', node, -P.outside(node) * (P.edge(node) + 4.6), 1.15)
    # --- RIOT FINALE: stands, banners and flames lead back into the arena
    lo, hi = ctx.zone('finale')
    out_of_pit_lane(track, wall_seq(P, ctx, 'finale_stand', STANDS, lo + 6, hi - 4, 6.0))
    for k, node in enumerate(bends(ctx, lo + 1, hi - 1, 13, minimum=.02)):
        side = P.outside(node)
        chevron(P, 'finale_chevron', node, side, 2.4, k)
    for k, node in enumerate(along(ctx, lo + 4, hi - 2, 18)):
        pylon(P, 'finale_pylon', node, P.outside(node) * (P.edge(node) + 3.4), 1.1)
        P.at_node('finale_banner', ['riot-banner-a', 'riot-banner-b'][k % 2], node, -P.outside(node) * (P.edge(node) + 2.4), face='road')
    dress_pit(P, ctx)                                                      # Round 4: the pit lane's walls, garages, gantries, platforms and crew
    seal_mouths(P, track, kinds=('corridor', 'bridge'), connectors=True)      # the Catwalk Cut is a bridge route: its mouths left a pocket the end trials of the Thunderforge pass found (2 of 12)
    plazas(P, track, rng)
    ground_patches(P, track, rng)
    midground(P, ctx, rng)
    trackside(P, ctx, rng)
    overhead(P, ctx)
    lamp_posts(P, ctx)
    breakneck(P, ctx)
    skyline(P, track, rng)
    riot_stage(P)                                                          # second hero landmark (R02-T03), after the random skyline so that stream (and the smokestacks the life entries follow) stays as it was
    from tracks import razorline_dress_crowd as crowd
    crowd.crowds(P, ctx)                                                   # animated riot terraces: only where the landmarks left room
    background.far_cranes(P, ctx)                                          # background life (razorline_dress_life.py): slewing cranes and the chase of stage lights
    background.stage_lights(P, ctx)
    background.stack_smoke(P)
    return P


ROOT = Path(__file__).resolve().parents[3]


PUDDLE_LIGHT = .5                         # m over the road, like the Cathedral puddle lights (cathedral_dress.PUDDLE_LIGHT)


def puddle_light_pools(pool):
    """Sprint 6 R02-T14: a cold-steel light pool over every puddle of the rain data (`weather.json` puddles.razorline_riot). The road shader adds the pool's reflection to standing water
    nine tenths again as strongly as to wet asphalt (lowpoly.fp `pool_spec`, factor .9 + 1.8 * puddle), so a puddle that is a dark patch on dark asphalt gets a glint a driver can read
    before the corner. Static and low priority (under every authored pool). `puddle` names the puddle a pool belongs to: lighting.lua gives the pool the light its puddle is filled (a dry
    road or an empty puddle: none, and no light slot taken from another pool). The light hangs PUDDLE_LIGHT over the road: a mirror image lies between the eye and the light, so the
    old light 3.2 m up glinted about 8 m IN FRONT of the water (measured on the Cathedral Circuit, C03-T14)."""
    out = []
    for pu in json.loads((ROOT / 'game/content/foundation/weather.json').read_text())['puddles']['razorline_riot']:
        out.append(dict(pool(pu['node'], 0, pu['lateral'], PUDDLE_LIGHT, [.74, .86, 1], 9.0, .40, 1.4, .0, .0), puddle=pu['node']))      # both count nodes from 1 (layout_features.at, puddles.build)
    return out


def light_pools(P, ctx):
    m, nodes = ctx.marks, ctx.nodes

    def pool(node, along_, lateral, y, color, radius, intensity, priority, energy=.35, pulse=.25):
        x, z, _ = at(nodes, node, along_, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    pools = [pool(1, 14, 0, 7.0, [1, .62, .46], 22, 2.2, 3.4, .35, .2),
             pool(m['alley_start'] + 8, 0, 0, 5.0, [1, .40, .30], 14, 1.9, 2.2, .35, .25),
             pool(m['razor_neck'] + 2, 0, 0, 9.0, [1, .35, .30], 18, 2.2, 2.8, .4, .3),
             pool(m['bridge_top'] + 3, 0, 0, 9.0, [1, .40, .32], 16, 2.0, 2.4, .4, .3),
             pool(m['press_a'], 0, 0, 5.0, [1, .55, .22], 14, 2.2, 2.2, .4, .3),
             pool(m['press_b'], 0, 0, 5.0, [1, .55, .22], 14, 2.2, 2.2, .4, .3),
             pool(m['ring_end'] - 30, 0, 0, 5.0, [1, .45, .42], 16, 1.8, 2.0, .3, .25),
             pool(m['finale_chicane'], 0, 0, 5.0, [1, .5, .4], 14, 1.9, 2.0, .35, .25),
             pool((m['cut_entry'] + m['cut_exit']) // 2, 0, 0, 6.0, [.88, .90, 1.0], 14, 1.0, 2.0, .2, .1)]     # neutral track light on the safe loop; the shortcut is hot orange
    # Thrash light pass (Sprint 6 R02-T02): two pools per area, palette Crimson / Hazard Yellow / Cold Steel, outside the barrier or high above the deck so no marking, warning
    # lamp or pit sign is washed out. Static glows (no blink, no strobe): the music entry is the same restrained shading the older pools have. Priorities stay under the gantry (3.4).
    def outside(node, side):
        return side * (P.edge(node) + 3.0)
    CRIMSON, YELLOW, STEEL = [1, .16, .20], [1, .78, .12], [.74, .86, 1]
    pools += [
        # Entrance: a diagonal run of light down the start straight, crimson on the left first, hazard yellow on the right a little later, ending at the Knife Alley braking point
        pool(20, 0, outside(20, -1), 4.0, CRIMSON, 18, 2.5, 2.5, .3, .15),
        pool(m['alley_start'] - 4, 0, outside(m['alley_start'] - 4, 1), 4.0, YELLOW, 18, 2.5, 2.5, .3, .15),
        # Setpiece, Razor Bridge: cold steel over the middle of the climb against the crimson beacons, hazard yellow where the deck turns down
        pool((m['bridge_top'] + m['razor_neck']) // 2, 0, 0, 6.5, STEEL, 17, 1.0, 2.5, .25, .1),
        pool(m['bridge_descent'] + 4, 0, outside(m['bridge_descent'] + 4, 1), 4.5, YELLOW, 16, 2.3, 2.5, .3, .15),
        # Finish: hazard yellow on the approach to the knife chicane, crimson over the last corner into the arena
        pool(m['ring_end'] + 20, 0, outside(m['ring_end'] + 20, 1), 4.0, YELLOW, 18, 2.5, 2.5, .3, .15),
        pool(m['finale_chicane'] + 10, 0, 0, 6.0, CRIMSON, 18, 2.3, 2.6, .4, .25)]
    pools += puddle_light_pools(pool)
    return pools + cut_light_pools(ctx) + cutline_light_pools(ctx) + pit_light_pools(P, ctx)


def life(P, ctx):
    out = list(P.hardware) + list(P.hazard_life) + list(P.machines) + crowd_entries(P) + stand_people(P, PEOPLE, PEOPLE_PAIRS) + flag_entries(P, amplitude=.26, speed=.5) + background.entries(P)
    for k, (x, y, z, s, *rest) in enumerate(P.flames):
        # Layered flame: eight outer tongues flicker (stretch/thin, music-deepened), the bright core inside swirls on its own clock. The core is the second model component of a flame:
        # the big flames (gantry towers, blade braziers, the citadel) keep it, of the small pylon flames every third one does (the model budget of the race collection is 256 components).
        out.append(entry(f'flame_{k}', 'flame-riot', x, round(y, 3), z, round(k * .9, 3), scale=round(s, 3),
                         environment_animation=dict(type='flicker', speed=round(1.05 + (k % 5) * .08, 3), amplitude=.17, squash=.55,
                                                    music_gain=.6, phase=round((k % 7) * .137, 3)), unlit=True))
        if (not rest or rest[0]) and (s >= CORE_MIN or k % 3 == 0):
            out.append(entry(f'flame_core_{k}', 'flame-riot-core', x, round(y, 3), z, 0, scale=round(s * 1.05, 3),
                             environment_animation=dict(type='rotate', axis='y', speed=round(.8 + (k % 4) * .12, 3), phase=round((k % 5) * .2, 3)), unlit=True))
    for k, (x, y, z, s) in enumerate(P.embers):
        out.append(entry(f'embers_{k}', 'ember-riot', x, round(y + .5, 3), z, round(k * 1.3, 3), scale=round(s * .8, 3), unlit=True,
                         environment_animation=dict(type='scroll', axis='y', speed=.7, distance=5.0, phase=round(.31 * k, 2), minimum_energy=.2)))
    return out
