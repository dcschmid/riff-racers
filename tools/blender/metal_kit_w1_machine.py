"""Machine Reign: presses, gears, robot arms, the reign gate arch, industrial barriers and chimneys."""
import math
from metal_kit_geometry import *
from metal_kit_w1_shared import extrude, stripes, BLACK, HAZARD

TEAL = (.15, .88, .82)
RUST = (.36, .17, .08)


def press_head():
    """Hydraulic press ram: slab with striped lip, two rods and warning lamps. Origin: underside centre (y=0)."""
    W, D, T = 4.6, 6.2, 1.5
    box('ram-body', (0, T / 2, 0), (W, T, D), DARK, .1)
    box('ram-plate', (0, T * .7, 0), (W + .2, T * .5, D - .6), FACE, .06)
    stripes('ram-hazard', -W / 2 + .12, W / 2 - .12, .32, D / 2 + .01, W, .46, .05, 9, HAZARD, BLACK)
    for sign in (-1, 1):
        box('ram-foot', (sign * (W / 2 - .5), .14, 0), (.7, .28, D - .5), STEEL, .05)
        beam('ram-rod', (sign * 1.3, T, 0), (sign * 1.3, T + 3.6, 0), .24, LIGHT)
        box('press-lamp', (sign * (W / 2 - .3), T + .06, D / 2 - .4), (.4, .14, .4), TEAL)
    box('ram-crown', (0, T + .4, 0), (W - .8, .8, 2.6), STEEL, .08)


def press_frame():
    """Static press gantry: two columns and a header. The ram hangs in the middle at y ~ 6.5. Origin: ground centre."""
    for sign in (-1, 1):
        x = sign * 3.1
        box('frame-column', (x, 4.8, 0), (1.3, 9.6, 1.8), DARK, .1)
        box('frame-armor', (x, 4.8, .92), (1.0, 9.0, .1), FACE)
        box('frame-foot', (x, .3, 0), (2.0, .6, 2.6), STEEL, .07)
        for h in (2.4, 5.0, 7.6):
            box('frame-band', (x, h, 0), (1.5, .28, 2.0), LIGHT, .04)
    box('frame-header', (0, 9.9, 0), (8.2, 1.4, 2.6), DARK, .1)
    for sign in (-1, 1):
        cylinder_x = sign * 1.3
        beam('frame-cylinder', (cylinder_x, 8.2, 0), (cylinder_x, 10.8, 0), .36, STEEL)
    stripes('header-hazard', -3.9, 3.9, 9.9, 1.33, 8.2, .5, .05, 12, HAZARD, BLACK)
    for x in (-3.0, 3.0):
        box('press-lamp', (x, 10.78, 0), (.5, .22, .5), TEAL)


def gear_wheel():
    """Large decorative gear. Faces +Z. Origin: ground centre so it can sit on a wall; rotates about its own axis."""
    r, cy = 2.6, 2.9
    sides = 16
    for k in range(sides):
        a = k * math.tau / sides
        box('gear-tooth', (math.cos(a) * r, cy + math.sin(a) * r, 0), (.5, .5, .6), STEEL, .03)
    disk('gear-ring', 0, cy, 0, r - .1, .5, DARK)
    disk('gear-web', 0, cy, .06, r * .72, .56, FACE)
    disk('gear-hub', 0, cy, .16, .6, .8, LIGHT)
    for k in range(6):
        a = k * math.tau / 6
        beam('gear-spoke', (0, cy, .2), (math.cos(a) * r * .72, cy + math.sin(a) * r * .72, .2), .1, STEEL)
    box('gear-foot', (0, .12, 0), (1.6, .24, 1.0), STEEL)
    beam('gear-post', (0, .2, -.1), (0, cy - .6, -.1), .12, STEEL)


def robot_arm():
    """Industrial arm on a pedestal: two segments, a wrist and a claw. Faces +Z. Origin: ground centre."""
    box('arm-pedestal', (0, .6, 0), (2.4, 1.2, 2.4), DARK, .08)
    box('arm-turret', (0, 1.5, 0), (1.5, .6, 1.5), STEEL, .06)
    beam('arm-lower', (0, 1.6, 0), (0, 4.8, .6), .32, FACE, 8)
    box('arm-joint-a', (0, 4.8, .6), (.8, .8, .9), STEEL, .08)
    beam('arm-upper', (0, 4.8, .6), (0, 5.2, 3.6), .26, LIGHT, 8)
    box('arm-joint-b', (0, 5.2, 3.6), (.6, .6, .7), STEEL, .06)
    for sign in (-1, 1):
        extrude('arm-claw', [(sign * .08, 5.2), (sign * .5, 5.2), (sign * .5, 4.2), (sign * .24, 4.0)], 3.3, 3.8, STEEL)
    box('press-lamp', (0, 1.9, .85), (.3, .22, .3), TEAL)
    stripes('arm-hazard', -1.1, 1.1, .3, 1.22, 2.4, .36, .05, 6, HAZARD, BLACK)


