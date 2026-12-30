"""CATHEDRAL CIRCUIT (track 3, id `cathedral_of_ash`): vertical cathedral racing, about 2.2 km, ruins of a gothic cathedral at night.

A clockwise lap that circles the ruin of the great cathedral. NAVE (the start straight between colonnades, the west facade with the Grand Rose Window
dead ahead) -> NORTH TRANSEPT (a curvy passage through the broken side halls) -> GRAND APSE (the long climbing sweep around the apse, the hero
statue in its centre) -> SOUTH TRANSEPT (technical, down through half-collapsed vaults; the fork of the CLOISTER CUT) -> CLOISTER (a ring around the
courtyard, or the narrow cut through it) -> RUINED GALLERY (the climb to the upper level: RUIN GAP jump, and the BROKEN GALLERY shortcut over a real
gap) -> BELL TOWER (the tower level, a drop, the BELL TOWER JUMP over a broken bridge) -> FINAL NAVE (the long downhill and the fast run back to the
grid, with the pit lane on the outside of the last corner).

Everything is positioned by node marks, so retuning a section moves its gates, pads, ramps and dressing with it. Levels (road height above the grid):
A nave 0..2, B apse / upper gallery 9..11, C cloister 5, D lower ruin yard (the Ruin Gap lies above it), E bell tower 16.
"""
import math
from layout_path import Path as Line, ease_grade
import pit_data
from tracks import cathedral_cuts as cuts
from tracks import cathedral_pit
from tracks import cathedral_hazards as traps

META = dict(id='cathedral_of_ash', world_id='metal', laps=3, max_grid_size=12, width=16, shoulder=4)
SECTIONS = {
    'pit': ('START GRID', 'The grid in front of the nave, below the great rose window'),
    'nave': ('NAVE', 'The start straight between the colonnades, the facade and the Grand Rose Window dead ahead'),
    'north_transept': ('NORTH TRANSEPT', 'A curvy passage through the broken side halls of the cathedral'),
    'grand_apse': ('GRAND APSE', 'A long climbing sweep around the apse and its giant statue'),
    'south_transept': ('SOUTH TRANSEPT', 'Technical turns down through half-collapsed vaults'),
    'cloister': ('CLOISTER', 'A ring around the courtyard, or the narrow cut through it'),
    'ruined_gallery': ('RUINED GALLERY', 'The climb to the upper level: the Ruin Gap and the Broken Gallery'),
    'bell_tower': ('BELL TOWER', 'Around the tower, a drop and the leap over the broken bridge'),
    'final_nave': ('FINAL NAVE', 'The long downhill and the fast run back to the nave'),
}
START = (0.0, 0.0, 0.0)
GUESS = (100.0, 150.0, 0.0)
BOUNDS = [(0, 500), (0, 600), (-40, 40)]
SKY = 'night-sky-cathedral'
KIT = ()
BARRIER_KIT = ('cath-barrier-a', 'cath-barrier-b')
BARRIER_STYLES = {'stone': 'cath-barrier-stone', 'rail': 'cath-barrier-rail', 'heavy': 'cath-barrier-heavy'}      # the barrier varies by stretch (barrier_zones in features)
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 220.0
BPM = 74
# C03-T01: grade profile. The generator lays every climb and descent as a straight rise per run, so the road changed its slope in one node (up to 8.6 percentage points at the tower
# drop, 6.1 at the foot of the final descent, 5.0 at the cloister mouth and at both ends of the gallery climb). Each window below re-profiles only the heights between two nodes
# (`first`/`last`: offsets from a mark, or None for a node counted while building): grade 0 -> G over `ramp` m, constant G, G -> 0. Plan, node count, widths, caps and the heights at the
# window ends (the gates, ramps, hazards, forks and landing zones stand outside or on those ends) stay as they were.
RING_WIDTH = 16.0       # the Cloister ring (R 24, cap 20) was 14 m, the narrowest road of the lap. In the 12-kart race (C03-T01, seed 731) the wall contacts of the field sat at its mouth (node 123: 1 of 3, then 2 of 3, always
                        # at 24-25 m/s into the 20 m/s corner, on the outside of the bend); two metres more give the field room to run wide. The centre line, the cut and the gates stay
