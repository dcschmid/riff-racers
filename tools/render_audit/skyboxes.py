#!/usr/bin/env python3
"""Original per-track cubemaps for Metal World 1 (deterministic, ray-direction based; no external art).

  python3 tools/render_audit/skyboxes.py [razorline_dusk cathedral_vault frostfire_dual thunder_storm]

Each sky writes assets/processed/metal/skybox/<id>/{right,left,top,bottom,front,back}.png and
game/render/<id>.cubemap. The Iron Chorus sky stays in skybox.py. Layers follow the same recipe: gradient,
glows, banks of noise, then silhouettes painted back to front so they sit behind the real midground meshes.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skybox import value_noise, wrap

ROOT = Path(__file__).resolve().parents[2]


def faces(size):
    uv = (np.arange(size) + .5) / size * 2 - 1
    u, v = np.meshgrid(uv, uv)
    one = np.ones_like(u)
    table = {'right': (one, -v, -u), 'left': (-one, -v, u), 'top': (u, one, v),
             'bottom': (u, -one, -v), 'front': (u, -v, one), 'back': (-u, -v, -one)}
    for name, xyz in table.items():
        d = np.stack(xyz, -1)
        d /= np.linalg.norm(d, axis=-1, keepdims=True)
        yield name, d


def vec(*c):
    return np.array(c, dtype=float)


def gradient(h, horizon, mid, zenith, mid_at=.22, top_at=.6):
    low = np.clip(h / mid_at, 0, 1)[..., None]
    high = np.clip((h - mid_at) / top_at, 0, 1)[..., None]
    rgb = horizon * (1 - low) + mid * low
    return rgb * (1 - high ** .7) + zenith * (high ** .7)


def stars(rgb, az, h, density=.9965, minh=.38, color=(.12, .12, .16), scale=220):
    cell = np.floor((az + np.pi) * scale) + np.floor(h * scale) * 1543
    star = (np.modf(np.sin(cell * 12.9898) * 43758.5453)[0] % 1 > density) & (h > minh)
    rgb[star] += np.array(color) * np.clip((h[star] - minh) * 3, 0, 1)[..., None]


def noise_bank(rgb, az, h, level, thick, scale, seed, alpha, tint, floor=.42):
    n = value_noise((az + np.pi) / (2 * np.pi) * scale, h * scale * 2.2, scale, seed)
    n2 = value_noise((az + np.pi) / (2 * np.pi) * scale * 2.6, h * scale * 5, int(scale * 2.6), seed + 11)
    density = np.clip((n * .7 + n2 * .3 - floor) * 2.4, 0, 1) * np.exp(-((h - level) / thick) ** 2)
    return rgb * (1 - (density * alpha)[..., None]) + tint * (density * alpha)[..., None]


def silhouette_layer(y, az, rng, base, kinds, density, tallest, ground_y=-.05, light=None):
    """Blocks/chimneys/towers as (mask, window mask); deterministic from rng."""
    mask = np.zeros_like(y, dtype=bool)
    lit = np.zeros_like(y, dtype=bool)
    red = np.zeros_like(y, dtype=bool)
    a = -np.pi
    while a < np.pi:
        w = rng.uniform(.018, .06)
        kind = rng.choice(kinds)
        h = {'block': rng.uniform(.02, .06), 'tank': rng.uniform(.025, .045), 'chimney': rng.uniform(.07, tallest),
             'tower': rng.uniform(.06, tallest), 'crane': rng.uniform(.07, tallest * .95), 'spire': rng.uniform(.05, tallest * 1.1)}[kind]
        if kind in ('chimney', 'tower', 'crane', 'spire'):
            w = rng.uniform(.004, .009)
        if rng.random() < density:
            dx = wrap(az - (a + w))
            if kind == 'block':
                m = (np.abs(dx) < w) & (y < h)
                win = m & (np.modf((dx + w) * 900)[0] < .32) & (np.modf(y * 700)[0] < .22) & (y < h - .004)
                hv = np.modf(np.sin(np.floor((dx + w) * 900) * 7.1 + np.floor(y * 700) * 3.7 + rng.random() * 91) * 4375.85)[0] % 1
                lit |= win & (hv > .93)
            elif kind == 'tank':
                r = np.sqrt(np.clip(1 - (dx / w) ** 2, 0, 1))
                m = (np.abs(dx) < w) & (y < h * .75 + h * .25 * r)
            elif kind == 'chimney':
                m = (np.abs(dx) < w * (1 + .6 * np.clip((h - y) / h, 0, 1))) & (y < h)
                red |= (np.abs(dx) < w * 1.4) & (np.abs(y - h - .003) < .0025)
            elif kind == 'crane':
                m = ((np.abs(dx) < w * .6) & (y < h)) | ((dx > -w * 4) & (dx < w * 9) & (np.abs(y - h + .006) < .0022))
            elif kind == 'spire':
                m = (np.abs(dx) < w * np.clip(1 - (y / h), 0, 1) * 2.4 + w * .3) & (y < h)
            else:
                taper = w * (1 + 2.5 * np.clip((h - y) / h, 0, 1))
                m = (np.abs(dx) < taper) & (y < h)
                red |= (np.abs(dx) < w * 1.5) & (np.abs(y - h - .002) < .0025)
            mask |= m & (y > ground_y)
        a += w * 2 + rng.uniform(-.004, .03) + (rng.uniform(.04, .12) if rng.random() < .12 else 0)
    return mask, lit, red


def save(name, parts, size):
    out = ROOT / 'assets/processed/metal/skybox' / name
    out.mkdir(parents=True, exist_ok=True)
    for face, rgb in parts.items():
        Image.fromarray(np.uint8(np.clip(rgb, 0, 1) * 255)).save(out / (face + '.png'))
    (ROOT / 'game/render' / (name + '.cubemap')).write_text(''.join(
        f'{f}: "/assets/processed/metal/skybox/{name}/{f}.png"\n' for f in parts))


# --------------------------------------------------------------------------------------------- RAZORLINE
MOON = (-.30, .42)                 # azimuth (atan2(x, z); 0 = the start straight heading north), elevation in sine of the angle
FIRE_AZ = (-2.7, -1.1, .55, 2.0)     # burning spires on the horizon


def gothic_layer(y, az, rng, base, spacing, tallest, windows, fires):
    """Dark gothic skyline: towers with pointed caps, buttress pinnacles, a roof band and lit windows.

    Returns (mask, window mask, fire dots); everything is a function of the ray direction so it stays seamless."""
    mask = np.zeros_like(y, dtype=bool)
    lit = np.zeros_like(y, dtype=bool)
    fire = np.zeros_like(y)
    a = -np.pi
    while a < np.pi:
        w = rng.uniform(.010, .026)
        hb = rng.uniform(.035, tallest)
        hs = hb * rng.uniform(.55, 1.1)
        dx = wrap(az - (a + w))
        body = (np.abs(dx) < w) & (y < hb)
        cap = (np.abs(dx) < w * np.clip(1 - (y - hb) / hs, 0, 1) * 1.15) & (y >= hb) & (y < hb + hs)
        m = body | cap
        # flanking pinnacles and a roof band joining the neighbouring tower
        for side in (-1, 1):
            pw = w * .38
            ph = hb * rng.uniform(.45, .7)
            pdx = wrap(az - (a + w + side * w * 1.7))
            m |= (np.abs(pdx) < pw) & (y < ph) | ((np.abs(pdx) < pw * np.clip(1 - (y - ph) / (ph * .6), 0, 1)) & (y >= ph) & (y < ph * 1.6))
        m |= (np.abs(dx) < w * 3.4) & (y < hb * .42)
        win = body & (np.modf((dx + w) * 1500)[0] < .30) & (np.modf(y * 900)[0] < .26) & (y < hb - .006) & (y > .006)
        hv = np.modf(np.sin(np.floor((dx + w) * 1500) * 9.1 + np.floor(y * 900) * 4.3 + rng.random() * 71) * 4375.85)[0] % 1
        lit |= win & (hv > 1 - windows)
        if rng.random() < fires:
            fx, fy = hb + hs, np.hypot(dx / .011, (y - (hb + hs + .002)) / .008)
            fire = np.maximum(fire, np.exp(-fy ** 2))
        mask |= m
        a += w * 2 + rng.uniform(.006, .04) * spacing
    return mask, lit, fire


def mixed_layer(y, az, rng, tallest, windows, weights):
    """Mixed industrial skyline: sawtooth halls, silo clusters, stacks, cranes, lattice masts, stepped blocks and a few gothic towers.

    Shapes alternate by a weighted draw (never twice in a row), so the horizon reads as a varied city instead of one repeated spike.
    Returns (mask, window mask, red beacons, fire dots)."""
    mask = np.zeros_like(y, dtype=bool)
    lit = np.zeros_like(y, dtype=bool)
    red = np.zeros_like(y, dtype=bool)
    fire = np.zeros_like(y)
    kinds, probs = zip(*weights)
    probs = np.array(probs, dtype=float) / sum(probs)
    a, last = -np.pi, None
    while a < np.pi:
        kind = rng.choice(kinds, p=probs)
        if kind == last and kind != 'gap':
            kind = rng.choice(kinds, p=probs)
        last = kind
        if kind == 'gap':
            a += rng.uniform(.02, .07)
            continue
        if kind == 'hall':
            w, h = rng.uniform(.035, .075), rng.uniform(.024, min(.05, tallest * .6))
            dx = wrap(az - (a + w))
            saw = np.modf((dx + w) / (w * .5))[0] * h * .22                       # sawtooth roof teeth
            m = (np.abs(dx) < w) & (y < h + saw)
            band = m & (y > h * .35) & (y < h * .55) & (np.modf((dx + w) * 520)[0] < .5)
            lit |= band & (rng.random() > .25)
        elif kind == 'silos':
            n = int(rng.integers(2, 5)); w = rng.uniform(.007, .012); h = rng.uniform(.03, tallest * .55)
            m = np.zeros_like(y, dtype=bool)
            for i in range(n):
                dx = wrap(az - (a + w + i * w * 2.15))
                hi = h * rng.uniform(.8, 1.15)
                cap = np.clip(1 - np.maximum(y - hi, 0) / (w * 1.6), 0, 1)
                m |= (np.abs(dx) < w * np.maximum(cap, 0)) & (y < hi + w * 1.6) | ((np.abs(dx) < w) & (y < hi))
            w = w * n * 2.15
        elif kind == 'stack':
            w = rng.uniform(.004, .007); h = rng.uniform(.08, tallest)
            dx = wrap(az - (a + w))
            m = (np.abs(dx) < w * (1 + .7 * np.clip((h - y) / h, 0, 1))) & (y < h)
            red |= (np.abs(dx) < w * 1.2) & (np.abs(y - h - .003) < .0022)
            if rng.random() < .35:
                fire = np.maximum(fire, np.exp(-np.hypot(dx / .012, (y - h - .004) / .014) ** 2))
        elif kind == 'crane':
            w = rng.uniform(.004, .007); h = rng.uniform(.07, tallest * .95)
            dx = wrap(az - (a + w))
            m = ((np.abs(dx) < w * .5) & (y < h)) | ((dx > -w * 3) & (dx < w * 12) & (np.abs(y - h + .004) < .0016))
            m |= (np.abs(dx - w * 9) < .0012) & (y > h - .03) & (y < h)           # hanging cable
            m |= (np.abs(dx - w * 9) < w * .9) & (y > h - .034) & (y < h - .028)    # hook load
            w = w * 6
        elif kind == 'mast':
            w = rng.uniform(.003, .005); h = rng.uniform(.09, tallest * 1.1)
            dx = wrap(az - (a + w))
            m = (np.abs(dx) < w * (.4 + 1.6 * np.clip((h - y) / h, 0, 1) ** 1.4)) & (y < h)
            m &= ~((np.abs(dx) < w * .5 * np.clip((h - y) / h, 0, 1) ** 1.4) & (np.modf(y * 380)[0] > .45))      # lattice gaps
            red |= (np.abs(dx) < w * 1.5) & (np.abs(y - h - .002) < .002)
        elif kind == 'block':
            w = rng.uniform(.012, .026); h = rng.uniform(.04, tallest * .9)
            dx = wrap(az - (a + w))
            m = (np.abs(dx) < w) & (y < h) | (np.abs(dx) < w * .62) & (y < h * 1.28) | (np.abs(dx) < w * .3) & (y < h * 1.5)
            win = m & (np.modf((dx + w) * 1100)[0] < .34) & (np.modf(y * 800)[0] < .30) & (y > .004)
            hv = np.modf(np.sin(np.floor((dx + w) * 1100) * 9.1 + np.floor(y * 800) * 4.3 + rng.random() * 71) * 4375.85)[0] % 1
            lit |= win & (hv > 1 - windows)
        else:       # a gothic tower, but only now and then
            w = rng.uniform(.010, .018); hb = rng.uniform(.05, tallest); hs = hb * rng.uniform(.5, .9)
            dx = wrap(az - (a + w))
            m = ((np.abs(dx) < w) & (y < hb)) | ((np.abs(dx) < w * np.clip(1 - (y - hb) / hs, 0, 1) * 1.15) & (y >= hb) & (y < hb + hs))
            win = (np.abs(dx) < w) & (np.modf((dx + w) * 1500)[0] < .3) & (np.modf(y * 900)[0] < .26) & (y < hb - .006) & (y > .006)
            hv = np.modf(np.sin(np.floor((dx + w) * 1500) * 9.1 + np.floor(y * 900) * 4.3 + rng.random() * 71) * 4375.85)[0] % 1
            lit |= win & (hv > 1 - windows)
        mask |= m
        a += w * 2 + rng.uniform(.004, .03)
    return mask, lit, red, fire


MIX = (('hall', 5), ('silos', 3), ('stack', 3), ('crane', 3), ('mast', 2), ('block', 5), ('gothic', 1), ('gap', 2))


def razorline_dusk(d):
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    glows = FIRE_AZ
    warm = np.zeros_like(y)
    for c in glows:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .30))
    # rose-orange horizon, magenta middle, violet upper sky, indigo zenith
    hz, lo, mid, up, zen = vec(.97, .46, .33), vec(.72, .24, .40), vec(.36, .15, .45), vec(.20, .10, .36), vec(.075, .055, .20)
    t = h[..., None]
    rgb = np.where(t < .10, hz + (lo - hz) * np.clip(t / .10, 0, 1),
          np.where(t < .30, lo + (mid - lo) * np.clip((t - .10) / .20, 0, 1),
          np.where(t < .62, mid + (up - mid) * np.clip((t - .30) / .32, 0, 1), up + (zen - up) * np.clip((t - .62) / .38, 0, 1))))
    rgb = rgb + (warm ** 2 * np.exp(-h / .10))[..., None] * vec(.30, .10, .04)
    # moon: bright disc, soft halo, a few darker maria
    mx, mz = np.cos(np.arcsin(MOON[1])) * np.sin(MOON[0]), np.cos(np.arcsin(MOON[1])) * np.cos(MOON[0])
    moon = vec(mx, MOON[1], mz)
    ang = np.arccos(np.clip(d @ moon, -1, 1))
    halo = np.exp(-(ang / .26) ** 2)
    rgb += halo[..., None] * vec(.30, .16, .30) * .9
    disc = ang < .080
    maria = value_noise((az + np.pi) / (2 * np.pi) * 60, h * 60, 60, 5) > .62
    rgb[disc] = vec(.99, .93, .84)
    rgb[disc & maria] = vec(.90, .80, .76)
    rim = (ang < .084) & ~disc
    rgb[rim] = vec(1.0, .78, .62)
    # cloud and smoke banks lit from below by the fires and from above by the moon
    rgb = noise_bank(rgb, az, h, .10, .07, 22, 3, .75, vec(.50, .16, .22) * (.55 + warm[..., None] * .7))
    rgb = noise_bank(rgb, az, h, .26, .10, 14, 9, .55, vec(.46, .22, .48))
    rgb = noise_bank(rgb, az, h, .46, .12, 10, 17, .38, vec(.32, .18, .44))
    # searchlight fans rising behind the arena
    for gi, c in enumerate(glows):
        for k, tilt in enumerate((-.7, -.25, .2, .65)):
            delta = wrap(az - (c + (k - 1.5) * .06) - tilt * h)
            beam = np.exp(-(delta / (.003 + .016 * h)) ** 2) * np.clip((h - .04) / .05, 0, 1) * np.exp(-h / .34)
            rgb += beam[..., None] * [vec(.34, .08, .12), vec(.30, .24, .30), vec(.34, .08, .24)][(gi + k) % 3] * .8
    stars(rgb, az, h, .9972, .46, (.16, .13, .20))
    # three skyline depths, painted back to front: haze-lit far layer, a middle layer and the dark near layer, each a mixed industrial city
    rng = np.random.default_rng(23)
    far, lit_far, red_far, fire_far = mixed_layer(y, az, rng, .085, .10, MIX)
    rgb[far] = (vec(.36, .17, .40) + vec(.40, .12, .10) * (warm[..., None] ** 2) * np.clip(1 - y / .08, 0, 1)[..., None] * .8)[far]
    rgb[lit_far & far] = vec(.98, .58, .28)
    rng = np.random.default_rng(47)
    mid_l, lit_mid, red_mid, fire_mid = mixed_layer(y, az, rng, .115, .13, MIX)
    rgb[mid_l] = (vec(.18, .085, .24) + vec(.36, .11, .09) * (warm[..., None] ** 2) * np.clip(1 - y / .075, 0, 1)[..., None] * .75)[mid_l]
    rgb[lit_mid & mid_l] = vec(1.0, .60, .27)
    rgb[red_mid & ~mid_l] = vec(.95, .12, .10)
    rng = np.random.default_rng(31)
    near, lit_near, red_near, fire_near = mixed_layer(y, az, rng, .15, .15, MIX)
    rgb[near] = (vec(.085, .05, .14) + vec(.34, .10, .08) * (warm[..., None] ** 2) * np.clip(1 - y / .07, 0, 1)[..., None] * .7)[near]
    rgb[lit_near & near] = vec(1.0, .62, .30)
    rgb[red_near] = vec(1.0, .14, .10)
    rgb += (fire_near + fire_mid * .8 + fire_far * .6)[..., None] * vec(1.0, .52, .16) * .85
    below = y < -.004
    rgb[below] = (vec(.10, .045, .085) + hz * .30 * np.exp(y / .035)[..., None])[below]
    return rgb


# --------------------------------------------------------------------------------------------- CATHEDRAL
CATHEDRAL_MOON = (.46, .20)            # azimuth (0 = the nave straight heading north) and elevation (sine): a low full moon rising over the ruins, inside the chase camera's frame
CATHEDRAL_FIRES = (-2.6, -1.4, .15, 1.2, 2.3)


def cathedral_vault(d):
    """Moonlit gothic night: deep blue gradient, a big low moon with a cyan-violet halo, thin silver cloud banks, stars and three depths of ruined spires and towers
    (haze-lit far layer, a middle layer, a near layer that is deep blue rather than black) with a few lit windows and watch fires."""
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    glows = CATHEDRAL_FIRES
    warm = np.zeros_like(y)
    for c in glows:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .22))
    mx, mz = np.cos(np.arcsin(CATHEDRAL_MOON[1])) * np.sin(CATHEDRAL_MOON[0]), np.cos(np.arcsin(CATHEDRAL_MOON[1])) * np.cos(CATHEDRAL_MOON[0])
    moon = vec(mx, CATHEDRAL_MOON[1], mz)
    ang = np.arccos(np.clip(d @ moon, -1, 1))
    hz, lo, mid, up, zen = vec(.22, .26, .44), vec(.13, .16, .34), vec(.07, .09, .24), vec(.035, .05, .16), vec(.012, .02, .075)
    t = h[..., None]
    rgb = np.where(t < .08, hz + (lo - hz) * np.clip(t / .08, 0, 1),
          np.where(t < .28, lo + (mid - lo) * np.clip((t - .08) / .20, 0, 1),
          np.where(t < .62, mid + (up - mid) * np.clip((t - .28) / .34, 0, 1), up + (zen - up) * np.clip((t - .62) / .38, 0, 1))))
    rgb = rgb + (warm ** 2 * np.exp(-h / .07))[..., None] * vec(.22, .09, .03)
    # moon: a large bright disc with maria, a tight silver halo and a wide cyan-violet glow
    rgb += (np.exp(-(ang / .55) ** 2))[..., None] * vec(.05, .07, .16)
    rgb += (np.exp(-(ang / .20) ** 2))[..., None] * vec(.16, .20, .34)
    rgb += (np.exp(-(ang / .095) ** 2))[..., None] * vec(.22, .26, .36)
    # the disc edge is anti-aliased (about two cubemap texels): a hard edge turns into visible blocks once the face is magnified on screen
    edge = lambda r, w: np.clip((r - ang) / w + .5, 0, 1)[..., None]
    maria = (value_noise((az + np.pi) / (2 * np.pi) * 90, h * 90, 90, 5) > .60)[..., None]
    rgb = rgb + (vec(.82, .90, 1.0) - rgb) * edge(.076, .0030)
    rgb = rgb + (np.where(maria, vec(.80, .84, .94), vec(.96, .97, 1.0)) - rgb) * edge(.0725, .0030)
    # thin silver and violet cloud banks, brightest near the moon
    near_moon = np.exp(-(wrap(az - CATHEDRAL_MOON[0]) / .9) ** 2)[..., None]
    rgb = noise_bank(rgb, az, h, .10, .06, 24, 3, .55, vec(.30, .34, .52) * (.55 + near_moon * .6))
    rgb = noise_bank(rgb, az, h, .27, .09, 16, 9, .42, vec(.16, .15, .34) * (.7 + near_moon * .5))
    rgb = noise_bank(rgb, az, h, .46, .12, 11, 17, .30, vec(.09, .10, .26))
    stars(rgb, az, h, .9958, .24, (.34, .36, .52), 260)
    # three skyline depths, painted back to front
    for seed, layer, base, tallest, windows, fires in ((23, 0, vec(.15, .18, .34), .090, .06, .10), (47, 1, vec(.085, .10, .23), .125, .09, .12), (31, 2, vec(.050, .058, .15), .165, .12, .16)):
        rng = np.random.default_rng(seed)
        mask, lit, fire = gothic_layer(y, az, rng, base, 1.0 + layer * .2, tallest, windows, fires)
        side = np.exp(-(wrap(az - CATHEDRAL_MOON[0]) / .8) ** 2)[..., None]
        rim = (np.clip(1 - (tallest - y) / .02, 0, 1) * (y < tallest))[..., None]
        rgb[mask] = (base + vec(.10, .14, .26) * side * (1 - layer * .25) * rim + vec(.18, .08, .04) * (warm[..., None] ** 2) * np.clip(1 - y / .07, 0, 1)[..., None] * .8)[mask]
        rgb[lit & mask] = vec(1.0, .68, .34) if layer < 2 else vec(1.0, .62, .26)
        rgb += fire[..., None] * vec(1.0, .56, .22) * .8 * (layer + 1) / 3
    below = y < -.004
    rgb[below] = (vec(.025, .03, .06) + hz * .22 * np.exp(y / .035)[..., None])[below]
    return rgb


# --------------------------------------------------------------------------------------------- FROSTFIRE RUN
FIRE_SKY = 2.6                                   # azimuth of the lava glow (0 = the start straight heading north, the ring turns clockwise on the plan: south-south-east is the Inferno Rift)
VOLCANOES = (2.15, 2.75, 3.35, -2.6)             # volcano cones on the horizon in the fire half of the sky


def frostfire_dual(d):
    """Ice meets fire in one sky: a violet dusk with an aurora over the cold north and west, the underside of the clouds burning orange over the volcanic south-east, snow ridges
    on one side and glowing volcano cones on the other, a few runic watch towers with lit windows on the far ridge. The fire half is a glow, never a flat black."""
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    fire = np.exp(-wrap(az - FIRE_SKY) ** 2 / 1.1)
    horizon = vec(.34, .22, .36) * (1 - fire[..., None]) + vec(.62, .26, .12) * fire[..., None]
    rgb = gradient(h, horizon, vec(.075, .09, .22) * (1 - fire[..., None] * .35) + vec(.20, .07, .09) * fire[..., None] * .35, vec(.012, .022, .08), .26, .62)
    # aurora over the cold half: two curtains, green-teal with a violet hem
    cold = 1.0 - fire
    for seed, centre, width in ((3, .36, .10), (7, .50, .07), (13, .27, .06)):
        wave = .06 * np.sin(az * 3 + seed) + .035 * np.sin(az * 7 + seed * 2.1) + .02 * value_noise((az + np.pi) * 5, np.zeros_like(az), 5, seed)
        band = np.exp(-((h - centre - wave) / width) ** 2) * (.5 + .5 * np.sin(az * 11 + h * 40 + seed))
        rays = (.55 + .45 * value_noise((az + np.pi) * 40, h * 4, 40, seed + 40))
        hem = np.clip((h - centre) / width, 0, 1)[..., None]
        rgb += (band * rays * cold ** 1.5 * .62)[..., None] * (vec(.10, .62, .52) * (1 - hem) + vec(.34, .20, .64) * hem) * .6
    stars(rgb, az, h, .9945, .20, (.22, .24, .34), 300)
    # cloud decks: violet smoke, underlit orange over the volcanoes
    glow = fire ** 1.1
    rgb = noise_bank(rgb, az, h, .12, .08, 18, 5, .80, vec(.34, .17, .16) * (.4 + glow[..., None] * 1.9) + vec(.12, .12, .24) * (1 - glow[..., None]), .38)
    rgb = noise_bank(rgb, az, h, .26, .12, 13, 11, .74, vec(.16, .14, .26) * (.6 + glow[..., None] * .9), .38)
    rgb = noise_bank(rgb, az, h, .46, .17, 9, 19, .66, vec(.08, .09, .19), .38)
    rgb += (glow * np.exp(-h / .20))[..., None] * vec(.44, .17, .05) * .8
    # the moon in the cold sky
    moon = np.exp(-(np.hypot(wrap(az + .8), (h - .52) * 1.4) / .04) ** 2)
    rgb += moon[..., None] * vec(.62, .70, .88)
    rgb += np.exp(-(np.hypot(wrap(az + .8), (h - .52) * 1.4) / .2) ** 2)[..., None] * vec(.03, .05, .09) * cold[..., None]
    # three ridges: far haze-lit, middle, near; snow tops pick up the moon in the cold half and glow orange along the volcanoes
    rng = np.random.default_rng(11)
    for k, (base_h, amp, colour, snow) in enumerate(((.085, .12, vec(.15, .16, .30), .8), (.05, .10, vec(.075, .085, .19), .85), (.016, .08, vec(.035, .04, .09), .9))):
        ridge = base_h + amp * (.5 * value_noise((az + np.pi) / (2 * np.pi) * (7 + k * 4), np.zeros_like(az), 7 + k * 4, 81 + k) + .3 * value_noise((az + np.pi) / (2 * np.pi) * (19 + k * 6), np.zeros_like(az), 19 + k * 6, 93 + k) + .2 * np.abs(np.sin(az * (3 + k))))
        for c in VOLCANOES:                                              # volcano cones rise out of the ridge on the fire side
            cone = np.clip(1 - np.abs(wrap(az - c - k * .07)) / (.20 - .03 * k), 0, 1)
            ridge = np.maximum(ridge, base_h + (.19 + .05 * (2 - k)) * cone ** 1.2)
        mask = (y < ridge) & (y > -.05)
        top = np.clip(1 - (ridge - y) / (.010 + .005 * k), 0, 1)
        col = colour * (1 - fire[..., None] * .2) + vec(.045, .03, .035) * fire[..., None] * .2
        out = col + vec(.32, .40, .58) * (top * snow * cold)[..., None] * .6
        out += vec(.95, .32, .08) * (top * fire ** 1.4)[..., None] * (.6 - k * .12)                  # glowing rim and lava streaks on the fire ridges
        out += vec(.30, .09, .03) * (fire ** 2 * np.clip(1 - y / .07, 0, 1))[..., None] * .7
        rgb[mask] = out[mask]
    # lava streaks running down the cones and sparks at their craters
    for c in VOLCANOES:
        crater = np.exp(-((wrap(az - c - .1) / .012) ** 2 + ((y - .27) / .02) ** 2))
        rgb += crater[..., None] * vec(1.0, .55, .18) * .9
        streak = np.exp(-(wrap(az - c - .1 + .02 * np.sin(y * 90)) / .004) ** 2) * np.clip((.27 - y) / .2, 0, 1) * (y > .05)
        rgb += streak[..., None] * vec(1.0, .40, .12) * .35
    # runic watch towers on the far ridge: lit windows and a few watchfires
    for _ in range(16):
        c = rng.uniform(-np.pi, np.pi); size = rng.uniform(.0035, .008)
        spot = np.exp(-((wrap(az - c) / size) ** 2 + ((y - .06 - rng.uniform(0, .05)) / (size * 1.3)) ** 2))
        rgb += spot[..., None] * (vec(.95, .55, .22) if rng.random() < .7 else vec(.45, .75, 1.0)) * .5
    below = y < -.004
    rgb[below] = (vec(.02, .024, .05) + horizon * .30 * np.exp(y / .04)[..., None])[below]
    return rgb


# --------------------------------------------------------------------------------------------- THUNDERFORGE
FORGE_GLOWS = (-1.57, -2.15, -.95, 1.9)        # azimuths of the forge fires behind the ridges (0 = the start straight heading north; the forge lies west)
STORM_FLASH = (1.25, 2.7, -.25)                # cloud interiors lit by sheet lightning


def thunder_storm(d):
    """A thunderstorm over a mountain forge: slate cloud decks underlit orange by the fires and lit cold from inside by lightning, three storm ridges with snow tops, a far industrial
    skyline with lit windows, red beacons and burning stacks. The lightning bolts themselves are life entries (tf-bolt-*) that blink; the sky only holds the glow of the clouds."""
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    warm = np.zeros_like(y)
    for c in FORGE_GLOWS:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .30))
    hz, lo, mid, up, zen = vec(.50, .31, .28), vec(.21, .22, .33), vec(.12, .125, .21), vec(.07, .075, .14), vec(.032, .035, .075)
    t = h[..., None]
    rgb = np.where(t < .07, hz + (lo - hz) * np.clip(t / .07, 0, 1),
          np.where(t < .26, lo + (mid - lo) * np.clip((t - .07) / .19, 0, 1),
          np.where(t < .60, mid + (up - mid) * np.clip((t - .26) / .34, 0, 1), up + (zen - up) * np.clip((t - .60) / .40, 0, 1))))
    rgb = rgb + (warm ** 1.2 * np.exp(-h / .13))[..., None] * vec(.62, .24, .07)
    # four cloud decks, heavy and dark; the low ones carry the forge glow on their bellies
    rgb = noise_bank(rgb, az, h, .13, .09, 20, 3, .85, vec(.30, .19, .20) * (.50 + warm[..., None] * 1.2), .36)
    rgb = noise_bank(rgb, az, h, .27, .13, 14, 9, .80, vec(.14, .17, .28), .36)
    rgb = noise_bank(rgb, az, h, .45, .17, 10, 17, .74, vec(.09, .11, .20), .36)
    rgb = noise_bank(rgb, az, h, .70, .24, 8, 29, .66, vec(.06, .075, .14), .34)
    # sheet lightning: cold light inside the clouds, patchy
    for k, c in enumerate(STORM_FLASH):
        glow = np.exp(-(wrap(az - c) / .34) ** 2) * np.exp(-((h - .30 - .08 * k) / .20) ** 2)
        cells = .35 + .65 * value_noise((az + np.pi) / (2 * np.pi) * 12, h * 22, 12, 51 + k)
        rgb += (glow * cells)[..., None] * vec(.30, .38, .66) * .8
    # three ridges: far haze-lit, middle, near; snow tops pick up the cold light, the foot glows warm where a fire stands behind
    ridges = []
    for k, (base_h, amp, colour, snow) in enumerate(((.085, .13, vec(.17, .20, .32), .8), (.055, .11, vec(.10, .12, .22), .85), (.02, .09, vec(.05, .06, .12), .9))):
        ridge = base_h + amp * (.5 * value_noise((az + np.pi) / (2 * np.pi) * (6 + k * 4), np.zeros_like(az), 6 + k * 4, 61 + k) + .3 * value_noise((az + np.pi) / (2 * np.pi) * (17 + k * 6), np.zeros_like(az), 17 + k * 6, 73 + k) + .2 * np.abs(np.sin(az * (3 + k))))
        ridges.append((ridge, colour, snow))
    rng = np.random.default_rng(23)
    far, lit_far, red_far, fire_far = mixed_layer(y, az, rng, .10, .10, MIX)
    rgb[far] = (vec(.075, .085, .15) + vec(.34, .12, .05) * (warm[..., None] ** 2) * np.clip(1 - y / .09, 0, 1)[..., None] * .8)[far]
    rgb[lit_far & far] = vec(1.0, .60, .28)
    for k, (ridge, colour, snow) in enumerate(ridges[:2]):
        mask = (y < ridge) & (y > -.05)
        top = np.clip(1 - (ridge - y) / (.008 + .004 * k), 0, 1)
        rgb[mask] = (colour + vec(.34, .38, .52) * (top * snow)[..., None] * .55 + vec(.30, .10, .04) * (warm[..., None] ** 2) * np.clip(1 - y / .06, 0, 1)[..., None] * .6)[mask]
    rng = np.random.default_rng(47)
    mid_l, lit_mid, red_mid, fire_mid = mixed_layer(y, az, rng, .13, .13, MIX)
    rgb[mid_l] = (vec(.045, .055, .105) + vec(.30, .10, .04) * (warm[..., None] ** 2) * np.clip(1 - y / .075, 0, 1)[..., None] * .75)[mid_l]
    rgb[lit_mid & mid_l] = vec(1.0, .62, .30)
    rgb[red_mid & ~mid_l] = vec(.95, .12, .10)
    ridge, colour, snow = ridges[2]
    mask = (y < ridge) & (y > -.05)
    top = np.clip(1 - (ridge - y) / .02, 0, 1)
    rgb[mask] = (colour + vec(.22, .28, .46) * (top * snow)[..., None] * .5 + vec(.22, .07, .03) * (warm[..., None] ** 2) * np.clip(1 - y / .05, 0, 1)[..., None] * .55)[mask]
    rgb += (fire_mid * .9 + fire_far * .7)[..., None] * vec(1.0, .52, .16) * .9
    below = y < -.004
    rgb[below] = (vec(.02, .024, .05) + hz * .25 * np.exp(y / .035)[..., None])[below]
    return rgb


SKIES = {'frostfire_dual': frostfire_dual, 'razorline_dusk': razorline_dusk, 'cathedral_vault': cathedral_vault, 'thunder_storm': thunder_storm}


def generate(name, size=1024):
    parts = {face: SKIES[name](d) for face, d in faces(size)}
    save(name.replace('_', '-'), parts, size)
    print('wrote', name)


if __name__ == '__main__':
    for name in sys.argv[1:] or SKIES:
        generate(name)