def machine_arch():
    """Start/finish portal, 28 m span: striped towers, a deep header with a gear crest and teal light bars."""
    for sign in (-1, 1):
        x = sign * 12.8
        box('arch-tower', (x, 5.4, 0), (3.2, 10.8, 2.6), DARK, .12)
        box('arch-armor', (x, 5.4, 1.34), (2.6, 10.0, .1), FACE)
        stripes('arch-hazard', x - 1.5, x + 1.5, 1.0, 1.36, 3.0, 1.4, .05, 8, HAZARD, BLACK)
        box('arch-foot', (x, .3, 0), (4.2, .6, 3.4), STEEL, .08)
        for h in (3.4, 6.2, 9.0):
            box('arch-band', (x, h, 0), (3.4, .3, 2.8), LIGHT, .04)
        box('press-lamp', (x - sign * 1.0, 10.9, 1.2), (.7, .2, .5), TEAL)
    box('arch-header', (0, 10.6, 0), (26.0, 2.4, 2.4), DARK, .12)
    box('arch-header-armor', (0, 10.6, 1.24), (24.6, 1.8, .1), FACE)
    for x in (-8, -4, 0, 4, 8):
        box('press-lamp', (x, 10.6, 1.3), (2.4, .32, .12), TEAL)
    # Crest: a gear silhouette over the header.
    cy = 13.4
    for k in range(12):
        a = k * math.tau / 12
        box('crest-tooth', (math.cos(a) * 2.2, cy + math.sin(a) * 2.2, 0), (.6, .6, .8), STEEL, .03)
    disk('crest-ring', 0, cy, 0, 2.1, .8, DARK)
    disk('crest-hub', 0, cy, .3, 1.0, .8, LIGHT)
    box('crest-mount', (0, 11.9, 0), (1.4, 1.2, 1.2), STEEL)


def industrial_barrier(alternate):
    """Barrier module in the foundry palette: steel body, amber/black hazard panel, teal reflectors."""
    box('barrier-body', (0, .7, 0), (.5, 1.4, 4.5), DARK, .045)
    for x in (-.27, .27):
        box('barrier-panel', (x, .73, 0), (.07, .84, 3.5), FACE, .025)
        for z in (-1.92, 1.92):
            box('barrier-rib', (x, .72, z), (.08, 1.28, .18), LIGHT)
        stripes('barrier-hazard', -1.6, 1.6, .5, x + (.04 if x > 0 else -.04), 3.2, .22, .03, 8, HAZARD, BLACK)
    box('barrier-cap', (0, 1.445, 0), (.56, .09, 4.5), STEEL)
    for z in (-1.84, 1.84):
        box('hot-end', (0, 1.49, z), (.58, .02, .68), AMBER)
    if alternate:
        for x in (-.31, .31):
            box('barrier-reflector', (x, 1.05, 0), (.035, .16, 1.0), TEAL)


def steam_vent_stack():
    """Squat steam stack with a hooded vent, manifold pipes and a hot lamp. Origin: ground centre."""
    box('stack-base', (0, .4, 0), (3.0, .8, 3.0), STEEL, .08)
    box('stack-body', (0, 2.4, 0), (2.0, 3.6, 2.0), DARK, .1)
    for h in (1.2, 2.6, 3.8):
        box('stack-band', (0, h, 0), (2.2, .24, 2.2), LIGHT, .03)
    box('stack-hood', (0, 4.5, 0), (2.8, .5, 2.8), STEEL, .08)
    box('stack-vent', (0, 4.9, 0), (1.6, .3, 1.6), CONE)
    for sign in (-1, 1):
        beam('stack-pipe', (sign * 1.1, .8, .4), (sign * 1.9, 2.8, 1.1), .2, LIGHT)
    box('press-lamp', (0, 3.2, 1.04), (.3, .3, .1), TEAL)


def factory_smokestack():
    """Tall banded chimney with aviation lights, for the far field. Origin: ground centre."""
    box('chimney-base', (0, .8, 0), (4.4, 1.6, 4.4), STEEL, .1)
    sections = 7
    for k in range(sections):
        r0, r1 = 1.9 - k * .1, 1.9 - (k + 1) * .1
        beam('chimney-section', (0, 1.6 + k * 3.2, 0), (0, 1.6 + (k + 1) * 3.2, 0), (r0 + r1) / 2, DARK if k % 2 == 0 else FACE, 10)
    for k in range(sections):
        box('chimney-band', (0, 1.6 + k * 3.2 + 1.6, 0), (3.2 - k * .2, .28, 3.2 - k * .2), HAZARD if k % 2 else LIGHT, .02)
    box('chimney-cap', (0, 24.0, 0), (2.8, .6, 2.8), STEEL, .05)
    for x in (-1.1, 1.1):
        box('aviation-light', (x, 24.5, 0), (.34, .22, .34), (1, .16, .08))


MACHINE = {'press-head': press_head, 'press-frame': press_frame, 'gear-wheel': gear_wheel, 'robot-arm': robot_arm,
           'machine-arch': machine_arch, 'machine-barrier-a': lambda: industrial_barrier(False),
           'machine-barrier-b': lambda: industrial_barrier(True), 'steam-vent-stack': steam_vent_stack,
           'factory-smokestack': factory_smokestack}
