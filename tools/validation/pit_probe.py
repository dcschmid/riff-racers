#!/usr/bin/env python3
"""Actual-engine trials of a track's PIT LANE (real Bullet ground and walls, gates, laps, recovery); `./tools/defold pit-probe --track <id>`.

  python3 tools/validation/pit_probe.py <dmengine> [scenario ...] [--timeout S]

Each scenario is one run of the opt-in game/main/pit_probe.lua fixture (racing.pit_probe=<spec>): a scripted pilot drives the lane, the racing line, a
reversed lane or straight into a wall, and the run reports the gates it was credited, the laps, wall contacts, recovery and where it ended. The
expectation per scenario is part of this file (the anti-exploit contract: no skipped gate, no double finish, no way through the walls, the lane is
slower than the racing line). Results are appended to build/evidence/<track>/pit-probe.json (build/evidence for Iron Chorus). These are scripted bots, not human playtests.
The gates the lane crosses and the lane positions of the wall scenarios are worked out from the track data (`lane_setup`), so one table serves every track.
"""
import json, math, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
sys.path.insert(0, str(ROOT / 'tools/asset_import'))
import engine_args
from track_geometry import main_distance

OUTPUT = engine_args.evidence_dir(ROOT)
TRACK = json.loads((ROOT / ('game/worlds/metal/track.json' if engine_args.track_id() == 'iron_chorus' else f"game/worlds/metal/{engine_args.track_id()}/track.json")).read_text())
import pitlane as rules


def leaves_the_road(track, node, metres=90.0):
    """True when a kart that runs straight on from `node` at its heading crosses the racing barrier line within `metres`."""
    pts = track['points']
    p, q = pts[node - 1], pts[node]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    return any(main_distance(track, p['x'] + math.sin(yaw) * m, p['z'] + math.cos(yaw) * m) > track['shoulder'] + .2 for m in range(10, int(metres), 5))


def lane_setup(track):
    """Gates the lane crosses (in lane order) and the lane positions the wall scenarios start from, all derived from the data."""
    pit = track['pitlane']
    crossings = rules.lane_crossings(track, pit)
    gates = [c[0] for c in crossings]

    def gate_at(s):                       # the last gate the lane has passed at arclength s (the gate before the first one when none)
        passed = [c[0] for c in crossings if c[1] <= s]
        return passed[-1] if passed else (gates[0] - 2) % len(track['checkpoints']) + 1
    bays = pit['bays']
    tid = engine_args.track_id()
    legacy = tid == 'razorline_riot'          # Razorline's lane positions were authored by hand; every later track derives them from its bays and its last corner
    pocket_s = 130.0 if legacy else bays[0]['s'] - 12.0
    recover_s = 150.0 if legacy else bays[0]['s'] - 25.0
    bay = 3
    if legacy:
        corner, corner_gate = 354, gate_at(0.0)
    elif tid == 'iron_chorus':
        corner, corner_gate = pit['entry_node'] + 7, (gates[0] - 2) % len(track['checkpoints']) + 1
    else:                                      # the last corner before the grid: a few nodes into the closing arc after the finale chicane
        marks = track['marks']                 # Thunderforge marks the end of its closing arc (the grid straight follows) as `last_corner`: start a few nodes inside it
        corner = marks['finale_chicane'] + 8 if 'finale_chicane' in marks else marks['last_corner'] - 4
        while 'finale_chicane' not in marks and corner > marks['last_corner'] - 24 and not leaves_the_road(track, corner):
            corner -= 1                        # a wide closing arc (the Frostfire pit straight is 30 m wide) is nearly straight at its end: start where a kart that runs straight on reaches the barrier within the trial's five seconds
        corner_gate = max((k for k, g in enumerate(track['checkpoints'], 1) if g['node'] <= corner), default=1)
    return dict(gates='-'.join(str(g) for g in gates), first=gates[0], last=gates[-1], pocket_s=pocket_s, pocket_gate=gate_at(pocket_s), garage_bay=bay,
                garage_gate=gate_at(bays[bay - 1]['s']), corner_node=corner, corner_gate=corner_gate,
                recover_s=recover_s, recover_gate=gate_at(recover_s))


SETUP = lane_setup(TRACK)
CHECKPOINTS = SETUP['gates']           # the gates between the pit entry and the pit exit, in lap order
FIXTURE = ','.join(f'{k}={SETUP[k]}' for k in ('first', 'last', 'pocket_s', 'pocket_gate', 'garage_bay', 'garage_gate', 'corner_node', 'corner_gate', 'recover_s', 'recover_gate'))


