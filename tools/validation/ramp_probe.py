#!/usr/bin/env python3
"""Controller trials of one ramp of a road jump site (Sprint 5 S5-21): the real Linux joystick path, the real Bullet ground, the ramp, the flight, the landing strip.

  RIFF_TRACK=<track id> python3 tools/validation/ramp_probe.py <dmengine> <ramp id> [scenario ...] [--timeout S]

A uinput virtual Xbox pad (tools/validation/virtual_gamepad.py) is the only input, as in cut_gamepad_probe.py (its pilot is reused). The engine runs the opt-in fixture
game/main/cut_probe.lua in racing-line mode (`start_node`, `end_node`, `pad=1`): it only places the kart at the given speed on the racing line before the ramp and reports what the jump did
(CUT_LINE_RESULT: jumps, ramp id, landing zone and quality, air time, touch-down impact, walls, recoveries, whether the node behind the landing was reached). This script converts a pure-pursuit pilot
into stick and triggers. The pilot's line is the racing line pulled onto the ramp's lane (its `offset` from the road centre), over 30 m, so the kart is straight on the ramp.

  s12 s15 s18 s20 s21 s22 s25  straight at the approach speed (m/s) the pilot holds (also s8 s10 s30 s34, Sprint 6 C03-T07: a crawl up a twin ramp, a boosted approach)
  a10 a20                22 m/s, the pilot reaches the ramp lane diagonally: heading error about 0.10 / 0.20 rad on the ramp (the air steering is only 0.38: it cannot be corrected in flight)
  road22 road25          the reference: the road centre at 22 / 25 m/s, no ramp (time difference = what the jump gains or costs)
  late                   22 m/s, the pilot comes from the road centre in a single diagonal over the last 20 m (the lane is reached on the ramp itself)
  fall12 fall14          (Sprint 6 I01-T07) straight at 12 / 14 m/s, too slow for a deck gap behind the ramp: after the recovery the pilot drives the road centre at 22 m/s

  RIFF_TRACK=<track id> python3 tools/validation/ramp_probe.py <dmengine> route <route id> [pad pad_noisy road pad25 pad18 pad14 pad10 lat15 lat30 road18 brake16 ...]
Controller trials of a shortcut (S5-21): the kart starts 36 m before the mouth at 22 m/s, the pilot follows the route polyline and then the road to the route's next gate; the result is the seconds
until that gate is credited (`gate_t`, the number of cut_probe.py's AI trials), the outcome of the route rules and the wall contacts. pad = clean stick, pad_noisy = a slow steering weave (0.07) that
imitates an imprecise analog stick.

S5-22 additions: route scenarios lat45 lat60 lat90 (the whole run-in is laterally shifted) and dog20 dog40 dog60 dog90 dog120 (the line is pushed sideways by that many decimetres 14 m before the mouth: an angled entry);
after a fall the pilot drives on along the road. RAMP_SHOTS: ONE picture per run (e.g. RAMP_SHOTS=2.5): the picture request stops the pilot for seconds and the kart leaves the road afterwards.

Results are appended to build/evidence/<track>/ramp-probe.json. A virtual pad is not a human hand: the result is the controller-path check of the jump, not a feel test.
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
STATE = re.compile(r'CUT_PAD x=(\S+) z=(\S+) yaw=(\S+) speed=(\S+) t=(\S+)(?: rec=(\d+))?')
TRACK_JSON = {'iron_chorus': 'game/worlds/metal/track.json', 'razorline_riot': 'game/worlds/metal/razorline_riot/track.json', 'cathedral_of_ash': 'game/worlds/metal/cathedral_of_ash/track.json',
              'machine_reign': 'game/worlds/metal/machine_reign/track.json', 'frostfire_run': 'game/worlds/metal/frostfire_run/track.json'}
# name -> (approach speed, lateral error on the ramp in metres over the last 20 m, "from the centre" flag)
SCENARIOS = {'s8': (8, 0, False), 's10': (10, 0, False), 's30': (30, 0, False), 's34': (34, 0, False), 's12': (12, 0, False), 's16': (16, 0, False), 's17': (17, 0, False), 's23': (23, 0, False), 's13': (13, 0, False), 's14': (14, 0, False), 's19': (19, 0, False), 's15': (15, 0, False), 's18': (18, 0, False), 's20': (20, 0, False), 's21': (21, 0, False), 's22': (22, 0, False), 's25': (25, 0, False),
             'a10': (22, 2.2, False), 'a20': (22, 4.4, False), 'late': (22, 0, True),
             'road22': (22, 0, 'road'), 'road25': (25, 0, 'road'),       # road*: the racing line on the road centre, no ramp (the time reference of the jump)
             'fall12': (12, 0, False), 'fall14': (14, 0, False)}         # Sprint 6 I01-T07: too slow for a deck gap (Iron Leap pit); after the recovery the pilot drives the road centre at 22 m/s
SIZE = tuple(int(v) for v in os.environ.get('RAMP_SIZE', '640x360').split('x'))                 # engine window (RAMP_SIZE=1280x720 under xvfb-run -s '-screen 0 1280x720x24')
SHOT_TIMES = [float(v) for v in os.environ.get('RAMP_SHOTS', '').split(',') if v]                  # fixture seconds at which a picture is taken
(OUTPUT / 's5-21-shots').mkdir(exist_ok=True)
HOLD_LANE = os.environ.get('RAMP_HOLD_LANE') == '1'   # hold the ramp lane from the start of the line (default: the road centre until 60 m before the ramp)
ROAD_LANE = float(os.environ.get('RAMP_ROAD_LANE', '0'))   # lane (m from the road centre) of the road reference runs
BEFORE, AFTER = float(os.environ.get('RAMP_BEFORE', '70')), 110.0   # RAMP_BEFORE=125: start further back (S5-23: the swinging bell reaches the approach lane 107 m before the Bell ramps)           # metres of racing line before the ramp node and after it (the landing strips end 64 m behind the node at most)


def track_data():
    return json.loads((ROOT / TRACK_JSON[engine_args.track_id()]).read_text())


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def build(track, ramp, speed, error, late):
    """(line, start_node, end_node): the racing line from BEFORE m ahead of the ramp node to AFTER m behind it, pulled onto the ramp lane."""
    pts = track['points']
    n = len(pts)
    node = ramp['node']
    side = 1.0 if ramp['offset'] > 0 else -1.0
    lane_final = ramp['offset']
    # arc length along the racing line, 0 at the ramp node
    def walk(direction, limit):
        out, s, i = [], 0.0, node - 1
        while s < limit:
            j = (i + direction) % n
            a, b = pts[i], pts[j]
            s += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
            out.append((j, direction * s))
            i = j
        return out
    before = list(reversed(walk(-1, BEFORE)))
    after = walk(1, AFTER)
    chain = before + [(node - 1, 0.0)] + after
    line = []
    for idx, s in chain:
        p = pts[idx]
        q = pts[(idx + 1) % n]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])                    # as game/core/track/query.lua: the direction to the next node
        if HOLD_LANE:
            lane = lane_final * smooth((s + BEFORE) / 12.0)                      # S5-23 O-93: the ramp lane held from the start (a driver who aims for the ramp early)
        elif late == 'road':
            lane = ROAD_LANE
        elif late:
            lane = lane_final * smooth((s + 20.0) / 20.0)                     # from the road centre, one diagonal over the last 20 m
        else:
            hold = lane_final - side * error                                  # parallel at a lane `error` m short of the ramp lane, then the diagonal over the last 20 m
            lane = hold * smooth((s + 60.0) / 30.0) + side * error * smooth((s + 20.0) / 20.0) if error else lane_final * smooth((s + 60.0) / 30.0)
        if s > 66.0: lane *= max(0.0, 1.0 - (s - 66.0) / 25.0)               # held through the flight and the landing strip (ends 58 m behind the node), then back to the road centre
        line.append((p['x'] + math.cos(yaw) * lane, p['z'] - math.sin(yaw) * lane, speed))
    start_node = chain[0][0] + 1
    end_node = chain[-1][0] + 1
    return line, start_node, end_node


def drive(engine, spec, line, cap, noise, timeout, port, log, tag, after_recovery=None):
    """One engine run with a virtual gamepad as the only input; returns the key=value pairs of the CUT_LINE_RESULT / CUT_PROBE_RESULT line."""
    pad = Gamepad()
    try:
        command = [engine, '--config=racing.boot_mode=race', f'--config=racing.cut_probe={spec}', '--config=racing.input_debug=1', '--config=physics.max_fixed_timesteps=8',
                   '--config=engine.max_time_step=0.2', '--config=sound.device=null', f'--config=engine.webserver_port={port}',
                   f'--config=display.width={SIZE[0]}', f'--config=display.height={SIZE[1]}', *engine_args.track_config(), engine_args.project_file()]
        sent, last_t = (None, None, None), -1.0
        shots_left = sorted(SHOT_TIMES)
        with log.open('w') as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
            started = time.monotonic()
            while process.poll() is None:
                text = log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
                if time.monotonic() - started > timeout:
                    process.terminate(); raise RuntimeError(f'{tag}: ramp probe exceeded {timeout}s')
                states = STATE.findall(text[-4000:])
                if states and float(states[-1][4]) != last_t:
                    x, z, yaw, v, last_t = (float(q) for q in states[-1][:5])
                    if after_recovery and int(states[-1][5] or 0) > 0: line, cap = after_recovery      # a driver who fell and was set back drives on along the road
                    if shots_left and last_t >= shots_left[0]:                 # a picture of the real game frame (Xvfb root window), named by the fixture time of the request
                        subprocess.run(['import', '-window', 'root', str(OUTPUT / 's5-21-shots' / f'{log.stem}-{SIZE[0]}x{SIZE[1]}-t{shots_left.pop(0):04.1f}.png')], check=True, timeout=30)
                    steer, throttle, brake = pilot(line, x, z, yaw, v, cap)
                    if noise: steer = max(-1.0, min(1.0, steer * .7 + noise * math.sin(last_t * 2 * math.pi / 1.7)))
                    values = (int(-steer * 32767), int(-32768 + throttle * 65535), int(-32768 + brake * 65535))
                    if values[0] != sent[0]: pad.event(3, 0, values[0])
                    if values[1] != sent[1]: pad.event(3, 5, values[1])
                    if values[2] != sent[2]: pad.event(3, 2, values[2])
                    sent = values
                time.sleep(.02)
        text = log.read_text()
        result = next((l for l in text.splitlines() if 'CUT_LINE_RESULT ' in l or 'CUT_PROBE_RESULT ' in l), None)
        if process.returncode != 0 or not result:
            raise RuntimeError(f'{tag}: ramp probe failed; inspect {log}')
        return dict(item.split('=', 1) for item in result.split('RESULT ', 1)[1].split() if '=' in item)
    finally:
        pad.close()


def run(engine, ramp_id, name, timeout, port):
    speed, error, late = SCENARIOS[name]
    track = track_data()
    ramp = next(r for r in track['ramps'] if r['id'] == ramp_id)
    line, start_node, end_node = build(track, ramp, speed, error, late)
    spec = f'start_node={start_node},end_node={end_node},speed={speed},pad=1,timeout={timeout - 20}'
    after = (build(track, ramp, 22.0, 0, 'road')[0], 22.0) if name.startswith('fall') else None
    r = drive(engine, spec, line, speed, 0.0, timeout, port, OUTPUT / f'ramp-{ramp_id}-{name}.log', f'{ramp_id}/{name}', after)
    r['scenario'], r['speed'], r['error_m'], r['late'] = name, speed, error, late
    r['frame'] = frame(track, ramp, r)
    return r


# name -> (steering weave, speed m/s, lateral shift of the approach in m, road reference?). road*: the same start and the same pad pilot on the main road (no route).
ROUTE_SCENARIOS = {'pad': (0.0, 22, 0.0, False), 'pad_noisy': (0.07, 22, 0.0, False), 'road': (0.0, 22, 0.0, True),
                   'pad25': (0.0, 25, 0.0, False), 'road25': (0.0, 25, 0.0, True),
                   'pad18': (0.0, 18, 0.0, False), 'road18': (0.0, 18, 0.0, True), 'pad14': (0.0, 14, 0.0, False), 'road14': (0.0, 14, 0.0, True),
                   # brake*: a driver who arrives at 22 (brake25*: 25) m/s and brakes to that pace for the slow points of the route (its `speed` in the track data at most 18), Sprint 6 T04-T05
                   'brake14': (0.0, 22, 0.0, False, 0.0, 22, 14), 'brake16': (0.0, 22, 0.0, False, 0.0, 22, 16), 'brake18': (0.0, 22, 0.0, False, 0.0, 22, 18),
                   'brake14_noisy': (0.07, 22, 0.0, False, 0.0, 22, 14), 'brake16_noisy': (0.07, 22, 0.0, False, 0.0, 22, 16), 'brake25_16': (0.0, 25, 0.0, False, 0.0, 25, 16),
                   'pad10': (0.0, 10, 0.0, False), 'road10': (0.0, 10, 0.0, True),
                   'lat15': (0.0, 22, 1.5, False), 'lat30': (0.0, 22, 3.0, False), 'lat45': (0.0, 22, 4.5, False), 'lat60': (0.0, 22, 6.0, False), 'lat90': (0.0, 22, 9.0, False),
                   'dog20': (0.0, 22, 0.0, False, 2.0), 'dog40': (0.0, 22, 0.0, False, 4.0), 'dog60': (0.0, 22, 0.0, False, 6.0), 'dog90': (0.0, 22, 0.0, False, 9.0), 'dog120': (0.0, 22, 0.0, False, 12.0),
                   'pad15': (0.0, 15, 0.0, False), 'pad16': (0.0, 16, 0.0, False), 'pad17': (0.0, 17, 0.0, False),
                   'pad19': (0.0, 19, 0.0, False), 'pad20': (0.0, 20, 0.0, False), 'pad21': (0.0, 21, 0.0, False), 'pad23': (0.0, 23, 0.0, False), 'pad24': (0.0, 24, 0.0, False),   # S5-25: the window of the Frostfire Leap (minimum speed 22.2 m/s by design)
                   'fall10': (0.0, 10, 0.0, False, 0.0, 22), 'fall14': (0.0, 14, 0.0, False, 0.0, 22)}   # fall*: start at that speed, after the recovery the pilot drives the road at 22 m/s (the basis of cut_probe.py's timed falls, S5-20)   # dog*: the line is pushed sideways 14 m before the mouth, so the kart meets the mouth at an angle      # lat*: the approach starts shifted sideways and must find the mouth


def route_line(track, route, speed=22.0, back=36.0, road=False, lateral=0.0, dog=0.0):
    """The approach `back` m before the mouth (where cut_probe.lua places the kart), the route polyline, then the main road to the route's next gate and 6 m beyond it."""
    pts = track['points']
    a, b = route['points'][0], route['points'][1]
    yaw = math.atan2(b['x'] - a['x'], b['z'] - a['z'])
    line = [(a['x'] - math.sin(yaw) * back + math.cos(yaw) * lateral, a['z'] - math.cos(yaw) * back - math.sin(yaw) * lateral, speed)]
    if dog:
        line.append((a['x'] - math.sin(yaw) * 14 + math.cos(yaw) * dog, a['z'] - math.cos(yaw) * 14 - math.sin(yaw) * dog, speed))
    if road:                                    # the main road from the route's node on
        i = route['node'] - 1
        line += [(pts[j % len(pts)]['x'], pts[j % len(pts)]['z'], speed) for j in range(i, route['exit_node'])]
    else:
        line += [(p['x'], p['z'], speed) for p in route['points']]
    gate_node = track['checkpoints'][route['entry_gate'] - 1]['node']
    i = route['exit_node'] % len(pts)
    while True:
        i = (i + 1) % len(pts)
        line.append((pts[i]['x'], pts[i]['z'], speed))
        if (i + 1 - gate_node) % len(pts) < len(pts) // 2 and (i + 1) >= gate_node + 1: break
    return line


