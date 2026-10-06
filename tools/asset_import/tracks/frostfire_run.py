"""FROSTFIRE RUN: Viking / Folk Metal. Open, vertical, fast, adventurous (mountain night, timber, steel, fire and snow).

Counter-clockwise valley loop that climbs a ridge and descends timber switchbacks (about 14 m of height). Rhythm:
FAST (Fire Pits) -> CLIMB (Watchfire Ridge) -> ROUTE CHOICE (Summit: High Road / Low Road) -> TECHNICAL (Timber
Switchbacks) -> FLOW (Frost Lake) -> SPECTACLE (Cliff Bridge jump) -> FAST (Hall Straight).
HIGH ROAD: a narrow timber bridge deck above the wide Low Road, faster, with route jumps and fire pads, and no walls.
LOW ROAD: the wide main line, slightly slower. FIRE pads: strong boost lanes. FROST zones: low grip, quick steering,
fast drift charging (a handling line). No horned-helmet stereotypes: steel-and-timber architecture, banners, fire.
"""
import math
from layout_path import Path as Line

META = dict(id='frostfire_run', world_id='metal', laps=3, max_grid_size=12, width=16, shoulder=4)
SECTIONS = {
    'pit': ('START GRID', 'Torch-lit grid under the timber arch'),
    'fire': ('FIRE PITS', 'A fast run with ember boost lanes'),
    'ridge': ('WATCHFIRE RIDGE', 'The climb: sweeping bends past burning watchfires'),
    'summit': ('SUMMIT SPLIT', 'High Road over the gorge, or the wide Low Road'),
    'switchback': ('TIMBER SWITCHBACKS', 'Steep descent on timber-braced hairpins'),
    'frost': ('FROST LAKE', 'Slippery frozen bends that reward drifting'),
    'cliff': ('CLIFF BRIDGE', 'A long jump across the gorge to the valley road'),
    'hall': ('HALL STRAIGHT', 'The final run toward the distant great hall'),
}
START = (0.0, 0.0, 90.0)
GUESS = (190.0, 90.0, 0.0)
BOUNDS = [(12, 420), (12, 420), (-40, 40)]
SKY = 'night-sky-frostfire'
KIT = ('track-light',)
BARRIER_KIT = ('frost-barrier-a', 'frost-barrier-b')
SKYLINE = False
DISTANT_RIGS = False
BPM = 140
HALL_ALONG = 228.0
SUMMIT_RUN = 96.0                           # straight after the split, before the NW corner
BULGE, BULGE_R, DIP = 55, 44, 2.4          # Low Road bulge around the gorge: arc angle, radius, mid-span dip (m)
RAMP_LEN = 18.0                             # length of each hump ramp (m)
DECK_H = 3.6                                # High Road hump above the main road
SEPARATION = 16.5                           # road-centre to chord distance beyond which the footprints are disjoint


