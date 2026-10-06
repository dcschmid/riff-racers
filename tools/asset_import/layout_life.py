"""Animated ambient objects (life.json), light pools and the skyline ring for the expanded lap."""
import math
from layout_features import at
from layout_props import face_yaw
from track_geometry import main_distance


def entry(ident, asset, x, y, z, yaw, **extra):
    return dict(id=ident, asset=asset, position=[round(x, 3), y, round(z, 3)], yaw=round(yaw, 4), **extra)


def front(item, d):
    yaw = item['yaw']
    p = item['position']
    return p['x'] + math.sin(yaw) * d, p['z'] + math.cos(yaw) * d


def bounce(phase, gain=2):
    return dict(type='oscillate', axis='y', speed=.8, bpm_sync=True, amplitude=.025, music_gain=gain, phase=phase)


def life_entries(P, track, nodes):
    life = [entry('night_sky', 'night-sky', 0, 0, 0, 0)]
    # Furnace banks: three fully animated, the rest keep only their fan.
    banks = P.banks[:]
    for k, bank in enumerate(banks[:5]):
        x, z = front(bank, 1.9)
        yaw = bank['yaw']
        life.append(entry(f'furnace_bank_{k}_rotor', 'fan-rotor', x, 2.5, z, yaw,
                          environment_animation=dict(type='rotate', axis='z', speed=.7, music_gain=.25)))
        if k < 3:
            p = bank['position']
            life.append(entry(f'furnace_bank_{k}_smoke', 'smoke-plume', p['x'], 7.6, p['z'], yaw, scale=1.4,
                              environment_animation=dict(type='scroll', axis='y', speed=.09, distance=4, phase=round(.54 + k * .4, 2), min=.65)))
            sx, sz = front(bank, 1.76)
            life.append(entry(f'furnace_bank_{k}_spark', 'ambient-sparks', sx, 3.5, sz, yaw, unlit=True,
                              environment_animation=dict(type='scroll', axis='y', speed=1.2, distance=1.5, minimum_energy=.65)))
    # Timed pistons: heads slide out along their local +Z on the shared race-clock timeline.
    for p in P.pistons:
        life.append(entry(p['id'] + '_head', 'piston-head', p['x'], 0, p['z'], p['yaw'],
                          environment_animation=dict(type='timed', hazard=p['id'], axis='z')))
    for lane in track['pulse_lanes']:
        x, z, heading = at(nodes, lane['node'], 0, lane['offset'])
        life.append(entry(lane['id'] + '_lamp', 'lane-lamp', x, .07, z, heading,
                          environment_animation=dict(type='timed', lane=lane['id'])))
    mid, edge = P.stage_node, P.edge(P.stage_node)
    for k, off in enumerate((-2, -1, 1, 2)):
        x, z, heading = at(nodes, mid + off * 3, 0, -(edge + 8.2))
        life.append(entry(f'stage_crowd_{k}', 'crowd-row-b' if k % 2 else 'crowd-row-a', x, 0, z, face_yaw(heading, -1, 'road'),
                          scale=1, environment_animation=bounce(round(k * .22, 2))))
    for k, off in enumerate((-20, -10, 10, 20)):
        x, z, heading = at(nodes, mid + round(off / 5), 0, edge + 4)
        life.append(entry(f'stage_sweep_{k}', 'light-sweep', x, 10.8, z, face_yaw(heading, 1, 'road'),
                          environment_animation=dict(type='sweep', axis='z', speed=.1, amplitude=.5, music_gain=.3, phase=round(k * .25, 2))))
    cx, cz = P.mosh
    for k in range(4):
        ang = k * math.tau / 4 + .5
        life.append(entry(f'mosh_sweep_{k}', 'light-sweep', cx + math.sin(ang) * 12.5, 8.0, cz + math.cos(ang) * 12.5, ang + math.pi,
                          environment_animation=dict(type='sweep', axis='z', speed=.12, amplitude=.7, music_gain=.35, phase=round(k * .25, 2))))
    for k in range(2):
        ang = k * math.pi + 1.1
        life.append(entry(f'mosh_crowd_{k}', 'crowd-row-a' if k else 'crowd-row-b', cx + math.sin(ang) * 6, 0, cz + math.cos(ang) * 6, ang + math.pi,
                          scale=.9, environment_animation=bounce(round(k * .3, 2))))
    crew = [(n, 1) for n in (P.nodes_by('furnace', .4), P.nodes_by('backstage', .5), P.nodes_by('final_riff', .5),
                              P.nodes_by('maintenance', .3), P.nodes_by('jump', .8), P.nodes_by('solo', .2))]
    for k, (node, s) in enumerate(crew):
        x, z, heading = at(nodes, node, 0, s * (P.edge(node) + 1.0))
        life.append(entry(f'crew_{k}', 'ambient-worker', x, 0, z, face_yaw(heading, s, 'road'), tint=[1, 1, 1],
                          environment_animation=dict(type='oscillate', axis='y', speed=.22, amplitude=.035, phase=round(k * .13, 2))))
    return life