def run_route(engine, route_id, name, timeout, port, back=36.0):
    track = track_data()
    route = next(r for r in track['shortcuts'] if r['id'] == route_id)
    noise, speed, lateral, road, *rest = ROUTE_SCENARIOS[name]
    dog = rest[0] if rest else 0.0
    recover = float(rest[1]) if len(rest) > 1 else float(speed)
    line = route_line(track, route, float(speed), back, road, lateral, dog)
    if len(rest) > 2:                           # the pilot brakes only above its target + 2 m/s, so the points of the 30 m before the first slow one ask for 2 m/s less than the pace
        slow = [(p['x'], p['z']) for p in route['points'] if p['speed'] <= 18]
        first = next(i for i, q in enumerate(line) if q[:2] == slow[0])
        line = [(x, z, float(rest[2])) if (x, z) in slow else (x, z, rest[2] - 2.0) if i < first and 0 < math.hypot(x - slow[0][0], z - slow[0][1]) < 30 else (x, z, v) for i, (x, z, v) in enumerate(line)]
    spec = f'route={route_id},speed={speed},pad=1,after=1,back={back:g}' + (',mode=safe' if road else '')
    road_line = route_line(track, route, recover, back, True, lateral, 0.0)
    r = drive(engine, spec, line, float(speed), noise, timeout, port, OUTPUT / f'route-{route_id}-{name}.log', f'{route_id}/{name}', None if road else (road_line, recover))
    r['scenario'], r['speed'] = name, speed
    return r


