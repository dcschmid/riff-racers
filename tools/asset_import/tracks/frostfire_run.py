"""FROSTFIRE RUN (track 5, id `frostfire_run`): ice meets fire, the finale of the first demo. About 2.5 km of mountain road, 28 m of height.

The lap follows the concept map (docs/handover-track-5/concept-map.jpg): the FROSTFIRE GATE and the pit lane on the top side, the FROZEN FANG (a fast wide pass with a frozen lake) down the
west flank, the SPLIT RUNE PASS (HIGH ROAD over the ledge, LOW ROAD around the waterfall), DRAGON'S MAW (the road runs through the skull), the INFERNO RIFT with the FROSTFIRE LEAP
over the lava, the FROSTFIRE COLLAPSE with the GLACIER CUT, and the VALHALLA DESCENT back to the gate. The lap runs counter-clockwise seen from above (left turns): turns are written
as the driver sees them, `R()` turns right and `Lf()` turns left; the game mirrors the plan view, so a positive Path angle is a LEFT turn on screen (see machine_reign.py).

Levels (road height above the grid): A grid / start straight 0, B Frozen Fang 0..7, C Split Rune Pass 7..4 (the High Road deck rises 9 m above it), D Dragon's Maw 4, E Inferno Rift 4..6,
F Frostfire Collapse 6..24 (the glacier shelf at 13), G Valhalla summit 27, H Valhalla Descent 27..0. Everything is positioned by node marks, so retuning a section moves its gates,
pads, ramps, routes and dressing with it.
"""
import math
from layout_path import Path as Line, ease_grade
import pit_data
from tracks import frostfire_run_cuts as cuts
from tracks import frostfire_run_pit
from tracks import frostfire_run_hazards as traps

