#!/usr/bin/env python3
"""S4-17 and S4-18: what the real engine did with the drift loop (S4-17) and with jumps, flights and landings (S4-18, `record-air`) in a full race (`./tools/defold audio-smoke`, Iron Chorus, three laps, AI drivers).

The audio session prints, with `racing.audio_debug=1` (the smoke runner sets it), every 5 s of audio steps one line `AUDIO_DRIFT drifts= resumes= starts= level= tier= wet= active= loop=` next to AUDIO_DEBUG and
AUDIO_GROUND. The last of them has the totals of the race: how many times the drift button took hold (`drifts`), how many of those were the same drift coming back inside the hold (`resumes`), how many
voices the loop started (`starts`). This tool reads the engine log and the run record of the smoke runner and writes the numbers that the tests pin (tests/fixtures/slide_engine_1_14_1.json).

    slide_race.py record --log build/audio-evidence-s417-race/race-music0.log --run build/audio-evidence-s417-race/race-music0.json --out tests/fixtures/slide_engine_1_14_1.json
"""
import argparse
import json
import re
import sys
from pathlib import Path

PAIR = re.compile(r'(\w+)=(\S+)')


def parse(log):
    """The totals of one engine log: the last AUDIO_DRIFT line, the voice audit of the last AUDIO_DEBUG line, the error lines, and how often the level was above a half in the lines."""
    drift_lines, debug = [], None
    for line in log.splitlines():
        if 'AUDIO_DRIFT ' in line:
            drift_lines.append(dict(PAIR.findall(line.split('AUDIO_DRIFT ', 1)[1])))
        elif 'AUDIO_DEBUG ' in line:
            debug = dict(PAIR.findall(line.split('AUDIO_DEBUG ', 1)[1]))
    last = drift_lines[-1] if drift_lines else {}
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    return {'lines': len(drift_lines), 'drifts': int(last.get('drifts', 0)), 'resumes': int(last.get('resumes', 0)), 'starts': int(last.get('starts', 0)),
            'loud_lines': sum(1 for d in drift_lines if float(d.get('level', 0)) > .5), 'wet_factor_min': min([float(d['wet']) for d in drift_lines if 'wet' in d] or [1.0]),
            'voice_audit': (debug or {}).get('voice_audit'), 'voice_failures': int((debug or {}).get('voice_failures', -1)), 'stale_callbacks': int((debug or {}).get('stale_callbacks', -1)),
            'stop_unconfirmed': int((debug or {}).get('stop_unconfirmed', -1)), 'denied': (debug or {}).get('denied'), 'update_mean_ms': float((debug or {}).get('mean_ms', -1)),
            'update_p95_ms': float((debug or {}).get('p95_ms', -1)), 'errors': errors}


def parse_air(log):
    """The totals of one engine log for jumps, flights and landings (S4-18): the last AUDIO_AIR line, the voice audit, the errors."""
    air_lines, debug = [], None
    for line in log.splitlines():
        if 'AUDIO_AIR ' in line:
            body = line.split('AUDIO_AIR ', 1)[1].replace('rivals heard', 'rivals_heard')
            air_lines.append(dict(PAIR.findall(body)))
        elif 'AUDIO_DEBUG ' in line:
            debug = dict(PAIR.findall(line.split('AUDIO_DEBUG ', 1)[1]))
    last = air_lines[-1] if air_lines else {}
    errors = [l.strip()[:200] for l in log.splitlines() if 'ERROR:SCRIPT' in l or 'ERROR:GAMESYS' in l or 'ERROR:RESOURCE' in l]
    num = lambda key: int(last.get(key, 0))
    return {'lines': len(air_lines), 'takeoffs': num('takeoffs'), 'landings': num('landings'), 'dropped': num('dropped'), 'debounced': num('debounced'), 'flights': num('flights'),
            'rivals_heard': num('rivals_heard'), 'rivals_held': num('held'), 'rivals_far': num('far'), 'accents': num('accents'), 'splashes': num('splashes'), 'voice_audit': (debug or {}).get('voice_audit'),
            'voice_failures': int((debug or {}).get('voice_failures', -1)), 'errors': errors}


def record_air(args):
    result = parse_air(Path(args.log).read_text(errors='replace'))
    run = json.loads(Path(args.run).read_text()) if args.run and Path(args.run).exists() else {}
    result['playback'] = {key: run.get(key) for key in ('seconds', 'peak_db', 'rms_db', 'clipped_samples', 'laps', 'difficulty', 'mode') if key in run}
    document = {'engine': 'Defold 1.14.1 debug, Bullet scene, Iron Chorus, 3 laps, AI drivers, wave device (audio-smoke)', 'tool': 'tools/audio_pipeline/slide_race.py record-air', 'race': result}
    Path(args.out).write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


def record(args):
    result = parse(Path(args.log).read_text(errors='replace'))
    run = json.loads(Path(args.run).read_text()) if args.run and Path(args.run).exists() else {}
    result['playback'] = {key: run.get(key) for key in ('seconds', 'peak_db', 'rms_db', 'clipped_samples', 'laps', 'difficulty', 'mode') if key in run}
    document = {'engine': 'Defold 1.14.1 debug, Bullet scene, Iron Chorus, 3 laps, AI drivers, wave device (audio-smoke)', 'tool': 'tools/audio_pipeline/slide_race.py record', 'race': result}
    Path(args.out).write_text(json.dumps(document, indent=1, sort_keys=True) + '\n')
    print(json.dumps(result, indent=1, sort_keys=True))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ('record', 'record-air'):
        rec = sub.add_parser(name)
        rec.add_argument('--log', required=True)
        rec.add_argument('--run')
        rec.add_argument('--out', required=True)
    args = parser.parse_args(argv)
    return {'record': record, 'record-air': record_air}[args.command](args)


if __name__ == '__main__':
    sys.exit(main())
