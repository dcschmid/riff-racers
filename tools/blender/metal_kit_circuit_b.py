"""Circuit B concert modules: main stage, stage portal, LED screen, spotlight tower, crowd.

All inputs are game metres (x right, y up, z front); `metal_kit_geometry.point` maps them to
Blender Z-up/-Y-front. Every part is a closed solid. Emissive parts carry names matching
`anime_style.EMISSIVE` ('screen-cell-*', 'par-lens-*', 'stage-footlight-*', 'portal-light-*',
'stage-glow-*', 'spot-lens-*', 'stage-chorus-strike-*', 'stage-canopy-amber-*', 'amp-glow-*').
Dark / housing parts must never contain those substrings.
"""
import math
from metal_kit_geometry import *   # bpy, bmesh, math, Vector, palette, point, mesh, box, beam

VIOLET = (.46, .24, 1.0)
CYAN = (.20, .78, 1.0)
WARM = (1.0, .84, .62)
LED_OFF = (.055, .06, .10)
NAVY = (.10, .12, .20)
NAVY2 = (.13, .16, .24)
BRASS = (.74, .52, .16)
CREAM = (.80, .83, .88)

# ---------------------------------------------------------------- generic solids
_ORDER = [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1), (-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]
_FACES = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def V(*a):
    return Vector(a[0] if len(a) == 1 else a)


def _tag(obj, response):
    if response is not None:
        obj['surface_response'] = response
    return obj


def hexa(name, corners, color, bevel=0, response=None):
    """Arbitrary convex hexahedron; corners in the same order as box()."""
    return _tag(mesh(name, [point(c) for c in corners], _FACES, color, bevel), response)


def _sz(s):
    return (s, s) if isinstance(s, (int, float)) else tuple(s)


def frustum(name, c0, c1, s0, s1=None, up=None, color=STEEL, bevel=0, response=None):
    """Rectangular frustum between two centres; s0/s1 = (width, height) or a single number."""
    c0, c1 = V(c0), V(c1)
    s0 = _sz(s0)
    s1 = s0 if s1 is None else _sz(s1)
    ax = (c1 - c0).normalized()
    hint = V(0, 1, 0) if up is None and abs(ax.y) < .9 else (V(0, 0, 1) if up is None else V(up))
    u = hint - ax * hint.dot(ax)
    if u.length < 1e-5:
        u = V(1, 0, 0) - ax * ax.x
    u.normalize()
    r = ax.cross(u).normalized()
    corners = []
    for a, b, c in _ORDER:
        centre, s = (c0, s0) if c < 0 else (c1, s1)
        corners.append(centre + r * (a * s[0] / 2) + u * (b * s[1] / 2))
    return hexa(name, corners, color, bevel, response)


def strut(name, a, b, w, color=STEEL, up=None, h=None):
    return frustum(name, a, b, (w, h or w), None, up, color)


def tube(name, a, b, r0, r1=None, sides=6, color=STEEL, phase=0.0, response=None):
    r1 = r0 if r1 is None else r1
    A, B = point(a), point(b)
    q = (B - A).to_track_quat('Z', 'Y')
    verts = [p + q @ Vector((r * math.cos(phase + i * math.tau / sides), r * math.sin(phase + i * math.tau / sides), 0))
             for p, r in ((A, r0), (B, r1)) for i in range(sides)]
    faces = [tuple(reversed(range(sides))), tuple(range(sides, 2 * sides))]
    faces += [(i, (i + 1) % sides, (i + 1) % sides + sides, i + sides) for i in range(sides)]
    return _tag(mesh(name, verts, faces, color), response)


def drum(name, centre, axis, radius, length, sides=8, color=STEEL, response=None, radius2=None):
    """Cylinder centred on `centre`, oriented along `axis`."""
    c, d = V(centre), V(axis).normalized()
    return tube(name, c - d * length / 2, c + d * length / 2, radius, radius2, sides, color, 0, response)


def _prism(name, pa, pb, color, bevel=0):
    n = len(pa)
    verts = [point(p) for p in pa] + [point(p) for p in pb]
    faces = [tuple(reversed(range(n))), tuple(range(n, 2 * n))]
    faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
    return mesh(name, verts, faces, color, bevel)


def prism_z(name, pts, z0, z1, color, bevel=0):      # pts (x, y), extruded along z
    return _prism(name, [(x, y, z0) for x, y in pts], [(x, y, z1) for x, y in pts], color, bevel)


def prism_y(name, pts, y0, y1, color, bevel=0):      # pts (x, z), extruded along y
    return _prism(name, [(x, y0, z) for x, z in pts], [(x, y1, z) for x, z in pts], color, bevel)


def prism_x(name, pts, x0, x1, color, bevel=0):      # pts (z, y), extruded along x
    return _prism(name, [(x0, y, z) for z, y in pts], [(x1, y, z) for z, y in pts], color, bevel)


