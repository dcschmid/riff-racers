#!/usr/bin/env python3
"""S4-38: the listening protocol - the stimuli, the conditions and the answer sheet of the REAL listening test, which only the owner can do.

A meter measures; it does not hear (docs/engineering/audio-sprint-4/audio-captures/README.md). This tool turns recordings that went through the real route (route.py, `world_mix.py capture --route pulse`) into a
small set of listening excerpts, writes down under which conditions they are to be heard, and keeps the owner's answers apart from every measured number: every rating field is marked SUBJECTIVE and stays
empty until the owner fills it; `summary` refuses to turn an empty field into a statement.

    listening_protocol.py build --field DIR --race DIR [--out DIR]   cut the stimuli (FLAC, 24 bit, 48 kHz, 20 ms edge fades, no normalisation, no processing) + manifest + answer sheet
    listening_protocol.py play ID [--device SINK] [--dry]            play one stimulus with paplay (default sink unless --device); NEVER called by a test or a probe, only the owner starts it
    listening_protocol.py summary ANSWERS.json                       the owner's answers as numbers; unanswered fields are listed as unanswered, nothing is derived
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile as sf

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kweight  # noqa: E402

RATE = 48000
EDGE_S = 0.020
BOOT_S = 10.0
SCALE = '1 = bad .. 5 = very good (SUBJECTIVE: the owner rates, nothing here is measured)'
QUESTIONS = (
    ('balance', 'Balance: music, engines, effects and crowd stand in a good relation (nothing buried, nothing sticking out)'),
    ('clarity', 'Clarity: the cues that matter (flag, collision, final lap) are easy to recognise'),
    ('harshness', 'Comfort: nothing is harsh, shrill or tiring (5 = completely comfortable)'),
    ('transitions', 'Transitions: music changes and loop points sound natural (5 = I do not notice them)'),
)
OBSERVATIONS = (('click_or_crackle', 'Did you hear a click, crackle or dropout that does not belong to the game? (yes/no, with the time)'),)
CONDITIONS = (
    {'id': 'C1', 'name': 'headphones', 'how': 'wear your usual headphones, system volume fixed once with LT-00 and not changed afterwards', 'stimuli': ['LT-00', 'LT-01', 'LT-02', 'LT-03', 'LT-04']},
    {'id': 'C2', 'name': 'laptop speakers', 'how': 'the built-in speakers (the machine default): set the volume again with LT-00 so that the 1 kHz tone is comfortable, then do not change it',
     'stimuli': ['LT-00', 'LT-01', 'LT-03', 'LT-04']},
    {'id': 'C3', 'name': 'mono', 'how': 'headphones or speakers, LT-05 is the mono fold-down of LT-03: compare it with LT-03 (is something missing, hollow or suddenly quiet?)', 'stimuli': ['LT-03', 'LT-05']},
    {'id': 'C4', 'name': 'longer session', 'how': 'LT-07 is one whole race with music (about 5 min): listen to it twice in a row (10 min) and note when, if ever, you want to turn it down', 'stimuli': ['LT-07']})


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def tone(seconds, left_db, right_db, hz=1000.0):
    t = np.arange(int(seconds * RATE)) / RATE
    s = np.sin(2 * np.pi * hz * t)
    return np.stack([s * 10 ** (left_db / 20), s * 10 ** (right_db / 20)], axis=1)


def level_reference():
    """LT-00: 1 kHz at -20 dBFS on both channels (5 s), then left only (3 s), then right only (3 s): sets the volume once and proves that left is left."""
    gap = np.zeros((int(.5 * RATE), 2))
    return np.concatenate([tone(5, -20, -20), gap, tone(3, -20, -120), gap, tone(3, -120, -20)])


def loudest_window(x, rate, seconds):
    """Start (s) of the window of `seconds` with the highest K-weighted loudness."""
    p = kweight.power(x, rate)
    n = int(seconds * rate)
    hop = int(rate)
    best, at = -1e9, 0
    for i in range(0, max(1, len(p) - n), hop):
        v = float(p[i:i + n].mean())
        if v > best:
            best, at = v, i
    return at / rate


def quietest_window(x, rate, seconds, floor_db=-45.0, after=BOOT_S):
    """Start (s) of the quietest window of `seconds` after the first `after` seconds (the engine booting is not a stimulus) whose K-weighted loudness is still above `floor_db`, or None."""
    p = kweight.power(x, rate)
    n = int(seconds * rate)
    hop = int(rate)
    best, at = 1e9, None
    for i in range(int(after * rate), max(int(after * rate) + 1, len(p) - n), hop):
        v = kweight.lufs(p[i:i + n])
        if v > floor_db and v < best:
            best, at = v, i
    return None if at is None else at / rate


def first_sound(x, rate, threshold_db=-50.0):
    idx = np.flatnonzero(np.abs(x).max(axis=1) > 10 ** (threshold_db / 20))
    return float(idx[0]) / rate if len(idx) else 0.0


def largest_step(x, rate, after=BOOT_S):
    """Time (s) of the largest change of the momentary loudness over 0.5 s after the first `after` seconds (a music transition, a flag, ...): the centre of the transition excerpt. The boot burst of the
    engine (a short click at the device open, then seconds of nothing) is the largest step of every recording and not what is meant."""
    p = kweight.power(x, rate)
    n, hop = int(.4 * rate), int(.1 * rate)
    m = np.array([kweight.lufs(p[i:i + n]) for i in range(0, len(p) - n, hop)])
    step = 5
    d = np.where((m[step:] > -50) & (m[:-step] > -50), m[step:] - m[:-step], 0.0)
    d[:int(after * 10)] = 0.0
    return float(np.argmax(np.abs(d)) + step) * .1 + .2


def cut(x, rate, start, seconds):
    a = max(0, int(start * rate))
    y = x[a:a + int(seconds * rate)].copy()
    n = int(EDGE_S * rate)
    ramp = np.linspace(0.0, 1.0, n)[:, None]
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    return y


def build(field_dir, race_dir, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    fx, fr = sf.read(str(Path(field_dir) / 'output.wav'), dtype='float64', always_2d=True)
    rx, rr = sf.read(str(Path(race_dir) / 'output.wav'), dtype='float64', always_2d=True)
    start = first_sound(fx, fr)
    loud = loudest_window(fx, fr, 20.0)
    quiet = quietest_window(fx, fr, 20.0)
    step = largest_step(fx, fr)
    plan = [('LT-00', 'level reference and channel check (1 kHz, -20 dBFS: both, left, right)', level_reference(), RATE, None, None, 'synthetic test signal, not from the game'),
            ('LT-01', 'race start: the first 25 s with sound', cut(fx, fr, start, 25.0), fr, 'field', start, 25.0),
            ('LT-02', 'largest loudness step of the field race after the start (music change, flag, ...), 20 s around it', cut(fx, fr, max(0.0, step - 10.0), 20.0), fr, 'field', max(0.0, step - 10.0), 20.0),
            ('LT-03', 'loudest 20 s of the field race (everything at once)', cut(fx, fr, loud, 20.0), fr, 'field', loud, 20.0)]
    if quiet is not None:
        plan.append(('LT-04', 'quietest 20 s of the race after the start (the least going on)', cut(fx, fr, quiet, 20.0), fr, 'field', quiet, 20.0))
    mono = cut(fx, fr, loud, 20.0).mean(axis=1, keepdims=True).repeat(2, axis=1)
    plan.append(('LT-05', 'mono fold-down (L+R)/2 of LT-03, on both channels', mono, fr, 'field', loud, 20.0))
    first = first_sound(rx, rr)
    plan.append(('LT-07', 'one whole race with music (3 laps, twelve karts), from the first sound to the end', rx[int(first * rr):], rr, 'race', first, len(rx) / rr - first))
    manifest = {'schema': 'rr-listening-stimuli/1', 'format': 'FLAC 24 bit, 48 kHz, stereo', 'processing': '20 ms edge fades on cut excerpts; no normalisation, no EQ, no limiter; LT-05 is (L+R)/2', 'stimuli': []}
    sources = {'field': Path(field_dir), 'race': Path(race_dir)}
    for sid, text, data, rate, source, start_s, seconds in plan:
        path = out / ('%s.flac' % sid)
        sf.write(str(path), data, int(rate), subtype='PCM_24')
        entry = {'id': sid, 'what': text, 'file': path.name, 'sha256': sha256(path), 'seconds': round(len(data) / rate, 1), 'sample_peak_dbfs': round(float(20 * np.log10(max(np.abs(data).max(), 1e-9))), 1)}
        if source in sources:
            entry['source'] = {'capture': sources[source].name, 'output_wav_sha256': sha256(sources[source] / 'output.wav'), 'start_s': round(float(start_s), 1)}
        manifest['stimuli'].append(entry)
    (out / 'stimuli-manifest.json').write_text(json.dumps(manifest, indent=1))
    return manifest


def answer_sheet(manifest):
    """The empty sheet the owner fills: every rating is SUBJECTIVE and starts as null."""
    sheet = {'schema': 'rr-listening-answers/1', 'note': 'SUBJECTIVE: filled in by the owner while listening. null = not rated. Nothing here is measured, and no tool fills a null.', 'scale': SCALE, 'date': None, 'listener': 'owner',
             'devices': {'headphones': None, 'speakers': None}, 'system_volume_after_LT00': None, 'conditions': []}
    ids = {s['id'] for s in manifest['stimuli']}
    for c in CONDITIONS:
        cond = {'id': c['id'], 'name': c['name'], 'how': c['how'], 'ratings': []}
        for sid in c['stimuli']:
            if sid not in ids or sid == 'LT-00':
                continue
            row = {'stimulus': sid, 'kind': 'SUBJECTIVE', 'comment': None}
            row.update({key: None for key, _ in QUESTIONS})
            row.update({key: None for key, _ in OBSERVATIONS})
            cond['ratings'].append(row)
        sheet['conditions'].append(cond)
    return sheet


def summary(sheet):
    """The owner's numbers: per condition and question the ratings given, the count of unanswered fields. Nothing is computed from a null."""
    out = {'conditions': {}, 'unanswered': 0, 'answered': 0}
    for cond in sheet.get('conditions', []):
        per = {}
        for row in cond.get('ratings', []):
            for key, _ in QUESTIONS:
                v = row.get(key)
                if v is None:
                    out['unanswered'] += 1
                    continue
                if not isinstance(v, (int, float)) or not 1 <= v <= 5:
                    raise ValueError('%s %s %s: a rating is 1..5, not %r' % (cond['id'], row['stimulus'], key, v))
                out['answered'] += 1
                per.setdefault(key, []).append(v)
            if row.get(OBSERVATIONS[0][0]) is None:
                out['unanswered'] += 1
            else:
                out['answered'] += 1
        out['conditions'][cond['id']] = {k: {'n': len(v), 'min': min(v), 'median': float(np.median(v)), 'max': max(v)} for k, v in per.items()}
    out['complete'] = out['unanswered'] == 0
    return out


