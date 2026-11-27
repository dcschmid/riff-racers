#!/usr/bin/env python3
"""S4-31: the audio of the finish, the podium and the finale as the real engine played it.

  presentation_evidence.py flows DIR                      the logs of the existing UI probes (tools/validation/finish_call_probe.py, demo_finale_probe.py, results_standings_probe.py), run with
                                                          RIFF_EXTRA_CONFIG=racing.audio_state=1: which music and which stinger played at which screen, and at which moment of the show
  presentation_evidence.py script DIR                     one capture of the coordinator's presentation script (world_mix.py capture --mode music --tail 32 --set racing.audio_music_only=1
                                                          --set racing.music_script=...): the stingers against the recording
  presentation_evidence.py fixture --flows NAME=DIR ... --script NAME=DIR ... --out FILE

Lines (dev recorder `racing.audio_state=1`): MUSIC_CUE <wall>,<cue>,mode=,scene=  (the cue that plays changed), MUSIC_STING <wall>,<event>,<name>,<detail>,mode=,scene=  (queued, start, end, dropped and why),
SHELL_MOMENT / SHOW_MOMENT (the screens' own moments on their show clock, `racing.menu_probe=1`), SHELL_STATE, SHELL_MUSIC_HOOK, MUSIC_SCRIPT.
"""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kweight  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def parse(text):
    out = {'cues': [], 'stings': [], 'moments': [], 'states': [], 'hooks': [], 'script': []}
    for line in text.splitlines():
        m = re.search(r'MUSIC_CUE (\d+\.\d+),(\w+),mode=(\w+),scene=(\w+)', line)
        if m:
            out['cues'].append({'wall': float(m[1]), 'cue': m[2], 'mode': m[3], 'scene': m[4]})
        m = re.search(r'MUSIC_STING (\d+\.\d+),(\w+),(\w+),([^,]*),mode=(\w+),scene=(\w+)', line)
        if m:
            out['stings'].append({'wall': float(m[1]), 'event': m[2], 'name': m[3], 'detail': m[4], 'mode': m[5], 'scene': m[6]})
        m = re.search(r'(SHELL|SHOW)_MOMENT (\w+) scene=([\d.]+)(.*)', line)
        if m:
            out['moments'].append({'name': m[2], 'scene_s': float(m[3]), 'rest': m[4].strip()})
        m = re.search(r'SHELL_STATE (\w+)', line)
        if m:
            out['states'].append(m[1])
        m = re.search(r'SHELL_MUSIC_HOOK menu (\w+)', line)
        if m:
            out['hooks'].append(m[1])
        m = re.search(r'MUSIC_SCRIPT (\d+\.\d+),(\w+),([\d.]+)', line)
        if m:
            out['script'].append({'wall': float(m[1]), 'action': m[2], 'clock': float(m[3])})
    return out


def sting_summary(p):
    """The stinger events of a run: how many started, in which order, what was dropped and why, and the lag between the hook (queued) and the start."""
    started = [s for s in p['stings'] if s['event'] == 'start' and s['detail'] == 'true']
    queued = [s for s in p['stings'] if s['event'] == 'queued']
    ended = [s for s in p['stings'] if s['event'] == 'end']
    dropped = [{'name': s['name'], 'why': s['detail']} for s in p['stings'] if s['event'] == 'dropped']
    lags = []
    for st in started:                                # the lag of every stinger that was heard: from its hook (queued) to its start
        q = max((x for x in queued if x['name'] == st['name'] and x['wall'] <= st['wall']), key=lambda x: x['wall'], default=None)
        if q:
            lags.append({'name': st['name'], 'lag_s': round(st['wall'] - q['wall'], 3)})
    return {'queued': [q['name'] for q in queued], 'started': len(started), 'ended': len(ended), 'dropped': dropped, 'queued_to_start_s': lags,
            'modes': sorted({(s['mode'], s['scene']) for s in queued})}


def flows(folder):
    folder = Path(folder)
    out = {}
    for log in sorted(folder.glob('*.log')):
        p = parse(log.read_text(errors='replace'))
        cues = [c['cue'] for c in p['cues']]
        first = p['cues'][0]['wall'] if p['cues'] else None
        entry = {'states': p['states'], 'hooks': p['hooks'], 'cues': cues, 'moments': p['moments'], 'stingers': sting_summary(p)}
        if first is not None:
            entry['first_cue_to_first_queued_s'] = next((round(s['wall'] - first, 2) for s in p['stings'] if s['event'] == 'queued'), None)
        out[log.stem] = entry
    return out