def build(free):
    valley, west_run, closing = free
    p = Line(0, 0, 90, 'fire', elevation=True)
    p.start(width=16, speed=26)                                    # node 1: the finish line
    p.straight(valley, 16, 26)
    p.mark('fire_end')
    p.arc(-90, 30, 16, 20, section='ridge')                        # SE corner, heading north
    # WATCHFIRE RIDGE: a climbing S-bend sequence, 14 m over ~250 m.
    p.straight(30, 16, 24, rise=2.0)
    p.arc(30, 50, 16, 22, rise=3.0, drift=True)
    p.arc(-30, 50, 16, 22, rise=3.0)
    p.straight(24, 16, 24, rise=1.5)
    p.arc(-30, 50, 16, 22, rise=2.5, drift=True)
    p.arc(30, 50, 16, 22, rise=2.0)
    p.straight(20, 16, 24)
    p.mark('ridge_end')
    p.arc(-90, 30, 16, 20, section='summit')                       # NE corner, heading west
    # SUMMIT SPLIT: Low Road bulges around the gorge; the High Road bridge crosses it.
    p.straight(24, (16, 18), (20, 24))
    p.mark('split_entry')
    p.arc(-BULGE, BULGE_R, 18, 20)
    p.arc(BULGE, BULGE_R, 18, 20, rise=-DIP)
    p.arc(BULGE, BULGE_R, 18, 20, rise=DIP)
    p.arc(-BULGE, BULGE_R, 18, 20)
    p.mark('split_exit')
    p.straight(SUMMIT_RUN, (18, 16), (24, 24))
    p.arc(-90, 26, 16, 20, section='switchback')                   # NW corner, heading south
    # TIMBER SWITCHBACKS: a hairpin pair on a steady 10 m descent.
    p.straight(30, 16, (20, 16), rise=-1.5)
    p.mark('sb_start')
    p.arc(180, 14, 14, 13, drift=True, rise=-2.5)
    p.straight(46, 14, (13, 18), rise=-2.0)
    p.arc(-180, 14, 14, 13, drift=True, rise=-2.5)
    p.straight(30, 14, (13, 18), rise=-1.5)
    p.mark('sb_end')
    # FROST LAKE: two frozen S-bends on the descent, then the closing sweepers (the closing angle absorbs the heading residual).
    p.arc(35, 60, 18, 22, drift=True, section='frost', rise=-.5)
    p.mark('frost_mid')
    p.arc(-35, 60, 18, 22, rise=-.5)
    p.arc(-35, 60, 18, 22, drift=True, rise=-.5)
    p.mark('frost_b')
    p.arc(35, 60, 18, 22, rise=-.5)
    p.straight(west_run, 18, (22, 24), rise=-.2)
    p.arc(-90 + closing, 40, 18, 22, drift=True, rise=-.3)
    p.mark('frost_end')
    # CLIFF BRIDGE: plateau for the jump, then HALL STRAIGHT down to the line.
    p.straight(24, (18, 16), (24, 26), section='cliff')
    p.straight(10, 16, 26)
    p.mark('cliff_ramp')
    p.straight(10, 16, 26)
    p.straight(40, 16, 26)
    p.mark('cliff_end')
    p.straight(46, 16, 26, rise=-p.y, section='hall')
    p.straight(42, 16, (26, 26), section='pit')
    return p


def gate_nodes(ctx):
    from tracklayout import auto_gates
    m = ctx.marks
    return auto_gates(ctx, 85.0, avoid=[(m['split_entry'], m['split_exit'] + 2)])