def markdown(manifest):
    lines = ['# Listening protocol (S4-38)', '', 'Everything on this page that is a RATING is **SUBJECTIVE** and belongs to the owner: no tool and no model has heard these stimuli. The recordings behind them went through the real route (OpenAL Soft -> PipeWire/Pulse -> an isolated virtual sink); the numbers about them are in `route-log.csv` and `captures.json`.', '',
             '## Before you start', '',
             '1. `build/s438/listening/` holds the stimuli (rebuild: `listening_protocol.py build --field build/s438/field_pulse --race build/s438/race_pulse`). Nothing plays by itself.',
             '2. Play one with `.cache/ui-qa/bin/python tools/audio_pipeline/listening_protocol.py play LT-01` (default output) or any player. `--device NAME` plays to another sink; `--dry` prints the command.',
             '3. Set the volume ONCE with LT-00 (1 kHz): comfortable, not loud. Left must come from the left, right from the right (3 s each after the first tone). Do not change the volume afterwards.',
             '4. Fill the answer sheet `listening-answers.json` (copy of `listening-answers.template.json`): ' + SCALE + '.', '', '## Stimuli', '', '| id | what | seconds | sample peak dBFS |', '|---|---|---|---|']
    for s in manifest['stimuli']:
        lines.append('| %s | %s | %s | %s |' % (s['id'], s['what'], s['seconds'], s['sample_peak_dbfs']))
    lines += ['', '## Conditions', '']
    for c in CONDITIONS:
        lines.append('* **%s %s** - %s. Stimuli: %s.' % (c['id'], c['name'], c['how'], ', '.join(c['stimuli'])))
    lines += ['', '## Questions per stimulus (1-5, SUBJECTIVE)', '']
    lines += ['* `%s` - %s' % q for q in QUESTIONS] + ['* `%s` - %s' % q for q in OBSERVATIONS]
    lines += ['', '## What a result may and may not say', '',
              '* A rating applies to THIS machine, THIS headphone or speaker and THIS volume; it is not a statement about other hardware.',
              '* The technical numbers of the same recordings (peaks, jumps, mono loss, holes) are measured in `captures.json`; they do not replace a rating and a rating does not replace them.',
              '* An empty field means "not heard", never "fine". `listening_protocol.py summary` lists the unanswered fields.', '']
    return '\n'.join(lines)


