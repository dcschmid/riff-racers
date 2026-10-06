"""MACHINE REIGN: Industrial Metal. Mechanical, rhythmic, precise.

Counter-clockwise loop (Razorline runs clockwise). Rhythm: FAST (Line Zero) -> RHYTHM (Hydraulic Row) -> TECHNICAL
(Assembly Bend) -> ROUTE CHOICE (Conveyor Cut) -> FLOW (Fan Hall) -> SPECTACLE (Press Floor) -> TECHNICAL (Robot Alley)
-> FLOW (Smelter Sweep) -> FAST (Final Cycle). Signature system: MACHINE RHYTHM - every moving machine keeps a
whole-beat period at 120 BPM (2 s = 4 beats, 4 s = 8 beats), so the timing is learnable and never mandatory:
a free lane of at least 4.4 m always remains. Shortcut: CONVEYOR CUT, a belt corridor that carries the kart.
"""
import math
from layout_path import Path as Line

META = dict(id='machine_reign', world_id='metal', laps=3, max_grid_size=12, width=14, shoulder=4)
SECTIONS = {
    'pit': ('START GRID', 'Assembly apron under the reign gate'),
    'line_zero': ('LINE ZERO', 'Full-throttle run past the stamping line'),
    'hydraulic': ('HYDRAULIC ROW', 'Pistons, gates and presses keep the beat'),
    'assembly': ('ASSEMBLY BEND', 'Right-angle turns between robot cells'),
    'conveyor': ('CONVEYOR CUT', 'A belt corridor carries the kart through the foundry'),
    'fan_hall': ('FAN HALL', 'Wide flowing hall, boost plates on the beat'),
    'press_floor': ('PRESS FLOOR', 'Mezzanine jump over the stamping presses'),
    'robot': ('ROBOT ALLEY', 'S-turns between sweeping robot arms'),
    'smelter': ('SMELTER SWEEP', 'Long drift around the smelting vats'),
    'final': ('FINAL CYCLE', 'Gate sprint to the line'),
}
START = (0.0, 0.0, 90.0)
GUESS = (150.0, 130.0, 0.0)
BOUNDS = [(12, 360), (12, 360), (-40, 40)]
SKY = 'night-sky-machine'
KIT = ('speaker-tower', 'track-light', 'pipe-module', 'furnace-gantry', 'piston-housing', 'piston-head', 'fan-rotor')
BARRIER_KIT = ('machine-barrier-a', 'machine-barrier-b')
SKYLINE = True
SKYLINE_COUNT = 14
DISTANT_RIGS = True
BPM = 120