def lines(log, tag):
    for line in log.splitlines():
        if (' ' + tag + ' ') in line:
            yield line.split(tag + ' ', 1)[1].strip()


def script(folder):
    import soundfile as sf
    folder = Path(folder)
    meta = json.loads((folder / 'capture.json').read_text())
    log = (folder / 'engine.log').read_text(errors='replace')
    p = parse(log)
    x, rate = sf.read(str(folder / 'output.wav'))
    mono = x.mean(axis=1) if x.ndim > 1 else x
    kp = kweight.power(x, rate)
    t0 = meta['ended'] - len(mono) / rate
    out = {'track': meta['track'], 'finished': meta['finished'], 'script_errors': sum(1 for l in log.splitlines() if 'ERROR:SCRIPT' in l),
           'music_voices_peak': max([int(m[1]) for m in re.finditer(r'peak_music=(\d+)', log)] or [0]), 'recorded_s': round(len(mono) / rate, 1)}
    out['cues'] = [{'cue': c['cue'], 'scene': c['scene'], 'mode': c['mode'], 'rec_s': round(c['wall'] - t0, 2)} for c in p['cues']]
    out['script'] = [{'action': s['action'], 'rec_s': round(s['wall'] - t0, 2)} for s in p['script']]
    out['stingers'] = sting_summary(p)
    # every stinger voice: from its start to its end in the recording; the level of the recording in it against the 3 s before it, the sample peak
    voices = []
    for s in p['stings']:
        if s['event'] == 'start' and s['detail'] == 'true':
            end = next((e for e in p['stings'] if e['event'] == 'end' and e['name'] == s['name'] + '_sting' and e['wall'] >= s['wall']), None)       # the end event names the cue (victory_sting), the start the hook (victory)
            a = s['wall'] - t0
            b = (end['wall'] - t0) if end else a + 4
            pre = kweight.lufs(kp[int(max(0, a - 3) * rate):int(a * rate)])
            during = kweight.lufs(kp[int(a * rate):int(b * rate)])
            peak = float(np.max(np.abs(mono[int(a * rate):int(b * rate)])))
            voices.append({'name': s['name'], 'start_s': round(a, 2), 'length_s': round(b - a, 2), 'before_lufs': round(pre, 1), 'during_lufs': round(during, 1), 'peak_dbfs': round(20 * math.log10(peak + 1e-9), 1)})
    out['voices'] = voices
    # no click where a stinger is released: the biggest change of the level between two 10 ms windows, as a share of the level, around every release (a cue change that ends a stinger)
    h = int(.01 * rate)
    def share(a, length):
        seg = mono[int(max(0, a) * rate):int((a + length) * rate)]
        lv = np.array([math.sqrt(float(np.mean(seg[i:i + h] ** 2))) for i in range(0, len(seg) - h, h)])
        ref = math.sqrt(float(np.mean(mono[int(max(0, a - .5) * rate):int(max(.1, a) * rate)] ** 2))) or 1.0
        return float(np.max(np.abs(np.diff(lv))) / ref) if len(lv) > 1 else None
    out['releases'] = []
    for v in voices:
        end = v['start_s'] + v['length_s']
        natural = next((e for e in p['stings'] if e['event'] == 'end' and abs((e['wall'] - t0) - end) < .05), None)
        out['releases'].append({'name': v['name'], 'ended_at_s': round(end, 2), 'of_its_length': round(v['length_s'], 2), 'step_share': None if share(end - .3, .6) is None else round(share(end - .3, .6), 2)})
    return out


