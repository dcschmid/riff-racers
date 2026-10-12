"""FROSTFIRE RUN (track 5, id `frostfire_run`): ice meets fire, the finale of the first demo. About 2.5 km of mountain road, 28 m of height.

The lap follows the concept map (docs/handover-track-5/concept-map.jpg): the FROSTFIRE GATE and the pit lane on the top side, the FROZEN FANG (a fast wide pass with a frozen lake) down the
west flank, the SPLIT RUNE PASS (HIGH ROAD over the ledge, LOW ROAD around the waterfall), DRAGON'S MAW (the road runs through the skull), the INFERNO RIFT with the HELLFIRE LEAP
over the lava, the FROSTFIRE COLLAPSE with the GLACIER CUT, and the VALHALLA DESCENT back to the gate. The lap runs counter-clockwise seen from above (left turns): turns are written
as the driver sees them, `R()` turns right and `Lf()` turns left; the game mirrors the plan view, so a positive Path angle is a LEFT turn on screen (see machine_reign.py).

Levels (road height above the grid): A grid / start straight 0, B Frozen Fang 0..7, C Split Rune Pass 7..4 (the High Road deck rises 9 m above it), D Dragon's Maw 4, E Inferno Rift 4..6,
F Frostfire Collapse 6..24 (the glacier shelf at 13), G Valhalla summit 27, H Valhalla Descent 27..0. Everything is positioned by node marks, so retuning a section moves its gates,
pads, ramps, routes and dressing with it.
"""
import math
from layout_path import Path as Line
import pit_data
from tracks import frostfire_run_cuts as cuts
from tracks import frostfire_run_pit

