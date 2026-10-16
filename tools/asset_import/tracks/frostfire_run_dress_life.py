"""BACKGROUND LIFE of the Frostfire Run: the things that move far from the racing line and make the world a place rather than a picture. Everything here is a life entry (see layout_life /
game/core/environment/life.lua), cheap and slow, on the far field, never in front of the kart:

  * the DRAGON'S MAW: two cat eyes laid over the glowing plates of the skull breathe slowly (an orange-gold pulse of the eye, 6 s a cycle), and the nostrils keep smoking (see sets.maw)
  * AVALANCHES: a rolling cloud of snow slides down a far snow peak every half minute, one in view of the Frozen Fang and one in view of the Valhalla Descent (visual only, no physics)
  * the VOLCANOES: the biggest fire peaks send up a slow plume of smoke and ash from their crater (the shared `smoke-plume` model, the fx rule adds the particles)
All of it sits 100 m or more from the road, so no animation ever covers the racing line.
"""
import math
from layout_life import entry
import ghost_colliders
from tracks.frostfire_run_dress_start import local_to_world

PEAKS = ('ff-peak-a', 'ff-peak-b', 'ff-peak-c')
VOLCANOES = ('ff-volcano-a', 'ff-volcano-b')


def road_distance(P, x, z):
    """(distance to the nearest node, its index 1-based, its zone id)."""
    best = min(range(len(P.nodes)), key=lambda i: (P.nodes[i]['x'] - x) ** 2 + (P.nodes[i]['z'] - z) ** 2)
    n = P.nodes[best]
    return math.hypot(n['x'] - x, n['z'] - z), best + 1, n['section']


def model_top(asset):
    """(height of the model, x, z of its summit) from the GLB: the centre of the vertices in the top 4 % of its height."""
    v = ghost_colliders.vertices(asset)
    top = v[:, 1].max()
    cap = v[v[:, 1] >= top * .96]
    return float(top), float(cap[:, 0].mean()), float(cap[:, 2].mean())


def world(item, lx, ly, lz):
    """World position of a point of a landmark (uniform scale and yaw about y)."""
    s = (item.get('scale') or [1.0])[0] if isinstance(item.get('scale'), list) else (item.get('scale') or 1.0)
    p, yaw = item['position'], item['yaw']
    lx, ly, lz = lx * s, ly * s, lz * s
    return p['x'] + lx * math.cos(yaw) + lz * math.sin(yaw), p['y'] + ly, p['z'] - lx * math.sin(yaw) + lz * math.cos(yaw)


def maw_eyes(P, ctx):
    maw = next((i for i in P.items if i['id'].startswith('dragon_maw')), None)
    if maw is None:
        return
    for k, sg in enumerate((-1, 1)):
        x, y, z = local_to_world(maw, sg * 26.8, 37.3, 36.5)
        P.deco.append(('ff-dragon-eye', x, y, z, maw['yaw'], dict(type='pulse', speed=.17, min=.5, max=1.0, scale_amplitude=.03, phase=round(.3 + k * .31, 2))))


def maw_breath(P, ctx):
    """The dragon breathes: a tongue of fire stands over each nostril for a few seconds of every 11, a slow sine of the flame's size (it is gone below a quarter of the cycle). The nostrils smoke all the time (sets.maw)."""
    maw = next((i for i in P.items if i['id'].startswith('dragon_maw')), None)
    if maw is None:
        return
    for k, sg in enumerate((-1, 1)):
        x, y, z = local_to_world(maw, sg * 5.5, 27.5, 37.5)
        P.deco.append(('flame-big', x, y, z, maw['yaw'], dict(type='pulse', speed=.09, min=0.0, max=1.0, scale_amplitude=.15, phase=round(.1 + k * .22, 2)), dict(scale=1.5, unlit=True)))


def avalanches(P, ctx):
    """One cloud on the flank of a far snow peak in view of the Fang and one in view of the descent: the largest peak 110-230 m from the road in that section."""
    peaks = [i for i in P.items if i['asset'].rsplit('/', 1)[-1][:-4] in PEAKS and i.get('scale')]
    for k, section in enumerate(('fang', 'valhalla')):
        best = None
        for item in peaks:
            d, node, sect = road_distance(P, item['position']['x'], item['position']['z'])
            size = item['scale'][0] if isinstance(item['scale'], list) else item['scale']
            if sect == section and 110.0 <= d <= 230.0 and (best is None or size > best[0]):
                best = (size, item, node)
        if best is None:
            continue
        _, item, node = best
        height, tx, tz = model_top(item['asset'])
        s = item['scale'][0] if isinstance(item['scale'], list) else item['scale']
        n = P.nodes[node - 1]
        towards = math.atan2(n['x'] - item['position']['x'], n['z'] - item['position']['z'])        # from the peak toward the road
        reach = 28.0 * s                                                                           # the flank: a quarter of the peak's radius out from its summit
        x = item['position']['x'] + math.sin(towards) * reach + (world(item, tx, 0, tz)[0] - item['position']['x']) * .3
        z = item['position']['z'] + math.cos(towards) * reach + (world(item, tx, 0, tz)[2] - item['position']['z']) * .3
        y = height * s * .64
        P.deco.append(('ff-avalanche', x, y, z, towards, dict(type='scroll', axis='y', speed=round(.034 + k * .006, 3), distance=-height * s * .42, min=0.0, phase=round(.15 + k * .5, 2))))


def volcano_plumes(P, ctx):
    """A slow plume of smoke and ash over the crater of the three largest volcanoes that stand 120 m or more from the road."""
    vols = [i for i in P.items if i['asset'].rsplit('/', 1)[-1][:-4] in VOLCANOES and i.get('scale')]
    chosen = []
    for item in sorted(vols, key=lambda i: -(i['scale'][0] if isinstance(i['scale'], list) else i['scale'])):
        d, node, _ = road_distance(P, item['position']['x'], item['position']['z'])
        if d >= 120.0 and all(math.hypot(item['position']['x'] - o['position']['x'], item['position']['z'] - o['position']['z']) > 150.0 for o in chosen):
            chosen.append(item)
        if len(chosen) == 3:
            break
    for item in chosen:
        height, tx, tz = model_top(item['asset'])
        s = item['scale'][0] if isinstance(item['scale'], list) else item['scale']
        x, y, z = world(item, tx, height, tz)
        P.smoke.append((x, y - 2.0 * s, z, round(7.0 * s, 2)))


def life_background(P, ctx):
    maw_eyes(P, ctx)
    maw_breath(P, ctx)
    avalanches(P, ctx)
    volcano_plumes(P, ctx)
