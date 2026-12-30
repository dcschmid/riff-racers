#!/usr/bin/env python3
"""Real in-game screenshots and video of the game, taken inside a headless gamescope (the Radeon renders, no desktop window).

Two engines, never mixed up in the record (`--engine`):
  release  a bundle from `dist/<channel>/<version>/<platform>/RiffchargedRacing` started through its own `riffcharged-racing` launcher with a fresh save profile;
           the release engine ignores every developer switch, so the run is driven with real key presses (XTest) from `--keys`.
  dev      the debug engine of `./tools/defold build` with developer switches (`--boot race --track <id> --seed N --autoplay`): the AI drives the
           player's kart, the HUD is the player's HUD (no developer overlay is switched on). Needed for tracks that are still locked in a fresh profile.

    python3 tools/release/media_capture.py --engine dev --track frostfire_run --seed 505 --out build/alpha09/dev-frostfire \
        --shots 14,20,30,45,60 --seconds 70 --video
    python3 tools/release/media_capture.py --engine release --bundle dist/beta/0.3.0-alpha.1/linux/RiffchargedRacing --out build/alpha09/rel-iron \
        --keys "sleep:12;shot:title;Escape:2;Return:2.5;shot:menu" --seconds 60

Screenshots come from `gamescopectl screenshot`; the video is the PipeWire stream of the compositor, recorded by GStreamer as Motion-JPEG (the machine has no
H.264 encoder in GStreamer) and converted by ffmpeg. The game's own sound goes to OpenAL's wave file (never to the speakers) next to the video.
Nothing is published or uploaded.
"""
import argparse
import ctypes
import ctypes.util
import json
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RADEON = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'


def keyboard():
    x = ctypes.CDLL(ctypes.util.find_library('X11'))
    xt = ctypes.CDLL(ctypes.util.find_library('Xtst'))
    x.XOpenDisplay.argtypes = [ctypes.c_char_p]; x.XOpenDisplay.restype = ctypes.c_void_p
    x.XStringToKeysym.argtypes = [ctypes.c_char_p]; x.XStringToKeysym.restype = ctypes.c_ulong
    x.XKeysymToKeycode.argtypes = [ctypes.c_void_p, ctypes.c_ulong]; x.XKeysymToKeycode.restype = ctypes.c_uint
    x.XFlush.argtypes = [ctypes.c_void_p]
    xt.XTestFakeKeyEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_int, ctypes.c_ulong]
    display = x.XOpenDisplay(None)
    if not display: raise SystemExit('no X display inside gamescope')

    def key(name, down):
        xt.XTestFakeKeyEvent(display, x.XKeysymToKeycode(display, x.XStringToKeysym(name.encode())), down, 0); x.XFlush(display)
    return key