def features(ctx):
    m = ctx.marks
    pads = [dict(id='valley_boost', node=12, radius=4, strength=9, duration=1.1)]
    # FIRE PITS: staggered ember lanes (rectangular fire pads), the stronger speed line.
    base = ctx.node_after(2, 30)
    for k, (meters, offset) in enumerate(((0, -4.0), (28, 4.0), (56, -4.0), (84, 4.0))):
        pads.append(dict(id=f'fire_pad_{k + 1}', node=ctx.node_after(base, meters), offset=offset, length=9, width=4.6, radius=4,
                         kind='fire', strength=12, duration=1.4))
    ridge_lo = ctx.zone('ridge')[0]
    pads.append(dict(id='ridge_boost', node=m['ridge_end'] - 3, radius=4, strength=8, duration=1.0))
    ramp = m['cliff_ramp']
    ramps = [dict(id='cliff_normal', variant='normal', node=ramp, offset=-4.0, length=9, width=7.5, height=2.2, impulse=7.6),
             dict(id='cliff_risk', variant='risk', node=ramp, offset=5.0, length=11, width=4.4, height=3.6, impulse=10.2)]
    landing = [dict(id='cliff_risk_landing', ramp='cliff_risk', node=ramp, offset=5.0, width=7.0, start=34.0, finish=54.0,
                    quality='perfect', boost_strength=9, boost_duration=1.0),
               dict(id='cliff_normal_landing', ramp='cliff_normal', node=ramp, offset=-4.0, width=9.0, start=20.0, finish=42.0,
                    quality='clean', boost_strength=0, boost_duration=0)]
    high = high_road(ctx)
    # Fire pads on the High Road deck (explicit frames on the route polyline).
    pts = high['points']
    for k, (i, along) in enumerate(((2, .5), (3, .5))):
        a, b = pts[i], pts[i + 1]
        yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
        pads.append(dict(id=f'high_fire_{k + 1}', node=m['split_entry'], x=round(a['x'] + (b['x'] - a['x']) * along, 3),
                         z=round(a['z'] + (b['z'] - a['z']) * along, 3), y=round(a['y'] + (b['y'] - a['y']) * along, 3), yaw=round(yaw, 4),
                         length=8, width=4.0, radius=4, kind='fire', strength=12, duration=1.4))
    zones = frost_zones(ctx)
    return dict(
        timed_hazards=[], boost_pads=pads, ramps=ramps, landing_zones=landing, shortcuts=[high], grip_zones=zones,
        music_triggers=[dict(id='ridge_marker', node=ridge_lo + 2, event='ridge_climb')],
        extra_respawns={'cliff_landing': ramp + 9, 'high_mid': (m['split_entry'] + m['split_exit']) // 2},
        palette=dict(asphalt=[.10, .105, .12], curb_a=[.62, .78, .92], curb_b=[.95, .46, .12], ground=[.10, .12, .16],
                     deck=[.07, .075, .095], dash=[.60, .66, .76], pier=[.20, .13, .08], fascia=[.09, .06, .04],
                     bridge_deck=[.34, .20, .11], bridge_edge=[1.0, .46, .10], bridge_center=[.62, .78, .92], bridge_post=[.30, .18, .10]))


def high_road(ctx):
    """The High Road: the chord across the gorge. It lies flush with the main road until the Low Road has swung 16 m away, climbs
    onto a timber hump (no deck ever hangs low over the road), crosses above the dipped Low Road and comes back down the same way."""
    m = ctx.marks
    from layout_features import distance
    entry, exit_ = m['split_entry'], m['split_exit']
    a, b = ctx.nodes[entry - 1], ctx.nodes[exit_ - 1]
    chord = distance(a, b)
    ux, uz = (b['x'] - a['x']) / chord, (b['z'] - a['z']) / chord
    apart = [((n['x'] - a['x']) * ux + (n['z'] - a['z']) * uz) / chord for n in ctx.nodes[entry - 1:exit_]
             if abs((n['x'] - a['x']) * uz - (n['z'] - a['z']) * ux) >= SEPARATION]
    u_lo, u_hi = apart[0], apart[-1]
    ramp = RAMP_LEN / chord
    profile = [(0, 0, 0, 24), (u_lo, 0, 0, 26), (u_lo + ramp, 0, DECK_H, 30), (.5, 0, DECK_H, 32), (u_hi - ramp, 0, DECK_H, 30),
               (u_hi, 0, 0, 26), (1, 0, 0, 24)]
    route = ctx.route('high_road', 'HIGH ROAD', 'split_entry', 'split_exit', profile, 5.6, kind='bridge', timeout=9,
                      exit_strength=8, exit_duration=.8, reward='high_road', label='HIGH ROAD', ai_trait='aggression', entry_u=.5)
    route['openings'] = ctx.corridor_walls(route, 1.4)
    return route


def frost_zones(ctx):
    """Slippery frozen bends: patches on the drift sweepers (Frost Lake S-bends, closing sweeper, one switchback)."""
    m = ctx.marks
    return [dict(id='frost_lake_a', kind='frost', **{'from': m['frost_mid'] - 7, 'to': m['frost_mid'] + 7}, offset=0, width=9.0, grip=.5, steer=1.15, charge=1.4),
            dict(id='frost_lake_b', kind='frost', **{'from': m['frost_b'] - 7, 'to': m['frost_b'] + 7}, offset=0, width=9.0, grip=.5, steer=1.15, charge=1.4),
            dict(id='frost_switch', kind='frost', **{'from': m['sb_start'] + 2, 'to': m['sb_start'] + 9}, offset=0, width=8.0, grip=.55, steer=1.15, charge=1.4)]


def dress(P, ctx):
    """Mountain-night dressing from node-relative rules: the start arch, braziers, pines, frost crystals, cliffs and the great hall."""
    from tracks import w1_common      # registers the shared/new asset footprints (layout_props.SIZE) whatever ran before
    m, track, nodes = ctx.marks, P.track, ctx.nodes
    P.at_node('finish_arch', 'frostfire-arch', 1, 0, face='back', spans=True)
    # The great hall closes the view past the line, straight down the Fire Pits.
    P.at_node('great_hall', 'watchfire-hall', 1, 0, along=HALL_ALONG, face='back', spans=True)
    # Fire Pits: braziers in pairs along the ember lanes, pines behind them.
    lo, hi = ctx.zone('fire')
    P.line('fire_brazier', ['fire-brazier'], range(lo + 3, hi - 1, 4), 0, 2.9)
    P.line('fire_pine', ['pine-cluster'], range(lo + 5, hi - 2, 8), 0, 11.0)
    # Watchfire Ridge: braziers on the inside, pines and crystals on the outside of the climbing bends.
    lo, hi = ctx.zone('ridge')
    P.line('ridge_brazier', ['fire-brazier'], range(lo + 2, hi - 1, 5), -1, 2.9)
    for node in range(lo + 3, hi - 2, 5):
        side = P.outside(node)
        P.at_node('ridge_pine', 'pine-cluster', node, side * (P.edge(node) + 9.0), face='road')
    # Summit Split: portals on both ends of the High Road deck, cliffs and pines on the far side of the gorge.
    route = track['shortcuts'][0]
    pts = route['points']
    for point, nxt in ((pts[2], pts[3]), (pts[-3], pts[-4])):
        heading = math.atan2(nxt['x'] - point['x'], nxt['z'] - point['z'])
        P.put('high_portal', 'timber-bridge-span', point['x'], point['z'], heading, y=point['y'], spans=True)
    entry, exit_ = m['split_entry'], m['split_exit']
    a, b = nodes[entry - 1], nodes[exit_ - 1]
    chord = (b['x'] - a['x'], b['z'] - a['z'])
    length = math.hypot(*chord)
    normal = (-chord[1] / length, chord[0] / length)
    mid = nodes[(entry + exit_) // 2 - 1]
    if (mid['x'] - a['x']) * normal[0] + (mid['z'] - a['z']) * normal[1] > 0:     # point the normal away from the Low Road bulge
        normal = (-normal[0], -normal[1])
    face = math.atan2(-normal[0], -normal[1])
    for k, u in enumerate((.18, .5, .82)):
        cx, cz = a['x'] + chord[0] * u, a['z'] + chord[1] * u
        P.put('gorge_cliff', 'cliff-face', cx + normal[0] * 24, cz + normal[1] * 24, face)
        P.put('gorge_pine', 'pine-cluster', cx + normal[0] * 12 + chord[0] / length * 9, cz + normal[1] * 12 + chord[1] / length * 9, k * 1.3)
    lo, hi = ctx.zone('summit')
    P.line('summit_brazier', ['fire-brazier'], range(lo + 2, entry - 1, 5), -1, 2.9)
    for node in range(lo + 4, hi - 4, 9):
        P.at_node('summit_cliff', 'cliff-face', node, P.outside(node) * (P.edge(node) + 21.0), face='road')
    # Timber Switchbacks: pines on the outside of the hairpins, braziers on the straights between, cliffs behind the descent.
    lo, hi = ctx.zone('switchback')
    for node in range(lo + 2, hi - 1, 4):
        P.at_node('sb_pine', 'pine-cluster', node, P.outside(node) * (P.edge(node) + 8.5), face='road')
    P.line('sb_brazier', ['fire-brazier'], range(lo + 1, hi, 6), -1, 2.9)
    for node in range(lo + 6, hi - 3, 14):
        P.at_node('sb_cliff', 'cliff-face', node, P.outside(node) * (P.edge(node) + 20.0), face='road')
    # Frost Lake: ice crystals on the outside of the frozen bends, pines further out.
    lo, hi = ctx.zone('frost')
    for node in range(lo + 2, hi - 1, 3):
        P.at_node('frost_crystal', 'frost-crystal-cluster', node, P.outside(node) * (P.edge(node) + 4.5), face='road')
    for node in range(lo + 5, hi - 2, 8):
        P.at_node('frost_pine', 'pine-cluster', node, -P.outside(node) * (P.edge(node) + 9.0), face='road')
    # Cliff Bridge: a second arch over the take-off, braziers along the plateau, cliffs flanking the landing.
    P.at_node('cliff_arch', 'frostfire-arch', m['cliff_ramp'] - 12, 0, face='back', spans=True)
    lo, hi = ctx.zone('cliff')
    P.line('cliff_brazier', ['fire-brazier'], range(lo + 2, hi, 4), 0, 2.9)
    for node in range(lo + 4, hi, 12):
        for side in (-1, 1):
            P.at_node('cliff_wall', 'cliff-face', node, side * (P.edge(node) + 22.0), face='road')
    # Hall Straight and the grid: braziers lead the way to the hall; lights over the pit apron.
    lo, hi = ctx.zone('hall')
    P.line('hall_brazier', ['fire-brazier'], range(lo + 1, hi, 3), 0, 2.9)
    lo, hi = ctx.zone('pit')
    P.line('grid_brazier', ['fire-brazier'], range(lo + 2, hi, 5), 0, 2.9)
    P.line('grid_light', ['track-light'], range(lo + 1, hi, 6), 0, 2.1)
    # Far field: a ring of crags and pine stands beyond the road, no collision.
    g = track['ground']
    for k in range(12):
        ang = k * math.tau / 12 + .25
        x, z = g['x'] + math.sin(ang) * g['width'] * .46, g['z'] + math.cos(ang) * g['depth'] * .46
        P.put('far_cliff', 'cliff-face', x, z, math.atan2(g['x'] - x, g['z'] - z), scale=[1.7, 1.7, 1.7], spans=True)
    for k in range(10):
        ang = k * math.tau / 10 + .6
        x, z = g['x'] + math.sin(ang) * g['width'] * .40, g['z'] + math.cos(ang) * g['depth'] * .40
        P.put('far_pine', 'pine-cluster', x, z, ang, scale=[1.6, 1.6, 1.6], spans=True)
    return P


def light_pools(P, ctx):
    """Practical light pools: the ember arch, the High Road portal, the frozen bends and the cliff take-off."""
    from layout_features import at
    m, nodes = ctx.marks, ctx.nodes

    def pool(node, along, lateral, y, color, radius, intensity, priority, energy=.3, pulse=.2):
        x, z, _ = at(nodes, node, along, lateral)
        base = P.node_y(node) if P.elev else 0
        return dict(position=[round(x, 2), round(base + y, 2), round(z, 2)], color=color, radius=radius, intensity=intensity,
                    priority=priority, music=dict(energy=energy, pulse=pulse))
    return [pool(1, -4, 0, 7.5, [1, .58, .28], 20, 2.6, 3, .3, .12), pool(m['split_entry'], 8, 0, 6.0, [.46, .72, 1.0], 14, 2.1, 2.2, .3, .2),
            pool(m['frost_mid'], 0, 0, 6.0, [.50, .78, 1.0], 14, 2.0, 2.0, .3, .2), pool(m['sb_start'], 4, 0, 6.0, [1, .5, .18], 12, 2.2, 2.0, .35, .25),
            pool(m['cliff_ramp'], 14, 0, 4.0, [1, .5, .16], 12, 2.4, 2.2, .4, .3)]


def life(P, ctx):
    """Animated visuals: embers and woodsmoke over the braziers."""
    from layout_life import entry
    out = []
    fires = [i for i in P.items if i['id'].startswith(('fire_brazier', 'ridge_brazier', 'summit_brazier', 'sb_brazier', 'cliff_brazier', 'hall_brazier', 'grid_brazier'))]
    for k, item in enumerate(fires[:20:2]):
        p = item['position']
        out.append(entry(f'embers_{k}', 'ambient-sparks', p['x'], round(p['y'] + 3.4, 3), p['z'], item['yaw'], unlit=True,
                         environment_animation=dict(type='scroll', axis='y', speed=1.0, distance=2.2, minimum_energy=.5)))
    for k, item in enumerate(fires[1:14:3]):
        p = item['position']
        out.append(entry(f'smoke_{k}', 'smoke-plume', p['x'], round(p['y'] + 6.5, 3), p['z'], item['yaw'], scale=1.3,
                         environment_animation=dict(type='scroll', axis='y', speed=.08, distance=5, phase=round(.3 + k * .27, 2), min=.6)))
    return out
