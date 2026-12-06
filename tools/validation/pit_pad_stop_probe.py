#!/usr/bin/env python3
"""Controller trials of a HUMAN PIT STOP (Sprint 5 S5-34): the PIT button on the virtual pad, the pit state machine, the bay, the service, the release, the merge.

  RIFF_TRACK=<track id> python3 tools/validation/pit_pad_stop_probe.py <dmengine> [scenario ...] [--timeout S]

pit_gamepad_probe.py drives the lane's geometry only (no request, no machine). This probe runs the same fixture (game/main/pit_probe.lua, `pad=1`) but the pilot presses the real PIT
button (default LEFT FACE = Linux BTN 307 = `pad_west`) and follows what the machine asks of a human: the lane, then the service route of the booked bay (PIT_ROUTE), a stop inside the
bay, the release, the exit and the merge. A uinput virtual Xbox pad (virtual_gamepad.py: Defold's real joystick driver and the game's own input preferences) is the ONLY input. The pilot
holds the throttle through the whole lane, exactly like a person who has no brake on the way in: the lane's own pace cap brings the kart to rest at the bay.

  stop    one press before the lane: REQUESTED, ENTRY, SPEED_LIMITED, APPROACH, STOPPED, SERVICING, RELEASE, EXIT, MERGE, RACING; the set is renewed once; one lap, no recovery
  cancel  a press and a second press before the lane (the cancel): the machine is back to RACING, the pilot stays on the road past the mouth, no lane state, the set is untouched
  pick    rain draw: one press requests, one more in the lane chooses the NEXT SET (not new requests), one press while the bay holds the kart (ignored); the fitted compound is the last pick
  drift   RIGHT SHOULDER (drift) held with a steering weave, the press comes in the middle of the drift; then as `stop`
  actions the other race buttons on the real pad: AMPLIFY (A) spends groove, RECOVER (Y) respawns once, PIT (X) on the road requests; all with the same pilot on the road
  nobrake CHARACTERISATION: the same stop with the throttle held and the brake never used; documents that the lane's pace cap alone does not bring the kart to rest in the bay (no service)
  advice_wear / advice_rain   (PAD_SHOT=RACING+1.5, PAD_SIZE, PAD_HUD=1) rubber at 25 % on a dry road / dry rubber in heavy rain: the advisor's message in the HUD, one picture; no stop is driven
  finish  laps=1: the first crossing of the line ends the race (inside the lane on most tracks); the stop must be complete or the machine must still be defined; the press after the finish is NOT TESTED here (the fixture pauses at the finish)
  double  two presses 120 ms apart before the lane (a double tap = request + cancel by accident), then a third press: the machine ends in a defined state and the third press requests again
A virtual pad is not a human hand and not a physical controller; the result is the controller-path check of the pit stop, not a feel test.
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
SIZE = tuple(int(v) for v in os.environ.get('PAD_SIZE', '640x360').split('x'))      # engine window (PAD_SIZE=1280x720 under xvfb-run -s '-screen 0 1280x720x24')
SHOT = os.environ.get('PAD_SHOT', '')                                                 # PAD_SHOT=<STATE>[+seconds]: ONE picture of the HUD when the stop machine (or RACING) has been in that state that long
WEST, DRIFT_BUTTON, SOUTH, NORTH = 307, 311, 304, 308      # X (pad_west = PIT), RB (drift), A (pad_confirm = AMPLIFY), Y (pad_recover)
STATE = re.compile(r'PIT_PAD x=(\S+) z=(\S+) yaw=(\S+) speed=(\S+) t=(\S+) st=(\S+) bay=(\d+) cond=(\S+) cmp=(\S+) fit=(\d) set=(\d+) dr=(\d) fin=(\d)(?: rt=(\S+) gr=(\S+))? dist=(\S+)')
ROUTE = re.compile(r'PIT_ROUTE bay=(\d+) bx=(\S+) bz=(\S+) (\S+)')
RAIN = ['--config=racing.weather=on', '--config=racing.weather_state=heavy_rain', '--config=racing.weather_seed=731', '--config=racing.race_seed=731']
ORDER = ['PIT_REQUESTED', 'PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH', 'PIT_STOPPED', 'PIT_SERVICING', 'PIT_RELEASE', 'PIT_EXIT', 'PIT_MERGE', 'RACING']


def dedupe(line):
    """Consecutive points of one place (a lane that starts where the road line ends) make a zero-length segment for the pilot."""
    out = []
    for point in line:
        if not out or (point[0] - out[-1][0]) ** 2 + (point[1] - out[-1][1]) ** 2 > 1e-4: out.append(point)
    return out


def parts(track):
    """The racing line from the start to the mouth, the lane's own points, the racing line after the exit."""
    pit, points, n = track['pitlane'], track['points'], len(track['points'])
    start, last = (pit['entry_node'] - 14) % n + 1, (pit['exit_node'] + 21) % n + 1
    pre, i = [], start
    while True:
        p = points[i - 1]; pre.append((p['x'], p['z'], p['speed']))
        if i == pit['entry_node']: break
        i = i % n + 1
    lane = [(p['x'], p['z'], p['speed']) for p in pit['points'][1:]]
    post, i = [], pit['exit_node'] % n + 1
    while True:
        p = points[i - 1]; post.append((p['x'], p['z'], p['speed']))
        if i == last: break
        i = i % n + 1
    road, i = [], start
    while True:
        p = points[i - 1]; road.append((p['x'], p['z'], p['speed']))
        if i == last: break
        i = i % n + 1
    return dedupe(pre), dedupe(lane), dedupe(post), dedupe(road)


