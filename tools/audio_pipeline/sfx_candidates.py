#!/usr/bin/env python3
"""Candidate ledger for generated SFX (Sprint 4, S4-07). Reads files only; starts no engine and no GPU job.

The audio itself stays OUTSIDE the game repository (<root>/candidates/<pack>/<job>/, written by gaf_jobs.py). What this tool puts into the repository is the LEDGER:

  build    reads every job sidecar of a job list, measures each WAV with an objective early screen (decode, length, lead silence, attack, tail, clipping, DC offset,
           mono-fold compatibility, mostly-silence), adds the decisions recorded in the decisions file and writes
             sfx-candidates/manifest.csv      one row per candidate (take) with purpose, trigger, prompt, seed, model, hash, screen, decision, review state
             generator-runs/                  the sanitised job sidecars, full gaf logs, gaf sidecars, the plan and the queue log of those jobs
  verify   proves the ledger against the files and the project (hash, decode, matrix budget, nothing in the game tree, no approval without a listening release)

The early screen can only see what a meter can see. It cannot hear voices, plausibility of a mechanism or fatigue: those stay `listening: pending` for the quality gate (S4-09).
A listening result recorded in decisions.json may be `failed` (who heard what goes into `listening_note`; the take is then rejected). `passed` and `approved` are never set here.

    python3 -I tools/audio_pipeline/sfx_candidates.py build  [--jobs .../gaf-jobs.s4-07.json] [--decisions .../decisions.json] [--root DIR]
    python3 -I tools/audio_pipeline/sfx_candidates.py verify [--jobs ...] [--root DIR]
"""
import argparse, array, csv, hashlib, json, math, os, re, shutil, subprocess, sys, wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gap_matrix, gaf_jobs, gaf_preflight  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPRINT = ROOT / 'docs/engineering/audio-sprint-4'
LEDGER_DIR = SPRINT / 'sfx-candidates'
RUNS_DIR = SPRINT / 'generator-runs'
JOBS_DEFAULT = LEDGER_DIR / 'gaf-jobs.s4-07.json'
DECISIONS_DEFAULT = LEDGER_DIR / 'decisions.json'
MANIFEST = LEDGER_DIR / 'manifest.csv'
MAX_TAKES = 3                                   # one planned take plus at most two re-takes of a rejected piece
AUDIO_EXT = {'.wav', '.ogg', '.mp3', '.flac', '.opus', '.m4a', '.aiff'}
COLUMNS = ['candidate_id', 'piece', 'take', 'gap_id', 'matrix_use_case', 'preset', 'kind', 'playback', 'subject', 'prompt', 'seed', 'duration_requested_s', 'duration_measured_s',
           'file', 'bytes', 'sha256', 'format', 'integrated_lufs', 'true_peak_dbtp', 'onset_rise', 'attack_ms', 'peak_s', 'spike_db', 'active_s', 'lead_silence_ms', 'tail_db', 'mono_fold_db', 'clip_fraction', 'auto_screen',
           'auto_flags', 'visual_check', 'decision', 'decision_reason', 'listening', 'listening_note', 'license_stage', 'license_ref', 'approved', 'adopt_blocked_by', 'generator', 'gaf_commit',
           'generator_commit', 'gaf_config_sha256', 'job_sidecar_sha256', 'queue_status']
SMOOTH = 0.005                                  # 5 ms energy frames
SWELL_PRESETS = {'sfx-crowd'}                   # swells by nature: no onset test, the tail test still applies
# Thresholds are set against the project's own approved one-shot masters (assets/audio/processed, same screen, S4-07 calibration):
#   onset_rise (largest 5 ms envelope rise as a fraction of the peak) 0.13 .. 0.69 -> a candidate below ONSET_MIN has no sharper onset than any approved sound
#   tail_db (last 20 ms against the peak)                              -24 .. -120 dB -> an end above TAIL_MAX is cut off louder than any approved sound
#   active_s (time within 30 dB of the peak)                           0.17 .. 0.34 s -> informational: the preset's delivery.max_length_s is the budget a candidate is trimmed to
ONSET_MIN = 0.10
TAIL_MAX = -20.0
ACTIVE_DB = -30.0
LATE_PEAK = 0.8                                 # a swell that should fade out must not peak in the last fifth of the clip
SPIKE_MAX = 8.0                                 # swells: the peak frame may stand at most this far above the median of its +-250 ms (crowd takes of S4-07: 3.4 and 4.5 dB for the swells, 10.9 and 24.2 dB for the two impulse takes)


