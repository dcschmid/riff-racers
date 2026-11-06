#!/usr/bin/env python3
"""Hardware-verified Weather 3.0 comparisons using the existing benchmark.

No gameplay/build mutations. All cases have twelve active drivers and the same
seed, HIGH, fixed resolution, Vulkan, dynamic resolution off and no frame cap.
Separate profiler runs collect actual draw counters and process resident memory.
"""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CASES = [
    ('clear', 'iron_chorus', 'clear', 'no_fog'),
    ('dense', 'iron_chorus', 'clear', 'dense_fog'),
    ('rain', 'iron_chorus', 'heavy_rain', 'no_fog'),
    ('rain-fog', 'iron_chorus', 'heavy_rain', 'rain_with_fog'),
    ('snow', 'frostfire_run', 'heavy_snow', 'no_fog'),
    ('snow-fog-wind', 'frostfire_run', 'heavy_snow', 'snow_with_fog'),
    ('razor-ground', 'razorline_riot', 'clear', 'ground_fog'),
    ('cathedral-dense', 'cathedral_of_ash', 'cloudy', 'dense_fog'),
    ('thunder-rain-fog', 'machine_reign', 'heavy_rain', 'rain_with_fog'),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--engine', default=str(ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'))
    p.add_argument('--project-file', default='build/default/game.projectc')
    p.add_argument('--output', required=True)
    p.add_argument('--repeats', type=int, default=2)
    p.add_argument('--profiles-only', action='store_true')
    p.add_argument('--only', help='Comma separated case IDs; profile comparison runs only with the full matrix')
    args = p.parse_args()
    out = Path(args.output).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ['ALSOFT_DRIVERS'] = 'null'
    rows = []
    for repeat in range(0 if args.profiles_only else args.repeats):
        for label, track, state, atmosphere in CASES:
            if args.only and label not in args.only.split(','):
                continue
            config = ['racing.track=' + track, 'racing.weather_state=' + state,
                      'racing.atmosphere=' + atmosphere, 'racing.weather_seed=483927',
                      'racing.race_seed=731', 'racing.difficulty=headliner', 'racing.benchmark_seconds=15']
            name = label + '-' + str(repeat + 1)
            command = [sys.executable, str(ROOT / 'tools/render_audit/benchmark.py'), '--engine', args.engine,
                       '--project-file', args.project_file,
                       '--label', name, '--output', str(out), '--backend', 'vulkan', '--resolution', '1920x1080',
                       '--quality', 'HIGH', '--dynamic', 'OFF']
            for item in config:
                command += ['--config', item]
            subprocess.run(command, cwd=ROOT, check=True)
            row = json.loads((out / (name + '.json')).read_text())
            if row['racers'] != 12:
                raise RuntimeError('Performance case did not run the required twelve-driver field')
            rows.append(row)
            (out / ('frames-extra.json' if args.only else 'frames.json')).write_text(json.dumps(rows, indent=2) + '\n')
    # Existing native profiler dumps expose draw calls and memory; no guessed GPU counters.
    for label, track, state, atmosphere in ([] if args.only else CASES[:2]):
        # Same authored pose; shadow refresh every frame removes the normal
        # alternating shadow-pass counter from this draw-call comparison.
        values = ['display.fullscreen=0', 'display.width=1920', 'display.height=1080', 'racing.display_sync=0',
                  'racing.boot_mode=race', 'racing.autoplay=0', 'racing.difficulty=headliner',
                  'racing.review_node=150', 'racing.review_speed=0', 'racing.quality_override=shadow_rate=1',
                  'racing.race_seed=731', 'racing.weather_seed=483927', 'racing.track=' + track,
                  'racing.weather_state=' + state, 'racing.atmosphere=' + atmosphere,
                  'racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0',
                  'racing.frame_limit=0', 'racing.preferences=graphics_benchmark', 'racing.profile_dump=1',
                  'display.display_device_info=1', 'engine.run_while_iconified=1', 'sound.device=null']
        with (out / ('profile-controlled-' + label + '.log')).open('w') as stream:
            subprocess.run([args.engine, '--graphics-adapter=vulkan', *['--config=' + v for v in values],
                            args.project_file], cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                           env={**os.environ, 'DM_SERVICE_PORT': os.environ.get('DM_SERVICE_PORT', 'dynamic')}, check=True, timeout=120)
    print('ATMOSPHERE PERFORMANCE PASS', out)


if __name__ == '__main__':
    main()
