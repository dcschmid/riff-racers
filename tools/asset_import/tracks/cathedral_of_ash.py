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
from layout_path import Path as Line
import pit_data
from tracks import cathedral_cuts as cuts
from tracks import cathedral_pit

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
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 220.0
BPM = 74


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
    p.arc(-72, 24, 14, 20, section='cloister')
    p.arc(144, 24, 14, 20, drift=True)
    p.arc(-72, 24, 14, 20)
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
    p.arc(-20, 80, 18, 26, step=10.0)
    p.arc(20, 80, 18, 26, step=10.0)
    p.straight(24, 18, 25)
    p.arc(-44, 30, 16, 19)
    p.arc(44, 30, 16, 19)
    p.mark('finale_chicane')
    p.straight(16, 18, 22)
    p.arc(90 + closing, 40, 20, 22)
    p.straight(42, 22, 24, section='pit')
    return p


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['cloister_entry'], m['cloister_exit'] + 2), (m['gallery_entry'], m['gallery_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    pads = [dict(id='nave_boost', node=ctx.node_after(m['nave_portal'], 6), radius=4, strength=8, duration=1.0),
            dict(id='transept_boost', node=m['transept_end'] - 2, radius=4, strength=8, duration=.9),
            dict(id='apse_boost', node=m['apse_end'] - 8, radius=5, strength=9, duration=1.1),
            dict(id='cloister_boost', node=m['cloister_exit'] + 6, radius=4, strength=8, duration=.9),
            dict(id='flank_boost', node=m['gap_end'] - 2, radius=5, strength=8, duration=1.0),
            dict(id='final_boost', node=m['finale_chicane'] + 3, radius=4, strength=9, duration=1.0)]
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
    return dict(
        boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[cloister, gallery], pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        music_triggers=[dict(id='apse_marker', node=m['transept_end'], event='grand_apse_approach'), dict(id='bell_marker', node=m['tower_gallery'], event='bell_tower_approach')],
        extra_respawns={'gap_landing': gap + 9, 'bell_landing': bell + 9, 'cloister_mid': (m['cloister_entry'] + m['cloister_exit']) // 2,
                        'gallery_mid': (m['gallery_entry'] + m['gallery_exit']) // 2, 'tower_top': m['tower_gallery'], 'apse_top': m['apse_end'] - 30},
        palette=dict(asphalt=[.23, .24, .31], curb_a=[.60, .56, .68], curb_b=[.26, .26, .36], ground=[.13, .13, .17],
                     deck=[.17, .17, .24], dash=[.78, .70, .52], pier=[.30, .29, .36], fascia=[.15, .14, .21],
                     # route deck / ramp surfaces: weathered stone with warm gold edges and a pale centre mark
                     bridge_deck=[.20, .20, .28], bridge_edge=[1.0, .60, .24], bridge_center=[.82, .72, .52], bridge_post=[.30, .29, .36],
                     ramp_deck=[.16, .17, .25], ramp_edge=[1.0, .62, .26], ramp_mark=[.90, .80, .56],
                     # the pit lane floor: darker service stone, warm flagstone apron, gold edges, painted white / yellow lines
                     pit_asphalt=[.19, .20, .27], pit_apron=[.33, .30, .30], pit_edge=[1.0, .58, .22], pit_line=[.88, .88, .94], pit_box=[.95, .78, .34]))


from tracks.cathedral_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
