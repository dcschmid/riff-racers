#!/usr/bin/env python3
"""Actual-engine trials of a track's route jump: the Razorline CATWALK CUT and the Cathedral BROKEN GALLERY (real Bullet ground, ramp, route deck, landing, pit, recovery).

  python3 tools/validation/cut_probe.py <dmengine> [scenario ...] [--timeout S]

Each scenario is one run of the opt-in game/main/cut_probe.lua fixture (racing.cut_probe=<spec>): the kart starts 36 m before the route mouth,
is steered along the route like the AI and reports how the jump ended. The expectation per scenario is part of this file: a trial that ends
differently fails the probe. Results are appended to build/evidence/razorline_riot/cut-probe.json. These are scripted bots, not human playtests.
"""
import json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import engine_args

OUTPUT = engine_args.evidence_dir(ROOT)
ROUTES = {'cathedral_of_ash': 'broken_gallery', 'machine_reign': 'broken_bridge', 'frostfire_run': 'hellfire_leap'}      # the jump route of tracks with more than one shortcut (the default is the track's first route)
# The mouth where the route starts further up the road than its mouth (Thunderforge T04-T15: two nodes): a mark of the track. The trials keep measuring from the mouth.
MOUTHS = {('machine_reign', 'broken_bridge'): 'bridge_entry'}
# Frostfire's leap begins with a lead that bends into the run-up (F05-T15). A blind trial is a straight line, so it starts on the straight line of the run-up, this many metres before its first
# point: the very spot where the route began until then. The steered trials drive the whole lead.
RUNUPS = {('frostfire_run', 'hellfire_leap'): 29.48}
# name -> (spec, acceptable outcomes). `complete` = the route was completed (landing included); `failed:*` = the jump was missed, the kart ends on the infield
# (a kart lost in the pit is recovered: `runtime.respawn` reports `failed:recovery`, older builds `recovery`).
SCENARIOS = {
    'slow':          ('speed=10',                       ('failed:deck', 'failed:recovery', 'recovery')),
    'too_slow':      ('speed=14',                       ('failed:deck', 'failed:recovery', 'recovery')),
    'minimum':       ('speed=18',                       ('complete',)),
    'normal':        ('speed=22',                       ('complete',)),
    'optimal':       ('speed=25',                       ('complete',)),
    'boosted':       ('speed=25,boost=1',               ('complete',)),
    'bad_angle_l':   ('speed=22,yaw=-0.12,blind=0',     ('failed:deck', 'failed:recovery', 'recovery')),
    'bad_angle_r':   ('speed=22,yaw=0.12,blind=0',      ('failed:deck', 'failed:recovery', 'recovery')),
    'small_angle_l': ('speed=22,yaw=-0.04,blind=0,sighted=100', ('complete',)),
    'small_angle_r': ('speed=22,yaw=0.04,blind=0,sighted=100', ('complete',)),
    'offset_l':      ('speed=22,lateral=-2.5,blind=0',  ('complete', 'failed:deck', 'failed:recovery', 'recovery')),
    'offset_r':      ('speed=22,lateral=2.5,blind=0',   ('complete', 'failed:deck', 'failed:recovery', 'recovery')),
    'late_steer':    ('speed=22,yaw=0.05,blind=44',     ('complete', 'failed:deck', 'failed:recovery', 'recovery')),
    # Timed runs (`after=1`): seconds from the start, 36 m before the mouth, until the next mandatory gate is credited. A fall is recovered at once
    # (the best case of a deliberate fall), then the race AI drives the safe loop. `safe_loop` is the reference: the same start, no route.
    'safe_loop':     ('mode=safe',                      ('open',)),
    'timed_jump':    ('speed=22,after=1',               ('complete',)),
    'timed_fall_10': ('speed=10,after=1',               ('failed:recovery', 'recovery')),
    'timed_fall_14': ('speed=14,after=1',               ('failed:recovery', 'recovery')),
}
TIMED = ('safe_loop', 'timed_jump', 'timed_fall_10', 'timed_fall_14')
# The Riot Gap (R02-T07): short jumps at the speeds that used to clear the 1.8 m pit wall and carry on UNDER the landing platform, and a slow clean one. A `short_*` run must be stopped: the kart
# is at most STOPPED m/s fast where it touches down (the abutment under the platform; without it the kart drove on at 15 m/s). A `clear_*` run must not clip anything: no speed lost in flight.
TRACK_SCENARIOS = {'razorline_riot': {
    'short_16':   ('speed=16',   ('failed:deck', 'failed:recovery', 'recovery')),
    'short_16_6': ('speed=16.6', ('failed:deck', 'failed:recovery', 'recovery')),
    'clear_17_5': ('speed=17.5', ('complete',)),
}, 'machine_reign': {
    # The Thunder Drop (Sprint 6 T04-T07): a kart that arrives below the landing edge is stopped by the abutment under it (it used to be lifted up to 1.2 m onto the platform or to fly through the pier)
    'short_12':   ('speed=12',   ('failed:deck', 'failed:recovery', 'recovery')),
    'short_15':   ('speed=15',   ('failed:deck', 'failed:recovery', 'recovery')),
    'clear_17':   ('speed=17',   ('complete',)),
}, 'frostfire_run': {
    # The Frostfire Leap (Sprint 6 F05-T07): the same cure. Until then a kart with 21 m/s was lifted 1.19 m onto the platform in one tick and one with 18 flew through its masonry
    'short_18':   ('speed=18',   ('failed:deck', 'failed:recovery', 'recovery')),
    'short_20':   ('speed=20',   ('failed:deck', 'failed:recovery', 'recovery')),
    'clear_21_4': ('speed=21.4', ('complete',)),
    'clear_22':   ('speed=22',   ('complete',)),
}}
STOPPED, FLIGHT_LOSS = 3.0, 0.6
# The largest step in height (m) at the touch-down of a completed jump, per track. Only where it was measured and settled; the other route jumps have not been looked at yet.
MAX_LIFT = {'machine_reign': 0.4, 'frostfire_run': 0.4}
# Per-track speed bands: the Frostfire Leap is the longest jump of the game (a 30 m gap over lava), it needs about 21 m/s at the lip, so its minimum is 22.5 m/s and 18 m/s already falls;
# the `timed_fall_14` scenario runs at 16 m/s there (14 m/s falls early in the gap, 16 m/s late in it: the late fall is the case a respawn in the middle of the bulge used to make free).
OVERRIDE = {('frostfire_run', 'too_slow'): ('speed=18', ('failed:deck', 'failed:recovery', 'recovery')),
            ('frostfire_run', 'minimum'): ('speed=22.5', ('complete',)),
            ('frostfire_run', 'normal'): ('speed=24', ('complete',)),
            # since F05-T07 the parapets of the landing catch a kart that jumped at a bad angle: it lands and scrapes along them instead of falling off the far side of the platform
            ('frostfire_run', 'bad_angle_l'): ('speed=22,yaw=-0.12,blind=0', ('complete', 'failed:deck')),
            ('frostfire_run', 'bad_angle_r'): ('speed=22,yaw=0.12,blind=0', ('complete', 'failed:deck')),
            ('frostfire_run', 'timed_jump'): ('speed=24,after=1', ('complete',)),
            ('frostfire_run', 'timed_fall_14'): ('speed=16,after=1', ('failed:recovery', 'recovery'))}
