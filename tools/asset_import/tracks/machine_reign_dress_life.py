"""THUNDERFORGE background life: a few large, slow motions instead of a hundred small ones. Everything here is far from the racing line (or inside the pit lane) and visual only:

  slewing cranes     four of the far cranes turn their jibs (a yaw sweep about the tower), one slow swing every 30-60 s
  cargo train        a push-pull set (locomotive, four cars, locomotive) shuttles on a rail line in the far valley, 40 m either way of its middle
  ingot carts        two flatcarts with glowing ingots shuttle on short rails beside the works
  garage fans        the roof ventilators of four service bays turn
  pit crew           the mechanics turn slowly toward the lane (a yaw sweep, speed and phase differ per person)

Every entry carries a `rank` (0..1) that the quality tier's `deco` share compares with (game/core/environment/life.lua, quality_presets.lua): the cranes run from LOW on, the train
and the pit life from MEDIUM, the rest from HIGH; ULTRA's longer prop distance adds the farthest cranes. Gameplay does not read any of it.
"""
import math
import random
from layout_props import SIZE
from track_geometry import main_distance

SIZE.update({'tf-rail-piece': (3.4, 20.0), 'tf-cargo-train': (3.3, 56.3), 'tf-ingot-cart': (2.2, 6.3), 'vent-rotor': (3.4, 3.4)})
RAIL_PIECE = 20.0
ROOF = 7.1                                   # top of the service bay roofs (tf-pit-bay-a/b/c)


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


def pit_life(P, lane, bays, front, depth):
    """Roof fans over every other service bay (rank .9) and the crew turning toward the lane."""
    from pit_data import at_s
    for k, bay in enumerate(bays):
        if k % 3:
            continue                                 # every third bay: four fans (the model budget of the race collection is 256 components)
        x, z, yaw = lane.at(bay['s'], -(front + depth / 2))
        P.deco.append(('vent-rotor', x, ROOF, z, yaw, dict(type='rotate', axis='y', speed=round(.55 + (k % 3) * .12, 3), music_gain=0, phase=round(k * .17, 3), rank=.9)))
