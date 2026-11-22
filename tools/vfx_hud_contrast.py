#!/usr/bin/env python3
"""Sprint 3 / AP-21: how bright is the picture BEHIND the race information? The HUD is drawn on top of the world (a world effect can never cover it); what an effect CAN do is light the ground the HUD
text stands on. This reads the pictures of tools/vfx_visibility_matrix.py (every picture is exactly what the player sees) and, for the four read-outs that matter, reports the relative luminance
(sRGB linearised, 0.2126 R + 0.7152 G + 0.0722 B) of the zone around each read-out, as the 25th percentile of the zone's pixels (the white digits and letters are the top of the zone's range, the dark
outline the bottom; the 25th percentile is the ground between them). White text (L = 1.0) on a ground of L has the contrast (1.05) / (L + 0.05); WCAG's 3:1 for large text means L <= 0.30.
The HUD is Sprint 2's: this measures what the effects of the track do to it, it changes nothing.

  python3 tools/vfx_hud_contrast.py DIR [DIR ...] [--json FILE]            DIR = a matrix root (build/ap23/shots) or one run

Zones (in pixels at 1280 wide, measured from their own corner, so they hold at 1280 x 720 and 1280 x 800):
  position   left 20..200, top 20..160            (place and lap)
  time       right 30..290, top 30..170           (race time, lap time)
  speed      right 30..280, bottom 20..180        (speed and speed bar)
  callout    centre +-190, top 40..140            (position gained / lost, final lap, wrong way, tyre damage: only where a callout shows; reported, but a picture without one measures the sky)
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ZONES = {
    'position': lambda w, h: (20, 20, 200, 160),
    'time': lambda w, h: (w - 290, 30, w - 30, 170),
    'speed': lambda w, h: (w - 280, h - 180, w - 30, h - 20),
    'callout': lambda w, h: (w // 2 - 190, 40, w // 2 + 190, 140),
}
LIMIT = 0.30


def linear(channel):
    c = channel / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def zone_levels(path):
    image = np.asarray(Image.open(path).convert('RGB'), dtype=np.float32)
    lum = 0.2126 * linear(image[..., 0]) + 0.7152 * linear(image[..., 1]) + 0.0722 * linear(image[..., 2])
    h, w = lum.shape
    out = {}
    for name, box in ZONES.items():
        x0, y0, x1, y1 = box(w, h)
        out[name] = round(float(np.percentile(lum[y0:y1, x0:x1], 25)), 4)
    return out


def runs(paths):
    found = []
    for p in paths:
        path = Path(p)
        found += [e.parent for e in sorted(path.rglob('e.json'))] if path.is_dir() else []
    return found


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('dirs', nargs='+')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    rows = []
    for run in runs(args.dirs):
        data = json.loads((run / 'e.json').read_text())
        for s in data['shots']:
            if not s.get('ok'):
                continue
            levels = zone_levels(run / (s['name'] + '.png'))
            rows.append({'run': run.name, 'track': data['track'], 'shot': s['name'], 'race_t': s.get('race_t'), **levels})
    print('%-18s %-18s %9s %9s %9s %9s %9s' % ('track', 'run', 'pictures', 'position', 'time', 'speed', 'callout'))
    summary = {}
    for track in sorted({r['track'] for r in rows}):
        for run in sorted({r['run'] for r in rows if r['track'] == track}):
            sel = [r for r in rows if r['track'] == track and r['run'] == run]
            summary[(track, run)] = {z: {'max': max(r[z] for r in sel), 'over': sum(1 for r in sel if r[z] > LIMIT)} for z in ZONES}
            print('%-18s %-18s %9d %s' % (track, run, len(sel), ' '.join('%4.2f/%-3d ' % (summary[(track, run)][z]['max'], summary[(track, run)][z]['over']) for z in ZONES)))
    print('(per zone: the largest 25th-percentile luminance of any picture / how many pictures are above %.2f)' % LIMIT)
    if args.json:
        Path(args.json).write_text(json.dumps({'limit': LIMIT, 'zones': list(ZONES), 'rows': rows}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
