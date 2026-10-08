"""IRON CHORUS: Heavy-Metal festival x steelworks x arcade arena, a ring around the Main Stage (about 1.8 km, ~74 s).

The Main Stage stands at the end of the start straight and every section circles it: ARENA (start straight, left sweep under
the LED wall) -> AMP CANYON (west bank: hairpin, big S, Amp Cut) -> GUITAR BRIDGE (behind the stage: loading ramp, body, rising
neck, headstock, curving descent) -> STEELWORKS (east edge: presses, slag belt, forge twist) -> BACKSTAGE (loop around the crew
compound, Backstage Cut with crate obstacles) -> SPEAKER JUMP (south edge: twin ramps on a plateau) -> MAIN STAGE FINALE (sweep
back onto the start straight in front of the stands).
"""
import math
from layout_path import Path as Line

META = dict(id='iron_chorus', world_id='metal', laps=3, max_grid_size=12, width=16, shoulder=4)
SECTIONS = {
    'arena': ('FESTIVAL ARENA', 'Packed stands, flame towers and the LED wall of the Main Stage'),
    'canyon': ('AMP CANYON', 'A hairpin and a big S between towering amplifier walls'),
    'guitar': ('GUITAR BRIDGE', 'Climb over the giant guitar and race along its neck'),
    'forge': ('STEELWORKS', 'Forge presses, conveyor lanes and a technical twist'),
    'backstage': ('BACKSTAGE', 'A loop around the crew compound and a crate-slalom shortcut through it'),
    'jump': ('SPEAKER JUMP', 'Twin ramps between giant speaker towers'),
    'finale': ('MAIN STAGE FINALE', 'The closing sweep back onto the Main Stage straight'),
    'pit': ('START GRID', 'Grid in front of the Main Stage'),
}
LOOP_R = 30.0                                   # radius of the loading spiral around the guitar body
ARENA_RUN = 104.0                                # second half of the start straight (the first 56 m lead from the grid)
PIT_RUN = 42.0                                  # run from the finale sweep to the finish line
RUN_UP = 40.0                                   # north run-up before the loading spiral (the canyon exit it later crosses)
START = (0.0, 0.0, 0.0)
GUESS = (60.0, 40.0, 0.0)
BOUNDS = [(0, 400), (0, 300), (-60, 60)]


def build(free):
    east_run, forge_run, closing = free
    run_up = RUN_UP
    p = Line(0, 0, 0, 'arena', elevation=True)
    p.start(width=18, speed=24)                                    # node 1: the finish line, heading north at the Main Stage
    # FESTIVAL ARENA: the long straight toward the Main Stage, then a wide left sweep in front of its LED wall.
    p.straight(56, 18, 24)
    p.mark('arena_mid')
    p.straight(ARENA_RUN, (18, 16), 24)
    p.arc(-140, 44, 16, 19, drift=True)                                        # sweep under the stage, heading south-west
    p.mark('arena_end')
    # AMP CANYON (west of the start straight): hairpin out of the sweep, then a big rhythmic S north between the amp walls
    # (the Amp Cut corridor cuts straight through the S).
    p.straight(30, (16, 14), (21, 24), section='canyon')
    p.mark('canyon_start')
    p.arc(150, 28, 14, 19, drift=True)                                         # amp hairpin, heading north-north-east
    p.straight(10, 14, 22)
    p.mark('cut_a_entry')
    p.arc(-70, 34, 14, 20, drift=True)
    p.arc(140, 34, 14, 20, drift=True)
    p.arc(-70, 34, 14, 20, drift=True)
    p.mark('cut_a_exit')
    p.straight(30, 14, 24)
    p.mark('canyon_end')
    # GUITAR BRIDGE: the canyon exit runs north on the ground, then the road winds up the loading spiral around the guitar body
    # and comes back east over its own canyon exit (the overpass), runs the flat body, the rising neck and the headstock, then
    # curves down on piers into the steelworks.
    p.straight(run_up, 16, 24, section='guitar')                               # fast run-up north, later passed over
    p.mark('guitar_start')
    p.arc(-280, LOOP_R, 16, 22, rise=9.0, ease='smooth', drift=True)               # loading spiral, climbing around the guitar body
    p.mark('spiral_end')
    p.straight(24, 16, 24, rise=1.0)                                           # deck crosses over the canyon exit (clearance >= 8 m)
    p.mark('overpass')
    p.straight(16, 16, 24, rise=.5)
    p.mark('body_start')
    p.straight(40, 16, 24)                                                     # flat guitar body
    p.mark('neck_start')
    p.straight(100, 16, 24, rise=2.5, ease='smooth')                           # the neck rises, strings and frets on the road
    p.mark('headstock')
    p.straight(24, 16, 24)                                                     # flat headstock crest with the fire pads
    p.straight(east_run, 16, 24, rise=-3.2)
    p.arc(45, 60, 16, 24, rise=-3.0, ease='smooth', drift=True)
    p.straight(60, 16, 24, rise=-3.6, ease='smooth')
    p.arc(45, 60, 16, 24, rise=-3.2, ease='smooth', drift=True)
    p.mark('guitar_end')
    # STEELWORKS (south-bound along the east edge): press row, conveyor lane, the forge twist, second press row.
    p.straight(16, (16, 14), (24, 25), section='forge')
    p.mark('press_a')
    p.straight(44, 14, 25)
    p.mark('twist_start')
    p.arc(-40, 34, 13, 18, drift=True)
    p.arc(80, 24, 13, 16, drift=True)
    p.arc(-40, 34, 13, 18, drift=True)
    p.mark('twist_end')
    p.straight(16, 13, (18, 25))
    p.mark('press_b')
    p.straight(forge_run, 14, 25)
    p.mark('forge_end')
    # BACKSTAGE: the wide road loops out around the crew compound; the Backstage Cut corridor goes straight through.
    p.straight(14, 15, 21, section='backstage')
    p.mark('cut_entry')
    p.arc(-90, 26, 15, 21, drift=True)
    p.arc(180, 26, 15, 21, drift=True)
    p.arc(-90, 26, 15, 21, drift=True)
    p.mark('cut_exit')
    p.straight(10, 15, (22, 25))
    # SPEAKER JUMP (west-bound along the south edge): corner, climb to a plateau, twin ramps between the speaker towers.
    p.arc(90, 40, 16, 21, section='jump', drift=True)
    p.straight(54, (16, 20), (21, 24), rise=4.0, ease='smooth')
    p.mark('jump_start')
    p.straight(20, 20, 24)
    p.mark('ramp')
    p.straight(12, 20, 24)
    p.straight(34, 24, 24)
    p.mark('landing_end')
    p.straight(52, (24, 18), (24, 22), rise=-4.0, ease='smooth')
    p.mark('jump_end')
    # MAIN STAGE FINALE: the closing sweep climbs back onto the start straight in front of the stands.
    p.arc(90 + closing, 50, 18, 22, section='finale', drift=True)
    p.mark('finale_end')
    p.straight(PIT_RUN, 18, 24, section='pit')
    return p


