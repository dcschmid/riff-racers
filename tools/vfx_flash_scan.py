#!/usr/bin/env python3
"""Sprint 3 / AP-21: are there uncontrolled large-area flashes on a track, in the standard picture and with the accessibility settings on? One stretch of a race (from the countdown) is filmed at 60 fps
with ffmpeg x11grab on the PRIVATE nested display, reduced on the fly to 96 x 54 grey frames (nothing is encoded, a film of 45 s is 14 MB), and every frame pair is measured the way the flash rules of
WCAG 2.2 (2.3.1, general flash) define them, as an INDICATION, not a conformance test (the Harding / PEAT test works on the full-resolution picture):
  * relative luminance L = (v/255)^2.2; a change counts when it is 0.10 or more and the darker of the two values is below 0.80;
  * REGIONS: the picture is cut into 3 x 3 regions (each about the 341 x 256 px field of 1024 x 768 that the rule sets for a ten-degree field) and the mean L of a region is followed from frame to frame:
    a region EVENT is a change of its mean by 0.10 or more; a FLASH is a brightening event and a darkening event in opposite order; the limit is three flashes in any second. This is the headline number;
  * CELLS (an upper bound, the camera moves): the same rule on 13 x 13 px cells, an event when the changing cells cover 2.8 % of the picture; a camera that moves over a high-contrast road changes many cells
    in both directions, so this count is NOT the number of flashes, it is what the picture would count if every moving edge were a flash;
  * the mean L of the whole picture per second and its largest swing inside one second, the largest change of the whole picture's mean from one frame to the next, the largest change of any region's mean
    in one frame and in a quarter of a second (the stage light, a bolt, a puff: how far from the 0.10 limit the real picture comes).
The camera moves with the kart: the scan of a standard run is its own control (the same track, the same seed, the same field), the run with REDUCED STAGE FLASHES and REDUCED MOTION on is the comparison.
  tools/vfx_flash_scan.py run --track T --size 1280x720 --mode std|reduced --seconds 40 --out DIR     (a film `scan.gray` and `scan.json`)
  tools/vfx_flash_scan.py clip --track T --at 7.6 --seconds 1.5 --out DIR [--mode std|reduced]   (a short stretch at full size as PNG frames, from race second `at`: what a big luminance event looks like)
  tools/vfx_flash_scan.py analyze DIR [DIR ...] [--json FILE]                                          (several runs side by side)
Keys and files go to the PRIVATE nested display only. Nothing here changes a race: the game's own capture setup (autoplay, seed 731, twelve karts) is used as it is.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
CELL = (96, 54)      # the default grey frame; `run --cell 192x108` films finer (the analysis reads the size from scan.json)
STEP = 0.10          # the relative luminance change of one cell that counts (WCAG general flash)
DARK = 0.80          # a change counts only when the darker of the two values is below this
AREA = 0.028         # the share of the picture the changing cells must cover for one frame step to be an event
CAP = re.compile(r'CAP (\{.*\})')


def run(args):
    from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json
    from dev_lib.capture_studio import BASE
    ensure_private_netns([sys.executable, *sys.argv])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    size = tuple(int(v) for v in args.size.split('x'))
    cell = tuple(int(v) for v in args.cell.split('x'))
    configs = [*BASE, 'racing.track=' + args.track, 'racing.difficulty=warm_up', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', 'racing.cap_comfort=1']
    if args.mode == 'reduced':
        configs += ['racing.menu_probe=1', 'racing.menu_reduced=3']
    configs += args.extra
    if args.weather:
        configs = [c for c in configs if c != 'racing.weather=off'] + ['racing.weather=on', 'racing.weather_preset=' + args.weather]       # (a developer preset of game/app/race_options.lua; the GPU weather, not the track's own CPU snow)
    film = out / 'scan.gray'
    result = {'track': args.track, 'weather': args.weather, 'size': list(size), 'mode': args.mode, 'seconds': args.seconds, 'configs': configs, 'host': host_facts()}
    try:
        with Engine(out, configs=configs, size=size) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"countdown"', 240, 'phase countdown')
            command = ['ffmpeg', '-v', 'error', '-y', '-f', 'x11grab', '-draw_mouse', '0', '-framerate', '60', '-video_size', '%dx%d' % size, '-i', engine.x.display, '-t', str(args.seconds),
                       '-vf', 'scale=%d:%d:flags=area,format=gray' % cell, '-f', 'rawvideo', str(film)]
            began = time.time()
            result['began_wall'] = began
            result['cell'] = list(cell)
            grab = subprocess.run(command, capture_output=True, text=True, timeout=args.seconds + 120)
            result['grab_seconds'] = round(time.time() - began, 2)
            result['grab_error'] = grab.stderr.strip()[:300]
            log = engine.log()
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3
    (out / 'engine.log').write_text(log)
    last = None
    for m in CAP.finditer(log[-30000:]):
        try:
            last = json.loads(m.group(1))
        except ValueError:
            pass
    result['race_t_at_end'] = last and last.get('t')
    result['errors'] = [l for l in log.splitlines() if l.startswith('ERROR:') and 'SOCKET: Unknown result code 19' not in l][:5]
    write_json(out / 'scan.json', result)
    print(json.dumps({k: result[k] for k in ('track', 'mode', 'grab_seconds', 'race_t_at_end')}), flush=True)
    return 0


def clip(args):
    from dev_lib.common import Blocked, Engine, ensure_private_netns
    from dev_lib.capture_studio import BASE
    ensure_private_netns([sys.executable, *sys.argv])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    size = tuple(int(v) for v in args.size.split('x'))
    configs = [*BASE, 'racing.track=' + args.track, 'racing.difficulty=warm_up', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', 'racing.cap_comfort=1']
    if args.mode == 'reduced':
        configs += ['racing.menu_probe=1', 'racing.menu_reduced=3']
    try:
        with Engine(out, configs=configs, size=size) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"countdown"', 240, 'phase countdown')
            deadline = time.time() + 300
            while time.time() < deadline:
                last = None
                for m in CAP.finditer(engine.log()[-20000:]):
                    try:
                        last = json.loads(m.group(1))
                    except ValueError:
                        pass
                if last and (last.get('t') or 0) >= args.at:
                    break
                time.sleep(.02)
            command = ['ffmpeg', '-v', 'error', '-y', '-f', 'x11grab', '-draw_mouse', '0', '-framerate', '60', '-video_size', '%dx%d' % size, '-i', engine.x.display, '-t', str(args.seconds),
                       str(out / 'f_%04d.png')]
            subprocess.run(command, capture_output=True, text=True, timeout=args.seconds + 120)
            (out / 'engine.log').write_text(engine.log())
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3
    print(len(list(out.glob('f_*.png'))), 'frames', flush=True)
    return 0


def luminance(frames):
    import numpy as np
    return (frames.astype(np.float32) / 255.0) ** 2.2


def analyze_one(directory):
    import numpy as np
    d = Path(directory)
    meta = json.loads((d / 'scan.json').read_text()) if (d / 'scan.json').exists() else {}
    CELL = tuple(meta.get('cell', (96, 54)))
    raw = np.fromfile(d / 'scan.gray', dtype=np.uint8)
    n = raw.size // (CELL[0] * CELL[1])
    frames = raw[:n * CELL[0] * CELL[1]].reshape(n, CELL[1], CELL[0])
    lum = luminance(frames)
    seconds = meta.get('seconds') or n / 60.0
    mean = lum.mean(axis=(1, 2))
    delta = lum[1:] - lum[:-1]
    darker = np.minimum(lum[1:], lum[:-1])
    big = (np.abs(delta) >= STEP) & (darker < DARK)
    up = ((delta >= STEP) & big).mean(axis=(1, 2))
    down = ((delta <= -STEP) & big).mean(axis=(1, 2))
    events = []                                          # (frame, +1 brightening / -1 darkening)
    for i in range(len(up)):
        if up[i] >= AREA:
            events.append((i, 1))
        if down[i] >= AREA:
            events.append((i, -1))
    flashes = []                                         # a flash = two events of opposite sign
    last = None
    for frame, sign in events:
        if last is not None and sign != last[1]:
            flashes.append(frame)
        last = (frame, sign)
    worst = 0
    for f in flashes:
        worst = max(worst, sum(1 for g in flashes if f <= g < f + 60))
    per_second = []
    for s in range(int(n // 60)):
        window = mean[s * 60:(s + 1) * 60]
        per_second.append({'t': s, 'mean_L': round(float(window.mean()), 4), 'swing': round(float(window.max() - window.min()), 4),
                           'area_up_max': round(float(up[s * 60:(s + 1) * 60].max()), 4) if s * 60 < len(up) else 0, 'area_down_max': round(float(down[s * 60:(s + 1) * 60].max()), 4) if s * 60 < len(up) else 0})
    step = np.abs(np.diff(mean))
    # regions: 3 x 3, each 18 x 32 cells; the mean L of a region per frame
    regions = lum[:, :, :].reshape(n, 3, CELL[1] // 3, 3, CELL[0] // 3).mean(axis=(2, 4)).reshape(n, 9)
    rdelta = regions[1:] - regions[:-1]
    rdark = np.minimum(regions[1:], regions[:-1])
    rbig = (np.abs(rdelta) >= STEP) & (rdark < DARK)
    revents = [(i, int(np.sign(rdelta[i, r]))) for i in range(len(rdelta)) for r in range(9) if rbig[i, r]]
    per_region = {}
    for i in range(len(rdelta)):
        for r in range(9):
            if rbig[i, r]:
                per_region.setdefault(r, []).append((i, 1 if rdelta[i, r] > 0 else -1))
    rflashes, rworst = [], 0
    for r, ev in per_region.items():
        times, previous = [], None
        for frame, sign in ev:
            if previous is not None and sign != previous:
                times.append(frame)
            previous = sign
        rflashes += times
        # the limit is per field of view: the worst REGION counts, regions are not added up (one block that crosses three regions at once is one event of the picture)
        for f in times:
            rworst = max(rworst, sum(1 for g in times if f <= g < f + 60))
    quarter = 15
    rswing = float((regions[quarter:] - regions[:-quarter]).__abs__().max()) if n > quarter else 0.0
    return {'dir': str(d), 'weather': meta.get('weather'), 'track': meta.get('track'), 'mode': meta.get('mode'), 'size': meta.get('size'), 'frames': int(n), 'fps_measured': round(n / meta['grab_seconds'], 1) if meta.get('grab_seconds') else None,
            'seconds_filmed': round(n / 60.0, 1), 'mean_L_range': [round(float(mean.min()), 4), round(float(mean.max()), 4)], 'max_mean_step_per_frame': round(float(step.max()), 5) if len(step) else 0,
            'max_swing_in_a_second': max((p['swing'] for p in per_second), default=0), 'max_area_up': round(float(up.max()), 4) if len(up) else 0, 'max_area_down': round(float(down.max()), 4) if len(down) else 0,
            'region_max_step': round(float(np.abs(rdelta).max()), 4) if len(rdelta) else 0, 'region_max_swing_250ms': round(rswing, 4), 'region_events': len(revents), 'region_flashes': len(rflashes),
            'region_max_flashes_in_a_second': rworst,
            'cell_events_up': sum(1 for e in events if e[1] > 0), 'cell_events_down': sum(1 for e in events if e[1] < 0), 'cell_flashes': len(flashes), 'cell_max_flashes_in_a_second': worst,
            'seconds_with_event': sorted({e[0] // 60 for e in events}), 'per_second': per_second}


def analyze(args):
    rows = []
    for d in args.dirs:
        path = Path(d)
        dirs = [path] if (path / 'scan.gray').exists() else sorted(p.parent for p in path.rglob('scan.gray'))
        rows += [analyze_one(p) for p in dirs]
    print('%-18s %-8s %-11s %6s %9s %9s %9s %8s %7s %9s' % ('track', 'mode', 'weather', 'frames', 'swing/s', 'reg step', 'reg 250ms', 'reg flsh', 'max/s', 'cell flsh'))
    for r in rows:
        print('%-18s %-8s %-11s %6d %9.4f %9.4f %9.4f %8d %7d %9d' % (r['track'], r['mode'], r.get('weather') or 'dry', r['frames'], r['max_swing_in_a_second'], r['region_max_step'], r['region_max_swing_250ms'],
                                                                        r['region_flashes'], r['region_max_flashes_in_a_second'], r['cell_flashes']))
    if args.json:
        Path(args.json).write_text(json.dumps([{k: v for k, v in r.items() if k != 'per_second'} for r in rows], indent=1))
    return 0


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--track', required=True)
    r.add_argument('--size', default='1280x720')
    r.add_argument('--mode', default='std', choices=['std', 'reduced'])
    r.add_argument('--seconds', type=int, default=40)
    r.add_argument('--cell', default='96x54')
    r.add_argument('--weather', help='a developer weather preset (heavy_rain, snow, heavy_snow ...): the dynamic GPU weather instead of the dry race of the probes')
    r.add_argument('--out', required=True)
    r.add_argument('--extra', nargs='*', default=[])
    c = sub.add_parser('clip')
    c.add_argument('--track', required=True)
    c.add_argument('--size', default='1280x720')
    c.add_argument('--mode', default='std', choices=['std', 'reduced'])
    c.add_argument('--at', type=float, required=True)
    c.add_argument('--seconds', type=float, default=1.5)
    c.add_argument('--out', required=True)
    a = sub.add_parser('analyze')
    a.add_argument('dirs', nargs='+')
    a.add_argument('--json')
    args = ap.parse_args(argv)
    return {'run': run, 'analyze': analyze, 'clip': clip}[args.cmd](args)


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
