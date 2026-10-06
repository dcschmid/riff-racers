"""RAZORLINE RIOT: Thrash Metal. Fast straights, hard braking, rapid chicanes, compact jumps.

Lap rhythm: FAST (Blade Line) -> TECHNICAL (Brake Zone) -> FAST + gimmick (Breakneck Row) -> TECHNICAL (Saw Chicane)
-> ROUTE CHOICE (Pit Dive) -> SPECTACLE (Stage Dive) -> FLOW (Slash Drift) -> TECHNICAL (Mosh Wall) -> FAST (Final Thrash).
Signature gimmick: BREAKNECK GATES (alternating route gates). Shortcut: PIT DIVE (narrow service corridor).
Everything is positioned by node marks, so retuning a section moves its gates, pads and hazards with it.
"""
import math
from layout_path import Path as Line

META = dict(id='razorline_riot', world_id='metal', laps=3, max_grid_size=12, width=14, shoulder=4)
SECTIONS = {
    'pit': ('START GRID', 'Pit apron under the razor arch'),
    'blade': ('BLADE LINE', 'Full-throttle start straight under the razor arch'),
    'brake': ('BRAKE ZONE', 'Hard braking into a tight right-hand hairpin'),
    'breakneck': ('BREAKNECK ROW', 'Alternating route gates open and close the racing line'),
    'saw': ('SAW CHICANE', 'Four rapid direction changes between pit walls'),
    'pit_dive': ('PIT DIVE', 'A narrow service corridor cuts through the pit complex'),
    'stage_dive': ('STAGE DIVE', 'Compact twin ramps over the crowd barrier'),
    'slash': ('SLASH DRIFT', 'High-speed sweeping drift around the mosh field'),
    'mosh': ('MOSH WALL', 'Switchback hairpins along the speaker wall'),
    'final': ('FINAL THRASH', 'Last sprint, closing chicane and the line'),
}
START = (0.0, 0.0, 0.0)
GUESS = (170.0, 150.0, 0.0)
BOUNDS = [(90, 320), (30, 400), (-40, 40)]
SKY = 'night-sky-razorline'
KIT = ('speaker-tower', 'equipment-case-stack', 'track-light', 'maintenance-block', 'maintenance-door')
BARRIER_KIT = ('razor-barrier-a', 'razor-barrier-b')
SKYLINE = True
SKYLINE_COUNT = 12
DISTANT_RIGS = True


def build(free):
    """Clockwise rounded rectangle. Start/finish on the west side heading north; the main straight is the
    42 m grid, the closing chicane and the Blade Line. Free parameters close the loop (see layout_closure)."""
    blade, south_run, closing = free
    p = Line(0, 0, 0, 'blade', elevation=True)
    p.start(width=15, speed=26)                                    # node 1: the finish line
    p.straight(blade * .55, 15, 26)
    p.arc(10, 60, 15, 26)                                          # razor flick: a visual kink on the main straight
    p.arc(-10, 60, 15, 26)
    p.straight(blade * .45, 15, 26)
    # BRAKE ZONE: speed targets fall over 40 m so the AI (and the player) brake early into a tight 90.
    p.straight(40, (15, 13), (26, 14), section='brake')
    p.mark('brake_in')
    p.arc(100, 16, 13, 14, drift=True)
    p.mark('brake_out')
    # BREAKNECK ROW: wide, fast, three gate rows alternate which half of the road is open.
    p.straight(24, (13, 16), (14, 26), section='breakneck')
    p.mark('row_start')
    p.straight(84, 16, 26)
    p.mark('row_end')
    # SAW CHICANE
    p.straight(8, (16, 11), (26, 17), section='saw')
    for angle in (-34, 68, -68, 34):
        p.arc(angle, 12, 11, 16)
    p.straight(4, (11, 13), (16, 22))
    p.arc(80, 24, 13, 21)                                          # NE corner
    p.straight(16, 13, 21)                                         # a short run to line up with the corridor mouth
    # PIT DIVE: the main road detours around the pit block; the corridor cuts through the inside.
    p.mark('dive_entry')
    p.arc(-70, 17, 13, 16, section='pit_dive')
    p.straight(6, 13, 16)
    p.arc(140, 17, 13, 16)
    p.straight(6, 13, 16)
    p.arc(-70, 17, 13, 16)
    p.mark('dive_exit')
    # STAGE DIVE: climb to a plateau, twin ramps on flat road, descend to a long landing.
    p.straight(8, (13, 18), (21, 24), section='stage_dive')
    p.straight(38, 18, 25, rise=3.0, ease='smooth')
    p.straight(9, 18, 25)
    p.mark('ramp')
    p.straight(9, 18, 25)
    p.mark('plateau_end')
    p.straight(40, (18, 14), (25, 24), rise=-3.0, ease='smooth')
    p.mark('landing_end')
    # SLASH DRIFT: SE corner as a long fast arc
    p.arc(90, 46, 15, 24, drift=True, section='slash')
    p.mark('slash_end')
    # MOSH WALL: west-bound switchbacks (left hairpin, hot connector, right hairpin)
    p.straight(14, (15, 13), (24, 14), section='mosh')
    p.arc(-170, 16.5, 13, 15, drift=True)
    p.straight(20, (13, 14), (15, 22))
    p.mark('mosh_mid')
    p.arc(170, 16.5, 13, 15, drift=True)
    p.straight(south_run, 13, (15, 22))
    # FINAL THRASH: closing corner, chicane, then the grid straight.
    p.arc(90 + closing, 28, 14, 20, section='final')
    p.straight(18, (14, 15), (20, 24))
    for angle in (-25, 50, -25):
        p.arc(angle, 20, 13, 18)
    p.mark('final_chicane')
    p.straight(42, (14, 15), (22, 24), section='pit')              # START GRID
    return p


