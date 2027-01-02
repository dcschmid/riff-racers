"""Places where a model of the package differs from its reference sheet, put right (docs/forma-racers.md, "Closer to the reference sheets"; the owner's order of 2027-01-01).

`forma_racers.py` calls this while it takes the karts over; the package itself stays untouched. Nothing is laid on top of the bodywork: the package paints its emblems into the surface (the
triangles are cut along the outline and get another colour), and so does this module. So nothing flickers in the distance and no edge stands off.

* Mika Blaze        the black panel under a larger bolt on the nose, grey exhausts with golden ends
* Daniel Stormforge the winged emblem shows an electric guitar: waist, cutaways, pickguard, pickups, headstock
* Luca Moretti      headlights that fill the corner of the nose, two bars in a dark frame
* Imani Reed        a purple nose, coral only along its outer edge

Rhythm Kaur's braid is a matter of her clips: `gestures.py`.
"""
import numpy as np

EPS = 1e-9
WHITE, BLUE = '#f3f4fa', '#2f8fe8'


def row(colour, code):
    """A colour row of the karts: sRGB hex and the response code of the shader (forma_racers.response)."""
    return np.round(np.array([int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)] + [code]) * 65535).astype('<u2')


# --------------------------------------------------------------------------------------------------------------------------------- triangles
class Soup:
    """Loose triangles with their own corners: positions and normals (n, 3, 3), one colour row each. Cutting is simple there; the importer welds equal corners again."""
    def __init__(self, patch):
        pos, nor, col, tri = (patch[k] for k in ('pos', 'nor', 'col', 'tri'))
        self.p, self.n, self.c = pos[tri].astype(np.float64), nor[tri].astype(np.float64), col[tri[:, 0]].copy()

    def facing(self, towards, least=.2):
        flat = np.cross(self.p[:, 1] - self.p[:, 0], self.p[:, 2] - self.p[:, 0])
        return flat @ np.asarray(towards, dtype=np.float64) > least * np.linalg.norm(flat, axis=1)

    def patch(self, like):
        n = len(self.p)
        return {**like, 'pos': self.p.reshape(-1, 3), 'nor': self.n.reshape(-1, 3), 'col': np.repeat(self.c, 3, 0), 'tri': np.arange(3 * n).reshape(-1, 3)}


def half(corners, distance):
    """The part of a convex polygon (list of 6-vectors: position, normal) on the positive side, and the rest."""
    inside, outside = [], []
    for k in range(len(corners)):
        a, b, da, db = corners[k], corners[(k + 1) % len(corners)], distance[k], distance[(k + 1) % len(corners)]
        if da >= 0:
            inside.append(a)
        if da <= 0:
            outside.append(a)
        if da * db < 0:
            if tuple(a[:3]) > tuple(b[:3]):                # the neighbour has the same edge the other way round: both must get the same corner
                a, b, da, db = b, a, db, da
            m = a + (b - a) * (da / (da - db))
            inside.append(m)
            outside.append(m)
    return inside, outside


def fan(corners):
    out = []
    for k in range(1, len(corners) - 1):
        t = np.stack([corners[0], corners[k], corners[k + 1]])
        if np.linalg.norm(np.cross(t[1, :3] - t[0, :3], t[2, :3] - t[0, :3])) > EPS:
            out.append(t)
    return out


def ears(outline):
    """A simple polygon (any direction) as counter-clockwise triangles."""
    pts = [np.array(p, dtype=np.float64) for p in outline]
    cross = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if sum(a[0] * b[1] - a[1] * b[0] for a, b in zip(pts, pts[1:] + pts[:1])) < 0:
        pts.reverse()
    out = []
    while len(pts) > 3:
        for k in range(len(pts)):
            a, b, c = pts[k - 1], pts[k], pts[(k + 1) % len(pts)]
            if cross(a, b, c) > 1e-12 and not any(min(cross(a, b, q), cross(b, c, q), cross(c, a, q)) > -1e-12 for q in pts if q is not a and q is not b and q is not c):
                out.append((a, b, c))
                pts.pop(k)
                break
        else:
            raise ValueError('the outline crosses itself')
    if cross(*pts) <= 0:
        raise ValueError('the outline crosses itself')
    return out + [tuple(pts)]


