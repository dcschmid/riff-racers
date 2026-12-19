"""THUNDERFORGE background life: a few large, slow motions instead of a hundred small ones. Everything here is far from the racing line (or inside the pit lane) and visual only:

  slewing cranes     four of the far cranes turn their jibs (a yaw sweep about the tower), one slow swing every 30-60 s
  cargo train        a push-pull set (locomotive, four cars, locomotive) shuttles on a rail line in the far valley, 40 m either way of its middle
  ingot carts        two flatcarts with glowing ingots shuttle on short rails beside the works
  cableway           a gondola rides a 120 m cable between two lattice towers in the valley beside the cliff run
  garage fans        the roof ventilators of four service bays turn
  pit crew           the mechanics turn slowly toward the lane (a yaw sweep, speed and phase differ per person)

Every entry carries a `rank` (0..1) that the quality tier's `deco` share compares with (game/core/environment/life.lua, quality_presets.lua): the cranes run from LOW on, the train
and the pit life from MEDIUM, the rest from HIGH; ULTRA's longer prop distance adds the farthest cranes. Gameplay does not read any of it.
"""
import math
import random
from layout_props import SIZE
from track_geometry import main_distance

SIZE.update({'tf-rail-piece': (3.4, 20.0), 'tf-cargo-train': (3.3, 56.3), 'tf-ingot-cart': (2.2, 6.3), 'vent-rotor': (3.4, 3.4), 'tf-cableway': (127.6, 8.0), 'tf-cable-car': (10.8, 4.6)})
RAIL_PIECE = 20.0
ROOF = 7.45                                  # top of the service garage roof (tf-garage)


