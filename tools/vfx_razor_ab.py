#!/usr/bin/env python3
"""Sprint 3 / AP-13 (and AP-15: Thunderforge's `hammer` and `vents` scenes): Razorline Riot, the SAME build with an effect (on) and without it (off), on the same deterministic race (seed 731, twelve karts, one lap, the expert bot drives the player's kart,
the AI field races). One stretch is filmed at 60 fps with x11grab on the private nested display, once per label; `analyze` then aligns the two films on their own frames and shows where they differ.

  tools/vfx_razor_ab.py run --scene core|cut|start|finish --label on|off --out DIR
  tools/vfx_razor_ab.py hud --scene SCENE --dir DIR                      (the HUD clock of the first and last frame of both films: read them, they calibrate frame <-> race second)
  tools/vfx_razor_ab.py frames --scene SCENE --dir DIR --on A,B --off A,B --times T1,T2 [--dts ...] [--crop x,y,w,h]

Scenes (what is switched off in `off`, with racing.cap_fx_arena_off=<what>; everything else is identical):
  core    the Core Pit, 12 s from the press row A (strikes: the sparks where a press ram lands)
  cut     the Catwalk Cut from the game's review start on the route (6 m along it, 22 m/s): ramp, 22 m gap, landing, 12 s (cheer: the riot's swell for a human kart's landing on a route)
  start   the grid to 6 s after GO (cheer: the riot's swell at GO)
  finish  the last 330 m of the lap to 14 s after the flag (cheer: the swell at the flag)
  Thunderforge (Sprint 3, AP-15; `track` of the scene is machine_reign):
  hammer  the Hammer's two steel heads from 85 m before the first one (strikes: the sparks where a hammer's head lands), 8 s
  vents   the Forge's two steam vents from 70 m before the first one (steam: the puffs at the vent stacks), 9 s
  Frostfire Run (Sprint 3, AP-16; `track` of the scene is frostfire_run, the autoplay AI drives the player's kart):
  icefall the two falling shelves of ice of the Frozen Fang from 55 m before the first one (strikes: the chips of ice where a shelf lands), 9 s
  frostsvents the two steam vents of the Frostfire Collapse climb (steam: the pale puffs), 9 s
  lava    the two lava vents of the Inferno Rift run-up (ash: the hot puffs), 8 s
  fall_ice / fall_rock / fall_ruin   the falling blocks (the dust of their telegraph and their landing) of Frostfire Run, Thunderforge and the Cathedral; `off` = racing.cap_dust_face=0 (not turned to face the kart)

Both films carry the game's own race clock in the HUD, so a race second maps to a frame of each film (two HUD reads per film fix the line, 60.0 frames per second to within a frame);
the logs (CAPSTRIKE, CAP rows, CAPFX with the swell) tell what the game did, the films tell what the player saw. Every still is exactly what the player sees (HUD included).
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
from dev_lib.common import Blocked, Engine, ensure_private_netns, host_facts, write_json  # noqa: E402
from dev_lib.capture_studio import BASE, grab_command  # noqa: E402
from dev_lib import media  # noqa: E402

CAP = re.compile(r'CAP (\{.*\})')
INFO = re.compile(r'CAPINFO (\{.*\})')
SIZE = (1280, 720)
SCENES = {
    'core': dict(off='strikes', start_distance=935.0, seconds=12, laps=1, lap=0),
    # the cut: the expert bot of the lap probe did NOT take the shortcut in a twelve-kart race (laps 1 and 2: it arrives in traffic or off the 9 m mouth; five AI karts did), so the player is put on the deck by
    # the game's own review start (racing.review_route, game/main/review.lua: the player on the route 6 m along it at 22 m/s, the lap state of a kart that entered it, the autoplay AI drives, the rest of the
    # field parked) and flies the real ramp, the 22 m gap and lands on the real platform: the swell is the one for a human kart's landing on a route
    'cut': dict(off='cheer', start_distance=None, seconds=12, laps=1, lap=0, review=['racing.review_route=catwalk_cut:6', 'racing.review_speed=22']),
    'start': dict(off='cheer', start_distance=None, seconds=9, laps=1, lap=0),
    'finish': dict(off='cheer', start_distance=None, seconds=24, laps=1, lap=0),
    'hammer': dict(track='machine_reign', off='strikes', start_distance=1350.0, seconds=8, laps=1, lap=0),
    # (the expert bot of the lap probe takes the Furnace Cut, which bypasses the vents on the main loop: the autoplay AI drives the player's kart here, as in the stills of tools/vfx_razor_look.py)
    'vents': dict(track='machine_reign', off='steam', start_distance=958.0, seconds=9, laps=1, lap=0, drive=[]),
    'icefall': dict(track='frostfire_run', off='strikes', start_distance=395.0, seconds=10, laps=1, lap=0, drive=[]),
    'frostsvents': dict(track='frostfire_run', off='steam', start_distance=1495.0, seconds=9, laps=1, lap=0, drive=[]),
    'lava': dict(track='frostfire_run', off='ash', start_distance=1040.0, seconds=8, laps=1, lap=0, drive=[]),
    # (AP-16 follow-up) the dust of the falling blocks (game/core/environment/life.lua): `off` is the same build with racing.cap_dust_face=0 (the dust objects are not turned to face the kart)
    # (AP-17) the group reactions of the crowd; `off` = racing.cap_fx_arena_off=crowd (the blocks keep their own motion, nothing answers the event). The pass scene is placed from a CAPCROWD log (see 05-crowd-and-event-reactions.md).
    'crowd_go': dict(track='cathedral_of_ash', off='crowd', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'crowd_pass': dict(track='cathedral_of_ash', off='crowd', start_distance=1640.0, seconds=9, laps=1, lap=0, drive=[]),      # the autoplay AI passes a kart at lap metre ~1715 (CAPCROWD pass, 3 blocks)
    'crowd_finish': dict(track='cathedral_of_ash', off='crowd', start_distance=None, seconds=24, laps=1, lap=0, finish=True),
    # (AP-18) stage light and banners: the swell on every track, the pass, the banners' flutter. `off` is the same build WITHOUT the swell where the track had none before (Cathedral, Thunderforge, Frostfire:
    # racing.cap_fx_arena_off=cheer) and without the two AP-18 additions where it had one (Iron Chorus, Razorline: racing.cap_stage_off=1: no pass swell, no flutter); see 05-crowd-and-event-reactions.md, chapter Light and banners.
    'stage_go_cath': dict(track='cathedral_of_ash', off='cheer', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'stage_pass_cath': dict(track='cathedral_of_ash', off='cheer', start_distance=1640.0, seconds=9, laps=1, lap=0, drive=[]),
    'stage_finish_cath': dict(track='cathedral_of_ash', off='cheer', start_distance=None, seconds=24, laps=1, lap=0, finish=True),
    'stage_go_ff': dict(track='frostfire_run', off='cheer', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'stage_finish_ff': dict(track='frostfire_run', off='cheer', start_distance=None, seconds=24, laps=1, lap=0, finish=True),
    'stage_go_tf': dict(track='machine_reign', off='cheer', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'stage_finish_tf': dict(track='machine_reign', off='cheer', start_distance=None, seconds=24, laps=1, lap=0, finish=True),
    'stage_go_razor': dict(track='razorline_riot', off_config='racing.cap_stage_off=1', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'stage_finish_razor': dict(track='razorline_riot', off_config='racing.cap_stage_off=1', start_distance=None, seconds=24, laps=1, lap=0, finish=True),
    'stage_go_iron': dict(track='iron_chorus', off_config='racing.cap_stage_off=1', start_distance=None, at_start=True, seconds=9, laps=1, lap=0, drive=[]),
    'fall_ice': dict(track='frostfire_run', off_config='racing.cap_dust_face=0', start_distance=395.0, seconds=10, laps=1, lap=0, drive=[]),
    'fall_rock': dict(track='machine_reign', off_config='racing.cap_dust_face=0', start_distance=760.0, seconds=10, laps=1, lap=0, drive=[]),
    'fall_ruin': dict(track='cathedral_of_ash', off_config='racing.cap_dust_face=0', start_distance=235.0, seconds=10, laps=1, lap=0, drive=[]),
}


def newest(log, pattern, tail=30000):
    last = None
    for m in pattern.finditer(log[-tail:] if tail else log):
        try:
            last = json.loads(m.group(1))
        except ValueError:
            pass
    return last


def run(args):
    global SIZE
    SIZE = tuple(int(x) for x in args.size.split('x'))
    scene = SCENES[args.scene]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    configs = [*BASE, 'racing.track=' + scene.get('track', 'razorline_riot'), 'racing.difficulty=warm_up', 'racing.weather=off', 'racing.cap_log=1', 'racing.cap_plan=0:chase', 'racing.cap_fx=1',
               *(scene['review'] if scene.get('review') else scene['drive'] if 'drive' in scene else ['racing.lap_probe=expert', 'racing.lap_probe_laps=%d' % scene['laps'], 'racing.rewind_probe=1'])]
    configs += args.extra
    if any(c.startswith('racing.weather_preset=') for c in args.extra):
        configs = [c for c in configs if c != 'racing.weather=off']      # (the first of two settings of one key wins: a weather preset needs the `off` of the dry captures gone)
    if args.label == 'off':
        configs.append(scene['off_config'] if 'off_config' in scene else 'racing.cap_fx_arena_off=' + scene['off'])
    result = {'scene': args.scene, 'label': args.label, 'configs': configs, 'host': host_facts(), 'size': list(SIZE)}
    film = out / ('%s_%s.mp4' % (args.scene, args.label))
    with Engine(out, configs=configs, size=SIZE) as engine:
        # (a review start has no countdown: the race is running when the scene starts)
        engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"%s"' % ('racing' if scene.get('review') else 'countdown'), 240, 'the start')
        started = None
        if args.scene == 'start' or scene.get('review') or scene.get('at_start'):
            started = time.time()
        else:
            info = None
            deadline = time.time() + 120
            while info is None and time.time() < deadline:
                info = newest(engine.log(), INFO, tail=None)
                time.sleep(.2)
            length = info['length']
            trigger = scene['start_distance'] if not (args.scene == 'finish' or scene.get('finish')) else length - 330.0
            deadline = time.time() + 400
            while time.time() < deadline:
                cap = newest(engine.log(), CAP)
                if cap:
                    row = cap['k'][0]
                    # the grid stands behind the line (distance about 1900 at the start): count only a running race and the window [trigger, trigger + 150] of the lap
                    if cap.get('t', 0) > 2 and row[2] == scene['lap'] and trigger <= row[3] <= trigger + 150:
                        started = time.time()
                        break
                time.sleep(.02)
            if started is None:
                raise RuntimeError('the player never reached %.0f m' % trigger)
        grab = subprocess.Popen(grab_command(engine.x.display, SIZE, 60, scene['seconds'], film), stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        grab.communicate(timeout=scene['seconds'] + 90)
        log = engine.log()
    (out / ('%s_%s-engine.log' % (args.scene, args.label))).write_text(log)
    result['errors'] = [l for l in log.splitlines() if l.startswith('ERROR:') and 'SOCKET: Unknown result code 19' not in l][:5]
    result['media'] = media.verify(film, expect_fps=60, expect_size=SIZE)
    result['strikes'] = [json.loads(m.group(1)) for m in re.finditer(r'CAPSTRIKE (\{.*\})', log)]
    result['crowd'] = [json.loads(m.group(1)) for m in re.finditer(r'CAPCROWD (\{.*\})', log)]
    result['puffs'] = [json.loads(m.group(1)) for m in re.finditer(r'CAPPUFF (\{.*\})', log)]
    result['sway'] = [json.loads(m.group(1)) for m in re.finditer(r'CAPSWAY (\{.*\})', log)]      # (AP-18, racing.cap_sway=1) the sweep angle of three banners, one line per frame while the arena cheers
    # what the player's kart did on the route (the route events of kart 1 and the swell the game logged)
    events = [json.loads(m.group(1)) for m in re.finditer(r'CAPEV (\{.*\})', log)]
    result['player_route_events'] = [{k: e[k] for k in ('e', 't', 'route_id') if k in e} for e in events if e.get('driver_id') == 1 and str(e.get('e', '')).startswith('special_route')]
    result['cheer'] = [(x['t'], round(x['cheer'], 3)) for x in (json.loads(m.group(1)) for m in re.finditer(r'CAPFX (\{.*\})', log)) if x.get('cheer') and x['cheer'] > 0.01]
    write_json(out / ('%s_%s.json' % (args.scene, args.label)), result)
    print(args.label, args.scene, 'film', film, 'strike lines', len(result['strikes']), flush=True)
    return 0


def hud_crops(args):
    """The HUD clock of the first and the last frame of each film as one picture (read the two times by eye: they calibrate frame <-> race second; the game's own clock is on every frame)."""
    from PIL import Image
    d = Path(args.dir)
    tiles = []
    for label in ('on', 'off'):
        film = d / ('%s_%s.mp4' % (args.scene, label))
        frames = int(json.load(open(d / ('%s_%s.json' % (args.scene, label))))['media']['probe']['nb_frames'])
        for n in (0, frames - 1):
            png = d / ('hud_%s_%s_%d.png' % (args.scene, label, n))
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(film), '-vf', 'select=eq(n\\,%d),crop=330:70:950:35,scale=660:140' % n, '-vframes', '1', str(png)], check=True)
            tiles.append(png)
    sheet = Image.new('RGB', (660, 140 * len(tiles)))
    for i, png in enumerate(tiles):
        sheet.paste(Image.open(png), (0, i * 140))
    out = d / ('%s-hud-calibration.png' % args.scene)
    sheet.save(out)
    print(out, '(on: first, last; off: first, last)')
    return 0