def paint(soup, mask, view, outline, colour):
    """Colours what lies inside `outline` (2D, in the plane `view`: two rows of 3) on the triangles of `mask`, cutting them along it."""
    flat = soup.p @ np.asarray(view, dtype=np.float64).T
    low, high = np.min(outline, 0), np.max(outline, 0)
    hit = mask & np.all(flat.max(1) > low, 1) & np.all(flat.min(1) < high, 1)
    keep, made = [np.flatnonzero(~hit)], []
    pieces = ears(outline)
    for i in np.flatnonzero(hit):
        rest = [list(np.concatenate([soup.p[i], soup.n[i]], 1))]
        painted = []
        for piece in pieces:
            left = []
            for shape in rest:
                inner, cut = shape, []
                for a, b in zip(piece, piece[1:] + piece[:1]):
                    edge, at = np.array([a[1] - b[1], b[0] - a[0]]), np.array([c[:3] @ np.asarray(view).T for c in inner])
                    away = (at - a) @ edge / np.linalg.norm(edge)
                    inner, out = half(inner, np.where(np.abs(away) < 1e-7, 0, away))
                    if len(out) > 2:
                        cut.append(out)
                    if len(inner) < 3:
                        break
                if len(inner) < 3 or not fan(inner):
                    left.append(shape)                      # untouched: it keeps its corners
                else:
                    painted.append(inner)
                    left += cut
            rest = left
        if painted:
            made += [(t, colour) for s in painted for t in fan(s)] + [(t, soup.c[i]) for s in rest for t in fan(s)]
        else:
            keep.append(np.array([i]))
    keep = np.concatenate(keep)
    soup.p, soup.n, soup.c = soup.p[keep], soup.n[keep], soup.c[keep]
    if made:
        t = np.stack([m[0] for m in made])
        n = t[:, :, 3:] / np.linalg.norm(t[:, :, 3:], axis=2, keepdims=True)
        soup.p, soup.n, soup.c = np.concatenate([soup.p, t[:, :, :3]]), np.concatenate([soup.n, n]), np.concatenate([soup.c, np.stack([m[1] for m in made])])


def stitch(soup):
    """A corner that lies on the edge of a neighbour would let single pixels of the background through: that neighbour gets the corner as well."""
    point = np.unique(np.round(soup.p.reshape(-1, 3), 6), axis=0)
    todo, p, n, c = list(range(len(soup.p))), list(soup.p), list(soup.n), list(soup.c)
    while todo:
        i = todo.pop()
        for k in range(3):
            a, b = p[i][k], p[i][(k + 1) % 3]
            along = b - a
            length = np.linalg.norm(along)
            if length < 1e-5:
                continue
            f = (point - a) @ along / length ** 2
            on = (f * length > 2e-5) & ((1 - f) * length > 2e-5) & (np.linalg.norm(point - a - f[:, None] * along, axis=1) < 4e-6)
            if on.any():
                j, q = np.flatnonzero(on)[0], (k + 2) % 3
                m, mn = point[j], n[i][k] + (n[i][(k + 1) % 3] - n[i][k]) * f[j]
                p.append(np.stack([m, b, p[i][q]]))
                n.append(np.stack([mn, n[i][(k + 1) % 3], n[i][q]]))
                c.append(c[i])
                p[i], n[i] = np.stack([a, m, p[i][q]]), np.stack([n[i][k], mn, n[i][q]])
                todo += [i, len(p) - 1]
                break
    soup.p, soup.n, soup.c = np.stack(p), np.stack(n), np.stack(c)


# ------------------------------------------------------------------------------------------------------------------------------------- karts
def pick(patches, node, *materials):
    found = [p for p in patches if p['node'] == node and (not materials or p['material'] in materials)]
    if not found:
        raise ValueError('the package has no %s %s' % (node, materials))
    return found


def merged(patches, node, *materials):
    """Joins the patches of one node and returns (the joined one, a soup of it)."""
    found = pick(patches, node, *materials)
    start = np.cumsum([0] + [len(p['pos']) for p in found])
    one = {**found[0], 'material': '+'.join(p['material'] for p in found), **{k: np.concatenate([p[k] for p in found]) for k in ('pos', 'nor', 'col')},
           'tri': np.concatenate([p['tri'] + s for p, s in zip(found, start)])}
    at = next(i for i, p in enumerate(patches) if p is found[0])
    patches[at] = one
    patches[:] = [p for p in patches if not any(p is f for f in found)]
    return at, one, Soup(one)


def mirrored(outline):
    return [(-x, y) for x, y in outline]


FROM_ABOVE = ((1, 0, 0), (0, 0, 1))                        # x to the left of the driver, z to the front
# (x, z) on the nose: the panel reaches from the cockpit to just above the front edge; the bolt fills it as on the sheet
MIKA_PANEL = ((-.17, .47), (.17, .47), (.245, .66), (.115, 1.235), (-.115, 1.235), (-.245, .66))
MIKA_BOLT = ((-.035, .535), (.13, .535), (.05, .775), (.135, .775), (-.075, 1.19), (-.01, .895), (-.115, .895))


