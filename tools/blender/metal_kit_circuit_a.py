"""Circuit expansion kit A: furnace piston, blast-furnace gantry, amplifier tunnel, service block.

Seven original closed-solid modules for the 1.3 km circuit. Coordinates are game metres
(x right, y up, z front); metal_kit_geometry maps them to Blender Z-up / -Y front.
Emissive parts are selected by object name (anime_style.EMISSIVE): piston-warning,
furnace-glow, amp-glow, tunnel-light and door-hazard. Hazard orange is plain palette colour.
"""
import math
from metal_kit_geometry import *

WARM = (1.0, .80, .48)       # tunnel strip light (warm white, never cyan/magenta gameplay colours)


# ---------------------------------------------------------------------------------------
# Local helpers (extents-based boxes, extruded profiles, annulus, hazard bars)
# ---------------------------------------------------------------------------------------
def _g(axis, u, v, w):
    """Profile coords (u,v) + extrusion coord w -> game (x,y,z)."""
    if axis == 'z': return (u, v, w)          # profile in x,y
    if axis == 'x': return (w, v, u)          # profile in z,y
    return (u, w, v)                          # axis 'y': profile in x,z


def prism(name, poly, axis, a0, a1, color=STEEL, scale=1.0, pivot=(0, 0), bevel=0):
    """Closed prism/frustum: 2D polygon extruded from a0 to a1, end scaled about pivot."""
    n = len(poly)
    area = sum(poly[i][0] * poly[(i + 1) % n][1] - poly[(i + 1) % n][0] * poly[i][1] for i in range(n))
    if area < 0: poly = list(reversed(poly))
    pu, pv = pivot
    verts = []
    for w, s in ((a0, 1.0), (a1, scale)):
        for u, v in poly:
            verts.append(point(_g(axis, pu + (u - pu) * s, pv + (v - pv) * s, w)))
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    return mesh(name, verts, faces, color, bevel)


def reg(n, r, cx=0, cy=0):
    """Regular polygon with flats on the axes; r is the apothem so bounds are exact."""
    rr = r / math.cos(math.pi / n)
    ph = math.pi / n
    return [(cx + rr * math.cos(ph + i * math.tau / n), cy + rr * math.sin(ph + i * math.tau / n)) for i in range(n)]


def cyl(name, axis, c, r, a0, a1, sides=8, color=STEEL, r1=None, bevel=0):
    """Prism/frustum along an axis. c = profile-plane centre (see _g)."""
    return prism(name, reg(sides, r, c[0], c[1]), axis, a0, a1, color,
                 1.0 if r1 is None else r1 / r, c, bevel)


def bx(name, x0, x1, y0, y1, z0, z1, color=STEEL, bevel=0):
    return box(name, ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2), (x1 - x0, y1 - y0, z1 - z0), color, bevel)


def bxs(name, s, xa, xb, y0, y1, z0, z1, color=STEEL, bevel=0):
    """Box mirrored about x=0: xa..xb are positive extents, s is +1 / -1."""
    x0, x1 = sorted((s * xa, s * xb))
    return bx(name, x0, x1, y0, y1, z0, z1, color, bevel)


def annulus(name, axis, c, r_out, r_in, a0, a1, sides=8, color=LIGHT):
    """Closed polygonal ring (hole through the extrusion)."""
    n = sides
    rings = (reg(n, r_out, *c), reg(n, r_in, *c))
    verts = [point(_g(axis, u, v, w)) for w in (a0, a1) for ring_ in rings for u, v in ring_]
    def idx(layer, ring_, i): return (layer * 2 + ring_) * n + i % n
    faces = []
    for i in range(n):
        faces.append((idx(0, 0, i), idx(0, 0, i + 1), idx(0, 1, i + 1), idx(0, 1, i)))
        faces.append((idx(1, 0, i), idx(1, 1, i), idx(1, 1, i + 1), idx(1, 0, i + 1)))
        faces.append((idx(0, 0, i), idx(1, 0, i), idx(1, 0, i + 1), idx(0, 0, i + 1)))
        faces.append((idx(0, 1, i), idx(0, 1, i + 1), idx(1, 1, i + 1), idx(1, 1, i)))
    return mesh(name, verts, faces, color)