def frames_at(args):
    """Stills of `on` and `off` at the given race seconds (+ offsets): frame = (t - t0) / seconds-per-frame, the two HUD reads of each film (--on T_FIRST,T_LAST --off T_FIRST,T_LAST) fix the line."""
    from PIL import Image
    d = Path(args.dir)
    calib = {}
    for label in ('on', 'off'):
        spec = getattr(args, label)
        frames = int(json.load(open(d / ('%s_%s.json' % (args.scene, label))))['media']['probe']['nb_frames'])
        if spec.startswith('first:'):
            # one read, of the FIRST frame (a film that ends on the result screen, where the clock is gone)
            calib[label] = (float(spec[6:]), 1 / 60.0, frames)
            continue
        reads = [float(x) for x in spec.split(',')]
        if len(reads) == 1:
            # one read, of the LAST frame: the film runs at exactly 60 frames per second (the media check proves it), so the line is fixed by that read alone (the countdown shows 0:00.00 before GO)
            calib[label] = (reads[0] - (frames - 1) / 60.0, 1 / 60.0, frames)
        else:
            calib[label] = (reads[0], (reads[1] - reads[0]) / (frames - 1), frames)
    dts = [float(x) for x in args.dts.split(',')]
    crop = [int(x) for x in args.crop.split(',')] if args.crop else None
    size = json.load(open(d / ('%s_on.json' % args.scene))).get('size', [1280, 720])
    w, h = (640, 640 * size[1] // size[0]) if not crop else (crop[2], crop[3])
    for stamp in [float(x) for x in args.times.split(',')]:
        sheet = Image.new('RGB', (w * 2, h * len(dts)))
        for i, dt in enumerate(dts):
            for j, label in enumerate(('off', 'on')):
                first, step, frames = calib[label]
                n = max(0, min(frames - 1, int(round((stamp + dt - first) / step))))
                png = d / ('%s_%s_%g_%d.png' % (args.scene, label, stamp, i))
                subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(d / ('%s_%s.mp4' % (args.scene, label))), '-vf', 'select=eq(n\\,%d)' % n, '-vframes', '1', str(png)], check=True)
                im = Image.open(png)
                im = im.crop((crop[0], crop[1], crop[0] + crop[2], crop[1] + crop[3])) if crop else im.resize((w, h))
                sheet.paste(im, (j * w, i * h))
        out = d / ('%s_strip_%g.jpg' % (args.scene, stamp))
        sheet.save(out, quality=88)
        print(out, 'rows: +' + ', +'.join('%g' % x for x in dts), 'columns: off | on')
    return 0