def mika(patches):
    at, body, soup = merged(patches, 'kart_body_shell')
    top = lambda: soup.facing((0, 1, 0), .5) & (soup.p[:, :, 2].min(1) > .455) & (np.abs(soup.p[:, :, 0]).max(1) < .47)
    red, black = pick(patches, 'kart_seat', 'body_red')[0]['col'][0], pick(patches, 'kart_chassis', 'chassis_black')[0]['col'][0]
    gold = pick(patches, 'kart_chassis', 'gold')[0]['col'][0]
    old = top() & np.all(soup.c == gold, 1)
    soup.c[old] = red
    paint(soup, top(), FROM_ABOVE, MIKA_PANEL, black)
    paint(soup, top(), FROM_ABOVE, MIKA_BOLT, gold)
    stitch(soup)
    patches[at] = soup.patch(body)
    grey = pick(patches, 'kart_engine', 'engine_grey')[0]['col'][0]
    for side in ('kart_exhaust_l', 'kart_exhaust_r'):
        at, pipe, soup = merged(patches, side)
        axis = np.array([0, .67, -.742])                     # the way the pipe points: up and back
        far = (soup.p @ axis).reshape(-1, 3)
        end = far.max() - .125                              # the golden end, a little over a third of what shows
        across = np.array([1., 0, 0])
        grey_end = ((-9, end), (9, end), (9, -9), (-9, -9))
        paint(soup, np.ones(len(soup.p), bool), (across, axis), grey_end, grey)
        stitch(soup)
        patches[at] = soup.patch(pipe)


# Daniel's nose is one plane to the right and one to the left of the middle; (x, up) with `up` along the slope from the tip.
SLOPE = ((1, 0, 0), (0, .51, -.86))
TIP = -1.1616                                              # of the point (0, .208, 1.474) in that view
GUITAR = ((0, -.006), (.052, .002), (.096, .032), (.116, .078), (.108, .122), (.080, .156), (.074, .182), (.088, .212), (.098, .246), (.086, .268), (.064, .256), (.050, .232), (0, .226),
          (-.050, .240), (-.060, .262), (-.084, .262), (-.096, .236), (-.086, .208), (-.074, .182), (-.080, .156), (-.108, .122), (-.116, .078), (-.096, .032), (-.052, .002))
GUARD = ((-.040, .084), (.040, .084), (.019, .176), (.016, .470), (-.016, .470), (-.019, .176))
PICKUPS = (((-.027, .096), (.027, .096), (.026, .116), (-.026, .116)), ((-.019, .160), (.019, .160), (.019, .178), (-.019, .178)))
HEAD = ((-.016, .470), (.016, .470), (.036, .488), (.030, .548), (.008, .574), (-.020, .560), (-.034, .500))
TUNERS = ((.036, .488), (.054, .498), (.047, .552), (.026, .580), (.008, .574), (.030, .548))
WING = ((.122, .174), (.186, .190), (.196, .204), (.188, .214), (.222, .226), (.232, .242), (.218, .252), (.252, .268), (.262, .284), (.244, .294), (.272, .318), (.284, .352), (.196, .304),
        (.120, .284))


def daniel(patches):
    at, body, soup = merged(patches, 'kart_body')
    navy, gold, silver = (pick_colour(soup, rgb) for rgb in ((37, 53, 125), (247, 183, 51), (202, 198, 210)))
    # the old emblem: golden and silver plates on the slope of the nose, its bodywork goes on underneath
    height = soup.p @ np.array([0, .86, .51]) - (.208 * .86 + 1.474 * .51)
    up = soup.p @ np.array(SLOPE[1]) - TIP
    plate = (np.all(soup.c == gold, 1) | np.all(soup.c == silver, 1)) & np.all(np.abs(height) < .05, 1) & np.all(np.abs(soup.p[:, :, 0]) < .31, 1) & np.all((up > .2) & (up < .87), 1)
    soup.p, soup.n, soup.c = soup.p[~plate], soup.n[~plate], soup.c[~plate]
    # the head of the old guitar hid the cut-off tip of the cyan wedge behind it
    tip = np.all(np.abs(height[~plate]) < .05, 1) & np.all(soup.p[:, :, 2] > .74, 1) & np.all(np.abs(soup.p[:, :, 0]) < .03, 1) & np.all(up[~plate] > .7, 1)
    soup.c[tip] = navy
    nose = lambda: soup.facing((0, .86, .51), .9) & np.all(np.abs(soup.p @ np.array([0, .86, .51]) - (.208 * .86 + 1.474 * .51)) < .05, 1)
    # one sliver from the tip to the corner of the cockpit leans the other way by a few degrees and drew a white line of light across the emblem: it is shaded like the nose around it
    lean = nose() & np.all(np.abs(soup.p[:, :, 0]) < .33, 1) & np.all(np.abs(soup.n @ np.array([-.25, .88, .41]) - 1) < .01, 1)
    if lean.sum() != 1:
        raise ValueError('the nose of the Iron Valkyrie has changed')
    soup.n[lean] = np.array([.05, .86, .51]) / np.linalg.norm([.05, .86, .51])
    lift = lambda outline: [(x, v + TIP + .19) for x, v in outline]
    for outline, colour in ((WING, gold), (mirrored(WING), gold), (GUITAR, gold), (GUARD, row(WHITE, .75)), (HEAD, row(WHITE, .75)), (TUNERS, gold)) + tuple((p, row(BLUE, .75)) for p in PICKUPS):
        paint(soup, nose(), SLOPE, lift(outline), colour)
    stitch(soup)
    patches[at] = soup.patch(body)