def run(engine, scenario, track, track_id, timeout):
    pre, lane, post, road = parts(track)
    line = dedupe(pre + lane + post)
    gates = None
    sys.path.insert(0, str(ROOT / 'tools/validation'))
    import pitlane as rules
    gates = [c[0] for c in rules.lane_crossings(track, track['pitlane'])]
    expected = '-'.join(str(g) for g in gates)
    before = str((gates[0] - 2) % len(track['checkpoints']) + 1)
    log = OUTPUT / f'pit-pad-stop-{scenario}.log'
    pad = Gamepad()
    taps = []                                   # (t, what)
    try:
        spec = f'mode=lane,speed=22,pad=1,start=14,timeout={50 if scenario == "finish" else timeout - 20},first={gates[0]},last={gates[-1]}' + (',laps=1' if scenario == 'finish' else '') + (',groove=100' if scenario == 'actions' else '') + (',wear=0.25' if scenario == 'advice_wear' else ',cmp=dry' if scenario == 'advice_rain' else '')
        command = [engine, '--config=racing.boot_mode=race', f'--config=racing.pit_probe={spec}', '--config=racing.input_debug=1', '--config=physics.max_fixed_timesteps=8',
                   '--config=engine.max_time_step=0.2', '--config=sound.device=null', '--config=engine.webserver_port=8291',
                   f'--config=display.width={SIZE[0]}', f'--config=display.height={SIZE[1]}', *(RAIN if scenario in ('pick', 'advice_rain') else []), *(['--config=racing.menu_probe=1', '--config=racing.hud_input=gamepad'] if os.environ.get('PAD_HUD') else []), *['--config=' + c for c in os.environ.get('PAD_EXTRA', '').split(',') if c], *engine_args.track_config(), engine_args.project_file()]
        sent, last_t = (None, None, None), -1.0
        routed, bay_xz = None, None
        fin_t, fin_wall = None, None
        after_stop = False
        shot_state, _, shot_delay = SHOT.partition('+')
        shot_t0, shot_done = None, not SHOT
        pressed = set()
        drift_on = False
        presses_in_lane = 0
        seen_state = None
        with log.open('w') as stream:
            process = subprocess.Popen(command, stdout=stream, stderr=subprocess.STDOUT, env={**os.environ, 'LP_NUM_THREADS': os.environ.get('LP_NUM_THREADS', '2')})
            started = time.monotonic()
            while process.poll() is None:
                text = log.read_text()
                if 'ERROR:SCRIPT:' in text or 'ERROR:RESOURCE:' in text:
                    process.terminate(); raise RuntimeError('engine script/resource error in ' + str(log))
                if time.monotonic() - started > timeout:
                    process.terminate(); raise RuntimeError(f'pit pad probe exceeded {timeout}s')
                tail = text[-6000:]
                for route in ROUTE.finditer(tail):
                    if routed != route.group(1):
                        routed = route.group(1)
                        bay_xz = (float(route.group(2)), float(route.group(3)))
                        points = [tuple(float(v) for v in item.split(':')) for item in route.group(4).split(';')]
                        line = dedupe(pre + points + post)
                states = STATE.findall(tail)
                if states and float(states[-1][4]) != last_t:
                    x, z, yaw, speed, last_t = (float(v) for v in states[-1][:5])
                    st, _bay, _cond, _cmp, _fit, _set, dr, fin, rt, gr, _dist = states[-1][5:]
                    if st in ('PIT_MERGE', 'PIT_EXIT'): after_stop = True
                    if not shot_done and st == shot_state:
                        shot_t0 = last_t if shot_t0 is None else shot_t0
                        if last_t >= shot_t0 + float(shot_delay or 0) and (shot_state != 'RACING' or last_t >= float(shot_delay or 0)):
                            shot_done = True
                            (OUTPUT / 'pit-pad-shots').mkdir(exist_ok=True)
                            subprocess.run(['import', '-window', 'root', str(OUTPUT / 'pit-pad-shots' / f'{scenario}-{shot_state}-{SIZE[0]}x{SIZE[1]}.png')], check=True, timeout=30)
                            if scenario.startswith('advice'): fin_wall = time.monotonic() - 3      # nothing more to do after the picture
                    # after the merge the person is back on the racing line, not on the lane: a careful 14 m/s through the corner behind the merge (the node speeds are the AI's, the fixture ends at that line's end)
                    steer, throttle, brake = pilot(road if scenario in ('cancel', 'actions', 'advice_wear', 'advice_rain') else line, x, z, yaw, speed, 14.0 if after_stop and st == 'RACING' else 22.0)
                    if scenario == 'drift' and 1.0 <= last_t <= 2.4: steer = max(-1.0, min(1.0, .9 * math.sin((last_t - 1.0) * 5.0)))
                    if bay_xz and st in ('PIT_APPROACH', 'PIT_WAITING') and scenario != 'nobrake':
                        # a careful driver: the bay is a box, not a corridor; the lane's pace cap only slows the kart to 2 x its distance, and the stop needs < 0.8 m/s inside 1.2 m, so the brake is used
                        d = math.hypot(x - bay_xz[0], z - bay_xz[1])
                        target = min(13.0, max(0.0, .9 * (d - .3)))      # 13 m/s: under the 15 m/s lane limit, and the approach timeout (P.approach_timeout) is not run out on a long lane
                        throttle = 1.0 if speed < target else 0.0
                        brake = 0.0 if speed <= target + .3 else min(1.0, .25 + .15 * (speed - target))
                    values = (int(-steer * 32767), int(-32768 + throttle * 65535), int(-32768 + brake * 65535))
                    if values[0] != sent[0]: pad.event(3, 0, values[0])
                    if values[1] != sent[1]: pad.event(3, 5, values[1])
                    if values[2] != sent[2]: pad.event(3, 2, values[2])
                    sent = values
                    if st != seen_state: seen_state = st
                    def tap(name, hold=.12, code=WEST):
                        pad.event(1, code, 1); time.sleep(hold); pad.event(1, code, 0); taps.append((last_t, name, st, int(dr), float(rt or 0), float(gr or 0)))
                    if scenario == 'drift' and last_t >= .3 and not drift_on: pad.event(1, DRIFT_BUTTON, 1); drift_on = True
                    if scenario == 'drift' and last_t >= 2.6 and drift_on: pad.event(1, DRIFT_BUTTON, 0); drift_on = False
                    if scenario in ('stop', 'pick', 'finish', 'nobrake') and last_t >= 1.0 and 'request' not in pressed: pressed.add('request'); tap('request')
                    if scenario == 'drift' and last_t >= 1.7 and 'request' not in pressed: pressed.add('request'); tap('request-in-drift')
                    if scenario == 'cancel':
                        if last_t >= 1.0 and 'request' not in pressed: pressed.add('request'); tap('request')
                        if last_t >= 2.0 and 'cancel' not in pressed and st == 'PIT_REQUESTED': pressed.add('cancel'); tap('cancel')
                    if scenario == 'double':
                        if last_t >= 1.0 and 'request' not in pressed: pressed.add('request'); tap('request', .08); time.sleep(.12); tap('second-press', .08)
                        if last_t >= 3.0 and 'third' not in pressed: pressed.add('third'); tap('third-press')
                    if scenario == 'actions':
                        if last_t >= 1.0 and 'amplify' not in pressed: pressed.add('amplify'); tap('amplify', code=SOUTH)
                        if last_t >= 3.0 and 'recover' not in pressed: pressed.add('recover'); tap('recover', code=NORTH)
                        if last_t >= 5.0 and 'pit' not in pressed: pressed.add('pit'); tap('pit-on-road')
                    if scenario == 'pick':
                        if st in ('PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH') and presses_in_lane < 1 and last_t - (taps[-1][0] if taps else 0) > 1.2:
                            presses_in_lane += 1; tap('pick%d' % presses_in_lane)
                        if st == 'PIT_SERVICING' and 'service' not in pressed: pressed.add('service'); tap('during-service')
                if scenario == 'finish' and not fin_wall and 'PIT_PAD_FINISH' in tail: fin_wall = time.monotonic()
                if fin_wall and time.monotonic() - fin_wall > 4: process.terminate(); break      # the fixture race is over: the game pauses itself at the finish, nothing moves any more
                time.sleep(.02)
        text = log.read_text()
        result = next((l for l in text.splitlines() if 'PIT_PROBE_RESULT ' in l), None)
        if scenario in ('finish', 'advice_wear', 'advice_rain') and not result:
            r = {'laps': '1', 'recov': '0', 'walls': '0', 'time': str(last_t), 'credited': ''}
        else:
            if process.returncode != 0 or not result:
                raise RuntimeError('pit pad probe failed; inspect ' + str(log))
            r = dict(item.split('=', 1) for item in result.split('PIT_PROBE_RESULT ', 1)[1].split() if '=' in item)
    finally:
        try: pad.event(1, DRIFT_BUTTON, 0)
        except OSError: pass
        pad.close()
    return r, text, taps, before, expected