def through(r):
    tokens = r['credited'].split('-')
    credited = '-'.join(tokens[tokens.index(str(SETUP['first'])):]) if str(SETUP['first']) in tokens else r['credited']      # a run that starts before the first lane gate is credited the gates before it first
    return credited.startswith(CHECKPOINTS) and int(r['laps']) == 1 and int(r['recov']) == 0


# name -> (spec, check(result) -> error text or None)
SCENARIOS = {
    'lane':      (f'mode=lane,speed=22,{FIXTURE}',           lambda r: None if through(r) and int(r['end_lane']) == 0 else 'the lane lap must credit ' + CHECKPOINTS + ' exactly once, without recovery'),
    'lane_slow': (f'mode=lane,speed=14,{FIXTURE}',           lambda r: None if through(r) else 'a slow pass through the lane must credit the same gates'),
    'noisy':     (f'mode=lane,speed=22,noise=.35,{FIXTURE}',  lambda r: None if through(r) and int(r['walls']) <= 8 else 'an imprecise analog driver (steering weave) must still get through the lane'),
    'main':      (f'mode=main,speed=22,{FIXTURE}',           lambda r: None if through(r) else 'the racing line must credit ' + CHECKPOINTS),
    'late':      (f'mode=late,speed=26,start=14,{FIXTURE}',  lambda r: None if through(r) and int(r['walls']) == 0 else 'a late-braking driver on the racing line must not snag the pit entry nose'),
    'reverse':   (f'mode=reverse,speed=12,{FIXTURE}',        lambda r: None if r['credited'] == 'none' and int(r['laps']) == 0 and int(r['passed']) == 0 else 'driving the lane backwards must grant nothing'),
    'pocket':    (f'mode=pocket,speed=20,{FIXTURE}',         lambda r: None if int(r['walls']) >= 1 and int(r['end_lane']) == 1 and int(r['end_road']) == 0 and r['credited'] == 'none' else 'the road-side pit wall must stop a kart that tries to cross into the pocket'),
    'garage':    (f'mode=garage,speed=20,{FIXTURE}',         lambda r: None if int(r['walls']) >= 1 and int(r['end_lane']) == 1 and r['credited'] == 'none' else 'the counter wall of the bay row must stop a kart on the apron'),
    'corner':    (f'mode=corner,speed=22,{FIXTURE}',         lambda r: None if int(r['walls']) >= 1 and int(r['end_held']) == 1 else 'the racing barrier must hold a kart that runs straight on out of the last corner'),
    'convoy':     (f'mode=convoy,karts=4,speed=16,{FIXTURE}', lambda r: None if r.get('arrived') == r.get('karts') and int(r['recov_all']) == 0 and float(r['in_lane']) >= 8.0 and int(r['contacts']) <= 6 and through(r) else 'four AI karts must drive the whole lane one behind the other (AI pit line), every one inside the lane for >= 8 s, none recovered, at most 6 kart contacts, kart 1 credits the lane gates once'),
    'recover':   (f'mode=recover,speed=14,{FIXTURE}',        lambda r: None if int(r['recov']) == 1 and int(r['end_lane']) == 1 and int(r['passed']) == 0 else 'a recovery in the lane must return to the lane without credit'),
}


def run(engine, name, spec, timeout, port):
    log = OUTPUT / f'pit-{name}.log'
    command = [engine, '--config=racing.boot_mode=race', f'--config=racing.pit_probe={spec}', '--config=physics.max_fixed_timesteps=8',
               '--config=engine.max_time_step=0.2', *(['--config=racing.autoplay=1'] if 'mode=convoy' in spec else []), '--config=sound.device=null', f'--config=engine.webserver_port={port}',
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
              f"lane_time={r['lane_time']} end_lane={r['end_lane']} end_road={r['end_road']} end_held={r['end_held']} min_speed={r['min_speed']} time={r['time']}"
              f"{' arrived=' + r['arrived'] + '/' + r['karts'] + ' contacts=' + r['contacts'] + ' recov_all=' + r['recov_all'] + ' in_lane=' + r['in_lane'] if 'arrived' in r else ''} {error or ''}", flush=True)
        if error: failures.append(name)
    # The lane must be clearly slower than the racing line over the same gates (same pilot, same speed cap).
    if 'lane' in results and 'main' in results:
        lane, main = float(results['lane']['lane_time']), float(results['main']['lane_time'])
        loss = lane - main
        ok = lane > 0 and main > 0 and 3.0 <= loss <= 14.0
        results['lane_vs_main'] = dict(lane=lane, main=main, loss=round(loss, 2), passed=ok)
        print(f"PIT {'PASS' if ok else 'FAIL'} lane_vs_main lane {lane:.2f} s, racing line {main:.2f} s over gates {SETUP['first']} -> {SETUP['last']}: the lane loses {loss:.2f} s (expected 3-14 s)", flush=True)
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
