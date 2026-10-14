"""OUTER RING dressing for Razorline Riot: the layers that fill the former black void between the barrier and the skyline.

Three depth layers instead of one: foreground (barrier line accessories, fences, tyre piles, sponsor boards: `trackside`), midground
(scaffold crowd towers, container yards, halls and silos on the terrain 12-60 m from the road: `midground`) and background (the
skyline ring: `skyline`). Painted yards and rail sidings break the flat terrain (`ground_patches`). Placement is node-relative, seeded
and clearance-checked by `Placer.put`, so nothing lands on a driving surface.
"""
import math
import random
from layout_features import at
from layout_props import SIZE, turn_at
from track_geometry import main_distance
from tracks.iron_chorus_dress import along

SIZE.update({'riot-hall-a': (39.6, 16.6), 'riot-silos': (34.7, 14.4), 'riot-container-stack': (13.2, 5.9), 'riot-scaffold-tower': (7.0, 6.9),
             'riot-light-span': (22.2, 1.4), 'riot-lamp-post': (5.2, 1.8), 'riot-stage-tower': (12.8, 9.6), 'riot-tower-c': (18.6, 15.6),
             'riot-mast': (7.2, 7.2), 'riot-stack': (19.2, 12.5), 'riot-stand-g': (12.4, 7.0), 'riot-fence-run': (18.3, 2.8),
             'riot-adboards': (18.0, 1.2), 'riot-tyres': (5.5, 2.0), 'riot-barrier-lamp': (1.0, 1.0), 'riot-yard-a': (40.6, 28.6),
             'riot-rails': (30.2, 6.4), 'riot-props-a': (7.4, 3.2), 'riot-props-b': (8.1, 2.9)})

# zone -> list of layers: (asset, gap behind the barrier line in m, spacing in m, sides, scale range)
# sides: 'out' outside of the bend, 'in' inside of the bend, 'both' alternates
PLANS = {
    'alley': [('riot-scaffold-tower', 15.0, 24.0, 'both', (.95, 1.15)), ('riot-container-stack', 17.0, 38.0, 'both', (.9, 1.1)),
              ('riot-hall-a', 36.0, 66.0, 'both', (.9, 1.1))],
    'bridge': [('riot-container-stack', 15.0, 34.0, 'both', (.9, 1.15)), ('riot-silos', 30.0, 78.0, 'both', (.9, 1.1)),
               ('riot-hall-a', 44.0, 64.0, 'both', (.95, 1.15)), ('riot-scaffold-tower', 24.0, 44.0, 'both', (1.0, 1.2))],
    'detour': [('riot-scaffold-tower', 15.0, 28.0, 'both', (.95, 1.1)), ('riot-container-stack', 17.0, 36.0, 'both', (.9, 1.1)),
               ('riot-stand-g', 9.0, 44.0, 'out', (1.0, 1.1))],
    'ring': [('riot-hall-a', 18.0, 52.0, 'out', (.95, 1.15)), ('riot-silos', 26.0, 90.0, 'out', (.9, 1.1)),
             ('riot-scaffold-tower', 14.0, 34.0, 'out', (.95, 1.15)), ('riot-container-stack', 15.0, 40.0, 'in', (.9, 1.1))],
    'finale': [('riot-hall-a', 34.0, 70.0, 'both', (.95, 1.1)), ('riot-silos', 46.0, 100.0, 'both', (.9, 1.1)),
               ('riot-container-stack', 30.0, 44.0, 'both', (.9, 1.1))],
    'arena': [('riot-hall-a', 34.0, 70.0, 'both', (.95, 1.1)), ('riot-container-stack', 32.0, 46.0, 'both', (.9, 1.1))],
}
# background ring: (asset, weight, scale range); the gothic towers stay, but as one voice among many
SKYLINE = [('riot-tower-c', 5, (.9, 1.35)), ('riot-stack', 2, (.9, 1.2)), ('riot-mast', 3, (.9, 1.3)), ('riot-stage-tower', 2, (.9, 1.2)),
           ('riot-hall-a', 2, (1.0, 1.3)), ('riot-silos', 2, (1.0, 1.3)), ('riot-crane', 3, (.9, 1.2)),
           ('riot-tower-a', 2, (.9, 1.2))]


def route_clear(P, node, lateral, margin=6.0):
    """False when a point beside the barrier line lies within `margin` m of a shortcut deck (mouth flare included): decoration never narrows a route."""
    x, z, _ = at(P.nodes, node, 0, lateral)
    for r in P.track.get('shortcuts', []):
        reach = max(r['width'], r.get('entry_width', 0)) / 2 + margin
        for a, b in zip(r['points'], r['points'][1:]):
            dx, dz = b['x'] - a['x'], b['z'] - a['z']
            u = max(0, min(1, ((x - a['x']) * dx + (z - a['z']) * dz) / ((dx * dx + dz * dz) or 1)))
            if math.hypot(x - a['x'] - dx * u, z - a['z'] - dz * u) < reach:
                return False
    return True