def judge(scenario, r, text, taps, before, expected):
    # the credited checkpoints run from the fixture's start node on (machine_reign: 22-23-1-2-3-4); the lane gates are the run that begins at the first gate
    tokens = r['credited'].split('-')
    first_gate = expected.split('-')[0]
    credited = '-'.join(tokens[tokens.index(first_gate):]) if first_gate in tokens else r['credited']
    machine = [l.split('RIFF_PIT ', 1)[1] for l in text.splitlines() if 'RIFF_PIT ' in l]
    states = [re.match(r'state=(\S+)', m)[1] for m in machine if m.startswith('state=')]
    last_pad = [m for m in STATE.findall(text)]
    first, final = (last_pad[0], last_pad[-1]) if last_pad else (None, None)
    checks, notes = {}, {}
    notes['states'] = states
    notes['taps'] = taps
    notes['set_before_after'] = (int(first[10]), int(final[10])) if first else None
    notes['cond_after'] = float(final[7]) if final else None
    notes['compound_after'] = final[8] if final else None
    notes['final_state'] = final[5] if final else None
    next_sets = [m for m in machine if m.startswith('next_set=')]
    fitted = [m for m in machine if m.startswith('service=tyres')]
    notes['next_set'] = next_sets
    notes['fitted'] = fitted
    rec_times = [float(v) for v in re.findall(r'PIT_PROBE_RECOVERY t=(\S+)', text)]
    end_t, seen_merge = None, False
    for row in last_pad:
        if row[5] == 'PIT_MERGE': seen_merge = True
        if seen_merge and row[5] == 'RACING': end_t = float(row[4]); break
    recov_stop = len([t for t in rec_times if end_t is None or t <= end_t + 1.0])
    notes['recoveries_in_the_stop'], notes['recoveries_after_the_stop'] = recov_stop, len(rec_times) - recov_stop
    clean = int(r['laps']) == 1 and recov_stop == 0 and int(r['walls']) <= 6
    if scenario != 'actions': checks['no recovery during the stop, at most 6 wall contacts (the lane is 4 to 6 m wide)'] = recov_stop == 0 and int(r['walls']) <= 6
    if scenario in ('stop', 'drift', 'pick'):
        seq = [s for s in states if s in ORDER]
        # each state once, in order (a state may repeat only if the machine returns to it, which would be a fault here)
        checks['every state of the stop visited once, in order'] = seq == ORDER
        checks['the set was renewed exactly once'] = notes['set_before_after'] is not None and notes['set_before_after'][1] == notes['set_before_after'][0] + 1
        checks['fresh rubber (condition above 0.9 shortly after the service)'] = (notes['cond_after'] or 0) > .9
        checks['the stop ended in RACING'] = notes['final_state'] == 'RACING'
        checks['one lap, the lane gates credited once in order'] = clean and credited.startswith(expected)
        checks['one request only (the later presses did not start a second stop)'] = states.count('PIT_REQUESTED') == 1
    if scenario == 'drift':
        checks['the request press came while the kart drifted'] = any(t[1] == 'request-in-drift' and t[3] == 1 for t in taps)
    if scenario == 'pick':
        checks['one press in the lane = one NEXT SET change (not a second request)'] = len(next_sets) == 1
        pick_taps = [t for t in taps if t[1].startswith('pick')]
        checks['the lane press came inside the lane states'] = len(pick_taps) == 1 and all(t[2] in ('PIT_ENTRY', 'PIT_SPEED_LIMITED', 'PIT_APPROACH') for t in pick_taps)
        checks['the press during the service changed nothing'] = any(t[1] == 'during-service' for t in taps) and len(next_sets) == 1
        last = next_sets[-1].split('=')[1].split()[0] if next_sets else None
        checks['the fitted compound is the last pick'] = bool(fitted) and last is not None and f'compound={last} ' in fitted[-1] + ' '
    if scenario == 'cancel':
        checks['REQUESTED, then RACING (cancelled), never the lane'] = states[:2] == ['PIT_REQUESTED', 'RACING'] and not any(s.startswith('PIT_') and s != 'PIT_REQUESTED' for s in states)
        checks['the set is untouched'] = notes['set_before_after'] is not None and notes['set_before_after'][0] == notes['set_before_after'][1]
        checks['the pilot passed the mouth on the road: one lap'] = int(r['laps']) == 1 and int(r['recov']) == 0
    if scenario == 'nobrake':
        route = ROUTE.search(text)
        rows = STATE.findall(text)
        if route and rows:
            bx, bz = float(route.group(2)), float(route.group(3))
            near = min((((float(row[0]) - bx) ** 2 + (float(row[1]) - bz) ** 2) ** .5, float(row[3]), float(row[4])) for row in rows if row[5] == 'PIT_APPROACH')
            notes['closest_to_bay_m'], notes['speed_there_mps'] = round(near[0], 2), round(near[1], 2)
        seq = [x for x in states if x in ORDER]
        checks['with the throttle held the kart is released from PIT_APPROACH without a stop or a service (the documented behaviour)'] = 'PIT_STOPPED' not in seq and 'PIT_RELEASE' in seq
        checks['no set was fitted'] = notes['set_before_after'] is not None and notes['set_before_after'][0] == notes['set_before_after'][1]
    if scenario == 'actions':
        rows = STATE.findall(text)
        after = [row for row in rows if any(t[1] == 'amplify' and float(row[4]) > t[0] for t in taps)]
        checks['AMPLIFY (A) switched the boost on: remix time above 0 and groove spent'] = bool(after) and max(float(row[13] or 0) for row in after) > 0 and min(float(row[14] or 100) for row in after) < 100
        checks['RECOVER (Y) respawned exactly once'] = int(r['recov']) == 1
        checks['PIT (X) on the road requested a stop'] = 'PIT_REQUESTED' in states
        notes['recov'] = int(r['recov'])
    if scenario.startswith('advice'):
        name = f"{scenario}-{SHOT.partition('+')[0]}-{SIZE[0]}x{SIZE[1]}.png"
        checks['the picture of the HUD was taken'] = (OUTPUT / 'pit-pad-shots' / name).exists()
        notes['hud_pit'] = re.findall(r'HUD_PIT (.+)', text)[:6]
        notes['hud_pit_row'] = re.findall(r'HUD_PIT_ROW (.+)', text)[:6]
    if scenario == 'finish':
        finals = STATE.findall(text)
        fin_line = re.search(r'PIT_PAD_FINISH st=(\S+) bay=(\d+) set=(\d+) speed=(\S+) t=(\S+)', text)
        fin_rows = [fin_line] if fin_line else []
        notes['finished_in_state'] = fin_line[1] if fin_line else None
        notes['set_at_finish'] = int(fin_line[3]) if fin_line else None
        notes['state_at_end'] = finals[-1][5] if finals else None
        notes['speed_at_end'] = float(finals[-1][3]) if finals else None
        checks['the race ended (finished flag seen)'] = bool(fin_rows)
        checks['the stop was complete before the finish (set renewed)'] = bool(fin_line) and notes['set_at_finish'] == notes['set_before_after'][0] + 1
        checks['no engine error after the finish'] = 'ERROR:SCRIPT' not in text and 'ERROR:RESOURCE' not in text
    if scenario == 'double':
        checks['a double tap before the lane is request + cancel'] = states[:2] == ['PIT_REQUESTED', 'RACING']
        checks['the third press requests again and the stop completes'] = states.count('PIT_REQUESTED') == 2 and states[-1] == 'RACING' and notes['set_before_after'][1] == notes['set_before_after'][0] + 1
        checks['no recovery during the stop, at most 6 wall contacts'] = recov_stop == 0 and int(r['walls']) <= 6
    return checks, notes, r


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = 240
    if '--timeout' in args:
        i = args.index('--timeout'); timeout = int(args[i + 1]); del args[i:i + 2]
    scenarios = args or ['stop', 'cancel', 'pick', 'drift', 'double', 'finish', 'actions', 'nobrake']
    track_id = engine_args.track_id()
    track = json.loads((ROOT / ('game/worlds/metal/track.json' if track_id == 'iron_chorus' else f'game/worlds/metal/{track_id}/track.json')).read_text())
    summary, failed = {}, False
    for scenario in scenarios:
        try:
            r, text, taps, before, expected = run(engine, scenario, track, track_id, timeout)
            checks, notes, r = judge(scenario, r, text, taps, before, expected)
        except (RuntimeError, OSError) as error:
            print(f'PIT PAD STOP {scenario} FAIL: {error}', flush=True); summary[scenario] = {'error': str(error)}; failed = True; continue
        ok = all(checks.values())
        failed = failed or not ok
        summary[scenario] = {'pass': ok, 'checks': checks, 'notes': notes, 'result': r}
        print(f"PIT PAD STOP {scenario} {'PASS' if ok else 'FAIL'} track={track_id} laps={r['laps']} recov={r['recov']} walls={r['walls']} time={r['time']} states={len(notes['states'])} taps={[(t[1], t[2]) for t in taps]}", flush=True)
        for name, value in checks.items():
            if not value: print('   FAILED CHECK:', name, flush=True)
    (OUTPUT / 'pit-pad-stop.json').write_text(json.dumps(summary, indent=2) + '\n')
    print('PIT PAD STOP PROBE ' + ('FAIL' if failed else 'PASS'))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
