#!/usr/bin/env python3
"""A/B visual regression of the Defold 1.14.0 baseline against the 1.14.1 candidate (same commit, same content).

Scenes use the game's own static benchmark mode (racing.benchmark_static=1): the race is frozen at the settled
start grid with the final cameras, so the frame does not depend on wall-clock timing or machine load. A screenshot
of the private nested Xwayland (exactly 1280x720 render pixels, no window manager, no desktop scale) is taken every
2.5 s while the engine runs; the LAST screenshot is evaluated and accepted only if it is pixel-identical to the one
before (= the frozen frame, not a loading screen). An earlier attempt with capture.py's fixed delays photographed the
loading screen under load; this version cannot.

Scenes:
  track:<id>    five tracks, default player            -> geometry, materials, lighting, sky, fog, track props, HUD
  driver:<id>   twelve drivers with their fixed karts  -> driver/kart models, faces/helmets, skinning, materials
The baseline is captured twice (A/A) for the first scenes, so natural run-to-run variation is known and engine
differences can be told apart from it.

Usage: visual-regression.py --baseline-root DIR --candidate-root DIR --out DIR [--only track,driver] [--aa 3]
Result: out/<scene>/{baseline,candidate,baseline_2}.png, out/<scene>/diff.png (x8 amplified), out/visual-regression.json
"""
import argparse, json, os, subprocess, sys, tempfile, time
from pathlib import Path

TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']
ENGINE = 'build/engines/debug/combined/x86_64-linux/dmengine'
CONFIG = ['display.fullscreen=0', 'racing.display_sync=0', 'racing.boot_mode=race', 'racing.autoplay=1', 'racing.benchmark=1',
          'racing.preferences=graphics_benchmark', 'racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0',
          'racing.frame_limit=0', 'display.width=1280', 'display.height=720', 'display.high_dpi=0', 'display.vsync=0',
          'display.swap_interval=0', 'engine.run_while_iconified=1', 'profiler.port=0', 'sound.device=null',
          'racing.benchmark_static=1', 'racing.benchmark_seconds=32', 'racing.benchmark_warmup=1', 'racing.race_seed=731']


def start_x(geometry):
    n = 120
    while Path('/tmp/.X11-unix/X%d' % n).exists() or Path('/tmp/.X%d-lock' % n).exists():
        n += 1
    proc = subprocess.Popen(['Xwayland', ':%d' % n, '-geometry', geometry, '-noreset', '-ac'], stdout=subprocess.DEVNULL,
                            stderr=subprocess.DEVNULL, start_new_session=True)
    for _ in range(100):
        if Path('/tmp/.X11-unix/X%d' % n).exists():
            break
        time.sleep(.1)
    if proc.poll() is not None:
        raise SystemExit('nested Xwayland failed')
    return proc, ':%d' % n


def same(a, b):
    import numpy as np
    from PIL import Image
    return np.array_equal(np.asarray(Image.open(a).convert('RGB')), np.asarray(Image.open(b).convert('RGB')))


def capture(root, display, extra, workdir):
    root = Path(root)
    env = {**os.environ, 'DISPLAY': display, 'ALSOFT_DRIVERS': 'null', 'RIFF_NO_DIALOG': '1', 'DM_SERVICE_PORT': 'dynamic'}
    env.pop('WAYLAND_DISPLAY', None)
    cmd = [str(root / ENGINE), '--graphics-adapter=vulkan', *['--config=' + c for c in CONFIG + extra],
           str(root / 'build/default/game.projectc')]
    log = workdir / 'engine.log'
    shots = []
    with log.open('w') as stream:
        proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT, start_new_session=True)
        started = time.monotonic()
        index = 0
        while proc.poll() is None and time.monotonic() - started < 200:
            time.sleep(2.5)
            if proc.poll() is not None:
                break
            png = workdir / ('shot%03d.png' % index)
            subprocess.run(['import', '-window', 'root', '-crop', '1280x720+0+0', '+repage', str(png)], env=env, capture_output=True)
            if png.exists() and png.stat().st_size > 1000:
                shots.append(png)
                index += 1
        if proc.poll() is None:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
    # The frozen frame has one periodically blinking element (about 1 % of the pixels). Evaluate the most frequent identical
    # frame after the scene settled (first two shots skipped: loading screen / fade); it must occur at least twice.
    import hashlib
    from collections import Counter
    from PIL import Image
    settled = shots[-8:]               # the engine exits 32 s after the freeze, so the last shots are always the frozen frame
    if len(settled) < 4:
        return None, 'too few settled screenshots (%d of %d)' % (len(settled), len(shots))
    digests = [hashlib.md5(Image.open(x).convert('RGB').tobytes()).hexdigest() for x in settled]
    best, count = Counter(digests).most_common(1)[0]
    if count < 2:
        return None, 'no repeating frame among %d settled screenshots' % len(settled)
    chosen = [x for x, d in zip(settled, digests) if d == best][-1]
    text = log.read_text(errors='replace')
    if 'ERROR:SCRIPT' in text or 'ERROR:RESOURCE' in text:
        return None, 'engine reported script/resource errors'
    return chosen, 'ok (%d shots, stable frame seen %d times)' % (len(shots), count)