def loft(name, rings, color, bevel=0):
    """Closed shell through a list of equally sized rings of game-space points."""
    n = len(rings[0])
    verts = [point(p) for ring in rings for p in ring]
    faces = [tuple(reversed(range(n))), tuple(range((len(rings) - 1) * n, len(rings) * n))]
    for k in range(len(rings) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            faces.append((a, b, b + n, a + n))
    return mesh(name, verts, faces, color, bevel)


def lerp(a, b, t):
    return a + (b - a) * t


def xz_truss(prefix, x0, x1, ylow, yhigh, z, bays, chord=.07, web=.045, depth=0.0,
             cc=LIGHT, wc=STEEL, rear=True):
    """Box/flat truss along x: top/bottom chords and a zig-zag web on the z faces."""
    zs = [z + depth / 2, z - depth / 2] if depth else [z]
    for zz in zs:
        for y in (ylow, yhigh):
            strut(prefix + '-chord', (x0, y, zz), (x1, y, zz), chord * 2, cc, up=(0, 1, 0))
    for zz in (zs if rear else zs[:1]):
        for i in range(bays):
            xa = lerp(x0, x1, i / bays)
            xb = lerp(x0, x1, (i + 1) / bays)
            a, b = ((ylow, yhigh) if i % 2 == 0 else (yhigh, ylow))
            tube(prefix + '-web', (xa, a, zz), (xb, b, zz), web, None, 3, wc)


def par_can(prefix, n, x, y, z, pitch_deg, lens, size=.44, length=.5, can=DARK, rim=True):
    """Par can pointing +Z, pitched down; tapered housing + emissive lens (`prefix`-N)."""
    p = math.radians(pitch_deg)
    d = V(0, -math.sin(p), math.cos(p))
    c = V(x, y, z)
    frustum('par-can', c - d * length * .5, c + d * length * .5, size * .66, size, None, can)
    front = length * .5
    if rim:
        frustum('par-rim', c + d * front, c + d * (front + .05), size * 1.12, None, None, STEEL)
        front += .04
    frustum('%s-%d' % (prefix, n), c + d * front, c + d * (front + .04), size * .84, None, None, lens)


def cab_box(name, hinge, u, n, x, w, h, depth, color, bevel=0):
    """Speaker cabinet hanging from front-top `hinge`; u = face 'up' direction, n = face normal."""
    H = V(hinge)
    corners = []
    for a, b, c in _ORDER:
        corners.append(H + V(x + a * w / 2, 0, 0) + (u * 0 if b > 0 else -u * h) + (n * 0 if c > 0 else -n * depth))
    return hexa(name, corners, color, bevel)


def line_array(xc, y_top, z_front, count, w, h, depth, splay_deg, prefix='array', accent=True):
    """J-shaped line array hung from y_top: top cabinet straight, lower ones tilt down."""
    hinge = V(0, y_top, z_front)
    for i in range(count):
        phi = math.radians(i * splay_deg)
        u = V(0, math.cos(phi), math.sin(phi))
        n = V(0, -math.sin(phi), math.cos(phi))
        cab_box(prefix + '-cab', hinge, u, n, xc, w, h, depth, DARK)
        grille_h = hinge + n * .04 - u * .07
        cab_box(prefix + '-grille', grille_h, u, n, xc, w - .22, h - .14, .08, FACE)
        if accent:
            cab_box('cab-accent', hinge + n * .045 - u * (h * .5 - .03), u, n, xc, w - .22, .06, .05, ORANGE)
        hinge = hinge - u * h


def led_grid(prefix, x0, y0, z, cols, rows, cw, ch, pattern, depth=.12, gap=.1):
    """`pattern(col, row)` (row 0 = bottom) returns a palette colour name or None for a dark cell."""
    palette = {'violet': VIOLET, 'amber': AMBER, 'cyan': CYAN, 'magenta': MAGENTA}
    n = 0
    for r in range(rows):
        for c in range(cols):
            colour = pattern(c, r)
            centre = (x0 + (c + .5) * cw, y0 + (r + .5) * ch, z + depth / 2)
            size = (cw - gap, ch - gap, depth)
            if colour:
                box('screen-cell-%s-%d' % (colour, n), centre, size, palette[colour])
            else:
                box('led-off-%d' % n, centre, size, LED_OFF)
            n += 1


# ================================================================ 4. spotlight-tower
def lamp_head(k, px, py, pz, yaw_deg, pitch_deg, lens):
    yaw, pit = math.radians(yaw_deg), math.radians(pitch_deg)
    d = V(math.sin(yaw) * math.cos(pit), math.sin(pit), math.cos(yaw) * math.cos(pit))
    c = V(px, py, pz)
    frustum('spot-housing', c - d * .50, c + d * .40, .56, .84, (0, 1, 0), DARK)
    frustum('spot-rim', c + d * .38, c + d * .49, .94, None, (0, 1, 0), STEEL)
    frustum('spot-lens-%d' % k, c + d * .48, c + d * .55, .74, None, (0, 1, 0), lens)
    box('spot-yoke-base', (px, py - .54, pz), (.84, .10, .40), STEEL)
    for s in (-1, 1):
        strut('spot-yoke-arm', (px + s * .50, py - .50, pz), (px + s * .50, py + .06, pz), .09, STEEL)


def spotlight_tower():
    box('tower-plinth', (0, .2, 0), (2.6, .4, 2.6), STEEL, .05)
    box('tower-step', (0, .5, 0), (1.9, .2, 1.9), DARK)
    levels = [.6, 2.3, 4.0, 5.7, 7.4, 9.0]
    y0, y1, h0, h1 = levels[0], levels[-1], .95, .50

    def hw(y):
        return lerp(h0, h1, (y - y0) / (y1 - y0))
    corners = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sz in corners:
        frustum('tower-chord', (sx * h0, y0, sz * h0), (sx * h1, y1, sz * h1), .20, .15, (0, 0, 1), STEEL)
    for k in (0, 2, 4, 5):
        h = hw(levels[k])
        for i in range(4):
            (ax, az), (bx, bz) = corners[i], corners[(i + 1) % 4]
            tube('tower-ring', (ax * h, levels[k], az * h), (bx * h, levels[k], bz * h), .05, None, 3, LIGHT)
    for k in range(5):
        for i in range(4):
            (ax, az), (bx, bz) = corners[i], corners[(i + 1) % 4]
            ha, hb = hw(levels[k]), hw(levels[k + 1])
            a, b = ((ha, hb) if (i + k) % 2 == 0 else (hb, ha))
            ya, yb = ((levels[k], levels[k + 1]) if (i + k) % 2 == 0 else (levels[k + 1], levels[k]))
            tube('tower-brace', (ax * a, ya, az * a), (bx * b, yb, bz * b), .05, None, 3, STEEL)
    # service platform with rail
    box('tower-platform', (0, 9.08, 0), (2.4, .16, 2.4), STEEL, .03)
    for sx, sz in corners:
        strut('tower-rail-post', (sx * 1.1, 9.16, sz * 1.1), (sx * 1.1, 9.82, sz * 1.1), .07, LIGHT)
    for i in range(4):
        (ax, az), (bx, bz) = corners[i], corners[(i + 1) % 4]
        tube('tower-rail', (ax * 1.1, 9.82, az * 1.1), (bx * 1.1, 9.82, bz * 1.1), .04, None, 3, LIGHT)
    # lamp cluster: rear pair raised on pedestals, all aimed forward/up
    for k, (px, py, pz, yaw, pit, lens) in enumerate([
            (-.6, 9.86, .22, -7, 28, WARM), (.6, 9.86, .22, 7, 28, CYAN),
            (-.6, 10.22, -.62, -4, 40, VIOLET), (.6, 10.22, -.62, 4, 40, WARM)]):
        lamp_head(k, px, py, pz, yaw, pit, lens)
        strut('spot-pedestal', (px, 9.16, pz), (px, py - .54, pz), .30, DARK)
    tube('tower-mast', (0, 9.16, -.05), (0, 11.0, -.05), .035, None, 3, LIGHT)


# ================================================================ 3. led-screen
def led_screen():
    # --- screen field: 8 x 4 cells, 12.0 x 6.4 m, bottom at y = 1.6 (rows 0 = bottom)
    chevron = {          # bold peak: amber crown, magenta band, cyan flecks, dark negative corners
        3: '..VAAV..',
        2: '.VAAAAV.',
        1: 'VCVMMVCV',
        0: 'VVCVVCVV',
    }
    col = {'.': None, 'V': 'violet', 'A': 'amber', 'C': 'cyan', 'M': 'magenta'}
    box('screen-backing', (0, 4.8, .12), (12.2, 6.6, .10), DARK)
    led_grid('screen', -6.0, 1.6, .17, 8, 4, 1.5, 1.6, lambda c, r: col[chevron[r][c]], depth=.14, gap=.1)
    # --- truss frame around the field (depth z -0.30 .. +0.42)
    zc, zd = .06, .72
    box('frame-top', (0, 8.175, zc), (13.0, .35, zd), DARK, .04)
    box('frame-top-cap', (0, 8.375, zc), (13.0, .05, zd + .06), STEEL)
    box('frame-bottom', (0, 1.38, zc), (13.0, .46, zd), DARK, .04)
    for s in (-1, 1):
        box('frame-side', (s * 6.25, 4.8, zc), (.5, 6.9, zd), DARK, .04)
        box('frame-lip', (s * 5.98, 4.8, .41), (.06, 6.45, .05), STEEL)
    box('frame-lip', (0, 7.99, .41), (12.0, .06, .05), STEEL)
    box('frame-lip', (0, 1.61, .41), (12.0, .06, .05), STEEL)
    for s in (-1, 1):                                # orange corner accents (non-emissive paint)
        for yy in (1.38, 8.17):
            box('frame-accent', (s * 6.25, yy, .40), (.46, .18, .06), ORANGE)
    # --- back lattice on plane z = -0.30
    zb = -.30
    for y in (1.6, 4.8, 8.0):
        strut('back-rail', (-6.25, y, zb), (6.25, y, zb), .10, LIGHT)
    for i in range(0, 9, 2):
        x = -6.0 + i * 1.5
        strut('back-stud', (x, 1.4, zb), (x, 8.2, zb), .09, STEEL)
    for r in range(0, 4, 2):
        for c in range(8):
            xa, xb = -6.0 + c * 1.5, -6.0 + (c + 1) * 1.5
            ya, yb = 1.6 + r * 1.6, 1.6 + (r + 2) * 1.6
            a, b = ((ya, yb) if (r + c) % 2 == 0 else (yb, ya))
            tube('back-web', (xa, a, zb), (xb, b, zb), .045, None, 3, STEEL)
    # --- legs, feet and back brace
    for s in (-1, 1):
        x = s * 4.6
        box('screen-foot', (x, .13, 0), (1.7, .26, 1.8), STEEL, .05)
        box('leg-column', (x, 4.1, -.55), (.5, 7.7, .5), DARK, .04)
        box('leg-collar', (x, 7.78, -.40), (.62, .5, .78), STEEL)
        box('leg-base', (x, .52, -.55), (.8, .5, .7), STEEL)
        strut('leg-rake', (x, .3, -.80), (x, 4.6, -.58), .20, LIGHT)
        strut('leg-rake-fwd', (x, .3, .70), (x, 1.2, .15), .16, STEEL)
    # front base truss riser under the screen (visible from the road)
    xz_truss('base-truss', -5.5, 5.5, .42, 1.06, .12, 10, chord=.07, web=.05, depth=.30, rear=False)
    strut('back-brace-a', (-4.6, .9, -.55), (4.6, 6.4, -.55), .16, LIGHT)
    strut('back-brace-b', (4.6, .9, -.55), (-4.6, 6.4, -.55), .16, LIGHT)
    strut('back-brace-h', (-4.6, 3.6, -.55), (4.6, 3.6, -.55), .20, STEEL)
    # top tie from legs to frame
    for s in (-1, 1):
        strut('frame-tie', (s * 4.6, 7.9, -.50), (s * 4.6, 8.1, .0), .22, STEEL)


# ================================================================ 2. stage-portal
def portal_tower(s):
    xc = 14.5 * s
    box('tower-plinth', (xc, .25, 0), (3.0, .5, 3.0), STEEL, .06)
    box('tower-skirt', (xc, .62, -.05), (2.84, .24, 2.7), DARK)
    zf, zr, px = .72, -1.15, 1.34
    # four corner posts
    for sx in (-1, 1):
        for z in (zf, zr):
            strut('tower-post', (xc + sx * px, .74, z), (xc + sx * px, 10.9, z), .27, STEEL, up=(0, 0, 1))
    levels = [.74, 3.4, 6.1, 8.8, 10.9]
    for k, y in enumerate(levels):
        for sx in (-1, 1):
            tube('tower-ring', (xc + sx * px, y, zf), (xc + sx * px, y, zr), .05, None, 3, LIGHT)
        tube('tower-ring', (xc - px, y, zr), (xc + px, y, zr), .05, None, 3, LIGHT)
    for k in range(4):
        ya, yb = levels[k], levels[k + 1]
        for sx in (-1, 1):                               # side faces
            a, b = (zf, zr) if k % 2 == 0 else (zr, zf)
            tube('tower-brace', (xc + sx * px, ya, a), (xc + sx * px, yb, b), .05, None, 3, STEEL)
        a, b = (-px, px) if k % 2 == 0 else (px, -px)    # back face
        tube('tower-brace', (xc + a, ya, zr), (xc + b, yb, zr), .05, None, 3, STEEL)
    # ground subs then the J-shaped line array on the front
    for i in range(2):
        y = .74 + i * 1.32
        cab_box('sub-cab', (0, y + 1.30, 1.35), V(0, 1, 0), V(0, 0, 1), xc, 2.40, 1.30, 1.15, DARK)
        cab_box('sub-grille', (0, y + 1.23, 1.39), V(0, 1, 0), V(0, 0, 1), xc, 2.18, 1.14, .08, FACE)
        cab_box('cab-accent', (0, y + 1.05, 1.40), V(0, 1, 0), V(0, 0, 1), xc, 2.18, .07, .05, ORANGE)
    line_array(xc, 10.72, 1.35, 8, 2.40, .92, 1.0, 1.7, 'array')
    # rigging bar above the array and the tower cap (girder lands on it)
    box('array-rig', (xc, 10.84, .75), (2.5, .16, .9), STEEL)
    box('tower-cap', (xc, 12.15, -.20), (3.0, 2.5, 2.4), DARK, .07)
    box('tower-cap-top', (xc, 13.41, -.20), (3.0, .12, 2.4), STEEL)
    for dx in (-1.1, 1.1):
        box('cab-accent', (xc + dx, 12.15, 1.0), (.2, 1.9, .06), ORANGE)
    for i in range(4):                                 # status lamps on the tower face
        box('portal-light-cap-%d-%d' % (s > 0, i), (xc, 11.62 + i * .36, 1.0), (.9, .22, .06), AMBER if i % 2 else WARM)
    box('tower-cap-band', (xc, 11.24, -.20), (3.0, .12, 2.4), STEEL)


def stage_portal():
    for s in (-1, 1):
        portal_tower(s)
    # cross girder y 11.6 .. 13.4, landing inside both tower caps
    x0, x1 = -13.9, 13.9
    for z in (-.45, .45):
        for y in (11.7, 13.3):
            strut('girder-chord', (x0, y, z), (x1, y, z), .2, LIGHT, up=(0, 1, 0))
    for z in (-.45, .45):
        n = 16
        for i in range(n):
            xa, xb = lerp(-13.05, 13.05, i / n), lerp(-13.05, 13.05, (i + 1) / n)
            a, b = (11.7, 13.3) if i % 2 == 0 else (13.3, 11.7)
            tube('girder-web', (xa, a, z), (xb, b, z), .06, None, 3, STEEL)
    # pars on the girder: hanging row under the front chord, staggered row on the face
    n = 0
    for k in range(6):
        for sx in (-1, 1):
            par_can('portal-light', n, sx * (3.9 + 1.7 * k), 11.52, .68, 25,
                    WARM if (k + (sx > 0)) % 2 == 0 else AMBER, size=.50, rim=False)
            n += 1
    for k in range(5):
        for sx in (-1, 1):
            par_can('portal-light', n, sx * (4.75 + 1.7 * k), 12.55, .78, 12,
                    [VIOLET, CYAN, WARM][(k + (sx > 0)) % 3], size=.46, rim=False)
            n += 1
    # centre plate with orange waveform crown
    plate = [(-3.3, 12.5), (-2.6, 13.35), (2.6, 13.35), (3.3, 12.5), (2.6, 11.65), (-2.6, 11.65)]
    prism_z('plate-back', plate, .46, .74, DARK, .05)
    inner = [(-2.95, 12.5), (-2.4, 13.12), (2.4, 13.12), (2.95, 12.5), (2.4, 11.88), (-2.4, 11.88)]
    prism_z('plate-face', inner, .74, .82, NAVY2)
    centre = [(0, 12.98), (.42, 12.08), (.85, 12.9), (1.3, 12.2), (1.75, 12.5), (2.45, 12.5)]
    centre = [(-x, y) for x, y in reversed(centre[1:])] + centre
    top = [(x, y + .11) for x, y in centre]
    bot = [(x, y - .11) for x, y in reversed(centre)]
    prism_z('stage-glow-wave', top + bot, .82, .94, ORANGE)
    box('plate-base', (0, 13.46, 0), (4.8, .12, .8), STEEL)
    for i, (x, h) in enumerate([(-1.8, .30), (-.9, .40), (0, .48), (.9, .40), (1.8, .30)]):
        prism_z('stage-glow-crown-%d' % i, [(x - .27, 13.52), (x + .27, 13.52), (x + .09, 13.52 + h), (x - .09, 13.52 + h)],
                -.18, .18, ORANGE)


# ================================================================ 5. crowd-silhouettes
SKIN = [(.55, .37, .25), (.74, .54, .40), (.40, .26, .18), (.83, .64, .50)]
HAIR = {'black': (.04, .04, .05), 'brown': (.17, .10, .06), 'blond': (.62, .47, .22), 'ginger': (.52, .20, .08),
        'violet': (.30, .15, .52), 'magenta': (.52, .08, .32)}
SHIRT = {'navy': (.09, .12, .22), 'char': (.16, .17, .20), 'burg': (.34, .07, .12), 'plum': (.20, .12, .32),
         'teal': (.08, .19, .23), 'rust': (.48, .22, .09), 'ochre': (.56, .36, .11), 'orange': (.68, .25, .07)}
PANTS = [(.08, .10, .17), (.06, .06, .08), (.15, .16, .19)]
CAPS = {'c-char': (.16, .17, .20), 'c-burg': (.34, .07, .12), 'c-orange': (.68, .25, .07), 'c-navy': (.09, .12, .22)}
HAIR.update(CAPS)

# (hair style, hair/cap colour, shirt, skin, pose)
CROWD_ROWS = [
    # front row: full bodies, 10 people, z = +1.45
    (10, -3.463, .7697, 1.475, (1.62, 1.74), True, [
        ('long', 'black', 'navy', 1, 'both'), ('cap', 'c-char', 'char', 0, 'right'),
        ('short', 'brown', 'burg', 2, 'down'), ('mohawk', 'violet', 'rust', 3, 'horns'),
        ('long', 'blond', 'teal', 0, 'high'), ('beanie', 'c-burg', 'navy', 1, 'pump'),
        ('short', 'black', 'char', 2, 'down'), ('long', 'ginger', 'plum', 3, 'left'),
        ('cap', 'c-navy', 'burg', 0, 'both'), ('short', 'black', 'navy', 1, 'right')]),
    # middle row
    (9, -3.10, .775, -.02, (1.70, 1.80), False, [
        ('long', 'brown', 'char', 2, 'high'), ('mohawk', 'magenta', 'navy', 1, 'horns'),
        ('cap', 'c-orange', 'burg', 0, 'both'), ('short', 'black', 'plum', 3, 'pump'),
        ('long', 'black', 'orange', 2, 'right'), ('beanie', 'c-char', 'navy', 0, 'high'),
        ('short', 'blond', 'char', 1, 'both'), ('long', 'brown', 'teal', 2, 'left'),
        ('mohawk', 'ginger', 'burg', 3, 'horns')]),
    # back row (tallest, flag bearers at #1 and #7)
    (9, -3.40, .85, -1.589, (1.78, 1.88), False, [
        ('short', 'black', 'navy', 1, 'high'), ('long', 'black', 'ochre', 0, 'right'),
        ('beanie', 'c-burg', 'char', 2, 'pump'), ('long', 'ginger', 'navy', 3, 'high'),
        ('short', 'brown', 'plum', 1, 'both'), ('beanie', 'c-navy', 'char', 0, 'both'),
        ('mohawk', 'violet', 'burg', 2, 'horns'), ('long', 'blond', 'navy', 1, 'left'),
        ('beanie', 'c-burg', 'teal', 3, 'both')])]


def crowd_person(k, x, z, ht, shirt, pants, skin, hair, style, pose, full):
    y_hip, y_sh = .50 * ht, .79 * ht
    if full:
        strut('crowd-legs-%d' % k, (x, 0, z), (x, y_hip + .03, z), .36, pants, up=(0, 0, 1), h=.24)
        frustum('crowd-torso-%d' % k, (x, y_hip, z), (x, y_sh, z), (.38, .25), (.52, .28), (0, 0, 1), shirt)
    else:
        frustum('crowd-torso-%d' % k, (x, 0, z), (x, y_sh, z), (.40, .27), (.52, .28), (0, 0, 1), shirt)
    head_y0, head_y1 = y_sh - .03, ht - .02
    from roster_figures import crowd_head
    crowd_head('crowd-head-%d'%k,x,z,head_y0,head_y1,skin)
    top = head_y1
    if style == 'long':
        frustum('crowd-hair-top-%d' % k, (x, top - .07, z), (x, top + .06, z), (.31, .30), None, (0, 0, 1), hair, response=.25)
        frustum('crowd-hair-back-%d' % k, (x, top - .02, z - .15), (x, y_sh - .14, z - .17), (.32, .09), (.37, .10), (0, 0, 1), hair, response=.25)
    elif style == 'mohawk':
        frustum('crowd-mohawk-%d' % k, (x, top - .05, z), (x, top + .19, z), (.07, .30), (.04, .17), (0, 0, 1), hair, response=.25)
    elif style == 'cap':
        frustum('crowd-cap-%d' % k, (x, top - .07, z), (x, top + .07, z), (.31, .31), (.28, .28), (0, 0, 1), hair)
        box('crowd-cap-brim-%d' % k, (x, top - .02, z + .20), (.27, .035, .17), hair)
    elif style == 'beanie':
        frustum('crowd-beanie-%d' % k, (x, top - .09, z), (x, top + .13, z), (.31, .31), (.24, .24), (0, 0, 1), hair)
    else:
        crowd_head('crowd-hair-top-%d'%k,x,z,top-.07,top+.06,hair,True)
    down = (.33, -.52, .02)
    up1, up2, hi, pump = (.47, .60, .06), (.46, .58, .05), (.24, .70, .02), (.46, .20, .20)
    arms = {'down': [(-1, down), (1, down)], 'right': [(-1, down), (1, up1)], 'left': [(-1, up1), (1, down)],
            'both': [(-1, up2), (1, up2)], 'high': [(-1, hi), (1, hi)], 'horns': [(-1, down), (1, up1)],
            'pump': [(-1, pump), (1, pump)]}[pose]
    hands = {}
    for i, (side, (dx, dy, dz)) in enumerate(arms):
        if not full and (dx, dy, dz) == down:
            continue                                   # lower body hidden by the row in front
        sh = (x + side * .27, y_sh - .05, z)
        hand = (x + side * dx, y_sh + dy, z + dz)
        hands[side] = hand
        frustum('crowd-arm-%d-%d' % (k, i), sh, hand, (.12, .12), (.15, .15), (0, 0, 1), shirt)
        if pose == 'horns' and side == 1:
            for j, off in enumerate((-.06, .06)):
                tube('crowd-horn-%d-%d' % (k, j), (hand[0] + off, hand[1] + .05, hand[2]),
                     (hand[0] + off * 1.9, hand[1] + .22, hand[2] + .02), .028, .012, 3, skin, response=.625)
    return hands


def crowd_silhouettes():
    import random
    rng = random.Random(1137)
    k = 0
    flag_hands = {}
    for ri, (count, x0, dx, z, hr, full, people) in enumerate(CROWD_ROWS):
        for i, (style, hair, shirt, skin, pose) in enumerate(people):
            x = x0 + i * dx + rng.uniform(-.03, .03)
            zz = z + rng.uniform(-.04, .04)
            ht = rng.uniform(*hr)
            hands = crowd_person(k, x, zz, ht, SHIRT[shirt], PANTS[k % len(PANTS)], SKIN[skin], HAIR[hair], style, pose, full)
            if ri == 2 and i in (1, 7):
                flag_hands[i] = hands[1 if i == 1 else -1]
            k += 1
    # two abstract banners on poles held in raised fists: burgundy / violet with cream and orange bars
    for j, (i, flip, field, bar) in enumerate([(1, -1, (.40, .07, .12), CREAM), (7, 1, (.20, .11, .38), (.74, .27, .07))]):
        hx, hy, hz = flag_hands[i]
        tube('flag-pole-%d' % j, (hx, hy - .50, hz), (hx, 2.30, hz), .03, None, 3, LIGHT)
        w, top, h = 1.15, 2.27, .46
        pts = [(hx, top), (hx + flip * w, top), (hx + flip * (w - .22), top - h / 2), (hx + flip * w, top - h), (hx, top - h)]
        prism_z('flag-banner-%d' % j, pts, hz - .025, hz + .025, field)
        bars = [(hx + flip * .20, top - .04), (hx + flip * .52, top - .04), (hx + flip * .40, top - h + .04), (hx + flip * .08, top - h + .04)]
        prism_z('flag-stripe-%d' % j, bars, hz - .035, hz + .035, bar)


# ================================================================ 1. main-stage
DECK_TOP = 1.66          # deck surface height
# front-ring roof height by |x|; the roof rises toward the back by ROOF_RISE(z)
ROOF_NODES = [(0, 14.9), (2.5, 14.78), (5, 14.52), (8, 14.12), (11, 13.76), (14, 13.5), (17, 13.32)]
ROOF_RINGS = [(6.6, 0.0, 13.0), (1.0, .25, 13.15), (-5.0, .5, 13.35), (-11.0, .65, 13.55)]   # z, rise, underside y


def roof_top(x, z):
    ax = abs(x)
    for (x0, y0), (x1, y1) in zip(ROOF_NODES, ROOF_NODES[1:]):
        if ax <= x1:
            base = lerp(y0, y1, (ax - x0) / (x1 - x0))
            break
    else:
        base = ROOF_NODES[-1][1]
    for (za, ra, _), (zb, rb, _) in zip(ROOF_RINGS, ROOF_RINGS[1:]):
        if zb <= z <= za:
            return base + lerp(ra, rb, (za - z) / (za - zb))
    return base + ROOF_RINGS[-1][1]


def stage_deck():
    box('deck-core', (0, .8, -1.8), (33.6, 1.6, 17.6), DARK)
    box('deck-top', (0, 1.63, -1.8), (33.8, .06, 17.8), FACE)
    box('deck-trim', (0, 1.42, 7.1), (33.8, .30, .14), STEEL)
    for i in range(17):
        box('deck-rib', (-16 + 2 * i, .72, 7.06), (.3, 1.1, .10), STEEL)
    for i in range(16):                                  # warm-white footlights between the ribs
        box('stage-footlight-%d' % i, (-15 + 2 * i, 1.0, 7.1), (1.2, .16, .10), WARM)


def stage_backdrop():
    top, bot = 12.1, 4.2                                 # LED bezel envelope
    box('backdrop', (0, 7.13, -9.9), (26, 11.06, 1.0), NAVY)                # y 1.6 .. 12.66
    box('backdrop-cap', (0, 12.74, -9.9), (26.4, .16, 1.2), STEEL)
    box('led-backing', (0, (top + bot) / 2, -9.35), (18.6, top - bot - .1, .10), DARK)
    box('led-bezel-top', (0, top, -9.25), (18.9, .30, .30), STEEL)
    box('led-bezel-bottom', (0, bot, -9.25), (18.9, .30, .30), STEEL)
    for s in (-1, 1):
        box('led-bezel-side', (s * 9.45, (top + bot) / 2, -9.25), (.30, top - bot + .3, .30), STEEL)

    def chevron(c, r):                                   # nested rising chevrons about the centre line
        d = int(abs(c - 5.5) - .5)
        v = (d + r) % 4
        return 'amber' if v == 0 else 'violet' if v == 1 else None
    led_grid('main', -9.0, 4.35, -9.30, 12, 5, 1.5, 1.5, chevron, depth=.12, gap=.10)
    for s in (-1, 1):                                    # narrow side strips
        box('led-side-backing', (s * 11.25, (top + bot) / 2, -9.35), (3.0, top - bot - .1, .10), DARK)
        led_grid('side%d' % (s > 0), 9.85 if s > 0 else -12.65, 4.35, -9.30, 2, 5, 1.4, 1.5,
                 lambda c, r: ('violet', 'amber', None)[(r + c) % 3], depth=.12, gap=.10)
    for i in range(11):                                  # warm light bar between the screen and the roof
        box('stage-light-wall-%d' % i, (-10 + 2 * i, 12.42, -9.3), (1.3, .20, .08), WARM)
    for i in range(9):                                   # skirt panels below the screen
        box('wall-skirt', (-9.6 + 2.4 * i, 3.0, -9.33), (2.1, 2.1, .08), FACE)
    for s in (-1, 1):
        box('wall-rib', (s * 12.7, 7.1, -9.3), (.4, 10.9, .2), STEEL)
    for i in range(9):                                   # rear face: ribs and a hazard-orange band
        box('wall-rear-rib', (-12 + 3 * i, 7.1, -10.5), (.5, 10.8, .16), STEEL)
    box('wall-rear-band', (0, 4.0, -10.45), (26, .3, .1), ORANGE)


def stage_wings():
    for s in (-1, 1):
        plan = [(s * 13.0, -9.4), (s * 13.0, -8.5), (s * 15.4, -1.8), (s * 15.4, -2.7)]
        big = [(s * 12.97, -9.43), (s * 12.97, -8.47), (s * 15.43, -1.77), (s * 15.43, -2.73)]
        if s < 0:
            plan, big = plan[::-1], big[::-1]
        prism_y('wing-panel', plan, DECK_TOP, 11.6, NAVY)
        prism_y('wing-cap', big, 11.6, 11.78, STEEL)
        for y in (3.6, 6.4, 9.2):
            prism_y('wing-band', big, y, y + .22, ORANGE)


def stage_roof():
    xs = [-17, -14, -11, -8, -5, -2.5, 0, 2.5, 5, 8, 11, 14, 17]
    rings = []
    for z, _, ybot in ROOF_RINGS:
        rings.append([(x, roof_top(x, z), z) for x in xs] + [(17, ybot, z), (-17, ybot, z)])
    loft('canopy-roof', rings, NAVY2)
    front = rings[0]
    for a, b in zip(front[:12], front[1:13]):            # light edge line along the front arch
        frustum('canopy-edge', (a[0], a[1] + .05, 6.64), (b[0], b[1] + .05, 6.64), (.18, .18), None, (0, 0, 1), LIGHT)
    box('canopy-trim', (0, 12.96, 6.66), (34.0, .10, .12), LIGHT)
    for i in range(13):                                  # warm amber light strip and fascia dividers
        box('stage-canopy-amber-%d' % i, (-15.6 + 2.6 * i, 13.2, 6.66), (1.9, .18, .08), AMBER)
    for i in range(14):
        x = -16.9 + 2.6 * i
        top = roof_top(x, 6.6)
        box('canopy-divider', (x, (top + 13.0) / 2, 6.66), (.14, top - 13.0, .1), STEEL)
    for x in (-12, -6, 0, 6, 12):                        # panel ribs over the top surface
        a, b = roof_top(x, 6.4) + .05, roof_top(x, -10.8) + .05
        frustum('canopy-rib', (x, a, 6.4), (x, b, -10.8), (.22, .12), None, (0, 1, 0), STEEL)


def mast(x, z, y1, braced_faces=4, bays=4, w=1.0, y0=DECK_TOP):
    hw = (w - .17) / 2
    box('mast-foot', (x, y0 + .1, z), (w + .2, .2, w + .2), STEEL)
    pts = [(-hw, -hw), (hw, -hw), (hw, hw), (-hw, hw)]
    for dx, dz in pts:
        strut('mast-chord', (x + dx, y0 + .1, z + dz), (x + dx, y1, z + dz), .17, STEEL, up=(0, 0, 1))
    ys = [lerp(y0 + .2, y1, k / bays) for k in range(bays + 1)]
    for i in range(4):
        if i >= braced_faces:
            continue
        (ax, az), (bx, bz) = pts[i], pts[(i + 1) % 4]
        for k in range(bays):
            a, b = ((ax, az), (bx, bz)) if (k + i) % 2 == 0 else ((bx, bz), (ax, az))
            tube('mast-brace', (x + a[0], ys[k], z + a[1]), (x + b[0], ys[k + 1], z + b[1]), .055, None, 3, LIGHT)


def stage_masts():
    for s in (-1, 1):
        mast(s * 16.3, 6.0, 13.1, 4, 4)
        mast(s * 16.3, -10.4, 13.5, 2, 4)


def stage_rig():
    # three light trusses under the roof; par cans hang below and aim forward / down
    xz_truss('rig-front', -15.6, 15.6, 12.28, 13.03, 5.2, 16, chord=.08, web=.05)
    xz_truss('rig-mid', -14.4, 14.4, 12.6, 13.34, -2.2, 15, chord=.08, web=.05)
    xz_truss('rig-back', -11.8, 11.8, 12.55, 13.45, -7.6, 12, chord=.08, web=.05)
    for i in range(15):
        par_can('par-lens', i, -14 + 2 * i, 11.88, 5.5, 32, (WARM, AMBER, WARM, VIOLET)[i % 4], size=.86, length=.8, rim=False)
    for i in range(11):
        par_can('par-lens', 20 + i, -12 + 2.4 * i, 12.22, -1.9, 30, (VIOLET, WARM, CYAN)[i % 3], size=.80, length=.76, rim=False)
    for i in range(9):
        par_can('par-lens', 40 + i, -10.4 + 2.6 * i, 12.18, -7.3, 28, (AMBER, VIOLET)[i % 2], size=.74, length=.7, rim=False)


def stage_pa():
    for s in (-1, 1):
        xc = s * 14.4
        line_array(xc, 12.98, 4.4, 8, 2.3, .86, 1.05, 1.7, 'pa')
        box('pa-rig', (xc, 13.0, 3.9), (2.5, .16, 1.3), STEEL)
        # ground subs: two stacks of two beside the deck front
        for j, sx in enumerate((s * 13.6, s * 15.75)):
            for k in range(2):
                y = .55 + k * 1.1
                box('sub-cab', (sx, y, 8.4), (2.0, 1.1, 1.3), DARK)
                box('sub-grille', (sx, y, 9.06), (1.8, .92, .08), FACE)
                box('cab-accent', (sx, y + .38, 9.11), (1.8, .06, .05), ORANGE)


def stage_riser_and_kit():
    box('drum-riser', (0, 1.93, -6.0), (7.2, .54, 5.2), STEEL)
    box('riser-trim', (0, 2.16, -3.38), (7.2, .09, .09), LIGHT)
    box('riser-step', (0, 1.8, -3.0), (3.6, .28, .7), STEEL)
    ry = 2.2
    drum('drum-shell-kick', (0, ry + .9, -5.2), (0, 0, 1), .90, 1.0, 8, ORANGE)
    drum('drum-head-kick', (0, ry + .9, -4.66), (0, 0, 1), .84, .06, 8, CREAM)
    for i, x in enumerate((-.6, .6)):
        c = V(x, ry + 2.15, -5.7)
        ax = V(0, 1, -.4).normalized()
        drum('drum-shell-tom%d' % i, c, ax, .50, .55, 6, ORANGE)
        drum('drum-head-tom%d' % i, c + ax * .29, ax, .46, .05, 6, CREAM)
    for i, (x, z, r, ln) in enumerate([(2.0, -6.0, .62, .75), (-2.1, -6.1, .62, .75), (-1.5, -4.7, .55, .42)]):
        c = V(x, ry + ln * .5 + .6, z)
        drum('drum-shell-floor%d' % i, c, (0, 1, 0), r, ln, 6, ORANGE)
        drum('drum-head-floor%d' % i, c + V(0, ln * .5 + .02, 0), (0, 1, 0), r * .92, .05, 6, CREAM)
        for dx in (-.3, .3):
            tube('drum-leg', (x + dx, ry, z), (x + dx, ry + .6, z), .03, None, 3, LIGHT)
    for i, (x, y, z, ax) in enumerate([(-2.6, ry + 3.0, -6.6, (.15, 1, .1)), (2.9, ry + 2.6, -6.0, (-.12, 1, .1)),
                                      (-.9, ry + 3.4, -7.3, (.05, 1, .15))]):
        drum('drum-cymbal-%d' % i, (x, y, z), ax, .78, .05, 8, BRASS)
        tube('drum-stand', (x, ry, z), (x, y - .03, z), .03, None, 3, LIGHT)
    for k in range(2):
        drum('drum-hihat-%d' % k, (-3.0, ry + 1.1 + k * .09, -5.2), (0, 1, 0), .5, .04, 6, BRASS)
    tube('drum-stand', (-3.0, ry, -5.2), (-3.0, ry + 1.1, -5.2), .03, None, 3, LIGHT)


def stage_amps():
    n = 0
    for s in (-1, 1):
        for x in (5.2, 8.0, 10.8):
            xc = s * x
            box('amp-cab', (xc, DECK_TOP + .62, -8.2), (2.3, 1.24, 1.0), DARK)
            box('amp-grille', (xc, DECK_TOP + .62, -7.66), (2.1, 1.04, .08), FACE)
            box('amp-cab', (xc, DECK_TOP + 1.72, -8.25), (2.3, .96, .9), DARK)
            box('amp-grille', (xc, DECK_TOP + 1.72, -7.76), (2.1, .78, .08), FACE)
            box('amp-trim', (xc, DECK_TOP + 2.24, -8.25), (2.34, .08, .94), STEEL)
            box('amp-glow-%d' % n, (xc + .8, DECK_TOP + 2.0, -7.78), (.34, .10, .05), AMBER)
            n += 1


def stage_crown():
    # Three rising strikes sit just behind the front arch so they stay visible from the road.
    zc = 4.6
    box('crown-plinth', (0, 14.92, zc), (9.8, .34, 1.7), STEEL)
    for i, (x0, lean, h, wb, wt) in enumerate([(-3.1, -2.0, 1.55, 1.15, .40), (0, 0, 2.0, 1.35, .40), (3.1, 2.0, 1.55, 1.15, .40)]):
        y0 = 15.0
        pts = [(x0 - wb / 2, y0), (x0 + wb / 2, y0), (x0 + lean + wt / 2, y0 + h), (x0 + lean - wt / 2, y0 + h)]
        prism_z('stage-chorus-strike-%d' % i, pts, zc - .7, zc + .7, ORANGE)


def stage_barrier():
    for s in (-1, 1):
        for i in range(5):
            x = s * (7.3 + 2.04 * i)
            box('crowd-barrier', (x, .55, 10.88), (1.92, 1.1, .24), FACE)
            box('crowd-barrier-cap', (x, 1.15, 10.86), (2.0, .10, .28), CREAM)


def main_stage():
    stage_deck()
    stage_backdrop()
    stage_wings()
    stage_roof()
    stage_masts()
    stage_rig()
    stage_pa()
    stage_riser_and_kit()
    stage_amps()
    stage_crown()
    stage_barrier()


CIRCUIT_B = {
    'spotlight-tower': spotlight_tower,
    'led-screen': led_screen,
    'stage-portal': stage_portal,
    'crowd-silhouettes': crowd_silhouettes,
    'main-stage': main_stage,
}
