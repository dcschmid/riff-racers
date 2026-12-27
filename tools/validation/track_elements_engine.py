#!/usr/bin/env python3
"""Actual-engine trials of EVERY shortcut of the five demo tracks (Sprint 5 S5-20): the fixture of tools/validation/cut_probe.py (opt-in game/main/cut_probe.lua, real Bullet ground, route deck,
walls, pit, recovery) run once per route instead of once per track, with the same fixed start (36 m before the route mouth), the same scripted pilot and the same timing contract.

  python3 tools/validation/track_elements_engine.py <dmengine> [route_id ...] [--timeout S]

Four trials per route (`gate_t` = seconds from the start until the next mandatory gate is credited, `after=1`):
  safe     no route at all, the race AI drives the safe loop from the same start (the reference sector time)
  normal   the pilot holds the route line at a clean approach speed (22 m/s, 24 m/s for the Frostfire Leap, 18 m/s for the bend of the Anvil Passage, 17 m/s for the ice of the Glacier Cut)
  slow     the pilot holds 12 m/s: a corridor must still work, a jump must fall short and be recovered
  angle    22 m/s with a heading error of 0.12 rad and no correction: a corridor must be left or scraped, a jump must be missed
  fast     only for a corridor in TIGHT: the pilot keeps full speed, 25 m/s, where a driver has to brake (at 22 m/s this pilot, who steers without any delay, just scrapes through; the gamepad runs of ramp_probe.py do not); the cut must be lost on the wall, without a recovery
  through  only for a route in HEAT (heat fields, Sprint 6 F05-T06): the same speed and the same moment as `normal`, whose pilot drives round the two glowing fields, but straight on through them: it must cost time
The result per route: outcome, gate time, gain against the safe loop, walls. Results are appended to build/evidence/<track>/track-elements-engine.json. Scripted bots, not human playtests.
"""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
os.chdir(ROOT)
sys.path.insert(0, str(ROOT / 'tools/validation'))
import cut_probe

ROUTES = [('iron_chorus', 'amp_cut'), ('iron_chorus', 'backstage_cut'), ('iron_chorus', 'backstage_step'), ('razorline_riot', 'catwalk_cut'), ('razorline_riot', 'cutline_alley'), ('cathedral_of_ash', 'cloister_cut'), ('cathedral_of_ash', 'broken_gallery'),
          ('machine_reign', 'broken_bridge'), ('machine_reign', 'furnace_cut'), ('machine_reign', 'maintenance_cut'), ('frostfire_run', 'high_road'), ('frostfire_run', 'hellfire_leap'),
          ('frostfire_run', 'glacier_cut'), ('frostfire_run', 'lava_vent_bypass')]
JUMPS = {'catwalk_cut', 'broken_gallery', 'broken_bridge', 'hellfire_leap', 'backstage_step'}   # backstage_step: Sprint 6 I01-T08 (clean from 16 m/s), added in I01-T15
SPEED = {'hellfire_leap': 24, 'furnace_cut': 18, 'glacier_cut': 17}
TIGHT = {'furnace_cut': 25, 'glacier_cut': 25}     # the Anvil Passage (Sprint 6 T04-T05): a bend of 47 degrees in a lane 6 m wide; the Glacier Cut (F05-T05): a bend of 60 degrees on ice
# The fixture starts 36 m before the mouth; the Cloister Cut mouth is up on the 4.9 m level behind a climb, 36 m back is not on the deck (the kart falls and is recovered in every trial, the safe loop
# included: gate_t 10.10 for all four), 28 m and less are. 20 m keeps a run-up of about one second at 22 m/s.
# The mouth of the Lava Vent Bypass lies in a bend: 36 m straight back is 21 m off the centre line of the loop (half width 12 m), beyond the lane of the Frostfire Leap, where no driver comes from. Since
# F05-T07 the parapet of that lane stands in between. 18 m back is on the road (11 m).
BACK = {'cloister_cut': 20, 'lava_vent_bypass': 18}