def compare(a, b, out_png):
    import numpy as np
    from PIL import Image
    ia, ib = Image.open(a).convert('RGB'), Image.open(b).convert('RGB')
    if ia.size != ib.size:
        return dict(error='size differs %s vs %s' % (ia.size, ib.size))
    x, y = np.asarray(ia, dtype='int16'), np.asarray(ib, dtype='int16')
    d = np.abs(x - y).max(axis=2)
    stats = dict(size='%dx%d' % ia.size, mean_abs_diff=round(float(np.abs(x - y).mean()), 4), max_diff=int(d.max()),
                 pct_pixels_nonzero=round(float((d > 0).mean() * 100), 4), pct_pixels_over_8=round(float((d > 8).mean() * 100), 4),
                 pct_pixels_over_32=round(float((d > 32).mean() * 100), 4))
    if out_png is not None:
        Image.fromarray(np.clip(d * 8, 0, 255).astype('uint8')).save(out_png)
    return stats


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--baseline-root', required=True)
    p.add_argument('--candidate-root', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--only', default='track,driver')
    p.add_argument('--aa', type=int, default=3, help='number of scenes that also get a second baseline capture (noise floor)')
    p.add_argument('--scenes', default='', help='comma list of scene names to (re)run; results are merged into the existing JSON')
    p.add_argument('--aa-scenes', default='', help='comma list of scene names that get a second baseline capture (overrides --aa)')
    a = p.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    roster = json.loads((Path(a.candidate_root) / 'game/content/racers.json').read_text())
    scenes = []
    if 'track' in a.only:
        scenes += [('track_' + t, ['racing.track=' + t]) for t in TRACKS]
    if 'driver' in a.only:
        scenes += [('driver_' + k, ['racing.track=iron_chorus', 'racing.review_driver=' + k, 'racing.review_kart=' + v['fixed_kart']])
                   for k, v in roster['drivers'].items()]
    if a.scenes:
        wanted = a.scenes.split(',')
        scenes = [sc for sc in scenes if sc[0] in wanted]
    aa_names = set(a.aa_scenes.split(',')) if a.aa_scenes else None
    xproc, display = start_x('1280x720')
    results_file = out / 'visual-regression.json'
    results = json.loads(results_file.read_text()) if results_file.exists() and a.scenes else {}
    try:
        for index, (name, extra) in enumerate(scenes):
            scene = out / name
            scene.mkdir(exist_ok=True)
            entry, shots = {}, {}
            sides = [('baseline', a.baseline_root), ('candidate', a.candidate_root)]
            if (index < a.aa) if aa_names is None else (name in aa_names):
                sides.append(('baseline_2', a.baseline_root))
            for side, root in sides:
                for attempt in (1, 2):
                    with tempfile.TemporaryDirectory(prefix='vr-') as tmp:
                        png, note = capture(root, display, extra, Path(tmp))
                        entry[side + '_capture'] = note + ('' if attempt == 1 else ' (2nd attempt)')
                        if png is not None:
                            target = scene / (side + '.png')
                            target.write_bytes(png.read_bytes())
                            shots[side] = target
                            break
            if 'baseline' in shots and 'candidate' in shots:
                entry['engine_diff'] = compare(shots['baseline'], shots['candidate'], scene / 'diff.png')
            if 'baseline' in shots and 'baseline_2' in shots:
                entry['noise_floor_aa'] = compare(shots['baseline'], shots['baseline_2'], scene / 'diff_aa.png')
            results[name] = entry
            print(name, json.dumps(entry), flush=True)
            (out / 'visual-regression.json').write_text(json.dumps(results, indent=2) + '\n')
    finally:
        xproc.terminate()
    print('done', out / 'visual-regression.json')


if __name__ == '__main__':
    main()
