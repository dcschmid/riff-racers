"""Shared Metal World 1 kit: hazard gate hardware, signage and extruded-profile helpers.

Original geometry (CC0-1.0). Game metres, Y-up / +Z-front, ground-centre origin unless noted. Hazard visuals
(gate leaf and housing) share the piston convention: the origin sits at the wall mouth and +Z points at the road.
"""
import math
from metal_kit_geometry import *

RED = (1.0, .06, .10)
RED_DARK = (.42, .03, .06)
BLACK = (.045, .05, .07)
HAZARD = (1.0, .78, .08)


def extrude(name, profile, z0, z1, color, bevel=0):
    """Closed prism: `profile` is a convex/concave polygon of (x, y) game metres, extruded from z0 to z1."""
    n = len(profile)
    verts = [point((x, y, z)) for z in (z0, z1) for x, y in profile]
    faces = [tuple(range(n))[::-1], tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, verts, faces, color, bevel)


def stripes(prefix, x0, x1, y, z, width, height, depth, count, a, b, axis='x'):
    """Alternating hazard bars between x0 and x1 (a/b colours)."""
    step = (x1 - x0) / count
    for i in range(count):
        cx = x0 + (i + .5) * step
        box(prefix, (cx, y, z), (step * .98, height, depth), a if i % 2 == 0 else b)


def gate_leaf():
    """Sliding blade-gate: heavy slab (hidden in its housing at rest) with a wedge nose at +Z. Sits on y=0."""
    L, W, H = 12.7, 3.0, 1.55
    z_mid = -L / 2 + .3
    box('leaf-body', (0, H / 2, z_mid - .3), (W, H, L - .6), DARK, .09)
    box('leaf-plate', (0, H / 2, z_mid - .3), (W + .22, H * .55, L - 1.2), FACE, .06)
    for sign in (-1, 1):
        box('leaf-rail', (sign * (W / 2 + .02), H - .07, z_mid - .3), (.14, .14, L - .9), STEEL)
    # Wedge nose: a hardened blade tip that reads as the leading edge from far away.
    extrude('leaf-nose', [(-W / 2, 0), (W / 2, 0), (W / 2 - .5, H), (-W / 2 + .5, H)], .3 - 1.0, .3, STEEL)
    extrude('leaf-tip', [(-.55, 0), (.55, 0), (.35, H), (-.35, H)], .3, .62, LIGHT)
    stripes('leaf-hazard', -W / 2 + .1, W / 2 - .1, .32, .62, W, .36, .06, 9, HAZARD, BLACK)
    box('razor-neon', (0, H + .04, z_mid - .3), (.34, .07, L - 1.3), RED)
    for z in (-3.0, -6.0, -9.0):
        box('leaf-rib', (0, H / 2, z), (W + .3, H, .22), STEEL, .04)


def gate_housing():
    """Wall-side bay the leaf slides out of. Front plane (mouth) at z=0; body extends behind the wall."""
    D, W, H = 13.4, 4.4, 3.2
    box('bay-body', (0, H / 2, -D / 2 - .1), (W, H, D), DARK, .12)
    box('bay-roof', (0, H + .12, -D / 2 - .1), (W + .3, .24, D + .3), STEEL, .08)
    for z in (-2.5, -5.5, -8.5, -11.5):
        box('bay-rib', (0, H / 2, z), (W + .26, H, .26), FACE, .05)
    # Mouth frame with the dark slot the blade emerges from, hazard-striped sill and corner lamps.
    for sign in (-1, 1):
        box('mouth-post', (sign * (W / 2 - .2), H / 2, .02), (.46, H, .4), LIGHT, .05)
    box('mouth-lintel', (0, H - .2, .02), (W, .52, .4), LIGHT, .05)
    box('mouth-slot', (0, 1.0, .04), (W - .8, 1.6, .22), CONE)
    stripes('mouth-hazard', -W / 2 + .3, W / 2 - .3, .2, .15, W, .34, .12, 8, HAZARD, BLACK)
    for sign in (-1, 1):
        box('beacon-lens', (sign * (W / 2 - .45), H + .28, .12), (.34, .3, .26), RED)
    box('razor-neon', (0, H - .55, .1), (W - 1.2, .09, .1), RED)
    for x in (-1.2, 1.2):
        box('bay-vent', (x, H + .3, -D / 2), (.9, .12, 5.4), CONE)


