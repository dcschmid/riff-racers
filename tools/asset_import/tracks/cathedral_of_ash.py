"""CATHEDRAL OF ASH: Doom Metal. Large, heavy, flowing, monumental.

Clockwise rectangle with a long climb to the upper nave, broad drift sweepers, huge slow DOOM GATES, a dramatic
jump over the Furnace Altar and the CRYPT DROP: the main road drops through a tight descending chapel bump while a
risky ledge ramp on the outside half flies straight over the bump's base to the lower road below (same direction of
travel, 5-6 m lower). Heights: nave climb to ~12 m, drop to ~6 m, second climb (Bell Tower) and a long organ descent.
Rhythm: FLOW (Nave) -> DRIFT (Ash Procession) -> GIMMICK (Doom Gates) -> SPECTACLE (Furnace Altar) -> ROUTE (Crypt
Drop) -> CLIMB (Bell Tower) -> TECHNICAL (Chain Hall) -> FLOW (Organ Sweep) -> FAST (Requiem Straight).
"""
import math
from layout_path import Path as Line

META = dict(id='cathedral_of_ash', world_id='metal', laps=3, max_grid_size=12, width=16, shoulder=4)
SECTIONS = {
    'pit': ('START GRID', 'Rose-window apron before the nave'),
    'nave': ('NAVE APPROACH', 'A long climbing straight between giant columns'),
    'procession': ('ASH PROCESSION', 'Broad sweeping corners under the vault ribs'),
    'doom': ('DOOM GATES', 'Colossal iron gates open and close the hall'),
    'altar': ('FURNACE ALTAR', 'A dramatic jump over the glowing altar pit'),
    'crypt': ('CRYPT DROP', 'Chapel bump, or leap the ledge to the crypt road'),
    'bell': ('BELL TOWER CLIMB', 'Up the tower road between hanging chains'),
    'chain': ('CHAIN HALL', 'A few heavy chicanes between iron chains'),
    'organ': ('ORGAN SWEEP', 'A long descending sweeper past the pipes'),
    'requiem': ('REQUIEM STRAIGHT', 'The final run under the furnace rose window'),
}
START = (0.0, 0.0, 0.0)
GUESS = (160.0, 110.0, 0.0)
BOUNDS = [(12, 420), (12, 420), (-40, 40)]
SKY = 'night-sky-cathedral'
KIT = ('pipe-module', 'furnace-module', 'furnace-gantry', 'track-light')
BARRIER_KIT = ('ash-barrier-a', 'ash-barrier-b')
SKYLINE = False
DISTANT_RIGS = True
BPM = 74


