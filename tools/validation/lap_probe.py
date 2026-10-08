#!/usr/bin/env python3
"""Actual-engine timed laps (real Bullet ground, ramps, walls, route decks, pistons).

  python3 tools/validation/lap_probe.py <dmengine> [profile ...] [--laps N] [--timeout S] [--shots]

Each profile is a separate run of the opt-in game/main/lap_probe.lua fixture: the player is driven
by the shared AI module at a skill profile while the rest of the field is parked. Results are
appended to build/evidence/lap-probe.json. These are calibrated bots, not human playtests.
"""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args
OUTPUT = engine_args.evidence_dir(ROOT)


def run(engine, profile, laps, timeout, port, shots=None):
    log = OUTPUT / ('lap-' + profile.replace(':', '-') + '.log')
    command = [engine,'--config=racing.boot_mode=race', f'--config=racing.lap_probe={profile}', f'--config=racing.lap_probe_laps={laps}',
               '--config=physics.max_fixed_timesteps=8', '--config=engine.max_time_step=0.2',
               '--config=sound.device=null', f'--config=engine.webserver_port={port}',
               '--config=display.width=' + ('1280' if shots else '640'), '--config=display.height=' + ('720' if shots else '360'), *engine_args.track_config(), engine_args.project_file()]
    with log.open('w') as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT,
                                   env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
        started = time.monotonic()
        taken = {}                                          # route id -> wall time of its first entry (--shots)
        while process.poll() is None:
            text = log.read_text()
            for line in text.splitlines() if shots else ():
                if 'LAP_PROBE_ROUTE_ENTER ' in line:
                    taken.setdefault(line.split('LAP_PROBE_ROUTE_ENTER ', 1)[1].split()[0], [time.monotonic(), 0])
            for route, state in taken.items():
                due = [.4, 2.5, 5.0, 7.5, 10.0, 12.5]           # wall seconds after entering: mouth ... exit of a corridor (software rendering runs slower than real time)
                if state[1] < len(due) and time.monotonic() - state[0] >= due[state[1]]:
                    subprocess.run(['import', '-window', 'root', str(shots / f'{profile.replace(":", "-")}-{route}-{state[1] + 1}.png')], check=True, timeout=15)
                    state[1] += 1
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
            if time.monotonic() - started > timeout:
                process.terminate(); raise RuntimeError(f'{profile}: lap probe exceeded {timeout}s')
            time.sleep(.5)
    text = log.read_text()
    line = next((l for l in text.splitlines() if 'LAP_PROBE_PASS ' in l), None)
    if process.returncode != 0 or not line:
        raise RuntimeError(f'{profile}: lap probe failed; inspect {log}')
    result = dict(item.split('=', 1) for item in line.split('LAP_PROBE_PASS ',1)[1].split() if '=' in item)
    result['laps_times'] = [float(l.split('LAP_PROBE_LAP ',1)[1].split()[1]) for l in text.splitlines() if 'LAP_PROBE_LAP ' in l]
    result['routes'] = line.split('routes:')[1].strip() if 'routes:' in line else ''
    result['wall_seconds'] = round(time.monotonic() - started, 1)
    return result


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    shots = None
    if '--shots' in args:
        shots = OUTPUT / 'route-shots'; shots.mkdir(parents=True, exist_ok=True); args.remove('--shots')
    laps = int(args.pop(args.index('--laps') + 1)) if '--laps' in args else 3
    if '--laps' in args: args.remove('--laps')
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 900
    if '--timeout' in args: args.remove('--timeout')
    profiles = args or ['novice', 'normal', 'expert']
    results = {}
    for n, profile in enumerate(profiles):
        results[profile] = run(engine, profile, laps, timeout, 8110 + n, shots)
        r = results[profile]
        print(f"LAP {profile:12s} flying {float(r['flying']):6.2f}s laps {r['laps_times']} groove {r['groove']} "
              f"hits {r['hits']} recov {r['recov']} routes {r['routes']} ({r['wall_seconds']}s wall)")
    path = OUTPUT / 'lap-probe.json'
    merged = json.loads(path.read_text()) if path.is_file() else {}
    merged.update(results)
    path.write_text(json.dumps(merged, indent=2) + '\n')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('LAP PROBE FAIL:', error); sys.exit(1)