def hbars(name, u0, u1, v0, v1, n, w, skew, axis='z', a0=0.0, a1=.06, color=ORANGE):
    """n slanted hazard bars with horizontal ends, fitted inside the u0..u1 x v0..v1 window."""
    lo = u0 + max(0, -skew); hi = u1 - w - max(0, skew)
    for i in range(n):
        xb = lo + (hi - lo) * i / max(1, n - 1)
        prism(f'{name}-{i}', [(xb, v0), (xb + w, v0), (xb + w + skew, v1), (xb + skew, v1)], axis, a0, a1, color)


def vbars(name, u0, u1, v0, v1, n, h, skew, axis='z', a0=0.0, a1=.06, color=ORANGE):
    """n hazard bars with vertical sides (for posts): each spans u0..u1 and rises by skew."""
    lo = v0 + max(0, -skew); hi = v1 - h - max(0, skew)
    for i in range(n):
        vb = lo + (hi - lo) * i / max(1, n - 1)
        prism(f'{name}-{i}', [(u0, vb), (u1, vb + skew), (u1, vb + skew + h), (u0, vb + h)], axis, a0, a1, color)


def chevron(name, cx, y0, y1, half, t, a0, a1, color=ORANGE):
    """Downward-pointing V band (z-axis extrusion)."""
    poly = [(cx - half, y1 - t), (cx, y0), (cx + half, y1 - t), (cx + half, y1), (cx, y0 + t), (cx - half, y1)]
    return prism(name, poly, 'z', a0, a1, color)


def zigzag(x0, x1, yb, yt, n, t):
    """Closed polygon of a thickened zig-zag web between yb and yt (lattice rib web)."""
    pts = [(x0 + (x1 - x0) * i / n, (yb + t / 2) if i % 2 == 0 else (yt - t / 2)) for i in range(n + 1)]
    return [(x, y + t / 2) for x, y in pts] + [(x, y - t / 2) for x, y in reversed(pts)]


# ---------------------------------------------------------------------------------------
# 1. piston-housing: front face plane z=0, body back to z=-8.4, aperture 3.2 x 1.7 at y=1.55
# ---------------------------------------------------------------------------------------
def piston_housing():
    cy = 1.9                                   # barrel axis height
    bx('housing-plinth', -2.2, 2.2, 0, .35, -8.4, 0, STEEL, .05)
    # Front block built around the aperture; the jambs double as the dark channel liner.
    for s in (-1, 1):
        bxs('housing-jamb', s, 1.6, 2.15, .35, 3.0, -2.7, -.1, DARK)
        for y in (.9, 1.35, 1.8, 2.25):                       # flank vent slats
            bxs('housing-vent', s, 2.15, 2.2, y, y + .13, -2.4, -.7, STEEL)
    bx('housing-lintel', -1.6, 1.6, 2.4, 3.0, -2.7, -.1, DARK)
    bx('housing-sill', -1.6, 1.6, .35, .7, -2.7, -.1, DARK)
    bx('housing-roof', -2.2, 2.2, 3.0, 3.1, -2.8, 0, STEEL, .03)
    bx('aperture-back', -1.6, 1.6, .7, 2.4, -2.95, -2.7, CONE)       # recessed dark interior
    # Orange hazard frame: down-pointing chevrons above, slanted bars on the sides and below.
    for i, cx in enumerate([-1.6, -.8, 0, .8, 1.6]):
        chevron(f'hazard-chevron-{i}', cx, 2.45, 2.97, .38, .2, -.1, 0)
    hbars('hazard-jamb-l', -2.1, -1.68, .78, 2.32, 5, .17, .3, a0=-.1, a1=0)
    hbars('hazard-jamb-r', 1.68, 2.1, .78, 2.32, 5, .17, -.3, a0=-.1, a1=0)
    hbars('hazard-sill', -1.5, 1.5, .4, .65, 6, .24, .22, a0=-.1, a1=0)
    # Horizontal ribbed hydraulic cylinder behind the front block.
    cyl('barrel', 'z', (0, cy), 1.4, -8.0, -2.8, 12, FACE)
    for i, z in enumerate([-3.6, -4.5, -5.4, -6.3, -7.2]):
        cyl(f'barrel-rib-{i}', 'z', (0, cy), 1.58, z - .15, z + .15, 12, STEEL)
    cyl('barrel-end-cap', 'z', (0, cy), 1.4, -8.0, -8.4, 12, FACE, r1=.95)
    cyl('barrel-end-boss', 'z', (0, cy), .5, -8.4, -8.4 + .12, 8, STEEL)
    for i, z in enumerate([-4.05, -6.75]):   # saddles between the ribs
        prism(f'barrel-saddle-{i}', [(-1.7, .35), (1.7, .35), (1.0, 1.25), (-1.0, 1.25)], 'z', z - .27, z + .27, DARK)
    # Rear mounting braces.
    for s in (-1, 1):
        x0, x1 = sorted((s * 1.65, s * 1.95))
        prism('rear-brace', [(-8.3, .35), (-6.2, .35), (-8.3, 2.9)], 'x', x0, x1, STEEL)
    bx('rear-footing', -2.0, 2.0, .35, .75, -8.3, -7.6, DARK)
    # Feed pipes down both flanks with flanges, risers and a return to the barrel.
    for s in (-1, 1):
        cyl('feed-pipe', 'z', (s * 1.95, 1.0), .17, -7.9, -2.7, 8, STEEL)
        for z in (-3.1, -7.4):
            cyl('feed-flange', 'z', (s * 1.95, 1.0), .24, z - .1, z + .1, 8, LIGHT)
        cyl('feed-riser', 'y', (s * 1.95, -7.9), .17, 1.0, 3.0, 8, STEEL)
        x0, x1 = sorted((s * 1.95, s * .85))
        cyl('feed-return', 'x', (-7.9, 3.0), .17, x0, x1, 8, STEEL)
        cyl('feed-elbow', 'y', (s * 1.95, -7.9), .25, 2.9, 3.15, 8, LIGHT)
    # Amber warning beacons on the top front corners (steel pedestal, glass, cap).
    for s, side in ((-1, 'l'), (1, 'r')):
        cx = s * 1.8
        cyl('lamp-pedestal', 'y', (cx, -.5), .32, 3.1, 3.2, 8, STEEL)
        cyl('piston-warning-lamp-' + side, 'y', (cx, -.5), .22, 3.2, 3.5, 8, AMBER)
        cyl('lamp-cap', 'y', (cx, -.5), .28, 3.5, 3.6, 8, STEEL)


