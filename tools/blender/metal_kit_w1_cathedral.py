"""Cathedral of Ash: monumental gates, columns, vault ribs, the rose window, the crypt ledge and ember iron."""
import math
from metal_kit_geometry import *
from metal_kit_w1_shared import extrude, stripes, BLACK, HAZARD

ASH = (.17, .16, .17)
ASH_LIGHT = (.30, .285, .28)
IRON = (.075, .075, .095)
EMBER = (1.0, .36, .06)
BONE = (.52, .47, .40)


def doom_gate_leaf():
    """Monumental iron door leaf. Origin at the wall mouth, body behind (-Z), tip at +Z; 3.4 m thick, 11 m long, 11.5 m high."""
    L, T, H = 11.4, 3.4, 11.5
    zc = -L / 2 + .3
    box('leaf-body', (0, H / 2, zc - .3), (T, H, L - .6), IRON, .14)
    for k in range(5):
        box('leaf-band', (0, 1.4 + k * 2.4, zc - .3), (T + .3, .42, L - .5), ASH_LIGHT, .05)
    for z in (-1.5, -4.5, -7.5, -10.4):
        box('leaf-pilaster', (0, H / 2, z), (T + .4, H, .5), ASH, .06)
    # Pointed nose with an ember slit that glows from the tip.
    extrude('leaf-nose', [(-T / 2, 0), (T / 2, 0), (T / 2 - .5, H), (-T / 2 + .5, H)], -.7, .3, ASH, .05)
    extrude('leaf-tip', [(-.6, 0), (.6, 0), (.3, H - .4), (-.3, H - .4)], .3, .72, ASH_LIGHT)
    box('ember-glow', (0, H / 2, .76), (.26, H - 1.4, .08), EMBER)
    for k in range(6):
        box('leaf-ring', (0, H + .18, zc - 1 - k * 1.8), (.5, .4, .5), ASH_LIGHT, .04)
    box('leaf-hazard-foot', (0, .22, zc - .3), (T + .3, .44, L - .4), (.5, .26, .06))


def doom_gate_bay():
    """The pylon the leaf slides out of. Front plane (mouth) at z=0, extending behind the wall. 14 m tall."""
    D, W, H = 13.0, 4.8, 14.0
    box('pylon-body', (0, H / 2, -D / 2 - .1), (W, H, D), IRON, .16)
    for k in range(4):
        box('pylon-band', (0, 1.8 + k * 3.4, -D / 2 - .1), (W + .3, .5, D + .2), ASH_LIGHT, .05)
    for z in (-2.2, -6.0, -9.8):
        box('pylon-rib', (0, H / 2, z), (W + .5, H, .7), ASH, .08)
    for sign in (-1, 1):
        box('mouth-post', (sign * (W / 2 - .3), 4.8, .1), (.9, 9.6, .9), ASH_LIGHT, .06)
        box('ember-glow', (sign * (W / 2 - .3), 9.9, .56), (.3, .8, .12), EMBER)
    box('mouth-lintel', (0, 9.9, .1), (W, 1.2, .9), ASH_LIGHT, .06)
    box('mouth-slot', (0, 4.2, .04), (W - 1.6, 8.4, .3), CONE)
    for x in (-1.6, 0, 1.6):
        extrude('pylon-crown', [(x - .7, H), (x + .7, H), (x, H + 2.2)], -D / 2 - .1 - 1.2, -D / 2 - .1 + 1.2, ASH_LIGHT)


def cathedral_column():
    """Giant pier: plinth, shaft with clustered ribs, capital. Origin ground centre; 27 m tall."""
    box('plinth', (0, .7, 0), (4.6, 1.4, 4.6), ASH, .12)
    box('plinth-step', (0, 1.55, 0), (4.0, .3, 4.0), ASH_LIGHT, .06)
    for k in range(12):
        a = k * math.tau / 12
        beam('column-rib', (math.cos(a) * 1.55, 1.7, math.sin(a) * 1.55), (math.cos(a) * 1.55, 24.4, math.sin(a) * 1.55), .36, ASH if k % 2 else ASH_LIGHT, 6)
    beam('column-core', (0, 1.7, 0), (0, 24.6, 0), 1.45, IRON, 12)
    for h in (6.5, 12.5, 18.5):
        disk('column-band', 0, h, 0, 2.15, .55, ASH_LIGHT)
    box('capital', (0, 25.4, 0), (4.4, 1.4, 4.4), ASH, .1)
    box('capital-top', (0, 26.4, 0), (5.2, .7, 5.2), ASH_LIGHT, .08)