def crowded(P, x, z, radius=1.4):
    """True when a landmark stands within `radius` m of the point (plan view). The props that stand at the barrier line are placed with `spans=True`, which skips the clearance rules; two
    of them used to share one spot (a banner pole inside a chevron post, a burner pylon in the middle of a parapet truss, an ad board behind a post)."""
    return any(math.hypot(i['position']['x'] - x, i['position']['z'] - z) < radius for i in P.items)


def side_for(P, node, mode, k):
    if mode == 'out':
        return P.outside(node)
    if mode == 'in':
        return -P.outside(node)
    return 1 if k % 2 == 0 else -1


def midground(P, ctx, rng):
    """Industrial midground per zone; each layer keeps its own rhythm so the rows never line up."""
    for zone, layers in PLANS.items():
        lo, hi = ctx.zone(zone)
        for li, (asset, gap, step, mode, srange) in enumerate(layers):
            for k, node in enumerate(along(ctx, lo + 3 + li * 5, hi - 2, step)):
                side = side_for(P, node, mode, k + li)
                s = rng.uniform(*srange)
                half_depth = SIZE[asset][1] * s / 2
                P.at_node('mid_' + asset.split('riot-')[-1], asset, node, side * (P.edge(node) + gap + half_depth), face='road',
                          ground=True, scale=[round(s, 3)] * 3, extra_yaw=rng.uniform(-.12, .12))


def straight(P, node, limit=.012):
    return abs(turn_at(P.nodes, node)) < limit


def trackside(P, ctx, rng):
    """Foreground: sponsor boards, tyre piles, barrier lamps and crowd fences right behind the barrier line.

    On bends the long boards only go on the outside (a straight 18 m board on the inside would cut into the curve)."""
    for zone, boards, tyres, lamps, fences in (('alley', 21, 34, 30, 0), ('bridge', 0, 0, 0, 0), ('detour', 24, 0, 34, 20),
                                               ('ring', 21, 0, 36, 18), ('finale', 21, 0, 32, 0), ('arena', 0, 0, 36, 0)):
        lo, hi = ctx.zone(zone)
        for k, node in enumerate(along(ctx, lo + 4, hi - 4, boards or 1000)):
            if boards:
                side = 1 if k % 2 == 0 else -1
                side = side if straight(P, node) else P.outside(node)
                if route_clear(P, node, side * (P.edge(node) + 1.7)) and not crowded(P, *at(P.nodes, node, 0, side * (P.edge(node) + 1.7))[:2]):
                    P.at_node('adboard', 'riot-adboards', node, side * (P.edge(node) + 1.7), face='road', spans=True)
        for k, node in enumerate(along(ctx, lo + 9, hi - 4, tyres or 1000)):
            if tyres and not straight(P, node, .02) and route_clear(P, node, P.outside(node) * (P.edge(node) + 1.2)):
                P.at_node('tyres', 'riot-tyres', node, P.outside(node) * (P.edge(node) + 1.2), face='road', spans=True)
        for k, node in enumerate(along(ctx, lo + 6, hi - 4, lamps or 1000)):
            if lamps:
                side = (1 if k % 2 == 0 else -1) if straight(P, node) else P.outside(node)
                if route_clear(P, node, side * (P.edge(node) + .9), 4.0):
                    P.at_node('barrier_lamp', 'riot-barrier-lamp', node, side * (P.edge(node) + .9), face='road', spans=True)
        for k, node in enumerate(along(ctx, lo + 11, hi - 5, fences or 1000)):
            if fences and straight(P, node, .05) and route_clear(P, node, (1 if k % 2 == 0 else -1) * (P.edge(node) + 2.2)):
                P.at_node('crowd_fence', 'riot-fence-run', node, (1 if k % 2 == 0 else -1) * (P.edge(node) + 2.2), face='road', spans=True)
        gear = {'alley': 30.0, 'detour': 38.0, 'ring': 42.0, 'finale': 40.0, 'arena': 0.0}.get(zone, 0.0)
        for k, node in enumerate(along(ctx, lo + 13, hi - 6, gear or 1000)):
            if gear:                                                 # stage gear and yard gear stand behind the boards, never on the racing line
                side = -P.outside(node) if k % 3 == 0 else P.outside(node)
                if route_clear(P, node, side * (P.edge(node) + 6.0), 8.0):
                    P.at_node('trackside_gear', ('riot-props-a', 'riot-props-b')[k % 2], node, side * (P.edge(node) + 6.0), face='road',
                              extra_yaw=rng.uniform(-.25, .25))


