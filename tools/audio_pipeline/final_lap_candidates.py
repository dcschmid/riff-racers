#!/usr/bin/env python3
"""S4-29 round 4: the final-lap takes that game-audio-forge made for the two tracks the first S4-29 delivery could not help (iron_chorus: no cue, machine_reign: a cue that as a whole is hardly louder than its song).

  final_lap_candidates.py measure   every take of gaf-jobs.s4-29.json: tempo and key against the race song (the S4-08 rule: tempo within 3 %, half/double time counts; key: at least six of seven scale notes shared),
                                    and for the compatible ones the S4-29 plan as if the take were the cue (entry, trim, leave, markers, simulated switch) -> music-candidates/s4-29-round4.json
  final_lap_candidates.py select    the ranking again from the stored measurements (seconds)
  final_lap_candidates.py listen    for the best take per track a listening file: the race song, then the cue as the game would play it (marker, entry, trim, equal-power cross-fade), 14 s before and 16 s after

Candidates only: nothing here touches the game (no music.json, no assets/). Building a take in is a separate step (asset_gate.py apply-music-provisional on the owner's instruction, or apply-music after his listening).
"""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import final_lap_plan as fp  # noqa: E402
import kweight  # noqa: E402
import music_candidates as mc  # noqa: E402
import music_measure as mm  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
LEDGER = ROOT / 'docs/engineering/audio-sprint-4/music-candidates'
JOBS = LEDGER / 'gaf-jobs.s4-29.json'
OUT = LEDGER / 's4-29-round4.json'
STORE = Path.home() / 'dev/github/game-audio-forge/output/riff-racers-s4/candidates/music-final-lap'
LISTEN = Path.home() / 'dev/github/game-audio-forge/output/riff-racers-s4/listening/music-2'
SCRATCH = ROOT / 'build/s429/candidates'          # build/ is scratch (untracked): the leveled copies the plan measures
TARGET_LUFS = -16.0                               # the S4-09 export: gain to about -16 LUFS at most -2 dBTP, 0.6 dB reserve for the Vorbis overshoot
PEAK_DBTP = -2.6
TRACK_OF = {'mus-final-lap-iron-chorus': 'iron_chorus', 'mus-final-lap-machine-reign': 'machine_reign'}


def jobs():
    return json.loads(JOBS.read_text())['jobs']


def take_file(job):
    folder = STORE / job['id']
    wavs = sorted(folder.glob('*.wav'))
    return wavs[0] if wavs else None


def leveled(src, dst, measured):
    """A copy of the take at the export level (-16 LUFS, at most -2.6 dBTP) and at the sample rate of the game's masters (44.1 kHz; GAF writes 48 kHz): what S4-09 would make of it. -> gain in dB."""
    gain = min(TARGET_LUFS - measured['integrated_lufs'], PEAK_DBTP - measured['true_peak_dbtp'])
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-i', str(src), '-af', 'volume=%.3fdB' % gain, '-ar', '44100', '-c:a', 'pcm_s24le', str(dst)], check=True)
    return round(gain, 2)


def dense_share(power, rate):
    hop = int(0.1 * rate)
    frames = np.array([kweight.lufs(power[a:a + hop]) for a in range(0, len(power) - hop, hop)])
    return round(float(np.mean(frames >= np.median(frames) - fp.ENTRY_DROP_DB)), 2)


def evaluate(job, base):
    path = take_file(job)
    if path is None:
        return {'id': job['id'], 'status': 'missing'}
    m = mm.measure(path, loop=False)
    cmp_, flags = mc.compare({'base_cue': job['base_cue']}, m, base)
    row = {'id': job['id'], 'take': job['take'], 'file': str(path), 'sha256': hashlib.sha256(path.read_bytes()).hexdigest(), 'bytes': path.stat().st_size, 'method': 'cover' if 'cover' in job else 'text', 'seed': job.get('seed'), 'duration_s': m['duration_s'], 'bpm': m['bpm'], 'key': m['key'], 'lufs': m['integrated_lufs'], 'true_peak': m['true_peak_dbtp'],
           'clip_fraction': m['clip_fraction'], 'ending': m['ending'], 'flags': flags, **cmp_}
    row['compatible'] = bool(cmp_['tempo_compatible'] and cmp_['key_compatible'])
    return row


