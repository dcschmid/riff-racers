#!/usr/bin/env python3
"""Colour-vision simulation of screenshots (S5-34): Machado, Oliveira and Fernandes 2009, severity 1.0 (complete loss), applied in linear RGB, plus a luminance (greyscale) version.

  python3 tools/validation/colour_sim.py <out dir> <image> [image ...]

Writes one sheet per image: top-left deuteranopia, top-right protanopia, bottom-left tritanopia, bottom-right greyscale (each half size). A simulation of the picture, not a clinical test."""
import sys
from pathlib import Path
import numpy as np
from PIL import Image

MATRICES = {
    'deuteranopia': [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
    'protanopia': [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
    'tritanopia': [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
}


def to_linear(a): return np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
def to_srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, None), 1 / 2.4) - 0.055)


def simulate(image, name):
    a = to_linear(np.asarray(image.convert('RGB'), dtype=np.float64) / 255.0)
    if name == 'greyscale':
        y = a @ np.array([0.2126, 0.7152, 0.0722])
        out = np.stack([y, y, y], axis=-1)
    else:
        out = a @ np.array(MATRICES[name]).T
    return Image.fromarray((np.clip(to_srgb(np.clip(out, 0, 1)), 0, 1) * 255 + .5).astype(np.uint8))


def sheet(path, out):
    image = Image.open(path).convert('RGB')
    w, h = image.size
    canvas = Image.new('RGB', (w, h))
    for i, name in enumerate(('deuteranopia', 'protanopia', 'tritanopia', 'greyscale')):
        canvas.paste(simulate(image, name).resize((w // 2, h // 2), Image.LANCZOS), ((i % 2) * (w // 2), (i // 2) * (h // 2)))
    canvas.save(out)


if __name__ == '__main__':
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    for item in sys.argv[2:]:
        sheet(item, out / (Path(item).stem + '-colour-sim.png'))
    print(f'COLOUR SIM wrote {len(sys.argv) - 2} sheets to {out}')