def gate_gantry():
    """Overhead truss across the road (22 m span) that carries the signal lamps."""
    span = 22.0
    for x in (-span / 2, span / 2):
        upright(x, 7.4)
        box('gantry-cap', (x, 7.55, 0), (1.5, .3, 1.8), STEEL, .06)
    girder(span, 6.9, .9, 1.25)
    girder(span, 5.95, .9, .7)
    for x in (-8, -4, 0, 4, 8):
        box('gantry-hanger', (x, 6.25, 0), (.34, .5, .34), LIGHT)
    box('razor-neon', (0, 8.25, .46), (span - 2.4, .1, .08), RED)


def gate_lamp():
    """Signal lamp: faces +Z toward oncoming traffic; the life system lights it while its gate is closing."""
    box('lamp-hood', (0, .85, -.12), (1.7, 1.7, .6), DARK, .09)
    box('lamp-visor', (0, 1.78, .16), (1.78, .1, .62), STEEL, .03)
    box('beacon-lens', (0, .85, .22), (1.34, 1.34, .1), RED)
    for sign in (-1, 1):
        box('lamp-strap', (sign * .92, .85, -.1), (.12, 1.7, .7), LIGHT)
    box('lamp-stem', (0, 1.9, -.2), (.22, .5, .22), LIGHT)


def brake_board(bars):
    """Braking marker: red panel with `bars` white slashes (3 = 100 m, 2 = 50 m, 1 = 25 m before the corner)."""
    for x in (-1.45, 1.45):
        beam('board-post', (x, .1, -.08), (x, 3.3, -.08), .09, STEEL)
    box('board-foot', (0, .1, -.1), (3.6, .2, .5), STEEL, .05)
    box('board-panel', (0, 2.5, 0), (3.2, 1.9, .16), RED_DARK, .05)
    box('board-frame', (0, 2.5, -.06), (3.34, 2.04, .1), STEEL, .03)
    for i in range(bars):
        x = (i - (bars - 1) / 2) * .78
        extrude('brake-led', [(x - .22, 1.78), (x + .22, 1.78), (x + .5, 3.2), (x + .06, 3.2)], .08, .13, WHITE)


def razor_barrier(alternate):
    """Barrier module in the thrash palette: red/black body, white inlays and blade-fin end caps."""
    box('barrier-body', (0, .7, 0), (.5, 1.4, 4.5), DARK, .045)
    for x in (-.27, .27):
        box('barrier-panel', (x, .73, 0), (.07, .84, 3.5), RED_DARK if not alternate else FACE, .025)
        for z in (-1.92, 1.92):
            box('barrier-rib', (x, .72, z), (.08, 1.28, .18), LIGHT)
        for z in (-1.32, -.45, .45, 1.32):
            beam('barrier-slash', (x, .4, z - .3), (x, 1.08, z + .3), .06, WHITE if alternate else RED)
    box('barrier-cap', (0, 1.445, 0), (.56, .09, 4.5), STEEL)
    for z in (-1.84, 1.84):
        extrude('fin-cap', [(-.28, 1.49), (.28, 1.49), (.0, 1.9)], z - .3, z + .3, STEEL)
        box('razor-neon', (0, 1.5, z), (.58, .03, .62), RED)
    if alternate:
        for x in (-.31, .31):
            box('barrier-reflector', (x, 1.05, 0), (.035, .16, 1.0), WHITE)


W1_SHARED = {'gate-leaf': gate_leaf, 'gate-housing': gate_housing, 'gate-gantry': gate_gantry, 'gate-lamp': gate_lamp,
             'brake-board-a': lambda: brake_board(3), 'brake-board-b': lambda: brake_board(2), 'brake-board-c': lambda: brake_board(1),
             'razor-barrier-a': lambda: razor_barrier(False), 'razor-barrier-b': lambda: razor_barrier(True)}
