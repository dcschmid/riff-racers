#!/usr/bin/env python3
"""Actual-engine trials of the Razorline Riot PIT LANE (real Bullet ground and walls, gates, laps, recovery).

  python3 tools/validation/pit_probe.py <dmengine> [scenario ...] [--timeout S]

Each scenario is one run of the opt-in game/main/pit_probe.lua fixture (racing.pit_probe=<spec>): a scripted pilot drives the lane, the racing line, a
reversed lane or straight into a wall, and the run reports the gates it was credited, the laps, wall contacts, recovery and where it ended. The
expectation per scenario is part of this file (the anti-exploit contract: no skipped gate, no double finish, no way through the walls, the lane is
slower than the racing line). Results are appended to build/evidence/razorline_riot/pit-probe.json. These are scripted bots, not human playtests.
"""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args

OUTPUT = engine_args.evidence_dir(ROOT)
CHECKPOINTS = '22-23-24-1-2'           # the gates between the pit entry and the pit exit, in lap order


def through(r):
    credited = r['credited'][3:] if r['credited'].startswith('21-') else r['credited']      # a run that starts before gate 21 is credited that gate first
    return credited.startswith(CHECKPOINTS) and int(r['laps']) == 1 and int(r['recov']) == 0


# name -> (spec, check(result) -> error text or None)
SCENARIOS = {
    'lane':      ('mode=lane,speed=22',           lambda r: None if through(r) and int(r['end_lane']) == 0 else 'the lane lap must credit ' + CHECKPOINTS + ' exactly once, without recovery'),
    'lane_slow': ('mode=lane,speed=14',           lambda r: None if through(r) else 'a slow pass through the lane must credit the same gates'),
    'noisy':     ('mode=lane,speed=22,noise=.35',  lambda r: None if through(r) and int(r['walls']) <= 8 else 'an imprecise analog driver (steering weave) must still get through the lane'),
    'main':      ('mode=main,speed=22',           lambda r: None if through(r) else 'the racing line must credit ' + CHECKPOINTS),
    'late':      ('mode=late,speed=26,start=14',  lambda r: None if through(r) and int(r['walls']) == 0 else 'a late-braking driver on the racing line must not snag the pit entry nose'),
    'reverse':   ('mode=reverse,speed=12',        lambda r: None if r['credited'] == 'none' and int(r['laps']) == 0 and int(r['passed']) == 0 else 'driving the lane backwards must grant nothing'),
    'pocket':    ('mode=pocket,speed=20',         lambda r: None if int(r['walls']) >= 1 and int(r['end_lane']) == 1 and int(r['end_road']) == 0 and r['credited'] == 'none' else 'the road-side pit wall must stop a kart that tries to cross into the pocket'),
    'garage':    ('mode=garage,speed=20',         lambda r: None if int(r['walls']) >= 1 and int(r['end_lane']) == 1 and r['credited'] == 'none' else 'the counter wall of the bay row must stop a kart on the apron'),
    'corner':    ('mode=corner,speed=22',         lambda r: None if int(r['walls']) >= 1 and int(r['end_road']) == 1 else 'the racing barrier must hold a kart that runs straight on out of the last corner'),
    'recover':   ('mode=recover,speed=14',        lambda r: None if int(r['recov']) == 1 and int(r['end_lane']) == 1 and int(r['passed']) == 0 else 'a recovery in the lane must return to the lane without credit'),
}


def run(engine, name, spec, timeout, port):
    log = OUTPUT / f'pit-{name}.log'
    command = [engine, '--config=racing.boot_mode=race', f'--config=racing.pit_probe={spec}', '--config=physics.max_fixed_timesteps=8',
               '--config=engine.max_time_step=0.2', '--config=sound.device=null', f'--config=engine.webserver_port={port}',
               '--config=display.width=640', '--config=display.height=360', *engine_args.track_config(), engine_args.project_file()]
    with log.open('w') as stream:
        process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
        started = time.monotonic()
        while process.poll() is None:
            text = log.read_text()
            if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
            if time.monotonic() - started > timeout:
                process.terminate(); raise RuntimeError(f'{name}: pit probe exceeded {timeout}s')
            time.sleep(.3)
    line = next((l for l in log.read_text().splitlines() if 'PIT_PROBE_RESULT ' in l), None)
    if process.returncode != 0 or not line:
        raise RuntimeError(f'{name}: pit probe failed; inspect {log}')
    return dict(item.split('=', 1) for item in line.split('PIT_PROBE_RESULT ', 1)[1].split() if '=' in item)


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 300
    if '--timeout' in args: args.remove('--timeout')
    names = args or list(SCENARIOS)
    results, failures = {}, []
    for n, name in enumerate(names):
        spec, check = SCENARIOS[name]
        r = run(engine, name, spec, timeout, 8250 + n)
        error = check(r)
        r['pass'] = error is None
        results[name] = r
        print(f"PIT {'PASS' if error is None else 'FAIL'} {name:10s} credited={r['credited']} laps={r['laps']} recov={r['recov']} walls={r['walls']} maxwall={r['maxwall']} "
              f"lane_time={r['lane_time']} end_lane={r['end_lane']} end_road={r['end_road']} min_speed={r['min_speed']} time={r['time']} {error or ''}", flush=True)
        if error: failures.append(name)
    # The lane must be clearly slower than the racing line over the same gates (same pilot, same speed cap).
    if 'lane' in results and 'main' in results:
        lane, main = float(results['lane']['lane_time']), float(results['main']['lane_time'])
        loss = lane - main
        ok = lane > 0 and main > 0 and 3.0 <= loss <= 14.0
        results['lane_vs_main'] = dict(lane=lane, main=main, loss=round(loss, 2), passed=ok)
        print(f"PIT {'PASS' if ok else 'FAIL'} lane_vs_main lane {lane:.2f} s, racing line {main:.2f} s over gates 22 -> 2: the lane loses {loss:.2f} s (expected 3-14 s)", flush=True)
        if not ok: failures.append('lane_vs_main')
    path = OUTPUT / 'pit-probe.json'
    merged = json.loads(path.read_text()) if path.is_file() else {}
    merged.update(results)
    path.write_text(json.dumps(merged, indent=2) + '\n')
    if failures:
        print('PIT PROBE FAIL:', ', '.join(failures)); sys.exit(1)
    print('PIT PROBE PASS:', len(names), 'scenarios')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('PIT PROBE FAIL:', error); sys.exit(1)
