#!/usr/bin/env python3
"""Reproducible job list and serial GPU queue in front of the existing `gaf` CLI (Sprint 4, S4-06).

This tool is NOT a generator. It resolves Riff-Racers presets and a job list into plain `gaf music|sfx ... --seed N` calls, runs them one after the other
and files the results, with their metadata, as CANDIDATES outside the game repository. It never edits the GAF repository or its config.

  plan   dry run: validates the job list against the presets, the sound-gap matrix (S4-05) and the licence matrix (S4-04); prints the exact gaf commands and a
         plan hash. No GPU, no gaf call, no file written (except --out).
  run    plan + execute, strictly serial: one queue lock for the whole run, VRAM and foreign-generator check before EVERY job, GPU sampling, one new WAV per job.

Candidates go to <root>/candidates/<pack>/<job>/ (tooling tests to <root>/_test/). <root>/approved/ is written by nothing here: the quality gate of S4-09 owns it.

    python3 -I tools/audio_pipeline/gaf_jobs.py plan [--jobs docs/engineering/audio-sprint-4/gaf-jobs.example.json] [--out plan.json]
    python3 -I tools/audio_pipeline/gaf_jobs.py run  [--jobs ...] [--only ID,ID] [--root DIR] [--keep-going] [--wait-seconds 600] [--no-quality]
"""
import argparse, csv, fcntl, hashlib, json, os, re, shutil, subprocess, sys, threading, time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gap_matrix, gaf_preflight, gaf_smoke  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SPRINT = ROOT / 'docs/engineering/audio-sprint-4'
PRESET_DIR = SPRINT / 'gaf-presets'
JOBS_DEFAULT = SPRINT / 'gaf-jobs.example.json'
LICENSE_MATRIX = SPRINT / 'license-matrix.csv'
GAF_DEFAULT = gaf_smoke.GAF_DEFAULT
COVER_TOKEN = '@COVER@'                         # stands for the absolute path of the cover source in a planned command (plans hold no paths)
KINDS = {'sfx': 'gaf_sa3', 'music': 'gaf_acestep'}
# gaf takes exactly these on its command line (scripts/gaf, checked 2026-11-22); everything else lives in the global config and is only RECORDED here.
CLI_PARAMS = {'sfx': {'backend', 'duration', 'steps', 'cfg'}, 'music': {'duration', 'bpm', 'steps'}}
MUSIC_SECONDS = (10, 600)           # `gaf help`: --duration seconds 10-600
SEED_LIMIT = 2_000_000_000          # gaf passes the seed as a JSON number; stay far below int32
LOCK_NAME = '.rr-queue.lock'


class QueueBusy(Exception):
    pass


def sha256_text(text):
    return hashlib.sha256(text.encode('utf-8')).hexdigest()


def derive_seed(job_id):
    """Deterministic seed from the job id (gaf's own default is time based and therefore not reproducible)."""
    return int(hashlib.sha256(job_id.encode('utf-8')).hexdigest()[:8], 16) % SEED_LIMIT


def num(v):
    return '%g' % v


def load_presets(directory=PRESET_DIR):
    """One directory, or a list of them (a later directory adds to or replaces an earlier one: diagnosis presets stay out of the production set)."""
    presets = {}
    for folder in ([directory] if isinstance(directory, (str, Path)) else directory):
        for p in sorted(Path(folder).glob('*.json')):
            d = json.loads(p.read_text(encoding='utf-8'))
            d['_sha256'] = hashlib.sha256(p.read_bytes()).hexdigest()
            presets[d.get('preset', p.stem)] = d
    return presets


def license_stages(path=LICENSE_MATRIX):
    with open(path, newline='', encoding='utf-8') as f:
        return {r['id']: (re.match(r'[A-Z]+', r['status']) or re.match('', '?')).group(0) or '?' for r in csv.DictReader(f)}


