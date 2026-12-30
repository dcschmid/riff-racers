"""THUNDERFORGE (track 4, id `machine_reign`): a heavy-metal racing circuit through an active mountain forge, about 2.4 km, 30 m of climb.

The lap follows the concept card (docs/handover-track-4/thunderforge-concept.jpg): the grid and the pit straight at the foot of the mountain, the LIGHTNING CLIMB up the west
flank, the RISK JUMP over the BROKEN BRIDGE, the CLIFF RUN along the cliff tops, THE FORGE (a furnace hall with the ANVIL PASSAGE through it), the FORGE DROP down the east side,
THE HAMMER (twin ramps), the MAINTENANCE TUNNEL (a cut through a hairpin) and THUNDER RUN back to the grid. Turns are written as the driver sees them: `R()` turns right,
`Lf()` turns left. The game mirrors the plan view (a positive Path angle is a LEFT turn on screen), which is why `R()` passes a negative angle and why the pit lane,
which the shared builder puts on the plan-left of the start straight, ends up on the driver's right, exactly where the concept card has its garages.

Levels (road height above the grid): A grid and pit straight 0, B climb 0..22.4, C bridge plateau 22.4, D cliff run 22.4..30, E forge 30, F drop 30..12, G hammer and tunnel 12,
H thunder run 12..0. Everything is positioned by node marks, so retuning a section moves its gates, pads, ramps, routes and dressing with it.
"""
import math
from layout_path import Path as Line, ease_grade
import pit_data
from tracks import machine_reign_cuts as cuts
from tracks import machine_reign_hazards as traps
from tracks import machine_reign_pit

