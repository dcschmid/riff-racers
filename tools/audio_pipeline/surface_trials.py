#!/usr/bin/env python3
"""S4-16: border trials in the REAL engine (Defold 1.14.1, Bullet kart on the real track scene).

The AI of a normal race never leaves the asphalt (a real lap on all five tracks: no change of ground; the recorded Iron Chorus run of S4-10: 0 changes in 90 s), so a race cannot show what the sound does at a
border. The collision probe of the game (game/main/collision_probe.lua, racing.collision_probe=<json>) puts the real kart somewhere with a heading, a speed and constant controls. Here it puts the kart
1.2 m inside the road edge of a flat straight run, aimed at the edge at 8, 16 and 30 degrees and at two speeds: the kart drives over the road edge, the kerb and onto the ground, hits the barrier, the
stuck rule puts it back on the road, the next trial starts on the road again. The audio runs as in a race (racing.audio_debug=1 prints `AUDIO_GROUND` every five seconds of audio steps): how often the
material really changed, how many of those changes the sound absorbed (shorter than the dwell), how often it changed class, how many voices each rolling sound started.

    surface_trials.py run --out DIR [--tracks iron_chorus,...]       (needs `./tools/defold build` of the current sources; one engine at a time in a private network namespace)
    surface_trials.py weather --out DIR --track T --preset P [--seconds 75]   (an AI drive under a weather preset: the local road against the global weather, the hiss and the swish)
    surface_trials.py judge LOG                                       (read one engine log)
"""
import argparse
import json
import math
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
from dev_lib.common import Engine, ensure_private_netns, write_json  # noqa: E402
import surface_matrix  # noqa: E402

ENGINE_BIN = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
RADEON_ICD = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
ANGLES = (8, 16, 30)
SPEEDS = (7, 10)
SECONDS = 3.5
PAIR = re.compile(r'(\w+)=(\S+)')


def heading(points, index):
    a, b = points[index % len(points)], points[(index + 1) % len(points)]
    return math.atan2(b['x'] - a['x'], b['z'] - a['z'])


