#!/usr/bin/env python3
"""Sprint 3 / AP-15: compare two runs of tools/vfx_razor_look.py (the same track, the same shots by race second): `off` (racing.cap_fx_arena_off=1) against `on`, and measure WHERE the effect is in the picture.

  tools/vfx_diff_compare.py --off DIR --on DIR [--out FILE.jpg] [--shots t_42p2,t_44p2] [--roi x0,y0,x1,y1] [--threshold 28] [--json OUT] [--crop-width 640]
  tools/vfx_diff_compare.py --pairs OFF.png:ON.png,OFF.png:ON.png ... [--out FILE.jpg] [--json OUT]       (stills cut from two films of tools/vfx_razor_ab.py at the same HUD clock)

The race is deterministic (seed 731, a restart-free single take, the effects write nothing to it), so a still of `off` and a still of `on` that were cut at the same race second show the same moment of the race. The shots'
race seconds are in the runs' json files (the look tool writes the game's own clock of every still): a pair whose clocks differ by more than `--max-dt` seconds (default 0.06) is reported as NOT PAIRED and measured
nowhere. For every pair the tool writes one row, `off | on | difference` (the difference is the largest channel difference of a pixel, amplified 4x), and measures, in the part of the picture that the HUD does not cover
(`--roi`, fractions of the picture: the scene between the position panel, the clock, the map and the speed read-out):
  changed   the share of the region's pixels that differ by more than `--threshold` levels (0..255): the screen area the effect covers, an upper bound for its overdraw (each changed pixel is drawn by at least one
            particle quad or lit by it; how many layers lie over it is NOT MEASURED here)
  box       the bounding box of the changed pixels (pixels), to say where the effect is: beside the road, over the road, over the kart
  luma      the mean luminance change of the changed pixels (signed: positive = brighter with the effect)
  road      the change in the road band in front of the kart (the lower middle of the picture, where the lane the player drives is): a clean number for "the effect does not cover the road"
  brighter  the share of the region that is brighter WITH the effect by more than `--threshold` levels of luminance after the blur (the additive sparks and the pale puff only ever add light; a camera that
            moved by a hair or a raindrop changes edges both ways and a blur of 9 px takes the thin ones out): the screen area the effect covers, in the picture and in the road band
Rain and lightning are random in every run, so a difference picture of two runs always shows some of them; the numbers are only read where the pictures show the effect (they are in the same document).
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image

ROI = (0.05, 0.12, 0.80, 0.86)      # x0, y0, x1, y1 as fractions: the scene between the HUD's panels
ROAD = (0.30, 0.55, 0.70, 0.80)     # the road band in front of the kart


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.int16)


def clip(img, frac):
    h, w, _ = img.shape
    return img[int(h * frac[1]):int(h * frac[3]), int(w * frac[0]):int(w * frac[2])]


def shot_table(run_dir, label):
    data = json.loads((Path(run_dir) / ('%s.json' % label)).read_text())
    return {s['name'][len(label) + 1:]: s for s in data['shots'] if s.get('ok')}


def clock_diff(a, b):
    """The HUD race clock of the two stills (the crop x 1040-1230, y 40-80 of a 1280x720 picture, scaled to the picture): the mean absolute difference. Two stills of the same instant have the same digits (about 0),
    a stale screenshot (an older frame than the one the shot was cut for) has other digits (clearly more): the game's own race clock is the pairing check, not the wall clock or the json."""
    h, w, _ = a.shape
    box = (int(w * 1040 / 1280), int(h * 40 / 720), int(w * 1230 / 1280), int(h * 80 / 720))
    ca, cb = a[box[1]:box[3], box[0]:box[2]], b[box[1]:box[3], box[0]:box[2]]
    return float(np.abs(ca - cb).mean())


def blur(img, k):
    """A box blur of k pixels (separable): the effects measured here are blobs (a puff, a spray of sparks), the differences of a camera that moved by a hair between two runs and the rain are thin edges."""
    out = img.astype(np.float32)
    kernel = np.ones(k, dtype=np.float32) / k
    out = np.apply_along_axis(lambda m: np.convolve(m, kernel, mode='same'), 0, out)
    return np.apply_along_axis(lambda m: np.convolve(m, kernel, mode='same'), 1, out)


def measure(a, b, roi, threshold, soften):
    if soften > 1:
        a, b = blur(a, soften), blur(b, soften)
    diff = np.abs(a - b).max(axis=2)
    ra, rb, rd = clip(a, roi), clip(b, roi), clip(diff[..., None], roi)[..., 0]
    mask = rd > threshold
    out = {'changed_pct': round(float(mask.mean()) * 100, 3), 'changed_px': int(mask.sum())}
    luma = lambda im: im[..., 0] * .299 + im[..., 1] * .587 + im[..., 2] * .114
    gain = luma(b) - luma(a)
    bright = clip(gain[..., None], roi)[..., 0] > threshold
    out['brighter_pct'] = round(float(bright.mean()) * 100, 3)
    out['brighter_px'] = int(bright.sum())
    if bright.any():
        ys, xs = np.nonzero(bright)
        h, w = gain.shape
        out['brighter_box'] = [int(xs.min()) + int(w * roi[0]), int(ys.min()) + int(h * roi[1]), int(xs.max()) + int(w * roi[0]), int(ys.max()) + int(h * roi[1])]
    else:
        out['brighter_box'] = None
    out['road_brighter_pct'] = round(float((clip(gain[..., None], ROAD)[..., 0] > threshold).mean()) * 100, 3)
    if mask.any():
        ys, xs = np.nonzero(mask)
        h, w, _ = a.shape
        x0, y0 = int(w * roi[0]), int(h * roi[1])
        out['box'] = [int(xs.min()) + x0, int(ys.min()) + y0, int(xs.max()) + x0, int(ys.max()) + y0]
        luma_a = (ra[..., 0] * .299 + ra[..., 1] * .587 + ra[..., 2] * .114)[mask]
        luma_b = (rb[..., 0] * .299 + rb[..., 1] * .587 + rb[..., 2] * .114)[mask]
        out['luma_change'] = round(float((luma_b - luma_a).mean()), 1)
    else:
        out['box'] = None
        out['luma_change'] = 0.0
    road = clip(diff[..., None], ROAD)[..., 0]
    out['road_changed_pct'] = round(float((road > threshold).mean()) * 100, 3)
    return out, diff