def gate_nodes(ctx):
    m = ctx.marks
    from tracklayout import auto_gates
    return auto_gates(ctx, 75.0, avoid=[(m['dive_entry'], m['dive_exit'] + 2)])


GATE = dict(kind='gate', period=4.0, telegraph=1.2, strike=.35, extended=1.1, retract=.5, creep=.8, length=3.4)


def gate_row(ctx, name, node, reach, start):
    """One Breakneck row: a gate on each side, half a cycle apart, so exactly one half of the road is open."""
    return [dict(id=f'{name}_{label}', node=node, side=side, reach=reach, offset=round((start + shift) % 4.0, 2), **GATE)
            for label, side, shift in (('l', -1, 0.0), ('r', 1, 2.0))]


def features(ctx):
    m = ctx.marks
    hazards = []
    # Breakneck Row: three rows 34 m apart (1.36 s at running speed). Rows 1 and 2 are phased so the SAME side is
    # open for a driver holding speed; row 3 flips it, so the weave needs reading the telegraph, not luck.
    hop = 34 / 25.0
    for k, (meters, start) in enumerate(((10, 0.0), (44, hop), (78, 2 * hop + 2.0))):
        hazards += gate_row(ctx, f'breakneck_{k + 1}', ctx.node_after(m['row_start'], meters), 12, start)
    # Mosh Wall: a second, narrower pair of rows on the hot connector before the closing corner (same idea).
    south = ctx.node_after(m['mosh_mid'], 100)
    for k, (meters, start) in enumerate(((0, 1.0), (36, 1.0 + 36 / 25.0 + 2.0))):
        hazards += gate_row(ctx, f'mosh_{k + 1}', ctx.node_after(south, meters), 10, start)
    pads = [dict(id='blade_boost', node=14, radius=4, strength=9, duration=1.1),
            dict(id='saw_exit_boost', node=m['dive_entry'] - 3, radius=4, strength=7, duration=.8),
            dict(id='mosh_exit_boost', node=ctx.node_after(m['mosh_mid'], 90), radius=4, strength=9, duration=1.1)]
    ramp = m['ramp']
    ramps = [dict(id='stage_normal', variant='normal', node=ramp, offset=-4.5, length=8, width=8.5, height=1.9, impulse=7.0),
             dict(id='stage_risk', variant='risk', node=ramp, offset=5.0, length=10, width=4.4, height=3.2, impulse=9.5)]
    landing = [dict(id='stage_risk_landing', ramp='stage_risk', node=ramp, offset=5.0, width=7.0, start=30.0, finish=48.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='stage_normal_landing', ramp='stage_normal', node=ramp, offset=-4.5, width=9.0, start=18.0, finish=38.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    corridor_profile = [(0, 0, 0, 21), (.25, .9, 0, 22), (.5, -.9, 0, 22), (.75, .9, 0, 22), (1, 0, 0, 21)]
    pit_dive = ctx.route('pit_dive', 'PIT DIVE', 'dive_entry', 'dive_exit', corridor_profile, 6.2, kind='corridor',
                         timeout=7, exit_strength=5, exit_duration=.5, reward='pit_dive', label='PIT DIVE', ai_trait='shortcut_usage', entry_width=9.0, entry_u=.8,
                         wall_penalty=dict(min_severity=7.5, speed_factor=.45, cooldown=1.0))
    mid = (m['dive_entry'] + m['dive_exit']) // 2
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[pit_dive],
        music_triggers=[dict(id='breakneck_marker', node=m['row_start'] - 4, event='breakneck_approach')],
        extra_respawns={'jump_landing': ramp + 9, 'dive_mid': mid},
        palette=dict(asphalt=[.085, .085, .10], curb_a=[.90, .07, .10], curb_b=[.86, .86, .88], ground=[.045, .035, .04],
                     deck=[.04, .04, .05], dash=[.52, .52, .55]))


def dress(P, ctx):
    """Road-side dressing from node-relative rules (never hand coordinates)."""
    from layout_props import SIZE
    from layout_life import skyline
    from tracks import w1_common
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    n = len(nodes)
    P.hardware = w1_common.hazard_hardware(P, track, nodes, rows_with_gantry={h['node'] for h in track['timed_hazards']
                                                                              if h['id'].endswith('_l') and h['id'].startswith('breakneck')})
    # Finish arch over the line; braking markers before the first and last switchback and the Saw Chicane.
    P.at_node('finish_arch', 'razor-blade-arch', 1, 0, face='back', spans=True)
    w1_common.brake_boards(P, ctx, m['brake_in'])
    w1_common.brake_boards(P, ctx, ctx.zone('mosh')[0] + 1, spacing=(60, 40, 24), side=-1)
    # Banners and speaker stacks along the Blade Line and the Breakneck Row; lights on the pit straight.
    lo, hi = ctx.zone('blade')
    P.line('banner', ['razor-banner'], range(lo + 6, hi - 2, 5), 0, 1.8)
    P.line('blade_speaker', ['speaker-tower'], range(lo + 10, hi - 6, 10), 1, 5.0)
    row_lo, row_hi = ctx.zone('breakneck')
    P.line('row_banner', ['razor-banner'], range(row_lo + 3, row_hi, 6), 0, 1.8)
    P.line('row_light', ['track-light'], range(row_lo + 2, row_hi, 4), 0, 2.1)
    # Saw Chicane: flight cases and track lights inside each bend.
    lo, hi = ctx.zone('saw')
    for node in range(lo + 3, hi - 1, 3):
        side = P.outside(node)
        P.at_node('saw_prop', ['equipment-case-stack', 'speaker-tower'][(node // 3) % 2], node, side * (P.edge(node) + 3.0))
        P.at_node('saw_light', 'track-light', node + 1, -side * (P.edge(node) + 2.1))
    # Pit Dive: the garage block sits on the corridor, doors at both mouths.
    route = track['shortcuts'][0]
    pts = route['points']
    mid = pts[len(pts) // 2]
    yaw = math.atan2(pts[-1]['x'] - pts[0]['x'], pts[-1]['z'] - pts[0]['z'])
    P.put('pit_block', 'maintenance-block', mid['x'], mid['z'], yaw, spans=True)
    for point, nxt, flip in ((pts[0], pts[1], math.pi), (pts[-1], pts[-2], 0.0)):
        heading = math.atan2(nxt['x'] - point['x'], nxt['z'] - point['z'])
        P.put('pit_door', 'maintenance-door', point['x'] + math.sin(heading) * 7, point['z'] + math.cos(heading) * 7,
              heading + (math.pi if flip == math.pi else 0), spans=True)
    lo, hi = ctx.zone('pit_dive')
    P.line('pit_light', ['track-light'], range(lo + 2, hi - 1, 4), -P.outside(lo + 4), 2.0)
    # Stage Dive: crowd silhouettes behind the landing, speaker stacks at the ramps, lights along the straight.
    lo, hi = ctx.zone('stage_dive')
    for node in range(m['ramp'] + 8, hi - 1, 5):
        for side in (-1, 1):
            P.at_node('jump_crowd', 'crowd-silhouettes', node, side * (P.edge(node) + 3.5))
    P.line('jump_speaker', ['speaker-tower'], [m['ramp'] - 3, m['ramp'] + 3], 0, 6.0)
    P.line('jump_light', ['track-light'], range(lo + 2, hi, 3), 0, 2.1)
    # Slash Drift and the Mosh Wall: crowd on the outside of the bends, speakers along the connector.
    lo, hi = ctx.zone('slash')
    for node in range(lo + 2, hi, 4):
        side = P.outside(node)
        P.at_node('slash_crowd', 'crowd-silhouettes', node, side * (P.edge(node) + 4.0))
        P.at_node('slash_tower', 'spotlight-tower', node + 2, side * (P.edge(node) + 9.0))
    lo, hi = ctx.zone('mosh')
    for node in range(lo + 3, hi - 2, 5):
        side = P.outside(node)
        P.at_node('mosh_speaker', 'speaker-tower', node, side * (P.edge(node) + 5.0))
    P.line('mosh_light', ['track-light'], range(lo + 2, hi - 1, 5), 0, 2.1)
    # Final Thrash: banners and lights; the pit apron carries cases and speakers behind the grid.
    lo, hi = ctx.zone('final')
    P.line('final_banner', ['razor-banner'], range(lo + 4, hi, 8), 0, 1.8)
    P.line('final_light', ['track-light'], range(lo + 2, hi, 4), 0, 2.1)
    lo, hi = ctx.zone('pit')
    for node, side, asset in ((hi - 2, 1, 'equipment-case-stack'), (hi - 5, -1, 'equipment-case-stack'),
                              (hi - 1, 1, 'speaker-tower'), (hi - 4, -1, 'speaker-tower')):
        P.at_node('pit_prop', asset, node, side * (P.edge(node) + 4.0))
    return P


def light_pools(P, ctx):
    """Practical light pools (red hazard rows, white arch, amber pit door, cyan landing)."""
    m, nodes = ctx.marks, ctx.nodes
    from layout_features import at

    def pool(node, along, lateral, y, color, radius, intensity, priority, energy=.4, pulse=.25):
        x, z, _ = at(nodes, node, along, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    pools = [pool(1, -4, 0, 7.5, [1, .86, .78], 20, 2.8, 3, .35, .15)]
    seen = set()
    for h in P.track['timed_hazards']:
        if h['node'] not in seen and len(seen) < 3:
            seen.add(h['node'])
            pools.append(pool(h['node'], -7, 0, 5.5, [1, .12, .16], 12, 2.4, 2.4, .55, .35))
    pools.append(pool(m['dive_entry'], 8, 0, 4.5, [1, .55, .15], 10, 2.0, 2.2, .3, .2))
    pools.append(pool(m['ramp'], 35, 0, 3.5, [.25, .72, 1.0], 9, 1.8, 2.0, .3, .3))
    return pools


def life(P, ctx):
    """Animated visuals: hazard leaves/lamps, crowds, sparks and light sweeps."""
    from tracks import w1_common
    from layout_life import entry, bounce
    from layout_features import at
    from layout_props import face_yaw
    nodes, m = ctx.nodes, ctx.marks
    out = list(P.hardware)
    # Crowd rows behind the landing and the slash bends bounce with the beat.
    crowd = [i for i in P.items if i['id'].startswith(('jump_crowd', 'slash_crowd'))][:10]
    for k, item in enumerate(crowd):
        p = item['position']
        out.append(entry(f'crowd_{k}', 'crowd-row-b' if k % 2 else 'crowd-row-a', p['x'], p['y'], p['z'], item['yaw'],
                         scale=1, environment_animation=bounce(round(k * .22, 2))))
    # Sparks off the brake zone and the pit door; light sweeps over the arch and slash drift.
    for k, node in enumerate((m['brake_in'] - 2, m['dive_entry'] + 2, m['mosh_mid'])):
        x, z, heading = at(nodes, node, 0, (P.edge(node) + 1.0) * (1 if k % 2 == 0 else -1))
        out.append(entry(f'sparks_{k}', 'ambient-sparks', x, round((P.node_y(node) if P.elev else 0) + 1.2, 3), z, heading,
                         unlit=True, environment_animation=dict(type='scroll', axis='y', speed=1.2, distance=1.5, minimum_energy=.55)))
    for k, off in enumerate((-18, -6, 6, 18)):
        x, z, heading = at(nodes, 1, off, P.edge(1) + 6)
        out.append(entry(f'arch_sweep_{k}', 'light-sweep', x, 10.8, z, face_yaw(heading, 1, 'road'),
                         environment_animation=dict(type='sweep', axis='z', speed=.12, amplitude=.6, music_gain=.35, phase=round(k * .25, 2))))
    return out