def line_spot(P, axis, length, lo, hi, seed, taken=()):
    """Centre (x, z) of a straight line of `length` m along the world axis ('x' or 'z') whose pieces all stand `lo`..`hi` m from the racing road on free ground, or None. Seeded, so a
    retuned lap moves the line, never reshuffles it at random."""
    g = P.track['ground']
    rnd = random.Random(seed)
    for _ in range(4000):
        cx = rnd.uniform(g['x'] - g['width'] * .42, g['x'] + g['width'] * .42)
        cz = rnd.uniform(g['z'] - g['depth'] * .42, g['z'] + g['depth'] * .42)
        if any(math.hypot(cx - tx, cz - tz) < 160 for tx, tz in taken):
            continue
        ok = True
        for k in range(int(length // RAIL_PIECE)):
            u = -length / 2 + (k + .5) * RAIL_PIECE
            x, z = (cx + u, cz) if axis == 'x' else (cx, cz + u)
            if not lo <= main_distance(P.track, x, z) <= hi or not P.free(x, z, 14.0, False, 2.0):
                ok = False
                break
        if ok:
            return cx, cz
    return None


def rails(P, axis, length, cx, cz):
    yaw = math.pi / 2 if axis == 'x' else 0.0
    for k in range(int(length // RAIL_PIECE)):
        u = -length / 2 + (k + .5) * RAIL_PIECE
        x, z = (cx + u, cz) if axis == 'x' else (cx, cz + u)
        P.put('rail', 'tf-rail-piece', x, z, yaw, 0.0, None, spans=True, claim=False)
    P.occupied.append((cx, cz, length / 2))


def machines(P, ctx):
    """The cargo train on its rail line and two ingot carts on short rails."""
    train = line_spot(P, 'x', 140.0, 90.0, 230.0, 3)
    taken = []
    cableway(P, ctx)
    if train:
        cx, cz = train
        rails(P, 'x', 140.0, cx, cz)
        P.deco.append(('tf-cargo-train', cx, .34, cz, math.pi / 2, dict(type='oscillate', axis='x', speed=.012, amplitude=40.0, phase=.1, rank=.45)))
        taken.append(train)
    for k, seed in enumerate((5, 8)):
        cart = line_spot(P, 'z' if k else 'x', 100.0, 60.0, 130.0, seed, taken)
        if cart:
            cx, cz = cart
            rails(P, 'z' if k else 'x', 100.0, cx, cz)
            P.deco.append(('tf-ingot-cart', cx, .34, cz, 0.0 if k else math.pi / 2, dict(type='oscillate', axis='z' if k else 'x', speed=round(.024 + k * .007, 3), amplitude=32.0, phase=round(.3 + k * .4, 2), rank=.8 + k * .05)))
            taken.append(cart)


CABLE_SPAN, CABLE_Y = 120.0, 40.6           # tf-cableway: the towers stand 120 m apart (+-60 m along the module's X), the cable runs 40.6 m above the ground, the cabin hangs below it
CABLE_REACH = 52.0                          # the car runs +-52 m along the cable (cabin 10.8 m long, the towers at +-60)


def cableway(P, ctx):
    """A cableway across the valley, the freight line of the forge: two lattice towers on the valley floor and a gondola that rides the cable back and forth (one life entry). It stands where the chase
    camera sees it: the scan lays candidate spots ahead of the road (120-240 m in front of a node, up to 60 m to either side), keeps those whose cable is 30 m or more clear of every road and whose towers
    have room, and takes the one that the most nodes of the lap look at, i.e. within 22 degrees of their heading at 100-260 m with the cable across their view (a cable along the view is a thin pole, a cable
    across it is a line over the valley). A deterministic scan, so a retuned lap moves it, never reshuffles it."""
    nodes = ctx.nodes
    n = len(nodes)
    heads = [math.atan2(nodes[i % n]['x'] - nodes[i - 1]['x'], nodes[i % n]['z'] - nodes[i - 1]['z']) for i in range(1, n + 1)]
    seen_from = range(1, n + 1, 2)
    best, best_score = None, 0
    for node in range(2, n - 2, 4):
        a = nodes[node - 1]
        h = heads[node - 1]
        for ahead in (120.0, 160.0, 200.0, 240.0):
            for side in (-60.0, -30.0, 0.0, 30.0, 60.0):
                cx = a['x'] + math.sin(h) * ahead + math.cos(h) * side
                cz = a['z'] + math.cos(h) * ahead - math.sin(h) * side
                for axis, yaw in (('x', 0.0), ('z', math.pi / 2)):
                    ux, uz = (1.0, 0.0) if axis == 'x' else (0.0, 1.0)
                    samples = [(cx + ux * t, cz + uz * t) for t in (-60.0, -40.0, -20.0, 0.0, 20.0, 40.0, 60.0)]
                    if any(main_distance(P.track, x, z) < 30.0 for x, z in samples):
                        continue
                    if not all(P.free(x, z, 7.0, False, 3.0) for x, z in (samples[0], samples[-1])):
                        continue
                    score = 0
                    for i in seen_from:
                        p = nodes[i - 1]
                        dx, dz = cx - p['x'], cz - p['z']
                        dist = math.hypot(dx, dz)
                        if not 100.0 <= dist <= 260.0:
                            continue
                        off = (math.atan2(dx, dz) - heads[i - 1] + math.pi) % (2 * math.pi) - math.pi
                        across = abs(math.sin(heads[i - 1]) * uz - math.cos(heads[i - 1]) * ux)
                        if abs(off) < math.radians(22.0) and across > .7:
                            score += 1
                    if score > best_score:
                        best, best_score = (cx, cz, axis, yaw), score
    if best is None:
        return None
    cx, cz, axis, yaw = best
    ux, uz = (1.0, 0.0) if axis == 'x' else (0.0, 1.0)
    P.put('cableway', 'tf-cableway', cx, cz, yaw, 0.0, spans=True)
    for t in (-60.0, 60.0):
        P.occupied.append((cx + ux * t, cz + uz * t, 9.0))
    P.deco.append(('tf-cable-car', cx, CABLE_Y, cz, yaw, dict(type='oscillate', axis=axis, speed=.014, amplitude=CABLE_REACH, phase=.2, rank=.5)))
    return (cx, cz, best_score)


def pit_life(P, lane, bays, front, depth):
    """Roof fans over every other service bay (rank .9) and the crew turning toward the lane."""
    from pit_data import at_s
    for k, bay in enumerate(bays):
        if k % 3:
            continue                                 # every third bay: four fans (the model budget of the race collection is 256 components)
        x, z, yaw = lane.at(bay['s'] - 2.5, -(front + depth / 2))          # on the free half of the roof, beside the garage's own roof unit
        P.deco.append(('vent-rotor', x, ROOF, z, yaw, dict(type='rotate', axis='y', speed=round(.55 + (k % 3) * .12, 3), music_gain=0, phase=round(k * .17, 3), rank=.9)))