# ---------------------------------------------------------------------------------------
# 2. piston-head: front face plane z=0, rod back to z=-8.2; translate +Z 0..7.5 to extend
# ---------------------------------------------------------------------------------------
def piston_head():
    cy = 1.55
    bx('ram-block', -1.5, 1.5, .8, 2.3, -1.8, -.06, DARK, .06)
    bx('ram-face', -1.38, 1.38, .92, 2.18, -.07, -.035, STEEL)           # steel plate carrying the bars
    pitch = (2.68 - .18 - .48) / 5                                    # 6 orange bars, 5 black bars between
    for i in range(6):
        xb = -1.34 + i * pitch
        prism(f'ram-hazard-{i}', [(xb, .98), (xb + .18, .98), (xb + .66, 2.12), (xb + .48, 2.12)], 'z', -.035, 0, ORANGE)
        if i < 5:
            xd = xb + pitch / 2
            prism(f'ram-hazard-dark-{i}', [(xd, .98), (xd + .18, .98), (xd + .66, 2.12), (xd + .48, 2.12)], 'z', -.035, 0, CONE)
    bx('ram-crown', -1.1, 1.1, 2.3, 2.4, -1.45, -.65, STEEL)
    for s, side in ((-1, 'l'), (1, 'r')):
        bxs('piston-warning-tip-' + side, s, 1.0, 1.42, 2.3, 2.55, -.62, -.2, AMBER)
    cyl('ram-taper', 'z', (0, cy), .75, -1.7, -2.3, 8, STEEL, r1=.45)
    cyl('ram-rod', 'z', (0, cy), .45, -8.2, -2.2, 8, STEEL)
    cyl('ram-collar-front', 'z', (0, cy), .64, -3.1, -2.7, 8, DARK)
    cyl('ram-collar-rear', 'z', (0, cy), .64, -6.4, -6.0, 8, DARK)
    cyl('ram-ring', 'z', (0, cy), .55, -4.6, -4.4, 8, LIGHT)
    cyl('ram-ring', 'z', (0, cy), .55, -7.6, -7.4, 8, LIGHT)
    bx('guide-sled', -.6, .6, 0, .1, -8.2, -.04, STEEL)
    bx('guide-keel-block', -.4, .4, .05, .85, -1.7, -.1, DARK)
    bx('guide-keel-rod', -.13, .13, .05, 1.15, -8.0, -1.7, DARK)


