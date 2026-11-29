"""S4-08: the music candidate ledger. One row per generated take, measured against the cue it must live next to.

For every take of docs/engineering/audio-sprint-4/music-candidates/gaf-jobs.s4-08.json this tool

  - reads the finished job (sidecar, GAF meta, hashes) from the candidate store (never from the game tree),
  - measures the real tempo, key, duration, loop seam, ending, loudness and clipping (music_measure.py; the BPM in the prompt is a hint, not a result),
  - compares tempo (half/double time allowed, 3 % tolerance) and key (same, parallel, relative or close: at most one accidental apart) with the base cue (base-measurements.json),
  - for a sting: where the sound ends and a proposed bar-aligned excerpt length,
  - writes manifest.csv with my decision (decisions.json), `listening: pending` and `approved: false` on every row.

`verify` refuses: a row without game state or track reference, an approved row, a passed listening (only the quality gate S4-09 may set that), a hash that differs
from the file, a candidate copy anywhere in the Defold runtime tree, more pieces than the matrix plans, more than 3 takes per piece, two kept takes of one piece.
Candidates only: no music file is wired into the game.
"""
import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import gap_matrix  # noqa: E402
import gaf_jobs  # noqa: E402
import music_measure as mm  # noqa: E402
import sfx_candidates  # noqa: E402

LEDGER_DIR = ROOT / 'docs/engineering/audio-sprint-4/music-candidates'
JOBS_DEFAULT = LEDGER_DIR / 'gaf-jobs.s4-08.json'
DECISIONS_DEFAULT = LEDGER_DIR / 'decisions.json'
MANIFEST = LEDGER_DIR / 'manifest.csv'
BASE = LEDGER_DIR / 'base-measurements.json'
MEASURES = LEDGER_DIR / 'measurements.json'
RUNS_DIR = LEDGER_DIR / 'generator-runs'
COVER_SOURCES = LEDGER_DIR / 'cover-sources.json'
COVER_LENGTH_S = 90.0
COVER_DIR = 'candidates/music-final-lap/_sources'
MAX_TAKES = 3
TEMPO_TOLERANCE_PCT = 3.0
KEY_OK = ('same', 'parallel', 'relative', 'close')
STING_WINDOW = (2.4, 4.8)                        # the stinger the game can use: a few seconds, ended on a bar line
COLUMNS = ['candidate_id', 'piece', 'take', 'gap_id', 'kind', 'method', 'cover_source', 'cover_strength', 'game_state', 'track_ref', 'base_cue', 'preset', 'prompt', 'seed', 'bpm_hint', 'duration_requested_s', 'duration_measured_s',
           'file', 'bytes', 'sha256', 'format', 'integrated_lufs', 'true_peak_dbtp', 'sample_peak_db', 'clip_fraction', 'stereo_corr',
           'bpm_measured', 'bpm_alternatives', 'bpm_conf', 'bpm_window_spread', 'gaf_quality_bpm', 'base_bpm', 'tempo_deviation_pct', 'tempo_via', 'tempo_compatible',
           'key', 'key_top3', 'base_key', 'key_relation', 'key_compatible', 'tuning_cents',
           'beat_phase_s', 'beat_period_s', 'loop_level_jump_db', 'loop_beat_error_ms', 'loop_beat_error_pct', 'loop_spectral_similarity', 'ending', 'end_vs_body_db', 'sting_content_s', 'sting_proposed_excerpt_s',
           'auto_flags', 'decision', 'decision_reason', 'listening', 'listening_note', 'vocals', 'license_stage', 'license_ref', 'approved', 'adopt_blocked_by',
           'generator', 'gaf_commit', 'gaf_config_sha256', 'job_sidecar_sha256', 'queue_status']


def load_base():
    return json.loads(BASE.read_text(encoding='utf-8'))['cues']


def base_key_for(base_cue):
    """`iron_chorus_main` -> `iron_chorus`; `results_main` -> `global_results`."""
    name = base_cue.rsplit('_main', 1)[0]
    return 'global_results' if name == 'results' else name


