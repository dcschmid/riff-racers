#!/usr/bin/env python3
"""Comparable real-engine atmosphere captures; uses the established capture.py.

The comparisons use identical authored node starts and initial speeds. The separate field run
has twelve active racers. Never builds or modifies the weather of normal races.
"""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
CASES = [
    ('iron-clear', 'iron_chorus', 150, 'clear', 'no_fog'),
    ('iron-haze', 'iron_chorus', 150, 'clear', 'light_haze'),
    ('iron-morning', 'iron_chorus', 150, 'clear', 'morning_mist'),
    ('iron-dense', 'iron_chorus', 150, 'clear', 'dense_fog'),
    ('iron-ground-clear', 'iron_chorus', 60, 'clear', 'no_fog'),
    ('iron-ground', 'iron_chorus', 60, 'clear', 'ground_fog'),
    ('iron-rain', 'iron_chorus', 150, 'rain', 'no_fog'),
    ('iron-rain-fog', 'iron_chorus', 150, 'rain', 'rain_with_fog'),
    ('frost-snow', 'frostfire_run', 35, 'snow', 'no_fog'),
    ('frost-snow-fog', 'frostfire_run', 35, 'snow', 'snow_with_fog'),
    ('razor-ground', 'razorline_riot', 76, 'cloudy', 'ground_fog'),
    ('cathedral-ground', 'cathedral_of_ash', 27, 'cloudy', 'ground_fog'),
    ('thunder-mist', 'machine_reign', 240, 'rain', 'rain_with_fog'),
    ('frost-ground', 'frostfire_run', 35, 'clear_cold', 'ground_fog'),
    ('iron-banks', 'iron_chorus', 60, 'cloudy', 'fog_banks'),
    ('iron-reduced', 'iron_chorus', 150, 'clear', 'dense_fog'),
]
PAIRS = [
    ('clear-haze', 'iron-clear', 'iron-haze'),
    ('clear-morning', 'iron-clear', 'iron-morning'),
    ('clear-dense', 'iron-clear', 'iron-dense'),
    ('clear-ground', 'iron-ground-clear', 'iron-ground'),
    ('rain-rain-fog', 'iron-rain', 'iron-rain-fog'),
    ('snow-snow-fog', 'frost-snow', 'frost-snow-fog'),
    ('dense-reduced', 'iron-dense', 'iron-reduced'),
]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output', help='Defaults to the Linux XDG Downloads directory')
    p.add_argument('--only', help='Comma separated case IDs')
    args = p.parse_args()
    downloads = Path(subprocess.check_output(['xdg-user-dir', 'DOWNLOAD'], text=True).strip())
    out = Path(args.output).expanduser() if args.output else downloads / 'Riff Racers/Dynamic Weather 3.0'
    shots, pairs, reports = out / 'Screenshots', out / 'Vergleiche', out / 'Testberichte'
    for path in (shots, pairs, reports):
        path.mkdir(parents=True, exist_ok=True)
    metadata = []
    for label, track, node, weather, atmosphere in CASES:
        if args.only and label not in args.only.split(','):
            continue
        config = ['racing.weather_seed=483927', 'racing.weather_log=1', 'racing.weather_state=' + weather,
                  'racing.atmosphere=' + atmosphere, 'racing.autoplay=1', 'racing.graphics_quality=HIGH',
                  'racing.dynamic_resolution=OFF', 'racing.fog_scale=' + ('.45' if label == 'iron-reduced' else '1')]
        command = [sys.executable, str(ROOT / 'tools/render_audit/capture.py'), '--label', 'wx3-' + label,
                   '--real', '--track', track, '--views', 'none', '--node', 'shot=' + str(node) + ':22:0:2']
        for value in config:
            command += ['--config', value]
        subprocess.run(command, cwd=ROOT, check=True)
        source = ROOT / 'build/evidence/art-benchmark' / ('wx3-' + label)
        shutil.copy2(source / 'shot.png', shots / (label + '.png'))
        for log in source.glob('*.log'):
            shutil.copy2(log, reports / (label + '.log'))
        metadata.append(dict(label=label, track=track, node=node, config=config, source=str(source / 'shot.png')))
    for label, first, second in PAIRS:
        if not all((shots / (item + '.png')).exists() for item in (first, second)):
            continue
        subprocess.run(['montage', '-label', first, str(shots / (first + '.png')), '-label', second,
                        str(shots / (second + '.png')), '-tile', '2x1', '-geometry', '960x540+4+4',
                        '-pointsize', '18', str(pairs / (label + '.jpg'))], check=True)
    (reports / ('captures' + ('-' + args.only if args.only else '') + '.json')).write_text(json.dumps(metadata, indent=2) + '\n')
    print('ATMOSPHERE CAPTURES PASS', out)


if __name__ == '__main__':
    main()