META = dict(id='machine_reign', world_id='metal', laps=3, max_grid_size=12, width=20, shoulder=4)
SECTIONS = {
    'start': ('START / FINISH', 'The THUNDERFORGE gate over the line, the pit lane beside the start straight'),
    'climb': ('LIGHTNING CLIMB', 'A narrow road up the west flank: rock wall on one side, the gorge on the other'),
    'bridge': ('STORMWALK', 'The Stormwalk Connector: a crosswind and a jump over the collapsed bridge, or the safe road around the gorge'),
    'cliff': ('CLIFF RUN', 'Wide, fast sweepers along the cliff tops with the forge ahead'),
    'forge': ('THE FORGE', 'Around the furnace hall, or the tight Anvil Passage through it'),
    'drop': ('FORGE DROP', 'The steep run down the east side with the lower track in view'),
    'hammer': ('THE HAMMER', 'The twin ramps: a wide safe ramp and a narrow high one'),
    'tunnel': ('MAINTENANCE TUNNEL', 'A hairpin, or the narrow maintenance tunnel through it'),
    'thunder': ('THUNDER RUN', 'Fast S-bends downhill, a long straight and the last corner'),
    'pit': ('START GRID', 'The grid in front of the THUNDERFORGE gate'),
}
START = (0.0, 0.0, 0.0)
GUESS = (60.0, 160.0, 0.0)
BOUNDS = [(10, 600), (60, 500), (-60, 60)]
SKY = 'night-sky-thunder'
KIT = ()
BARRIER_KIT = ('tf-barrier-a', 'tf-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 220.0
BPM = 120

CLIMB, PLATEAU, CLIFF_TOP, FORGE_Y, FLOOR_Y = 22.4, 22.4, 30.0, 30.0, 12.0
# T04-T01: every slope of the lap began and ended in one node (steps of 8.3 pp at both ends of the climb, 7.4 at the Forge Drop, 5.8 at Thunder Run, 3.2 on the Cliff Run). Each window re-profiles
# only the heights between two nodes: grade 0 -> G over `ramp` m, constant G, G -> 0. Plan, node count, widths, caps and the levels stay; the windows end ON nodes whose height is fixed (the flat grid
# straight, the fork and the merge of the Broken Bridge, the level forge, hammer and tunnel floors, the foot of the last straight). Name, first node (mark or a node counted in build(), offset), last node, metres.
HEIGHT_EASE = (('lightning_climb', 'start_end', 0, 'bridge_entry', 0, (30.0, 45.0)),    # up to the fork instead of two nodes before it: 30 m more length, so the climb keeps its 8.5 %; the last nodes stand 15 m apart
               ('cliff_run', 'bridge_exit', 2, 'furnace_entry', -2, 30.0),
               ('forge_drop', 'drop_start', 0, 'hammer_floor', 0, 36.0),                # one slope of 9.2 % instead of 7.4 -> 10.7 -> 7.4 %
               ('thunder_run', 'tunnel_end', 0, 'thunder_foot', 0, 30.0))


def arc_length(angle, radius):
    return math.radians(abs(angle)) * radius


def build(free):
    """The lap as the driver drives it. Free parameters (closure): the straight before the last corner, the grid straight, a closing angle."""
    run_a, run_c, closing = free
    p = Line(*START, 'start', elevation=True)

    def R(angle, radius, width, speed, grade=0.0, **kw):
        """Turn right (as the driver sees it); `grade` is the slope in m per m (rise = grade * arc length)."""
        p.arc(-angle, radius, width, speed, rise=round(grade * arc_length(angle, radius), 3) or None, **kw)

    def Lf(angle, radius, width, speed, grade=0.0, **kw):
        p.arc(angle, radius, width, speed, rise=round(grade * arc_length(angle, radius), 3) or None, **kw)

    def straight(length, width, speed, grade=0.0, **kw):
        p.straight(length, width, speed, rise=round(grade * length, 3) or None, **kw)
    p.start(width=22, speed=27)                                                # node 1: the finish line
    # START / FINISH: the pit straight, flat
    straight(196, 22, 27, step=12.25)
    p.mark('start_end')
    # LIGHTNING CLIMB: 0 -> 22.4 m at about 7.7 %, narrow
    g = CLIMB / (sum(arc_length(a, r) for a, r in ((80, 66), (35, 52), (60, 48), (30, 52), (60, 48))) + 20)
    R(80, 66, (22, 16), (27, 23), g, section='climb', step=8.0)
    Lf(35, 52, 16, 22, g, step=7.0)
    R(60, 48, 16, 21, g, step=7.0)
    Lf(30, 52, 16, 22, g, step=7.0)
    straight(20, 16, 23, g, step=10.0)
    R(60, 48, 16, 22, g, step=7.0)
    # RISK JUMP: the bridge plateau; the safe loop around the gorge (the Broken Bridge cuts across it)
    straight(30, (16, 18), 24, section='bridge', step=15.0)
    p.mark('bridge_entry')
    Lf(80, 36, 18, 22, step=8.0)
    R(160, 36, 18, 22, step=8.0)
    Lf(80, 36, 18, 22, step=8.0)
    p.mark('bridge_exit')
    straight(20, 18, 24, step=10.0)
    # CLIFF RUN: 22.4 -> 30 m, fast and wide
    gc = (CLIFF_TOP - CLIMB) / (arc_length(60, 60) + 16 + arc_length(105, 88))
    Lf(60, 60, (18, 20), 24, gc, section='cliff', step=8.0)
    p.mark('cliff_straight')
    straight(16, 20, 26, gc, step=8.0)
    R(105, 88, 20, 26, gc, step=10.0)
    # THE FORGE: flat at 30 m; the furnace hall loop, and the Anvil Passage (route `furnace_cut`) through it
    straight(18, (20, 16), 24, section='forge', step=9.0)
    p.mark('furnace_entry')
    R(70, 30, 16, 20, step=7.0)
    Lf(140, 30, 16, 20, step=7.0)
    R(70, 30, 16, 20, step=7.0)
    p.mark('furnace_exit')
    straight(18, 16, 24, step=9.0)
    # FORGE DROP: 30 -> 12 m; the straight is the steep part
    weights = ((45, 80, .9), (None, 44, 1.3), (30, 70, .9), (75, 62, .9))
    gd = (FORGE_Y - FLOOR_Y) / sum((arc_length(a, r) if a else r) * w for a, r, w in weights)
    p.mark('drop_start')
    R(45, 80, 18, 25, -gd * .9, section='drop', step=10.0)
    straight(44, 18, 26, -gd * 1.3, step=11.0)
    Lf(30, 70, 18, 25, -gd * .9, step=9.0)
    R(75, 62, 18, 25, -gd * .9, step=8.0)
    hammer_floor = len(p.nodes) + 1                                            # the first node of the hammer section
    # THE HAMMER: flat at 12 m, the west leg, the left U-turn and the east leg with the twin ramps
    R(90, 44, 18, 24, section='hammer', step=8.0)
    straight(28, 18, 24, step=9.5)
    Lf(180, 34, (18, 20), 20, step=7.0)
    straight(40, 20, 24, step=10.0)
    p.mark('hammer_ramp')
    straight(56, 20, 25, step=11.2)
    p.mark('hammer_end')
    # MAINTENANCE TUNNEL: a tight switchback around a rock bluff, and the narrow tunnel straight through it; then the hairpin that turns the lap back west
    straight(12, (20, 16), 22, section='tunnel', step=6.0)
    p.mark('tunnel_entry')
    R(70, 21, 14, 17, step=6.5)
    Lf(140, 21, 14, 17, step=6.5)
    R(70, 21, 14, 17, step=6.5)
    p.mark('tunnel_exit')
    straight(12, (14, 16), 20, step=6.0)
    R(180, 28, 16, 18, step=7.0)
    straight(14, 16, 20, step=7.0)
    tunnel_end = len(p.nodes)
    # THUNDER RUN: 12 -> 0 m, three fast S-bends downhill, then the straight and the last corner
    gt = FLOOR_Y / (arc_length(120, 46) + arc_length(60, 60) + arc_length(30, 52) + run_a)
    Lf(120, 46, 18, 24, -gt, section='thunder', step=9.0)
    R(60, 60, 18, 25, -gt, step=10.0)
    Lf(30, 52, 18, 25, -gt, step=9.0)
    p.mark('thunder_straight')
    p.straight(run_a, 20, 27, rise=-p.y, step=12.0)                      # the rest of the descent: the lap height closes exactly
    thunder_foot = len(p.nodes)
    R(90 + closing, 65, 20, 24, step=9.0)
    p.mark('last_corner')
    straight(run_c, 22, 27, section='pit', step=12.0)
    counted = dict(hammer_floor=hammer_floor, tunnel_end=tunnel_end, thunder_foot=thunder_foot)
    for _, a, da, b, db, ramp in HEIGHT_EASE:
        window = p.nodes[(counted.get(a) or p.marks[a]) + da - 1:(counted.get(b) or p.marks[b]) + db]
        ease_grade(window, window[0]['y'] - window[-1]['y'], ramp)
    return p


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['bridge_entry'], m['bridge_exit'] + 2), (m['furnace_entry'], m['furnace_exit'] + 2), (m['tunnel_entry'], m['tunnel_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    pads = [dict(id='climb_boost', node=m['start_end'] - 3, radius=4, strength=8, duration=1.0),
            dict(id='cliff_boost', node=ctx.node_after(m['cliff_straight'], 18), radius=5, strength=8, duration=1.0),
            dict(id='forge_boost', node=m['furnace_exit'] + 1, radius=4, strength=8, duration=.9),
            dict(id='thunder_boost', node=ctx.node_after(m['thunder_straight'], 24), radius=5, strength=8, duration=1.0),
            dict(id='final_boost', node=m['last_corner'] + 5, radius=4, strength=9, duration=1.0)]
    hammer = m['hammer_ramp']
    # ANVIL HOP, jump J2 (Sprint 6 T04-T08): the risk ramp leaps over a service platform with an anvil (machine_reign_dress_cuts.anvil_hop), the free strip between the ramps is the way round
    # THE HAMMER: the safe ramp is wide and low, the risky one narrow, high and long (the left one on the driver's side that the concept card shows); both land on the long flat run
    ramps = [dict(id='hammer_normal', variant='normal', node=hammer, offset=-5.5, length=9, width=9.0, height=2.6, impulse=8.2),
             dict(id='hammer_risk', variant='risk', node=hammer, offset=6.0, length=12, width=5.0, height=4.6, impulse=11.6)]
    landing = [dict(id='hammer_risk_landing', ramp='hammer_risk', node=hammer, offset=6.0, width=8.0, start=40.0, finish=64.0, quality='perfect', boost_strength=9, boost_duration=.5),      # half a second: the hairpin starts 4 m behind the zone (Sprint 6 T04-T08)
               dict(id='hammer_normal_landing', ramp='hammer_normal', node=hammer, offset=-5.5, width=10.0, start=22.0, finish=46.0, quality='clean', boost_strength=0, boost_duration=0)]
    bridge = cuts.bridge(ctx)
    furnace = cuts.furnace(ctx)
    tunnel = cuts.tunnel(ctx)
    ramps += cuts.bridge_ramps(bridge)
    pit = pit_data.build(ctx, machine_reign_pit)       # the service lane beside the start straight (data only) and the spans of the gates it crosses
    hazards = traps.hazards(ctx)                       # three thunder coils, two rockfalls, two steam vents and the pair of hammers (see machine_reign_hazards.py)
    return dict(
        boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[bridge, furnace, tunnel], pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        timed_hazards=hazards, respawn_avoid=[(h['node'] - 6, h['node'] + 2) for h in hazards if not h.get('route')],
        corner_miter=True,                             # road, deck and barrier pieces reach to the mitre on the outside of a bend (no wedge-shaped holes, no gaps in the barrier)
        true_slope=True,                               # the slabs of a bend on a slope lie at the grade of the lap: no step from slab to slab on the climbs and the descents (track_geometry.slab_on_slope)
        music_triggers=[dict(id='climb_marker', node=m['start_end'], event='lightning_climb_start'), dict(id='forge_marker', node=m['furnace_entry'] - 8, event='forge_approach')],
        extra_respawns={'bridge_landing': ctx.node_after(m['bridge_exit'], 4), 'furnace_mid': (m['furnace_entry'] + m['furnace_exit']) // 2,
                        'hammer_landing': hammer + 9, 'tunnel_mid': (m['tunnel_entry'] + m['tunnel_exit']) // 2,
                        'bridge_mid': (m['bridge_entry'] + m['bridge_exit']) // 2, 'forge_top': m['furnace_entry'] - 6, 'drop_top': m['drop_start'] + 2,
                        'cliff_mid': m['cliff_straight']},
        palette=dict(asphalt=[.20, .21, .25], curb_a=[1.0, .46, .12], curb_b=[.80, .84, .92], ground=[.10, .10, .13],
                     deck=[.15, .16, .20], dash=[.88, .82, .62], pier=[.24, .26, .31], fascia=[.14, .15, .19],
                     # route deck / ramp surfaces: wet steel plate with orange hazard edges and a pale centre mark
                     bridge_deck=[.17, .19, .24], bridge_edge=[1.0, .74, .12], bridge_center=[.86, .84, .72], bridge_post=[.28, .30, .36],
                     ramp_deck=[.15, .17, .22], ramp_edge=[1.0, .52, .16], ramp_mark=[.92, .86, .66],
                     # steel architecture (tools/blender/circuit_masonry.py, 'steel'): the colour language of the track. Yellow: a shortcut or a warning; red-orange: danger (hazards, the risky ramp);
                     # blue: the safe, technical route. The routes, ramps, approaches and hazard footprints are built from these.
                     masonry='steel', kerb_a=[.95, .74, .10], kerb_b=[.07, .07, .08], corridor_floor=[.17, .18, .22], corridor_sill=[.36, .38, .45], corridor_seam=[.09, .10, .13],
                     route_mark=[.95, .74, .10], route_glow=[1.0, .74, .12], plate_bolt=[.52, .54, .60], plate_light=[.36, .38, .45], approach=[.24, .26, .32],
                     ramp_body=[.17, .19, .24], ramp_safe=[.22, .58, 1.0], ramp_risk=[1.0, .26, .07], ramp_edge_normal=[.22, .58, 1.0], ramp_edge_risk=[1.0, .30, .08],
                     hazard_gold=[1.0, .30, .07], hazard_field=[.07, .065, .09],
                     # the pit lane floor: darker service concrete, grey apron, orange edges, painted white / yellow lines
                     pit_apron=[.30, .31, .35], pit_edge=[1.0, .48, .14], pit_line=[.90, .91, .96], pit_box=[.96, .76, .26],
                     merge_paint=True,             # opt-in: where a corridor lies on the asphalt its lane is painted, no steel plates and raised kerbs on the road (Sprint 6 T04-T15)
                     pit_edge_smooth=True))        # opt-in: the orange edge of the pit lane follows the flare of the mouth and the merge instead of stepping (circuit_features.pit_lane)


from tracks.machine_reign_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