def sting_shape(path):
    """Where the sound of a sting is: first audible frame, last audible frame (within 35 dB of the peak, 50 ms frames) and a bar-aligned excerpt length from the measured tempo."""
    mono = mm.decode(path).mean(axis=1)
    n = int(0.05 * mm.RATE)
    rms = np.array([np.sqrt(np.mean(mono[i:i + n] ** 2)) for i in range(0, len(mono) - n, n)]) + 1e-12
    db = 20 * np.log10(rms / rms.max())
    audible = np.nonzero(db > -35)[0]
    return {'first_s': round(float(audible[0] * 0.05), 2), 'last_s': round(float(audible[-1] * 0.05 + 0.05), 2)}


def proposed_excerpt(bpm):
    """The shortest whole-bar length (4 beats per bar) at the measured tempo that lies in the sting window, else the closest one."""
    bar = 4 * 60.0 / bpm
    for bars in range(1, 9):
        if STING_WINDOW[0] <= bars * bar <= STING_WINDOW[1]:
            return round(bars * bar, 2)
    return round(max(1, round(3.6 / bar)) * bar, 2)


def beat_grid_start(master, bpm, approx_s):
    """The beat of the master (at the measured pulse) nearest to `approx_s`: a cover excerpt starts on a beat, so the crossfade from the race loop lands tempo-locked."""
    mono = mm.decode(master).mean(axis=1)
    env = mm.onset_envelope(mono)
    phase, period = mm.beat_phase(env, bpm, 0, len(env))
    k = round((approx_s * mm.FPS - phase) / period)
    return max(0.0, (phase + k * period) / mm.FPS)


def pick_excerpt(base_entry, master, length_s=COVER_LENGTH_S):
    """The loudest `length_s` window of the master (4 s RMS blocks, intro and outro skipped), snapped to a beat."""
    prof = base_entry['measured']['intensity_db_per_4s']
    blocks = int(round(length_s / 4))
    lo, hi = 2, len(prof) - 2                                     # leave the first and last 8 s out: intro and outro
    best = max(range(lo, max(lo + 1, hi - blocks + 1)), key=lambda i: sum(prof[i:i + blocks]) / blocks)
    start = beat_grid_start(master, base_entry['measured']['bpm'], best * 4.0)
    return round(start, 3), round(sum(prof[best:best + blocks]) / blocks, 1), round(sum(prof) / len(prof), 1)


