#!/usr/bin/env python3
"""S4-22: the evidence of the Iron Chorus arena (one crowd loop per zone, a crowd that answers the swell), read from the real engine's logs and recordings (tools/audio_pipeline/world_mix.py capture).

  arena_evidence.py fixture --run NAME=DIR ... --out FILE      the analyses of several captures plus what only the log says, in one json (tests/fixtures/arena_engine_1_14_1.json)

What the log says that the recording cannot:
  crowd_loops   per zone, how many crowd loops ran at the same time in every second after the fade had settled (AUDIO_BED rows): the "double permanent crowd loop" was two in six of the eight zones
  lifts         per event of the swell (start, pass, last lap, flag) the crowd layer's target and gain in the seconds around it, and the zone the player was in
  restart       for the restart-from-the-pause-menu run (game/main/voice_probe.lua, mode `restart`): the voices in the registry before every retry, and the counts after every restart
"""
import argparse
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402

CROWD_LAYER = 'crowd_stage'


def crowd_loops(log):
    """zone -> {number of crowd loops running at once: seconds}, over the rows after `wm.SETTLE_S` of every stay in a zone (the fade is over by then)."""
    runs = []
    for r in wm.parse_beds(log):
        if runs and runs[-1][0] == r['zone'] and r['epoch'] - runs[-1][1][-1]['epoch'] < 3:
            runs[-1][1].append(r)
        else:
            runs.append((r['zone'], [r]))
    count = collections.defaultdict(collections.Counter)
    for zone, rows in runs:
        for r in rows:
            if r['epoch'] - rows[0]['epoch'] < wm.SETTLE_S:
                continue
            n = sum(1 for sid, (_, gain, running) in r['layers'].items() if sid.startswith('crowd') and running and gain > .05)
            n += sum(1 for sid, _, running in r['emitters'] if sid.startswith('crowd') and running)
            count[zone][n] += 1
    return {z: {str(n): c for n, c in sorted(counter.items())} for z, counter in sorted(count.items())}


def lifts(log):
    """One row per event of the swell: the crowd layer's target (the zone's level, lifted by the swell where the profile asks for it) and the gain the fade reached, from one second before the rise to six after."""
    beds = wm.parse_beds(log)
    out = []
    for e in wm.swell_events(wm.parse_cheer(log), wm.race_edges(log)):
        rows = [b for b in beds if -1 <= b['epoch'] - e['start_epoch'] <= 6]
        target = [b['layers'][CROWD_LAYER][0] for b in rows if CROWD_LAYER in b['layers']]
        gain = [b['layers'][CROWD_LAYER][1] for b in rows if CROWD_LAYER in b['layers']]
        out.append({'kind': e['kind'], 'race_s': round(e['race'], 1), 'peak': round(e['peak'], 3), 'zones': sorted({b['zone'] for b in rows}),
                    'target': [round(min(target), 3), round(max(target), 3)] if target else None, 'gain': [round(min(gain), 3), round(max(gain), 3)] if gain else None})
    return out


def restart(log):
    """The restart run: per retry the crowd loops in the registry (sound -> count), the number of ambience voices and of all voices; and the measures after every restart."""
    retries, cur = [], None
    for line in log.splitlines():
        if 'RESTART retry from the pause menu' in line:
            cur = []
            retries.append(cur)
        m = re.search(r'RESTART voice before the retry: play_id=(\d+) (\S+) bank=(\S+) paused=(\S+) loop=(\S+) category=(\S+)', line)
        if m and cur is not None:
            cur.append((m[2], m[6]))
    measures = []
    for m in re.finditer(r'RESTART_MEASURE k=(\d+) session_mode=(\S+) free_instances=(\d+) registry_voices=(\d+) unmanaged_instances=(\d+) stale_callbacks=(\d+) stop_unconfirmed=(\d+) play_failures=(\d+) stop_failures=(\d+) duplicates=(\d+)', log):
        measures.append(dict(zip(('k', 'mode', 'free', 'registry', 'unmanaged', 'stale', 'unconfirmed', 'play_failures', 'stop_failures', 'duplicates'), (int(m[1]), m[2], *[int(v) for v in m.groups()[2:]]))))
    summary = re.search(r'RESTART_SUMMARY baseline_unmanaged=(\d+) after_1=(\d+) after_2=(\d+) after_3=(\d+) stranded=(\d+)', log)
    return {'retries': [{'crowd': dict(collections.Counter(s for s, _ in g if s.startswith('crowd'))), 'ambience_voices': sum(1 for _, c in g if c == 'ambience'), 'voices': len(g)} for g in retries],
            'measures': measures, 'stranded': int(summary[5]) if summary else None, 'pass': 'VOICE_API_PASS' in log}


def build_fixture(runs, out, before_profile=None):
    doc = {'note': 'S4-22: runs of tools/audio_pipeline/world_mix.py capture + analyze (and arena_evidence.py) on Defold 1.14.1, Iron Chorus (debug engine, Radeon 890M, seed 731, racing.audio_state=1, OpenAL Soft wave backend). '
                   'before_* = the profile of HEAD 0ca6675 (global crowd_distant under the zones crowd_stage, no reaction), after_* = the profile of S4-22. *_bed = racing.audio_bed_only=1 (only the ambience is audible, one flying lap); '
                   '*_lap = one kart, two laps; *_race = the project\'s full race (twelve karts, three laps, the AI drives the player, music off); *_racebed = the same race with only the ambience audible; *_racemusic = the same race with '
                   'its soundtrack (racing.test_music=1); *_restart = three restarts from the pause menu (voice_probe.lua).', 'runs': {}}
    for spec in runs:
        name, folder = spec.split('=', 1)
        folder = Path(folder)
        report = json.loads((folder / 'analysis.json').read_text()) if (folder / 'analysis.json').exists() else {}
        log = (folder / 'engine.log').read_text(errors='replace')
        report['crowd_loops'] = crowd_loops(log)
        report['lifts'] = lifts(log)
        if 'restart' in name:
            report['restart'] = restart(log)
        doc['runs'][name] = report
    if before_profile:
        doc['before_profile'] = json.loads(Path(before_profile).read_text())
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('fixture')
    f.add_argument('--run', action='append', required=True, help='NAME=DIR of a capture that was analysed (world_mix.py analyze; a restart run needs no analysis)')
    f.add_argument('--before-profile', default=None, help='the world profile the before-runs were recorded with (git show HEAD:game/content/audio/worlds/iron_chorus.json)')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    doc = build_fixture(args.run, args.out, args.before_profile)
    print('%d runs -> %s' % (len(doc['runs']), args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