def flat_straight(track, need=6):
    """The first node of the longest flat run whose heading stays within 0.04 rad (at least `need` nodes)."""
    points = track['points']
    n = len(points)
    flat = lambda i: (points[i % n].get('y', 0) or 0) == 0 and (points[(i + 1) % n].get('y', 0) or 0) == 0

    def straight(start, length):
        if not all(flat(start + k) for k in range(length)):
            return False
        h = [heading(points, start + k) for k in range(length)]
        return max(abs((a - b + math.pi) % (2 * math.pi) - math.pi) for a, b in zip(h, h[1:])) < 0.04
    for length in (12, 10, 8, need):
        found = [s for s in range(n) if straight(s, length)]
        if found:
            return found[len(found) // 2], length
    raise SystemExit('no flat straight run of %d nodes' % need)


def trials(track_id, kind='cross', node=None):
    track = json.loads((ROOT / surface_matrix.track_file(track_id)).read_text())
    start, length = flat_straight(track) if node is None else (node, 6)      # `node`: drive at a given road node (S4-19: the Cathedral's stone stretches)
    points = track['points']
    p = points[start]
    yaw = heading(points, start)
    half = (p.get('width') or track['width']) / 2
    out = []
    if kind == 'follow':
        # the game's own jump pilot (collision_probe.lua: it steers at a point 9 m ahead on a lane of the road and holds the speed) is put on lanes along the road edge: its steering sways, so the
        # kart touches the kerb for moments and comes back. `lane` is the lateral offset of the lane, measured the way the track builders measure it (half the width + d).
        for d in (-.5, -.25, -.1, 0.0, .1, .25):
            out.append(dict(id='follow_%+.2f' % d, kind='jump', node=start + 5, lane=half + d, speed=10, back=20, time=5.0, debug=True))
    elif kind == 'graze':
        # a shallow approach and a steady counter-steer, both signs (the sign of `steer` is not assumed): the kart may touch the kerb for a moment and come back
        for steer in (.2, -.2, .4, -.4):
            for angle in (4, 8):
                lateral = half - .5
                out.append(dict(id='graze_%d_deg_steer_%+.1f' % (angle, steer), x=p['x'] + math.cos(yaw) * lateral, y=(p.get('y', 0) or 0) + .28, z=p['z'] - math.sin(yaw) * lateral,
                                yaw=yaw + math.radians(angle), speed=8, steer=steer, throttle=.6, time=2.5, debug=True))
    else:
        for speed in SPEEDS:
            for angle in ANGLES:
                lateral = half - 1.2
                out.append(dict(id='edge_%d_deg_%d_ms' % (angle, speed), x=p['x'] + math.cos(yaw) * lateral, y=(p.get('y', 0) or 0) + .28, z=p['z'] - math.sin(yaw) * lateral,
                                yaw=yaw + math.radians(angle), speed=speed, steer=0, throttle=.6, time=SECONDS, debug=True))
    # a trial that only drives along the road: the last `AUDIO_GROUND` line of the run then covers everything before it
    out.append(dict(id='flush_road', x=p['x'], y=(p.get('y', 0) or 0) + .28, z=p['z'], yaw=yaw, speed=8, steer=0, throttle=.6, time=6.5, debug=False))
    return out, dict(node=start, run_nodes=length, half_width=half)


def parse(log):
    """The numbers of one engine log: the last AUDIO_GROUND line, the surface the probe saw (8 Hz) per trial, the trial results, the error lines."""
    ground = None
    for line in log.splitlines():
        if 'AUDIO_GROUND ' in line:
            body = line.split('AUDIO_GROUND ', 1)[1]
            values = dict(PAIR.findall(body))
            starts = [int(x) for x in values['starts'].split('/')]
            ground = {'class': values['class'], 'material': values['material'], 'raw': int(values['raw']), 'absorbed': int(values['absorbed']), 'changes': int(values['changes']),
                      'starts': dict(zip(('road', 'metal', 'offroad', 'kerb'), starts))}
    surfaces, results = {}, {}
    for line in log.splitlines():
        if 'COLLISION_DEBUG ' in line:
            fields = line.split('COLLISION_DEBUG ', 1)[1].split()
            values = dict(PAIR.findall(' '.join(fields[1:])))
            surfaces.setdefault(fields[0], []).append(values.get('surface'))
        elif 'COLLISION_TRIAL ' in line:
            values = dict(PAIR.findall(line.split('COLLISION_TRIAL ', 1)[1]))
            results[values['id']] = values
    flips = {key: sum(1 for a, b in zip(seq, seq[1:]) if a != b) for key, seq in surfaces.items()}
    # how long each stay off the road lasted (the probe samples the kart at 8 Hz: a stay is a count of samples x 0.125 s)
    stays = {}
    for key, seq in surfaces.items():
        runs, count = [], 0
        for word in seq:
            if word == 'offroad':
                count += 1
            elif count:
                runs.append(count * .125)
                count = 0
        if count:
            runs.append(count * .125)
        stays[key] = runs
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    return {'ground': ground, 'trial_offroad_stays_s': stays, 'trial_surface_flips': flips, 'trial_surface_values': {k: sorted(set(v)) for k, v in surfaces.items()}, 'trials_finished': len(results), 'errors': errors,
            'done': 'COLLISION_PROBE_DONE' in log}


def run_track(track_id, out, kind, wave=False, contacts=False, node=None):
    items, where = trials(track_id, kind, node)
    folder = Path(out) / track_id
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / 'trials.json'
    path.write_text(json.dumps(items))
    configs = ['racing.boot_mode=race', 'racing.collision_probe=%s' % path, 'physics.max_fixed_timesteps=8', 'engine.max_time_step=0.2', 'racing.audio_debug=1', 'racing.preferences=audio_probe',
               'racing.track=' + track_id, 'racing.race_seed=731', 'racing.difficulty=headliner', 'display.width=640', 'display.height=360', 'engine.run_while_iconified=1', 'profiler.port=0']
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2'}
    if contacts:
        configs.append('racing.audio_state=1')          # the dev recorder: AUDIO_STATE rows and, since S4-19, one AUDIO_CONTACT line per contact event
    if wave:
        # the mix the engine's own OpenAL Soft produces, written to a WAV file (the kerb loop is decoded and mixed by the real sound thread)
        conf = folder / 'alsoft.conf'
        conf.write_text('[general]\ndrivers=wave\n[wave]\nfile=%s\n' % (folder / 'mix.wav'))
        env.update({'ALSOFT_DRIVERS': 'wave', 'ALSOFT_CONF': str(conf)})
    with Engine(folder, configs=configs, size=(640, 360), env=env, engine_bin=ENGINE_BIN) as engine:
        deadline = time.monotonic() + 240
        while engine.proc.poll() is None and time.monotonic() < deadline:
            log = engine.log()
            if 'COLLISION_PROBE_DONE' in log and 'AUDIO_GROUND' in log.split('COLLISION_PROBE_DONE', 1)[-1] + ' ':
                break
            time.sleep(.5)
        time.sleep(1.0)
        log = engine.log()
    result = parse(log)
    result['where'] = where
    result['trials'] = [t['id'] for t in items]
    (folder / 'engine.log').write_text(log)
    return result


def weather_series(log):
    """Every AUDIO_GROUND line of a drive: the local and the global wet/snow, whether the local road was read, the levels of the two weather layers."""
    rows = []
    for line in log.splitlines():
        if 'AUDIO_GROUND ' not in line:
            continue
        values = dict(PAIR.findall(line.split('AUDIO_GROUND ', 1)[1]))
        wet, wet_global = (float(x) for x in values['wet'].split('/'))
        snow, snow_global = (float(x) for x in values['snow'].split('/'))
        rows.append({'class': values['class'], 'material': values['material'], 'wet_local': wet, 'wet_global': wet_global, 'snow_local': snow, 'snow_global': snow_global,
                     'local_road': values['local_road'] == 'true', 'hiss': float(values['hiss']), 'swish': float(values['swish']), 'changes': int(values['changes'])})
    return rows


def cmd_weather(args):
    ensure_private_netns([sys.executable, *sys.argv])
    folder = Path(args.out) / ('%s_%s' % (args.track, args.preset))
    folder.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.track=' + args.track, 'racing.race_seed=731', 'racing.difficulty=headliner', 'racing.audio_debug=1', 'racing.preferences=audio_probe',
               'racing.weather=on', 'racing.weather_preset=' + args.preset, 'racing.weather_log=1', 'physics.max_fixed_timesteps=8', 'engine.max_time_step=0.2', 'display.width=640', 'display.height=360',
               'engine.run_while_iconified=1', 'profiler.port=0']
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2'}
    with Engine(folder, configs=configs, size=(640, 360), env=env, engine_bin=ENGINE_BIN) as engine:
        end = time.monotonic() + args.seconds
        while engine.proc.poll() is None and time.monotonic() < end:
            time.sleep(.5)
        log = engine.log()
    (folder / 'engine.log').write_text(log)
    rows = weather_series(log)
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    summary = {'track': args.track, 'preset': args.preset, 'lines': len(rows), 'errors': errors, 'rows': rows}
    write_json(folder / 'summary.json', summary)
    if rows:
        peak = lambda key: max(r[key] for r in rows)
        print('%s %s: %d lines, local road read in %d, wet local/global peak %.2f/%.2f, snow local/global peak %.2f/%.2f, hiss peak %.2f, swish peak %.2f, errors %d' % (args.track, args.preset, len(rows),
              sum(1 for r in rows if r['local_road']), peak('wet_local'), peak('wet_global'), peak('snow_local'), peak('snow_global'), peak('hiss'), peak('swish'), len(errors)))
    else:
        print('%s %s: no AUDIO_GROUND line' % (args.track, args.preset))
    return 0


