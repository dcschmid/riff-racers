#!/usr/bin/env python3
"""The weather states of the brief, from the real race camera: one comparable screenshot per state, same place, same camera, optional side-by-side with another build.

Every case starts the player kart on the racing line at a node with some speed (capture.py --node: the rest of the field is parked; the delay is seconds after the race is
ready, the HUD race time at the shot is about 0.45 s less) under a forced weather
(racing.weather_state / racing.wetness / racing.snow), waits for the race to run and takes the real window. `--project-file` and `--engine` select the build to
photograph, so the same script photographs the old weather system (a scratch build of an older commit) and the new one, and `--pair` makes the contact sheets.

  python3 tools/render_audit/weather_evidence.py --label after [--only 03,04] [--jobs 3]     (every capture starts its own Xvfb: capture.py photographs the display root, so
                                                                                               parallel captures on one shared display would overwrite each other)
  python3 tools/render_audit/weather_evidence.py --pair before after          (side-by-side sheets into docs/images/weather/compare)

Output: build/evidence/weather-states/<label>/<case>.png
"""
import argparse, os, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'build/evidence/weather-states'
IRON = ('iron_chorus', 150, 22, 0, 3.0)
FROST = ('frostfire_run', 40, 22, 0, 3.0)
CASES = [
    ('01-sunny', 'Sunny: dry road, the original materials', IRON, ['racing.weather_state=clear']),
    ('02-cloudy', 'Cloudy: a changed mood of light', IRON, ['racing.weather_state=cloudy']),
    ('03-light-rain', 'Light rain: visible drops, first wet patches', IRON, ['racing.weather_state=light_rain', 'racing.wetness=0.45']),
    ('04-heavy-rain', 'Heavy rain: dense rain, a wet, shining road', IRON, ['racing.weather_state=heavy_rain']),
    ('05-rain-ends', 'The rain has stopped, the road stays wet', IRON, ['racing.weather_state=cloudy', 'racing.wetness=0.85']),
    ('06-drying', 'Drying: patches of dry road in the wet', IRON, ['racing.weather_state=clear', 'racing.wetness=0.32']),
    ('07-light-snow', 'Light snow', FROST, ['racing.weather_state=light_snow']),
    ('08-heavy-snow', 'Heavy snow: dense, but drivable', FROST, ['racing.weather_state=heavy_snow']),
    ('09-snow-road', 'Snow on the road, no snowfall', FROST, ['racing.weather_state=clear_cold', 'racing.snow=0.9']),
    ('10-kart-in-snow', 'A kart in snow: powder and tracks', ('frostfire_run', 40, 26, 0, 9.0), ['racing.weather_state=snow']),
    ('11-kart-in-puddle', 'A kart in a puddle: splash', ('iron_chorus', 150, 26, -1.25, 2.6), ['racing.weather_state=heavy_rain']),
    ('12-wet-trail', 'A wet road behind a fast kart', ('iron_chorus', 150, 28, 0, 6.0), ['racing.weather_state=heavy_rain']),
    ('13-packed-snow', 'Packed snow: driven flat, duller and glossy (no old equivalent)', FROST, ['racing.weather_state=clear_cold', 'racing.snow=0.85', 'racing.snow_packed=0.95']),
    ('14-slush', 'Slush: snow and water together, grey and wet (no old equivalent)', FROST, ['racing.weather_state=clear_cold', 'racing.snow=0.75', 'racing.wetness=0.65']),
    ('15-kart-in-slush', 'A kart in slush: heavy grey spray (no old equivalent)', ('frostfire_run', 40, 26, 0, 9.0), ['racing.weather_state=clear_cold', 'racing.snow=0.75', 'racing.wetness=0.65']),
]


def capture(label, case, args):
    key, _, (track, node, speed, lane, delay), config = case
    out = OUT / label / key
    out.mkdir(parents=True, exist_ok=True)
    command = ['xvfb-run', '-a', '-s', '-screen 0 1280x720x24', sys.executable, str(ROOT / 'tools/render_audit/capture.py'), '--label', 'wx-state-%s-%s' % (label, key), '--track', track, '--views', 'none',
               '--timeout', '600', '--project-file', args.project_file, '--node', 'shot=%d:%s:%s:%s' % (node, speed, lane, delay)]
    if args.engine:
        command += ['--engine', args.engine]
    for item in config:
        command += ['--config', item]
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    source = ROOT / ('build/evidence/art-benchmark/wx-state-%s-%s/shot.png' % (label, key))
    if done.returncode != 0 or not source.exists():
        print('FAIL', key, (done.stdout + done.stderr)[-400:], flush=True)
        return None
    target = OUT / label / (key + '.png')
    target.write_bytes(source.read_bytes())
    print('OK', key, flush=True)
    return target


def pair(before, after):
    compare = ROOT / 'docs/images/weather/compare'
    compare.mkdir(parents=True, exist_ok=True)
    for key, title, *_ in CASES:
        a, b = OUT / before / (key + '.png'), OUT / after / (key + '.png')
        if not (a.exists() and b.exists()):
            continue
        target = compare / (key + '.jpg')
        subprocess.run(['montage', '-label', 'before', str(a), '-label', 'after', str(b), '-tile', '2x1', '-geometry', '800x450+3+3', '-pointsize', '15', '-quality', '86', str(target)], check=True)
        print('PAIR', target.relative_to(ROOT), '-', title)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--label', default='')
    ap.add_argument('--only', default='', help='comma list of case numbers (03,04)')
    ap.add_argument('--jobs', type=int, default=3)
    ap.add_argument('--project-file', default='build/default/game.projectc')
    ap.add_argument('--engine', default='')
    ap.add_argument('--pair', nargs=2, metavar=('BEFORE', 'AFTER'))
    args = ap.parse_args()
    if args.pair:
        pair(*args.pair)
        return 0
    if not args.label:
        ap.error('--label is required')
    wanted = [c for c in CASES if not args.only or c[0].split('-')[0] in args.only.split(',')]
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(lambda case: capture(args.label, case, args), wanted))
    return 0 if all(results) else 1


if __name__ == '__main__':
    sys.exit(main())