def cheer(a_dir, b_dir):
    """The crowd of the podium in the real mix (effects ON): the same presentation script recorded without (A) and with (B) the step `cheer`; both have the victory stinger at the same moment, so the difference of
    the K-weighted level of B and A in the seconds after the cheer is what the crowd adds to the mix. The two recordings are lined up on the first 25 s (the same race music from the same start)."""
    import soundfile as sf
    import chase_evidence as ce
    a_dir, b_dir = Path(a_dir), Path(b_dir)
    xa, ra = sf.read(str(a_dir / 'output.wav'))
    xb, rb = sf.read(str(b_dir / 'output.wav'))
    ba, _ = ce.blocks(xa, ra)
    bb, _ = ce.blocks(xb, rb)
    meta_b = json.loads((b_dir / 'capture.json').read_text())
    meta_a = json.loads((a_dir / 'capture.json').read_text())
    log_a = (a_dir / 'engine.log').read_text(errors='replace')
    log_b = (b_dir / 'engine.log').read_text(errors='replace')
    t_rec0 = meta_b['ended'] - len(xb) / rb
    t_rec0_a = meta_a['ended'] - len(xa) / ra

    def step_wall(log, action):
        return next(float(l.split(',')[0]) for l in lines(log, 'MUSIC_SCRIPT') if l.split(',')[1] == action)
    # the two runs are lined up on their own `podium` step: from there the same podium music plays from its own start in both (the race before it is not frame-exact between two runs)
    lag = int(round(((step_wall(log_a, 'podium') - t_rec0_a) - (step_wall(log_b, 'podium') - t_rec0)) / 0.01))      # A's block i + lag is B's block i
    corr = None
    when = step_wall(log_b, 'cheer') - t_rec0
    k = int(round(ce.WIN / 0.01))
    def level(b10, start):
        return -0.691 + 10 * math.log10(float(np.mean(b10[start:start + k])) + 1e-12) if 0 <= start and start + k <= len(b10) else float('nan')
    rows = []
    for dt in np.arange(-1.0, 6.0, 0.2):
        i = int((when + dt) / 0.01)
        rows.append((round(float(dt), 1), level(bb, i), level(ba, i + lag)))
    diffs = [(dt, lb - la) for dt, lb, la in rows]
    during = [d for dt, d in diffs if 0.4 <= dt <= 3.0]
    before = [d for dt, d in diffs if -1.0 <= dt <= -0.4]          # (a window is 400 ms long: from -0.4 s on it already holds the first samples of the cheer)
    return {'aligned_on': 'the script step podium of each run', 'cheer_at_rec_s': round(when, 2), 'bed_before_lufs': round(float(np.nanmean([lb for dt, lb, la in rows if -1.0 <= dt <= -0.4])), 1),
            'with_cheer_lufs': round(float(np.nanmean([lb for dt, lb, la in rows if 0.4 <= dt <= 3.0])), 1), 'without_cheer_lufs': round(float(np.nanmean([la for dt, lb, la in rows if 0.4 <= dt <= 3.0])), 1),
            'cheer_adds_db': {'median': round(float(np.median(during)), 1), 'min': round(float(np.min(during)), 1), 'max': round(float(np.max(during)), 1)},
            'noise_before_db': round(float(np.max(np.abs(before))), 1), 'curve_db': [[dt, round(d, 1)] for dt, d in diffs]}


def coop(path):
    """The verdict lines of tools/audio_pipeline/coop_rewind_probe.py."""
    text = Path(path).read_text()
    states = re.search(r'COOP_REWIND_AUDIO states=(\S+)', text)
    cues = re.search(r'COOP_REWIND_AUDIO cues=(\S+)', text)
    result = re.search(r'COOP_REWIND_AUDIO result=(\w+)', text)
    return {'states': states[1].split(',') if states else [], 'cues': cues[1].split(',') if cues else [], 'result': result[1] if result else None}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    f = sub.add_parser('flows')
    f.add_argument('folder')
    s = sub.add_parser('script')
    s.add_argument('folder')
    fx = sub.add_parser('fixture')
    fx.add_argument('--flows', action='append', default=[])
    fx.add_argument('--script', action='append', default=[])
    fx.add_argument('--cheer', default=None, help='A_DIR:B_DIR of the podium cheer pair')
    fx.add_argument('--coop', default=None, help='the output of coop_rewind_probe.py')
    fx.add_argument('--out', required=True)
    args = ap.parse_args(argv)
    if args.cmd == 'flows':
        print(json.dumps(flows(args.folder), indent=1, sort_keys=True))
    elif args.cmd == 'script':
        print(json.dumps(script(args.folder), indent=1, sort_keys=True))
    else:
        doc = {'schema': 'rr-presentation-audio-engine/1', 'engine': 'Defold 1.14.1 (debug)', 'flows': {}, 'script': {}}
        for spec in args.flows:
            name, _, folder = spec.partition('=')
            doc['flows'][name] = flows(folder)
        for spec in args.script:
            name, _, folder = spec.partition('=')
            doc['script'][name] = script(folder)
        if args.coop:
            doc['coop_rewind'] = coop(args.coop)
        if args.cheer:
            doc['cheer'] = cheer(*args.cheer.split(':'))
        Path(args.out).write_text(json.dumps(doc, indent=1, sort_keys=True) + '\n')
        print('wrote', args.out)
    return 0


if __name__ == '__main__':
    sys.exit(main())