def plan_of(row, music, name):
    """The S4-29 plan as if this take were the final-lap cue of `name`: the take is leveled like an export, registered as a temporary cue in a copy of the registry."""
    leveled_path = SCRATCH / (row['id'] + '.wav')
    gain = leveled(Path(row['file']), leveled_path, {'integrated_lufs': row['lufs'], 'true_peak_dbtp': row['true_peak']})
    m2 = json.loads(json.dumps(music))
    m2['cues'][row['id']] = {'asset': '/' + str(leveled_path.relative_to(ROOT)), 'loop': False, 'region': [0, row['duration_s']]}
    track = dict(m2['tracks'][name])
    track['final_lap'] = row['id']
    plan = fp.plan_track(m2, name, track)
    plan['export_gain_db'] = gain
    return plan


def simulate_new(plan, music, name, row):
    """The switch at the plan's markers with the plan's entry and trim: median and worst jump, dip, bass jump (the S4-29 simulation, 400 ms windows, K-weighted)."""
    main_x, rate = fp.load_native(fp.cue_path(music, music['tracks'][name]['continuous']))
    fin_x, _ = fp.load_native(SCRATCH / (row['id'] + '.wav'))
    rng = np.random.default_rng(731)
    places = [float(rng.choice(plan['markers'])) for _ in range(30)]
    rows = [fp.switch_metrics(*(lambda r: (r[0], rate, r[1], r[2]))(fp.render_switch(main_x, fin_x, rate, p, plan['entry_s'], plan['trim_db'], 'power'))) for p in places if 3 < p < len(main_x) / rate - 8]
    return {k: {'median': round(float(np.median([r[k] for r in rows])), 1), 'worst': round(float(max(rows, key=lambda r: abs(r[k]))[k]), 1)} for k in ('jump_db', 'dip_db', 'bass_jump_db')}


def select_best(out):
    """Per track the compatible takes whose simulated switch does not dip (worst <= 2 dB) and does not jump more than 6 dB at its worst, in the order: the SAME key as the race song first (a relative key is the same
    notes in the other mode), then the loudest cue as a whole (the integrated step over the race song after the trim: 'stronger')."""
    out['best'] = {}
    for name in sorted(set(TRACK_OF.values())):
        mine = [t for t in out['takes'] if t['id'].startswith('mus-final-lap-' + name.replace('_', '-')) and t.get('compatible')]
        good = [t for t in mine if t['simulated_switch']['dip_db']['worst'] <= 2.0 and abs(t['simulated_switch']['jump_db']['worst']) <= 6.0]
        good.sort(key=lambda t: (t['key_relation'] != 'same', -t['plan']['step_lufs_after']))
        out['best'][name] = [t['id'] for t in good[:3]]


def measure():
    music = fp.read_music()
    base = mc.load_base()
    out = {'schema': 'rr-s4-29-round4/1', 'rule': 'tempo within %g %% (half/double time counts), key: at least 6 of 7 scale notes shared with the race song (S4-08); a compatible take is then run through the S4-29 plan as if it were the cue' % mc.TEMPO_TOLERANCE_PCT, 'takes': []}
    for job in jobs():
        name = TRACK_OF[job['piece']]
        row = evaluate(job, base)
        if row.get('status') != 'missing' and row['compatible']:
            plan = plan_of(row, music, name)
            row['plan'] = {k: plan[k] for k in ('trim_db', 'entry_s', 'entry_dip_db', 'entry_jump_db', 'leave_s', 'return_s', 'step_lufs_now', 'step_lufs_after', 'export_gain_db', 'markers_fit', 'grid_total')}
            row['plan']['markers'] = len(plan['markers'])
            row['plan']['bar_phase'] = plan['beat']['bar_phase']
            row['plan']['markers_list'] = plan['markers']
            row['plan']['final_bass_db'] = plan['final']['bass_db']
            row['plan']['final_high_db'] = plan['final']['high_db']
            row['plan']['main_bass_db'] = plan['main']['bass_db']
            row['plan']['main_high_db'] = plan['main']['high_db']
            row['simulated_switch'] = simulate_new(plan, music, name, row)
            fin_x, rate = fp.load_native(SCRATCH / (row['id'] + '.wav'))
            row['dense_share'] = dense_share(kweight.power(fin_x, rate), rate)
        out['takes'].append(row)
        print('%-34s %s %6.1f BPM %-9s %-8s %s' % (row['id'], 'compatible' if row.get('compatible') else 'no        ', row.get('bpm', 0), row.get('key', ''), row.get('key_relation', ''), ('step %+.1f entry %.1f dip %.1f jump %+.1f leave %.1f' % (row['plan']['step_lufs_after'], row['plan']['entry_s'], row['plan']['entry_dip_db'], row['simulated_switch']['jump_db']['median'], row['plan']['leave_s'])) if 'plan' in row else ''), flush=True)
    select_best(out)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
    return 0


