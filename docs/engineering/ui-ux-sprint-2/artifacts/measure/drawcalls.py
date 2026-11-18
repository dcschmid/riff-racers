#!/usr/bin/env python3
"""Package 00: draw-call baseline from Defold's own on-screen profiler (no repository tool measures draw calls).

The engine service message `@system:toggle_profile` (HTTP POST /post/@system/toggle_profile) shows the on-screen profiler, which lists the
frame's draw calls. A root screenshot of the private nested X display is cropped to the profiler panel; the number is READ BY EYE from that
image (no OCR), so the value is a measurement of what the engine itself reports, with the profiler's own overlay included in the frame.
    drawcalls.py scene {race|menu} --size 1280x800 --out DIR
Draw calls per frame do not depend on the frame rate, so this is valid while the desktop display is locked (unlike every timed run)."""
import argparse, os, re, subprocess, sys, time, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[0]
ROOT = Path('/home/danielschmid/dev/github/riff-racers')
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Engine, ensure_private_netns   # noqa: E402
from dev_lib.xkeys import XSession                        # noqa: E402

def post(engine, message):
    req = urllib.request.Request('http://127.0.0.1:%d/post/@system/%s' % (engine.port, message), data=b'', method='POST')
    urllib.request.urlopen(req, timeout=10).read()

def shot(engine, out, name, keep_full=False, panel=False):
    """Root screenshot of the private display; keeps a 640x26 strip with the `DrawCalls:` line (and optionally the Properties panel)."""
    out = Path(out); (out / 'strips').mkdir(exist_ok=True)
    full = out / ('full-' + name + '.png')
    subprocess.run(['import', '-window', 'root', '-define', 'png:compression-level=1', str(full)], check=True, timeout=60, env={**os.environ, 'DISPLAY': engine.x.display})
    subprocess.run(['magick', str(full), '-crop', '640x26+0+0', '+repage', str(out / 'strips' / (name + '.png'))], check=True, timeout=30)
    if panel:
        subprocess.run(['magick', str(full), '-crop', '360x640+920+20', '+repage', str(out / ('panel-' + name + '.png'))], check=True, timeout=30)
    if not keep_full:
        full.unlink()
    print('shot', name, flush=True)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('scene'); ap.add_argument('--size', default='1280x800'); ap.add_argument('--out', required=True)
    args = ap.parse_args()
    ensure_private_netns([sys.executable, os.path.abspath(__file__), *sys.argv[1:]])
    size = tuple(int(v) for v in args.size.split('x')); out = Path(args.out); out.mkdir(parents=True, exist_ok=True)
    if args.scene == 'race':
        cfg = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.race_seed=731', 'racing.weather=off', 'racing.preferences=dev-drawcalls', 'racing.track=iron_chorus',
               'racing.difficulty=warm_up', 'racing.devtools=1']
        with Engine(out / 'engine-race', configs=cfg, size=size) as engine:
            engine.wait_for(r'RR_EV \{[^}]*"event":"phase"[^}]*"phase":"racing"', 300, 'racing phase')
            time.sleep(8); post(engine, 'toggle_profile'); time.sleep(6)
            for i in range(10):
                shot(engine, out, 'dc-race-%s-%02d' % (args.size, i), keep_full=(i == 0), panel=(i in (0, 9))); time.sleep(4)
    else:
        cfg = ['racing.menu_probe=1', 'racing.preferences=dev-drawcalls-menu-%d' % os.getpid()]
        with Engine(out / 'engine-menu', configs=cfg, size=size) as engine:
            keys = XSession(engine.x.display)
            engine.wait_for(r'SHELL_STATE INTRO', 300); time.sleep(1.5); post(engine, 'toggle_profile'); time.sleep(4)
            shot(engine, out, 'dc-intro-%s-0' % args.size, panel=True); time.sleep(1.5); shot(engine, out, 'dc-intro-%s-1' % args.size)
            engine.wait_for(r'SHELL_STATE TITLE', 300); time.sleep(5); shot(engine, out, 'dc-title-%s-0' % args.size, panel=True); time.sleep(2); shot(engine, out, 'dc-title-%s-1' % args.size)
            keys.key('Return', hold=2.5); engine.wait_for(r'SHELL_STATE MAIN_MENU', 300); time.sleep(5); shot(engine, out, 'dc-main-menu-%s-0' % args.size, panel=True); time.sleep(2); shot(engine, out, 'dc-main-menu-%s-1' % args.size)
            keys.key('Return', hold=2.5); engine.wait_for(r'SHELL_VIEW TRACK_SELECT track', 300); time.sleep(5); shot(engine, out, 'dc-track-select-%s-0' % args.size, panel=True); time.sleep(2); shot(engine, out, 'dc-track-select-%s-1' % args.size)
            keys.key('Return', hold=2.5); engine.wait_for(r'SHELL_STATE DIFFICULTY', 300); time.sleep(5); shot(engine, out, 'dc-difficulty-%s-0' % args.size, panel=True); time.sleep(2); shot(engine, out, 'dc-difficulty-%s-1' % args.size)

if __name__ == '__main__':
    main()