def main():
    ensure_private_netns([sys.executable, *sys.argv]) if (len(sys.argv) > 1 and sys.argv[1] == 'run') else None
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('run')
    r.add_argument('--scene', required=True, choices=sorted(SCENES))
    r.add_argument('--label', required=True, choices=('on', 'off'))
    r.add_argument('--out', required=True)
    r.add_argument('--extra', nargs='*', default=[], help='more engine configs, e.g. racing.weather=on racing.weather_preset=heavy_snow (AP-16: the effects with the weather system)')
    r.add_argument('--size', default='1280x720', help='the window and the film: 1280x720 (default) or 1280x800, the two target resolutions (AP-15)')
    c = sub.add_parser('hud')
    c.add_argument('--scene', required=True, choices=sorted(SCENES))
    c.add_argument('--dir', required=True)
    f = sub.add_parser('frames')
    f.add_argument('--scene', required=True, choices=sorted(SCENES))
    f.add_argument('--dir', required=True)
    f.add_argument('--on', required=True, help='HUD race seconds of the first and the last frame of the on film, e.g. 45.20,56.85; or only the last frame\'s (a film that starts in the countdown), or first:T for the first frame\'s (a film that ends on the result screen)')
    f.add_argument('--off', required=True)
    f.add_argument('--times', required=True, help='race seconds, comma separated')
    f.add_argument('--dts', default='-0.05,0,0.1,0.25,0.45')
    f.add_argument('--crop', default=None, help='x,y,w,h of the region to show at full size (default: the whole picture at half size)')
    args = ap.parse_args()
    try:
        return run(args) if args.cmd == 'run' else hud_crops(args) if args.cmd == 'hud' else frames_at(args)
    except Blocked as exc:
        print('BLOCKED:', exc)
        return 3


if __name__ == '__main__':
    sys.exit(main())
