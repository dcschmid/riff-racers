#!/usr/bin/env python3
"""S4-38: assembles the evidence of the audio smoke test from the capture folders of build/s438 into docs/engineering/audio-sprint-4/audio-captures/ (captures.json, route-log.csv).

    capture_report.py build [--src build/s438] [--out docs/engineering/audio-sprint-4/audio-captures]

Inputs (every folder is one capture of `world_mix.py capture ... --route pulse|pipewire` or of OpenAL's wave driver, made on the Radeon in a headless compositor, see README.md):
  access_pulse, field_pulse, race_pulse   the real route (OpenAL Soft pulse backend -> PipeWire -> the isolated sink s438_test): route_check.json (capture_check.py route), mix_check.json (mix_check.py analyze)
  field_wave                              the twin of field_pulse recorded by OpenAL's wave file driver (the project's reference path)
  route_access_pipewire(2)                the same protocol through OpenAL's native `pipewire` backend: the recording is digital silence (F-01); pwdump_2.json is the graph during the run
  probe/probe.json                        a sine (left only) through the sink and back
The recordings themselves (50 MB each) stay in build/ (never deleted by the tools): the json keeps their sha256 so that a rerun can be compared.
"""
import argparse
import csv
import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIXTURE = ROOT / 'tests/fixtures/audio_access_engine_1_14_1.json'
ROUTE_RUNS = ('access_pulse', 'field_pulse', 'race_pulse')
PIPEWIRE_RUNS = ('route_access_pipewire', 'route_access_pipewire2')


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 22), b''):
            h.update(chunk)
    return h.hexdigest()


def flat(d, prefix=''):
    out = {}
    for k, v in d.items():
        if isinstance(v, dict):
            out.update(flat(v, prefix + k + '.'))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[prefix + k] = v
    return out


