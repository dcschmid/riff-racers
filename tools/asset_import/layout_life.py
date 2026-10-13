"""Life-entry helper, the skyline ring and far-field rigs shared by the generated tracks."""
import math
from layout_features import at
from layout_props import face_yaw
from track_geometry import main_distance


def entry(ident, asset, x, y, z, yaw, **extra):
    return dict(id=ident, asset=asset, position=[round(x, 3), y, round(z, 3)], yaw=round(yaw, 4), **extra)


def bounce(phase, gain=2):
    return dict(type='oscillate', axis='y', speed=.8, bpm_sync=True, amplitude=.025, music_gain=gain, phase=phase)


def crowd_entries(P):
    """Life entries for the crowd terraces reserved with Placer.spot: they bob on the beat, and speed and phase differ per terrace so neighbours never move in step."""
    return [entry(ident, asset, x, y, z, yaw, environment_animation=dict(type='oscillate', axis='y', speed=round(.82 + (k % 5) * .04, 3), bpm_sync=True, amplitude=.075,
                                                                           music_gain=1.5, phase=round((k * .371) % 1, 3)))
            for k, (ident, asset, x, y, z, yaw) in enumerate(P.spots)]


def flag_entries(P, amplitude=.30, speed=.55):
    """Life entries for the flags and windsocks reserved with Placer.flag_at_node: a yaw sweep about the pole, speed and phase differ per prop so a row of flags never moves in step."""
    return [entry(f'flag_{k}', asset, x, y, z, yaw, environment_animation=dict(type='sweep', axis='y', amplitude=round(amplitude + (k % 3) * .06, 3),
                                                                             speed=round(speed + (k % 4) * .09, 3), phase=round((k * .233) % 1, 3)))
            for k, (asset, x, y, z, yaw) in enumerate(P.flags)]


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