# Outcomes that are also legitimate for one track's geometry. The Thunderforge kart that misses the Broken Bridge falls 22 m into the gorge and the deck failure is recorded first (loss 3-6 s measured).
# At 14 m/s the Broken Gallery kart touches the lower yard before the recovery watchdog fires, so the first failure it
# records is the deck; timing() below still requires the fall to cost at least MIN_FALL_LOSS seconds, which is what proves it was recovered (3.2 s measured).
EXTRA = {('cathedral_of_ash', 'timed_fall_14'): ('failed:deck',), ('machine_reign', 'timed_fall_10'): ('failed:deck',), ('machine_reign', 'timed_fall_14'): ('failed:deck',),
         ('frostfire_run', 'timed_fall_10'): ('failed:deck',), ('frostfire_run', 'timed_fall_14'): ('failed:deck',)}


def mouth_of(track, route):
    """The `mouth=<node>` part of a trial's spec, empty for a route that starts at its mouth."""
    mark = MOUTHS.get((track, route))
    if not mark: return ''
    return ',mouth=%d' % json.loads((ROOT / f'game/worlds/metal/{track}/track.json').read_text())['marks'][mark]


def full_spec(track, spec):
    """The trial's spec with its route (the track's own one unless the spec names another), the mouth of exactly that route and, for a blind trial, the run-up it starts on."""
    if 'route=' not in spec and ROUTES.get(track): spec += ',route=' + ROUTES[track]
    route = next((part[6:] for part in spec.split(',') if part.startswith('route=')), None)
    runup = RUNUPS.get((track, route)) if 'blind=' in spec else None
    return spec + mouth_of(track, route) + (f',runup={runup}' if runup else '')