def build(free):
    blade, west_run, closing = free
    p = Line(0, 0, 90, 'line_zero', elevation=True)
    p.start(width=15, speed=26)                                    # node 1: the finish line
    p.straight(blade, 15, 26)
    p.arc(-90, 26, 15, 20)                                         # SE corner
    # HYDRAULIC ROW (north-bound): machines on whole beats.
    p.straight(24, (15, 16), (20, 26), section='hydraulic')
    p.mark('row_start')
    p.straight(76, 16, 26)
    p.mark('row_end')
    # ASSEMBLY BEND: square-wave jog between robot cells (net heading 0).
    p.straight(6, (16, 11), (26, 15), section='assembly')
    for angle, run in ((-90, 8), (90, 8), (90, 8), (-90, 4)):
        p.arc(angle, 11, 11, 14)
        p.straight(run, 11, 15)
    # CONVEYOR CUT: the main road detours; the belt corridor cuts through the foundry.
    p.straight(14, (11, 13), (15, 22))
    p.mark('belt_entry')
    p.arc(-70, 16, 13, 16, section='conveyor')
    p.straight(5, 13, 16)
    p.arc(140, 16, 13, 16)
    p.straight(5, 13, 16)
    p.arc(-70, 16, 13, 16)
    p.mark('belt_exit')
    p.straight(8, 13, (16, 22))
    p.arc(-90, 22, 14, 20, section='fan_hall')                     # NE corner into the north side (west-bound)
    # FAN HALL: wide and flowing, boost plates on the beat.
    p.straight(14, (14, 18), (20, 24))
    p.mark('hall_start')
    p.arc(35, 40, 18, 24, drift=True)
    p.arc(-35, 40, 18, 24)
    p.straight(10, 18, 24)
    p.mark('hall_end')
    # PRESS FLOOR: presses, then a mezzanine climb with twin ramps.
    p.straight(8, (18, 16), (24, 22), section='press_floor')
    p.mark('press_start')
    p.straight(28, 16, 24)
    p.straight(34, 18, 25, rise=2.6, ease='smooth')
    p.straight(9, 18, 25)
    p.mark('ramp')
    p.straight(9, 18, 25)
    p.straight(38, (18, 14), (25, 22), rise=-2.6, ease='smooth')
    p.mark('floor_end')
    p.arc(-90, 20, 14, 18, section='robot')                        # NW corner into the west side (south-bound)
    p.straight(west_run * .3, (14, 12), (18, 24))
    # ROBOT ALLEY: two sets of S-turns between robot arms, a fast run between them.
    p.mark('robot_start')
    for angle in (-50, 100, -100, 50):
        p.arc(angle, 14, 12, 15)
    p.straight(west_run * .4, 12, (18, 24))
    p.mark('robot_mid')
    for angle in (40, -80, 40):
        p.arc(angle, 15, 12, 15)
    p.straight(west_run * .3, 12, (18, 22))
    # SMELTER SWEEP: the SW corner, a long drift (closing angle absorbs the solver's heading residual).
    p.arc(-90 + closing, 46, 15, 22, drift=True, section='smelter')
    p.mark('smelter_end')
    # FINAL CYCLE: gate sprint, then the grid straight.
    p.straight(20, (15, 16), (22, 26), section='final')
    p.mark('final_start')
    p.straight(70, 16, 26)
    p.mark('final_end')
    p.straight(42, (16, 15), (26, 26), section='pit')
    return p


GATE = dict(period=4.0, telegraph=1.0, strike=.25, extended=1.0, retract=.5, creep=.8, length=3.4)
PRESS = dict(kind='press', period=2.0, telegraph=.6, strike=.15, extended=.38, retract=.35, creep=.5, length=4.0, solid=.9)