# ---------------------------------------------------------------------------------------
# 3. furnace-gantry: 32 x 11.5 x 2.4, two blast-furnace pylons carrying a high cross girder
# ---------------------------------------------------------------------------------------
def furnace_gantry():
    GU = 9.2                                  # girder underside; glow slots hang down to 9.02
    for s in (-1, 1):
        cx = s * 14.75
        bxs('pylon-plinth', s, 13.5, 16.0, 0, .8, -1.2, 1.2, STEEL, .08)
        bxs('pylon-housing', s, 13.58, 15.92, .8, 5.0, -1.0, 1.0, DARK, .14)
        for sg in (1, -1):                    # armoured front/back faces with tall hot glow vents
            za, zb = sorted((sg * 1.0, sg * 1.1))
            zc, zd = sorted((sg * 1.1, sg * 1.18))
            bxs('pylon-armour', s, 13.8, 15.7, 1.1, 4.7, za, zb, FACE)
            for x in (14.2, 14.75, 15.3):
                bxs('furnace-glow-vent', s, x - .15, x + .15, 1.5, 4.3, zc, zd, ORANGE)
        # Hazard band under the furnace drum.
        bxs('pylon-band', s, 13.5, 16.0, 5.0, 5.7, -1.08, 1.08, STEEL)
        for lo, hi in ((1.08, 1.17), (-1.17, -1.08)):
            bars = []
            for i in range(5):
                xb = 13.64 + i * .42
                bars.append([(s * xb, 5.1), (s * (xb + .3), 5.1), (s * (xb + .6), 5.6), (s * (xb + .3), 5.6)])
            for pts in bars:
                prism('hazard-band-bar', pts, 'z', lo, hi, ORANGE)
        # Furnace drum, tapering stack, collars, glow bands and flared mouth.
        cyl('furnace-drum', 'y', (cx, 0), 1.15, 5.7, 9.0, 12, FACE)
        cyl('flue-stack', 'y', (cx, 0), 1.15, 9.0, 11.0, 12, FACE, r1=.9)
        cyl('drum-collar', 'y', (cx, 0), 1.2, 6.6, 6.95, 12, STEEL)
        cyl('drum-collar', 'y', (cx, 0), 1.2, 8.55, 8.9, 12, STEEL)
        cyl('furnace-glow-flue', 'y', (cx, 0), .98, 10.1, 10.4, 12, ORANGE)
        cyl('stack-mouth', 'y', (cx, 0), .9, 11.0, 11.5, 12, LIGHT, r1=1.1)
        for sg in (1, -1):                    # lit slot on the drum faces
            za, zb = sorted((sg * 1.09, sg * 1.18))
            bxs('furnace-glow-drum', s, 14.55, 14.95, 7.15, 8.3, za, zb, ORANGE)
        # Pipe cage hugging the drum.
        for dx in (-.95, .95):
            for sg in (1, -1):
                cyl('feed-pipe', 'y', (cx + dx, sg * .95), .2, 5.7, 9.3, 8, STEEL)
                cyl('pipe-clamp', 'y', (cx + dx, sg * .95), .25, 7.3, 7.5, 8, DARK)
        # Heavy knee gusset bracing the girder.
        pts = [(s * 14.5, 7.2), (s * 14.5, GU + .25), (s * 12.0, GU + .25)]
        prism('girder-knee', pts, 'z', -.45, .45, DARK)
    # Deep plate-girder across the 20 m approach (underside 9.2, well above any kart).
    bx('girder-top-flange', -15.0, 15.0, 10.45, 10.7, -1.1, 1.1, STEEL)
    bx('girder-bottom-flange', -15.0, 15.0, GU, GU + .25, -1.1, 1.1, STEEL)
    bx('girder-web', -15.0, 15.0, GU + .25, 10.45, -.45, .45, DARK)
    for x in range(-6, 7, 3):
        for lo, hi in ((.45, .6), (-.6, -.45)):
            bx('girder-stiffener', x - .12, x + .12, GU + .25, 10.45, lo, hi, FACE)
    for lo, hi in ((9.4, 13.4), (-13.4, -9.4)):
        hbars('hazard-girder', lo, hi, GU + .35, 10.35, 6, .5, .45, a0=.45, a1=.52)
        hbars('hazard-girder', lo, hi, GU + .35, 10.35, 6, .5, .45, a0=-.52, a1=-.45)
    # Hanging amber/orange glow slots under the girder.
    for i, x in enumerate([-10.5, -7, -3.5, 0, 3.5, 7, 10.5]):
        bx(f'furnace-glow-slot-{i}', x - 1.0, x + 1.0, 9.02, GU + .02, -.5, .5, ORANGE)
    # Feed pipe along the girder crown between the two stacks.
    cyl('crown-pipe', 'x', (0, 11.0), .28, -13.7, 13.7, 8, STEEL)
    for x in (-12.0, -6.0, 0, 6.0, 12.0):
        bx('crown-pipe-support', x - .25, x + .25, 10.7, 10.8, -.3, .3, DARK)
    for x in (-9.0, -3.0, 3.0, 9.0):
        cyl('crown-pipe-clamp', 'x', (0, 11.0), .38, x - .12, x + .12, 8, LIGHT)


