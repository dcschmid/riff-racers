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
def razorline_dusk(d):
    y = d[:, :, 1]; az = np.arctan2(d[:, :, 0], d[:, :, 2]); h = np.clip(y, 0, 1)
    glows = (-2.6, -.5, 1.2, 2.5)
    warm = np.zeros_like(y)
    for c in glows:
        warm = np.maximum(warm, np.exp(-wrap(az - c) ** 2 / .22))
    cool = vec(.17, .035, .075); hot = vec(.62, .12, .09)
    horizon = cool + (hot - cool) * (warm * .75)[..., None]
    rgb = gradient(h, horizon, vec(.11, .028, .085), vec(.014, .012, .045), .2, .55)
    rgb += (warm ** 2 * np.exp(-h / .08))[..., None] * vec(.22, .06, .03)
    rgb = noise_bank(rgb, az, h, .08, .06, 22, 3, .7, vec(.40, .10, .10) * (.5 + warm[..., None] * .6))
    rgb = noise_bank(rgb, az, h, .22, .08, 14, 9, .45, vec(.16, .06, .14))
    # Searchlight fans: red and white, narrow, rising from the stage glows.
    for gi, c in enumerate(glows):
        for k, tilt in enumerate((-.7, -.25, .2, .65)):
            delta = wrap(az - (c + (k - 1.5) * .06) - tilt * h)
            beam = np.exp(-(delta / (.003 + .016 * h)) ** 2) * np.clip((h - .04) / .05, 0, 1) * np.exp(-h / .38)
            rgb += beam[..., None] * [vec(.34, .08, .09), vec(.22, .20, .21), vec(.30, .05, .15)][(gi + k) % 3]
    stars(rgb, az, h, .9972, .42, (.10, .08, .12))
    rng = np.random.default_rng(11)
    far, lit_far, red_far = silhouette_layer(y, az, rng, vec(.05, .025, .06), ['block', 'block', 'block', 'tank', 'crane', 'tower', 'spire'], .8, .1)
    base = vec(.045, .022, .06)
    edge = vec(.30, .08, .07) * warm[..., None] ** 2
    rgb[far] = (base + edge * np.clip(1 - y / .06, 0, 1)[..., None] * .4)[far]
    rgb[lit_far & far] = vec(.95, .45, .20)
    rgb[red_far & ~far] = vec(.95, .12, .10)
    below = y < -.004
    rgb[below & ~far] = (vec(.04, .02, .035) + horizon * .35 * np.exp(y / .035)[..., None])[below & ~far]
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