def read_pcm(path):
    """-> (rate, channels, [per-channel float lists]) for the 16 bit PCM WAV that gaf writes."""
    with wave.open(str(path), 'rb') as w:
        ch, width, rate, frames = w.getnchannels(), w.getsampwidth(), w.getframerate(), w.getnframes()
        if width != 2:
            raise ValueError('only 16 bit PCM is read here, got %d bit' % (8 * width))
        raw = w.readframes(frames)
    data = array.array('h')
    data.frombytes(raw)
    if sys.byteorder == 'big':
        data.byteswap()
    chans = [[data[i] / 32768.0 for i in range(c, len(data), ch)] for c in range(ch)]
    return rate, ch, chans


def db(x, floor=-120.0):
    return 20 * math.log10(x) if x > 1e-6 else floor


def frame_rms(samples, rate):
    n = max(1, int(rate * SMOOTH))
    out = []
    for i in range(0, len(samples) - n + 1, n):
        out.append(math.sqrt(sum(v * v for v in samples[i:i + n]) / n))
    return out


def screen(path, requested_s, playback, swell=False, max_length_s=None):
    """Objective early screen. Returns (metrics, flags). A flag is a reason to LOOK, never a verdict on its own."""
    rate, ch, chans = read_pcm(path)
    mono = [sum(c[i] for c in chans) / ch for i in range(len(chans[0]))]
    duration = len(mono) / rate
    env = frame_rms(mono, rate)
    peak_env = max(env) if env else 0.0
    flags = []
    metrics = {'duration_s': round(duration, 2)}
    # lead silence: first frame within 30 dB of the loudest
    first = next((i for i, e in enumerate(env) if e >= peak_env * 10 ** (-30 / 20)), 0) if peak_env else 0
    metrics['lead_silence_ms'] = round(first * SMOOTH * 1000)
    # attack: time from 10 % to 90 % of the first loud frame's rise (envelope amplitude), a soft attack is the classic diffusion-model transient problem
    peak_i = env.index(peak_env) if peak_env else 0
    lo = next((i for i in range(peak_i + 1) if env[i] >= 0.1 * peak_env), 0)
    hi = next((i for i in range(lo, peak_i + 1) if env[i] >= 0.9 * peak_env), peak_i)
    metrics['attack_ms'] = round((hi - lo) * SMOOTH * 1000)
    metrics['onset_rise'] = round(max(((b - a) / peak_env for a, b in zip([0.0] + env, env)), default=0.0), 2) if peak_env else 0.0       # from silence: a sound that starts at full level has the sharpest onset
    metrics['peak_s'] = round(peak_i * SMOOTH, 2)
    around = sorted(env[k] for k in range(max(0, peak_i - 50), min(len(env), peak_i + 51)) if abs(k - peak_i) > 5)
    metrics['spike_db'] = round(db(peak_env / around[len(around) // 2]), 1) if around and around[len(around) // 2] > 0 else 0.0
    metrics['active_s'] = round(sum(1 for e in env if peak_env and db(e / peak_env) >= ACTIVE_DB) * SMOOTH, 2)
    tail_n = max(1, int(0.02 / SMOOTH))
    tail = math.sqrt(sum(e * e for e in env[-tail_n:]) / tail_n) if env else 0.0
    metrics['tail_db'] = round(db(tail / peak_env) if peak_env else -120, 1)
    clipped = sum(1 for c in chans for v in c if abs(v) >= 0.999)
    metrics['clip_fraction'] = round(clipped / (len(mono) * ch), 6)
    metrics['dc_offset'] = round(max(abs(sum(c) / len(c)) for c in chans), 4)
    if ch == 2:
        rms_l, rms_r = (math.sqrt(sum(v * v for v in c) / len(c)) for c in chans)
        rms_m = math.sqrt(sum(v * v for v in mono) / len(mono))
        ref = (rms_l + rms_r) / 2
        metrics['mono_fold_db'] = round(db(rms_m / ref) if ref else -120, 1)
    else:
        metrics['mono_fold_db'] = 0.0
    quiet = sum(1 for e in env if e < 10 ** (-50 / 20))
    metrics['quiet_fraction'] = round(quiet / len(env), 2) if env else 1.0
    if abs(duration - requested_s) > 0.1 * requested_s:
        flags.append('duration %.2f s differs from the %g s requested by more than 10 %%' % (duration, requested_s))
    if peak_env < 10 ** (-40 / 20):
        flags.append('almost silent (loudest 5 ms frame below -40 dBFS)')
    if metrics['quiet_fraction'] > 0.6:
        flags.append('mostly silence (%.0f %% of the frames below -50 dBFS)' % (100 * metrics['quiet_fraction']))
    if metrics['lead_silence_ms'] > 150:
        flags.append('lead silence %d ms (trim)' % metrics['lead_silence_ms'])
    if not swell and metrics['onset_rise'] < ONSET_MIN:
        flags.append('no sharp onset (largest 5 ms rise %.2f of the peak, approved sounds 0.13 to 0.69): check the transient' % metrics['onset_rise'])
    if swell and metrics['spike_db'] > SPIKE_MAX:
        flags.append('one impulse stands %.1f dB above its surroundings (swells 3 to 5 dB): normalisation would bury the bed, declick or trim' % metrics['spike_db'])
    if swell and duration and metrics['peak_s'] / duration > LATE_PEAK:
        flags.append('the peak lies at %.2f s of %.2f s (last fifth): not a swell that fades out, the energy is one late burst' % (metrics['peak_s'], duration))
    if not swell and max_length_s and metrics['active_s'] > max_length_s:
        flags.append('active length %.2f s exceeds the %.2f s runtime budget of the preset (approved one-shots 0.17 to 0.34 s): trimming will cut into the sound' % (metrics['active_s'], max_length_s))
    if metrics['tail_db'] > TAIL_MAX:
        flags.append('ends abruptly (last 20 ms only %.0f dB below the peak, approved sounds -24 dB or lower): fade needed' % metrics['tail_db'])
    if metrics['clip_fraction'] > 0.0005:
        flags.append('clipping (%.3f %% of the samples at full scale)' % (100 * metrics['clip_fraction']))
    if metrics['dc_offset'] > 0.01:
        flags.append('DC offset %.3f' % metrics['dc_offset'])
    if metrics['mono_fold_db'] < -3:
        flags.append('mono fold-down loses %.1f dB (phase cancellation: the runtime plays mono)' % -metrics['mono_fold_db'])
    return metrics, flags


def decodes(path):
    p = subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-i', str(path), '-f', 'null', '-'], capture_output=True, text=True)
    return p.returncode == 0 and not p.stderr.strip()


def sanitize(text):
    return re.sub(r'/home/[A-Za-z0-9_.-]+', '~', text)


def load_plan(jobs_path, matrix_rows):
    errors, plan = gaf_jobs.resolve(json.loads(Path(jobs_path).read_text(encoding='utf-8')), gaf_jobs.load_presets(), matrix_rows, gaf_jobs.license_stages())
    if errors:
        raise SystemExit('job list invalid: ' + '; '.join(errors))
    return plan


def load_decisions(path):
    p = Path(path)
    return json.loads(p.read_text(encoding='utf-8')) if p.is_file() else {'schema': 'rr-sfx-decisions/1', 'decisions': {}}


def sidecar_for(job, root):
    return Path(root) / job['out_rel'] / (job['id'] + '.job.json')


def build_rows(plan, root, decisions, matrix_rows, presets):
    use_case = {r['gap_id']: r['event'] for r in matrix_rows}
    rows = []
    for job in plan:
        side_path = sidecar_for(job, root)
        if not side_path.is_file():
            rows.append({'candidate_id': job['id'], 'piece': job.get('piece', job['id']), 'take': job.get('take', 1), 'gap_id': job['gap_id'], 'queue_status': 'MISSING',
                         'decision': 'missing', 'decision_reason': 'no finished job sidecar in the candidate store', 'listening': 'pending', 'approved': 'false'})
            continue
        side = json.loads(side_path.read_text(encoding='utf-8'))
        res, env = side['result'], side['environment']
        wav = side_path.with_name(res['wav'])
        metrics, flags = screen(wav, job['duration_s'], job['playback'], swell=job['preset'] in SWELL_PRESETS, max_length_s=presets[job['preset']]['delivery'].get('max_length_s'))
        dec = decisions.get('decisions', {}).get(job['id'], {})
        m = res['measured']
        rows.append({
            'candidate_id': job['id'], 'piece': job.get('piece', job['id']), 'take': job.get('take', 1), 'gap_id': job['gap_id'], 'matrix_use_case': use_case.get(job['gap_id'], ''),
            'preset': '%s v%d' % (job['preset'], job['preset_version']), 'kind': job['kind'], 'playback': job['playback'], 'subject': job['subject'], 'prompt': job['prompt'], 'seed': job['seed'],
            'duration_requested_s': job['duration_s'], 'duration_measured_s': m['duration_s'], 'file': 'candidates/%s/%s/%s' % (job['pack'], job['id'], res['wav']), 'bytes': m['bytes'], 'sha256': m['sha256'],
            'format': '%s %d Hz %dch' % (m['codec'], m['sample_rate_hz'], m['channels']), 'integrated_lufs': m['integrated_lufs'], 'true_peak_dbtp': m['true_peak_dbtp'],
            'onset_rise': metrics['onset_rise'], 'attack_ms': metrics['attack_ms'], 'peak_s': metrics['peak_s'], 'spike_db': metrics['spike_db'], 'active_s': metrics['active_s'], 'lead_silence_ms': metrics['lead_silence_ms'], 'tail_db': metrics['tail_db'], 'mono_fold_db': metrics['mono_fold_db'],
            'clip_fraction': metrics['clip_fraction'], 'auto_screen': 'flag' if flags else 'pass', 'auto_flags': ' | '.join(flags),
            'visual_check': dec.get('visual_check', 'not done'), 'decision': dec.get('decision', 'candidate'), 'decision_reason': dec.get('reason', ''),
            'listening': dec.get('listening', 'pending'), 'listening_note': dec.get('listening_note', ''), 'license_stage': job['license_stage'], 'license_ref': job['license_ref'], 'approved': 'false',
            'adopt_blocked_by': 'listening release (S4-09)' + ('; licence %s (A-10)' % job['license_ref'] if job['license_stage'] != 'CLEAR' else ''),
            'generator': 'gaf sfx --backend sa3 (Stable Audio 3 small-sfx, %s)' % env['gaf_config']['sfx'].get('encoding', '?'), 'gaf_commit': env['gaf_commit'],
            'generator_commit': env['generators']['sa3.cpp']['commit'], 'gaf_config_sha256': env['gaf_config_sha256'],
            'job_sidecar_sha256': hashlib.sha256(side_path.read_bytes()).hexdigest(), 'queue_status': res['status']})
    return rows


def copy_runs(plan, root, runs_dir, jobs_path):
    """The generator runs: sanitised sidecars, the full gaf logs, gaf's own sidecars, the plan and the queue log lines of these jobs."""
    runs_dir.mkdir(parents=True, exist_ok=True)
    ids = {j['id'] for j in plan}
    for job in plan:
        folder = Path(root) / job['out_rel']
        for suffix in ('.job.json', '.gaf.meta.json', '.gaf.log'):
            src = folder / (job['id'] + suffix)
            if src.is_file():
                (runs_dir / src.name).write_text(sanitize(src.read_text(encoding='utf-8')), encoding='utf-8')
    log = Path(root) / 'queue.log.jsonl'
    lines = [l for l in log.read_text(encoding='utf-8').splitlines() if json.loads(l)['job'] in ids] if log.is_file() else []
    (runs_dir / 'queue.log.jsonl').write_text('\n'.join(lines) + ('\n' if lines else ''), encoding='utf-8')
    (runs_dir / 'plan.json').write_text(json.dumps({'plan_sha256': gaf_jobs.plan_hash(plan), 'jobs': plan}, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    shutil.copy2(jobs_path, runs_dir / Path(jobs_path).name)


def write_manifest(rows, path=MANIFEST):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, lineterminator='\n', restval='')
        w.writeheader()
        w.writerows(rows)


def runtime_audio_hashes():
    """SHA-256 of every audio file under assets/ and game/ (the Defold project tree), tracked or not."""
    out = {}
    for top in ('assets', 'game'):
        for dirpath, _, names in os.walk(ROOT / top):
            for n in names:
                if Path(n).suffix.lower() in AUDIO_EXT:
                    out[(Path(dirpath) / n).relative_to(ROOT).as_posix()] = gaf_preflight.sha256(Path(dirpath) / n)
    return out


def verify(rows, plan, root, matrix_rows, runtime_hashes=None):
    errors = []
    rows_by_id = {r['candidate_id']: r for r in rows}
    by_gap = {r['gap_id']: r for r in matrix_rows}
    for job in plan:
        if job['id'] not in rows_by_id:
            errors.append('%s: planned job has no ledger row' % job['id'])
    pieces = {}
    for r in rows:
        cid = r['candidate_id']
        if r.get('queue_status') != 'DONE':
            errors.append('%s: queue status %s' % (cid, r.get('queue_status')))
            continue
        wav = Path(root) / r['file']
        if not wav.is_file():
            errors.append('%s: file missing %s' % (cid, r['file']))
            continue
        if gaf_preflight.sha256(wav) != r['sha256']:
            errors.append('%s: sha256 differs from the ledger' % cid)
        if not decodes(wav):
            errors.append('%s: file does not decode cleanly' % cid)
        if r['approved'] != 'false' or r['listening'] not in ('pending', 'failed'):
            errors.append('%s: a candidate carries an approval or a passed listening result; only the quality gate S4-09 may set those (a failed listening is allowed)' % cid)
        if r['listening'] == 'failed' and (r['decision'] != 'rejected' or not r.get('listening_note', '').strip()):
            errors.append('%s: a failed listening must reject the take and say who heard what (listening_note)' % cid)
        if r['decision'] not in ('candidate', 'rejected'):
            errors.append('%s: decision must be candidate or rejected' % cid)
        if r['decision'] == 'rejected' and not r['decision_reason'].strip():
            errors.append('%s: a rejection needs its reason' % cid)
        row = by_gap.get(r['gap_id'])
        if not row or row['candidate'] not in ('yes', 'conditional'):
            errors.append('%s: gap row %s plans no candidate' % (cid, r['gap_id']))
        pieces.setdefault(r['gap_id'], {}).setdefault(r['piece'], []).append(r)
    for gap_id, by_piece in pieces.items():
        planned = int(by_gap[gap_id]['planned_variants']) if gap_id in by_gap and by_gap[gap_id]['planned_variants'].isdigit() else 0
        if len(by_piece) > planned:
            errors.append('%s: %d pieces exceed the %d planned in the matrix' % (gap_id, len(by_piece), planned))
        for piece, takes in by_piece.items():
            if len(takes) > MAX_TAKES:
                errors.append('%s: %d takes exceed the limit of %d' % (piece, len(takes), MAX_TAKES))
            if sum(1 for t in takes if t['decision'] == 'candidate') > 1:
                errors.append('%s: more than one take is kept as the candidate of the piece' % piece)
    hashes = {r['sha256'] for r in rows if r.get('sha256')}
    hits = []
    for rel, digest in (runtime_hashes if runtime_hashes is not None else runtime_audio_hashes()).items():
        if digest in hashes:
            hits.append(rel)
    for rel in hits:
        errors.append('candidate audio found in the Defold project tree: %s' % rel)
    try:
        Path(root).resolve().relative_to(ROOT)
        errors.append('the candidate store lies inside the game repository: %s' % root)
    except ValueError:
        pass
    return errors


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['build', 'verify'])
    ap.add_argument('--jobs', default=str(JOBS_DEFAULT))
    ap.add_argument('--decisions', default=str(DECISIONS_DEFAULT))
    ap.add_argument('--gaf', default=str(gaf_jobs.GAF_DEFAULT))
    ap.add_argument('--root', default=None)
    args = ap.parse_args(argv)
    root = Path(args.root) if args.root else gaf_jobs.default_root(Path(args.gaf).expanduser())
    matrix = gap_matrix.read_csv(gap_matrix.CSV_DEFAULT)
    plan = load_plan(args.jobs, matrix)
    rows = build_rows(plan, root, load_decisions(args.decisions), matrix, gaf_jobs.load_presets())
    if args.command == 'build':
        write_manifest(rows)
        copy_runs(plan, root, RUNS_DIR, args.jobs)
        print('manifest: %d rows -> %s' % (len(rows), MANIFEST.relative_to(ROOT)))
        for r in rows:
            print('%-24s %-9s screen %-4s %s' % (r['candidate_id'], r['decision'], r.get('auto_screen', '-'), (r.get('auto_flags') or '')[:110]))
    errors = verify(rows, plan, root, matrix)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    print('verify: %s (%d rows)' % ('PASS' if not errors else 'FAIL', len(rows)))
    return 0 if not errors else 1


if __name__ == '__main__':
    sys.exit(main())
