#!/usr/bin/env python3
"""S4-19: the contact probe in the REAL engine (Defold 1.14.1, the real race, the real kart-kart contact of race/contact.lua, the real hazards of track/gimmicks.lua).

game/main/contact_probe.lua (racing.contact_probe=karts|coop|hazard, inside the audible fixture race) scripts only the PLACES of the karts; the engine log carries the dev recorder's lines
(racing.audio_state=1): AUDIO_CONTACT for every contact event and hazard hit, AUDIO_CUE for every hazard cue of the ambience, AUDIO_HITS / AUDIO_HITS2 every five seconds and the probe's own
CONTACT_PROBE_DONE with the counters at the end.

    contact_probe_run.py run --out DIR --mode karts|coop|hazard [--track razorline_riot]     (needs `./tools/defold build` of the current sources; one engine at a time, private network namespace)
    contact_probe_run.py judge LOG                                                            (read one engine log)
"""
import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tools'))
sys.path.insert(0, str(ROOT / 'tools/audio_pipeline'))
from dev_lib.common import Engine, ensure_private_netns  # noqa: E402
import contact_stream  # noqa: E402

ENGINE_BIN = ROOT / 'build/engines/debug/combined/x86_64-linux/dmengine'
RADEON_ICD = '/usr/share/vulkan/icd.d/radeon_icd.x86_64.json'
PAIR = re.compile(r'(\w+)=(\S+)')


def judge(log):
    rows = contact_stream.parse_log_text(log)
    done = next((l for l in log.splitlines() if 'CONTACT_PROBE_DONE' in l), None)
    counters = {k: v for k, v in PAIR.findall(done.split('CONTACT_PROBE_DONE', 1)[1])} if done else {}
    cues = []
    for l in log.splitlines():
        m = re.search(r'AUDIO_CUE (.+)$', l)
        if m:
            t, hazard, stage, sound, gain, *started = m.group(1).strip().split(',')           # S4-25: a sixth field says whether a voice came of the request
            cues.append({'t': float(t), 'hazard': hazard, 'stage': stage, 'sound': sound, 'gain': float(gain), **({'started': started[0] == '1'} if started else {})})
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    kart = [r for r in rows if r['kind'] == 'k']
    hazard = [r for r in rows if r['kind'] == 'h']
    return {'done': done is not None, 'counters': counters, 'kart_events': len(kart), 'kart_impacts': sorted({round(r['impact'], 1) for r in kart if r['driver'] == 1 and r['impact'] >= 2}),
            'hazard_hits': [{'t': r['t'], 'hazard': r['contact']} for r in hazard], 'cues': cues, 'errors': errors, 'events': len(rows)}


def cmd_run(args):
    ensure_private_netns([sys.executable, *sys.argv])
    folder = Path(args.out) / args.mode
    folder.mkdir(parents=True, exist_ok=True)
    configs = ['racing.boot_mode=race', 'racing.autoplay=1', 'racing.audio_probe=fixture', 'racing.contact_probe=' + args.mode, 'racing.audio_state=1', 'racing.audio_debug=1',
               'racing.preferences=audio_probe', 'racing.track=' + args.track, 'racing.race_seed=731', 'racing.difficulty=headliner', 'physics.max_fixed_timesteps=8', 'engine.max_time_step=0.2',
               'display.width=640', 'display.height=360', 'engine.run_while_iconified=1', 'profiler.port=0']
    env = {'VK_DRIVER_FILES': RADEON_ICD, 'VK_ICD_FILENAMES': RADEON_ICD, 'RIFF_NO_DIALOG': '1', 'LP_NUM_THREADS': '2'}
    with Engine(folder, configs=configs, size=(640, 360), env=env, engine_bin=ENGINE_BIN) as engine:
        deadline = time.monotonic() + args.timeout
        while engine.proc.poll() is None and time.monotonic() < deadline:
            if 'CONTACT_PROBE_DONE' in engine.log():
                break
            time.sleep(.5)
        time.sleep(1.0)
        log = engine.log()
    (folder / 'engine.log').write_text(log)
    result = judge(log)
    (folder / 'summary.json').write_text(json.dumps(result, indent=1))
    print('%s on %s: done=%s, kart events %d (player impacts %s), hazard hits %d, hazard cues %d, errors %d' % (args.mode, args.track, result['done'], result['kart_events'], result['kart_impacts'],
          len(result['hazard_hits']), len(result['cues']), len(result['errors'])))
    print('  ', json.dumps(result['counters']))
    return 0 if result['done'] and not result['errors'] else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='cmd', required=True)
    run = sub.add_parser('run')
    run.add_argument('--out', required=True)
    run.add_argument('--mode', choices=['karts', 'coop', 'hazard'], required=True)
    run.add_argument('--track', default='razorline_riot')
    run.add_argument('--timeout', type=float, default=150)
    show = sub.add_parser('judge')
    show.add_argument('log')
    args = parser.parse_args(argv)
    if args.cmd == 'run':
        return cmd_run(args)
    print(json.dumps(judge(Path(args.log).read_text(errors='replace')), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