META = dict(id='frostfire_run', world_id='metal', laps=3, max_grid_size=12, width=22, shoulder=4)
SECTIONS = {
    'start': ('FROSTFIRE GATE', 'The grid and the start straight under the Frostfire Gate, the pit lane beside it'),
    'fang': ('FROZEN FANG', 'A fast, wide ice pass: frozen waterfalls, a frozen lake, then the technical corner'),
    'split': ('SPLIT RUNE PASS', 'HIGH ROAD over the ledge or LOW ROAD around the waterfall'),
    'maw': ('DRAGON\'S MAW', 'Through the skull: frost turns to dark rock and the first embers'),
    'rift': ('INFERNO RIFT', 'Lava rivers, basalt and the HELLFIRE LEAP over the rift'),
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
FANG_TOP, SPLIT_LOW, MAW_Y, RIFT_Y, SHELF, SUMMIT = 7.0, 4.0, 4.0, 6.0, 13.0, 27.0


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
    Lf(90, 60, 18, 19, g, step=7.0)
    p.mark('fang_end')
    # SPLIT RUNE PASS: the road bulges to the outside around the waterfall (LOW ROAD); the HIGH ROAD crosses the inside
    straight(24, (20, 22), 24, section='split', step=12.0)
    p.mark('split_entry')
    dy = to(SPLIT_LOW, arc_length(72, 48) * 4)
    R(72, 48, 22, 23, dy, step=8.0)
    Lf(144, 48, 22, 23, dy, step=8.0)
    R(72, 48, 22, 23, dy, step=8.0)
    p.mark('split_exit')
    straight(30, 22, 25, step=12.0)
    # DRAGON'S MAW: the road runs through the skull and the jaw
    straight(60, 22, 25, section='maw', step=10.0)
    p.mark('maw_entry')
    straight(70, 20, 24, step=10.0)
    p.mark('maw_exit')
    straight(20, (20, 18), 24, step=10.0)
    # INFERNO RIFT: the run-up with its boost pad, then the loop around the lava rift (the HELLFIRE LEAP crosses it)
    straight(110, 18, 25, to(RIFT_Y, 110), section='rift', step=12.0)
    p.mark('leap_entry')
    Lf(90, 38, 16, 21, step=8.0)
    R(180, 38, 16, 21, step=8.0)
    Lf(90, 38, 16, 21, step=8.0)
    p.mark('leap_exit')
    straight(40, 16, 24, step=10.0)
    gx = to(SHELF, arc_length(90, 70) + 35 + arc_length(24, 110))
    Lf(90, 70, 18, 22, gx, step=10.0)                                         # the SE corner into the Collapse, already climbing
    # FROSTFIRE COLLAPSE: up the east flank to the glacier shelf, the Glacier Cut loop, then up to the summit
    straight(35, 18, 23, gx, section='collapse', step=10.0)
    R(24, 110, 18, 23, gx, step=10.0)                                              # the Collapse row runs down toward the west: room for the Valhalla Descent
    p.mark('shelf_start')
    straight(10, 18, 23, step=5.0)
    p.mark('glacier_entry')
    Lf(75, 30, 17, 20, step=7.0)
    R(150, 30, 17, 20, step=7.0)
    Lf(75, 30, 17, 20, step=7.0)
    p.mark('glacier_exit')
    straight(10, 17, 23, step=5.0)
    gs = to(SUMMIT, run_w + arc_length(24, 110) + arc_length(90, 60))
    straight(run_w, 18, 24, gs, step=10.0)
    Lf(24, 110, 18, 24, gs, step=10.0)
    Lf(90, 60, 20, 24, gs, step=10.0)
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
    Lf(8 + closing, 160, 22, 27, step=10.0)                                    # the last corners end in a long fast kink into the grid straight
    p.mark('last_corner')
    straight(128, 24, 27, section='pit', step=12.0)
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
    pads = [dict(id='fang_boost', node=m['fang_start'] + 2, radius=5, strength=8, duration=1.0),
            dict(id='maw_boost', node=m['maw_exit'] + 3, radius=5, strength=9, duration=1.0),
            dict(id='leap_boost', node=m['leap_entry'] - 5, radius=5, strength=9, duration=1.0),
            dict(id='glacier_boost', node=m['glacier_exit'] + 1, radius=4, strength=8, duration=.9),
            dict(id='summit_boost', node=m['summit'] - 3, radius=5, strength=8, duration=1.0),
            dict(id='final_boost', node=m['last_corner'] + 6, radius=4, strength=9, duration=1.0)]
    # INFERNO RIFT: the ember lanes on the run-up (rectangular fire pads, staggered), the stronger line toward the Hellfire Leap
    for k, (back, offset) in enumerate(((46, -4.2), (32, 4.2), (20, -4.2))):
        pads.append(dict(id=f'ember_{k + 1}', node=m['leap_entry'] - back // 3, offset=offset, length=9, width=4.4, radius=4, kind='fire', strength=11, duration=1.3))
    zones = [dict(id='ice_lake', kind='frost', **{'from': m['fang_start'] - 6, 'to': m['lake_end'] + 3}, offset=0, width=20.0, grip=.74, steer=1.12, charge=1.4),
             dict(id='ice_shelf', kind='frost', **{'from': m['shelf_start'] - 4, 'to': m['glacier_entry'] - 1}, offset=0, width=11.0, grip=.7, steer=1.12, charge=1.4)]
    # VALHALLA KICKERS: the small jumps at the start of the great descent, a wide low kicker and a narrow high one on the flat summit
    kick = m['summit'] - 1
    ramps = [dict(id='valhalla_normal', variant='normal', node=kick, offset=-5.5, length=9, width=9.0, height=1.4, impulse=7.0),
             dict(id='valhalla_risk', variant='risk', node=kick, offset=6.0, length=10, width=5.0, height=2.6, impulse=9.6)]
    landing = [dict(id='valhalla_risk_landing', ramp='valhalla_risk', node=kick, offset=6.0, width=8.0, start=28.0, finish=58.0, quality='perfect', boost_strength=8, boost_duration=1.0),
               dict(id='valhalla_normal_landing', ramp='valhalla_normal', node=kick, offset=-5.5, width=10.0, start=18.0, finish=44.0, quality='clean', boost_strength=0, boost_duration=0)]
    ramps += cuts.hellfire_ramps(leap)
    pit = pit_data.build(ctx, frostfire_run_pit)       # the service lane beside the start straight (data only) and the spans of the gates it crosses
    return dict(
        boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[high, leap, glacier], grip_zones=zones, pitlane=pit['pitlane'], gate_spans=pit['gate_spans'],
        music_triggers=[dict(id='fang_marker', node=m['start_end'], event='frozen_fang_start'), dict(id='maw_marker', node=m['maw_entry'] - 8, event='dragons_maw_approach'),
                        dict(id='descent_marker', node=m['summit'], event='valhalla_descent_start')],
        # Recovery after a fall: a missed jump or a fall from the High Road puts the kart back near the FORK, not into the middle of the bulge it skipped (the nearest road node
        # of a kart that fell late is far along the bulge), so a fall always costs the run it wasted. `respawn_avoid` keeps interval points out of the second half of both bulges.
        respawn_avoid=[(m['split_entry'] + 9, m['split_exit'] - 1), (m['leap_entry'] + 9, m['leap_exit'] - 1)],
        extra_respawns={'high_mid': m['split_entry'] + 6, 'high_landing': ctx.node_after(m['split_exit'], 4),
                        'leap_mid': m['leap_entry'] + 7, 'leap_landing': ctx.node_after(m['leap_exit'], 4),
                        'glacier_mid': (m['glacier_entry'] + m['glacier_exit']) // 2, 'maw_mid': (m['maw_entry'] + m['maw_exit']) // 2,
                        'summit': m['summit'], 'lake_mid': m['lake_start']},
        palette=dict(asphalt=[.19, .21, .27], curb_a=[.58, .88, 1.0], curb_b=[1.0, .46, .12], ground=[.30, .36, .48],
                     deck=[.14, .16, .21], dash=[.90, .92, .98], pier=[.22, .25, .32], fascia=[.12, .14, .19],
                     # route deck / ramp surfaces: frosted timber and dark steel with ember-orange edges and a pale centre mark
                     bridge_deck=[.22, .24, .30], bridge_edge=[1.0, .50, .14], bridge_center=[.78, .90, 1.0], bridge_post=[.30, .27, .26],
                     ramp_deck=[.18, .19, .25], ramp_edge=[1.0, .52, .16], ramp_mark=[.90, .94, 1.0],
                     # the pit lane floor: darker service stone, grey apron, orange edges, painted white / yellow lines
                     pit_asphalt=[.16, .18, .23], pit_apron=[.30, .33, .40], pit_edge=[1.0, .48, .14], pit_line=[.92, .95, 1.0], pit_box=[.96, .76, .26]))


from tracks.frostfire_run_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
