#!/usr/bin/env python3
"""Sprint 3 / AP-12: the Iron Chorus arena atmosphere, the SAME build with it (on) and without it (off: racing.cap_fx_arena_off=1), on the same deterministic race (seed 731, twelve karts, three laps, the AI
field races, the player's kart is driven by autoplay). Two stretches are filmed at 60 fps with x11grab on the private nested display: the start (from the countdown to four seconds after GO) and the finish
(from about 20 s before the human kart takes the flag to a few seconds after it). Key frames are found in the film itself, not in the log: GO = the first frame with the cyan "GO!" lettering, finish = the first
frame with the big white "FINISH" lettering; the stills are cut at fixed offsets from them, so `on` and `off` show the same moment of the same race.

  tools/vfx_iron_ab.py run --out DIR --label on|off [--seconds-start 9] [--seconds-finish 24]

Every still is exactly what the player sees (HUD included). Nothing is injected into the race.
"""
import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE, grab_command  # noqa: E402
from dev_lib import media  # noqa: E402

CAP = re.compile(r'CAP (\{.*\})')
INFO = re.compile(r'CAPINFO (\{.*\})')
SIZE = (1280, 720)


def newest(log, pattern, tail=30000):
    last = None
    for m in pattern.finditer(log[-tail:] if tail else log):
        try:
            last = json.loads(m.group(1))
        except ValueError:
            pass
    return last


def frames_small(path, fps=30, width=320, height=180):
    """Decoded film as an array (n, h, w, 3) at `fps` frames per second (analysis only)."""
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(path), '-vf', 'fps=%d,scale=%d:%d' % (fps, width, height), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.uint8).reshape(-1, height, width, 3)


def find_go(frames):
    """The first frame whose centre shows the cyan GO lettering (r low, g and b high)."""
    region = frames[:, 20:110, 70:250]
    cyan = ((region[..., 0] < 120) & (region[..., 1] > 170) & (region[..., 2] > 200)).sum(axis=(1, 2))
    hits = np.nonzero(cyan > 150)[0]
    return int(hits[0]) if len(hits) else None


def find_finish(frames):
    """The first frame with the big white FINISH / place lettering across the middle of the picture."""
    region = frames[:, 25:115, 80:240]
    white = ((region[..., 0] > 238) & (region[..., 1] > 238) & (region[..., 2] > 238)).sum(axis=(1, 2))
    base = np.median(white[:max(5, len(white) // 6)])
    hits = np.nonzero(white > base + 300)[0]
    return int(hits[0]) if len(hits) else None


def run(args):
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    configs = [*BASE, 'racing.track=iron_chorus', 'racing.difficulty=warm_up', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', 'racing.cap_fx=1']
    if args.label == 'off':
        configs.append('racing.cap_fx_arena_off=1')
    result = {'label': args.label, 'configs': configs, 'host': host_facts()}
    start_film, finish_film = out / (args.label + '_start.mp4'), out / (args.label + '_finish.mp4')
    with Engine(out, configs=configs, size=SIZE) as engine:
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"countdown"', 240, 'countdown')
        grab = subprocess.Popen(grab_command(engine.x.display, SIZE, 60, args.seconds_start, start_film), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        grab.communicate(timeout=args.seconds_start + 60)
        # the last lap, near its end: the player's lap distance from the CAP rows (row[3] = distance along the lap, row[2] = laps done)
        length = newest(engine.log(), INFO, tail=None)['length']
        deadline = time.time() + 900
        started = None
        while time.time() < deadline:
            cap = newest(engine.log(), CAP)
            if cap:
                row = cap['k'][0]
                if row[2] >= args.laps - 1 and row[3] >= length - args.lead:
                    started = time.time()
                    break
            time.sleep(.05)
        if started is None:
            raise RuntimeError('the human kart never came near the finish')
        grab = subprocess.Popen(grab_command(engine.x.display, SIZE, 60, args.seconds_finish, finish_film), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        grab.communicate(timeout=args.seconds_finish + 90)
        log = engine.log()
    (out / (args.label + '-engine.log')).write_text(log)
    result['errors'] = [l for l in log.splitlines() if l.startswith('ERROR:') and 'SOCKET: Unknown result code 19' not in l][:5]
    result['media'] = {'start': media.verify(start_film, expect_fps=60, expect_size=SIZE), 'finish': media.verify(finish_film, expect_fps=60, expect_size=SIZE)}
    for name, film, finder in (('start', start_film, find_go), ('finish', finish_film, find_finish)):
        small = frames_small(film)
        index = finder(small)
        result[name + '_key_frame_30fps'] = index
        result[name + '_key_s'] = None if index is None else round(index / 30, 3)
        print(args.label, name, 'key frame at', result[name + '_key_s'], flush=True)
    write_json(out / (args.label + '.json'), result)
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv])
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--out', required=True)
    r.add_argument('--label', required=True, choices=('on', 'off'))
    r.add_argument('--seconds-start', type=int, default=9)
    r.add_argument('--seconds-finish', type=int, default=26)
    r.add_argument('--laps', type=int, default=3)
    r.add_argument('--lead', type=float, default=330.0, help='metres before the finish line at which the film starts (about 11 s at 30 m/s)')
    args = ap.parse_args()
    try:
        return run(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
