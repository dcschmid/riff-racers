"""THE WORLD AROUND THE ROAD: cliff walls hugging the road (ice rock in the cold sections, columnar basalt in the fire, glowing ice at the Collapse), rock pillars under the raised roads, ground
plates (snow, ice, basalt) so the ground has form, pine woods in the valley, spires and the far mountains and volcanoes. `heat` (0 frost ... 1 fire, see frostfire_run_dress.py) decides which
family a station gets; in the mixed sections (the Maw's throat and the Collapse) the families alternate."""
import math
import random
import collision_audit
from track_geometry import main_distance
from layout_features import at
from tracks.frostfire_run_dress import stations, heat
from tracks.frostfire_run_dress_cuts import route_distance

FROST_WALL = ('ff-rock-wall-a', 'ff-rock-wall-b', 'ff-rock-wall-c')
FROST_H = (34.0, 37.0, 40.0)
FIRE_WALL = ('ff-basalt-wall-a', 'ff-basalt-wall-b', 'ff-basalt-wall-c')
FIRE_H = (38.4, 38.8, 45.1)
ICE_WALL = ('ff-iceglow-wall-a', 'ff-iceglow-wall-b')
ICE_H = (36.0, 40.0)


def family(h, k, mixed_ice=False):
    if h < .32:
        return 'frost'
    if h > .68:
        return 'fire'
    return ('ice' if mixed_ice else 'frost') if k % 2 == 0 else 'fire'


def nearest_node(P, x, z):
    best, idx = math.inf, 1
    for i, n in enumerate(P.nodes):
        d = (n['x'] - x) ** 2 + (n['z'] - z) ** 2
        if d < best:
            best, idx = d, i + 1
    return idx


def band(P, lo, hi, step=70.0, jitter=22.0, seed=1):
    """Ground points whose distance to the road edge lies in [lo, hi] m, on a jittered grid over the ground."""
    g = P.track['ground']
    rnd = random.Random(seed)
    out = []
    z = g['z'] - g['depth'] / 2
    row = 0
    while z < g['z'] + g['depth'] / 2:
        x = g['x'] - g['width'] / 2 + (step / 2 if row % 2 else 0.0)
        while x < g['x'] + g['width'] / 2:
            px, pz = x + rnd.uniform(-jitter, jitter), z + rnd.uniform(-jitter, jitter)
            d = main_distance(P.track, px, pz)
            if lo <= d <= hi:
                out.append((px, pz, d))
            x += step
        z += step
        row += 1
    return out


def walls(P, ctx):
    """Cliffs along the road, scaled so their rim stands about `rise` above the road."""
    plan = (('fang', 30.0, (-1, 1), 12.0, 18.0), ('split', 34.0, (-1,), 13.0, 18.0), ('maw', 30.0, (-1, 1), 12.0, 17.0), ('rift', 30.0, (-1, 1), 12.0, 20.0),
            ('collapse', 28.0, (-1, 1), 12.0, 16.0), ('valhalla', 40.0, (-1,), 14.0, 18.0), ('start', 56.0, (1,), 60.0, 16.0))
    for zone, pitch, sides, gap, rise in plan:
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, pitch, first=pitch / 2)):
            h = heat(ctx, node)
            y = P.node_y(node, along)
            for sg in sides:
                fam = family(h, k + (1 if sg > 0 else 0), mixed_ice=zone == 'collapse')
                names, heights = {'frost': (FROST_WALL, FROST_H), 'fire': (FIRE_WALL, FIRE_H), 'ice': (ICE_WALL, ICE_H)}[fam]
                i = (k + (1 if sg > 0 else 0)) % len(names)
                P.at_node('wall_' + fam, names[i], node, sg * (P.edge(node) + gap + (k % 3) * 3.0), along=along, face='road', ground=True,
                          scale=[1.0, (y + rise) / heights[i], 1.0])


def pillars(P, ctx):
    """Rock pillars rising out of the valley beside every raised road, from the ground to just under the deck."""
    for zone in ('fang', 'split', 'maw', 'rift', 'collapse', 'valhalla'):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, 34.0, first=17.0)):
            y = P.node_y(node, along)
            if y < 4.0:
                continue
            h = heat(ctx, node)
            fam = family(h, k)
            for sg in ((1, -1) if k % 2 == 0 else (-1,)):
                name = ('ff-basalt-pillar-a', 'ff-basalt-pillar-b')[k % 2] if fam == 'fire' else ('ff-rock-pillar-a', 'ff-rock-pillar-b', 'ff-rock-pillar-c')[k % 3]
                P.at_node('pillar', name, node, sg * (P.edge(node) + 15.0 + (k % 3) * 5.0), along=along, face='forward', extra_yaw=k * .9, ground=True,
                          scale=[1.0, max(.15, (y - 2.5) / 24.0), 1.0])