def rib_arch():
    """Pointed vault rib spanning 30 m with 22 m rise (lancet profile), two piers. Origin ground centre."""
    S, H0, H = 30.0, 13.0, 9.5
    for sign in (-1, 1):
        x = sign * (S / 2)
        box('arch-pier', (x, H0 / 2, 0), (3.2, H0, 3.2), ASH, .1)
        box('arch-pier-foot', (x, .4, 0), (4.2, .8, 4.2), ASH_LIGHT, .06)
    pts = []
    for k in range(25):
        t = k / 24.0
        x = -S / 2 + t * S
        u = abs(x) / (S / 2)
        pts.append((x, H0 + H * (1 - u) ** .8))
    for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
        beam('arch-rib', (xa, ya, 0), (xb, yb, 0), .8, ASH_LIGHT, 6)
        beam('arch-rib-inner', (xa, ya - .9, .5), (xb, yb - .9, .5), .45, ASH, 6)
    box('arch-keystone', (0, H0 + H + .3, 0), (1.6, 1.2, 1.8), BONE, .06)
    for k in range(5):
        x = -S / 2 + 3.0 + k * (S - 6.0) / 4
        u = abs(x) / (S / 2)
        y = H0 + H * (1 - u) ** .8
        beam('arch-hanger', (x, y - .5, 0), (x, y - 3.2, 0), .12, IRON, 5)
        box('ember-glow', (x, y - 3.4, 0), (.5, .5, .5), EMBER)


def rose_window():
    """Furnace rose window: 22 m glowing disc in a stone ring on two buttresses; faces +Z."""
    R, cy = 11.0, 14.0
    for sign in (-1, 1):
        box('buttress', (sign * 8.5, 4.0, -.8), (3.4, 8.0, 3.2), ASH, .12)
        extrude('buttress-cap', [(sign * 6.8, 8.0), (sign * 10.2, 8.0), (sign * 8.5, 11.0)], -2.4, .8, ASH_LIGHT)
    box('window-sill', (0, 3.4, -.6), (24, 2.0, 2.8), ASH, .1)
    disk('window-ring', 0, cy, 0, R + .9, 1.4, ASH_LIGHT)
    disk('window-glass', 0, cy, .5, R - .3, .5, IRON)
    for k in range(12):
        a = (k + .5) * math.tau / 12
        a2 = a + math.tau / 12 * .86
        r0, r1 = 2.2, R - 1.0
        quad = [(math.cos(a) * r0, cy + math.sin(a) * r0), (math.cos(a) * r1, cy + math.sin(a) * r1),
                (math.cos(a2) * r1, cy + math.sin(a2) * r1), (math.cos(a2) * r0, cy + math.sin(a2) * r0)]
        extrude('window-glow', quad, .7, .9, EMBER if k % 3 else (1.0, .62, .18))
    for k in range(12):
        a = k * math.tau / 12
        beam('window-spoke', (math.cos(a) * 1.8, cy + math.sin(a) * 1.8, .98), (math.cos(a) * (R - .4), cy + math.sin(a) * (R - .4), .98), .2, ASH_LIGHT, 5)
    disk('window-hub', 0, cy, 1.0, 2.2, .7, BONE)
    for r in (4.6, 7.8):
        disk('window-tracery', 0, cy, .96, r, .22, ASH_LIGHT)


def crypt_ledge():
    """Ledge gate for the Crypt Drop: two stone posts, an iron lintel, ember cups and a stepped lip. Faces the drop (+Z)."""
    for sign in (-1, 1):
        x = sign * 4.2
        box('ledge-post', (x, 2.6, 0), (1.5, 5.2, 1.5), ASH, .1)
        box('ledge-post-cap', (x, 5.4, 0), (2.0, .5, 2.0), ASH_LIGHT, .06)
        box('ledge-brazier', (x, 5.95, 0), (1.0, .6, 1.0), IRON, .05)
        extrude('ember-glow', [(x - .32, 6.25), (x + .32, 6.25), (x, 7.4)], -.25, .25, EMBER)
        beam('ledge-chain', (x, 5.0, .75), (sign * 1.2, 6.4, .75), .08, ASH_LIGHT, 5)
    box('ledge-lintel', (0, 5.6, 0), (9.6, .9, 1.2), IRON, .08)
    box('ledge-sign', (0, 6.5, 0), (3.2, 1.2, .4), ASH, .06)
    extrude('ledge-arrow', [(-1.2, 6.1), (1.2, 6.1), (0, 6.9)], .22, .3, EMBER)
    for k in range(3):
        box('ledge-step', (0, .2 + k * .18, 2.2 - k * .8), (8.4, .36 + k * .18, 1.4), ASH if k % 2 else ASH_LIGHT, .04)