def build(free):
    blade, south_run, closing = free
    p = Line(0, 0, 0, 'nave', elevation=True)
    p.start(width=18, speed=22)                                    # node 1: the finish line
    p.straight(blade, (18, 20), 24, rise=4.0, ease='smooth')
    p.mark('nave_end')
    p.arc(90, 30, 20, 20, rise=1.0, section='procession')          # NW corner
    p.straight(40, 20, 24, rise=.5)
    p.arc(25, 70, 20, 22, drift=True, rise=.5)
    p.arc(-25, 70, 20, 22, rise=.5)
    p.straight(30, 20, 24, rise=.4)
    p.arc(-25, 70, 20, 22, drift=True, rise=.4)
    p.arc(25, 70, 20, 22, rise=.4)
    p.straight(40, 20, 24, rise=.5)
    p.mark('procession_end')
    p.arc(90, 30, 20, 20, rise=1.0)                                # NE corner, heading south
    # DOOM GATES
    p.straight(28, 20, (20, 24), rise=1.0, section='doom')
    p.mark('gates_start')
    p.straight(100, 20, 24, rise=1.0)
    p.mark('gates_end')
    # FURNACE ALTAR: climb to the plateau, twin ramps on flat road, long landing.
    p.straight(30, (20, 18), (24, 22), rise=2.0, ease='smooth', section='altar')
    p.straight(10, 18, 24)
    p.mark('altar_ramp')
    p.straight(10, 18, 24)
    p.straight(46, 18, 24)
    p.mark('altar_end')
    # CRYPT DROP: a flat plateau for the ledge ramp, then the descending chapel bump.
    p.straight(24, (18, 12), (24, 20), section='crypt')
    p.mark('ledge', -1)                                            # the lip ramp sits on the last flat plateau segment
    p.mark('drop_entry', -4)
    # The chapel bump (left, right, right, left) descends ~6 m over ~79 m of road; a narrow shoulder leaves a void
    # beside the road, so a short jump lands on the terrain far below (recovery) instead of on a deck.
    first = len(p.nodes)
    total = 4 * (math.pi / 2 * 9) + 22
    for kind, value, radius in (('arc', -90, 9), ('straight', 6, 0), ('arc', 90, 9), ('straight', 10, 0), ('arc', 90, 9), ('straight', 6, 0), ('arc', -90, 9)):
        if kind == 'arc':
            p.arc(value, radius, 12, 15, rise=-6.0 * (math.pi / 2 * radius) / total)
        else:
            p.straight(value, 12, 15, rise=-6.0 * value / total)
    for node in p.nodes[first - 1:]:
        node['shoulder'] = 1.5
    p.mark('landing')
    p.mark('drop_exit', 4)
    p.straight(40, (12, 16), (16, 22))
    p.arc(90, 28, 16, 20, section='bell')                          # SE corner, heading west
    # BELL TOWER CLIMB
    p.straight(70, 16, (20, 22), rise=4.6, ease='smooth')
    p.mark('bell_end')
    # CHAIN HALL: heavy chicanes at height.
    p.straight(24, 16, 22, section='chain')
    for angle in (-35, 70, -35):
        p.arc(angle, 28, 16, 17, drift=True)
    p.straight(south_run, 16, 22)
    p.mark('chain_end')
    # ORGAN SWEEP: the long descent, then the closing corner.
    descent, l1, l2, l3 = p.y, math.pi / 4 * 80, 30.0, math.pi / 4 * 40
    p.arc(45, 80, 18, 22, drift=True, rise=-descent * l1 / (l1 + l2 + l3), section='organ')
    p.straight(30, 18, 24, rise=-descent * l2 / (l1 + l2 + l3))
    p.arc(45 + closing, 40, 18, 22, rise=-p.y)                     # everything left of the descent: the line sits at height 0
    p.mark('organ_end')
    # REQUIEM STRAIGHT + the grid
    p.straight(24, 18, 24, section='requiem')
    p.straight(42, 18, (24, 24), section='pit')
    return p