def light_pools(P, track, nodes):
    """Practical-light pools that are not tied to one placed asset (see worlds/metal/lighting.lua rules)."""
    mid, edge = P.stage_node, P.edge(P.stage_node)
    sx, sz = front(P.stage, 12.0)
    pools = [dict(position=[round(sx, 2), 5.5, round(sz, 2)], color=[1, .85, .66], radius=18, intensity=2.8, priority=3, music=dict(energy=.35, pulse=.15))]
    for k, off in enumerate((-3, 3)):
        x, z, _ = at(nodes, mid + off * 2, 0, edge + 3)
        pools.append(dict(position=[round(x, 2), 3.2, round(z, 2)], color=[.55, .32, 1.0], radius=11, intensity=2.6, priority=2, music=dict(energy=.5, pulse=.25)))
    cx, cz = P.mosh
    pools.append(dict(position=[round(cx, 2), 4.0, round(cz, 2)], color=[1, .30, .85], radius=16, intensity=2.5, priority=2.4, music=dict(energy=.55, pulse=.3)))
    pools.append(dict(position=[33, 1.6, 64], color=[.25, .72, 1.0], radius=7, intensity=1.6, priority=2.2, music=dict(energy=.2, pulse=.3)))
    return pools


def skyline(P, track, nodes, count=16):
    """Service-hall silhouettes ring the lap ~60-110 m out, each facing its nearest road node."""
    halls, step = [], max(1, len(nodes) // (count * 2))
    for i in range(1, len(nodes) + 1, step):
        x, z, heading = at(nodes, i, 0, 0)
        for side in (-1, 1):
            hx, hz, _ = at(nodes, i, 0, side * 85)
            if main_distance(track, hx, hz) < 52:
                continue
            if any(math.hypot(hx - o['x'], hz - o['z']) < 46 for o in halls):
                continue
            if any(math.hypot(hx - ox, hz - oz) < orad + 20 for ox, oz, orad in P.occupied):
                continue
            nearest = min(nodes, key=lambda n: math.hypot(n['x'] - hx, n['z'] - hz))
            yaw = math.atan2(nearest['x'] - hx, nearest['z'] - hz)
            n = len(halls)
            halls.append(dict(x=round(hx, 1), z=round(hz, 1), width=[18, 20, 22, 20][n % 4], height=[10, 13, 11, 12][n % 4],
                              depth=[12, 13, 14, 12][n % 4], yaw=round(yaw, 3)))
            break
        if len(halls) >= count:
            break
    return halls


def distant_rigs(P, track, nodes, halls):
    """Non-colliding far-field rigs; one per compass quadrant, plus extras on the long edges."""
    rigs = []
    cx, cz = track['ground']['x'], track['ground']['z']
    for k in range(8):
        ang = k * math.tau / 8 + .3
        x = cx + math.sin(ang) * track['ground']['width'] * .46
        z = cz + math.cos(ang) * track['ground']['depth'] * .46
        rigs.append(dict(id=f'distant_life_rig_{k}', asset='assets/processed/metal/distant-rig.glb',
                         position=dict(x=round(x, 1), y=0, z=round(z, 1)), yaw=round(ang + math.pi, 3)))
    return rigs
