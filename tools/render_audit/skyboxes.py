#!/usr/bin/env python3
"""Original per-track cubemaps for Metal World 1 (deterministic, ray-direction based; no external art).

  python3 tools/render_audit/skyboxes.py [razorline_dusk machine_smog cathedral_vault frostfire_night]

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
            fx, fy = hb + hs, np.hypot(dx / .022, (y - (hb + hs + .004)) / .016)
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


# --------------------------------------------------------------------------------------------- MACHINE
def machine_smog(d):
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    glows = (-2.2, -.6, .9, 2.4)
    warm = np.zeros_like(y)
    for c in glows:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .35))
    horizon = vec(.12, .095, .075) + (vec(.58, .30, .10) - vec(.12, .095, .075)) * (warm * .8)[..., None]
    rgb = gradient(h, horizon, vec(.085, .07, .07), vec(.025, .03, .04), .18, .5)
    rgb += (warm ** 2 * np.exp(-h / .09))[..., None] * vec(.2, .10, .03)
    # Heavy smog ceiling: three banks, teal-grey high up, sodium-lit low.
    rgb = noise_bank(rgb, az, h, .06, .07, 20, 4, .8, vec(.34, .20, .10) * (.45 + warm[..., None]), .36)
    rgb = noise_bank(rgb, az, h, .17, .09, 14, 7, .65, vec(.10, .13, .14), .38)
    rgb = noise_bank(rgb, az, h, .32, .12, 9, 13, .5, vec(.05, .075, .085), .4)
    rng = np.random.default_rng(23)
    far, lit, red = silhouette_layer(y, az, rng, vec(.05, .045, .05), ['block', 'block', 'tank', 'tank', 'chimney', 'chimney', 'tower', 'crane'], .9, .12)
    plume_edge = np.zeros_like(y)
    rgb[far] = (vec(.04, .036, .045) + vec(.26, .13, .05) * warm[..., None] ** 2 * np.clip(1 - y / .07, 0, 1)[..., None] * .5)[far]
    rgb[lit & far] = vec(.95, .55, .15)
    rgb[red & ~far] = vec(.9, .15, .1)
    # Steam plumes from the chimneys: soft columns lit sodium on one side.
    for k in range(9):
        c = -np.pi + k * np.pi * 2 / 9 + .21
        col = np.exp(-(wrap(az - c) / (.02 + .05 * h)) ** 2) * np.exp(-((h - .09) / .09) ** 2) * (value_noise((az + np.pi) * 11, h * 40, 11, 31 + k) > .38)
        rgb = rgb * (1 - .5 * col[..., None]) + vec(.20, .15, .11) * .5 * col[..., None]
    below = y < -.004
    rgb[below & ~far] = (vec(.04, .035, .04) + horizon * .3 * np.exp(y / .035)[..., None])[below & ~far]
    return rgb


# --------------------------------------------------------------------------------------------- CATHEDRAL
def cathedral_vault(d):
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    glows = (-2.4, -.4, 1.5)
    warm = np.zeros_like(y)
    for c in glows:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .5))
    horizon = vec(.06, .035, .03) + (vec(.50, .13, .035) - vec(.06, .035, .03)) * (warm * .9)[..., None]
    rgb = gradient(h, horizon, vec(.05, .028, .03), vec(.008, .006, .01), .3, .7)
    rgb += (warm ** 1.5 * np.exp(-h / .16))[..., None] * vec(.2, .055, .015)
    # Drifting ash and furnace smoke in the vault: dark bands lit from below.
    rgb = noise_bank(rgb, az, h, .12, .10, 18, 5, .65, vec(.22, .07, .03) * (.35 + warm[..., None]), .36)
    rgb = noise_bank(rgb, az, h, .38, .16, 12, 8, .5, vec(.05, .03, .03), .4)
    # Gothic ribs: pointed arches on the horizon ring, ember light shining through every other bay.
    bays = 12
    cell = (az + np.pi) / (2 * np.pi) * bays
    local = (cell % 1.0) * 2 - 1
    arch_top = .50
    inside = (np.abs(local) < 1 - (h / arch_top) ** 1.6 * 1.0) & (h < arch_top)
    rib = (np.abs(np.abs(local) - (1 - (h / arch_top) ** 1.6)) < .045) & (h < arch_top + .02)
    bay_id = np.floor(cell).astype(int)
    glowing = (bay_id % 2 == 0)
    rgb = np.where((inside & glowing)[..., None], rgb * .55 + vec(.30, .09, .03) * (.4 + .6 * np.exp(-h / .3))[..., None], rgb)
    rgb = np.where((rib & (h > .01))[..., None], vec(.018, .014, .016), rgb)
    pillar = (np.abs(np.abs(local) - 1) < .05) & (y > 0)
    rgb = np.where(pillar[..., None], vec(.015, .012, .014), rgb)
    below = y < -.004
    rgb[below] = (vec(.03, .02, .02) + horizon * .4 * np.exp(y / .04)[..., None])[below]
    return rgb


# --------------------------------------------------------------------------------------------- FROSTFIRE
def frostfire_night(d):
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    horizon = vec(.075, .13, .24)
    rgb = gradient(h, horizon, vec(.03, .06, .15), vec(.006, .014, .055), .25, .6)
    # Aurora: two slow curtains in green-teal, tinted violet at the top edge.
    for seed, centre, tilt, width in ((3, .34, .5, .09), (7, .46, -.4, .06)):
        wave = .06 * np.sin(az * 3 + seed) + .035 * np.sin(az * 7 + seed * 2.1) + .02 * value_noise((az + np.pi) * 5, np.zeros_like(az), 5, seed)
        band = np.exp(-((h - centre - wave) / width) ** 2) * (.5 + .5 * np.sin(az * 11 + h * 40 + seed))
        rays = (.55 + .45 * value_noise((az + np.pi) * 40, h * 4, 40, seed + 40))
        rgb += (band * rays * .55)[..., None] * (vec(.10, .55, .38) * (1 - np.clip((h - centre) / width, 0, 1))[..., None] + vec(.28, .18, .55) * np.clip((h - centre) / width, 0, 1)[..., None]) * .55
    stars(rgb, az, h, .9945, .12, (.20, .22, .30), 300)
    moon = np.exp(-(np.hypot(wrap(az + 2.2), (h - .46) * 1.4) / .045) ** 2)
    rgb += moon[..., None] * vec(.55, .62, .78)
    rgb += np.exp(-(np.hypot(wrap(az + 2.2), (h - .46) * 1.4) / .22) ** 2)[..., None] * vec(.03, .045, .07)
    # Layered mountain ridges: far (hazy blue), mid, near (dark, snow-lit tops facing the moon).
    for k, (base_h, amp, colour, snow) in enumerate(((.075, .09, vec(.06, .10, .19), .5), (.045, .075, vec(.035, .06, .12), .6), (.015, .06, vec(.018, .03, .062), .75))):
        ridge = base_h + amp * (.5 * value_noise((az + np.pi) / (2 * np.pi) * (7 + k * 4), np.zeros_like(az), 7 + k * 4, 41 + k) + .3 * value_noise((az + np.pi) / (2 * np.pi) * (19 + k * 6), np.zeros_like(az), 19 + k * 6, 53 + k) + .2 * np.abs(np.sin(az * (3 + k))))
        mask = (y < ridge) & (y > -.05)
        top = np.clip(1 - (ridge - y) / (.012 + .006 * k), 0, 1)
        lightness = np.exp(-(wrap(az + 2.2) / .9) ** 2)
        rgb[mask] = (colour + vec(.30, .38, .52) * (top * lightness * snow)[..., None])[mask]
    # Distant warm halls and watchfires on the far ridge.
    rng = np.random.default_rng(5)
    for _ in range(14):
        c = rng.uniform(-np.pi, np.pi); size = rng.uniform(.0035, .007)
        spot = np.exp(-((wrap(az - c) / size) ** 2 + ((y - .055 - rng.uniform(0, .05)) / (size * 1.2)) ** 2))
        rgb += spot[..., None] * vec(.95, .48, .16) * .55
    below = y < -.004
    rgb[below] = (vec(.012, .02, .045) + horizon * .35 * np.exp(y / .04)[..., None])[below]
    return rgb


SKIES = {'razorline_dusk': razorline_dusk, 'machine_smog': machine_smog, 'cathedral_vault': cathedral_vault, 'frostfire_night': frostfire_night}


def generate(name, size=1024):
    parts = {face: SKIES[name](d) for face, d in faces(size)}
    save(name.replace('_', '-'), parts, size)
    print('wrote', name)


if __name__ == '__main__':
    for name in sys.argv[1:] or SKIES:
        generate(name)