# Luca's nose: the corner between the front and the side is two faces; `s` runs along it from the front (-.93) over the bend (-.70) to the side (-.35).
CORNER = ((.714, 0, -.700), (0, 1, 0))
LUCA_RAISE = {(.345, .212, 1.36): .036, (.296, .225, 1.36): .024}     # the upper edge of the corner goes up, as high as the lights of the sheet need it
LUCA_BOTTOM = lambda s: np.interp(s, (-.929, -.702, -.345), (.136, .116, .150))
LUCA_TOP = lambda s: np.interp(s, (-.929, -.702, -.366), (.185, .247, .314))


def luca(patches):
    patches[:] = [p for p in patches if p['node'] not in ('headlights', 'decal_navy')]
    dark = pick(patches, 'chassis', 'lm_dark')[0]['col'][0]
    at, nose, soup = merged(patches, 'nose_shell')
    for (x, y, z), rise in LUCA_RAISE.items():
        here = np.linalg.norm(np.concatenate([np.abs(soup.p[:, :, :1]), soup.p[:, :, 1:]], 2) - np.array([x, y, z]), axis=2) < 2e-3
        if not here.any():
            raise ValueError('the nose of the Italo Disco Kart has changed')
        soup.p[here] += np.array([0, rise, 0])
    flat = np.cross(soup.p[:, 1] - soup.p[:, 0], soup.p[:, 2] - soup.p[:, 0])
    moved = soup.facing((0, 1, 1), .3) & (soup.p[:, :, 2].min(1) > 1.07)
    soup.n[moved] = (flat[moved] / np.linalg.norm(flat[moved], axis=1, keepdims=True))[:, None]
    def band(start, end, low, high):
        """Between two heights (0 = lower edge of the corner, 1 = upper edge)."""
        at_ = lambda s, h: LUCA_BOTTOM(s) + (LUCA_TOP(s) - LUCA_BOTTOM(s)) * h
        return [(s, at_(s, low)) for s in (start, -.702, end)] + [(s, at_(s, high)) for s in (end, -.702, start)]
    light = row('#ffcf52', 0)
    for side in (1, -1):
        view = (np.array(CORNER[0]) * np.array([side, 1, 1]), CORNER[1])
        faces = lambda: soup.facing((.7 * side, 0, .714), .8) & (soup.p[:, :, 0].mean(1) * side > .16) & (soup.p[:, :, 2].max(1) < 1.501)
        paint(soup, faces(), view, band(-.872, -.368, .01, .99), dark)
        paint(soup, faces(), view, band(-.826, -.400, .15, .40), light)
        paint(soup, faces(), view, band(-.826, -.400, .62, .86), light)
    stitch(soup)
    patches[at] = soup.patch(nose)


IMANI_EDGE = ((.262, .97), (.372, .97), (.372, .575), (.300, .575), (.310, .70))     # (x, z): what stays coral, along the outer edge


def imani(patches):
    at, nose, soup = merged(patches, 'nose')
    coral = pick_colour(soup, (221, 90, 69))
    shade = row('#5f2361', .75)
    soup.c[np.all(soup.c == coral, 1)] = shade
    soup.c[np.all(soup.c == pick_colour(soup, (51, 32, 74)), 1)] = row('#4a1c55', .75)
    for outline in (IMANI_EDGE, mirrored(IMANI_EDGE)):
        paint(soup, soup.facing((0, 1, 0), .15) & np.all(soup.c == shade, 1), FROM_ABOVE, outline, coral)
    stitch(soup)
    patches[at] = soup.patch(nose)


def pick_colour(soup, rgb):
    """The colour row of a soup that is closest to `rgb`; it has to be there."""
    rows = np.unique(soup.c, axis=0)
    off = np.abs(rows[:, :3] / 257 - np.array(rgb)).max(1)
    if off.min() > 2:
        raise ValueError('the package has no colour %s here' % (rgb,))
    return rows[off.argmin()]


KARTS = {'mika_blaze': mika, 'daniel_stormforge': daniel, 'luca_moretti': luca, 'imani_reed': imani}


def correct(driver, patches):
    """Changes the list of `patches` (dicts with owner, node, material, pos, nor, col, tri in the space of the kart) in place. True if this kart is corrected."""
    if driver not in KARTS:
        return False
    KARTS[driver](patches)
    return True