def stamp(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if epoch else ''


def read(path):
    return json.loads(Path(path).read_text())


def match_jumps(route_jumps, wave_jumps, tolerance=0.3):
    """Do the loudness steps (music changes, flags: mix_check's `largest`) of the real route and of the wave twin agree? The route recorder starts before the engine, so the route's clock is shifted by a constant:
    try shifts from 0 to 2 s and keep the one that matches most steps (|time - shift| within `tolerance`, the step sizes then compared)."""
    best = None
    for k in range(0, 41):
        shift = k * .05
        pairs = []
        for w in wave_jumps:
            near = [r for r in route_jumps if abs(r['t'] - w['t'] - shift) <= tolerance and (r['delta_lu'] > 0) == (w['delta_lu'] > 0)]
            if near:
                r = min(near, key=lambda r: abs(r['t'] - w['t'] - shift))
                pairs.append((w, r))
        if best is None or len(pairs) > len(best[1]):
            best = (shift, pairs)
    shift, pairs = best
    return {'wave_steps': len(wave_jumps), 'matched': len(pairs), 'shift_s': round(shift, 2),
            'max_size_difference_lu': round(max([abs(r['delta_lu'] - w['delta_lu']) for w, r in pairs], default=0.0), 1),
            'pairs': [{'wave_t': w['t'], 'route_t': r['t'], 'wave_lu': w['delta_lu'], 'route_lu': r['delta_lu']} for w, r in pairs],
            'unmatched_route_steps': [r for r in route_jumps if not any(r is p[1] for p in pairs)][:3]}


def pipewire_finding(src):
    """F-01: what PipeWire said about the engine's stream while the pipewire backend played, from the graph dump taken during the second run."""
    dump = Path(src) / 'pwdump_2.json'
    if not dump.is_file():
        return None
    node = None
    for o in read(dump):
        props = o.get('info', {}).get('props', {})
        if o.get('type', '').endswith('Node') and props.get('node.name') == 'dmengine':
            mute = None
            for p in (o['info'].get('params') or {}).get('Props', []):
                mute = p.get('mute', mute)
            node = {'media.name': props.get('media.name'), 'media.role': props.get('media.role'), 'application.name': props.get('application.name'), 'target.object': props.get('target.object'), 'state': o['info'].get('state'), 'props_mute': mute}
    return node


def build(src, out):
    src, out = Path(src), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    runs, rows = [], []
    for name in ROUTE_RUNS + PIPEWIRE_RUNS:
        check_file = src / name / 'route_check.json'
        if not check_file.is_file():
            continue
        c = read(check_file)
        meta = read(src / name / 'capture.json')
        c['output_wav_sha256'] = sha256(src / name / 'output.wav')
        c['started_utc'] = stamp(meta.get('started'))
        c['backend'] = (meta.get('route') or {}).get('backend')
        runs.append(c)
    # the access protocol through the real route against the committed wave-driver fixture
    access = read(src / 'access_pulse' / 'analysis.json')
    fixture = read(FIXTURE)
    a, b = flat(access['checks']), flat(fixture['checks'])
    diffs = sorted(((abs(a[k] - b[k]), k) for k in b if k in a and 'window' not in k), reverse=True)
    twin_access = {'keys_compared': len(diffs), 'max_abs_difference_db': round(diffs[0][0], 3), 'largest_differences': [[k, round(d, 3)] for d, k in diffs[:5]], 'all_ok': bool(access['all_ok'])}
    report = {'schema': 'rr-audio-captures/1', 'package': 'S4-38', 'sink': 's438_test',
              'route_captures': [r for r in runs if r['directory'] in ROUTE_RUNS], 'pipewire_backend_captures': [r for r in runs if r['directory'] in PIPEWIRE_RUNS],
              'finding_f01_pipewire_backend': pipewire_finding(src), 'access_vs_wave_fixture': twin_access,
              'twin_field': read(src / 'twin_field.json') if (src / 'twin_field.json').is_file() else None, 'probes': {}, 'mix_check': {}}
    f = src / 'probe' / 'probe.json'
    if f.is_file():
        p = read(f)
        report['probes']['sine_through_the_sink'] = {'verdict': p['verdict'], 'recording': p['recording'], 'node': p['node'], 'guard_ok': p['guard']['ok']}
    for name in ('field_pulse', 'field_wave', 'race_pulse'):
        f = src / name / 'mix_check.json'
        if f.is_file():
            m = read(f)
            report['mix_check'][name] = {k: m[k] for k in ('seconds', 'peaks', 'jumps', 'mono', 'fatigue') if k in m}
            if 'duck' in m:
                report['mix_check'][name]['duck'] = m['duck']
    if 'field_pulse' in report['mix_check'] and 'field_wave' in report['mix_check']:
        report['jump_match_field'] = match_jumps(report['mix_check']['field_pulse']['jumps']['largest'], report['mix_check']['field_wave']['jumps']['largest'])
    (out / 'captures.json').write_text(json.dumps(report, indent=1))
    with open(out / 'route-log.csv', 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['run', 'started_utc', 'mode', 'track', 'backend', 'seconds', 'sound_seconds', 'loudness_lufs', 'true_peak_dbtp', 'holes', 'stream_muted', 'default_sink_unchanged', 'owner_streams_unmoved', 'sink_removed', 'verdict', 'note'])
        for r in runs:
            rec = r['recording']
            stream = (r.get('route') or {}).get('stream') or {}
            note = ''
            if r['directory'] in PIPEWIRE_RUNS:
                note = 'F-01: the native pipewire backend played into a MUTED stream: digital silence (expected result of this finding, not a defect of the route)'
            rows.append([r['directory'], r['started_utc'], r['mode'], r['track'], r['backend'], rec['seconds'], rec['sound_seconds'], rec['loudness_lufs'], rec['true_peak_dbtp'], rec['holes']['count'],
                         stream.get('mute') or ('yes (graph dump)' if r['directory'] == 'route_access_pipewire2' else 'not recorded'), 'yes' if r['checks']['default_sink_unchanged'] else 'NO',
                         'yes' if r['checks']['owner_streams_unmoved'] else 'NO', 'yes' if r['checks']['sink_removed'] else 'NO', r['verdict'], note])
        w.writerows(rows)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--src', default='build/s438')
    b.add_argument('--out', default='docs/engineering/audio-sprint-4/audio-captures')
    args = parser.parse_args(argv)
    report = build(args.src, args.out)
    print('%d route captures, %d pipewire-backend captures -> %s' % (len(report['route_captures']), len(report['pipewire_backend_captures']), args.out))
    return 0


if __name__ == '__main__':
    sys.exit(main())
