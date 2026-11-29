#!/usr/bin/env python3
"""S4-27: the evidence of the crowd's answer (game/core/audio/crowd.lua), read from the real engine's logs and recordings (tools/audio_pipeline/world_mix.py capture --mode race).

  crowd_evidence.py report --after DIR [--before DIR]      one track: the race's own edges against the crowd module's events, the voices, and (with a `before` run of the same build and seed with
                                                           `racing.audio_crowd=0`) what the recording gains at every edge
  crowd_evidence.py fixture --track T=AFTER:BEFORE ... --out FILE   the reports of several tracks in one json (tests/fixtures/crowd_engine_1_14_1.json)

What the log says that the recording cannot (dev recorder, racing.audio_state=1):
  AUDIO_CROWD         one line per event the module saw: wall clock, race clock, kind, driver, sound, level it played at, distance to the listener, outcome, the art zone, crowd voices at that moment
  AUDIO_CROWD_COUNTS  the counts of the run (events by kind, played, held, merged, far, refused, silent, the peak of the swells and of all crowd voices)
  RR_EV               the race's own edges: the phase `racing` (the start), a lap of driver 1 (the last lap and the flag): the same states the module reads, named by the game itself

What the recording says: the loudness of the mix in the three seconds after every edge, with the crowd's answer and without it (the same build, the same seed: the two runs agree on the edges' times to 0.1 s).
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import world_mix as wm  # noqa: E402

KINDS = ('go', 'final_lap', 'finish')
BEFORE_WINDOW = (-3.0, 2.8)          # seconds relative to the edge: start offset and length of the window before it
AFTER_WINDOW = (0.2, 3.0)            # ... and of the window after it (the swells are 3.2 to 4 s long)


def parse_crowd(log):
    rows = []
    for line in log.splitlines():
        m = re.search(r'AUDIO_CROWD (\d+\.\d+),(\d+\.\d+),(\w+),(\d+),(\w+),(\d+\.\d+),(\d+\.\d+),(\w+),(\w+),(\d+)$', line)
        if m:
            rows.append({'epoch': float(m[1]), 'race': float(m[2]), 'kind': m[3], 'driver': int(m[4]), 'sound': m[5], 'gain': float(m[6]), 'distance': float(m[7]), 'outcome': m[8], 'zone': m[9], 'voices': int(m[10])})
    return rows


def parse_counts(log):
    last = None
    for line in log.splitlines():
        if 'AUDIO_CROWD_COUNTS' in line:
            last = line
    if not last:
        return None
    return {k: int(v) for k, v in re.findall(r'(\w+)=(\d+)', last.split('AUDIO_CROWD_COUNTS', 1)[1])}


def load(folder):
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    return folder, meta, log


def recording(folder, meta):
    import soundfile as sf
    info = sf.info(str(folder / 'output.wav'))
    x, rate = sf.read(str(folder / 'output.wav'))
    return x, rate, meta['ended'] - info.duration


def window(folder, x, rate, t_rec0, epoch, spec):
    start, length = epoch + spec[0] - t_rec0, spec[1]
    lufs, tp = wm.window_loudness(folder / 'output.wav', start, length)
    stats = wm.window_stats(x, rate, start, length)
    return {'lufs': lufs, 'true_peak': tp, 'bands_db': stats['bands_db'] if stats else None}


def edge_windows(folder, meta, log):
    """The loudness of the mix before and after every edge of the race (the game's own RR_EV lines), by the recording's own clock."""
    x, rate, t0 = recording(folder, meta)
    out = {}
    for kind, epoch in wm.race_edges(log).items():
        out[kind] = {'epoch': epoch, 'before': window(folder, x, rate, t0, epoch, BEFORE_WINDOW), 'after': window(folder, x, rate, t0, epoch, AFTER_WINDOW)}
    return out


def audio_ms(log):
    """The cost of the whole audio step of the run (session.lua: update_ms = the slowest step, mean_ms and p95_ms of all of them), from the last AUDIO_DEBUG line."""
    last = [l for l in log.splitlines() if 'AUDIO_DEBUG' in l]
    m = re.search(r'update_ms=([\d.]+) mean_ms=([\d.]+) p95_ms=([\d.]+)', last[-1]) if last else None
    return {'peak': float(m[1]), 'mean': float(m[2]), 'p95': float(m[3])} if m else None


def edge_race_times(log):
    """The race clock of the same three edges (RR_EV `t`): two runs of the same build and seed agree on these to a fraction of a second, whatever the wall clock says."""
    events = []
    for m in re.finditer(r'RR_EV (\{.*\})\s*$', log, re.M):
        try:
            events.append(json.loads(m[1]))
        except ValueError:
            continue
    total = next((e['laps_total'] for e in events if isinstance(e.get('laps_total'), int)), 3)
    out = {}
    for e in events:
        if e.get('event') == 'phase' and e.get('phase') == 'racing':
            out.setdefault('go', e['t'])
        elif e.get('event') == 'lap' and e.get('driver_id') == 1:
            if e.get('lap') == total - 1:
                out.setdefault('final_lap', e['t'])
            elif e.get('lap') == total:
                out.setdefault('finish', e['t'])
    return out


def is_crowd(sid):
    return (sid[3:] if sid.startswith('mw_') else sid).startswith('crowd')


def zone_loops(log):
    """zone -> {number of crowd loops running at once: seconds}, over the rows after `wm.SETTLE_S` of every stay in a zone (the fade is over by then); the layers and the emitters, any bank (the sounds of the
    metal_world_1 bank carry the prefix `mw_`). R8 asks for one where the zone has a crowd and none where it has not."""
    import collections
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
            n = sum(1 for sid, (_, gain, running) in r['layers'].items() if is_crowd(sid) and running and gain > .05)
            n += sum(1 for sid, _, running in r['emitters'] if is_crowd(sid) and running)
            count[zone][n] += 1
    return {z: {str(n): c for n, c in sorted(counter.items())} for z, counter in sorted(count.items())}


def report(after, before=None):
    folder, meta, log = load(after)
    rows = parse_crowd(log)
    edges = wm.race_edges(log)
    out = {'track': meta['track'], 'mode': meta['mode'], 'extra': meta.get('extra', []), 'events': rows, 'counts': parse_counts(log), 'edges_wall': {k: round(v, 3) for k, v in edges.items()}}
    # the module's events against the race's own edges: one row for each edge, none without one, close in time
    match = {}
    for kind in KINDS:
        mine = [r for r in rows if r['kind'] == kind]
        match[kind] = {'edge': kind in edges, 'events': len(mine), 'outcomes': sorted({r['outcome'] for r in mine}), 'lag_s': round(mine[0]['epoch'] - edges[kind], 3) if mine and kind in edges else None,
                       'zone': mine[0]['zone'] if mine else None, 'gain': mine[0]['gain'] if mine else None}
    out['match'] = match
    out['crowd_loops'] = zone_loops(log)
    peaks = [int(m[1]) for m in re.finditer(r'AUDIO_DEBUG .*? peak=(\d+)', log)]
    out['voices_all_peak'] = max(peaks) if peaks else None
    last = [l for l in log.splitlines() if 'AUDIO_DEBUG' in l]
    m = re.search(r'denied=(\S+) denied_top=(.*)$', last[-1]) if last else None
    out['denied'] = {'by_reason': m[1] if m else None, 'top': m[2] if m else None}
    out['script_errors'] = sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l)
    out['audio_ms'] = audio_ms(log)
    out['finished'] = meta['finished']
    out['edge_windows'] = edge_windows(folder, meta, log)
    if before:
        bfolder, bmeta, blog = load(before)
        bwin = edge_windows(bfolder, bmeta, blog)
        out['before'] = {'extra': bmeta.get('extra', []), 'finished': bmeta['finished'], 'edges_wall': {k: round(v, 3) for k, v in wm.race_edges(blog).items()}, 'edge_windows': bwin,
                         'crowd_events': len(parse_crowd(blog)), 'script_errors': sum(1 for l in blog.splitlines() if 'ERROR:SCRIPT' in l), 'audio_ms': audio_ms(blog)}
        # what the answer adds at every edge: the rise from the window before to the window after, with it, minus the same rise without it; and the bands of the window after
        gain = {}
        for kind in KINDS:
            a, b = out['edge_windows'].get(kind), bwin.get(kind)
            if not a or not b or None in (a['before']['lufs'], a['after']['lufs'], b['before']['lufs'], b['after']['lufs']):
                continue
            rise_a = a['after']['lufs'] - a['before']['lufs']
            rise_b = b['after']['lufs'] - b['before']['lufs']
            entry = {'rise_with_db': round(rise_a, 1), 'rise_without_db': round(rise_b, 1), 'added_db': round(rise_a - rise_b, 1), 'after_with': a['after']['lufs'], 'after_without': b['after']['lufs'],
                     'after_diff_db': round(a['after']['lufs'] - b['after']['lufs'], 1)}
            if a['after']['bands_db'] and b['after']['bands_db']:
                entry['band_diff_db'] = [round(p - q, 1) for p, q in zip(a['after']['bands_db'], b['after']['bands_db'])]
            gain[kind] = entry
        out['added_by_the_answer'] = gain
        mine, theirs = edge_race_times(log), edge_race_times(blog)
        out['edge_race_time_s'] = {'with': mine, 'without': theirs}
        out['edge_time_shift_s'] = {k: round(abs(mine[k] - theirs[k]), 3) for k in mine if k in theirs}
    return out


def build_fixture(tracks, out):
    doc = {'schema': 'rr-crowd-engine/1', 'engine': 'Defold 1.14.1 (debug), Vulkan Radeon 890M, OpenAL Soft wave backend', 'method': 'world_mix.py capture --mode race (twelve karts, three laps, the AI drives the player, seed 731), with and without racing.audio_crowd=0 in the same build',
           'tracks': {}}
    for spec in tracks:
        name, _, runs = spec.partition('=')
        after, _, before = runs.partition(':')
        doc['tracks'][name] = report(after, before or None)
    Path(out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
    return doc


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    r = sub.add_parser('report')
    r.add_argument('--after', required=True)
    r.add_argument('--before')
    f = sub.add_parser('fixture')
    f.add_argument('--track', action='append', required=True, help='NAME=AFTER_DIR[:BEFORE_DIR]')
    f.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'report':
        print(json.dumps(report(args.after, args.before), indent=1, sort_keys=True))
        return 0
    build_fixture(args.track, args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