# ---------------------------------------------------------------------------------------
# 4. amp-tunnel-segment: 19 x 8 x 8, tiles every 8 m along z in [-4,4], open lattice roof
# ---------------------------------------------------------------------------------------
def amp_tunnel_segment():
    for s in (-1, 1):
        bxs('tunnel-kerb', s, 8.2, 8.9, 0, .42, -4, 4, STEEL)
        bxs('tunnel-wall', s, 8.5, 9.3, 0, 7.0, -4, 4, DARK)
        bxs('tunnel-pilaster', s, 9.3, 9.5, 0, 7.0, -.25, .25, FACE)
        bxs('tunnel-cornice', s, 7.7, 9.5, 6.4, 7.0, -4, 4, DARK)
        # Vertical glow strips: one mid-tile and two tile-edge halves that merge between segments.
        for i, (za, zb) in enumerate([(-.15, .15), (-4.0, -3.85), (3.85, 4.0)]):
            bxs(f'amp-glow-strip-{i}', s, 8.3, 8.5, .6, 6.1, za, zb, AMBER)
        # Four amplifier cabinets per side with large grilles and speaker cones.
        for zc in (-2.0, 2.0):
            for y0, y1 in ((.5, 3.22), (3.3, 6.02)):
                bxs('amp-cabinet', s, 8.5, 9.3, y0, y1, zc - 1.7, zc + 1.7, DARK)
                bxs('amp-baffle', s, 8.36, 8.5, y0 + .22, y1 - .22, zc - 1.45, zc + 1.45, FACE)
                yc = (y0 + y1) / 2
                cyl('amp-cone', 'x', (zc, yc), 1.0, s * 8.36, s * 8.22, 8, CONE, r1=.62)
                cyl('amp-cap', 'x', (zc, yc), .28, s * 8.22, s * 8.2, 6, LIGHT)
    # Three open lattice ribs across the roof, top at y=8.0, with warm strip lights beneath.
    for i, z in enumerate([-8 / 3, 0, 8 / 3]):
        bx('roof-rib-bottom', -9.5, 9.5, 7.0, 7.22, z - .25, z + .25, STEEL)
        bx('roof-rib-top', -9.5, 9.5, 7.78, 8.0, z - .25, z + .25, STEEL)
        prism('roof-rib-web', zigzag(-9.5, 9.5, 7.22, 7.78, 10, .12), 'z', z - .13, z + .13, LIGHT)
        bx(f'tunnel-light-{i}', -7.6, 7.6, 6.82, 7.0, z - .22, z + .22, WARM)