def chain_gantry():
    """Iron gantry with chains hanging down: a post, a swing arm and three chains ending in hooks. Origin ground."""
    box('gantry-foot', (0, .3, 0), (2.4, .6, 2.4), ASH, .08)
    beam('gantry-post', (0, .6, 0), (0, 11.5, 0), .38, IRON, 8)
    beam('gantry-arm', (0, 11.2, 0), (4.4, 11.2, 0), .3, IRON, 8)
    beam('gantry-brace', (0, 8.8, 0), (3.2, 11.0, 0), .16, ASH_LIGHT, 5)
    for x in (1.0, 2.7, 4.2):
        for k in range(14):
            y = 10.9 - k * .58
            box('chain-link', (x, y, 0), (.18, .46, .18) if k % 2 else (.18, .46, .18), ASH_LIGHT if k % 3 else IRON, .02)
            box('chain-link', (x, y - .29, 0), (.18, .18, .46), IRON, .02)
        box('chain-glow', (x, 2.6, 0), (.34, .34, .34), EMBER)
        beam('chain-hook', (x, 2.5, 0), (x + .3, 1.9, 0), .1, ASH_LIGHT, 5)


def fire_brazier():
    """Standing iron brazier with a flame. Origin ground centre; 4 m tall."""
    for k in range(3):
        a = k * math.tau / 3 + .4
        beam('brazier-leg', (math.cos(a) * .9, .1, math.sin(a) * .9), (math.cos(a) * .35, 2.3, math.sin(a) * .35), .12, IRON, 5)
    disk('brazier-bowl', 0, 2.5, 0, 1.15, .5, IRON)
    disk('brazier-rim', 0, 2.8, 0, 1.3, .16, ASH_LIGHT)
    for k, (dx, dz, h) in enumerate(((0, 0, 1.6), (.4, .2, 1.1), (-.4, -.15, 1.2), (.1, -.45, .9))):
        extrude('fire-glow', [(dx - .32, 2.85), (dx + .32, 2.85), (dx + .05, 2.85 + h)], dz - .2, dz + .2, EMBER if k else (1.0, .7, .22))
    box('brazier-foot', (0, .1, 0), (2.0, .2, 2.0), ASH, .04)


def ash_barrier(alternate):
    """Barrier in stone and iron: ash body, ember strip, crenellated cap."""
    box('barrier-body', (0, .7, 0), (.5, 1.4, 4.5), ASH, .045)
    for x in (-.27, .27):
        box('barrier-panel', (x, .73, 0), (.07, .84, 3.5), IRON if not alternate else ASH_LIGHT, .025)
        for z in (-1.92, 1.92):
            box('barrier-rib', (x, .72, z), (.08, 1.28, .18), ASH_LIGHT)
        box('ember-glow', (x + (.04 if x > 0 else -.04), .42, 0), (.03, .1, 3.4), EMBER)
    box('barrier-cap', (0, 1.445, 0), (.56, .09, 4.5), IRON)
    for z in (-1.7, -.56, .56, 1.7):
        box('barrier-merlon', (0, 1.6, z), (.5, .22, .5), ASH_LIGHT, .03)


CATHEDRAL = {'doom-gate-leaf': doom_gate_leaf, 'doom-gate-bay': doom_gate_bay, 'cathedral-column': cathedral_column,
             'cathedral-rib-arch': rib_arch, 'rose-window': rose_window, 'crypt-ledge': crypt_ledge,
             'chain-gantry': chain_gantry, 'fire-brazier': fire_brazier,
             'ash-barrier-a': lambda: ash_barrier(False), 'ash-barrier-b': lambda: ash_barrier(True)}
