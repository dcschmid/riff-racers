#!/usr/bin/env python3
"""Weather screenshots from the real race camera: a full 12-driver race (autoplay), one screenshot every few seconds after the start.

Unlike capture.py (a fixed number of views at fixed moments) this one lets the race run and takes a series, so drifts, passes, puddles and
changes of the weather are caught wherever they happen. The engine is the real one with the real renderer (Xvfb, software GL, or --real for the
desktop GPU); the race is a normal race with the development weather settings.

  xvfb-run -a -s '-screen 0 1280x720x24' python3 tools/render_audit/weather_shots.py --label rain-drift --track iron_chorus \
      --config racing.weather_state=heavy_rain --times 8,14,20,26,32,38 [--laps 3] [--sheet]

Output: build/evidence/weather/<label>/t<seconds>.png (+ sheet.jpg with --sheet), engine.log. With --state-at the weather state is changed while the
race runs (a development override through the Automation Bridge is not needed: use racing.weather_seed / racing.weather_scenario for a timeline).
"""
import argparse, os, subprocess, sys, time
os.environ.setdefault('ALSOFT_DRIVERS', 'null')
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
p = argparse.ArgumentParser()
p.add_argument('--label', required=True)
p.add_argument('--track', default='iron_chorus')
p.add_argument('--engine', default=str(next((e for e in (ROOT / '.cache/defold/dmengine', ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine') if e.exists()), ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine')))
p.add_argument('--project-file', default='build/default/game.projectc')
p.add_argument('--config', action='append', default=[])
p.add_argument('--times', default='8,14,20,26', help='seconds after the race went green (about four seconds after the engine was ready)')
p.add_argument('--laps', type=int, default=0, help='racing.foundation_laps (0: the track default)')
p.add_argument('--timeout', type=int, default=420)
p.add_argument('--sheet', action='store_true', help='also write a contact sheet (ImageMagick montage)')
p.add_argument('--real', action='store_true', help='run on the real desktop (GPU) and capture only the game window')
a = p.parse_args()
out = ROOT / 'build/evidence/weather' / a.label
out.mkdir(parents=True, exist_ok=True)
times = [float(t) for t in a.times.split(',') if t]
configs = dict(c.split('=', 1) for c in ['display.fullscreen=0', 'racing.display_sync=0', 'racing.preferences=render_capture', 'racing.boot_mode=race', 'racing.autoplay=1', 'racing.smoke=1',
                                          'physics.max_fixed_timesteps=8', 'engine.max_time_step=0.2', 'engine.run_while_iconified=1', 'sound.device=null', 'racing.track=' + a.track, *a.config])
if a.laps:
    configs['racing.foundation_laps'] = str(a.laps)
log = out / 'engine.log'
command = [a.engine, *['--config=' + k + '=' + v for k, v in configs.items()], a.project_file]


def shot(name, proc):
    target = 'root'
    if a.real:
        sys.path.insert(0, str(ROOT / 'tools/validation'))
        from graphics_window import find_window
        target = find_window(os.getpgid(proc.pid))
    for attempt in range(4):
        try:
            subprocess.run(['import', '-window', target, str(out / (name + '.png'))], check=True, timeout=25)
            return
        except subprocess.TimeoutExpired:
            if attempt == 3:
                raise
            time.sleep(1)


with log.open('w') as stream:
    proc = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT, start_new_session=a.real,
                            env={**os.environ, 'DM_SERVICE_PORT': os.environ.get('DM_SERVICE_PORT', 'dynamic'),
                                 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '4')})
    started = time.monotonic()
    green = None
    done = set()
    try:
        while proc.poll() is None and len(done) < len(times):
            text = log.read_text(errors='replace')
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                raise RuntimeError('engine error; inspect ' + str(log))
            if green is None and ('RUNTIME_SMOKE_READY' in text or 'SHELL_RACE_PHASE countdown' in text or 'RIFF_GRAPHICS_RACE_READY' in text):
                green = time.monotonic() + 4          # the countdown takes about four seconds
            if green is not None:
                for t in times:
                    if t not in done and time.monotonic() - green >= t:
                        shot('t%d' % t, proc)
                        done.add(t)
                        print('CAPTURED', out / ('t%d.png' % t), flush=True)
            if time.monotonic() - started > a.timeout:
                raise RuntimeError('timeout')
            time.sleep(.1)
        if len(done) < len(times):
            raise RuntimeError('engine exited early; inspect ' + str(log))
    finally:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
if a.sheet:
    files = [str(out / ('t%d.png' % t)) for t in times]
    subprocess.run(['montage', '-label', '%t', *files, '-tile', '2x', '-geometry', '960x540+3+3', '-pointsize', '16', str(out / 'sheet.jpg')], check=True)
    print('SHEET', out / 'sheet.jpg')
print('WEATHER SHOTS PASS', out)