def prepare_sources(root):
    """One excerpt per race track, cut from the track's master (plain ffmpeg trim, no processing), recorded with hashes in cover-sources.json."""
    import subprocess
    base = load_base()
    out = {}
    for track in ('iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run'):
        music_id = base[track]['music_id']
        master = ROOT / 'assets/audio/source/gaf' / (music_id + '_phrase-v2.wav')
        start, win_db, mean_db = pick_excerpt(base[track], master)
        length = min(COVER_LENGTH_S, round(mm.decode(master).shape[0] / mm.RATE - start - 0.05, 2))
        target = Path(root) / COVER_DIR / (track + '.wav')
        target.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-y', '-ss', '%.3f' % start, '-t', '%.2f' % length, '-i', str(master), '-c:a', 'pcm_s16le', '-bitexact', str(target)], check=True)
        out[track] = {'master': str(master.relative_to(ROOT)), 'master_sha256': gaf_jobs.gaf_preflight.sha256(master), 'start_s': start, 'length_s': length, 'pulse_bpm': base[track]['measured']['bpm'],
                      'window_mean_db': win_db, 'whole_file_mean_db': mean_db, 'rule': 'loudest window of the master by 4 s RMS blocks, intro and outro (8 s each) skipped, start snapped to the nearest beat of the measured pulse',
                      'file': '%s/%s.wav' % (COVER_DIR, track), 'sha256': gaf_jobs.gaf_preflight.sha256(target)}
    COVER_SOURCES.write_text(json.dumps({'schema': 'rr-cover-sources/1', 'note': 'Excerpts of the project\'s own ACE-Step masters (licence L20), the sources of the GAF cover jobs. Kept in the candidate store, never in the game tree.', 'sources': out}, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    return out


LISTEN_LUFS = -18.0                               # the level of the game's own cues (base-measurements.json)
FADE_S = 0.8                                      # music.lua: play(request.cue, .8, .8)


def decode48(path):
    import subprocess
    raw = subprocess.run(['ffmpeg', '-nostdin', '-loglevel', 'error', '-i', str(path), '-ar', '48000', '-ac', '2', '-f', 'f32le', '-acodec', 'pcm_f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(np.float64)


def leveled(x, tmp):
    """Static gain to LISTEN_LUFS (peak kept under -1 dBFS): a listening copy, never a master."""
    import soundfile as sf
    sf.write(tmp, x, 48000, subtype='PCM_16')
    lufs = gaf_jobs.gaf_smoke.measure_wav(Path(tmp))['integrated_lufs']
    gain = LISTEN_LUFS - lufs if lufs is not None and lufs > -60 else 0.0
    peak = float(np.max(np.abs(x))) + 1e-9
    gain = min(gain, -1.0 - 20 * np.log10(peak))
    return x * 10 ** (gain / 20), round(gain, 1)


def crossfade(a, b, n):
    k = 0.5 - 0.5 * np.cos(np.pi * np.arange(n) / n)                     # complementary cosine fades like music_player.lua
    return a * (1 - k)[:, None] + b * k[:, None]


def transition_demo(base, base_grid, cand, cand_phase, tmp, lead_s=14.0, tail_s=16.0):
    """What the player does at the final lap: the race loop plays, a marker on its beat grid fires, the candidate starts from its first sample with a 0.8 s cosine crossfade.
    The marker is placed so that the candidate's first beat lands on a beat of the race loop (marker = base beat - candidate phase)."""
    base, _ = leveled(base, tmp)
    cand, _ = leveled(cand, tmp)
    period, phase = base_grid['period_s'], base_grid['phase_s']
    beat = phase + period * np.ceil((lead_s - phase) / period)           # the first beat of the race loop after `lead_s`
    marker = beat - cand_phase
    a, n = int(marker * 48000), int(FADE_S * 48000)
    head = base[:a]
    mix = crossfade(base[a:a + n], cand[:n], n)
    tail = cand[n:n + int(tail_s * 48000)]
    return np.concatenate([head, mix, tail]), round(float(marker), 3)


def sting_over_results(results, excerpt, tmp, at_s=3.0, length_s=11.0):
    """A sting as the game plays it: an overlay on the results cue (both leveled alike, music.lua gives both gain .65)."""
    results, _ = leveled(results, tmp)
    exc, _ = leveled(excerpt, tmp)
    out = results[:int(length_s * 48000)].copy()
    a = int(at_s * 48000)
    out[a:a + len(exc)] += exc[:len(out) - a]
    return out


def excerpt_of(x, seconds, fade_s=0.25):
    n = int(seconds * 48000)
    y = x[:n].copy()
    f = int(fade_s * 48000)
    y[-f:] *= np.linspace(1, 0, f)[:, None]
    return y


def build_listening(rows, root, out_dir):
    """The listening set outside the repository: level-matched copies, the real transition for each final-lap candidate, each sting as an excerpt and over the results music."""
    import shutil
    import soundfile as sf
    import tempfile
    base = load_base()
    out_dir = Path(out_dir)
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    notes = []
    with tempfile.TemporaryDirectory() as work:
        tmp = str(Path(work) / 'level.wav')
        for r in rows:
            if r['decision'] != 'candidate':
                continue
            wav = decode48(Path(root) / r['file'])
            name = r['piece'].replace('mus-', '').replace('-', '_')
            copy, gain = leveled(wav, tmp)
            sf.write(out_dir / (name + '.wav'), copy, 48000, subtype='PCM_16')
            notes.append('%s.wav = %s (%s), level matched %+.1f dB' % (name, r['candidate_id'], r['method'], gain))
            b = base[base_key_for(r['base_cue'])]
            if r['gap_id'] == 'GM-MUS-03':
                demo, marker = transition_demo(decode48(ROOT / b['file']), b['beat_grid'], wav, float(r['beat_phase_s'] or 0), tmp)
                sf.write(out_dir / (name + '_transition.wav'), demo, 48000, subtype='PCM_16')
                notes.append('%s_transition.wav = the race loop, then the candidate after a 0.8 s crossfade (marker %.2f s into the race cue)' % (name, marker))
            else:
                exc = excerpt_of(wav, float(r['sting_proposed_excerpt_s']))
                sf.write(out_dir / (name + '_excerpt.wav'), leveled(exc, tmp)[0], 48000, subtype='PCM_16')
                over = sting_over_results(decode48(ROOT / b['file']), exc, tmp)
                sf.write(out_dir / (name + '_over_results.wav'), over, 48000, subtype='PCM_16')
                notes.append('%s_excerpt.wav = the first %s s with a 0.25 s fade; %s_over_results.wav = that excerpt over the results music' % (name, r['sting_proposed_excerpt_s'], name))
    (out_dir / 'README.txt').write_text('\n'.join(notes) + '\n', encoding='utf-8')
    return notes


def measure_job(path, loop):
    m = mm.measure(path, loop=loop)
    return m


def compare(job, m, base):
    """Tempo and key against the base cue; flags are reasons to look, never a verdict on their own."""
    flags = []
    b = base[base_key_for(job['base_cue'])]['measured']
    ok_t, dev, via = mm.tempo_match(b['bpm'], m['bpm'], TEMPO_TOLERANCE_PCT)
    cands = [(m['bpm'], 1.0)] + [(a['bpm'], a['rel_score']) for a in m['alternatives']]
    best = None
    for bpm, score in cands:                                   # the estimator may have picked another octave: take the best folded match among the reported pulses
        ok, d, how = mm.tempo_match(b['bpm'], bpm, TEMPO_TOLERANCE_PCT)
        if best is None or abs(d) < abs(best[1]):
            best = (ok, d, how, bpm)
    ok_t, dev, via, used = best
    if not ok_t and job.get('playback') != 'one_shot':        # a sting starts at an arbitrary phase of the results loop (cue-local clocks): its tempo is recorded, only the key can clash
        flags.append('tempo %.1f BPM (pulses %s) is %+.1f %% off the base %.1f BPM' % (m['bpm'], ', '.join(str(a['bpm']) for a in m['alternatives'][:2]), dev, b['bpm']))
    rel = mm.key_relation(m, b)
    if rel not in KEY_OK:
        flags.append('key %s is not related to the base %s (relation: %s)' % (m['key'], b['key'], rel))
    drift = m['tuning_cents'] - b['tuning_cents']
    if abs(drift) > 15:
        flags.append('tuning %+.0f cents against the base (a difference over 15 cents is audible when both play)' % drift)
    return {'base_bpm': b['bpm'], 'tempo_deviation_pct': dev, 'tempo_via': via + (' (pulse %s)' % used if used != m['bpm'] else ''), 'tempo_compatible': ok_t,
            'base_key': b['key'], 'key_relation': rel, 'key_compatible': rel in KEY_OK}, flags


def auto_flags(job, m, extra):
    flags = list(extra)
    if m['clip_fraction'] > 0:
        flags.append('clipping %.4f %% of samples' % (m['clip_fraction'] * 100))
    if job['kind'] == 'music' and m['duration_s'] < 0.9 * job['duration_s']:
        flags.append('duration %.1f s is shorter than the %s s requested' % (m['duration_s'], job['duration_s']))
    seam = m.get('loop_seam')
    if job['playback'] == 'loop' and seam:
        if abs(seam['level_jump_db']) > 6:
            flags.append('loop seam: level jumps %+.1f dB' % seam['level_jump_db'])
        if seam['beat_error_pct_of_beat'] > 25:
            flags.append('loop seam: beat grid is %d ms (%.0f %% of a beat) off' % (seam['beat_error_ms'], seam['beat_error_pct_of_beat']))
    return flags


def job_info(jobs_path):
    """The fields of the job list that the plan record does not carry (game state, track, base cue), by job id."""
    doc = json.loads(Path(jobs_path).read_text(encoding='utf-8'))
    return {j['id']: {k: j.get(k) for k in ('game_state', 'track', 'base_cue')} for j in doc['jobs']}


def gaf_task(side_path, job):
    """What gaf says it ran (text2music or cover), from its own meta file."""
    meta = side_path.with_name(job['id'] + '.gaf.meta.json')
    return json.loads(meta.read_text(encoding='utf-8')).get('task_type', '?') if meta.is_file() else '?'


def build_rows(plan, root, decisions, measures, base, matrix_rows, info):
    rows = []
    for job in plan:
        job = {**job, **info.get(job['id'], {})}
        side_path = sfx_candidates.sidecar_for(job, root)
        if not side_path.is_file():
            rows.append({'candidate_id': job['id'], 'piece': job.get('piece', job['id']), 'take': job.get('take', 1), 'gap_id': job['gap_id'], 'queue_status': 'MISSING', 'decision': 'missing',
                         'decision_reason': 'no finished job sidecar in the candidate store', 'listening': 'pending', 'approved': 'false'})
            continue
        side = json.loads(side_path.read_text(encoding='utf-8'))
        res, env = side['result'], side['environment']
        wav = side_path.with_name(res['wav'])
        m = measures.get(job['id'])
        if not m or m.get('sha256') != res['measured']['sha256']:
            m = measure_job(wav, loop=job['playback'] == 'loop')
            m['sha256'] = res['measured']['sha256']
            measures[job['id']] = m
        cmp_, flags = compare(job, m, base)
        sting = None
        if job['playback'] == 'one_shot':
            sting = sting_shape(wav)
            sting['proposed'] = proposed_excerpt(m['bpm'])
            if sting['last_s'] > 7.0:
                flags.append('sound lasts until %.1f s: a sting needs an excerpt of a few seconds (trim at a bar line, fade in S4-09)' % sting['last_s'])
        flags = auto_flags(job, m, flags)
        dec = decisions.get('decisions', {}).get(job['id'], {})
        ref = {x: job.get(x) for x in ('game_state', 'track', 'base_cue')}
        seam = m.get('loop_seam') or {}
        rows.append({
            'candidate_id': job['id'], 'piece': job['piece'], 'take': job['take'], 'gap_id': job['gap_id'], 'kind': 'final lap variant' if job['gap_id'] == 'GM-MUS-03' else 'sting',
            'method': gaf_task(side_path, job), 'cover_source': (job.get('cover') or {}).get('source', ''), 'cover_strength': (job.get('cover') or {}).get('strength', ''),
            'game_state': ref['game_state'], 'track_ref': ref['track'], 'base_cue': ref['base_cue'], 'preset': '%s v%d' % (job['preset'], job['preset_version']), 'prompt': job['prompt'],
            'seed': job['seed'], 'bpm_hint': next((job['gaf_argv'][i + 1] for i, a in enumerate(job['gaf_argv']) if a == '--bpm'), ''), 'duration_requested_s': job['duration_s'], 'duration_measured_s': m['duration_s'],
            'file': 'candidates/%s/%s/%s' % (job['pack'], job['id'], res['wav']), 'bytes': res['measured']['bytes'], 'sha256': res['measured']['sha256'],
            'format': '%s %d Hz %dch' % (res['measured']['codec'], res['measured']['sample_rate_hz'], res['measured']['channels']),
            'integrated_lufs': m['integrated_lufs'], 'true_peak_dbtp': m['true_peak_dbtp'], 'sample_peak_db': m['sample_peak_db'], 'clip_fraction': m['clip_fraction'], 'stereo_corr': m['stereo_corr'],
            'bpm_measured': m['bpm'], 'bpm_alternatives': ' / '.join(str(a['bpm']) for a in m['alternatives'][:2]), 'bpm_conf': m['bpm_conf'], 'bpm_window_spread': m['bpm_window_spread'],
            'gaf_quality_bpm': res.get('quality', {}).get('bpm', ''), **{k: cmp_[k] for k in ('base_bpm', 'tempo_deviation_pct', 'tempo_via', 'tempo_compatible', 'base_key', 'key_relation', 'key_compatible')},
            'key': m['key'], 'key_top3': ' / '.join('%s %.2f' % (t['key'], t['corr']) for t in m['top3']), 'tuning_cents': m['tuning_cents'],
            'beat_phase_s': (m.get('beat_grid') or {}).get('phase_s', ''), 'beat_period_s': (m.get('beat_grid') or {}).get('period_s', ''),
            'loop_level_jump_db': seam.get('level_jump_db', ''), 'loop_beat_error_ms': seam.get('beat_error_ms', ''), 'loop_beat_error_pct': seam.get('beat_error_pct_of_beat', ''),
            'loop_spectral_similarity': seam.get('spectral_similarity', ''), 'ending': m['ending']['kind'], 'end_vs_body_db': m['ending']['end_vs_body_db'],
            'sting_content_s': sting['last_s'] if sting else '', 'sting_proposed_excerpt_s': sting['proposed'] if sting else '',
            'auto_flags': ' | '.join(flags), 'decision': dec.get('decision', 'candidate'), 'decision_reason': dec.get('reason', ''),
            'listening': dec.get('listening', 'pending'), 'listening_note': dec.get('listening_note', ''), 'vocals': 'NOT MEASURED (a meter cannot tell a singer from a guitar: listening)',
            'license_stage': job['license_stage'], 'license_ref': job['license_ref'], 'approved': 'false', 'adopt_blocked_by': 'listening and licence release (S4-09)',
            'generator': 'gaf music (ACE-Step 1.5 SFT %s, LM %s)' % (side['environment']['gaf_config']['music'].get('synth_model', '?'), side['environment']['gaf_config']['music'].get('lm_model', '?')),
            'gaf_commit': env['gaf_commit'], 'gaf_config_sha256': env['gaf_config_sha256'], 'job_sidecar_sha256': hashlib.sha256(side_path.read_bytes()).hexdigest(), 'queue_status': res['status']})
    return rows


def write_manifest(rows, path=MANIFEST):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(rows)


def verify(rows, plan, root, matrix_rows, runtime_hashes=None):
    errors = []
    planned = {r['gap_id']: int(r['planned_variants'] or 0) for r in matrix_rows}
    runtime = sfx_candidates.runtime_audio_hashes() if runtime_hashes is None else runtime_hashes
    if str(Path(root).resolve()).startswith(str((ROOT / 'build').resolve())) or ROOT in Path(root).resolve().parents:
        errors.append('candidate store %s is inside the game repository' % root)
    ids = {r['candidate_id'] for r in rows}
    for job in plan:
        if job['id'] not in ids:
            errors.append('%s: planned but no ledger row' % job['id'])
    pieces, kept = {}, {}
    for r in rows:
        cid = r['candidate_id']
        if r.get('queue_status') != 'DONE':
            errors.append('%s: queue status %s (only DONE jobs are ledger candidates)' % (cid, r.get('queue_status')))
            continue
        if not r.get('game_state') or not r.get('track_ref') or not r.get('base_cue'):
            errors.append('%s: every music candidate names its game state and its track reference (acceptance criterion)' % cid)
        if str(r['approved']).lower() != 'false':
            errors.append('%s: only the quality gate S4-09 may approve a file' % cid)
        if r['listening'] not in ('pending', 'failed'):
            errors.append('%s: only the quality gate S4-09 may pass a listening' % cid)
        if r['listening'] == 'failed' and (r['decision'] != 'rejected' or not r.get('listening_note')):
            errors.append('%s: a failed listening must reject the take and keep the owner note' % cid)
        if r['decision'] in ('rejected', 'reserve') and not r['decision_reason'].strip():
            errors.append('%s: a rejected or reserve take needs its reason' % cid)
        if r['decision'] not in ('candidate', 'reserve', 'rejected'):
            errors.append('%s: decision must be candidate, reserve (compatible, not chosen) or rejected' % cid)
        if r['gap_id'] not in planned or planned[r['gap_id']] < 1:
            errors.append('%s: row %s plans no candidate' % (cid, r['gap_id']))
        f = Path(root) / r['file']
        if not f.is_file():
            errors.append('%s: file missing in the candidate store' % cid)
        elif gaf_jobs.gaf_smoke.measure_wav(f)['sha256'] != r['sha256']:
            errors.append('%s: sha256 differs from the file' % cid)
        elif not sfx_candidates.decodes(f):
            errors.append('%s: file does not decode cleanly' % cid)
        if r['sha256'] in set(runtime.values()):
            errors.append('%s: a copy sits in the Defold project tree' % cid)
        pieces.setdefault(r['gap_id'], set()).add(r['piece'])
        key = (r['gap_id'], r['piece'])
        kept[key] = kept.get(key, 0) + (1 if r['decision'] == 'candidate' else 0)
    for gid, names in pieces.items():
        if len(names) > planned.get(gid, 0):
            errors.append('%s: %d pieces exceed the %d planned' % (gid, len(names), planned.get(gid, 0)))
    takes = {}
    for r in rows:
        takes[r['piece']] = takes.get(r['piece'], 0) + 1
    errors += ['%s: %d takes exceed the limit of %d' % (p, n, MAX_TAKES) for p, n in takes.items() if n > MAX_TAKES]
    errors += ['%s: more than one take is kept' % k[1] for k, n in kept.items() if n > 1]
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['build', 'verify', 'sources', 'listening'])
    ap.add_argument('--jobs', default=str(JOBS_DEFAULT))
    ap.add_argument('--decisions', default=str(DECISIONS_DEFAULT))
    ap.add_argument('--gaf', default=str(gaf_jobs.GAF_DEFAULT))
    ap.add_argument('--root', default=None)
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else gaf_jobs.default_root(Path(args.gaf).expanduser())
    if args.command == 'sources':
        for track, e in prepare_sources(root).items():
            print('%-17s start %7.3f s  length %.2f s  window %.1f dB (whole %.1f dB)  %s' % (track, e['start_s'], e['length_s'], e['window_mean_db'], e['whole_file_mean_db'], e['sha256'][:12]))
        return 0
    matrix = gap_matrix.read_csv(gap_matrix.CSV_DEFAULT)
    plan = sfx_candidates.load_plan(args.jobs, matrix)
    decisions = json.loads(Path(args.decisions).read_text(encoding='utf-8')) if Path(args.decisions).is_file() else {'decisions': {}}
    measures = json.loads(MEASURES.read_text(encoding='utf-8')) if MEASURES.is_file() else {}
    rows = build_rows(plan, root, decisions, measures, load_base(), matrix, job_info(args.jobs))
    if args.command == 'build':
        write_manifest(rows)
        MEASURES.write_text(json.dumps(measures, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
        sfx_candidates.copy_runs(plan, root, RUNS_DIR, args.jobs)
        print('manifest: %d rows -> %s' % (len(rows), MANIFEST.relative_to(ROOT)))
        for r in rows:
            print('%-34s %-9s bpm %-6s (base %-6s %s %s) key %-9s (base %s: %s)  flags: %s' % (r['candidate_id'], r['decision'], r.get('bpm_measured', ''), r.get('base_bpm', ''), r.get('tempo_deviation_pct', ''), 'OK' if r.get('tempo_compatible') else 'x',
                  r.get('key', ''), r.get('base_key', ''), r.get('key_relation', ''), (r.get('auto_flags') or '-')[:140]))
    if args.command == 'listening':
        for n in build_listening(rows, root, Path(root) / 'listening/music-1'):
            print(n)
        return 0
    errors = verify(rows, plan, root, matrix)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    print('verify: %s (%d rows)' % ('PASS' if not errors else 'FAIL', len(rows)))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