def check_preset(name, p, stages):
    errs = []
    kind = p.get('kind')
    if kind not in KINDS:
        return ['preset %s: kind must be sfx or music' % name]
    if p.get('generator') != KINDS[kind]:
        errs.append('preset %s: kind %s needs generator %s (no second generator)' % (name, kind, KINDS[kind]))
    for key in ('version', 'pack', 'gap_rows', 'gaf', 'prompt', 'license', 'vram', 'playback', 'use_case'):
        if key not in p:
            errs.append('preset %s: missing "%s"' % (name, key))
    if errs:
        return errs
    if '{subject}' not in p['prompt'].get('template', ''):
        errs.append('preset %s: prompt.template needs {subject}' % name)
    extra = set(p['gaf']) - CLI_PARAMS[kind]
    if extra:
        errs.append('preset %s: gaf parameters %s are not on the gaf command line (they live in the global config)' % (name, sorted(extra)))
    if kind == 'sfx' and p['gaf'].get('backend') != 'sa3':
        errs.append('preset %s: backend must be sa3 (the Dasheng chain is BLOCKED, licence L04)' % name)
    if p['license'].get('ref') not in stages:
        errs.append('preset %s: licence ref %s not in license-matrix.csv' % (name, p['license'].get('ref')))
    if p['playback'] not in ('one_shot', 'loop'):
        errs.append('preset %s: playback must be one_shot or loop' % name)
    if not isinstance(p['vram'].get('min_free_mib'), int):
        errs.append('preset %s: vram.min_free_mib must be an integer' % name)
    return errs


