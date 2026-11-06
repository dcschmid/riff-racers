#!/usr/bin/env python3
"""Weather 3.0 acceptance matrix through the existing native twelve-driver probe.

Skips draw submission for gameplay checks; screenshots/performance are separate GPU runs.
Build the archive first. Set ALSOFT_DRIVERS=null. No build or project mutations.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
CASES = [
    ('iron-clear', 'iron_chorus', 3, 'clear', 'no_fog'),
    ('iron-dense', 'iron_chorus', 3, 'clear', 'dense_fog'),
    ('razor-ground', 'razorline_riot', 5, 'clear', 'ground_fog'),
    ('cathedral-rolling', 'cathedral_of_ash', 7, 'cloudy', 'fog_rolling_in'),
    ('thunder-rain-fog', 'machine_reign', 9, 'heavy_rain', 'rain_with_fog'),
    ('frost-snow-fog-wind', 'frostfire_run', 11, 'heavy_snow', 'snow_with_fog'),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine', default=str(ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'))
    parser.add_argument('--output', required=True)
    parser.add_argument('--workers', type=int, default=5)
    parser.add_argument('--adapter', choices=('opengl', 'vulkan', 'null'), default='opengl')
    parser.add_argument('--resume', action='store_true', help='Reuse logs with a complete, validated twelve-driver result')
    args = parser.parse_args()
    out = Path(args.output).expanduser().resolve()
    out.mkdir(parents=True, exist_ok=True)
    os.environ['RIFF_FOUNDATION_EVIDENCE'] = str(out)
    os.environ['RIFF_GRAPHICS_ADAPTER'] = args.adapter
    os.environ['ALSOFT_DRIVERS'] = 'null'
    sys.path.insert(0, str(ROOT / 'tools/validation'))
    import foundation_probe
    import weather_probe

    def run(case):
        label, track, laps, state, atmosphere = case
        mode = {9: 'encore', 11: 'legendary_set'}.get(laps, 'headliner')
        log = out / (track + '-' + mode + '-731-' + label + '.log')
        if args.resume and log.exists():
            text = log.read_text()
            evidence = weather_probe.read(log)
            if ('FOUNDATION_PASS difficulty=' + mode + ' grid=12' in text and len(evidence['drivers']) == 12
                    and not re.search(r'ERROR:(SCRIPT|RESOURCE)', text)
                    and re.search(r'FOUNDATION_HAZARDS .* laps=' + str(laps) + r'\b', text)):
                print('REUSE PASS', label, flush=True)
                return dict(label=label, track=track, seed=731, difficulty=mode, grid=12, bounded_laps=laps, actual_laps=laps,
                            atmosphere=atmosphere, drivers=evidence['drivers'], log=str(log), evidence=evidence)
        result = foundation_probe.run(args.engine, mode, laps, seed=731, track=track,
            config=['racing.weather_seed=483927', 'racing.weather_log=1', 'racing.weather_state=' + state,
                    'racing.atmosphere=' + atmosphere, 'racing.headless_probe=1', 'display.fullscreen=0',
                    'racing.vsync=0', 'racing.frame_limit=30'], label=label)
        result.update(label=label, atmosphere=atmosphere, evidence=weather_probe.read(result['log']))
        ready = re.search(r'FOUNDATION_READY difficulty=\w+ grid=12 laps=(\d+)', Path(result['log']).read_text())
        if not ready or int(ready[1]) != laps:
            raise RuntimeError(label + ': actual race distance does not match the requested laps')
        result['actual_laps'] = int(ready[1])
        if result['grid'] != 12:
            raise RuntimeError(label + ': incomplete field')
        return result

    rows, failures = [], []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        pending = {pool.submit(run, case): case[0] for case in reversed(CASES)}
        for future in as_completed(pending):
            try:
                rows.append(future.result())
            except Exception as exc:
                failures.append(dict(case=pending[future], error=str(exc)))
                print('CASE FAIL', pending[future], str(exc)[-200:], flush=True)
            (out / 'matrix.json').write_text(json.dumps(dict(results=rows, failures=failures), indent=2) + '\n')
    if failures:
        print(json.dumps(failures, indent=2))
        return 1
    print('ATMOSPHERE NATIVE PASS: six races, five tracks, 3/5/7/9/11 laps, twelve drivers')
    return 0


if __name__ == '__main__':
    sys.exit(main())
