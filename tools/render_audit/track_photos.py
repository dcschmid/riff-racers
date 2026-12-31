#!/usr/bin/env python3
"""Track screenshots from the real race scene through the opt-in photo camera (game/main/photo.lua).

One engine run per picture: the engine starts in a private nested Xwayland display of exactly the picture size (no desktop window is touched, no keys are
injected), the race is paused when the frame is right (PHOTO_FROZEN), the shadows and weather settle for a moment and the display is grabbed losslessly.

  python3 tools/render_audit/track_photos.py --track iron_chorus --name test --size 1920x1080 \
      --photo 'pos=0,900,200;look=0,0,200;up=0,0,-1;ortho=1.6;haze=90000,100000,0;freeze=-1' [--weather clear] [--review-node 330:30:0] \
      [--config racing.x=y] [--quality-override shadow_distance=450,shadow_size=4096,prop_distance=6] [--out build/evidence/track-photos]

Nothing here changes the game: all flags are development-only engine arguments and the pictures are real frames of the real renderer.
"""
import argparse, os, re, shutil, signal, subprocess, sys, time
from pathlib import Path
os.environ.setdefault('ALSOFT_DRIVERS', 'null')          # QA runs never reach the speakers
ROOT = Path(__file__).resolve().parents[2]
ENGINE = next((e for e in (ROOT / '.cache/defold/dmengine', ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine') if e.exists()), None)


def free_display():
    n = 90
    while Path(f'/tmp/.X11-unix/X{n}').exists():
        n += 1
    return n


class Nested:
    """A private rootful Xwayland of the exact picture size (GPU accelerated; the desktop never sees the engine's window or any key)."""

    def __init__(self, width, height):
        self.n = free_display()
        self.proc = subprocess.Popen(['Xwayland', f':{self.n}', '-geometry', f'{width}x{height}', '-noreset', '-ac'],
                                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(100):
            if Path(f'/tmp/.X11-unix/X{self.n}').exists():
                break
            time.sleep(.1)
        else:
            self.proc.kill()
            raise RuntimeError('nested Xwayland did not start')
        self.env = {k: v for k, v in os.environ.items() if k != 'WAYLAND_DISPLAY'}
        self.env['DISPLAY'] = f':{self.n}'

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def configs_for(a):
    width, height = a.size.split('x')
    c = {
        'display.fullscreen': '0', 'display.width': width, 'display.height': height,
        'racing.preferences': 'track_photos',            # a separate save profile: the player's own profile is never read or written
        'racing.boot_mode': 'race', 'racing.autoplay': '1', 'racing.smoke': '1', 'racing.preview_capture': '1',        # preview_capture hides the HUD
        'physics.max_fixed_timesteps': '8', 'engine.max_time_step': '0.2', 'engine.run_while_iconified': '1', 'sound.device': 'null',
        'racing.track': a.track, 'racing.race_seed': str(a.seed),
        'racing.graphics_quality': 'ULTRA', 'racing.dynamic_resolution': 'OFF', 'racing.render_scale': '100',
        'racing.photo': a.photo,
    }
    if a.quality_override:
        c['racing.quality_override'] = a.quality_override
    if a.weather:
        c['racing.weather'] = 'on'
        c['racing.weather_state'] = a.weather
    if a.review_node:
        node, speed, lane = (a.review_node.split(':') + ['', ''])[:3]
        c['racing.review_node'] = node
        c['racing.review_speed'] = speed or '20'
        c['racing.review_lane'] = lane or '0'
    if a.review_route:
        c['racing.review_route'] = a.review_route
        c['racing.review_speed'] = a.review_speed or '20'
    if a.review_pit:
        c['racing.review_pit'] = a.review_pit
        c['racing.review_speed'] = a.review_speed or '14'
    if a.review_clock:
        c['racing.review_clock'] = a.review_clock
    for item in a.config:
        k, v = item.split('=', 1)
        c[k] = v
    return c


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--track', required=True)
    p.add_argument('--name', required=True)
    p.add_argument('--size', default='3840x2160')
    p.add_argument('--photo', required=True, help='racing.photo spec, see game/main/photo.lua')
    p.add_argument('--weather', default='', help='racing.weather_state (clear, cloudy, rain, heavy_rain, snow ...)')
    p.add_argument('--review-node', default='', help='NODE[:SPEED[:LANE]] start the kart on the line at a node')
    p.add_argument('--review-route', default='', help='ROUTE:METRES start on a shortcut deck')
    p.add_argument('--review-pit', default='', help='METRES start in the pit lane')
    p.add_argument('--review-speed', default='')
    p.add_argument('--review-clock', default='')
    p.add_argument('--seed', type=int, default=918273)
    p.add_argument('--quality-override', default='')
    p.add_argument('--config', action='append', default=[])
    p.add_argument('--settle', type=float, default=3.0, help='seconds between PHOTO_FROZEN and the grab')
    p.add_argument('--timeout', type=int, default=240)
    p.add_argument('--out', default=str(ROOT / 'build/evidence/track-photos'))
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    if ENGINE is None:
        sys.exit('no dmengine found; run ./tools/defold build first')
    width, height = (int(v) for v in a.size.split('x'))
    logs = ROOT / 'build/evidence/track-photos/logs'
    logs.mkdir(parents=True, exist_ok=True)
    log = logs / (a.name + '.log')
    target = out / (a.name + '.png')
    display = Nested(width, height)
    proc = None
    try:
        command = [str(ENGINE), *['--config=%s=%s' % kv for kv in configs_for(a).items()], 'build/default/game.projectc']
        with log.open('w') as stream:
            proc = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, env={**display.env, 'LP_NUM_THREADS': '4'})
            started = time.monotonic()
            frozen = None
            while True:
                if proc.poll() is not None:
                    raise RuntimeError('engine exited early; see %s' % log)
                text = log.read_text(errors='replace')
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    raise RuntimeError('engine error; see %s' % log)
                if frozen is None and 'PHOTO_FROZEN' in text:
                    if 'PHOTO_FROZEN track=%s ' % a.track not in text:          # seen once on 2026-12-31 with four engines at the same time
                        raise RuntimeError('another track than %s was loaded; see %s' % (a.track, log))
                    frozen = time.monotonic()
                if frozen is not None and time.monotonic() - frozen >= a.settle:
                    break
                if time.monotonic() - started > a.timeout:
                    raise RuntimeError('timeout waiting for PHOTO_FROZEN; see %s' % log)
                time.sleep(.1)
            subprocess.run(['import', '-window', 'root', str(target)], env=display.env, check=True, timeout=60)
            print('PHOTO', target, flush=True)
    finally:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        display.close()


if __name__ == '__main__':
    main()