def run_wind(engine, route_id, lane, speed, clock, timeout, port):
    """T04-T06: the pad pilot takes a route with a wind field `lane` m to the left of its middle (negative: to the right) through the field, starting at `clock` s of the race clock (the phase of the wind)."""
    track = track_data()
    route = next(r for r in track['shortcuts'] if r['id'] == route_id)
    w = next(h for h in track['timed_hazards'] if h.get('route') == route_id)
    fx, fz = math.sin(w['yaw']), math.cos(w['yaw'])
    line = route_line(track, route, float(speed))
    ahead = [(x - w['x']) * fx + (z - w['z']) * fz for x, z, _ in line]
    k = next(i for i, s in enumerate(ahead) if s > -w['length'] / 2)           # the first point of the line inside the field or behind it
    line[k:k] = [(w['x'] + fx * s + fz * lane, w['z'] + fz * s - fx * lane, float(speed)) for s in (-w['length'] / 2, w['length'] / 2)]
    log = OUTPUT / f'wind-{route_id}-{lane:g}-{speed:g}-{clock:g}.log'
    r = drive(engine, f'route={route_id},speed={speed:g},pad=1,after=1,back=36,clock={clock:g}', line, float(speed), 0.0, timeout, port, log, f'{route_id}/wind{lane:g}/{clock:g}',
              (route_line(track, route, float(speed), road=True), float(speed)))                     # who falls off drives on along the road
    text = log.read_text()
    met = re.search(r'CUT_PROBE_FIELD \S+ t=(\S+) s=(\S+)', text)
    r['met'] = met and tuple(float(v) for v in met.groups())
    side = [((float(m.group(1)) - w['x']) * fx + (float(m.group(2)) - w['z']) * fz, (float(m.group(1)) - w['x']) * fz - (float(m.group(2)) - w['z']) * fx) for m in re.finditer(r'CUT_PAD x=(\S+) z=(\S+)', text)]
    field = [v for s, v in side if abs(s) < w['length'] / 2 + 4]
    r['widest'] = (max(field), min(field)) if field else None                  # metres to the left / to the right of the middle on the deck
    return r