def play(stimulus, directory, device=None, dry=False):
    path = Path(directory) / ('%s.flac' % stimulus)
    if not path.is_file():
        raise SystemExit('no such stimulus: %s (run `build` first)' % path)
    cmd = ['paplay'] + (['--device=' + device] if device else []) + [str(path)]
    if dry:
        print(' '.join(cmd))
        return 0
    return subprocess.call(cmd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[1])
    sub = parser.add_subparsers(dest='cmd', required=True)
    b = sub.add_parser('build')
    b.add_argument('--field', required=True)
    b.add_argument('--race', required=True)
    b.add_argument('--out', default='build/s438/listening')
    b.add_argument('--docs', default=None, help='also write listening-protocol.md and listening-answers.template.json here')
    p = sub.add_parser('play')
    p.add_argument('id')
    p.add_argument('--device')
    p.add_argument('--dir', default='build/s438/listening')
    p.add_argument('--dry', action='store_true')
    s = sub.add_parser('summary')
    s.add_argument('answers')
    args = parser.parse_args(argv)
    if args.cmd == 'build':
        manifest = build(args.field, args.race, args.out)
        if args.docs:
            docs = Path(args.docs)
            docs.mkdir(parents=True, exist_ok=True)
            (docs / 'listening-protocol.md').write_text(markdown(manifest))
            (docs / 'listening-answers.template.json').write_text(json.dumps(answer_sheet(manifest), indent=1))
            (docs / 'stimuli-manifest.json').write_text(json.dumps(manifest, indent=1))
        print('%d stimuli in %s' % (len(manifest['stimuli']), args.out))
        return 0
    if args.cmd == 'play':
        return play(args.id, args.dir, args.device, args.dry)
    print(json.dumps(summary(json.loads(Path(args.answers).read_text())), indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
