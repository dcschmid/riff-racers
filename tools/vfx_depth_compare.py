#!/usr/bin/env python3
"""Sprint 3 / AP-14: compare two runs of tools/vfx_razor_look.py (the same track, the same shots by lap metre): `off` (racing.cap_fx_arena_off=1) against `on`.

  tools/vfx_depth_compare.py --off DIR --on DIR [--out FILE.jpg] [--shots d_66,d_282,...] [--json OUT]

For every shot both stills are put side by side (off | on) and two numbers are measured on the pair, in the part of the picture that the HUD does not cover:
  motes   the number of warm, bright, saturated pixels (the ember motes and the world's own flames: the flames are the same in both stills) in the upper half
  glass   the mean luminance and the mean of blue minus red on the lower road region, where the light pools of the glazed bays fall
The stills of the two runs are cut at the same lap metre of the same kart, not at the same instant: the field has moved on by a few tenths of a second, so a difference is only read where it is far
above the difference of two stills of the same moment (the `noise` column: the same measure on the regions the effects cannot reach, the lower corners).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.int16)


def warm_count(img):
    h, w, _ = img.shape
    region = img[int(h * .04):int(h * .50), int(w * .26):int(w * .76)]      # the middle of the upper half: no HUD panels
    r, g, b = region[..., 0], region[..., 1], region[..., 2]
    return int(((r > 205) & (g > 95) & (g < 200) & (b < 115) & (r - b > 110)).sum())


def road_stats(img):
    h, w, _ = img.shape
    region = img[int(h * .50):int(h * .78), int(w * .30):int(w * .70)].astype(np.float32)
    luma = region[..., 0] * .299 + region[..., 1] * .587 + region[..., 2] * .114
    return float(luma.mean()), float((region[..., 2] - region[..., 0]).mean())


def corners(img):
    h, w, _ = img.shape
    a = img[int(h * .55):int(h * .62), :int(w * .12)].astype(np.float32).mean()
    b = img[int(h * .55):int(h * .62), int(w * .88):].astype(np.float32).mean()
    return float((a + b) / 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--off', required=True)
    ap.add_argument('--on', required=True)
    ap.add_argument('--out')
    ap.add_argument('--shots')
    ap.add_argument('--json')
    args = ap.parse_args()
    off, on = Path(args.off), Path(args.on)
    names = sorted({p.stem.split('_', 1)[1] for p in off.glob('off_*.png')}, key=lambda s: int(''.join(c for c in s.split('_')[1] if c.isdigit()) or 0))
    if args.shots:
        names = args.shots.split(',')
    rows = []
    tiles = []
    for name in names:
        a, b = load(off / ('off_%s.png' % name)), load(on / ('on_%s.png' % name))
        la, ba = road_stats(a)
        lb, bb = road_stats(b)
        rows.append({'shot': name, 'warm_off': warm_count(a), 'warm_on': warm_count(b), 'road_luma_off': round(la, 2), 'road_luma_on': round(lb, 2), 'road_blue_minus_red_off': round(ba, 2),
                     'road_blue_minus_red_on': round(bb, 2), 'corner_off': round(corners(a), 2), 'corner_on': round(corners(b), 2)})
        tiles.append((Image.fromarray(a.astype(np.uint8)), Image.fromarray(b.astype(np.uint8))))
    for r in rows:
        print('%-10s warm %5d -> %5d   road luma %6.2f -> %6.2f   blue-red %6.2f -> %6.2f   corners %6.2f -> %6.2f' % (r['shot'], r['warm_off'], r['warm_on'], r['road_luma_off'], r['road_luma_on'],
              r['road_blue_minus_red_off'], r['road_blue_minus_red_on'], r['corner_off'], r['corner_on']))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))
    if args.out and tiles:
        w, h = 640, 360
        sheet = Image.new('RGB', (w * 2, h * len(tiles)))
        for i, (a, b) in enumerate(tiles):
            sheet.paste(a.resize((w, h)), (0, i * h))
            sheet.paste(b.resize((w, h)), (w, i * h))
        sheet.save(args.out, quality=88)
        print(args.out, 'rows:', ', '.join(names), ' columns: off | on')


if __name__ == '__main__':
    main()