HEIGHT_EASE = (('transept', 'nave_end', 8, 'nave_end', 21, 12.0),            # the 0.7 -> 5.0 -> 1.9 % kink in the first bends (0.3 m of rise)
               ('cloister_mouth', 'cloister_entry', -14, 'cloister_entry', 0, 24.0),  # -2.0 -> -4.0 -> -2.3 -> -5.0 -> 0 % into the ring; ends ON cloister_entry (the ring is one level, tests/cathedral_circuit.lua)
               ('gallery_climb', 'gallery_entry', -12, 'gallery_entry', 0, 30.0),     # 1.6 -> 5.0 -> 0 % at the fork of the Broken Gallery
               ('plateau_climb', 'gallery_exit', 0, 'plateau_top', 0, 30.0),           # 0 -> 4.0 -> 1.7 % up onto the plateau
               ('tower_drop', 'tower_gallery', -4, 'jump_ramp', -3, 28.0),             # the drop off the plateau: 0 -> -8.6 -> 0 % in one node each; the Bell Tower approach stays flat
               ('final_descent', 'jump_landing', 0, 'west_run_end', 0, 30.0))          # -5.0 % flank, then -6.1 % to a flat in one node

def build(free):
    """Clockwise double spiral around the cathedral: the nave, the west and north outside, the apse, back through the middle (south transept,
    cloister), the north leg of the ruined gallery, the tower flank down the east side and west along the south edge. Free parameters close the loop."""
    flank, west_run, closing = free
    p = Line(0, 0, 0, 'nave', elevation=True)
    p.start(width=22, speed=24)                                                # node 1: the finish line
    # NAVE: the start straight toward the facade
    p.straight(70, 22, 26, rise=.4)
    p.mark('nave_portal')
    p.straight(150, (22, 20), 27, rise=1.1, step=15.0)
    p.mark('nave_end')
    # NORTH TRANSEPT: left bend in front of the facade, then the curvy passage west and north
    p.arc(-90, 38, 18, 20, section='north_transept', rise=.4, drift=True)
    p.straight(6, 17, 20, rise=.3)
    p.arc(62, 38, 16, 19, rise=.8, drift=True)
    p.arc(-52, 34, 16, 19, rise=.5, drift=True)
    p.straight(2, 16, 20)
    p.arc(82, 38, 17, 20, rise=.5, drift=True)
    p.mark('transept_end')
    # GRAND APSE: the long flowing sweep, climbing
    p.straight(24, (17, 20), (21, 25), section='grand_apse', rise=.6)
    p.arc(180, 100, 20, 25, rise=5.4, ease='smooth', drift=True, step=10.5)
    p.mark('apse_end')
    # SOUTH TRANSEPT: back through the middle, down through the vaults, technical bends shifting east
    p.straight(20, (20, 16), (24, 21), section='south_transept', rise=-.5)
    p.arc(-50, 46, 15, 20, rise=-.8, drift=True, step=8.0)
    p.arc(50, 46, 15, 20, rise=-.8, drift=True, step=8.0)
    p.straight(20, 15, 21, rise=-.8)
    p.arc(-30, 50, 15, 20, rise=-.6, step=9.0)
    p.arc(30, 50, 15, 20, rise=-.6, step=9.0)
    p.straight(20, 15, 22, rise=-1.0)
    p.mark('cloister_entry')
    # CLOISTER: the ring around the courtyard (the cut crosses it), flat
    p.arc(-72, 24, RING_WIDTH, 20, section='cloister')
    p.arc(144, 24, RING_WIDTH, 20, drift=True)
    p.arc(-72, 24, RING_WIDTH, 20)
    p.mark('cloister_exit')
    # RUINED GALLERY: the U-turn east, then the north leg: the climb and the Broken Gallery loop
    p.arc(-90, 36, 15, 21, section='ruined_gallery', rise=1.0)
    p.straight(34, 15, 22, rise=.5)
    p.arc(-90, 36, 15, 21, rise=1.0)
    p.straight(88, 15, 22, rise=4.0, ease='smooth', step=11.0)
    p.straight(20, 15, 22, rise=1.0)
    p.mark('gallery_entry')
    p.arc(80, 36, 15, 22, drift=True)
    p.arc(-160, 36, 15, 22, drift=True)
    p.arc(80, 36, 15, 22, drift=True)
    p.mark('gallery_exit')
    p.straight(50, 15, 23, rise=2.0)
    # the north-east corner: the tower rises over the inside of the bend
    p.arc(90, 38, 15, 21, rise=1.0)
    plateau_top = len(p.nodes)                                                 # the plateau height is reached here
    p.straight(24, 15, 22)
    p.arc(90, 38, 15, 21, drift=True)
    # the RUIN GAP: a flat plateau down the top of the east flank, twin ramps and a long landing
    p.straight(30, (15, 18), 23)
    p.mark('gap_start')
    p.straight(24, 18, 24)
    p.mark('gap_ramp')
    p.straight(66, 18, 24)
    p.mark('gap_end')
    # BELL TOWER: the upper gallery past the tower, the drop and the leap over the broken bridge
    p.straight(12, (18, 15), 23, section='bell_tower')
    p.arc(-24, 90, 15, 22, drift=True, rise=-.4, step=10.0)
    p.arc(24, 90, 15, 22, drift=True, rise=-.4, step=10.0)
    p.mark('tower_gallery')
    p.straight(12, 15, 23)
    p.mark('tower_drop')
    p.straight(56, (15, 18), 22, rise=-4.8, step=14.0)
    p.straight(24, 18, 23)
    p.mark('jump_ramp')
    p.straight(66, 18, 23)
    p.mark('jump_landing')
    p.straight(flank, (18, 16), 22, rise=-flank * .05)
    # FINAL NAVE: the dive off the flank, the south-east corner, the fast run west down to ground level (the pit lane leaves the road there), a flick,
    # the knife chicane and the last corner onto the nave straight
    p.arc(90, 45, 16, 25, section='final_nave', rise=-2.4)
    p.straight(west_run, 18, 28, rise=-p.y)
    west_run_end = len(p.nodes)                                                # ground level is reached here
    p.arc(-20, 80, 18, 26, step=10.0)
    p.arc(20, 80, 18, 26, step=10.0)
    p.straight(24, 18, 25)
    p.arc(-44, 30, 16, 19)
    p.arc(44, 30, 16, 19)
    p.mark('finale_chicane')
    p.straight(16, 18, 22)
    p.arc(90 + closing, 40, 20, 22)
    p.straight(42, 22, 24, section='pit')
    local = dict(plateau_top=plateau_top, west_run_end=west_run_end)
    for name, a, da, b, db, ramp in HEIGHT_EASE:
        first, last = (local.get(a) or p.marks[a]) + da, (local.get(b) or p.marks[b]) + db
        window = p.nodes[first - 1:last]
        ease_grade(window, window[0]['y'] - window[-1]['y'], ramp)
    return p


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['cloister_entry'], m['cloister_exit'] + 2), (m['gallery_entry'], m['gallery_exit'] + 2)])