DOOM = dict(kind='doom', period=14.0, telegraph=4.0, strike=3.0, extended=2.5, retract=3.0, creep=1.2, length=3.6)


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['drop_entry'], m['drop_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    hazards = []
    for k, (meters, start) in enumerate(((14, 0.0), (64, 7.0))):
        node = ctx.node_after(m['gates_start'], meters)
        for label, side in (('l', -1), ('r', 1)):
            hazards.append(dict(id=f'doom_{k + 1}_{label}', node=node, side=side, reach=11.0, offset=start, **DOOM))
    pads = [dict(id='nave_boost', node=14, radius=4, strength=9, duration=1.1),
            dict(id='gates_exit_boost', node=m['gates_end'] - 1, radius=5, strength=8, duration=1.0),
            dict(id='requiem_boost', node=ctx.zone('requiem')[0] + 3, radius=5, strength=9, duration=1.1)]
    altar, ledge = m['altar_ramp'], m['ledge']
    ramps = [dict(id='altar_normal', variant='normal', node=altar, offset=-5.0, length=9, width=8.0, height=2.4, impulse=7.8),
             dict(id='altar_risk', variant='risk', node=altar, offset=5.5, length=11, width=5.0, height=4.0, impulse=10.8),
             dict(id='crypt_lip', variant='risk', node=ledge, offset=3.0, length=9, width=5.0, height=3.2, impulse=10.0)]
    landing = [dict(id='altar_risk_landing', ramp='altar_risk', node=altar, offset=5.5, width=8.0, start=36.0, finish=58.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='altar_normal_landing', ramp='altar_normal', node=altar, offset=-5.0, width=10.0, start=22.0, finish=44.0,
                    quality='clean', boost_strength=0, boost_duration=0),
               dict(id='crypt_landing', ramp='crypt_lip', node=ledge, offset=3.0, width=8.0, start=50.0, finish=74.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0)]
    drop = crypt_route(ctx)
    return dict(
        timed_hazards=hazards, boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[drop],
        music_triggers=[dict(id='gates_marker', node=m['gates_start'] - 5, event='doom_gates_approach')],
        extra_respawns={'altar_landing': altar + 11, 'crypt_low': m['landing'] + 4},
        palette=dict(asphalt=[.15, .135, .14], curb_a=[.92, .32, .06], curb_b=[.56, .50, .44], ground=[.07, .055, .055],
                     deck=[.09, .08, .085], dash=[.52, .46, .38], pier=[.20, .185, .19], fascia=[.10, .09, .095],
                     bridge_deck=[.20, .10, .06], bridge_edge=[1.0, .42, .10], bridge_center=[.95, .72, .40], bridge_post=[.22, .20, .21]))


def crypt_route(ctx):
    """Straight ledge flight over the chapel bump: entry on the plateau, lip ramp, landing, exit on the lower road."""
    m = ctx.marks
    nodes = ctx.nodes
    ledge, landing = m['ledge'], m['landing']
    entry = ledge - 3
    exit_ = landing + 4
    from layout_features import distance
    chord = distance(nodes[entry - 1], nodes[exit_ - 1])
    ya, yb = nodes[entry - 1].get('y', 0), nodes[exit_ - 1].get('y', 0)
    lip_along = 3 * 6.0 + 5.0                                       # from the entry node to the ramp lip (m)
    land_along = 3 * 6.0 + 58.0

    def y_at(u, absolute):
        return round(absolute - (ya + (yb - ya) * u), 3)

    u_lip, u_land = lip_along / chord, land_along / chord
    lip_y = nodes[ledge - 1].get('y', 0) + 3.2
    land_y = nodes[landing - 1].get('y', 0)
    profile = [(0, 0, 0, 23), (u_lip, 3.0, y_at(u_lip, lip_y), 26, dict(air=True)),
               (u_land, 3.0, y_at(u_land, land_y), 24, dict(air=True)), (1, 0, 0, 22)]
    return ctx.route('crypt_drop', 'CRYPT DROP', 'drop_entry', 'drop_exit', profile, 6.0, kind='drop', timeout=9,
                     exit_strength=0, exit_duration=0, reward='crypt_drop', label='CRYPT DROP', ai_trait='shortcut_usage', entry_u=.95)


def dress(P, ctx):
    """Monumental dressing: columns, vault ribs, braziers, chains, the rose window and the crypt ledge."""
    from tracks import w1_common
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    P.hardware = w1_common.hazard_hardware(P, track, nodes)
    # Nave: columns on both sides, rib arches over the road, braziers along the barrier.
    lo, hi = ctx.zone('nave')
    P.line('column', ['cathedral-column'], range(lo + 3, hi - 2, 7), 0, 6.5)
    for node in range(lo + 8, hi - 4, 12):
        P.at_node('rib_arch', 'cathedral-rib-arch', node, 0, face='forward', spans=True)
    P.line('brazier', ['fire-brazier'], range(lo + 2, hi - 1, 4), 0, 2.9)
    P.at_node('rose_window', 'rose-window', m['nave_end'] - 1, 0, along=60.0, face='back', spans=True)
    # Procession: sweeping lines of columns and braziers on the outside of the bends.
    lo, hi = ctx.zone('procession')
    for node in range(lo + 2, hi - 1, 7):
        side = P.outside(node)
        P.at_node('column', 'cathedral-column', node, side * (P.edge(node) + 7.0), face='road')
    P.line('brazier', ['fire-brazier'], range(lo + 3, hi - 1, 5), -1, 2.9)
    # Doom Gates: columns flank the hall; arches announce each pair.
    lo, hi = ctx.zone('doom')
    P.line('column', ['cathedral-column'], range(lo + 2, hi, 6), 0, 6.5)
    for h in track['timed_hazards']:
        if h['side'] == 1:
            P.at_node('gate_arch', 'cathedral-rib-arch', h['node'], 0, along=-12.0, face='forward', spans=True)
    # Furnace Altar: furnaces and braziers around the pit, columns along the landing.
    lo, hi = ctx.zone('altar')
    for node in range(lo + 2, hi - 1, 5):
        for side in (-1, 1):
            P.at_node('altar_furnace', 'furnace-module', node, side * (P.edge(node) + 6.5), face='road')
    P.line('brazier', ['fire-brazier'], range(lo + 1, hi, 4), 0, 2.9)
    # Crypt Drop: the ledge gate over the lip and a ring of braziers on the bump; columns beyond the void.
    P.at_node('crypt_ledge', 'crypt-ledge', m['ledge'], 3.0, along=15.5, face='forward', spans=True)
    lo, hi = ctx.zone('crypt')
    P.line('brazier', ['fire-brazier'], range(lo + 1, m['ledge'], 3), 0, 2.9)
    for node in range(m['ledge'] + 4, m['landing'], 4):
        P.at_node('crypt_brazier', 'fire-brazier', node, -P.outside(node) * (P.edge(node) + 2.9), face='road')
    P.at_node('crypt_column', 'cathedral-column', m['ledge'] + 8, 26.0, face='road')
    # Bell Tower climb and Chain Hall: chain gantries on both sides, columns behind.
    lo, hi = ctx.zone('bell')
    P.line('chain_gantry', ['chain-gantry'], range(lo + 4, hi - 1, 5), 0, 3.0)
    P.line('column', ['cathedral-column'], range(lo + 2, hi, 6), 0, 7.5)
    lo, hi = ctx.zone('chain')
    for node in range(lo + 3, hi - 1, 4):
        side = P.outside(node)
        P.at_node('chain_gantry', 'chain-gantry', node, side * (P.edge(node) + 3.5), face='road')
    P.line('brazier', ['fire-brazier'], range(lo + 2, hi, 4), -1, 2.9)
    # Organ Sweep: pipe organ rows on the outside; Requiem: the grid under braziers.
    lo, hi = ctx.zone('organ')
    for node in range(lo + 1, hi, 3):
        side = P.outside(node)
        P.at_node('organ_pipe', 'pipe-module', node, side * (P.edge(node) + 3.0), face='road', scale=[1.0, 2.2, 1.0])
    P.line('brazier', ['fire-brazier'], range(lo + 2, hi, 5), -1, 2.9)
    lo, hi = ctx.zone('requiem')
    P.line('brazier', ['fire-brazier'], range(lo, hi, 2), 0, 2.9)
    lo, hi = ctx.zone('pit')
    P.line('grid_brazier', ['fire-brazier'], range(lo, hi + 1, 2), 0, 2.9)
    # Far field: a ring of huge columns beyond the road, no collision.
    g = track['ground']
    for k in range(10):
        a = k * math.tau / 10 + .3
        P.put('far_column', 'cathedral-column', g['x'] + math.sin(a) * g['width'] * .42, g['z'] + math.cos(a) * g['depth'] * .42, a,
              scale=[1.8, 1.8, 1.8], spans=True)
    return P


def light_pools(P, ctx):
    from layout_features import at
    m, nodes = ctx.marks, ctx.nodes

    def pool(node, along, lateral, y, color, radius, intensity, priority, energy=.3, pulse=.2):
        x, z, _ = at(nodes, node, along, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    pools = [pool(1, -4, 0, 7.5, [1, .55, .28], 20, 2.6, 3, .25, .12), pool(m['ledge'], 6, 3.0, 5.5, [1, .42, .12], 12, 2.5, 2.4, .4, .3),
             pool(m['altar_ramp'], 18, 0, 3.5, [1, .36, .08], 14, 2.6, 2.2, .45, .3)]
    seen = set()
    for h in P.track['timed_hazards']:
        if h['node'] not in seen and len(seen) < 2:
            seen.add(h['node'])
            pools.append(pool(h['node'], -8, 0, 6.0, [1, .4, .12], 14, 2.3, 2.2, .35, .25))
    return pools


def life(P, ctx):
    """Animated visuals: the slow doom leaves, drifting ash plumes over braziers, embers at the altar."""
    from layout_life import entry
    out = list(P.hardware)
    braziers = [i for i in P.items if i['id'].startswith(('brazier', 'altar_furnace'))]
    for k, item in enumerate(braziers[:14:2]):
        p = item['position']
        out.append(entry(f'ash_{k}', 'smoke-plume', p['x'], round(p['y'] + 7.2, 3), p['z'], item['yaw'], scale=1.6,
                         environment_animation=dict(type='scroll', axis='y', speed=.07, distance=5, phase=round(.4 + k * .31, 2), min=.6)))
    altar = [i for i in P.items if i['id'].startswith('altar_furnace')][:6]
    for k, item in enumerate(altar):
        p = item['position']
        out.append(entry(f'embers_{k}', 'ambient-sparks', p['x'], round(p['y'] + 3.0, 3), p['z'], item['yaw'], unlit=True,
                         environment_animation=dict(type='scroll', axis='y', speed=1.0, distance=2.2, minimum_energy=.5)))
    return out