def off_the_road(P, item, heading, out):
    """Turn a ground plate, and if that is not enough push it outwards, until no part of it lies over the road or the shoulder in front of the barrier (a plate is 80 m wide: with a random yaw its corner reaches
    56 m from a centre that stands 46 m from the road). `heading`: the road's, `out`: the unit vector away from the road. False when no place is free."""
    x, z = item['position']['x'], item['position']['z']
    for push in (0.0, 6.0, 12.0, 18.0):
        for yaw in ([item['yaw']] if push == 0.0 else []) + [heading + math.radians(a) for a in (0, 15, -15, 30, -30, 45)]:
            item['yaw'] = round(yaw % (2 * math.pi), 4)
            item['position'].update(x=round(x + out[0] * push, 3), z=round(z + out[1] * push, 3))
            if not collision_audit.road_intruders(P.track, [item], points=P.road_grid):
                return True
    return False


def ground(P, ctx):
    """Ground plates on both sides of the lap in two tiers; the family follows the climate of the nearest road. No plate reaches over the barrier onto the road (`off_the_road`)."""
    P.road_grid = collision_audit.road_points(P.track, P.track['shoulder'])
    rnd = random.Random(31)
    for tier, (gap, pitch) in enumerate(((46.0, 62.0), (116.0, 96.0))):
        for zone in ('start', 'fang', 'split', 'maw', 'rift', 'collapse', 'valhalla', 'pit'):
            lo, hi = ctx.zone(zone)
            for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, pitch, first=pitch / 2)):
                h = heat(ctx, node)
                for sg in (1, -1):
                    fam = family(h, k + (1 if sg > 0 else 0))
                    if fam == 'frost':
                        name = ('ff-ground-snow-a', 'ff-ground-snow-b', 'ff-ground-snow-c', 'ff-ground-ice-a')[(k + tier + (1 if sg > 0 else 0)) % 4]
                    else:
                        name = ('ff-ground-basalt-a', 'ff-ground-basalt-b')[(k + tier) % 2]
                    x, z, yaw = at(P.nodes, node, along + rnd.uniform(-6, 6), sg * (P.edge(node) + gap + rnd.uniform(-5, 9)))
                    item = P.put('ground_plate', name, x, z, rnd.uniform(0, 6.28), .05 + .06 * ((k + tier + sg) % 3), spans=True, claim=False)
                    if item is not None and not off_the_road(P, item, yaw, (sg * math.cos(yaw), -sg * math.sin(yaw))):
                        P.items.remove(item)
                        P.skips['ground_plate'] = P.skips.get('ground_plate', 0) + 1


def pines(P, ctx):
    """Pine stands in the cold valley beside the low roads: groups of three on the outside, thinning out toward the fire."""
    rnd = random.Random(53)
    for zone, pitch in (('start', 26.0), ('fang', 24.0), ('split', 30.0), ('valhalla', 28.0), ('pit', 26.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, pitch, first=pitch / 3)):
            if heat(ctx, node) > .45 or P.node_y(node, along) > 16.0:
                continue
            for sg in (1, -1):
                if zone in ('start', 'pit') and sg < 0:
                    continue                                       # the pit complex stands there
                for j in range(3):
                    x, z, yaw = at(P.nodes, node, along + rnd.uniform(-9, 9), sg * (P.edge(node) + 13.0 + rnd.uniform(0, 16.0)))
                    P.put('pine', ('ff-pine-a', 'ff-pine-b')[(k + j) % 2], x, z, rnd.uniform(0, 6.28), 0.0, [rnd.uniform(1.0, 1.5)] * 3, spans=False)


