#!/usr/bin/env python3
"""Controller trials of Razorline Riot's KNIFE ALLEY and CATWALK CUT (shortcut entry, risk jump, landing): the real Linux joystick path, no scripted controls.

  python3 tools/validation/cut_gamepad_probe.py <dmengine> [scenario ...] [--timeout S]

A uinput virtual Xbox pad (tools/validation/virtual_gamepad.py, Defold's real joystick driver and the game's own input preferences: deadzone and curve) is the only
input, exactly as in pit_gamepad_probe.py (its pilot is reused). The engine runs game/main/cut_probe.lua in `pad=1` mode (it only places the kart and prints CUT_PAD
state lines); this script converts a pure-pursuit pilot into left-stick X, the two triggers and (where the authored racing line drifts) the right shoulder at about 25 Hz.
  alley        the racing line from the arena into Knife Alley (six flicks, 14-16 m wide) and out of it, no drift button
  alley_drift  the same with the drift button held on the authored drift nodes (latched drift, charge and release through the real controller)
  alley_noisy  the same with a slow steering weave that imitates an imprecise analog stick
  cut          the shortcut entry, the climb, the risk jump over the pit, the landing and the descent at 22 m/s
  cut_noisy    the same with the weave (the jump forgives a heading error of 0.04 rad; the weave must stay inside that)
A virtual pad is not a human hand and not a physical controller; the result is the controller-path check of the game, not a feel test.
"""
import json, math, os, re, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args
from virtual_gamepad import Gamepad
from pit_gamepad_probe import pilot

OUTPUT = engine_args.evidence_dir(ROOT)
STATE = re.compile(r'CUT_PAD x=(\S+) z=(\S+) yaw=(\S+) speed=(\S+) t=(\S+)')
RIGHT_SHOULDER = 311                      # evdev BTN_TR, mapped to `pad_drift` in game/main/controls.input_binding
START_NODE, END_NODE, ALLEY_SPEED = 26, 76, 24.0
SCENARIOS = {                              # name -> (section, drift button, steering weave amplitude)
    'alley': ('alley', False, 0.0),
    'alley_drift': ('alley', True, 0.0),
    'alley_noisy': ('alley', False, 0.10),
    'cut': ('cut', False, 0.0),
    'cut_noisy': ('cut', False, 0.05),
}


def alley_line(track):
    """(line, drift flags): the authored racing line from START_NODE to END_NODE with its node speeds."""
    pts = track['points']
    line = [(p['x'], p['z'], p['speed']) for p in pts[START_NODE - 1:END_NODE]]
    return line, [bool(p.get('drift')) for p in pts[START_NODE - 1:END_NODE]]


def cut_line(track, speed=22.0, back=36.0):
    """(line, drift flags): the approach 36 m before the mouth (where cut_probe.lua places the kart) and the route polyline."""
    route = track['shortcuts'][0]['points']
    a, b = route[0], route[1]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    start = (a['x'] - math.sin(yaw) * back, a['z'] - math.cos(yaw) * back, speed)
    line = [start] + [(p['x'], p['z'], speed) for p in route]
    return line, [False] * len(line)


def run(engine, name, timeout, port):
    section, drift, noise = SCENARIOS[name]
    track = json.loads((ROOT / 'game/worlds/metal/razorline_riot/track.json').read_text())
    line, drifts = alley_line(track) if section == 'alley' else cut_line(track)
    cap = ALLEY_SPEED if section == 'alley' else 22.0
    spec = f'start_node={START_NODE},end_node={END_NODE},speed=20,pad=1,timeout=60' if section == 'alley' else 'speed=22,pad=1'
    log = OUTPUT / f'cut-gamepad-{name}.log'
    pad = Gamepad()
    try:
        command = [engine, '--config=racing.boot_mode=race', f'--config=racing.cut_probe={spec}', '--config=racing.input_debug=1', '--config=physics.max_fixed_timesteps=8',
                   '--config=engine.max_time_step=0.2', '--config=sound.device=null', f'--config=engine.webserver_port={port}',
                   '--config=display.width=640', '--config=display.height=360', *engine_args.track_config(), engine_args.project_file()]
        sent, last_t, held = (None, None, None), -1.0, False
        with log.open('w') as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
            started = time.monotonic()
            while process.poll() is None:
                text = log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
                if time.monotonic() - started > timeout:
                    process.terminate(); raise RuntimeError(f'{name}: controller probe exceeded {timeout}s')
                states = STATE.findall(text[-4000:])
                if states and float(states[-1][4]) != last_t:
                    x, z, yaw, speed, last_t = (float(v) for v in states[-1])
                    steer, throttle, brake = pilot(line, x, z, yaw, speed, cap)
                    if noise: steer = max(-1.0, min(1.0, steer * .7 + noise * math.sin(last_t * 2 * math.pi / 1.7)))
                    values = (int(-steer * 32767), int(-32768 + throttle * 65535), int(-32768 + brake * 65535))
                    if values[0] != sent[0]: pad.event(3, 0, values[0])
                    if values[1] != sent[1]: pad.event(3, 5, values[1])
                    if values[2] != sent[2]: pad.event(3, 2, values[2])
                    sent = values
                    if drift:                                   # hold the shoulder while the nearest nodes (a little ahead) are authored drift nodes
                        near = min(range(len(line)), key=lambda i: (line[i][0] - x) ** 2 + (line[i][1] - z) ** 2)
                        want = any(drifts[near:near + 3]) and speed > 12
                        if want != held: pad.event(1, RIGHT_SHOULDER, 1 if want else 0); held = want
                time.sleep(.02)
        text = log.read_text()
        result = next((l for l in text.splitlines() if 'CUT_LINE_RESULT ' in l or 'CUT_PROBE_RESULT ' in l), None)
        if process.returncode != 0 or not result:
            raise RuntimeError(f'{name}: controller probe failed; inspect {log}')
        r = dict(item.split('=', 1) for item in result.split('RESULT ', 1)[1].split() if '=' in item)
    finally:
        pad.close()
    if section == 'alley':
        ok = r['reached'] == '1' and r['recov'] == '0' and int(r['walls']) <= 4 and r['credited'].split('-')[:1] != ['none']
        summary = f"credited={r['credited']} reached={r['reached']} recov={r['recov']} walls={r['walls']} time={r['time']}"
    else:
        ok = r['outcome'] == 'complete' and r['walls'] == '0' and r['deck_offroad'] == '0'
        summary = (f"outcome={r['outcome']} takeoff v={r['takeoff_v']} landing v={r['landing_v']} air={r['air']} impact={r['impact']} walls={r['walls']} "
                   f"deck_offroad={r['deck_offroad']} recovery={r['recovery']} time={r['time']}")
    r['pass'] = ok
    return r, ok, summary


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 240
    names = args or list(SCENARIOS)
    results, failures = {}, []
    for n, name in enumerate(names):
        r, ok, summary = run(engine, name, timeout, 8300 + n)
        results[name] = r
        print(f"PAD {'PASS' if ok else 'FAIL'} {name:12s} {summary}", flush=True)
        if not ok: failures.append(name)
    (OUTPUT / 'cut-gamepad.json').write_text(json.dumps(results, indent=2) + '\n')
    if failures:
        print('CUT GAMEPAD PROBE FAIL:', ', '.join(failures)); sys.exit(1)
    print('CUT GAMEPAD PROBE PASS:', len(names), 'scenarios')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError, AssertionError) as error:
        print('CUT GAMEPAD PROBE FAIL:', error); sys.exit(1)
