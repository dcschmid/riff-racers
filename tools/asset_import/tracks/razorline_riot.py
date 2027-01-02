"""RAZORLINE RIOT (V2 rebuild): Thrash / Speed Metal x punk riot arena x arcade drift racing, about 1.7 km.

A clockwise, pear-shaped lap that starts bottom-left and winds around a central infield:
RIOT ARENA (start straight between scaffold stands, flame towers and the RIFFCHARGED gantry) -> KNIFE ALLEY (west flank: six
rapid direction changes between steel walls) -> RAZOR BRIDGE (north: a raised, narrow steel bridge with its own rhythm: a rising
approach, a kink, a narrow neck, a descent) -> CORE PIT (north-east: a dark, enclosed industrial complex with hanging presses)
-> CATWALK CUT (east: the safe loop around the infield, or a narrow broken catwalk straight across it) -> DRIFTWALL RING (south-east:
big fast sweepers along a high painted wall) -> RIOT FINALE (south: flick, knife chicane, the last corner back into the arena).
Everything is positioned by node marks, so retuning a section moves its gates, pads, hazards and dressing with it.
"""
import math
from layout_path import Path as Line, ease_grade
from tracks import razorline_cut as cut
from tracks import razorline_cutline as cutline
from tracks import razorline_pit_data as pit_data
from tracks import razorline_hazards as traps