def banks(P, ctx):
    """Snow banks piled behind the barriers wherever the climate is cold: they sit on the shoulder deck, so the raised roads end in snow instead of a bare edge."""
    for zone, pitch in (('start', 19.0), ('fang', 17.0), ('split', 19.0), ('valhalla', 21.0), ('pit', 19.0)):
        lo, hi = ctx.zone(zone)
        for k, (node, along) in enumerate(stations(ctx, lo, hi - 1, pitch, first=pitch / 2)):
            if heat(ctx, node) > .4:
                continue
            for sg in (1, -1):
                if zone in ('start', 'pit') and sg < 0:
                    continue
                x, z, _ = at(P.nodes, node, along, sg * (P.edge(node) + 1.6))
                if abs(P.nodes[int(node) - 1].get('width', 0) - P.nodes[min(int(node), len(P.nodes) - 1)].get('width', 0)) > .5:
                    continue                                           # where the road tapers the barrier is a chord of two different offsets: the bank would stand partly inside it
                if route_distance(P, x, z) < 36.0 or any(o['from'] - 4 <= nearest_node(P, x, z) <= o['to'] + 4 and o['side'] == sg for r in P.track.get('shortcuts', []) for o in r.get('openings', [])):
                    continue                                           # a bank is solid-looking snow: none where a shortcut opens the barrier, nor in the 4 nodes around the opening
                P.at_node('snow_bank', ('ff-snow-bank-a', 'ff-snow-bank-b')[(k + (1 if sg > 0 else 0)) % 2], node, sg * (P.edge(node) + 1.6), along=along, face='forward', extra_yaw=math.pi / 2, spans=True)


def spires(P, ctx):
    """Needles rising out of the gorges 30-150 m from the road: ice in the cold half, obsidian in the fire."""
    rnd = random.Random(5)
    k = 0
    for px, pz, d in band(P, 30.0, 150.0, 46.0, 16.0, 11):
        h = heat(ctx, nearest_node(P, px, pz))
        name = ('ff-vspire-a', 'ff-vspire-b')[k % 2] if h > .55 else ('ff-spire-a', 'ff-spire-b')[k % 2]
        sy = rnd.uniform(.8, 1.5)
        sx = rnd.uniform(1.0, 1.6)
        if P.put('spire', name, px, pz, rnd.uniform(0, 6.28), 0.0, [sx, sy, sx], spans=False):
            k += 1
        if k >= 64:
            break


PEAK_R = {'ff-peak-a': 66.0, 'ff-peak-b': 81.0, 'ff-peak-c': 90.0, 'ff-volcano-a': 104.0, 'ff-volcano-b': 80.0}


def peaks(P, ctx):
    """The far mountains 60-300 m from the road, around the lap and inside its loop: snow peaks in the cold half, volcanoes in the fire; a few far towers and a fortress on the horizon.
    They keep their own spacing (the small props' claims would otherwise leave no room for a mountain) and stay clear of the big landmarks."""
    rnd = random.Random(7)
    big_claims = [(x, z, r) for x, z, r in P.occupied if r >= 20.0]
    placed = []
    k = j = 0
    pts = band(P, 60.0, 300.0, 62.0, 22.0, 3)
    rnd.shuffle(pts)
    for px, pz, d in pts:
        h = heat(ctx, nearest_node(P, px, pz))
        if h > .55 and rnd.random() < .6:
            name = ('ff-volcano-a', 'ff-volcano-b')[j % 2]
        else:
            name = ('ff-peak-a', 'ff-peak-b', 'ff-peak-c')[k % 3]
        s = min(1.5, (d - 8.0) / PEAK_R[name])
        if s < .45:
            continue
        s *= .85 + .15 * rnd.random()
        r = PEAK_R[name] * s
        if any(math.hypot(px - ox, pz - oz) < (r + orad) * .78 for ox, oz, orad in placed) or any(math.hypot(px - ox, pz - oz) < r + orad for ox, oz, orad in big_claims):
            continue
        if P.put('peak', name, px, pz, rnd.uniform(0, 6.28), 0.0, [s, s, s], spans=True, claim=False):
            placed.append((px, pz, r))
            if name.startswith('ff-volcano'):
                j += 1
            else:
                k += 1
        if k + j >= 52:
            break
    n = 0
    far = band(P, 140.0, 330.0, 90.0, 30.0, 17)
    rnd.shuffle(far)
    for px, pz, d in far:
        name = ('ff-far-tower-a', 'ff-far-tower-b', 'ff-far-fortress-a')[n % 3]
        s = rnd.uniform(1.2, 1.7)
        if any(math.hypot(px - ox, pz - oz) < r * .6 for ox, oz, r in placed):
            continue
        if P.put('far', name, px, pz, rnd.uniform(0, 6.28), 0.0, [s, s, s], spans=True, claim=False):
            n += 1
        if n >= 14:
            break
