#!/usr/bin/env python3
"""Controller trial of a track's PIT LANE (`./tools/defold pit-gamepad-probe --track <id>`): the real Linux joystick path, no scripted controls.

  python3 tools/validation/pit_gamepad_probe.py <dmengine> [--timeout S]

A uinput virtual Xbox pad (tools/validation/virtual_gamepad.py, Defold's real joystick driver and the game's own input preferences: deadzone and curve) is the only input.
The engine runs game/main/pit_probe.lua in `pad=1` mode (it only places the kart and prints PIT_PAD state lines); this script is the pilot: pure pursuit along the racing line
to the pit entry, the whole lane and the racing line after the exit, converted into left-stick X and the two triggers at about 25 Hz. It checks what the keyboard-free scripted
probe checks (the gates the lane crosses credited once, one lap, no recovery) plus a bound on wall contacts. A virtual pad is not a human hand and not a physical controller.
"""
import json, math, os, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args
from virtual_gamepad import Gamepad

OUTPUT = engine_args.evidence_dir(ROOT)
STATE = re.compile(r'PIT_PAD x=(\S+) z=(\S+) yaw=(\S+) speed=(\S+) t=(\S+)')


def line_of_lane(track):
    pit, points, n = track['pitlane'], track['points'], len(track['points'])
    start, last = (pit['entry_node'] - 9) % n + 1, (pit['exit_node'] + 21) % n + 1
    line, i = [], start
    while True:
        p = points[i - 1]; line.append((p['x'], p['z'], p['speed']))
        if i == pit['entry_node']: break
        i = i % n + 1
    line += [(p['x'], p['z'], p['speed']) for p in pit['points'][1:]]
    i = pit['exit_node'] % n + 1
    while True:
        p = points[i - 1]; line.append((p['x'], p['z'], p['speed']))
        if i == last: break
        i = i % n + 1
    return line


def pilot(line, x, z, yaw, speed, cap):
    best, seg, u0 = 1e18, 0, 0.0
    for i in range(len(line) - 1):
        (ax, az, _), (bx, bz, _) = line[i], line[i + 1]
        dx, dz = bx - ax, bz - az
        u = max(0.0, min(1.0, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)))
        d = (x - ax - dx * u) ** 2 + (z - az - dz * u) ** 2
        if d < best: best, seg, u0 = d, i, u
    i, u, remaining = seg, u0, 5 + speed * .14
    while True:
        (ax, az, asp), (bx, bz, bsp) = line[i], line[i + 1]
        length = math.hypot(bx - ax, bz - az)
        if length * (1 - u) >= remaining or i >= len(line) - 2:
            t = min(1.0, u + remaining / length)
            tx, tz, target = ax + (bx - ax) * t, az + (bz - az) * t, asp + (bsp - asp) * t
            break
        remaining -= length * (1 - u); i += 1; u = 0.0
    error = (math.atan2(tx - x, tz - z) - yaw + math.pi) % (2 * math.pi) - math.pi
    steer = max(-1.0, min(1.0, error * 2))
    target = min(cap, target)
    return steer, (1.0 if speed < target else 0.0), (.35 if speed > target + 2 else 0.0)


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 400
    track_id = engine_args.track_id()
    track = json.loads((ROOT / ('game/worlds/metal/track.json' if track_id == 'iron_chorus' else f'game/worlds/metal/{track_id}/track.json')).read_text())
    line = line_of_lane(track)
    sys.path.insert(0, str(ROOT / 'tools/validation'))
    import pitlane as rules
    gates = [c[0] for c in rules.lane_crossings(track, track['pitlane'])]
    expected = '-'.join(str(g) for g in gates)
    before = str((gates[0] - 2) % len(track['checkpoints']) + 1)
    log = OUTPUT / 'pit-gamepad.log'
    pad = Gamepad()
    try:
        spec = f'mode=lane,speed=22,pad=1,start=8,timeout=90,first={gates[0]},last={gates[-1]}'
        command = [engine, '--config=racing.boot_mode=race', f'--config=racing.pit_probe={spec}', '--config=racing.input_debug=1', '--config=physics.max_fixed_timesteps=8',
                   '--config=engine.max_time_step=0.2', '--config=sound.device=null', '--config=engine.webserver_port=8290',
                   '--config=display.width=640', '--config=display.height=360', *engine_args.track_config(), engine_args.project_file()]
        sent, last_t = (None, None, None), -1.0
        with log.open('w') as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
            started = time.monotonic()
            while process.poll() is None:
                text = log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
                if time.monotonic() - started > timeout:
                    process.terminate(); raise RuntimeError(f'controller probe exceeded {timeout}s')
                states = STATE.findall(text[-4000:])
                if states and float(states[-1][4]) != last_t:
                    x, z, yaw, speed, last_t = (float(v) for v in states[-1])
                    steer, throttle, brake = pilot(line, x, z, yaw, speed, 22.0)
                    values = (int(-steer * 32767), int(-32768 + throttle * 65535), int(-32768 + brake * 65535))
                    if values[0] != sent[0]: pad.event(3, 0, values[0])
                    if values[1] != sent[1]: pad.event(3, 5, values[1])
                    if values[2] != sent[2]: pad.event(3, 2, values[2])
                    sent = values
                time.sleep(.02)
        text = log.read_text()
        line_ = next((l for l in text.splitlines() if 'PIT_PROBE_RESULT ' in l), None)
        if process.returncode != 0 or not line_:
            raise RuntimeError('controller probe failed; inspect ' + str(log))
        r = dict(item.split('=', 1) for item in line_.split('PIT_PROBE_RESULT ', 1)[1].split() if '=' in item)
    finally:
        pad.close()
    credited = r['credited'][len(before) + 1:] if r['credited'].startswith(before + '-') else r['credited']
    ok = credited.startswith(expected) and int(r['laps']) == 1 and int(r['recov']) == 0 and int(r['walls']) <= 6
    r['pass'] = ok
    (OUTPUT / 'pit-gamepad.json').write_text(json.dumps(r, indent=2) + '\n')
    print(f"PAD {'PASS' if ok else 'FAIL'} credited={r['credited']} laps={r['laps']} recov={r['recov']} walls={r['walls']} maxwall={r['maxwall']} lane_time={r['lane_time']} min_speed={r['min_speed']} time={r['time']}", flush=True)
    if not ok:
        print('PIT GAMEPAD PROBE FAIL'); sys.exit(1)
    print('PIT GAMEPAD PROBE PASS')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError, AssertionError) as error:
        print('PIT GAMEPAD PROBE FAIL:', error); sys.exit(1)