def barrier_zones(ctx, hazards, ramps):
    """Where the barrier changes its look (later entries win): classic neon barrier on the grid and the finale (the default), stone parapets in the transepts and the cloister, an iron rail on the
    raised roads, the reinforced racing barrier around every hazard and every jump."""
    m = ctx.marks
    zones = [dict(nodes=list(ctx.zone('north_transept')), style='stone'), dict(nodes=[ctx.zone('south_transept')[0], ctx.zone('cloister')[1]], style='stone'),
             dict(nodes=list(ctx.zone('grand_apse')), style='rail'), dict(nodes=[ctx.zone('ruined_gallery')[0], ctx.zone('bell_tower')[1]], style='rail'),
             dict(nodes=[ctx.zone('final_nave')[0], m['finale_chicane'] - 12], style='stone')]
    for h in hazards:
        zones.append(dict(nodes=[h['node'] - 6, h['node'] + 5], style='heavy'))
    for node in sorted({r['node'] for r in ramps if r.get('node')}):
        zones.append(dict(nodes=[node - 10, node + 8], style='heavy'))
    return zones


def features(ctx):
    m = ctx.marks
    pads = [dict(id='nave_boost', node=ctx.node_after(m['nave_portal'], 6), radius=4, strength=8, duration=1.0),
            dict(id='transept_boost', node=m['transept_end'] - 2, radius=4, strength=8, duration=.9),
            dict(id='apse_boost', node=m['apse_end'] - 8, radius=5, strength=9, duration=1.1),
            dict(id='cloister_boost', node=m['cloister_exit'] + 6, radius=4, strength=8, duration=.9),
            dict(id='flank_boost', node=m['gap_end'] - 2, radius=5, strength=8, duration=1.0),
            dict(id='final_boost', node=m['finale_chicane'] + 3, radius=4, strength=9, duration=1.0)]
    # C03-T01 tried two rectangular decision pads (outside of the Apse sweep, node 75 offset -7; right edge of the west run, node 343 offset +6, 9 x 3.6 m, strength 10 for 1.0 s). In the 12-kart race (seed 731)
    # they cost the clean result: spread 16.0 -> 29-31 s, one reset, three wall contacts (two at the debris of node 180) and two runs that no longer matched. Removed again; the decisions belong to T10.
    gap, bell = m['gap_ramp'], m['jump_ramp']
    # RUIN GAP: a wide safe ramp on the left, a narrow high one on the right with a perfect-landing strip; the plateau stands on the viaduct above the flooded yard
    # BELL TOWER JUMP: the sides swap and the risk ramp is higher, the drop before it gives the speed
    ramps = [dict(id='gap_normal', variant='normal', node=gap, offset=-5.0, length=9, width=8.0, height=2.4, impulse=7.8),
             dict(id='gap_risk', variant='risk', node=gap, offset=5.5, length=11, width=5.0, height=4.0, impulse=10.8),
             dict(id='bell_normal', variant='normal', node=bell, offset=5.0, length=9, width=8.0, height=2.5, impulse=8.0),
             dict(id='bell_risk', variant='risk', node=bell, offset=-5.5, length=12, width=5.0, height=4.4, impulse=11.2)]
    landing = [dict(id='gap_risk_landing', ramp='gap_risk', node=gap, offset=5.5, width=8.0, start=36.0, finish=58.0, quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='gap_normal_landing', ramp='gap_normal', node=gap, offset=-5.0, width=10.0, start=22.0, finish=44.0, quality='clean', boost_strength=0, boost_duration=0),
               dict(id='bell_risk_landing', ramp='bell_risk', node=bell, offset=-5.5, width=8.0, start=38.0, finish=60.0, quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='bell_normal_landing', ramp='bell_normal', node=bell, offset=5.0, width=10.0, start=24.0, finish=46.0, quality='clean', boost_strength=0, boost_duration=0)]
    cloister = cuts.cloister(ctx)
    gallery = cuts.gallery(ctx)
    ramps += cuts.gallery_ramps(gallery)
    pit = pit_data.build(ctx, cathedral_pit)           # the service lane beside the nave straight (data only) and the spans of the gates it crosses
    hazards = traps.hazards(ctx)                       # two rockfalls, a pair of gargoyle jets and the bell pendulum (see cathedral_hazards.py)
    return dict(barrier_zones=barrier_zones(ctx, hazards, ramps),
        
        timed_hazards=hazards, respawn_avoid=[(h['node'] - 6, h['node'] + 2) for h in hazards], corner_miter=True, true_slope=True,       # true_slope: no step from slab to slab in a bend on a slope (track_geometry.slab_on_slope); corner_miter: road, deck and barrier pieces reach to the mitre on the outside of a bend (no wedge-shaped holes)
        boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[cloister, gallery], pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        music_triggers=[dict(id='apse_marker', node=m['transept_end'], event='grand_apse_approach'), dict(id='bell_marker', node=m['tower_gallery'], event='bell_tower_approach')],
        extra_respawns={'transept_mid': ctx.node_after(m['nave_end'], 100.0), 'gap_landing': gap + 9, 'bell_landing': bell + 9, 'cloister_mid': (m['cloister_entry'] + m['cloister_exit']) // 2,
                        'gallery_mid': (m['gallery_entry'] + m['gallery_exit']) // 2, 'tower_top': m['tower_gallery'], 'apse_top': m['apse_end'] - 30,
                        # C03-T10: the second Stage Fog field (node 243) lies in the only mid-interval respawn of gate 15 -> gate 16 (node 238, dropped by `respawn_avoid`); the run-up point stands 8 nodes before the field
                        'fog_run': traps.fog_run_node(hazards),
                        # C03-T11: the Organ Shutters' window (node - 6 .. node + 2) holds the only mid-interval respawn of gate 330 -> gate 346 (338): the run-up point stands 8 nodes before the pair
                        'shutter_run': traps.shutter_run_node(hazards)},
        palette=dict(asphalt=[.27, .28, .36], curb_a=[.60, .56, .68], curb_b=[.26, .26, .36], ground=[.13, .13, .17],
                     deck=[.17, .17, .24], dash=[.78, .70, .52], pier=[.30, .29, .36], fascia=[.15, .14, .21],
                     # route deck / ramp surfaces: weathered stone with warm gold edges and a pale centre mark (the ramp deck is the stone of the road, so a ramp grows out of the paving instead of lying on it as a dark plank)
                     bridge_deck=[.20, .20, .28], bridge_edge=[1.0, .60, .24], bridge_center=[.82, .72, .52], bridge_post=[.30, .29, .36],
                     ramp_deck=[.25, .255, .335], ramp_edge=[.78, .55, .26], ramp_mark=[.80, .74, .58],
                     # the pit lane floor: darker service stone, warm flagstone apron, gold edges, painted white / yellow lines
                     pit_apron=[.33, .30, .30], pit_edge=[1.0, .58, .22], pit_line=[.88, .88, .94], pit_box=[.95, .78, .34],
                     # masonry (tools/blender/circuit_masonry.py): routes, ramps, corridors, approaches and hazard fields are built in stone instead of neon and steel
                     masonry=True, kerb_a=[.46, .45, .54], kerb_b=[.30, .30, .38], ramp_body=[.23, .23, .31], approach=[.335, .335, .415], approach_band=[.60, .46, .24],
                     corridor_floor=[.21, .21, .28], corridor_sill=[.40, .39, .47], corridor_seam=[.15, .15, .20], hazard_gold=[.86, .64, .20], hazard_field=[.07, .065, .09],
                     landing_platform=[.80, .58, .26], landing_chevron=[.95, .92, .80]))


from tracks.cathedral_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