def run(engine, name, spec, timeout, port):
    log = OUTPUT / f'cut-{name}.log'
    spec = full_spec(engine_args.track_id(), spec)
    command = [engine, '--config=racing.boot_mode=race', f'--config=racing.cut_probe={spec}', '--config=physics.max_fixed_timesteps=8',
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
                process.terminate(); raise RuntimeError(f'{name}: cut probe exceeded {timeout}s')
            time.sleep(.3)
    line = next((l for l in log.read_text().splitlines() if 'CUT_PROBE_RESULT ' in l), None)
    if process.returncode != 0 or not line:
        raise RuntimeError(f'{name}: cut probe failed; inspect {log}')
    return dict(item.split('=', 1) for item in line.split('CUT_PROBE_RESULT ', 1)[1].split() if '=' in item)


# The risk / reward contract of the Catwalk Cut in seconds between the start (36 m before the mouth) and the next mandatory gate. Measured, see
# docs/worlds/razorline-riot.md: a clean jump must pay (but not absurdly), a deliberate fall (recovered at once) must never be faster than the safe loop.
MIN_JUMP_GAIN, MAX_JUMP_GAIN, MIN_FALL_LOSS = 1.0, 6.0, 1.0


def timing(results):
    """Check the timed scenarios against each other; returns the names that break the contract."""
    if not all(name in results for name in TIMED): return []
    seconds = {}
    for name in TIMED:
        value = results[name].get('gate_t', '-')
        if value == '-':
            print(f'CUT FAIL {name}: the next mandatory gate was never credited')
            return [name]
        seconds[name] = float(value)
    base, bad = seconds['safe_loop'], []
    gain = base - seconds['timed_jump']
    print(f"CUT TIMES safe loop {base:.2f} s, clean jump {seconds['timed_jump']:.2f} s (gain {gain:.2f} s), "
          f"deliberate fall at 10 m/s {seconds['timed_fall_10']:.2f} s (loss {seconds['timed_fall_10'] - base:.2f} s), at 14 m/s {seconds['timed_fall_14']:.2f} s (loss {seconds['timed_fall_14'] - base:.2f} s)", flush=True)
    if not MIN_JUMP_GAIN <= gain <= MAX_JUMP_GAIN:
        print(f'CUT FAIL timed_jump: the gain {gain:.2f} s is outside {MIN_JUMP_GAIN}-{MAX_JUMP_GAIN} s'); bad.append('timed_jump')
    for name in ('timed_fall_10', 'timed_fall_14'):
        if seconds[name] - base < MIN_FALL_LOSS:
            print(f'CUT FAIL {name}: a deliberate fall costs only {seconds[name] - base:.2f} s (needs at least {MIN_FALL_LOSS} s)'); bad.append(name)
    return bad


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 240
    if '--timeout' in args: args.remove('--timeout')
    scenarios = {**SCENARIOS, **TRACK_SCENARIOS.get(engine_args.track_id(), {})}
    names = args or list(scenarios)
    results, failures = {}, []
    for n, name in enumerate(names):
        spec, expected = OVERRIDE.get((engine_args.track_id(), name), scenarios[name])
        expected = tuple(expected) + EXTRA.get((engine_args.track_id(), name), ())
        r = run(engine, name, spec, timeout, 8150 + n)
        ok = any(r['outcome'] == e or r['outcome'].startswith(e + ':') for e in expected)
        if r['outcome'] == 'complete' and int(r['walls']) > 0:         # a clean run over the route must not scrape a wall (fairness)
            ok = False; r['note'] = 'wall contact on a completed route'
        if r['outcome'] == 'complete' and int(r.get('deck_offroad', 0)) > 0:  # the deck, ramp and platform are road: never 'off track' while on the route
            ok = False; r['note'] = 'off-road ticks on the route deck: ' + r['deck_offroad']
        if name.startswith('short_') and float(r['landing_v']) > STOPPED:
            ok = False; r['note'] = 'the short jump drove on under the platform'
        if name.startswith('clear_') and float(r['takeoff_v']) - float(r['landing_v']) > FLIGHT_LOSS:
            ok = False; r['note'] = 'the jump lost speed in flight (clipped the abutment)'
        if r['outcome'] == 'complete' and r.get('lift', '-') != '-' and float(r['lift']) > MAX_LIFT.get(engine_args.track_id(), 99):
            ok = False; r['note'] = f"the kart was lifted {r['lift']} m onto the landing"
        r['expected'] = '|'.join(expected); r['pass'] = ok
        results[name] = r
        print(f"CUT {'PASS' if ok else 'FAIL'} {name:14s} {r['outcome']:16s} takeoff s={r['takeoff_s']} v={r['takeoff_v']} landing s={r['landing_s']} v={r['landing_v']} "
              f"air={r['air']} impact={r['impact']} walls={r['walls']} deck_offroad={r.get('deck_offroad', '-')} lift={r.get('lift', '-')} min_y={r['min_y']} end s={r['end_s']} y={r['end_y']} {r['end_surface']} (expected {r['expected']}) {r.get('note', '')}", flush=True)
        if not ok: failures.append(name)
    failures += timing(results)
    path = OUTPUT / 'cut-probe.json'
    merged = json.loads(path.read_text()) if path.is_file() else {}
    merged.update(results)
    path.write_text(json.dumps(merged, indent=2) + '\n')
    if failures:
        print('CUT PROBE FAIL:', ', '.join(failures)); sys.exit(1)
    print('CUT PROBE PASS:', len(names), 'scenarios')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('CUT PROBE FAIL:', error); sys.exit(1)
