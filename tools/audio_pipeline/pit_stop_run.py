#!/usr/bin/env python3
"""S4-20: a complete pit stop of the player in the REAL engine (Defold 1.14.1, the real pit manager, the real service motion), with the sound events of the stop in the log.

`racing.qa_scenario=pitstop` (game/main/qa_fixture.lua, Iron Chorus, the twelve-driver headliner field) puts the player at the entry of the pit lane on worn tyres and lets the pit probe's pilot drive the
real lane: the request is the real one (the player's own binding), the stop, the service and the merge are the manager's. With the dev recorder (`racing.audio_state=1`) the log carries what the audio sees:

    RIFF_PIT state=...            every state of the stop (pit/manager.lua)
    AUDIO_PIT t,kart,marker,sound,gain,pan,service,state,duration     every sound of the service and every request cue (game/core/audio/pit.lua; t = race clock)
    AUDIO_PIT_COUNTS ...          the counters of the audio, every five seconds
    QA_SCENARIO {...}             the fixture's own trace of the stop

    pit_stop_run.py run --out DIR [--seed 731] [--timeout 240] [--scenario pitstop|ai_pitstop|pit_queue]       (needs `./tools/defold build` of the current sources; one engine at a time, private network namespace)
    pit_stop_run.py judge LOG                                        (read one engine log)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
from dev_lib.common import Engine, ensure_private_netns  # noqa: E402

ENGINE_BIN = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
RADEON_ICD = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
STATE = re.compile(r'RIFF_PIT state=(\w+)(?: s=([\d.]+) bay=(\d+))?(?: driver=(\d+))?')


def parse(log):
    """The cues, the states and the counters of one engine log."""
    cues, states = [], []
    for line in log.splitlines():
        m = re.search(r'AUDIO_PIT (\d[^ ]*)$', line)
        if m:
            f = m.group(1).split(',')
            t, kart, marker, sound, gain, pan, service, state, duration = f[:9]
            cues.append({'t': float(t), 'kart': int(kart), 'marker': marker, 'sound': sound, 'gain': float(gain), 'pan': float(pan), 'service': float(service), 'state': state, 'duration': float(duration),
                         'granted': (f[9] == 'true') if len(f) > 9 and f[9] in ('true', 'false') else None, 'taken': (f[10] == 'true') if len(f) > 10 else None})
        m = STATE.search(line)
        if m and 'RIFF_PIT state' in line:
            states.append({'state': m.group(1), 's': float(m.group(2)) if m.group(2) else None, 'bay': int(m.group(3)) if m.group(3) else None, 'line': line.split('RIFF_PIT ', 1)[1].strip()})
    counts = None
    for line in log.splitlines():
        if 'AUDIO_PIT_COUNTS' in line:
            counts = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line.split('AUDIO_PIT_COUNTS', 1)[1])}
    limiter = []                                   # A-19: the edges of the pit limiter (game/core/audio/pit.lua): t,kart,event,sound,state the audio saw,registered,granted
    for line in log.splitlines():
        m = re.search(r'AUDIO_LIMITER (\d[^ ]*)$', line)
        if m:
            f = m.group(1).split(',')
            limiter.append({'t': float(f[0]), 'kart': int(f[1]), 'event': f[2], 'sound': f[3], 'state': f[4], 'registered': f[5] == 'true', 'granted': f[6] == 'true'})
    limiter_counts = None
    for line in log.splitlines():
        if 'AUDIO_LIMITER_COUNTS' in line:
            limiter_counts = {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', line.split('AUDIO_LIMITER_COUNTS', 1)[1])}
    qa = [l.split('QA_SCENARIO ', 1)[1] for l in log.splitlines() if 'QA_SCENARIO ' in l]
    probe = [l.split('DEBUG:SCRIPT: ', 1)[1].strip() for l in log.splitlines() if 'CONTACT_PROBE ' in l or 'ABORT_CHECK' in l or 'CONTACT_PROBE_DONE' in l or 'AUDIO_STOP' in l or 'MUSIC_RESET' in l or 'MENU ' in l]
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    return {'cues': cues, 'states': states, 'counts': counts, 'limiter': limiter, 'limiter_counts': limiter_counts, 'qa': qa, 'probe': probe, 'errors': errors}


def cmd_run(args):
    ensure_private_netns([sys.executable, *sys.argv])
    folder = Path(args.out)
    folder.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=race', 'racing.autoplay=%d' % (0 if args.scenario in ('pitstop', 'ai_pitstop', 'pit_queue') else 1), 'racing.track=' + args.track, *(['racing.qa_scenario=' + args.scenario] if args.scenario != 'none' else []), 'racing.audio_probe=fixture', 'racing.contact_probe=' + (args.probe or {'pitstop': 'pit', 'pit_queue': 'crew'}.get(args.scenario, 'watch')), 'racing.race_seed=%d' % args.seed, 'racing.difficulty=headliner',
               'racing.audio_state=1', *(['racing.foundation_laps=%d' % args.laps] if args.laps else []), 'racing.audio_debug=1', 'racing.preferences=audio_probe', *(['racing.weather=on', 'racing.weather_scenario=' + args.weather] if args.weather else ['racing.weather=off']), 'physics.max_fixed_timesteps=8', 'engine.max_time_step=0.2',
               'display.width=640', 'display.height=360', 'engine.run_while_iconified=1', 'profiler.port=0']
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2'}
    with Engine(folder, configs=configs, size=(640, 360), env=env, engine_bin=ENGINE_BIN) as engine:
        deadline = time.monotonic() + args.timeout
        while engine.proc.poll() is None and time.monotonic() < deadline:
            log = engine.log()
            after = log.split('MENU in the middle', 1)[-1] if 'MENU in the middle' in log else ''
            if 'CONTACT_PROBE_DONE' in log or (args.probe == 'menu' and 'AUDIO_STOP' in after and 'MUSIC_RESET' in after.split('AUDIO_STOP', 1)[-1]):
                break
            time.sleep(.5)
        time.sleep(1.0)
        log = engine.log()
    (folder / 'engine.log').write_text(log)
    result = parse(log)
    (folder / 'summary.json').write_text(json.dumps(result, indent=1))
    print('states: %s' % ' > '.join(s['state'] for s in result['states'] if s['state'] != 'RACING' or True))
    print('cues: %d, counts %s, errors %d' % (len(result['cues']), result['counts'], len(result['errors'])))
    for c in result['cues']:
        print('  t=%7.3f kart %d %-10s %-18s gain %.2f pan %+.2f service %.3f (%s, %.2f s)%s' % (c['t'], c['kart'], c['marker'], c['sound'], c['gain'], c['pan'], c['service'], c['state'], c['duration'], '' if c.get('granted') in (None, True) else '  REFUSED'))
    for e in result['limiter']:
        print('  limiter t=%7.3f kart %d %-4s in %-17s registered=%s granted=%s' % (e['t'], e['kart'], e['event'], e['state'], e['registered'], e['granted']))
    if result['limiter_counts'] is not None:
        print('  limiter counts %s' % result['limiter_counts'])
    for line in result['probe']:
        print('  ' + line[:230])
    return 0 if result['cues'] and not result['errors'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='cmd', required=True)
    run = sub.add_parser('run')
    run.add_argument('--out', required=True)
    run.add_argument('--seed', type=int, default=731)
    run.add_argument('--timeout', type=float, default=240)
    run.add_argument('--weather', default=None, help='a weather scenario of foundation/weather.json (rain_front: the AI changes to wet tyres by itself, a natural stop)')
    run.add_argument('--laps', type=int, default=None, help='racing.foundation_laps: the number of laps of the race (a natural race with more laps wears the tyres more)')
    run.add_argument('--track', default='iron_chorus', help='the QA fixtures need iron_chorus; a natural race (--scenario none --probe race) may use any track')
    run.add_argument('--probe', default=None, help='the mode of game/main/contact_probe.lua (default: by the scenario); crews, coop_near, coop_far stage services themselves (--scenario none)')
    run.add_argument('--scenario', choices=['pitstop', 'ai_pitstop', 'pit_queue', 'none'], default='pitstop', help='pitstop: the player stops (the request is the probe\'s); ai_pitstop / pit_queue: the fixtures of an AI kart that stops, the player drives by')
    show = sub.add_parser('judge')
    show.add_argument('log')
    args = parser.parse_args(argv)
    if args.cmd == 'run':
        return cmd_run(args)
    print(json.dumps(parse(Path(args.log).read_text(errors='replace')), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