SKY = 'sky-iron-chorus'
KIT = ()
BARRIER_KIT = ('iron-barrier-a', 'iron-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
GROUND_MARGIN = 300.0
BPM = 148

PRESS = dict(kind='press', period=3.24, telegraph=.9, strike=.18, extended=.55, retract=.45, creep=.5, length=4.6, solid=.9)


def press(name, node, side, beat_offset, reach=6.5):
    """A forge press on the 8-beat (3.24 s) grid; offsets are whole beats (0.405 s each)."""
    return dict(id=name, node=node, side=side, offset=round(beat_offset * 60.0 / BPM, 3), reach=reach, **PRESS)


def press_rows(ctx):
    m = ctx.marks
    return [dict(node=ctx.node_after(m['press_a'], 8)), dict(node=ctx.node_after(m['press_b'], 4)), dict(node=ctx.node_after(m['press_b'], 26)),
            dict(node=ctx.node_after(m['press_b'], 48))]


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    windows = [(m['cut_a_entry'], m['cut_a_exit'] + 2), (m['cut_entry'], m['cut_exit'] + 2)]
    windows += [(h['node'] - 7, h['node'] + 3) for h in press_rows(ctx)]
    windows += [(c[k][0] + 8, c[k][1] - 8) for c in ctx.crossings for k in ('upper', 'lower')]    # no gate inside an overpass footprint
    return auto_gates(ctx, 90.0, avoid=windows)


def features(ctx):
    m = ctx.marks
    hazards = [
        press('forge_press_a1', ctx.node_after(m['press_a'], 8), 1, 0),
        press('forge_press_a2', ctx.node_after(m['press_a'], 8), -1, 4),
        press('forge_press_b1', ctx.node_after(m['press_b'], 4), -1, 2),
        press('forge_press_b2', ctx.node_after(m['press_b'], 26), 1, 6),
        press('forge_press_b3', ctx.node_after(m['press_b'], 48), -1, 0),
    ]
    pads = [dict(id='arena_boost', node=ctx.node_after(m['arena_mid'], 20), radius=4, strength=8, duration=1.0),
            dict(id='canyon_boost', node=m['cut_a_exit'] + 4, radius=4, strength=9, duration=1.1)]
    # Fire pads sit on the flat headstock (the validator wants near-flat road); the neck itself climbs at up to 11 %.
    for k, (meters, offset) in enumerate(((0, -4.0), (14, 4.0))):
        pads.append(dict(id=f'fret_pad_{k + 1}', node=ctx.node_after(m['headstock'], meters), offset=offset, length=9, width=4.6, radius=4,
                         kind='fire', strength=11, duration=1.3))
    pads.append(dict(id='forge_exit_boost', node=m['forge_end'] - 3, radius=4, strength=9, duration=1.1))
    pads.append(dict(id='backstage_boost', node=m['cut_exit'] + 8, radius=4, strength=9, duration=1.1))
    pads.append(dict(id='finale_boost', node=m['jump_end'] + 12, radius=4, strength=9, duration=1.1))
    ramp = m['ramp']
    ramps = [dict(id='speaker_normal', variant='normal', node=ramp, offset=-5.0, length=10, width=9.5, height=2.6, impulse=8.0),
             dict(id='speaker_risk', variant='risk', node=ramp, offset=6.5, length=12, width=5.0, height=4.0, impulse=10.8)]
    landing = [dict(id='speaker_risk_landing', ramp='speaker_risk', node=ramp, offset=6.5, width=8.0, start=38.0, finish=58.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='speaker_normal_landing', ramp='speaker_normal', node=ramp, offset=-5.0, width=10.0, start=26.0, finish=50.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    backstage = ctx.route('backstage_cut', 'BACKSTAGE CUT', 'cut_entry', 'cut_exit',
                          [(0, 0, 0, 21), (.12, 0, 0, 21), (.24, 0, 0, 20), (.32, .6, 0, 19), (.39, 0, 0, 19.5), (.46, -.6, 0, 19), (.53, 0, 0, 19.5),
                           (.60, .6, 0, 19), (.67, 0, 0, 19.5), (.74, -.6, 0, 19.5), (.82, 0, 0, 20.5), (.92, 0, 0, 21), (1, 0, 0, 22)],
                          6.0, kind='corridor', timeout=9, exit_strength=6, exit_duration=.6, reward='backstage', label='BACKSTAGE CUT',
                          ai_trait='shortcut_usage', entry_width=7.0, entry_u=.8,
                          wall_penalty=dict(min_severity=6.5, speed_factor=.5, cooldown=1.0))
    amp = ctx.route('amp_cut', 'AMP CUT', 'cut_a_entry', 'cut_a_exit',
                    [(0, 0, 0, 21), (.25, 0, 0, 22), (.5, 0, 0, 22), (.75, 0, 0, 22), (1, 0, 0, 22)],
                    6.4, kind='corridor', timeout=8, exit_strength=5, exit_duration=.5, reward='amp', label='AMP CUT',
                    ai_trait='drift_skill', entry_width=9.0, entry_u=.8,
                    wall_penalty=dict(min_severity=7.0, speed_factor=.55, cooldown=1.0))
    lane_row = m['cut_a_exit'] + 3
    lanes = [dict(id=f'amp_lane_{k}', node=ctx.node_after(lane_row, meters), offset=off, width=3.4, length=6.0, period=4, phase=ph,
                  duty=.5, strength=10, duration=.9)
             for k, (meters, off, ph) in enumerate(((0, -3.4, 0.0), (0, 3.4, .5), (22, -3.4, .5), (22, 3.4, 0.0)), 1)]
    belt_node = ctx.node_after(m['press_a'], 28)
    belts = [dict(id='slag_belt', node=belt_node, offset=-4.2, length=26, width=4.4, push=7, rail='steel')]
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[amp, backstage], conveyors=belts, pulse_lanes=lanes,
        music_triggers=[dict(id='stage_marker', node=m['jump_end'] + 20, event='stage_approach')],
        respawn_avoid=[(h['node'] - 6, h['node'] + 2) for h in hazards],
        extra_respawns={'jump_landing': ramp + 9, 'backstage_mid': (m['cut_entry'] + m['cut_exit']) // 2,
                        'amp_mid': (m['cut_a_entry'] + m['cut_a_exit']) // 2, 'guitar_top': m['headstock'] + 2,
                        'forge_approach': m['guitar_end'] - 2, 'forge_gauntlet': m['press_b'] - 6},
        palette=dict(asphalt=[.48, .46, .49], curb_a=[.93, .17, .10], curb_b=[.94, .91, .86], ground=[.50, .34, .27],
                     ramp_deck=[.62, .17, .10], ramp_edge=[1.0, .80, .10], ramp_mark=[.96, .93, .86],
                     deck=[.36, .20, .14], dash=[.92, .88, .74], pier=[.46, .40, .40], fascia=[.66, .12, .09],
                     bridge_deck=[.40, .22, .15], bridge_edge=[1.0, .55, .10], bridge_center=[.94, .90, .80], bridge_post=[.46, .40, .40]))


from tracks.iron_chorus_dress import dress, life, light_pools      # noqa: E402  (scenery, animated life and light pools)