def machine(ctx, name, node, side, kind, beat_offset, **over):
    """One machine on the beat grid: offsets are whole beats (0.5 s each)."""
    base = dict(PRESS if kind == 'press' else GATE)
    base.update(over)
    if kind != 'press':
        base['kind'] = kind
    base.setdefault('reach', 9.0)
    return dict(id=name, node=node, side=side, offset=round(beat_offset * 60.0 / BPM, 2), **base)


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 75.0, avoid=[(m['belt_entry'], m['belt_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    hazards = []
    # Hydraulic Row: piston (right) and gate (left) alternate on 8-beat cycles, then two presses on 4-beat cycles.
    hazards.append(machine(ctx, 'hyd_piston_a', ctx.node_after(m['row_start'], 6), 1, 'piston', 0, reach=7.5, length=3.2, **dict(telegraph=1.0)))
    hazards.append(machine(ctx, 'hyd_gate_a', ctx.node_after(m['row_start'], 6), -1, 'gate', 4, reach=9.0))
    hazards.append(machine(ctx, 'hyd_gate_b', ctx.node_after(m['row_start'], 36), 1, 'gate', 2, reach=9.0))
    hazards.append(machine(ctx, 'hyd_piston_b', ctx.node_after(m['row_start'], 36), -1, 'piston', 6, reach=7.5, length=3.2))
    hazards.append(machine(ctx, 'hyd_press_a', ctx.node_after(m['row_start'], 66), 1, 'press', 0, reach=6.0))
    hazards.append(machine(ctx, 'hyd_press_b', ctx.node_after(m['row_start'], 66), -1, 'press', 2, reach=6.0))
    # Press Floor: a pair of heavy presses before the mezzanine climb.
    hazards.append(machine(ctx, 'floor_press_a', ctx.node_after(m['press_start'], 12), 1, 'press', 1, reach=7.0, length=5.0))
    hazards.append(machine(ctx, 'floor_press_b', ctx.node_after(m['press_start'], 12), -1, 'press', 3, reach=7.0, length=5.0))
    # Final Cycle: two gate rows, same learnable weave.
    hazards.append(machine(ctx, 'cycle_gate_a', ctx.node_after(m['final_start'], 12), -1, 'gate', 0, reach=9.0))
    hazards.append(machine(ctx, 'cycle_gate_b', ctx.node_after(m['final_start'], 12), 1, 'gate', 4, reach=9.0))
    hazards.append(machine(ctx, 'cycle_gate_c', ctx.node_after(m['final_start'], 46), -1, 'gate', 2, reach=9.0))
    hazards.append(machine(ctx, 'cycle_gate_d', ctx.node_after(m['final_start'], 46), 1, 'gate', 6, reach=9.0))
    # Rhythm plates: boost on the beat through the Fan Hall.
    pads = [dict(id='line_boost', node=14, radius=4, strength=9, duration=1.1)]
    hall = ctx.node_after(m['hall_start'], 8)
    for k, meters in enumerate((0, 30, 60)):
        pads.append(dict(id=f'hall_plate_{k + 1}', node=ctx.node_after(hall, meters), offset=(-3.0, 3.0, -3.0)[k],
                         length=8, width=5.5, radius=4, strength=9, duration=1.0))
    pads.append(dict(id='smelter_boost', node=m['smelter_end'] + 4, radius=4, strength=9, duration=1.1))
    ramp = m['ramp']
    ramps = [dict(id='crane_normal', variant='normal', node=ramp, offset=-4.5, length=8, width=8.5, height=1.9, impulse=7.0),
             dict(id='crane_risk', variant='risk', node=ramp, offset=5.0, length=10, width=4.4, height=3.2, impulse=9.5)]
    landing = [dict(id='crane_risk_landing', ramp='crane_risk', node=ramp, offset=5.0, width=7.0, start=30.0, finish=48.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='crane_normal_landing', ramp='crane_normal', node=ramp, offset=-4.5, width=9.0, start=18.0, finish=38.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    profile = [(0, 0, 0, 22), (.25, .9, 0, 23), (.5, -.9, 0, 23), (.75, .9, 0, 23), (1, 0, 0, 22)]
    cut = ctx.route('conveyor_cut', 'CONVEYOR CUT', 'belt_entry', 'belt_exit', profile, 6.2, kind='corridor', timeout=7,
                    exit_strength=5, exit_duration=.5, reward='conveyor', label='CONVEYOR CUT', ai_trait='shortcut_usage',
                    entry_width=9.0, entry_u=.8, wall_penalty=dict(min_severity=7.5, speed_factor=.45, cooldown=1.0))
    belt = belt_zone(cut)
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[cut], conveyors=[belt],
        music_triggers=[dict(id='row_marker', node=m['row_start'] - 4, event='machine_rhythm_start')],
        extra_respawns={'jump_landing': ramp + 9, 'belt_mid': (m['belt_entry'] + m['belt_exit']) // 2},
        palette=dict(asphalt=[.095, .10, .105], curb_a=[.95, .52, .08], curb_b=[.30, .66, .66], ground=[.05, .048, .045],
                     deck=[.05, .052, .058], dash=[.55, .50, .36]))


def belt_zone(route):
    """Conveyor strip along the middle of the corridor chord (explicit frame: the corridor is not on a node frame)."""
    a, b = route['points'][0], route['points'][-1]
    dx, dz = b['x'] - a['x'], b['z'] - a['z']
    length = math.hypot(dx, dz)
    yaw = math.atan2(dx, dz)
    u0, u1 = .3, .92
    cx = a['x'] + dx * (u0 + u1) / 2
    cz = a['z'] + dz * (u0 + u1) / 2
    return dict(id='conveyor_belt', x=round(cx, 3), z=round(cz, 3), yaw=round(yaw, 4), y=a.get('y', 0), length=round(length * (u1 - u0), 2),
                width=4.6, push=14, node=route['node'])


def dress(P, ctx):
    """Foundry dressing from node-relative rules: machine hardware, robot cells, steam, chimneys, the belt hall."""
    from tracks import w1_common
    from layout_props import SIZE
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    gantry_rows = {h['node'] for h in track['timed_hazards'] if h['id'] in ('cycle_gate_a', 'cycle_gate_c', 'hyd_press_a')}
    P.hardware = w1_common.hazard_hardware(P, track, nodes, rows_with_gantry=gantry_rows)
    P.at_node('reign_arch', 'machine-arch', 1, 0, face='back', spans=True)
    w1_common.brake_boards(P, ctx, ctx.zone('assembly')[0] + 1, spacing=(60, 40, 24))
    P.line('line_pipe', ['pipe-module'], range(4, 13, 4), 1, 3.0)
    P.line('line_light', ['track-light'], range(3, ctx.zone('line_zero')[1], 3), -1, 2.1)
    lo, hi = ctx.zone('hydraulic')
    P.line('hyd_light', ['track-light'], range(lo + 1, hi, 4), 0, 2.1)
    for node in range(lo + 3, hi - 2, 6):
        P.at_node('hyd_steam', 'steam-vent-stack', node, P.outside(node) * (P.edge(node) + 3.5), face='road')
    # Assembly Bend: robot cells inside the jogs; lights on the outside.
    lo, hi = ctx.zone('assembly')
    for node in range(lo + 2, hi - 1, 5):
        side = P.outside(node)
        P.at_node('cell_pipe', 'pipe-module', node, -side * (P.edge(node) + 2.8), face='road')
        P.at_node('cell_light', 'track-light', node + 1, side * (P.edge(node) + 2.1))
    # Conveyor Cut: the foundry block sits on the belt corridor, doors at both mouths.
    route = track['shortcuts'][0]
    pts = route['points']
    mid = pts[len(pts) // 2]
    yaw = math.atan2(pts[-1]['x'] - pts[0]['x'], pts[-1]['z'] - pts[0]['z'])
    P.put('foundry_block', 'maintenance-block', mid['x'], mid['z'], yaw, spans=True)
    for point, nxt, back in ((pts[0], pts[1], True), (pts[-1], pts[-2], False)):
        heading = math.atan2(nxt['x'] - point['x'], nxt['z'] - point['z'])
        P.put('foundry_door', 'maintenance-door', point['x'] + math.sin(heading) * 7, point['z'] + math.cos(heading) * 7,
              heading + (math.pi if back else 0), spans=True)
    lo, hi = ctx.zone('conveyor')
    P.line('belt_light', ['track-light'], range(lo + 2, hi - 1, 4), -P.outside(lo + 4), 2.0)
    # Fan Hall and Press Floor: pipes and lights; Smelter: furnace-style vats are life glows + stacks.
    lo, hi = ctx.zone('fan_hall')
    P.line('hall_pipe', ['pipe-module'], range(lo + 2, hi - 1, 5), 1, 2.8)
    P.line('hall_light', ['track-light'], range(lo + 2, hi - 1, 4), -1, 2.1)
    lo, hi = ctx.zone('press_floor')
    P.line('floor_light', ['track-light'], range(lo + 4, hi - 1, 5), 0, 2.1)
    for node in (m['ramp'] - 4, m['ramp'] + 4):
        P.at_node('floor_speaker', 'speaker-tower', node, P.edge(node) + 6.0, face='road')
    lo, hi = ctx.zone('robot')
    P.line('robot_pipe', ['pipe-module', 'track-light'], range(lo + 3, hi - 1, 5), 0, 2.1)
    for node in range(ctx.zone('smelter')[0] + 2, ctx.zone('smelter')[1], 4):
        side = P.outside(node)
        P.at_node('smelter_stack', 'steam-vent-stack', node, side * (P.edge(node) + 5.0), face='road')
    lo, hi = ctx.zone('final')
    P.line('final_light', ['track-light'], range(lo + 2, hi, 4), 0, 2.1)
    lo, hi = ctx.zone('pit')
    for node, side, asset in ((hi - 2, 1, 'equipment-case-stack'), (hi - 5, -1, 'equipment-case-stack'),
                              (hi - 1, 1, 'speaker-tower'), (hi - 4, -1, 'speaker-tower')):
        P.at_node('pit_prop', asset, node, side * (P.edge(node) + 4.0))
    # Far field: tall stacks in a ring beyond the road, no collision.
    g = track['ground']
    for k in range(9):
        a = k * math.tau / 9 + .35
        P.put('far_stack', 'factory-smokestack', g['x'] + math.sin(a) * g['width'] * .43, g['z'] + math.cos(a) * g['depth'] * .43, a + math.pi, spans=True)
    return P


def light_pools(P, ctx):
    from layout_features import at
    m, nodes = ctx.marks, ctx.nodes

    def pool(node, along, lateral, y, color, radius, intensity, priority, energy=.35, pulse=.25):
        x, z, _ = at(nodes, node, along, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    pools = [pool(1, -4, 0, 7.5, [1, .78, .46], 20, 2.8, 3, .3, .15)]
    seen = set()
    for h in P.track['timed_hazards']:
        if h['node'] not in seen and len(seen) < 3:
            seen.add(h['node'])
            pools.append(pool(h['node'], -7, 0, 5.5, [.30, 1.0, .92], 12, 2.3, 2.4, .5, .35))
    pools.append(pool(m['belt_entry'], 8, 0, 4.5, [1, .55, .15], 10, 2.0, 2.2, .3, .2))
    for pad in P.track['boost_pads']:
        if pad['id'].startswith('hall_plate') and len(pools) < 8:
            pools.append(pool(pad['node'], 0, pad.get('offset', 0), 3.2, [.2, .9, .85], 8, 1.8, 2.0, .45, .35))
    return pools


def life(P, ctx):
    from layout_life import entry
    from layout_features import at
    from layout_props import face_yaw
    nodes, m = ctx.nodes, ctx.marks
    out = list(P.hardware)

    def put(name, asset, node, lateral, y, anim, along=0.0, **extra):
        x, z, heading = at(nodes, node, along, lateral)
        base = P.node_y(node) if P.elev else 0
        out.append(entry(name, asset, x, round(base + y, 3), z, face_yaw(heading, 1 if lateral >= 0 else -1, 'road'),
                         environment_animation=anim, **extra))
    # Fans on the Fan Hall walls, gears along the Hydraulic Row; both turn on the beat.
    lo, hi = ctx.zone('fan_hall')
    for k, node in enumerate(range(lo + 3, hi - 1, 6)):
        side = 1 if k % 2 == 0 else -1
        put(f'hall_fan_{k}', 'fan-rotor', node, side * (P.edge(node) + 2.6), 3.6, dict(type='rotate', axis='z', speed=.5, bpm_sync=True, music_gain=.2))
    lo, hi = ctx.zone('hydraulic')
    for k, node in enumerate(range(lo + 4, hi - 3, 8)):
        side = 1 if k % 2 == 0 else -1
        put(f'row_gear_{k}', 'gear-wheel', node, side * (P.edge(node) + 5.5), 0.0, dict(type='rotate', axis='z', speed=.25, bpm_sync=True, music_gain=.15))
    # Robot arms sweep through the Assembly Bend and Robot Alley.
    lo, hi = ctx.zone('assembly')
    arms = [(lo + 4, 1), (lo + 11, -1), (lo + 18, 1)]
    lo, hi = ctx.zone('robot')
    arms += [(m['robot_start'] + 3, -1), (m['robot_start'] + 14, 1), (m['robot_mid'] + 5, -1)]
    for k, (node, side) in enumerate(arms):
        put(f'robot_{k}', 'robot-arm', node, side * (P.edge(node) + 4.0), 0.0,
            dict(type='sweep', axis='y', speed=.12, amplitude=.7, music_gain=.2, phase=round(k * .17, 2)))
    # Steam: a scrolling plume over each stack.
    stacks = [i for i in P.items if i['id'].startswith(('hyd_steam', 'smelter_stack'))][:8]
    for k, item in enumerate(stacks):
        p = item['position']
        out.append(entry(f'steam_{k}', 'smoke-plume', p['x'], round(p['y'] + 5.6, 3), p['z'], item['yaw'], scale=1.2,
                         environment_animation=dict(type='scroll', axis='y', speed=.09, distance=4, phase=round(.5 + k * .37, 2), min=.65)))
    return out
