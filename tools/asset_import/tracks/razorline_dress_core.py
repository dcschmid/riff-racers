"""CORE PIT dressing: a roofed industrial complex that must feel like a dangerous machine hall, not another corridor of walls.

Machine walls alternate (plain / furnace / fans / pipes) so no two neighbours repeat, the roof carries ducts, pipe runs, caged lamps and
travelling hoists, and the press rows stay readable because nothing stands inside their node windows.
"""
import math
from layout_life import entry
from layout_props import SIZE
from layout_features import at
from tracks.iron_chorus_dress import along
from tracks.razorline_cut import keep_out as _cut_keep_out
from tracks.razorline_cutline import keep_out as _cutline_keep_out


def keep_out(track, x, z):
    return _cut_keep_out(track, x, z) or _cutline_keep_out(track, x, z)


SIZE.update({'riot-core-wall-furnace': (16.0, 3.0), 'riot-core-wall-fans': (16.0, 3.0), 'riot-core-wall-pipes': (16.0, 3.0),
             'riot-core-hoist': (18.0, 2.5), 'riot-core-rig': (17.6, 18.0), 'riot-fan-rotor': (3.5, .4), 'riot-core-ingot': (2.0, 1.2),
             'razor-core-chains': (16.8, 2.1)})
WALLS = ('riot-core-wall', 'riot-core-wall-furnace', 'riot-core-wall-pipes', 'riot-core-wall', 'riot-core-wall-fans', 'riot-core-wall-pipes')
FANS = (-5.2, 0.0, 5.2)           # fan hub positions on riot-core-wall-fans (model x); hub height 5.0 m, blade plane 2.12 m in front of the wall
CHAIN_LIFT = .5                   # the ballast blocks of razor-core-chains hang from 1.76 m: lifted half a metre they clear the kart's roof by a metre and read as overhead, not as an obstacle at head height
TROLLEY = 2.8                     # trolley position on riot-core-hoist (model x); the load pivots 5.7 m above the road


def local(item, bx, by, bz):
    """World position of a model-space point (Blender-style x right, y back, z up) of a placed landmark."""
    yaw, p = item['yaw'], item['position']
    return p['x'] + math.cos(yaw) * bx - math.sin(yaw) * by, p['y'] + bz, p['z'] - math.sin(yaw) * bx - math.cos(yaw) * by


def machines(P, item, kind):
    """Animated machine parts that sit on a static landmark: fan rotors spin, the hoist load swings like a pendulum."""
    if not item:
        return
    n = len(P.machines)
    if kind == 'fans':
        for k, fx in enumerate(FANS):
            x, y, z = local(item, fx, -2.12, 5.0)
            P.machines.append(entry(f'fan_{n + k}', 'riot-fan-rotor', x, round(y, 3), z, item['yaw'],
                                    environment_animation=dict(type='rotate', axis='z', speed=round(1.5 + .35 * ((n + k) % 3), 2), music_gain=.3,
                                                               phase=round(.17 * (n + k), 2))))
    else:
        x, y, z = local(item, TROLLEY, 0.0, 5.7)
        P.machines.append(entry(f'ingot_{n}', 'riot-core-ingot', x, round(y, 3), z, item['yaw'],
                                environment_animation=dict(type='sweep', axis='z', speed=round(.32 + .05 * (n % 3), 2), amplitude=.1,
                                                           phase=round(.23 * n, 2))))


def wall_at(P, base, wall, node, lateral, **kw):
    """A machine wall facing the road; a fan wall gets its spinning rotors."""
    item = P.at_node(base, wall, node, lateral, face='road', **kw)
    if item and wall.endswith('fans'):
        machines(P, item, 'fans')
    return item


def machine_walls(P, ctx, lo, hi, press_nodes):
    for si, side in enumerate((-1, 1)):
        node, k = lo + 4, si * 3
        while node <= hi:
            nxt = ctx.node_after(node, 16.6)
            if nxt <= node:
                break
            x, z, _ = at(P.nodes, node, 0, side * (P.edge(node) + 5.0))
            if not any(abs(node - pn) <= 2 for pn in press_nodes) and not keep_out(P.track, x, z):      # the mouth of the Catwalk Cut stays open
                wall_at(P, 'core_wall', WALLS[k % len(WALLS)], node, side * (P.edge(node) + 5.0))
            node, k = nxt, k + 1


def roof_rigging(P, ctx, lo, hi, press_nodes):
    """Roof modules, rig segments and hoists share one node grid so they stay aligned with the tunnel."""
    node, k = lo + 5, 0
    while node <= hi - 4:
        if not any(abs(node - pn) <= 3 for pn in press_nodes):
            P.at_node('core_roof', 'riot-core-roof', node, 0, face='forward', spans=True)
            P.at_node('core_rig', 'riot-core-rig', node, 0, face='forward', spans=True)
            if k % 2 == 1:
                machines(P, P.at_node('core_hoist', 'riot-core-hoist', node, 0, along=5.0, face='forward', spans=True), 'hoist')
            P.at_node('core_chains', 'razor-core-chains', node, 0, along=-4.0, face='back', spans=True, y=CHAIN_LIFT)      # ballast blocks on chains: the hazard faces turn to the driver
        nxt = ctx.node_after(node, 18.4)
        if nxt <= node:
            break
        node, k = nxt, k + 1
