#!/usr/bin/env python3
"""Sprint 3 / AP-18: how much brighter the picture is with the arena's swell than without, from the two films of a stage scene (tools/vfx_razor_ab.py, scenes `stage_*`: the same build, the same seed, the swell
on and off). The films are aligned by the HUD clock (the race second of the LAST frame of each film, read from `... hud` calibration picture), the same way as the stills of the other packages.
For every time: the mean luminance of the picture (or of a crop) with and without, their ratio, and the mean absolute difference of the two pictures. A CONTROL time in the countdown (before GO) is part of the
default list: nothing differs there, so the difference at the control time is the noise of the method (and of any drift of the autoplay AI, which grows after GO: the differences after GO are NOT pure swell).
  python3 tools/vfx_stage_luma.py --on A_on.mp4 --off A_off.mp4 --on-last 6.38 --off-last 6.31 [--times -0.5,0.3,0.6,1,2,4] [--crop x,y,w,h] [--json out.json]
  (a film that ends on the result screen: --on-first 88.98 --off-first 89.08, the race second of the first frame)
"""
import argparse
import json
import subprocess
import sys

import numpy as np


def frames(path, crop):
    vf = 'format=gray' if not crop else 'crop=%d:%d:%d:%d,format=gray' % (crop[2], crop[3], crop[0], crop[1])
    probe = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0:s=x', path], capture_output=True, text=True).stdout.strip()
    width, height = (int(v) for v in probe.split('x'))
    w, h = (crop[2], crop[3]) if crop else (width, height)
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', path, '-vf', vf, '-f', 'rawvideo', '-'], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, h, w).astype(np.float32)


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--on', required=True)
    parser.add_argument('--off', required=True)
    parser.add_argument('--on-last', type=float, help='race second of the last frame of the on film (HUD)')
    parser.add_argument('--off-last', type=float, help='race second of the last frame of the off film (HUD)')
    parser.add_argument('--on-first', type=float, help='or: the race second of the FIRST frame (a film that ends on the result screen)')
    parser.add_argument('--off-first', type=float, help='or: the race second of the first frame of the off film')
    parser.add_argument('--times', default='-0.5,0.3,0.6,1,2,4')
    parser.add_argument('--crop', help='x,y,w,h of the region (default: the whole picture)')
    parser.add_argument('--json')
    args = parser.parse_args(argv)
    crop = tuple(int(v) for v in args.crop.split(',')) if args.crop else None
    on, off = frames(args.on, crop), frames(args.off, crop)
    rows = []
    for t in (float(v) for v in args.times.split(',')):
        i = int(round((t - args.on_first) * 60)) if args.on_first is not None else int(round(len(on) - 1 - (args.on_last - t) * 60))
        j = int(round((t - args.off_first) * 60)) if args.off_first is not None else int(round(len(off) - 1 - (args.off_last - t) * 60))
        if not (0 <= i < len(on) - 3 and 0 <= j < len(off) - 3):
            continue
        a, b = on[i:i + 3], off[j:j + 3]          # three frames (0.05 s) smooth the grain
        rows.append({'t': t, 'on': round(float(a.mean()), 3), 'off': round(float(b.mean()), 3), 'ratio_pct': round(100 * (float(a.mean()) / float(b.mean()) - 1), 2),
                     'mean_abs_diff': round(float(np.abs(a - b).mean()), 3)})
    for r in rows:
        print('%+5.1f s  on %7.3f  off %7.3f  %+6.2f %%  |diff| %6.3f' % (r['t'], r['on'], r['off'], r['ratio_pct'], r['mean_abs_diff']))
    if args.json:
        open(args.json, 'w').write(json.dumps({'on': args.on, 'off': args.off, 'crop': crop, 'rows': rows}, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