# ---------------------------------------------------------------------------------------
# 5. amp-tunnel-portal: 19 x 9.8 x 2.4 speaker-stack pillars under a ring-light lintel
# ---------------------------------------------------------------------------------------
def amp_tunnel_portal():
    for s in (-1, 1):
        bxs('pillar-plinth', s, 8.2, 9.5, 0, .4, -1.2, 1.2, STEEL, .05)
        for y0, y1 in ((.4, 2.7), (2.75, 5.05), (5.1, 7.4)):
            yc = (y0 + y1) / 2
            bxs('amp-cabinet', s, 8.36, 9.5, y0, y1, -1.0, 1.0, DARK, .05)
            # Road-facing grille with a large cone (stays outside the clear opening x<8.2).
            bxs('amp-baffle', s, 8.26, 8.36, y0 + .18, y1 - .18, -.9, .9, FACE)
            cyl('amp-cone', 'x', (0, yc), .78, s * 8.26, s * 8.2, 8, CONE, r1=.5)
            # Front and rear grilles with surround + cone (the module is reused as an exit).
            for sg in (1, -1):
                z0, z1 = sorted((sg * 1.0, sg * 1.08))
                bxs('amp-baffle', s, 8.42, 9.48, y0 + .2, y1 - .2, z0, z1, FACE)
                cyl('amp-surround', 'z', (s * 8.95, yc), .5, sg * 1.08, sg * 1.12, 8, STEEL)
                cyl('amp-cone', 'z', (s * 8.95, yc), .4, sg * 1.12, sg * 1.2, 8, CONE, r1=.28)
    bx('lintel', -9.5, 9.5, 7.2, 9.0, -1.1, 1.1, DARK, .1)
    for sg in (1, -1):
        z0, z1 = sorted((sg * 1.1, sg * 1.17))
        bx('lintel-plate', -9.2, 9.2, 7.45, 8.75, z0, z1, FACE)
    for i, x in enumerate([-7.2, -4.8, -2.4, 0, 2.4, 4.8, 7.2]):
        annulus(f'amp-glow-ring-{i}', 'z', (x, 8.1), .52, .3, -1.2, 1.2, 8, AMBER)
    bx('lintel-cap', -9.5, 9.5, 9.0, 9.3, -1.2, 1.2, STEEL, .04)
    # Stepped amp-head crown: tall centre, lower flanks, orange strike inlays on both faces.
    for x, w, top in ((-6.1, 3.6, 9.55), (0, 5.2, 9.8), (6.1, 3.6, 9.55)):
        bx('lintel-crown', x - w / 2, x + w / 2, 9.3, top, -.8, .8, DARK, .06)
        for lo, hi in ((.8, .86), (-.86, -.8)):
            bx('lintel-strike', x - w / 2 + .4, x + w / 2 - .4, top - .22, top - .15, lo, hi, ORANGE)


# ---------------------------------------------------------------------------------------
# 6. maintenance-door: 12.6 x 6.4 x 1.8, clear 6.0 x 4.6 opening, hazard posts, wing walls
# ---------------------------------------------------------------------------------------
def maintenance_door():
    for s in (-1, 1):
        bxs('wing-wall', s, 3.0, 6.3, 0, 3.0, -.55, .55, DARK, .06)
        bxs('wing-cap', s, 3.0, 6.3, 3.0, 3.12, -.62, .62, STEEL, .03)
        bxs('wing-panel', s, 4.3, 6.0, .4, 2.6, .55, .6, FACE)
        bxs('wing-panel', s, 4.3, 6.0, .4, 2.6, -.6, -.55, FACE)
        bxs('wing-rib', s, 4.05, 4.25, .3, 2.9, .55, .62, STEEL)
        u0, u1 = sorted((s * 4.4, s * 5.9))
        hbars('wing-slash', u0, u1, .5, 2.5, 3, .16, s * .7, a0=.6, a1=.65, color=LIGHT)
        bxs('wing-rib', s, 4.05, 4.25, .3, 2.9, -.62, -.55, STEEL)
        bxs('door-post', s, 3.0, 4.0, 0, 4.6, -.84, .84, DARK, .05)
        # Amber hazard bars on the posts (slanted, emissive).
        u0, u1 = sorted((s * 3.1, s * 3.9))
        vbars('door-hazard-post', u0, u1, .2, 4.4, 7, .38, .45 * s, a0=.84, a1=.9)
    bx('door-lintel', -4.6, 4.6, 4.6, 6.4, -.84, .84, DARK, .05)
    hbars('door-hazard-lintel', -4.45, 4.45, 4.68, 5.12, 11, .34, .4, a0=.84, a1=.9, color=AMBER)
    bx('service-plate', -3.4, 3.4, 5.35, 6.2, .84, .86, FACE)
    for i, (xa, xb) in enumerate([(-3.0, -.9), (-.5, .6), (1.0, 2.8)]):
        bx(f'service-bar-{i}', xa, xb, 5.65, 5.9, .86, .9, WHITE)
    bx('service-plate', -3.4, 3.4, 5.35, 6.2, -.86, -.84, FACE)
    for i, (xa, xb) in enumerate([(-3.0, -.9), (-.5, .6), (1.0, 2.8)]):
        bx(f'service-bar-{i}', xa, xb, 5.65, 5.9, -.9, -.86, WHITE)


