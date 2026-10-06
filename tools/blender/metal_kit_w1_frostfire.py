"""Frostfire Run: the frostfire start arch, timber bridge portals, frost crystals, pines, cliff faces and the watchfire hall.

Original geometry (CC0-1.0). Steel-and-timber architecture, banners and fire; no horned-helmet stereotypes. Game metres,
Y-up / +Z-front, ground-centre origin. Emissive parts are named `fire-glow` (ember orange), `frost-glow` (ice blue),
`rune-glow` (banner runes) and `hall-window-lit`.
"""
import math
from mathutils import Vector
from metal_kit_geometry import *
from metal_kit_w1_shared import extrude, BLACK

TIMBER = (.30, .18, .10)
TIMBER_DARK = (.16, .095, .06)
TIMBER_LIGHT = (.47, .31, .18)
ICE = (.62, .82, 1.0)
ICE_DARK = (.28, .44, .66)
SNOW = (.82, .88, .95)
PINE = (.045, .14, .125)
PINE_LIGHT = (.085, .23, .19)
ROCK = (.15, .16, .20)
ROCK_LIGHT = (.26, .28, .33)
EMBER = (1.0, .46, .10)
CLOTH = (.06, .10, .22)


def cone(name, x, y, z, radius, height, color, sides=7):
    """Upright cone, base centre (x, y, z)."""
    ring = [point((x + radius * math.cos(i * math.tau / sides), y, z + radius * math.sin(i * math.tau / sides))) for i in range(sides)]
    faces = [tuple(range(sides))[::-1]] + [(i, (i + 1) % sides, sides) for i in range(sides)]
    return mesh(name, ring + [point((x, y + height, z))], faces, color)


def spike(name, a, b, radius, color, sides=6):
    """Prism from base centre `a` to a pyramid tip at `b` (any axis)."""
    pa, pb = point(a), point(b)
    q = (pb - pa).to_track_quat('Z', 'Y')
    ring = [pa + q @ Vector((radius * math.cos(i * math.tau / sides), radius * math.sin(i * math.tau / sides), 0)) for i in range(sides)]
    faces = [tuple(range(sides))[::-1]] + [(i, (i + 1) % sides, sides) for i in range(sides)]
    return mesh(name, ring + [pb], faces, color)


def frostfire_arch():
    """Start arch, 25 m span. Two tapered timber towers on stone feet, a steel truss header, hanging fire bowls and ice lanterns."""
    for sign in (-1, 1):
        x = sign * 11.4
        box('tower-foot', (x, .35, 0), (3.6, .7, 3.0), ROCK, .08)
        extrude('tower-post', [(x - 1.1, .7), (x + 1.1, .7), (x + .75, 10.4), (x - .75, 10.4)], -.7, .7, TIMBER, .06)
        for h in (2.6, 5.4, 8.2):
            box('tower-strap', (x, h, 0), (2.0 - h * .035, .22, 1.62), BLACK, .03)
        beam('tower-brace', (x - sign * 1.0, 1.6, .82), (x - sign * 3.4, 8.8, .82), .16, TIMBER_LIGHT)
        beam('tower-brace', (x - sign * 1.0, 1.6, -.82), (x - sign * 3.4, 8.8, -.82), .16, TIMBER_LIGHT)
        box('tower-cap', (x, 10.6, 0), (2.2, .4, 1.8), STEEL, .06)
        spike('fire-glow', (x, 10.8, 0), (x, 12.6, 0), .55, EMBER, 5)
    girder(25.0, 9.6, 1.4, 1.5)
    box('header-plank', (0, 10.5, 0), (24, .5, 1.5), TIMBER, .05)
    for x in (-6.0, 0.0, 6.0):
        beam('bowl-chain', (x, 9.6, 0), (x, 8.4, 0), .06, STEEL, 4)
        disk('bowl', x, 8.1, 0, .8, .5, TIMBER_DARK)
        spike('fire-glow', (x, 8.35, 0), (x, 9.4, 0), .55, EMBER, 5)
    for x in (-9.0, 9.0):
        beam('lantern-chain', (x, 9.6, .5), (x, 8.6, .5), .05, STEEL, 4)
        box('frost-glow', (x, 8.2, .5), (.62, .9, .62), ICE)
    for x in (-3.0, 3.0):
        extrude('banner-cloth', [(x - 1.2, 9.2), (x + 1.2, 9.2), (x + 1.0, 4.4), (x, 3.6), (x - 1.0, 4.4)], .78, .84, CLOTH)
        extrude('rune-glow', [(x - .22, 8.4), (x + .22, 8.4), (x + .5, 6.6), (x, 5.2), (x - .5, 6.6)], .85, .9, ICE)