def demo(main_x, fin_x, rate, p, entry, trim_db, lead_s=14.0, tail_s=16.0, fade_s=fp.FADE_S):
    """The race song up to the marker `p`, the cue from `entry` after an equal-power cross-fade, at the game's gains (both 0.8)."""
    i0, e0, n = int(p * rate), int(entry * rate), int(fade_s * rate)
    g = 10 ** (trim_db / 20)
    k = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)
    pre = main_x[i0 - int(lead_s * rate):i0]
    fade = main_x[i0:i0 + n] * np.sqrt(1 - k)[:, None] + fin_x[e0:e0 + n] * (g * np.sqrt(k))[:, None]
    post = fin_x[e0 + n:e0 + n + int(tail_s * rate)] * g
    return np.concatenate([pre, fade, post]) * 0.8


def listen():
    import soundfile as sf
    data = json.loads(OUT.read_text())
    music = fp.read_music()
    LISTEN.mkdir(parents=True, exist_ok=True)
    lines = []
    for name, ids in data['best'].items():
        for rank, cid in enumerate(ids[:3], 1):
            t = next(x for x in data['takes'] if x['id'] == cid)
            main_x, rate = fp.load_native(fp.cue_path(music, music['tracks'][name]['continuous']))
            fin_x, _ = fp.load_native(SCRATCH / (cid + '.wav'))
            markers = [m for m in t['plan']['markers_list'] if 16.0 < m < len(main_x) / rate - 20.0]
            p = markers[len(markers) // 2]
            mix = demo(main_x, fin_x, rate, p, t['plan']['entry_s'], t['plan']['trim_db'])
            peak = float(np.max(np.abs(mix)))
            if peak > 0.97:
                mix = mix * (0.97 / peak)
            f = LISTEN / ('final_lap_%s_%s_transition.wav' % (name, cid.rsplit('-', 1)[1]))
            sf.write(str(f), mix, rate, subtype='PCM_16')
            full = fin_x[int(t['plan']['entry_s'] * rate):] * 10 ** (t['plan']['trim_db'] / 20) * 0.8
            sf.write(str(LISTEN / ('final_lap_%s_%s_cue.wav' % (name, cid.rsplit('-', 1)[1]))), full, rate, subtype='PCM_16')
            lines.append('%s take %s (rank %d): %s, %.1f BPM, %s (%s); entry %.1f s, trim %+.1f dB, leave %.1f s; switch at marker %.2f s of the race song.' % (name, cid.rsplit('-', 1)[1], rank, cid, t['bpm'], t['key'], t['key_relation'], t['plan']['entry_s'], t['plan']['trim_db'], t['plan']['leave_s'], p))
    (LISTEN / 'README.txt').write_text('S4-29 round 4: final-lap candidates for iron_chorus and machine_reign (game-audio-forge, ACE-Step). NOT in the game; nothing here has been heard.\n\n'
                                       '*_transition.wav: the race song for 14 s, then the cue as the game would play it (marker, entry, trim, equal-power cross-fade), 16 s of the cue.\n'
                                       '*_cue.wav: the cue from its entry, at the game level (gain 0.8 x trim).\n\n' + '\n'.join(lines) + '\n')
    print('\n'.join(lines))
    print(LISTEN)
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('cmd', choices=('measure', 'select', 'listen'))
    args = ap.parse_args(argv)
    if args.cmd == 'select':
        out = json.loads(OUT.read_text())
        select_best(out)
        OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False) + '\n')
        print(json.dumps(out['best'], indent=1))
        return 0
    return measure() if args.cmd == 'measure' else listen()


if __name__ == '__main__':
    sys.exit(main())