META = dict(id='frostfire_run', world_id='metal', laps=3, max_grid_size=12, width=22, shoulder=4)
SECTIONS = {
    'start': ('FROSTFIRE GATE', 'The grid and the start straight under the Frostfire Gate, the pit lane beside it'),
    'fang': ('FROZEN FANG', 'A fast, wide ice pass: frozen waterfalls, a frozen lake, then the technical corner'),
    'split': ('SPLIT RUNE PASS', 'HIGH ROAD over the ledge or LOW ROAD around the waterfall'),
    'maw': ('DRAGON\'S MAW', 'Through the skull: frost turns to dark rock and the first embers'),
    'rift': ('INFERNO RIFT', 'Lava rivers, basalt and the FROSTFIRE LEAP over the rift'),
    'collapse': ('FROSTFIRE COLLAPSE', 'Ice walls beside lava, steam, and the GLACIER CUT through the crevasse'),
    'valhalla': ('VALHALLA DESCENT', 'The summit with the whole landscape, then the great descent to the gate'),
    'pit': ('START GRID', 'The grid in front of the Frostfire Gate'),
}
START = (0.0, 0.0, 0.0)
GUESS = (60.0, 30.0, 0.0)
BOUNDS = [(0, 600), (0, 300), (-60, 60)]
SKY = 'night-sky-frostfire'
KIT = ()
BARRIER_KIT = ('ff-barrier-a', 'ff-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 220.0
BPM = 140

LAKE = 24.0                                  # the frozen lake straight on the west flank
COLLAPSE_LEAD = 35.0
SPLIT_APPROACH, SPLIT_RUN_OUT, GLACIER_APPROACH, GLACIER_RUN_OUT = 48.0, 36.0, 16.0, 14.0       # straights that carry the widening / narrowing at the forks
FORK_WIDTH, LEAP_WIDTH, GLACIER_WIDTH, PIT_WIDTH = 32.0, 28.0, 24.0, 30.0     # road width at the three forks (the road widens before each fork and narrows after each merge)
FANG_TOP, SPLIT_LOW, MAW_Y, RIFT_Y, SHELF, SUMMIT = 7.0, 4.0, 4.0, 6.0, 13.0, 27.0
# F05-T01: the three big slopes began and ended in one node (steps of 9.6 pp at both ends of the summit climb, 7.2 at both ends of the Valhalla Descent, 3.7 in the corner out of the rift). Each window
# re-profiles only the heights between two nodes: grade 0 -> G over the first ramp, constant G, G -> 0 over the last one. Plan, node count, widths, caps and the levels stay; the windows end ON nodes whose
# height is fixed: the merge of the Frostfire Leap, the glacier shelf with the Glacier Cut, the flat summit under the Valhalla kickers, the foot of the descent before the pit entry. The summit climb
# begins at the merge of the Glacier Cut and ends one node onto the summit: 24 m more length, so it gets only .2 pp steeper. Name, first node (mark, offset), last node, metres (first, last ramp).
HEIGHT_EASE = (('rift_to_shelf', 'rift_corner', 0, 'shelf_start', 0, (30.0, 30.0)),
               ('summit_climb', 'glacier_exit', 0, 'summit', -3, (24.0, 30.0)),
               ('valhalla_descent', 'summit', 0, 'descent_foot', 0, (30.0, 36.0)))

# GLACIER SHELF HOP (jump J2, Sprint 6 F05-T08): the summit road is a shelf 27 m above the ground, and a crevasse cuts into it from the driver's left. The risk ramp fills the inside lane from 7 m to the
# edge of the road and jumps over it; the rest of the road stays: a 9 m free lane through the middle and the wide safe ramp on the right. The crevasse is a deck gap (track_geometry.deck_gap) with a floor of
# its own 6 m down: whoever is too slow drops onto that floor and the off-track watchdog puts the kart back beside it.
# Metres behind node 280 (the end of the climbing bend, where the 40 m of flat summit begin): `nodes` = where the nodes 281-286 of the hop stand (respace_summit): 283 the middle of the ramps, 284 their lip,
# 285 the middle of the crevasse, 286 its far edge, 17 m into the sweeper. From lip to far edge 29 m between the nodes, 27 m in the lane of the ramp (the edge follows the bend).
HOP = dict(nodes=(10.0, 16.5, 23.0, 28.0, 42.5, 57.0), sweeper=140.0, straight=40.0, ramp_length=10.0, inner=7.0, offset=9.5, safe_offset=-6.5, width=5.0, height=2.6, impulse=9.6, floor=21.0, ai_min_speed=20.0)


def respace_summit(track):
    """Move the nodes 281-290 along the line and the height profile they already lie on, so that the hop has a node at the lip and one at the far edge of its crevasse. No node is added and the last dressing step
    does it (frostfire_run_dress_hop): gates, recovery points, chunks and every piece of scenery keep their places."""
    points, first = track['points'], track['marks']['summit'] - 4                  # node 280, the start of the straight
    a, b, end = points[first - 1], points[first + 3], points[first + 10]           # 280, 284 (the straight ends), 291 (the sweeper ends)
    yaw, radius, run = math.atan2(b['x'] - a['x'], b['z'] - a['z']), HOP['sweeper'], HOP['straight']
    whole, lead = arc_length(28, radius), HEIGHT_EASE[2][5][0]
    grade = (b['y'] - end['y']) / (whole - lead / 2)
    rest = [HOP['nodes'][-1] + (run + whole - HOP['nodes'][-1]) * k / 5 for k in range(1, 5)]
    x0, z0, y0 = b['x'], b['z'], b['y']
    for point, s in zip(points[first:first + 10], (*HOP['nodes'], *rest)):
        s -= run
        if s <= 0:
            x, z = x0 + math.sin(yaw) * s, z0 + math.cos(yaw) * s
            y = y0
        else:
            x, z = x0 + radius * (math.cos(yaw) - math.cos(yaw + s / radius)), z0 + radius * (math.sin(yaw + s / radius) - math.sin(yaw))
            y = y0 - (grade * s * s / (2 * lead) if s < lead else grade * (s - lead / 2))
        point.update(x=round(x, 4), z=round(z, 4), y=round(y, 3))
    points[first + 5]['y'] = round(points[first + 5]['y'] - .01, 3)               # 286: a part of the change of slope moves to the joint before it (road_steps stays under 3.5 cm on the middle line)


def arc_length(angle, radius):
    return math.radians(abs(angle)) * radius


def build(free):
    """The lap as the driver drives it. Free parameters (closure): the descent straight, the straight along the west flank, a closing angle."""
    run_a, run_w, closing = free                                                # run_w: the straight on the Collapse row after the Glacier Cut (closes the east-west extent)
    p = Line(*START, 'start', elevation=True)

    def to(y, length):
        """Grade (rise per metre) that reaches height `y` after `length` metres from the current height."""
        return (y - p.y) / length

    def R(angle, radius, width, speed, grade=0.0, **kw):
        p.arc(-angle, radius, width, speed, rise=round(grade * arc_length(angle, radius), 3) or None, **kw)

    def Lf(angle, radius, width, speed, grade=0.0, **kw):
        p.arc(angle, radius, width, speed, rise=round(grade * arc_length(angle, radius), 3) or None, **kw)

    def straight(length, width, speed, grade=0.0, **kw):
        p.straight(length, width, speed, rise=round(grade * length, 3) or None, **kw)
    p.start(width=24, speed=27)                                                # node 1: the finish line
    # START: the grid straight beyond the line, flat
    straight(190, 24, 27, step=12.0)
    p.mark('start_end')
    # FROZEN FANG: the first corner is a wide fast sweeper, the west flank rises to 7 m with the frozen lake, the SW corner is the technical part
    g = to(FANG_TOP, arc_length(90, 100) + 20 + arc_length(24, 150) + LAKE + arc_length(20, 120) + 20 + arc_length(90, 60))
    Lf(90, 100, 24, 27, g, section='fang', step=10.0)
    p.mark('fang_start')
    straight(20, 24, 27, g, step=10.0)
    R(24, 150, (24, 28), 26, g, step=10.0)
    p.mark('lake_start')
    straight(LAKE, 28, 25, g, step=12.0)
    p.mark('lake_end')
    Lf(20, 120, (28, 20), 23, g, step=10.0)
    straight(20, 20, 22, g, step=10.0)
    Lf(90, 60, (18, 24), 19, g, step=7.0)                                       # the technical left hander already opens up toward the fork
    p.mark('fang_end')
    # SPLIT RUNE PASS: the road bulges to the outside around the waterfall (LOW ROAD); the HIGH ROAD crosses the inside. The road itself announces the fork: it widens from 20 to 32 m over the last
    # 60 m of the approach (a lane for the High Road opens on its inner side), narrows again over the first bend of the Low Road, and mirrors that at the merge.
    straight(SPLIT_APPROACH, (24, FORK_WIDTH), 24, section='split', step=6.0)
    p.mark('split_entry')
    dy = to(SPLIT_LOW, arc_length(72, 48) * 4)
    R(72, 48, (FORK_WIDTH, 22), 23, dy, step=6.0)
    Lf(144, 48, 22, 23, dy, step=8.0)
    R(72, 48, (22, FORK_WIDTH), 23, dy, step=6.0)
    p.mark('split_exit')
    straight(SPLIT_RUN_OUT, (FORK_WIDTH, 22), 25, step=4.0)
    # DRAGON'S MAW: the road runs through the skull and the jaw
    straight(60, 22, 25, section='maw', step=10.0)
    p.mark('maw_entry')
    straight(70, 20, 24, step=10.0)
    p.mark('maw_exit')
    straight(20, (20, 18), 24, step=10.0)
    # INFERNO RIFT: the run-up with its boost pad, then the loop around the lava rift (the FROSTFIRE LEAP crosses it). The run-up widens over its last 55 m (the direct line opens on the outside of the
    # loop), the loop starts wide and narrows through its first bend; the merge mirrors it.
    gr = to(RIFT_Y, 110)
    straight(55, 18, 25, gr, section='rift', step=11.0)
    straight(55, (18, LEAP_WIDTH), 25, gr, step=5.0)
    p.mark('leap_entry')
    Lf(90, 38, (LEAP_WIDTH, 16), 21, step=5.0)
    R(180, 38, 16, 21, step=8.0)
    Lf(90, 38, (16, LEAP_WIDTH), 21, step=5.0)
    p.mark('leap_exit')
    straight(40, (LEAP_WIDTH, 18), 24, step=4.0)
    rift_corner = len(p.nodes)
    gx = to(SHELF, arc_length(90, 70) + 35 + arc_length(24, 110))
    Lf(90, 70, 18, 22, gx, step=10.0)                                         # the SE corner into the Collapse, already climbing
    # FROSTFIRE COLLAPSE: up the east flank to the glacier shelf, the Glacier Cut loop, then up to the summit
    straight(COLLAPSE_LEAD, 18, 23, gx, section='collapse', step=10.0)
    R(24, 110, (18, 22), 23, gx, step=8.0)                                              # the Collapse row runs down toward the west: room for the Valhalla Descent
    p.mark('shelf_start')
    straight(GLACIER_APPROACH, (22, GLACIER_WIDTH), 23, step=3.0)                           # the shelf road widens: the crevasse opens on the inside of the first bend
    p.mark('glacier_entry')
    Lf(75, 30, (GLACIER_WIDTH, 17), 20, step=4.0)
    R(150, 30, 17, 20, step=7.0)
    Lf(75, 30, (17, GLACIER_WIDTH), 20, step=4.0)
    p.mark('glacier_exit')
    straight(GLACIER_RUN_OUT, (GLACIER_WIDTH, 20), 23, step=2.0)
    gs = to(SUMMIT, run_w + arc_length(24, 110) + arc_length(90, 60))
    straight(run_w, (20, 18), 24, gs, step=5.0)
    Lf(24, 110, 18, 24, gs, step=10.0)
    Lf(90, 60, (20, 24), 24, gs, step=6.0)                                     # opens up into the summit plateau (24 m)
    # VALHALLA DESCENT: the summit, then the great descent toward the gate
    straight(40, 24, 25, section='valhalla', step=10.0)
    p.mark('summit')
    gd = to(0.0, arc_length(28, 140) + arc_length(44, 115) + arc_length(42, 130) + arc_length(34, 130) + run_a)
    Lf(28, 140, 24, 27, gd, step=10.0)
    R(44, 115, 22, 26, gd, step=10.0)
    Lf(42, 130, 22, 27, gd, step=10.0)
    R(34, 130, 22, 27, gd, step=10.0)
    p.mark('descent_end')
    p.straight(run_a, 22, 28, rise=-p.y, step=12.0)
    descent_foot = len(p.nodes)
    Lf(8 + closing, 160, (22, PIT_WIDTH), 27, step=5.0)                        # the last corner opens up: the pit lane leaves from a road that has visibly widened                                    # the last corners end in a long fast kink into the grid straight
    p.mark('last_corner')
    straight(128, (PIT_WIDTH, 24), 27, section='pit', step=8.0)
    counted = dict(rift_corner=rift_corner, descent_foot=descent_foot)
    for _, a, da, b, db, ramp in HEIGHT_EASE:
        window = p.nodes[(counted.get(a) or p.marks[a]) + da - 1:(counted.get(b) or p.marks[b]) + db]
        ease_grade(window, window[0]['y'] - window[-1]['y'], ramp)
    return p


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['split_entry'], m['split_exit'] + 2), (m['leap_entry'], m['leap_exit'] + 2), (m['glacier_entry'], m['glacier_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    high = cuts.high_road(ctx)
    leap = cuts.hellfire(ctx)
    glacier = cuts.glacier(ctx)
    vents = cuts.vents(ctx)
    pads = [dict(id='fang_boost', node=m['fang_start'] + 2, radius=5, strength=8, duration=1.0),
            dict(id='maw_boost', node=m['maw_exit'] + 3, radius=5, strength=9, duration=1.0),
            dict(id='leap_boost', node=m['leap_entry'] - 5, radius=5, strength=9, duration=1.0),
            dict(id='glacier_boost', node=m['glacier_exit'] + 1, radius=4, strength=8, duration=.9),
            dict(id='summit_boost', node=m['summit'] - 3, radius=5, strength=8, duration=1.0),
            dict(id='final_boost', node=m['last_corner'] + 6, radius=4, strength=9, duration=1.0)]
    # INFERNO RIFT: the ember lanes on the run-up (rectangular fire pads, staggered), the stronger line toward the Frostfire Leap
    for k, (back, offset) in enumerate(((46, -4.2), (32, 4.2), (20, -4.2))):
        pads.append(dict(id=f'ember_{k + 1}', node=m['leap_entry'] - back // 3, offset=offset, length=9, width=4.4, radius=4, kind='fire', strength=11, duration=1.3))
    zones = [dict(id='ice_lake', kind='frost', **{'from': m['fang_start'] - 6, 'to': m['lake_end'] + 3}, offset=0, width=20.0, grip=.74, steer=1.12, charge=1.4),
             dict(id='ice_shelf', kind='frost', **{'from': m['shelf_start'] - 4, 'to': m['glacier_entry'] - 1}, offset=0, width=11.0, grip=.7, steer=1.12, charge=1.4),
             # THE GLAZE: meltwater from the summit freezes across the descent where its second and third sweeper meet (the S): 30 m of ice, 15 m wide on a 22 m road. The lanes beside it keep their grip, the
             # patch is painted into the road (frost_blend fades it in from the road colour) and two crystal clusters stand at its mouth; a kart that arrives in the middle at the speed of the descent
             # slides wide and has to be caught, one that keeps to the edge or lifts does not notice
             dict(id='ice_glaze', kind='frost', **{'from': m['descent_end'] - 20, 'to': m['descent_end'] - 18}, offset=0, width=15.0, grip=.72, steer=1.12, charge=1.4)]
    # THE GLACIER SHELF HOP (ids valhalla_*): a wide low kicker with road behind it and a narrow high one over the crevasse (HOP)
    kick = m['summit'] - 1
    ramps = [dict(id='valhalla_normal', variant='normal', node=kick, offset=HOP['safe_offset'], length=9, width=9.0, height=1.4, impulse=7.0),
             dict(id='valhalla_risk', variant='risk', node=kick, offset=HOP['offset'], length=HOP['ramp_length'], width=HOP['width'], height=HOP['height'], impulse=HOP['impulse'],
                  ai_hint=dict(min_speed=HOP['ai_min_speed']))]
    gaps = [dict(id='glacier_crevasse', ramp='valhalla_risk', side=1, inner=HOP['inner'], from_node=m['summit'], to_node=m['summit'] + 2, floor=HOP['floor'], built='kit',
                 abutment=dict(below=.2, inset=.12, depth=.4), funnel=dict(start=kick - 3, full=kick - 1))]
    landing = [dict(id='valhalla_risk_landing', ramp='valhalla_risk', node=kick, offset=HOP['offset'], width=8.0, start=32.5, finish=60.0, quality='perfect', boost_strength=9, boost_duration=1.5),
               dict(id='valhalla_normal_landing', ramp='valhalla_normal', node=kick, offset=HOP['safe_offset'], width=10.0, start=18.0, finish=44.0, quality='clean', boost_strength=0, boost_duration=0)]
    ramps += cuts.hellfire_ramps(leap)
    pit = pit_data.build(ctx, frostfire_run_pit)       # the service lane beside the start straight (data only) and the spans of the gates it crosses
    hazards = traps.hazards(ctx)                       # falling ice on the Fang, lava vents on the Rift run-up, steam vents on the Collapse climb (see frostfire_run_hazards.py)
    return dict(
        boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[high, leap, glacier, vents], grip_zones=zones, pitlane=pit['pitlane'], gate_spans=pit['gate_spans'], timed_hazards=hazards, deck_gaps=gaps,
        music_triggers=[dict(id='fang_marker', node=m['start_end'], event='frozen_fang_start'), dict(id='maw_marker', node=m['maw_entry'] - 8, event='dragons_maw_approach'),
                        dict(id='descent_marker', node=m['summit'], event='valhalla_descent_start')],
        # Recovery after a fall: a missed jump or a fall from the High Road puts the kart back near the FORK, not into the middle of the bulge it skipped (the nearest road node
        # of a kart that fell late is far along the bulge), so a fall always costs the run it wasted. `respawn_avoid` keeps interval points out of the second half of both bulges.
        respawn_avoid=[(m['split_entry'] + 9, m['split_exit'] - 1), (m['leap_entry'] + 9, m['leap_exit'] - 1)] + [(h['node'] - 6, h['node'] + 2) for h in hazards if not h.get('route')],
        corner_miter=True,                             # road, deck and barrier pieces reach to the mitre on the outside of a bend (no wedge-shaped holes, no gaps in the barrier)
        true_slope=True,                               # the slabs of a bend on a slope lie at the grade of the lap: no step from slab to slab on the climbs and the descent (track_geometry.slab_on_slope)
        # `leap_mid` is the fork of the Lava Vent Bypass (F05-T06, one node further on than before): the way back for whoever is lost on the bypass or misses the leap, still in the first quarter of the loop
        extra_respawns={'high_mid': m['split_entry'] + 6, 'high_landing': ctx.node_after(m['split_exit'], 4),
                        'leap_mid': m['vent_entry'], 'leap_landing': ctx.node_after(m['leap_exit'], 4),
                        'glacier_mid': (m['glacier_entry'] + m['glacier_exit']) // 2, 'maw_mid': (m['maw_entry'] + m['maw_exit']) // 2,
                        'summit': m['summit'], 'lake_mid': m['lake_start']},
        palette=dict(asphalt=[.19, .21, .27], curb_a=[.58, .88, 1.0], curb_b=[1.0, .46, .12], ground=[.30, .36, .48],
                     deck=[.14, .16, .21], dash=[.90, .92, .98], pier=[.22, .25, .32], fascia=[.12, .14, .19],
                     # route deck / ramp surfaces: frosted timber and dark steel with ember-orange edges and a pale centre mark
                     bridge_deck=[.22, .24, .30], bridge_edge=[1.0, .50, .14], bridge_center=[.78, .90, 1.0], bridge_post=[.30, .27, .26],
                     ramp_deck=[.18, .19, .25], ramp_edge=[1.0, .52, .16], ramp_mark=[.90, .94, 1.0],
                     # the pit lane floor: darker service stone, grey apron, orange edges, painted white / yellow lines
                     pit_apron=[.30, .33, .40], pit_edge=[1.0, .48, .14], pit_line=[.92, .95, 1.0], pit_box=[.96, .76, .26],
                     pit_edge_smooth=True,
                     frost_blend=True, frost_core=[.10, .36, .53], frost_light=[.32, .68, .78], frost_rail=[.82, .97, 1.0],      # the ice of the frost zones: irregular floes that begin before the grip changes (tools/asset_import/winter_paint.py, F05-T14); far from the colour of the road, so ice is ice and never a slightly lighter asphalt
                     edge_bed=[.02, .022, .032],                                                  # the dark strip under the edge lines: no snow lies on it, so orange and ice blue keep a dark neighbour when the road turns white
                     deck_lift=.025,                                                              # route decks and corridor floors that overlap the asphalt stand 2.5 cm above it (no z-fighting)
                     deck_nosing=False,                                                         # the High Road's climb is a plain plate (the rungs of the stone gallery read as a ladder)
                     # plate architecture (tools/blender/circuit_masonry.py, 'steel': the variant for dark plate and rune iron, not only industry): the colour language of the lap is the one of the other
                     # metal tracks. Yellow and black = a shortcut or a warning (the painted lane and arrows at every fork and merge, the barrier terminals, the hatched gore of the Valhalla kickers),
                     # red-orange = danger (hazard footprints, the risky ramp), ice blue = the safe ramp. Route decks are rune-forged plate with ember edges; the twin ramps stand on iron bodies.
                     masonry='steel', kerb_a=[.95, .74, .10], kerb_b=[.07, .07, .08], corridor_floor=[.15, .17, .23], corridor_sill=[.34, .38, .48], corridor_seam=[.07, .08, .12],
                     route_mark=[.95, .74, .10], route_glow=[1.0, .66, .16], plate_bolt=[.50, .56, .66], plate_light=[.32, .38, .50], approach=[.22, .25, .33],
                     ramp_body=[.14, .16, .22], ramp_safe=[.30, .70, 1.0], ramp_risk=[1.0, .30, .08], ramp_edge_normal=[.30, .70, 1.0], ramp_edge_risk=[1.0, .34, .09],
                     hazard_gold=[1.0, .34, .08], hazard_field=[.07, .07, .11],
                     merge_paint=True))          # where a corridor lies on the asphalt its lane is painted, no steel plates and raised kerbs on the road (as on Thunderforge, Sprint 6 T04-T15)


from tracks.frostfire_run_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