def timber_bridge_span():
    """High Road portal: two timber posts with an X brace, a header beam and a hanging lantern. 9 m wide, 6.2 m high."""
    for sign in (-1, 1):
        x = sign * 4.0
        box('post-foot', (x, .25, 0), (1.3, .5, 1.3), ROCK, .06)
        beam('portal-post', (x, .5, 0), (x, 5.8, 0), .34, TIMBER, 6)
        beam('portal-knee', (x, 3.4, 0), (x - sign * 1.6, 5.4, 0), .14, TIMBER_LIGHT)
        beam('portal-strap', (x, 1.2, 0), (x, 1.5, 0), .4, BLACK, 6)
    box('portal-header', (0, 5.9, 0), (9.6, .5, .8), TIMBER, .05)
    box('portal-plank', (0, 6.3, 0), (9.0, .22, .6), TIMBER_LIGHT, .03)
    beam('portal-brace', (-3.7, 5.5, .3), (3.7, 4.0, .3), .1, TIMBER_DARK)
    beam('portal-brace', (3.7, 5.5, .3), (-3.7, 4.0, .3), .1, TIMBER_DARK)
    beam('lantern-chain', (0, 5.6, 0), (0, 4.8, 0), .04, STEEL, 4)
    for y in (3.92, 4.88):
        box('lantern-plate', (0, y, 0), (.9, .1, .9), BLACK, .03)
    for x in (-.4, .4):
        for z in (-.4, .4):
            beam('lantern-post', (x, 3.95, z), (x, 4.85, z), .05, BLACK, 4)
    box('fire-glow', (0, 4.4, 0), (.55, .6, .55), EMBER)
    for sign in (-1, 1):
        box('rune-glow', (sign * 2.4, 5.9, .42), (.9, .22, .06), ICE)


def frost_crystal_cluster():
    """Ice crystals: six leaning hex prisms with glowing tips. About 4 m wide, 5.5 m tall."""
    for k, (x, z, lean_x, lean_z, h, r) in enumerate(((0, 0, .15, .05, 5.4, .62), (1.5, .6, .6, .1, 3.8, .46), (-1.4, .4, -.5, .15, 4.2, .5),
                                                         (.5, -1.3, .2, -.55, 3.4, .42), (-.7, -1.2, -.35, -.5, 2.8, .36), (1.6, -.9, .5, -.35, 2.4, .32))):
        length = math.sqrt(h * h + (2 * lean_x) ** 2 + (2 * lean_z) ** 2)
        dy = h / length
        base_y = r * math.sqrt(1 - dy * dy) + .005
        a = (x, base_y, z)
        top = (x + lean_x * 2.0, base_y + h, z + lean_z * 2.0)
        tip_from = (a[0] + (top[0] - a[0]) * .78, a[1] + (top[1] - a[1]) * .78, a[2] + (top[2] - a[2]) * .78)
        beam('crystal-body', a, tip_from, r, ICE_DARK if k % 2 else ICE, 6)
        spike('frost-glow', tip_from, top, r, (.82, .93, 1.0))
    box('crystal-base', (0, .18, -.2), (4.2, .36, 3.4), ROCK_LIGHT, .1)


def pine_cluster():
    """Three snow-dusted pines of different heights. Cluster about 7 m wide, 12 m tall."""
    for k, (x, z, scale) in enumerate(((0, 0, 1.0), (3.0, 1.2, .72), (-2.8, -1.0, .84))):
        beam('trunk', (x, 0, z), (x, 2.6 * scale, z), .38 * scale, TIMBER_DARK, 6)
        for tier in range(4):
            y = (1.8 + tier * 2.5) * scale
            r = (2.6 - tier * .55) * scale
            h = 3.7 * scale
            cone('pine-tier', x, y, z, r, h, PINE if (tier + k) % 2 else PINE_LIGHT, 7)
            cone('snow-cap', x, y + h * .42, z, r * .62, h * .58, SNOW, 7)


def crag(x_left, x_right, x_apex, height, z0, z1, color, snow_from=.62):
    """A triangular rock crag with a snow cap on its upper part."""
    extrude('rock-crag', [(x_left, 0), (x_right, 0), (x_apex, height)], z0, z1, color, .1)
    t = snow_from
    cap = [(x_left + (x_apex - x_left) * t, height * t), (x_right + (x_apex - x_right) * t, height * t), (x_apex, height + .15)]
    extrude('snow-cap', cap, z0 - .12, z1 + .12, SNOW)


def cliff_face():
    """Sheer cliff wall of overlapping rock crags with snow caps and a talus apron. 34 m wide, 24 m high; face toward +Z."""
    for k, (xc, w, h, lean) in enumerate(((-12, 13, 17, 2.0), (-4, 14, 24, -1.5), (5, 15, 20, 2.5), (13, 13, 15, -2.0))):
        crag(xc - w / 2, xc + w / 2, xc + lean, h, -6.5, -2.0, ROCK if k % 2 else ROCK_LIGHT)
    for k, (xc, w, h, lean) in enumerate(((-15, 9, 10, 1.0), (-8, 11, 14, -1.5), (0, 12, 11, 1.5), (8, 11, 16, -1.0), (15, 9, 9, 1.5))):
        crag(xc - w / 2, xc + w / 2, xc + lean, h, -2.5, 1.5, ROCK_LIGHT if k % 2 else ROCK)
    extrude('talus', [(-17, 0), (17, 0), (14, 2.6), (-14, 2.6)], -6.0, 4.2, ROCK, .25)
    for x in (-9, 0, 9):
        box('rock-ledge', (x, 4.2, 2.0), (6.0, .6, 1.2), ROCK_LIGHT, .1)


