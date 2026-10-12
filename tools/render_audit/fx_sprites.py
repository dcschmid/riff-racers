#!/usr/bin/env python3
"""Original particle sprites of Rendering 2.0 (deterministic, procedural, no external art).

  python3 tools/render_audit/fx_sprites.py

Writes assets/processed/fx/{glow,ember,flame,smoke_a,smoke_b,spark,rain,snow}.png (RGBA, premultiplied-friendly white
sprites tinted by the emitters). Layers follow the skybox recipe: analytic falloffs shaped by value noise.
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'assets/processed/fx'


def grid(w, h):
    x = (np.arange(w) + .5) / w * 2 - 1
    y = (np.arange(h) + .5) / h * 2 - 1
    return np.meshgrid(x, -y)


def save(name, alpha, rgb=(1.0, 1.0, 1.0)):
    alpha = np.clip(alpha, 0, 1)
    img = np.zeros(alpha.shape + (4,), np.float32)
    for i, c in enumerate(rgb):
        img[..., i] = c
    img[..., 3] = alpha
    OUT.mkdir(parents=True, exist_ok=True)
    Image.fromarray((img * 255 + .5).astype(np.uint8)).save(OUT / (name + '.png'))


def value_noise(x, y, seed):
    """Smooth value noise on an integer lattice (deterministic for a seed)."""
    rng = np.random.default_rng(int(seed * 1000) % 2**31)
    lattice = rng.random((64, 64))
    xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = x - xi, y - yi
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    def g(a, b): return lattice[b % 64, a % 64]
    top = g(xi, yi) * (1 - fx) + g(xi + 1, yi) * fx
    bottom = g(xi, yi + 1) * (1 - fx) + g(xi + 1, yi + 1) * fx
    return top * (1 - fy) + bottom * fy


def build():
    x, y = grid(64, 64)
    r = np.sqrt(x * x + y * y)
    save('glow', (1 - r).clip(0, 1) ** 2.2)
    save('ember', np.clip(1.6 * (1 - r / .55), 0, 1) ** 1.5 + .35 * (1 - r).clip(0, 1) ** 3)
    # flame lick: a teardrop narrowing upward, wobbling edge, hot core
    x2, y2 = grid(64, 96)
    t = (1 - y2) / 2                                   # 0 at the top, 1 at the bottom
    width = np.sin(np.clip(t, 0, 1) * np.pi * .92) ** .8 * (.42 + .22 * t)
    wob = .06 * np.sin(y2 * 7 + 1.3) * (1 - t)
    d = np.abs(x2 - wob) / np.maximum(width, .02)
    save('flame', np.clip(1 - d, 0, 1) ** .8 * np.clip(t * 6, 0, 1))
    for name, seed in (('smoke_a', 3.1), ('smoke_b', 11.7)):
        sx, sy = grid(64, 64)
        sr = np.sqrt(sx * sx + sy * sy)
        n = value_noise(sx * 2.3 + 8, sy * 2.3 + 8, seed) * .6 + value_noise(sx * 5.1 + 8, sy * 5.1 + 8, seed + 1) * .4
        save(name, np.clip((1 - sr) * 1.35 + (n - .5) * .75, 0, 1) ** 1.2 * .9)
    sx, sy = grid(16, 64)
    streak = np.clip(1 - np.abs(sx) / (.25 + .75 * ((sy + 1) / 2) ** 2), 0, 1) * np.clip(1 - np.abs(sy), 0, 1) ** .6
    save('spark', streak)
    # rain: a thin streak, brightest in the middle and fading at both ends (the quad keeps the 1:8 aspect, so it stays hair-thin)
    rx, ry = grid(8, 64)
    save('rain', np.clip(1 - np.abs(rx) / .7, 0, 1) ** 1.2 * np.sin(np.pi * (ry + 1) / 2) ** .7, (.78, .88, 1.0))
    # snow: a soft round flake with a brighter core (flat quads at several yaw angles read as drifting flakes from every side)
    sx, sy = grid(32, 32)
    sr = np.sqrt(sx * sx + sy * sy)
    save('snow', np.clip(1 - sr, 0, 1) ** .7 * (.55 + .45 * np.clip(1 - sr * 2.2, 0, 1)), (.93, .97, 1.0))
    print('wrote', sorted(p.name for p in OUT.glob('*.png')))


if __name__ == '__main__':
    build()
