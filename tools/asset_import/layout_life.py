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
    """Life entries for the crowd terraces reserved with Placer.spot. A terrace has no motion of its own: every person on it moves in game/render/crowd.vp (docs/crowd-lod.md)."""
    return [entry(ident, asset, x, y, z, yaw) for ident, asset, x, y, z, yaw in P.spots]


def stand_people(P, layers, pairs=()):
    """The people of the baked stands: one life entry per stand at the stand's origin, heading and scale, so they move while the stand is part of the circuit. `layers` names the people that fit a
    stand's steps, {stand asset: (people assets)}; a stand takes the people whose nearest twin is farthest away. `pairs` (a model budget: two stands of a straight row, one model) lists
    (people assets, metres from stand to stand along the row, metres the second stand is nearer to the road): two free stands that fit share one entry in the middle between them."""
    stands = [i for i in P.items if (i.get('asset') or '').rsplit('/', 1)[-1][:-4] in layers]
    shown, taken, out = [], set(), []

    def choose(names, x, z):
        def twin(name):
            return min((math.hypot(a - x, b - z) for n, a, b in shown if n == name), default=1e9)
        best = max(names, key=lambda n: (round(min(twin(n), 400.0), 1), -sum(1 for s in shown if s[0] == n), -names.index(n)))
        shown.append((best, x, z))
        return best
    for k, a in enumerate(stands):
        if k in taken:
            continue
        p, partner = a['position'], None
        for j, b in enumerate(stands):
            q = b['position']
            dx, dz = q['x'] - p['x'], q['z'] - p['z']
            if j <= k or j in taken or abs(a['yaw'] - b['yaw']) > .01 or a.get('scale') != b.get('scale') or abs(p.get('y', 0) - q.get('y', 0)) > .02:
                continue
            along, ahead = dx * math.cos(a['yaw']) - dz * math.sin(a['yaw']), dx * math.sin(a['yaw']) + dz * math.cos(a['yaw'])
            fit = next((names for names, pitch, nearer in pairs if abs(abs(along) - pitch) < .3 and abs(ahead * (1 if along > 0 else -1) - nearer) < .2), None)
            if fit:
                partner = (j, fit, (p['x'] + q['x']) / 2, (p['z'] + q['z']) / 2)
                break
        extra = dict(scale=round(a['scale'][0], 4)) if a.get('scale') else {}
        if partner:
            j, names, x, z = partner
            taken.add(j)
            out.append(entry(a['id'] + '_people', choose(names, x, z), x, p.get('y', 0), z, a['yaw'], **extra))
        else:
            out.append(entry(a['id'] + '_people', choose(layers[a['asset'].rsplit('/', 1)[-1][:-4]], p['x'], p['z']), p['x'], p.get('y', 0), p['z'], a['yaw'], **extra))
    return out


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