# ---------------------------------------------------------------------------------------
# 7. maintenance-block: 14 x 7.4 x 22 service building over a clear 6.6 x 5.0 corridor
# ---------------------------------------------------------------------------------------
def maintenance_block():
    for s in (-1, 1):
        bxs('block-wall', s, 3.34, 6.85, 0, 5.0, -10.9, 10.9, DARK, .06)
        for z in (-10.95, 10.95):
            z0, z1 = sorted((z, z - (.1 if z > 0 else -.1)))
            bxs('mouth-frame', s, 3.34, 4.1, 0, 5.0, z0, z1, STEEL)
        # Corridor floor-edge hazard stripe, flush inside the 6.6 m clear width.
        x0, x1 = sorted((s * 3.3, s * 3.34))
        hbars('floor-stripe', -10.4, 10.4, .02, .32, 10, 1.1, .3, axis='x', a0=x0, a1=x1)
        # Service doors on the outer face.
        for z in (-7.5, -1.5, 5.5):
            bxs('service-door-frame', s, 6.85, 6.97, 0, 2.7, z - .95, z + .95, STEEL)
            bxs('service-door', s, 6.97, 7.0, .1, 2.6, z - .8, z + .8, FACE)
        # Ducts and pipes along the outer wall; risers between the doors.
        cyl('side-duct', 'z', (s * 6.65, 3.7), .3, -10.6, 10.6, 8, STEEL)
        cyl('side-pipe', 'z', (s * 6.7, 3.0), .18, -10.6, 10.6, 8, LIGHT)
        for z in (-10.0, -4.5, 2.0, 8.0):
            cyl('duct-clamp', 'z', (s * 6.65, 3.7), .34, z - .12, z + .12, 8, DARK)
        for z in (-4.5, 2.0, 8.5):
            cyl('side-riser', 'y', (s * 6.7, z), .17, 0, 3.0, 8, STEEL)
    bx('block-roof', -7.0, 7.0, 5.0, 6.2, -10.95, 10.95, FACE, .08)
    for lo, hi in ((10.95, 11.0), (-11.0, -10.95)):             # hazard fascia over each corridor mouth
        hbars('fascia-hazard', -6.6, 6.6, 5.2, 5.65, 13, .42, .45, a0=lo, a1=hi)
    # Roof plant: vents, stacks and amber lamps.
    for x, z in ((-4.2, -6.5), (4.2, 5.0)):
        bx('roof-vent', x - 1.0, x + 1.0, 6.2, 6.9, z - 1.0, z + 1.0, DARK)
        bx('roof-vent-hood', x - 1.1, x + 1.1, 6.9, 7.05, z - 1.1, z + 1.1, STEEL)
    for x, z in ((-4.5, 3.5), (4.5, -3.0)):
        cyl('roof-stack', 'y', (x, z), .42, 6.2, 7.4, 8, STEEL)
        cyl('roof-stack-rim', 'y', (x, z), .52, 7.2, 7.4, 8, DARK)
    for i, (x, z) in enumerate([(-6.5, -10.2), (6.5, -10.2), (-6.5, 10.2), (6.5, 10.2)]):
        bx('lamp-post', x - .15, x + .15, 6.2, 6.7, z - .15, z + .15, STEEL)
        bx(f'door-hazard-lamp-{i}', x - .2, x + .2, 6.7, 7.1, z - .2, z + .2, AMBER)


CIRCUIT_A = {
    'piston-housing': piston_housing,
    'piston-head': piston_head,
    'furnace-gantry': furnace_gantry,
    'amp-tunnel-segment': amp_tunnel_segment,
    'amp-tunnel-portal': amp_tunnel_portal,
    'maintenance-door': maintenance_door,
    'maintenance-block': maintenance_block,
}