def frame(track, ramp, r):
    """Takeoff and first touch-down in the ramp's frame: forward metres from the site node along the road, side metres from the road centre (positive = the `offset` side)."""
    pts = track['points']
    p, q = pts[ramp['node'] - 1], pts[ramp['node'] % len(pts)]
    yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
    out = {}
    for key, (kx, kz) in (('take', ('take', None)), ('land', ('land', None))):
        a = r.get(key, '-,-').split(',')
        if a[0] == '-': continue
        dx, dz = float(a[0]) - p['x'], float(a[1]) - p['z']
        out[key] = (round(dx * math.sin(yaw) + dz * math.cos(yaw), 1), round(dx * math.cos(yaw) - dz * math.sin(yaw), 1))
    return out


def run_hazard(engine, hazard_id, lane, dist, timeout, port, speed=22.0):
    """S5-23 O-93: the pad pilot holds `lane` (m from the road centre) through a timed hazard, starting `dist` m before its node (the start distance moves the arrival in the hazard's period: 8 m = 0.36 s at 22 m/s)."""
    track = track_data()
    h = next(x for x in track['timed_hazards'] if x['id'] == hazard_id)
    pts, n, node = track['points'], len(track['points']), h['node']
    line, s, i = [], 0.0, node
    while s < dist:                                                        # nodes behind the hazard, then (below) 40 m of road beyond it
        a, b = pts[(i - 1) % n], pts[i % n]
        s += math.hypot(b['x'] - a['x'], b['z'] - a['z'])
        i -= 1
    start_node, end_node = i % n, (node + 5) % n
    chain = [(j % n, 0) for j in range(i, node + 6)]
    for idx, _ in chain:
        p = pts[idx]
        q = pts[(idx + 1) % n]
        yaw = math.atan2(q['x'] - p['x'], q['z'] - p['z'])
        d_from_start = sum(math.hypot(pts[(k + 1) % n]['x'] - pts[k % n]['x'], pts[(k + 1) % n]['z'] - pts[k % n]['z']) for k in range(i, idx if idx >= i else idx + n))
        lane_here = lane * smooth(d_from_start / 30.0)                     # from the road centre to the lane over the first 30 m
        line.append((p['x'] + math.cos(yaw) * lane_here, p['z'] - math.sin(yaw) * lane_here, speed))
    spec = f'start_node={start_node},end_node={end_node},speed={speed:g},pad=1,timeout={timeout - 20}'
    r = drive(engine, spec, line, speed, 0.0, timeout, port, OUTPUT / f'hazard-{hazard_id}-{lane:g}-{dist:g}.log', f'{hazard_id}/{lane}/{dist}')
    text = (OUTPUT / f'hazard-{hazard_id}-{lane:g}-{dist:g}.log').read_text()
    samples = [(float(m.group(2)), float(m.group(1))) for m in re.finditer(r'CUT_PAD .*? speed=(\S+) t=(\S+)', text)]
    hits = [float(h.rsplit('@', 1)[1]) for h in r.get('hazards', 'none').split(',') if '@' in h]
    if hits:                                                                 # speed just before the first hit and the lowest speed in the 1.5 s after it
        before = [v for t, v in samples if t <= hits[0]]
        after = [v for t, v in samples if hits[0] < t <= hits[0] + 1.5]
        r['before'], r['after_min'] = (before[-1] if before else None), (min(after) if after else None)
    else:
        r['before'] = r['after_min'] = None
    return r


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 180
    if '--timeout' in args: args.remove('--timeout')
    path = OUTPUT / 'ramp-probe.json'
    merged = json.loads(path.read_text()) if path.is_file() else {}
    if args and args[0] == 'route':
        route_id = args[1]
        for n, name in enumerate(args[2:] or list(ROUTE_SCENARIOS)):
            r = run_route(engine, route_id, name, timeout, 19100 + n + (os.getpid() % 50) * 3, 20.0 if route_id == 'cloister_cut' else 36.0)
            merged[f'{route_id}/{name}'] = r
            print(f"ROUTE {engine_args.track_id()} {route_id} {name:9s} v={r['speed']:>2} | outcome={r['outcome']} gate_t={r['gate_t']} walls={r['walls']} recovery={r['recovery']} deck_offroad={r['deck_offroad']} jumps={r['jumps']} takeoff_v={r['takeoff_v']} landing_v={r['landing_v']} air={r['air']} impact={r['impact']} hazards={r.get('hazards', '-')}", flush=True)
        path.write_text(json.dumps(merged, indent=2) + '\n')
        return
    if args and args[0] == 'hazard':                              # hazard <hazard id> <lane> <start distance m> [<start distance m> ...]
        hazard_id, lane = args[1], float(args[2])
        for n, dist in enumerate(float(v) for v in args[3:]):
            r = run_hazard(engine, hazard_id, lane, dist, timeout, 19300 + n + (os.getpid() % 50) * 3)
            print(f"HAZARD {engine_args.track_id()} {hazard_id} lane={lane:+.1f} start={dist:g}m | hits={r.get('hazards', '?')} walls={r['walls']} speed_before={r['before']} lowest_1.5s_after={r['after_min']} recov={r['recov']} reached={r['reached']}", flush=True)
        return
    if args and args[0] == 'wind':                                # wind <route id> <lane m> <speed m/s> <race clock s> [<race clock s> ...]
        route_id, lane, speed = args[1], float(args[2]), float(args[3])
        for n, clock in enumerate(float(v) for v in args[4:]):
            r = run_wind(engine, route_id, lane, speed, clock, timeout, 19500 + n + (os.getpid() % 50) * 3)
            print(f"WIND {engine_args.track_id()} {route_id} lane={lane:+.1f} v={speed:g} clock={clock:g} | outcome={r['outcome']} met={'t%.1f s%.0f' % r['met'] if r['met'] else 'calm'} "
                  f"left={r['widest'][0]:+.1f} right={r['widest'][1]:+.1f} gate_t={r['gate_t']} walls={r['walls']} recovery={r['recovery']} landing_v={r.get('landing_v', '-')} hits={r.get('hazards', '-')}", flush=True)
        return
    ramp_id = args.pop(0)
    names = args or list(SCENARIOS)
    for n, name in enumerate(names):
        r = run(engine, ramp_id, name, timeout, 19000 + n + (os.getpid() % 50) * 3)
        merged[f'{ramp_id}/{name}'] = r
        print(f"RAMP {engine_args.track_id()} {ramp_id} {name:5s} v={r['speed']:>2} err={r['error_m']} late={r['late'] if r['late'] == 'road' else int(r['late'])} | jumps={r['jumps']} ramp={r['ramp']} landing={r['landing']} air={r['air']} impact={r['impact']} frame={r['frame']} "
              f"| reached={r['reached']} recov={r['recov']} walls={r['walls']} credited={r['credited']} time={r['time']} hazards={r.get('hazards', '-')}", flush=True)
    path.write_text(json.dumps(merged, indent=2) + '\n')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError, StopIteration) as error:
        print('RAMP PROBE FAIL:', error); sys.exit(1)