def cmd_run(args):
    ensure_private_netns([sys.executable, *sys.argv])
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    document = {'tracks': {}}
    for track_id in args.tracks.split(','):
        result = run_track(track_id, out, args.kind, args.wave, args.contacts, args.node)
        document['tracks'][track_id] = result
        g = result['ground'] or {}
        print('%-17s trials %d/%d raw material changes %s, absorbed %s, class changes %s, starts %s, errors %d' % (track_id, result['trials_finished'], len(result['trials']), g.get('raw'),
              g.get('absorbed'), g.get('changes'), g.get('starts'), len(result['errors'])), flush=True)
    write_json(out / 'summary.json', document)
    return 0


def cmd_judge(args):
    print(json.dumps(parse(Path(args.log).read_text(errors='replace')), indent=1, sort_keys=True))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    run = sub.add_parser('run')
    run.add_argument('--out', required=True)
    run.add_argument('--tracks', default=','.join(surface_matrix.IDS))
    run.add_argument('--kind', choices=['cross', 'graze', 'follow'], default='cross', help='cross: over the edge onto the ground; graze: a shallow touch of the kerb with a counter-steer; follow: the game pilot on lanes along the road edge')
    run.add_argument('--node', type=int, default=None, help='drive at this road node instead of the longest flat straight (the wall material follows the node: Cathedral nodes 24-63 are stone)')
    run.add_argument('--contacts', action='store_true', help='also record every contact event of the run (racing.audio_state=1: AUDIO_CONTACT lines in the engine log)')
    run.add_argument('--wave', action='store_true', help='also write the mix of the engine\'s own sound thread to <out>/<track>/mix.wav (OpenAL Soft wave driver)')
    weather = sub.add_parser('weather')
    weather.add_argument('--out', required=True)
    weather.add_argument('--track', required=True)
    weather.add_argument('--preset', required=True)
    weather.add_argument('--seconds', type=float, default=75)
    judge = sub.add_parser('judge')
    judge.add_argument('log')
    args = parser.parse_args(argv)
    return {'run': cmd_run, 'weather': cmd_weather, 'judge': cmd_judge}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