def resolve(jobs_doc, presets, matrix_rows, stages):
    """-> (errors, plan). The plan holds no clock, no path and no environment: the same inputs always give the same plan hash."""
    errors, plan, seen_ids, seen_requests = [], [], set(), set()
    for name, p in presets.items():
        errors += check_preset(name, p, stages)
    matrix = {r['gap_id']: r for r in matrix_rows}
    for job in jobs_doc.get('jobs', []):
        jid = job.get('id', '?')
        where = 'job %s' % jid
        if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{2,60}', jid):
            errors.append('%s: id must match [a-z0-9][a-z0-9_-]{2,60}' % where)
        preset = presets.get(job.get('preset'))
        if not preset:
            errors.append('%s: unknown preset "%s"' % (where, job.get('preset')))
            continue
        if check_preset(job['preset'], preset, stages):
            continue
        purpose = job.get('purpose', 'candidate')
        subject = str(job.get('subject', '')).strip()
        if not subject:
            errors.append('%s: subject is empty' % where)
        variants = job.get('variants', 1)
        if not isinstance(variants, int) or not 1 <= variants <= 20:
            errors.append('%s: variants must be an integer 1..20' % where)
            variants = 1
        if purpose == 'tooling_test':
            if job.get('gap_id'):
                errors.append('%s: a tooling test is not a candidate and carries no gap_id' % where)
        elif purpose == 'candidate':
            row = matrix.get(job.get('gap_id', ''))
            if not row:
                errors.append('%s: gap_id "%s" is not a row of audio-gap-matrix.csv (no candidate without a use case)' % (where, job.get('gap_id')))
            else:
                if row['candidate'] not in ('yes', 'conditional'):
                    errors.append('%s: row %s plans no candidate' % (where, row['gap_id']))
                if preset['generator'] not in [x.strip() for x in row['source'].split(';')]:
                    errors.append('%s: row %s plans source %s, preset %s is %s' % (where, row['gap_id'], row['source'], job['preset'], preset['generator']))
                if row['gap_id'] not in preset['gap_rows']:
                    errors.append('%s: preset %s is not meant for row %s' % (where, job['preset'], row['gap_id']))
                if row['planned_variants'].isdigit() and variants > int(row['planned_variants']):
                    errors.append('%s: %d variants exceed the %s planned in row %s' % (where, variants, row['planned_variants'], row['gap_id']))
                if row['candidate'] == 'conditional' and not str(job.get('condition_met', '')).strip():
                    errors.append('%s: row %s is conditional, the job must state condition_met' % (where, row['gap_id']))
        else:
            errors.append('%s: purpose must be candidate or tooling_test' % where)
        gaf = dict(preset['gaf'])
        for key in ('duration', 'steps', 'cfg', 'bpm'):
            if key in job:
                if key not in CLI_PARAMS[preset['kind']]:
                    errors.append('%s: %s is not a %s command-line parameter' % (where, key, preset['kind']))
                gaf[key] = job[key]
        if preset['kind'] == 'music' and not MUSIC_SECONDS[0] <= gaf.get('duration', 0) <= MUSIC_SECONDS[1]:
            errors.append('%s: music duration must be %d..%d s (gaf help)' % (where, *MUSIC_SECONDS))
        cover = job.get('cover')
        if cover is not None:
            if preset['kind'] != 'music':
                errors.append('%s: cover is a music option' % where)
            if variants != 1:
                errors.append('%s: a cover job is one take (variants must be 1)' % where)
            if not isinstance(cover, dict) or not str(cover.get('source', '')).strip() or str(cover['source']).startswith('/') or '..' in Path(str(cover['source'])).parts:
                errors.append('%s: cover.source is a path relative to the candidate store' % where)
            elif not re.fullmatch(r'[0-9a-f]{64}', str(cover.get('source_sha256', ''))):
                errors.append('%s: cover.source_sha256 must record the source file (64 hex digits)' % where)
            elif not isinstance(cover.get('length_s'), (int, float)) or cover['length_s'] <= 0:
                errors.append('%s: cover.length_s must state how long the source is' % where)
            else:
                for key in ('strength', 'noise'):
                    if key in cover and not (isinstance(cover[key], (int, float)) and 0 <= cover[key] <= 1):
                        errors.append('%s: cover.%s must be a number from 0 to 1' % (where, key))
        base_seed = job.get('seed', derive_seed(jid))
        prompt = preset['prompt']['template'].replace('{subject}', subject)
        for i in range(variants):
            vid = jid if variants == 1 else '%s-v%d' % (jid, i + 1)
            seed = base_seed + i
            if vid in seen_ids:
                errors.append('%s: duplicate job id %s' % (where, vid))
            seen_ids.add(vid)
            argv = [preset['kind'], prompt]
            if preset['kind'] == 'sfx':
                argv += ['--backend', 'sa3', '--duration', num(gaf['duration']), '--steps', num(gaf['steps']), '--cfg', num(gaf['cfg'])]
            elif isinstance(cover, dict) and 'source' in cover:      # cover: gaf keeps the length of the source, so no --duration
                argv += (['--bpm', num(gaf['bpm'])] if 'bpm' in gaf else []) + ['--cover', COVER_TOKEN, '--cover-strength', num(cover.get('strength', 0.8))]
                argv += (['--noise-strength', num(cover['noise'])] if 'noise' in cover else [])
            else:
                argv += ['--duration', num(gaf['duration'])] + (['--steps', num(gaf['steps'])] if 'steps' in gaf else []) + (['--bpm', num(gaf['bpm'])] if 'bpm' in gaf else [])
            argv += ['--seed', str(seed)]
            if tuple(argv) in seen_requests:                    # the whole command: the same prompt and seed with another cfg is a different request
                errors.append('%s: identical gaf command already planned' % where)
            seen_requests.add(tuple(argv))
            stage = stages.get(preset['license']['ref'], '?')
            record = {'id': vid, 'purpose': purpose, 'gap_id': job.get('gap_id', ''), 'condition_met': job.get('condition_met', ''), 'pack': preset['pack'],
                         'preset': job['preset'], 'preset_version': preset['version'], 'preset_sha256': preset['_sha256'], 'kind': preset['kind'], 'generator': preset['generator'],
                         'subject': subject, 'prompt': prompt, 'seed': seed, 'duration_s': gaf['duration'], 'gaf_argv': argv, 'license_ref': preset['license']['ref'],
                         'license_stage': stage, 'min_free_mib': preset['vram']['min_free_mib'], 'playback': preset['playback'],
                         'out_rel': ('_test/%s' % vid) if purpose == 'tooling_test' else 'candidates/%s/%s' % (preset['pack'], vid)}
            for key in ('piece', 'take'):                       # S4-07 ledger grouping; absent keys keep every earlier plan hash unchanged
                if key in job:
                    record[key] = job[key]
            if isinstance(cover, dict) and 'source' in cover:
                record['cover'] = {k: cover[k] for k in ('source', 'source_sha256', 'length_s', 'strength', 'noise') if k in cover}
                record['duration_s'] = cover['length_s']
            plan.append(record)
    if jobs_doc.get('schema') != 'rr-gaf-jobs/1':
        errors.append('jobs file: schema must be rr-gaf-jobs/1')
    return errors, plan


def plan_hash(plan):
    return sha256_text(json.dumps(plan, sort_keys=True, ensure_ascii=False, separators=(',', ':')))