META = dict(id='razorline_riot', world_id='metal', laps=3, max_grid_size=12, width=14, shoulder=3)
SECTIONS = {
    'pit': ('START GRID', 'Grid below the RIFFCHARGED gantry'),
    'arena': ('RIOT ARENA', 'Packed scaffold stands, flame towers and the RIFFCHARGED gantry'),
    'alley': ('KNIFE ALLEY', 'Six rapid direction changes between steel walls and crowd scaffolds'),
    'bridge': ('RAZOR BRIDGE', 'A raised, narrow steel bridge with a kink, a neck and a long descent'),
    'core': ('CORE PIT', 'A dark industrial complex with hanging steel presses'),
    'detour': ('OVERDRIVE DECK', 'The safe loop around the infield, or the narrow Overdrive Deck straight across it'),
    'ring': ('DRIFTWALL RING', 'Big fast sweepers along the high painted driftwall'),
    'finale': ('RIOT FINALE', 'A flick, a knife chicane and the last corner back into the arena'),
}
START = (0.0, 0.0, 0.0)
GUESS = (70.0, 20.0, -12.0)
BOUNDS = [(0, 240), (0, 420), (-60, 60)]
SKY = 'night-sky-razorline'
KIT = ()
# Kit modules whose copies share one model instead of being baked into the chunks (docs/engineering/defold-1.14.2/geometry-reuse.md). Each copy costs a model component and a draw call.
SHARED_MODELS = ('riot-scaffold-tower', 'riot-container-stack', 'razor-garage')
BARRIER_KIT = ('riot-barrier-a', 'riot-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 220.0
ARENA_RUN = 130.0                                 # second half of the start straight (the first 48 m lead from the grid)
BRIDGE_RUNS = (90.0, 48.0, 90.0)                 # straights between the bridge bends
BPM = 176
BRIDGE_HEIGHT = 8.0                               # the raised deck between bridge_top and bridge_descent
GRADE_EASE = 30.0                                 # m of grade ramp at each end of the climb and of the descent (R02-T01: the climb ended in a 10.2 % kick that stopped dead
                                                  # at the crest, the descent switched -2.7 -> -7.9 % and stopped dead at its foot)
CUT_MERGE_NODES = 9                               # nodes of the first ring sweeper the Overdrive Deck runs on before it meets the road (R02-T06): the merge lies past the loop's r16 hairpin, where the road is straight enough to see
DETOUR = ((-65, 16), (130, 52), (-65, 16))        # the safe loop around the infield: (angle deg, radius m) x 3; same chord and length as the V2.1 loop, so nothing after it moves

# CUTLINE ALLEY loop: (angle deg, radius m, AI speed): out left 100 deg, back round 166 deg, in left 100 deg. Net -34 deg and a 87.7 m chord, exactly the counter-curve it replaced (middle radius solved for that end pose).
CUTLINE_LOOP = ((-100, 18, 20), (166, 20.882892, 17), (-100, 18, 20))

SHOULDER = {'arena': 3.0, 'alley': 2.4, 'bridge': 1.4, 'core': 2.2, 'detour': 2.6, 'ring': 3.0, 'finale': 2.8, 'pit': 3.0}


def kink(p, length, width, speed, angle):
    """A straight run with a gentle S-flick in the middle (a lateral shift, net heading unchanged): rhythm without length."""
    p.straight(length * .3, width, speed)
    p.arc(angle, 80, width, speed - 2)
    p.arc(-angle, 80, width, speed - 2)
    p.straight(length * .3, width, speed)


def build(free):
    """Clockwise pear: arena north, alley north-west, bridge north-east, core pit and the cut on the east flank, driftwall ring
    south-east, finale west along the south edge. Free parameters close the loop (see layout_closure)."""
    core_run, bottom_run, closing = free
    p = Line(0, 0, 0, 'arena', elevation=True)
    p.start(width=18, speed=24)                                                # node 1: the finish line
    p.straight(48, 18, 24)
    p.mark('arena_mid')
    p.straight(ARENA_RUN, (18, 16), (25, 26))
    p.mark('arena_end')
    # KNIFE ALLEY: six direction changes drifting north-west, tight radii and short links
    p.arc(-30, 60, 15, 22, drift=True, section='alley')
    p.mark('alley_start')
    p.arc(70, 26, 14, 18, drift=True)
    p.straight(10, 14, 17)
    p.arc(-78, 22, 13, 16, drift=True)
    p.straight(8, 13, 16)
    p.arc(72, 22, 13, 16, drift=True)
    p.straight(10, 13, 17)
    p.arc(-62, 24, 13, 17, drift=True)
    p.arc(24, 40, 14, 21)
    p.mark('alley_end')
    # RAZOR BRIDGE: swing north-east, climb, a left kink, a right bow, the narrow neck, then a long descent into the pit
    p.arc(78, 38, 14, 20, section='bridge', rise=1.5)
    p.mark('bridge_start')
    p.straight(84, (14, 12), (22, 26), rise=5.0, ease='smooth')
    p.arc(-14, 60, 12, 26, rise=1.5)
    p.mark('bridge_top')
    kink(p, BRIDGE_RUNS[0], 12, 28, 9)
    p.arc(24, 55, 11, 25)
    p.mark('razor_neck')
    p.straight(BRIDGE_RUNS[1], (11, 12), 27)
    p.arc(-28, 45, 12, 23)
    kink(p, BRIDGE_RUNS[2], 12, 27, -9)
    p.mark('bridge_descent')
    p.arc(97, 55, 13, 22, rise=-2.5, section='core')                      # the descent into the pit belongs to the Core Pit
    p.straight(70, 13, (22, 20), rise=-5.5)
    p.mark('bridge_end')
    # CORE PIT: heading south-west into the complex; a press row, a hard left-right squeeze, a second press row, a closing kink
    p.arc(35, 40, 13, 20)
    p.mark('core_start')
    p.straight(30, 13, 20)
    p.mark('press_a')
    p.arc(-55, 30, 12, 18)
    p.straight(10, 12, 18)
    p.arc(75, 26, 12, 17)
    p.straight(24, 12, 20)
    p.mark('press_b')
    p.arc(-20, 32, 12, 18)
    p.straight(core_run * .45, 13, 20)
    p.mark('press_c')
    kink(p, core_run * .55, 13, 20, 10)
    p.mark('core_end')
    # CATWALK CUT: the safe main loop swings out and back over the infield edge in three drifting arcs; the shortcut
    # crosses it on a narrow raised deck
    p.mark('cut_entry')
    (a1, r1), (a2, r2), (a3, r3) = DETOUR
    p.arc(a1, r1, 14, 20, drift=True, section='detour')
    p.arc(a2, r2, 14, 17, drift=True)
    p.arc(a3, r3, 14, 20, drift=True)
    p.mark('cut_exit')
    # DRIFTWALL RING: three big sweepers (south-east), the flow section
    ring_first = len(p.nodes)
    p.arc(62, 110, 15, 27, drift=True, section='ring')
    p.marks['cut_merge'] = ring_first + CUT_MERGE_NODES        # R02-T06: the Overdrive Deck joins the road CUT_MERGE_NODES into the ring, behind the left hairpin of the loop (razorline_cut.py)
    p.mark('cutline_entry')
    # CUTLINE ALLEY (R02-T05): the counter-curve (-34 deg, r 150, 87.7 m) became the safe loop outward around a container yard; it starts and ends on the same pose as that curve, so
    # nothing after it moves. The shortcut is the narrow container corridor on the chord between the two marks.
    for angle, radius, speed in CUTLINE_LOOP:
        p.arc(angle, radius, 15, speed, drift=True)
    p.mark('cutline_exit')
    p.arc(62, 96, 15, 27, drift=True)
    p.mark('ring_end')
    # RIOT FINALE: a straight, a fast flick, a knife chicane and the last corner back into the arena
    p.straight(bottom_run, 15, 27, section='finale')
    p.arc(-22, 70, 15, 24)
    p.arc(26, 70, 15, 24)
    p.straight(24, 15, 25)
    p.arc(-46, 28, 13, 18)
    p.arc(46, 28, 13, 18)
    p.mark('finale_chicane')
    p.straight(16, 15, 22)
    p.arc(90 + closing, 40, 16, 20)
    p.straight(42, 18, 24, section='pit')
    # one grade profile each for the climb onto the deck and the descent into the pit; the plan view, the node count and the deck height stay
    ease_grade(p.nodes[p.marks['alley_end'] - 1:p.marks['bridge_top']], -BRIDGE_HEIGHT, GRADE_EASE)
    ease_grade(p.nodes[p.marks['bridge_descent'] - 1:p.marks['bridge_end']], BRIDGE_HEIGHT, GRADE_EASE)
    for node in p.nodes:                                              # the barrier line hugs the narrow sections
        node['shoulder'] = SHOULDER[node['section']]
    soften(p.nodes)
    return p


def soften(nodes, step=.6):
    """The barrier line (half the road width plus the shoulder) never jumps by more than `step` metres from one node to the next: a section boundary used to step it by up to 1.3 m (the bridge into the
    Core Pit, the last corner into the start straight), which left a visible jog and a 0.7 m gap between two barrier pieces. The shoulder grows toward the narrower side, so the barrier ramps
    out over a few nodes; widths, nodes and gates stay as they are."""
    edge = [n['width'] / 2 + n['shoulder'] for n in nodes]
    for i in range(1, len(edge)):
        edge[i] = min(max(edge[i], edge[i - 1] - step), edge[i - 1] + step)
    for i in range(len(edge) - 2, -1, -1):
        edge[i] = min(max(edge[i], edge[i + 1] - step), edge[i + 1] + step)
    for n, e in zip(nodes, edge):
        n['shoulder'] = round(e - n['width'] / 2, 3)


def gate_nodes(ctx):
    """Gates about 72 m apart with no gate inside either shortcut's window (a route can never skip a checkpoint). R02-T05: behind Cutline Alley the chain starts again at `ring_end`, where the
    old chain had a gate (320 then, 328 now), so the three finale gates keep their old places on the road (the pit lane crosses two of them: gate_spans, razorline_pit_data)."""
    from tracklayout import auto_gates
    from layout_features import node_at_distance
    from layout_path import length_between
    m = ctx.marks
    # Cutline Alley: the gate before its entry gate stands 4 nodes (19 m) ahead of the fork, so the AI has room to line up for the mouth (tests/track_elements.lua asks for 10 m); the lap keeps
    # its 24 gates (the pit tests name the gate orders 22 to 24), so the auto gate just before the fork (272) becomes two (265, 275)
    gates = auto_gates(ctx, 72.0, avoid=[(m['cut_entry'], m['cut_merge'] + 2), (m['cutline_entry'], m['cutline_exit'] + 2)])
    fork = m['cutline_entry']
    # R02-T06: the Overdrive Deck's window now ends 9 nodes into the ring, so the gate behind it (merge + 2 = 265) takes the place of the old fork - 14 gate and 265 / fork - 4 (275) are 48 m apart. The
    # lap keeps its 24 gates: the one that went missing in that stretch stands 3 nodes (14 m) before the Overdrive Deck's fork instead, 34 m behind gate 211 (tests/lap_integrity.lua passes each gate
    # on a detour of 30 m, so two gates must not stand closer than that)
    gates = sorted([g for g in gates if g <= m['cut_merge'] + 2 and g != 256] + [m['cut_entry'] - 3, fork - 4] + [g for g in gates if fork < g <= m['cutline_exit'] + 2])
    node = m['ring_end']
    while length_between(ctx.nodes, node, 1) >= 72.0 * .6:
        gates.append(node)
        nxt = node_at_distance(ctx.nodes, node, 72.0)
        if nxt <= node:
            break
        node = nxt
    return gates


PRESS = dict(kind='press', period=4.09, telegraph=1.0, strike=.2, extended=.7, retract=.5, creep=.5, length=4.6, solid=.9)


def press(name, node, side, beat_offset, reach=6.5):
    """A hanging press on the 12-beat (4.09 s) grid at 176 BPM; offsets are whole beats (0.341 s each)."""
    return dict(id=name, node=node, side=side, offset=round(beat_offset * 60.0 / BPM, 3), reach=reach, **PRESS)


def features(ctx):
    m = ctx.marks
    hazards = [press('core_press_a1', ctx.node_after(m['press_a'], 6), 1, 0),
               press('core_press_a2', ctx.node_after(m['press_a'], 6), -1, 6),
               press('core_press_b1', ctx.node_after(m['press_b'], 6), -1, 3),
               press('core_press_b2', ctx.node_after(m['press_b'], 6), 1, 9),
               press('core_press_c1', ctx.node_after(m['press_c'], 12), -1, 2),
               press('core_press_c2', ctx.node_after(m['press_c'], 12), 1, 8)]
    pads = [dict(id='arena_boost', node=ctx.node_after(m['arena_mid'], 20), radius=4, strength=8, duration=1.0),
            dict(id='alley_exit_boost', node=m['alley_end'] - 2, radius=4, strength=8, duration=.9),
            dict(id='bridge_boost', node=m['bridge_top'] + 2, radius=4, strength=8, duration=1.0),
            dict(id='core_exit_boost', node=m['core_end'] - 2, radius=4, strength=8, duration=.9),
            dict(id='ring_boost', node=m['ring_end'] - 6, radius=4, strength=9, duration=1.1)]
    # RIOT KICKER on the start straight (flat, 18 m wide): a wide safe ramp on the left, a narrow high one on the right with a perfect-landing strip
    ramp = ctx.node_after(m['arena_mid'], 90)      # far enough up the straight that the pit exit (razorline_pit) merges ~20 m before it
    # The twin ramps stand on solid steel bodies (palette.masonry = 'steel'), so the strip between them is a lane of its own: it is 4.6 m wide between the two bodies (it was 2.6 m: the racing
    # line down the middle of the start straight clipped a cheek at 22 m/s), and the road beside the ramps (shoulders up to the barrier) stays open.
    ramps = [dict(id='kicker_normal', variant='normal', node=ramp, offset=-5.0, length=8, width=6.2, height=1.9, impulse=7.0),
             dict(id='kicker_risk', variant='risk', node=ramp, offset=4.9, length=10, width=4.4, height=3.2, impulse=9.5)]
    landing = [dict(id='kicker_risk_landing', ramp='kicker_risk', node=ramp, offset=4.9, width=7.0, start=30.0, finish=48.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='kicker_normal_landing', ramp='kicker_normal', node=ramp, offset=-5.0, width=8.0, start=18.0, finish=38.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    hazards += traps.hazards(ctx)                    # the riot pyro of Knife Alley: two flame jets on the beat grid (razorline_hazards.py)
    catwalk = cut.route(ctx)
    alley = cutline.route(ctx)                       # R02-T05: the container lane across the ring's yard
    pit = pit_data.build(ctx)                          # Round 4: the pit lane (data only) and the lateral spans of the four gates it crosses
    ramps += cut.ramps(catwalk)                      # the risk jump on the Catwalk Cut: a route ramp over the gap
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[catwalk, alley], pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        music_triggers=[dict(id='bridge_marker', node=m['bridge_start'] - 4, event='bridge_approach')],
        respawn_avoid=[(h['node'] - 6, h['node'] + 2) for h in hazards] + [(ramp - 3, ramp + 3)],      # the Riot Kicker's solid steel bodies stand on the road there
        corner_miter=True,                             # road, deck and barrier pieces reach to the mitre on the outside of a bend (no wedge-shaped holes, no gaps in the barrier)
        true_slope=True,                               # the slabs of a bend on a slope lie at the grade of the lap: no step from slab to slab on the climbs and the descents (track_geometry.slab_on_slope)
        extra_respawns={'jump_landing': ramp + 9, 'bridge_top': m['bridge_top'] + 2, 'core_mid': (m['core_start'] + m['core_end']) // 2,
                        'catwalk_mid': (m['cut_entry'] + m['cut_exit']) // 2, 'cutline_mid': (m['cutline_entry'] + m['cutline_exit']) // 2,
                        'cutline_mouth': m['cutline_entry'] + 2,
                        'finale_mid': m['finale_chicane'] + 1},        # R02-T12: the two Deck Rivets fields fill the gate interval 358-373; a recovery lands before them (nodes 361, outside every footprint window)
      # a recovery from the lane's first half lands here, inside the gate interval (the gate's own spot lies a node behind its gate)
        palette=dict(asphalt=[.27, .27, .32], curb_a=[.90, .06, .10], curb_b=[.94, .92, .92], ground=[.15, .09, .12],
                     deck=[.16, .16, .20], dash=[.92, .92, .94],
                     # generic route deck / ramp surfaces under the Catwalk Cut kit: dark steel, hot orange hazard edges, yellow centre mark
                     bridge_deck=[.13, .14, .18], bridge_edge=[1.0, .34, .06], bridge_center=[.55, .42, .10], bridge_post=[.20, .20, .25],
                     ramp_deck=[.10, .11, .14], ramp_edge=[1.0, .45, .08], ramp_mark=[.95, .78, .30],
                     # the pit lane (circuit_features.pit_lane) is the racing asphalt; apron, hazard orange edges and painted white / yellow lines have their own colours
                     pit_apron=[.30, .27, .24], pit_edge=[1.0, .46, .08], pit_line=[.90, .90, .92], pit_box=[.95, .78, .30],
                     # steel architecture (tools/blender/circuit_masonry.py, 'steel'), the colour language of the lap: yellow and black = a shortcut or a warning (the painted lane and arrows of the Catwalk
                     # fork and merge, the barrier terminals, the hatched gore of the Riot Kicker), red-orange = danger (the press and flame footprints, the risky ramp), blue = the safe ramp.
                     # The Catwalk deck is dark steel with orange edges (bridge_*), the twin ramps of the start straight stand on a steel body and share one repaved approach.
                     masonry='steel', kerb_a=[.95, .74, .10], kerb_b=[.07, .07, .08], corridor_floor=[.17, .18, .22], corridor_sill=[.36, .38, .45], corridor_seam=[.09, .10, .13],
                     route_mark=[.95, .74, .10], route_glow=[1.0, .74, .12], plate_bolt=[.52, .54, .60], plate_light=[.36, .38, .45], approach=[.30, .31, .37],
                     ramp_body=[.17, .19, .24], ramp_safe=[.22, .58, 1.0], ramp_risk=[1.0, .26, .07], ramp_edge_normal=[.22, .58, 1.0], ramp_edge_risk=[1.0, .30, .08],
                     hazard_gold=[1.0, .30, .07], hazard_field=[.07, .065, .09],
                     merge_paint=True))          # where a corridor lies on the asphalt its lane is painted, no steel plates and raised kerbs on the road (as on Thunderforge, Sprint 6 T04-T15)


from tracks.razorline_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