def watchfire_hall():
    """The great hall, 32 m wide and 21 m to the ridge: a timber long-hall with a steep roof, a pillared porch, crossed barge-boards
    (no horns), lit windows and a fire bowl on each side. Origin ground centre; porch faces +Z."""
    W, D, H = 32.0, 18.0, 9.0
    box('hall-plinth', (0, .8, -1.0), (W + 3, 1.6, D + 4), ROCK, .2)
    box('hall-wall', (0, 1.6 + H / 2, -1.0), (W, H, D), TIMBER_DARK, .12)
    for k in range(9):
        x = -W / 2 + 2 + k * (W - 4) / 8
        box('wall-post', (x, 1.6 + H / 2, D / 2 - .9), (.7, H, .5), TIMBER, .04)
    extrude('roof', [(-W / 2 - 1.8, 10.4), (W / 2 + 1.8, 10.4), (0, 21.0)], -D / 2 - 3.0, D / 2 + 1.0, TIMBER, .1)
    extrude('roof-snow', [(-9.4, 15.4), (9.4, 15.4), (0, 21.3)], -D / 2 - 3.1, D / 2 + 1.1, SNOW)
    for sign in (-1, 1):
        beam('barge-board', (sign * (W / 2 + 1.8), 10.4, D / 2 + 1.1), (0, 21.0, D / 2 + 1.1), .22, TIMBER_LIGHT)
    for sign in (-1, 1):
        beam('ridge-cross', (0, 20.2, D / 2 + 1.1), (sign * 2.6, 23.4, D / 2 + 1.1), .17, TIMBER_LIGHT)
    for k in range(6):
        x = -9.5 + k * 3.8
        box('hall-window-lit', (x, 7.2, D / 2 - .55), (1.5, 2.6, .12), (1.0, .72, .36))
    for sign in (-1, 1):
        x = sign * 4.2
        beam('porch-post', (x, 1.6, D / 2 + 3.2), (x, 8.4, D / 2 + 3.2), .45, TIMBER, 8)
        box('porch-foot', (x, 1.9, D / 2 + 3.2), (1.3, .6, 1.3), ROCK, .06)
    box('porch-beam', (0, 8.8, D / 2 + 3.2), (10.4, .7, 1.1), TIMBER_LIGHT, .05)
    extrude('porch-roof', [(-6.2, 8.5), (6.2, 8.5), (3.6, 11.2), (-3.6, 11.2)], D / 2 + 1.0, D / 2 + 4.2, TIMBER, .06)
    box('hall-door', (0, 4.0, D / 2 - .5), (4.4, 4.8, .2), (1.0, .66, .30))
    box('hall-window-lit', (0, 4.0, D / 2 - .42), (3.6, 4.0, .12), (1.0, .8, .45))
    for k in range(4):
        box('porch-step', (0, .14 + k * .28, D / 2 + 5.4 - k * .9), (7.0 - k * .4, .28 + k * .28, .9), ROCK_LIGHT, .04)
    for sign in (-1, 1):
        x = sign * (W / 2 + 4.0)
        beam('bowl-stand', (x, 1.6, D / 2 + 1.0), (x, 4.4, D / 2 + 1.0), .25, TIMBER, 6)
        disk('bowl', x, 4.6, D / 2 + 1.0, 1.2, .5, BLACK)
        spike('fire-glow', (x, 4.8, D / 2 + 1.0), (x, 7.4, D / 2 + 1.0), 1.0, EMBER, 6)


def frost_barrier(alternate):
    """Timber barrier with steel straps: plank body, strap ribs, snow-dusted cap, an ice-blue strip on the alternate."""
    box('barrier-body', (0, .7, 0), (.5, 1.4, 4.5), TIMBER_DARK, .045)
    for x in (-.27, .27):
        box('barrier-panel', (x, .73, 0), (.07, .84, 3.5), TIMBER_LIGHT if alternate else TIMBER, .025)
        for z in (-1.92, 1.92):
            box('barrier-rib', (x, .72, z), (.08, 1.28, .18), BLACK)
        box('barrier-strap', (x, .5, 0), (.09, .16, 3.6), STEEL)
        if alternate:
            box('frost-glow', (x + (.04 if x > 0 else -.04), .96, 0), (.03, .08, 3.4), ICE)
    box('barrier-cap', (0, 1.445, 0), (.56, .09, 4.5), TIMBER_LIGHT)
    for z in (-1.4, 0, 1.4):
        box('barrier-snow', (0, 1.52, z), (.5, .12, .9), SNOW, .03)


FROSTFIRE = {'frostfire-arch': frostfire_arch, 'timber-bridge-span': timber_bridge_span, 'frost-crystal-cluster': frost_crystal_cluster,
             'pine-cluster': pine_cluster, 'cliff-face': cliff_face, 'watchfire-hall': watchfire_hall,
             'frost-barrier-a': lambda: frost_barrier(False), 'frost-barrier-b': lambda: frost_barrier(True)}