def inner(args):
    out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)      # absolute: the release engine runs with the bundle as its working directory and must not write there
    home = Path(args.home).resolve() if args.home else out / 'home'; home.mkdir(parents=True, exist_ok=True)       # --home: a profile that outlives the run (save and update tests)
    env = dict(os.environ, HOME=str(home)); env.pop('WAYLAND_DISPLAY', None); env.pop('MANGOHUD', None)
    wave = out / 'game-audio.wav'
    conf = out / 'alsoft.conf'; conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % wave)
    env.update({'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)})
    if args.engine == 'dev':
        cfg = ['--config=racing.boot_mode=race', '--config=racing.track=' + args.track, '--config=racing.race_seed=%d' % args.seed,
               '--config=racing.difficulty=' + args.difficulty, '--config=racing.autoplay=1', '--config=display.fullscreen=0',
               '--config=display.width=%d' % args.width, '--config=display.height=%d' % args.height, '--config=display.vsync=1',
               '--config=racing.preferences=media-' + args.track]
        # an extra --config=<key>=… replaces this tool's default for <key> (the engine keeps the first value it sees)
        given = {a.split('=', 2)[1] for a in args.extra if a.startswith('--config=') and a.count('=') >= 2}
        cfg = [c for c in cfg if not (c.startswith('--config=') and c.count('=') >= 2 and c.split('=', 2)[1] in given)]
        cfg += args.extra
        command = [str(ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'), *cfg, str(ROOT / 'build/default/game.projectc')]
        cwd = ROOT
    else:
        command = [str(Path(args.bundle).resolve() / 'riffcharged-racing'), *args.extra]
        cwd = Path(args.bundle).resolve()
        env['ALSOFT_DRIVERS'] = 'wave'
    log = (out / 'engine.log').open('w')
    started = time.time()
    proc = subprocess.Popen(command, cwd=cwd, env=env, stdout=log, stderr=subprocess.STDOUT)
    (out / 'start.json').write_text(json.dumps(dict(engine_started=started, command=[c if not c.startswith(str(Path.home())) else '<home>' + c[len(str(Path.home())):] for c in command])))
    shots = [(float(s), 'shot-%03d' % int(float(s))) for s in args.shots.split(',') if s]
    steps = [s.strip() for s in args.keys.split(';') if s.strip()] if args.keys else []
    key = keyboard() if steps else (lambda *_: None)
    gs_env = dict(os.environ, WAYLAND_DISPLAY=os.environ.get('GAMESCOPE_WAYLAND_DISPLAY', ''))

    def shot(name):
        subprocess.run(['gamescopectl', 'screenshot', str(out / (name + '.png'))], env=gs_env, check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        (out / 'shots.log').open('a').write('%s %.2f\n' % (name, time.time() - started))
    timeline = []
    if steps:
        for step in steps:
            if proc.poll() is not None: break
            if step.startswith('sleep:'): time.sleep(float(step[6:]))
            elif step.startswith('shot:'): shot(step[5:])
            elif step.startswith('hold:'):
                _, k, sec = step.split(':'); key(k, 1); time.sleep(float(sec)); key(k, 0)
            else:
                k, _, w = step.partition(':'); key(k, 1); time.sleep(.08); key(k, 0); time.sleep(float(w or 1.0))
            timeline.append((round(time.time() - started, 2), step))
    else:
        for at, name in shots:
            wait = started + at - time.time()
            if wait > 0: time.sleep(wait)
            if proc.poll() is not None: break
            shot(name)
    remaining = started + args.seconds - time.time()
    if remaining > 0 and proc.poll() is None: time.sleep(remaining)
    (out / 'timeline.json').write_text(json.dumps(timeline))
    if proc.poll() is None:
        proc.terminate()
        try: proc.wait(15)
        except subprocess.TimeoutExpired: proc.kill()
    (out / 'ended').write_text('%.3f\n' % time.time())


def outer(args):
    out = Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, VK_DRIVER_FILES=RADEON); env.pop('WAYLAND_DISPLAY', None)
    inner_cmd = [sys.executable, str(Path(__file__).resolve()), '--inner'] + [a for a in sys.argv[1:] if a not in ('--video',)]
    gslog = (out / 'gamescope.log').open('w')
    gamescope = subprocess.Popen(['gamescope', '--backend', 'headless', '-W', str(args.width), '-H', str(args.height), '-w', str(args.width), '-h', str(args.height), '-r', '60', '--', *inner_cmd],
                                 env=env, stdout=gslog, stderr=subprocess.STDOUT)
    recorder = None
    if args.video:
        node = None
        for _ in range(100):
            text = (out / 'gamescope.log').read_text(errors='replace')
            m = re.search(r'node ID: (\d+)', text)
            if m: node = m.group(1); break
            time.sleep(.2)
        if node:
            vstart = time.time()
            recorder = subprocess.Popen(['gst-launch-1.0', '-e', 'pipewiresrc', 'path=' + node, 'do-timestamp=true', '!', 'videoconvert', '!', 'jpegenc', 'quality=95', '!', 'matroskamux', '!',
                                         'filesink', 'location=' + str(out / 'video-raw.mkv')], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            (out / 'video-start.json').write_text(json.dumps(dict(video_started=vstart)))
    gamescope.wait()
    if recorder:
        recorder.send_signal(signal.SIGINT)
        try: recorder.wait(30)
        except subprocess.TimeoutExpired: recorder.kill()
    print('captured into', out)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--engine', choices=('dev', 'release'), required=True)
    p.add_argument('--bundle'); p.add_argument('--track', default='iron_chorus'); p.add_argument('--seed', type=int, default=731)
    p.add_argument('--difficulty', default='headliner'); p.add_argument('--out', required=True)
    p.add_argument('--shots', default=''); p.add_argument('--keys', default=''); p.add_argument('--seconds', type=float, default=60)
    p.add_argument('--width', type=int, default=1920); p.add_argument('--height', type=int, default=1080)
    p.add_argument('--video', action='store_true'); p.add_argument('--inner', action='store_true'); p.add_argument('--home')
    p.add_argument('--extra', nargs='*', default=[])
    p.add_argument('--engine-arg', action='append', default=[], help='one extra engine argument, e.g. --engine-arg=--config=racing.boot_mode=screen (repeatable; --extra cannot take values that start with --)')
    args = p.parse_args()
    args.extra = args.extra + args.engine_arg
    if args.engine == 'release' and not args.bundle: raise SystemExit('--bundle is required for --engine release')
    (inner if args.inner else outer)(args)


if __name__ == '__main__':
    main()
