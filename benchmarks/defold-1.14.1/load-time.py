#!/usr/bin/env python3
"""Start-to-race load time and (optionally) Defold 1.14.1 resource-loading profile of the real game project.

Launches the engine directly with the same benchmark configuration as run-benchmark.py (tiny measurement window) and
timestamps marker lines on the live log:

  t_first_line  first engine log line after exec               (process + engine init)
  t_scripts     RIFF_BUILD                                      (resources loaded, game scripts running)
  t_racing      RENDER_BENCHMARK_WARMUP                         (race left the countdown: scene fully built and driving)
  t_exit        process end

--resource-profile adds the debug override resource.profile=1 to the engine command line ONLY (game.project is not
touched); the engine then logs total and per-stage resource loading times at INFO level. Nested loads are reported by the
engine as nested numbers - they are listed as printed, never summed here.

Usage: load-time.py --project-root DIR --engine PATH --label L --out DIR --display :N [--track T] [--runs 3] [--resource-profile]
"""
import argparse, json, os, re, statistics, subprocess, sys, threading, time
from pathlib import Path

DEFAULTS = ['display.fullscreen=0', 'racing.display_sync=0', 'racing.boot_mode=race', 'racing.autoplay=1', 'racing.benchmark=1',
            'racing.preferences=graphics_benchmark', 'racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0',
            'racing.frame_limit=0', 'display.width=1280', 'display.height=800', 'display.high_dpi=0', 'display.vsync=0',
            'display.swap_interval=0', 'engine.run_while_iconified=1', 'profiler.port=0', 'sound.device=null',
            'racing.benchmark_racing=1', 'racing.benchmark_seconds=4', 'racing.benchmark_warmup=1']


def one_run(engine, project, root, track, display, extra):
    env = {**os.environ, 'DISPLAY': display, 'ALSOFT_DRIVERS': 'null', 'RIFF_NO_DIALOG': '1', 'DM_SERVICE_PORT': 'dynamic'}
    env.pop('WAYLAND_DISPLAY', None)
    configs = DEFAULTS + ['racing.track=' + track] + extra
    cmd = [str(engine), '--graphics-adapter=vulkan', *['--config=' + c for c in configs], str(project)]
    marks, lines = {}, []
    t0 = time.monotonic()
    proc = subprocess.Popen(cmd, cwd=root, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, start_new_session=True)

    def reader():
        for line in proc.stdout:
            now = time.monotonic() - t0
            lines.append((round(now, 3), line.rstrip('\n')))
            marks.setdefault('t_first_line', now)
            if 'RIFF_BUILD' in line:
                marks.setdefault('t_scripts', now)
            if 'RENDER_BENCHMARK_WARMUP' in line:
                marks.setdefault('t_racing', now)
    thread = threading.Thread(target=reader, daemon=True)
    thread.start()
    try:
        proc.wait(timeout=180)
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, 15)
        proc.wait(timeout=10)
    thread.join(timeout=3)
    marks['t_exit'] = time.monotonic() - t0
    return {k: round(v, 2) for k, v in marks.items()}, lines, proc.returncode


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--project-root', required=True)
    p.add_argument('--engine', required=True)
    p.add_argument('--label', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--display', required=True)
    p.add_argument('--track', default='iron_chorus')
    p.add_argument('--runs', type=int, default=3)
    p.add_argument('--resource-profile', action='store_true')
    a = p.parse_args()
    root = Path(a.project_root).resolve()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    project = root / 'build/default/game.projectc'
    runs = []
    profile_lines = []
    for i in range(1, a.runs + 1):
        marks, lines, code = one_run(a.engine, project, root, a.track, a.display, ['resource.profile=1'] if a.resource_profile else [])
        marks['exit_code'] = code
        marks['to_scripts_s'] = round(marks.get('t_scripts', 0) - marks.get('t_first_line', 0), 2) if 't_scripts' in marks else None
        marks['to_racing_s'] = round(marks['t_racing'] - marks['t_first_line'], 2) if 't_racing' in marks else None
        runs.append(marks)
        if a.resource_profile and i == 1:
            profile_lines = [(t, l) for t, l in lines if re.search(r'(?i)resource|profil|load', l) and 'RENDER_BENCHMARK' not in l][:400]
    result = dict(label=a.label, track=a.track, runs=runs, resource_profile=a.resource_profile)
    for key in ('to_scripts_s', 'to_racing_s'):
        vals = [r[key] for r in runs if r.get(key) is not None]
        result['median_' + key] = round(statistics.median(vals), 2) if vals else None
        result['range_' + key] = [min(vals), max(vals)] if vals else None
    if profile_lines:
        (out / (a.label + '.resource-profile.txt')).write_text('\n'.join('%8.3f  %s' % x for x in profile_lines) + '\n')
        result['resource_profile_lines'] = len(profile_lines)
    (out / (a.label + '.json')).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k: v for k, v in result.items() if k != 'runs'}))


if __name__ == '__main__':
    main()
