"""Razorline Riot landmarks: the razor-blade finish arch and thrash banners."""
import math
from metal_kit_geometry import *
from metal_kit_w1_shared import extrude, stripes, RED, RED_DARK, BLACK, HAZARD


def blade_arch():
    """Finish arch, 28 m span. Two raked towers carry a deep truss crowned by three blade fins; red neon edges."""
    for sign in (-1, 1):
        x = sign * 12.6
        # Raked tower: a tall tapered prism leaning toward the road, stacked speaker cabinets on its inner face.
        extrude('tower-core', [(x - 1.5 * sign, 0), (x + 1.5 * sign, 0), (x + .9 * sign, 11.2), (x - 1.9 * sign, 11.2)], -.9, .9, DARK, .08)
        extrude('tower-armor', [(x - 1.3 * sign, .2), (x + 1.3 * sign, .2), (x + .7 * sign, 10.6), (x - 1.5 * sign, 10.6)], .88, 1.0, FACE)
        box('tower-foot', (x, .25, 0), (3.8, .5, 2.6), STEEL, .08)
        for i in range(3):
            cabinet(x - 1.6 * sign, 1.3 + i * 1.9, 1.0, 1.6, 1.7)
        extrude('blade-fin', [(x, 11.2), (x - 1.2 * sign, 11.2), (x - 4.2 * sign, 15.4)], -.28, .28, STEEL)
        beam('razor-neon', (x - 1.2 * sign, 11.4, .3), (x - 4.2 * sign, 15.3, .3), .09, RED)
    girder(25.4, 10.6, 1.6, 1.8)
    girder(25.4, 9.0, 1.6, 1.0)
    # Hanging banner board with the slash glyph: three red strikes, original shapes (no lettering).
    box('banner-board', (0, 8.2, .1), (11.0, 2.4, .22), DARK, .06)
    for i, x in enumerate((-3.0, 0.0, 3.0)):
        extrude('razor-neon', [(x - .9, 7.3), (x + .1, 7.3), (x + .9, 9.1), (x - .1, 9.1)], .18, .3, RED)
    for x in (-8, -4, 4, 8):
        box('par-lens', (x, 10.1, .8), (.9, .55, .5), WHITE)
    # Centre blade: a taller fin above the board, flanked by two shorter ones.
    extrude('blade-fin', [(-1.6, 11.2), (1.6, 11.2), (0, 16.4)], -.34, .34, STEEL)
    for sign in (-1, 1):
        extrude('blade-fin', [(sign * 2.0, 11.2), (sign * 4.6, 11.2), (sign * 3.2, 14.4)], -.28, .28, LIGHT)
    beam('razor-neon', (-1.6, 11.3, .36), (0, 16.2, .36), .08, RED)
    beam('razor-neon', (1.6, 11.3, .36), (0, 16.2, .36), .08, RED)


def banner():
    """Tall hanging banner on a bent pole: black cloth, red slash, steel finial."""
    beam('banner-pole', (0, .1, 0), (0, 9.2, 0), .12, STEEL)
    box('banner-foot', (0, .12, 0), (1.2, .24, 1.2), STEEL, .06)
    beam('banner-arm', (0, 9.0, 0), (1.5, 9.5, 0), .08, STEEL)
    extrude('banner-cloth', [(.1, 8.4), (1.7, 8.4), (1.5, 2.6), (.3, 2.1)], -.04, .04, BLACK)
    extrude('razor-neon', [(.4, 7.4), (1.0, 7.4), (1.35, 3.4), (.75, 3.0)], .05, .09, RED)
    extrude('banner-finial', [(1.35, 9.45), (1.7, 9.45), (1.55, 10.2)], -.05, .05, LIGHT)


RAZORLINE = {'razor-blade-arch': blade_arch, 'razor-banner': banner}