HEAT = {'lava_vent_bypass': 1.3}     # the race clock at the start of the run: at 22 m/s both fields of the Lava Vent Bypass glow when the kart arrives


def trials(route):
    fast = SPEED.get(route, 22)
    back = f',back={BACK[route]}' if route in BACK else ''
    out = {'safe': f'mode=safe,route={route}{back}', 'normal': f'speed={fast},after=1,route={route}{back}', 'slow': f'speed=12,after=1,route={route}{back}',
           'angle': f'speed={fast},yaw=0.12,blind=0,after=1,route={route}{back}'}
    if route in HEAT:
        hot = f'speed={fast},after=1,clock={HEAT[route]},route={route}{back}'
        out['normal'], out['through'] = hot + ',round=1', hot
    if route in TIGHT: out['fast'] = f'speed={TIGHT[route]},after=1,route={route}{back}'
    return out


def main():
    args = sys.argv[1:]
    engine = args.pop(0)
    timeout = int(args.pop(args.index('--timeout') + 1)) if '--timeout' in args else 240
    if '--timeout' in args: args.remove('--timeout')
    wanted = set(args)
    port = 8300
    failures = []
    for track, route in ROUTES:
        if wanted and route not in wanted: continue
        os.environ['RIFF_TRACK'] = track
        results = {}
        for name, spec in trials(route).items():
            cut_probe.OUTPUT = cut_probe.engine_args.evidence_dir(ROOT)
            results[name] = cut_probe.run(engine, f'{route}-{name}', spec, timeout, port)
            port += 1
        base = float(results['safe'].get('gate_t', 'nan')) if results['safe'].get('gate_t', '-') != '-' else None
        line = [f'TRACK {track} ROUTE {route}']
        for name in [n for n in results if n != 'safe']:
            r = results[name]
            gate = r.get('gate_t', '-')
            delta = f'{base - float(gate):+.2f}s' if base is not None and gate != '-' else '-'
            line.append(f"{name}={r['outcome']} gate_t={gate} gain={delta} walls={r.get('walls')}")
        print('ENGINE ' + ' | '.join(line) + f"  | safe gate_t={results['safe'].get('gate_t', '-')} outcome={results['safe']['outcome']}", flush=True)
        path = cut_probe.engine_args.evidence_dir(ROOT) / 'track-elements-engine.json'
        merged = json.loads(path.read_text()) if path.is_file() else {}
        merged[route] = results
        path.write_text(json.dumps(merged, indent=2) + '\n')
        # contract: the clean trial completes the route (corridor or jump); a jump falls short when slow; a deliberate fall never beats the road
        if results['normal']['outcome'] != 'complete': failures.append(f'{route}: normal run ended {results["normal"]["outcome"]}')
        if route in JUMPS and not any(results['slow']['outcome'].startswith(x) for x in ('failed', 'recovery')): failures.append(f'{route}: slow run did not fall')
        if route in TIGHT:
            r = results['fast']
            if not r['outcome'].startswith('failed:wall'): failures.append(f'{route}: the run without braking ended {r["outcome"]}, not on the wall')
        if route in HEAT:
            def fields(name): return (cut_probe.OUTPUT / f'cut-{route}-{name}.log').read_text().count('CUT_PROBE_FIELD ')
            met = {name: fields(name) for name in ('normal', 'through')}
            print(f'ENGINE   heat fields met: {met}')
            if met['through'] < 1 or met['normal'] > 1: failures.append(f'{route}: heat fields met {met}')
            elif not float(results['through'].get('gate_t', 'nan')) > float(results['normal'].get('gate_t', 'nan')) + .3: failures.append(f'{route}: driving through the hot fields costs nothing')
    if failures:
        print('TRACK ELEMENTS ENGINE FAIL:', '; '.join(failures)); sys.exit(1)
    print('TRACK ELEMENTS ENGINE PASS:', len([1 for _, r in ROUTES if not wanted or r in wanted]), 'routes')


if __name__ == '__main__':
    try: main()
    except (RuntimeError, OSError) as error:
        print('TRACK ELEMENTS ENGINE FAIL:', error); sys.exit(1)