def gaf_env_facts(gaf):
    """Read-only facts about the gaf checkout and its global config; recorded per job, never changed."""
    cfg_path, wrapper = gaf / 'config/gaf.json', gaf / 'scripts/gaf'
    cfg = json.loads(cfg_path.read_text(encoding='utf-8'))
    head = subprocess.run(['git', '-C', str(gaf), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip()
    facts = {'gaf_commit': head, 'gaf_config_sha256': hashlib.sha256(cfg_path.read_bytes()).hexdigest(), 'gaf_wrapper_sha256': hashlib.sha256(wrapper.read_bytes()).hexdigest(),
             'gaf_config': {k: cfg.get(k) for k in ('music', 'sfx', 'ffmpeg')}, 'generators': {}}
    for name, rel in (('acestep.cpp', 'tools/acestep.cpp'), ('sa3.cpp', 'tools/sa3.cpp')):
        d = gaf / rel
        models = {p.name: p.stat().st_size for p in sorted((d / 'models').glob('*')) if p.is_file()} if (d / 'models').is_dir() else {}
        facts['generators'][name] = {'commit': subprocess.run(['git', '-C', str(d), 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(), 'model_bytes': models}
    facts['output_root'] = str(Path(cfg.get('output_root') or gaf / 'output').expanduser())
    return facts


class queue_lock:
    """One run at a time on this machine's GPU for Riff-Racers jobs, whatever the candidate root. gaf itself only checks `pgrep` for its own generators, which two starting runs can both pass."""
    def __init__(self, root, wait_seconds):
        self.path, self.wait = Path(root) / LOCK_NAME, wait_seconds

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.fh = open(self.path, 'a+')
        deadline = time.time() + self.wait
        while True:
            try:
                fcntl.flock(self.fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except OSError:
                if time.time() >= deadline:
                    self.fh.seek(0)
                    holder = self.fh.read().strip()
                    self.fh.close()
                    raise QueueBusy('another Riff-Racers GAF run holds the queue (%s)' % (holder or 'no holder recorded'))
                time.sleep(min(2, self.wait))
        self.fh.seek(0)
        self.fh.truncate()
        self.fh.write('pid %d since %s' % (os.getpid(), time.strftime('%Y-%m-%dT%H:%M:%S')))
        self.fh.flush()
        return self

    def __exit__(self, *_):
        fcntl.flock(self.fh, fcntl.LOCK_UN)
        self.fh.close()


def quality_metrics(gaf, wav):
    p = subprocess.run([sys.executable, str(gaf / 'scripts/gaf-quality.py'), str(wav)], capture_output=True, text=True, timeout=180)
    try:
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return {'error': (p.stderr or p.stdout).strip()[-300:]}


def gaf_output_dir(env, kind):
    return Path(env['output_root']) / ('music' if kind == 'music' else 'sfx')


def listing(directory):
    return {p.name for p in directory.iterdir()} if directory.is_dir() else set()


def clean_log(text):
    """The full gaf output, readable in a file: no colour codes, no home path."""
    return re.sub(r'/home/[A-Za-z0-9_.-]+', '~', re.sub(r'\x1b\[[0-9;]*m', '', text))


def failed(record, root, log=''):
    """A failed job leaves its diagnosis next to the queue, not in the candidate folders."""
    d = Path(root) / 'failed'
    d.mkdir(parents=True, exist_ok=True)
    (d / (record['job_id'] + '.gaf.log')).write_text(log, encoding='utf-8')
    (d / (record['job_id'] + '.job.json')).write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    return record


def run_job(job, *, gaf, root, env, smi, quality, timeout=900):
    """One job, one gaf call. Returns the sidecar dict (also written); status DONE | BLOCKED | FAILED | SKIPPED."""
    out_dir = Path(root) / job['out_rel']
    sidecar_path = out_dir / (job['id'] + '.job.json')
    if sidecar_path.is_file() and json.loads(sidecar_path.read_text(encoding='utf-8')).get('result', {}).get('status') == 'DONE':
        return {'job_id': job['id'], 'result': {'status': 'SKIPPED', 'reason': 'already done: %s' % job['out_rel']}}
    argv = list(job['gaf_argv'])
    if job.get('cover'):
        source = Path(root) / job['cover']['source']
        if not source.is_file() or gaf_preflight.sha256(source) != job['cover']['source_sha256']:
            return {'job_id': job['id'], 'result': {'status': 'BLOCKED', 'reason': 'cover source %s is missing or differs from the recorded sha256' % job['cover']['source']}}
        argv = [str(source) if a == COVER_TOKEN else a for a in argv]
    start = smi('memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu')
    reason = gaf_smoke.precheck(start[2] if start else None, gaf_smoke.running_generators(), job['min_free_mib'])
    if reason:
        return {'job_id': job['id'], 'result': {'status': 'BLOCKED', 'reason': reason}}
    source_dir = gaf_output_dir(env, job['kind'])
    before = listing(source_dir)
    stop, rows = threading.Event(), []
    threading.Thread(target=gaf_smoke.sample_gpu, args=(stop, rows), daemon=True).start()
    t0 = time.time()
    try:
        proc = subprocess.run([str(gaf / 'scripts/gaf'), *argv], capture_output=True, text=True, timeout=timeout)
    finally:
        stop.set()
    wall = time.time() - t0
    full_log = clean_log(proc.stdout + proc.stderr)
    new = sorted(listing(source_dir) - before)
    wavs = [n for n in new if n.endswith('.wav')]
    result = {'status': 'FAILED', 'gaf_exit': proc.returncode, 'wall_seconds': round(wall, 1), 'new_files': new}
    gpu = {'vram_free_before_mib': start[2], 'vram_used_before_mib': start[1], 'vram_used_peak_mib': max((r[1] for r in rows), default=None),
           'utilization_peak_pct': max((r[2] for r in rows), default=None), 'temperature_peak_c': max((r[3] for r in rows), default=None), 'samples': len(rows)}
    if gpu['vram_used_peak_mib'] is not None:
        gpu['vram_added_mib'] = gpu['vram_used_peak_mib'] - start[1]
    record = {'schema': 'rr-gaf-job/1', 'job_id': job['id'], 'job': job, 'environment': env, 'gpu': gpu, 'result': result,
              'review': {'technical': 'pending', 'listening': 'pending', 'license': job['license_stage'], 'approved': False, 'adoptable': job['purpose'] == 'candidate'},
              'log_tail': [re.sub(r'/home/[A-Za-z0-9_.-]+', '~', l) for l in (proc.stdout + proc.stderr).strip().splitlines()[-8:]]}
    if proc.returncode != 0 or len(wavs) != 1:
        result['reason'] = 'gaf exit %d, %d new WAV file(s)' % (proc.returncode, len(wavs))
        return failed(record, root, full_log)
    wav = source_dir / wavs[0]
    gaf_meta = wav.with_suffix('.meta.json')
    meta = json.loads(gaf_meta.read_text(encoding='utf-8')) if gaf_meta.is_file() else {}
    if meta.get('prompt') != job['prompt'] or meta.get('seed') != job['seed']:
        result['reason'] = 'attribution: the new WAV carries another prompt/seed (a manual gaf call during the run?)'
        return failed(record, root, full_log)
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / (job['id'] + '.wav')
    shutil.copy2(wav, target)
    shutil.copy2(gaf_meta, out_dir / (job['id'] + '.gaf.meta.json'))
    (out_dir / (job['id'] + '.gaf.log')).write_text(full_log, encoding='utf-8')
    measured = gaf_smoke.measure_wav(target)
    if measured['sha256'] != gaf_preflight.sha256(wav):
        result['reason'] = 'copy differs from the gaf output'
        return failed(record, root, full_log)
    measured['silent'] = measured['integrated_lufs'] is None or measured['integrated_lufs'] < -60
    result.update({'status': 'FAILED' if measured['silent'] else 'DONE', 'wav': target.name, 'gaf_original': wav.name, 'measured': measured,
                   'requested_duration_s': job['duration_s']})
    if measured['silent']:
        result['reason'] = 'silent output'
    if quality:
        result['quality'] = quality_metrics(gaf, target)
    if result['status'] != 'DONE':
        return failed(record, root, full_log)
    sidecar_path.write_text(json.dumps(record, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
    return record


def run_jobs(plan, *, gaf, root, smi=gaf_smoke.smi, wait_seconds=600, keep_going=False, quality=True):
    """Serial run under one queue lock. -> (exit_code, records)."""
    env = gaf_env_facts(gaf)
    records = []
    Path(root).mkdir(parents=True, exist_ok=True)
    with queue_lock(env['output_root'], wait_seconds):       # next to gaf's own output: one lock for every candidate root on this GPU
        for job in plan:
            rec = run_job(job, gaf=gaf, root=root, env=env, smi=smi, quality=quality)
            records.append(rec)
            line = {'time': time.strftime('%Y-%m-%dT%H:%M:%S'), 'job': rec['job_id'], 'status': rec['result']['status'], 'wall_seconds': rec['result'].get('wall_seconds'),
                    'vram_added_mib': rec.get('gpu', {}).get('vram_added_mib'), 'reason': rec['result'].get('reason', '')}
            with open(Path(root) / 'queue.log.jsonl', 'a', encoding='utf-8') as f:
                f.write(json.dumps(line, ensure_ascii=False) + '\n')
            status = rec['result']['status']
            if status in ('FAILED', 'BLOCKED') and not keep_going:
                break
    bad = [r for r in records if r['result']['status'] in ('FAILED', 'BLOCKED')]
    return (2 if any(r['result']['status'] == 'BLOCKED' for r in bad) else 1 if bad else 0), records


def default_root(gaf):
    return Path(os.environ.get('RR_GAF_ROOT') or Path(gaf) / 'output/riff-racers-s4')


def main(argv=None):
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('command', choices=['plan', 'run'])
    ap.add_argument('--jobs', default=str(JOBS_DEFAULT))
    ap.add_argument('--presets', action='append', default=None, help='preset folder, repeatable (default: gaf-presets/)')
    ap.add_argument('--gaf', default=str(GAF_DEFAULT))
    ap.add_argument('--root', default=None, help='candidate store (default: <gaf>/output/riff-racers-s4, or $RR_GAF_ROOT)')
    ap.add_argument('--only', default='', help='comma separated job ids')
    ap.add_argument('--out', default=None, help='plan: write the resolved plan as JSON')
    ap.add_argument('--keep-going', action='store_true')
    ap.add_argument('--wait-seconds', type=int, default=600)
    ap.add_argument('--no-quality', action='store_true')
    args = ap.parse_args(argv)
    gaf = Path(args.gaf).expanduser().resolve()
    jobs_doc = json.loads(Path(args.jobs).read_text(encoding='utf-8'))
    errors, plan = resolve(jobs_doc, load_presets(args.presets or [PRESET_DIR]), gap_matrix.read_csv(gap_matrix.CSV_DEFAULT), license_stages())
    if args.only:
        wanted = set(args.only.split(','))
        unknown = wanted - {j['id'] for j in plan}
        errors += ['--only: unknown job %s' % u for u in sorted(unknown)]
        plan = [j for j in plan if j['id'] in wanted]
    digest = plan_hash(plan)
    for e in errors:
        print('ERROR:', e, file=sys.stderr)
    for j in plan:
        print('%-28s %-8s %-6s seed %-10d %s' % (j['id'], j['kind'], j['license_stage'], j['seed'], 'gaf ' + ' '.join(json.dumps(a) if ' ' in a else a for a in j['gaf_argv'])[:150]))
    print('jobs: %d   %s' % (len(plan), 'plan INVALID (%d error(s), see above): no hash' % len(errors) if errors else 'plan_sha256: ' + digest))
    if args.command == 'plan':
        if args.out:
            Path(args.out).write_text(json.dumps({'plan_sha256': digest, 'jobs': plan}, indent=1, sort_keys=True, ensure_ascii=False) + '\n', encoding='utf-8')
        return 1 if errors else 0
    if errors:
        print('refused: the plan has errors', file=sys.stderr)
        return 1
    root = Path(args.root) if args.root else default_root(gaf)
    try:
        code, records = run_jobs(plan, gaf=gaf, root=root, wait_seconds=args.wait_seconds, keep_going=args.keep_going, quality=not args.no_quality)
    except QueueBusy as e:
        print('BLOCKED:', e, file=sys.stderr)
        return 3
    for r in records:
        print('%-28s %-8s %s' % (r['job_id'], r['result']['status'], r['result'].get('reason', '')))
    return code


if __name__ == '__main__':
    sys.exit(main())