def lamp_posts(P, ctx):
    """Tall floodlight masts behind the barrier on the sweeping sections, so the dusk has practical light sources along the outer ring."""
    for zone, spacing in (('ring', 46.0), ('finale', 52.0), ('detour', 60.0)):
        lo, hi = ctx.zone(zone)
        for k, node in enumerate(along(ctx, lo + 8, hi - 6, spacing)):
            side = P.outside(node)
            P.at_node('lamp_post', 'riot-lamp-post', node, side * (P.edge(node) + 8.5), face='road', ground=True)


def overhead(P, ctx):
    """Knife Alley / Breakneck Row: light trusses span the road so the alley gets a ceiling of rigs, speakers and pennants."""
    lo, hi = ctx.zone('alley')
    for node in along(ctx, lo + 6, hi - 6, 36.0):
        width = P.edge(node) + 1.2
        P.at_node('alley_span', 'riot-light-span', node, 0, face='forward', spans=True, scale=[round(width / 10.6, 3), 1.0, 1.0])


def breakneck(P, ctx):
    """Breakneck Row, the throat between Knife Alley and the bridge: a tighter scaffold net on both sides, more light spans overhead and a
    crowd tower every 14 m, so the exit of the alley feels like a squeeze through a rigging yard before the bridge opens up."""
    m = ctx.marks
    lo, hi = m['alley_end'] - 2, m['bridge_start'] + 2
    for k, node in enumerate(along(ctx, lo, hi, 13.0)):
        for side in (-1, 1):
            P.at_node('breakneck_scaffold', 'riot-scaffold-tower', node, side * (P.edge(node) + 4.4), face='road', ground=True, spans=True,
                      scale=[1.0, [1.0, 1.15, .9][(k + (side > 0)) % 3], 1.0])
    for node in along(ctx, m['alley_end'] - 6, hi + 2, 20.0):
        P.at_node('breakneck_span', 'riot-light-span', node, 0, face='forward', spans=True, scale=[round((P.edge(node) + 1.2) / 10.6, 3), 1.0, 1.0])


def ground_patches(P, track, rng):
    """Painted yards and rail sidings on the terrain: tonal variety on what used to be one flat plum plane."""
    g = track['ground']
    taken = []
    for kind, count, lo_d, hi_d, spacing in (('riot-yard-a', 9, 28, 120, 70), ('riot-rails', 6, 32, 140, 60)):
        placed = 0
        for _ in range(1600):
            if placed >= count:
                break
            x = rng.uniform(g['x'] - g['width'] * .42, g['x'] + g['width'] * .42)
            z = rng.uniform(g['z'] - g['depth'] * .42, g['z'] + g['depth'] * .42)
            d = main_distance(track, x, z)
            if d < lo_d or d > hi_d or any(math.hypot(x - tx, z - tz) < spacing for tx, tz in taken):
                continue
            nearest = min(track['points'], key=lambda p: math.hypot(p['x'] - x, p['z'] - z))
            yaw = round(math.atan2(nearest['x'] - x, nearest['z'] - z) / (math.pi / 2)) * (math.pi / 2)
            if P.put('ground_' + kind.split('riot-')[-1], kind, x, z, yaw, spans=True, claim=False):
                taken.append((x, z))
                placed += 1


def skyline(P, track, rng):
    """Background ring 70-210 m from the road, mixed types so no silhouette repeats: towers, stacks, masts, rigs, halls, cranes."""
    g = track['ground']
    pool = [a for a, w, _ in SKYLINE for _ in range(w)]
    scales = {a: r for a, _, r in SKYLINE}
    taken, last = [], None
    for _ in range(2000):
        x = rng.uniform(g['x'] - g['width'] * .46, g['x'] + g['width'] * .46)
        z = rng.uniform(g['z'] - g['depth'] * .46, g['z'] + g['depth'] * .46)
        d = main_distance(track, x, z)
        if d < 70 or d > 210 or any(math.hypot(x - tx, z - tz) < 44 for tx, tz in taken):
            continue
        asset = rng.choice(pool)
        if asset == last:
            asset = rng.choice(pool)
        if any(math.hypot(x - ox, z - oz) < orad + 14 for ox, oz, orad in P.occupied):
            continue
        nearest = min(track['points'], key=lambda p: math.hypot(p['x'] - x, p['z'] - z))
        yaw = math.atan2(nearest['x'] - x, nearest['z'] - z) + rng.uniform(-.3, .3)
        s = rng.uniform(*scales[asset])
        if P.put('skyline', asset, x, z, yaw, scale=[round(s, 3)] * 3, spans=True):
            taken.append((x, z))
            last = asset
        if len(taken) >= 64:
            break