def tile_of(a, b, diff):
    amp = np.clip(diff * 4, 0, 255).astype(np.uint8)
    return Image.fromarray(a.astype(np.uint8)), Image.fromarray(b.astype(np.uint8)), Image.fromarray(np.stack([amp] * 3, axis=2))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--off')
    ap.add_argument('--on')
    ap.add_argument('--pairs', help='OFF.png:ON.png[,OFF.png:ON.png...] instead of two run directories')
    ap.add_argument('--out')
    ap.add_argument('--shots')
    ap.add_argument('--roi', default=','.join(str(x) for x in ROI))
    ap.add_argument('--threshold', type=int, default=28)
    ap.add_argument('--max-dt', type=float, default=0.06)
    ap.add_argument('--json')
    ap.add_argument('--crop-width', type=int, default=640)
    ap.add_argument('--soften', type=int, default=9, help='box blur in pixels before the difference (default 9; 1 = none)')
    ap.add_argument('--max-clock', type=float, default=9.0, help='HUD clock crops that differ by more than this (mean level) are not the same instant: NOT PAIRED')
    args = ap.parse_args()
    roi = tuple(float(x) for x in args.roi.split(','))
    rows, tiles = [], []
    if args.pairs:
        for pair in args.pairs.split(','):
            fa, fb = pair.split(':')
            a, b = load(fa), load(fb)
            cd = clock_diff(a, b)
            row = {'shot': Path(fb).stem, 'hud_clock_diff': round(cd, 1)}
            if cd > args.max_clock:
                row.update({'paired': False, 'why': 'the HUD clocks differ (crop difference %.1f): NOT PAIRED' % cd})
            else:
                m, diff = measure(a, b, roi, args.threshold, args.soften)
                row.update(m)
                row['paired'] = True
                tiles.append(tile_of(a, b, diff))
            rows.append(row)
    else:
        if not (args.off and args.on):
            ap.error('--off and --on, or --pairs')
        off, on = Path(args.off), Path(args.on)
        t_off, t_on = shot_table(off, 'off'), shot_table(on, 'on')
        names = args.shots.split(',') if args.shots else sorted(set(t_off) & set(t_on), key=lambda n: (n.split('_')[0], float(n.split('_')[1].replace('p', '.'))))
        for name in names:
            if name not in t_off or name not in t_on:
                rows.append({'shot': name, 'paired': False, 'why': 'a still is missing'})
                continue
            dt = abs(t_off[name]['race_t'] - t_on[name]['race_t'])
            row = {'shot': name, 'race_t_off': t_off[name]['race_t'], 'race_t_on': t_on[name]['race_t'], 'dt': round(dt, 3), 'distance_on': t_on[name].get('distance')}
            a, b = load(off / ('off_%s.png' % name)), load(on / ('on_%s.png' % name))
            cd = clock_diff(a, b)
            row['hud_clock_diff'] = round(cd, 1)
            if dt > args.max_dt:
                row.update({'paired': False, 'why': 'the race clocks differ by %.2f s (NOT PAIRED, not measured)' % dt})
            elif cd > args.max_clock:
                row.update({'paired': False, 'why': 'the HUD clocks of the two stills differ (crop difference %.1f): one of them is a stale frame (NOT PAIRED, not measured)' % cd})
            else:
                m, diff = measure(a, b, roi, args.threshold, args.soften)
                row.update(m)
                row['paired'] = True
                tiles.append(tile_of(a, b, diff))
            rows.append(row)
    for r in rows:
        if r['paired']:
            print('%-24s clock %4.1f  brighter %6.3f %% (%6d px) box %-26s road band %6.3f %%   changed %6.3f %%  road %6.3f %%' % (r['shot'], r['hud_clock_diff'], r['brighter_pct'], r['brighter_px'], r['brighter_box'], r['road_brighter_pct'], r['changed_pct'], r['road_changed_pct']))
        else:
            print('%-24s %s' % (r['shot'], r['why']))
    if args.json:
        Path(args.json).write_text(json.dumps(rows, indent=1))
    if args.out and tiles:
        w = args.crop_width
        h = int(w * tiles[0][0].height / tiles[0][0].width)
        sheet = Image.new('RGB', (w * 3, h * len(tiles)))
        for i, row in enumerate(tiles):
            for j, im in enumerate(row):
                sheet.paste(im.resize((w, h)), (j * w, i * h))
        sheet.save(args.out, quality=88)
        print(args.out, 'rows:', ', '.join(r['shot'] for r in rows if r['paired']), ' columns: off | on | difference x4')


if __name__ == '__main__':
    main()
