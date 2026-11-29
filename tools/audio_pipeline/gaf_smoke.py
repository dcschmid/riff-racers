#!/usr/bin/env python3
"""One short ACE-Step generation through `gaf music` as a CUDA smoke test (Sprint 4, S4-04). Opt-in: this tool DOES start a GPU job.

What it does, and nothing else:
  * refuses to start unless the RTX 5070 has enough free VRAM (default 4600 MiB, the GAF figure for a music generation) and no GAF generator already runs
  * runs ONE `gaf music "<prompt>" --duration N --seed S` (ACE-Step 1.5, licence status CLEAR in docs/engineering/audio-sprint-4/14-licenses.md)
  * samples nvidia-smi every 0.5 s (hard timeout per call) for the VRAM peak, utilisation and temperature
  * measures the new WAV (ffprobe, ffmpeg ebur128), its SHA-256 and the sidecar written by gaf, and checks that it is not silent
The WAV stays in game-audio-forge/output/ (git-ignored): it is a test artefact, never a project asset, and it is not copied into this repository.
No Stable Audio 3 (sfx) job is started: that chain is REVIEW until the Stability registration is confirmed (14-licenses.md L13).

    python3 -I tools/audio_pipeline/gaf_smoke.py [--duration 10] [--seed 4] [--out docs/engineering/audio-sprint-4/gaf-smoke.json]
"""
import argparse, hashlib, json, os, re, subprocess, sys, threading, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAF_DEFAULT = Path.home() / 'dev/github/game-audio-forge'
PROMPT = 'instrumental heavy metal riff test, galloping palm-muted guitars, steady double-kick drums, no vocals'
MIN_FREE_MIB = 4600
GENERATORS = ('ace-lm', 'ace-synth', 'sa3-generate', 'dasheng-audiogen')


def smi(query, timeout=10):
    try:
        p = subprocess.run(['nvidia-smi', f'--query-gpu={query}', '--format=csv,noheader,nounits'], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return None
    if p.returncode != 0:
        return None
    return [float(v) for v in p.stdout.strip().splitlines()[0].split(',')]


def precheck(free_mib, running, min_free=MIN_FREE_MIB):
    """None = go; otherwise the reason the job must not start."""
    if free_mib is None:
        return 'nvidia-smi gave no answer (driver?)'
    if running:
        return 'a GAF generator is already running: ' + ', '.join(sorted(running))
    if free_mib < min_free:
        return 'only %d MiB of VRAM free, %d MiB needed' % (free_mib, min_free)
    return None


def running_generators():
    found = set()
    for entry in Path('/proc').iterdir():
        if entry.name.isdigit():
            try:
                name = (entry / 'comm').read_text().strip()
            except OSError:
                continue
            if name in GENERATORS:
                found.add(name)
    return found


def new_files(before, after):
    return sorted(set(after) - set(before))


def sample_gpu(stop, rows):
    while not stop.is_set():
        v = smi('memory.used,utilization.gpu,temperature.gpu')
        if v:
            rows.append((time.time(), v[0], v[1], v[2]))
        stop.wait(0.5)


def measure_wav(path):
    probe = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_name,sample_rate,channels,duration', '-of', 'json', str(path)], capture_output=True, text=True).stdout)
    s = probe['streams'][0]
    text = subprocess.run(['ffmpeg', '-nostdin', '-hide_banner', '-nostats', '-i', str(path), '-af', 'ebur128=peak=true:framelog=quiet', '-f', 'null', '-'], capture_output=True, text=True).stderr
    lufs = re.search(r'Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+) LUFS', text)
    peak = re.search(r'True peak:\s*\n\s*Peak:\s*(-?[\d.]+) dBFS', text)
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return {'codec': s['codec_name'], 'sample_rate_hz': int(s['sample_rate']), 'channels': s['channels'], 'duration_s': round(float(s['duration']), 2), 'bytes': path.stat().st_size,
            'sha256': h.hexdigest(), 'integrated_lufs': float(lufs[1]) if lufs else None, 'true_peak_dbtp': float(peak[1]) if peak else None}


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--gaf', default=str(GAF_DEFAULT))
    ap.add_argument('--duration', type=int, default=10)
    ap.add_argument('--seed', type=int, default=4)
    ap.add_argument('--prompt', default=PROMPT)
    ap.add_argument('--min-free-mib', type=int, default=MIN_FREE_MIB)
    ap.add_argument('--out', default=str(ROOT / 'docs/engineering/audio-sprint-4/gaf-smoke.json'))
    args = ap.parse_args()
    gaf = Path(args.gaf).expanduser().resolve()
    start = smi('memory.total,memory.used,memory.free,utilization.gpu,temperature.gpu')
    reason = precheck(start[2] if start else None, running_generators(), args.min_free_mib)
    if reason:
        print('BLOCKED:', reason, file=sys.stderr)
        return 2
    music_dir = gaf / 'output/music'
    before = {p.name for p in music_dir.iterdir()} if music_dir.is_dir() else set()
    stop, rows = threading.Event(), []
    sampler = threading.Thread(target=sample_gpu, args=(stop, rows), daemon=True)
    sampler.start()
    t0 = time.time()
    cmd = 'source "%s/scripts/gaf-env" >/dev/null 2>&1; "%s/scripts/gaf" music "$GAF_PROMPT" --duration %d --seed %d' % (gaf, gaf, args.duration, args.seed)
    proc = subprocess.run(['bash', '-c', cmd], capture_output=True, text=True, env={**os.environ, 'GAF_PROMPT': args.prompt}, timeout=900)
    wall = time.time() - t0
    stop.set()
    sampler.join(5)
    new = new_files(before, {p.name for p in music_dir.iterdir()}) if music_dir.is_dir() else []
    wavs = [n for n in new if n.endswith('.wav')]
    report = {'tool': 'tools/audio_pipeline/gaf_smoke.py', 'command': 'gaf music "<prompt>" --duration %d --seed %d' % (args.duration, args.seed), 'prompt': args.prompt, 'exit_code': proc.returncode,
              'wall_seconds': round(wall, 1), 'gpu_before': dict(zip(('vram_total_mib', 'vram_used_mib', 'vram_free_mib', 'utilization_pct', 'temperature_c'), start)),
              'gpu_during': {'samples': len(rows), 'vram_used_peak_mib': max((r[1] for r in rows), default=None), 'utilization_peak_pct': max((r[2] for r in rows), default=None),
                             'temperature_peak_c': max((r[3] for r in rows), default=None)},
              'new_files': new, 'log_tail': [re.sub(r'/home/[A-Za-z0-9_.-]+', '~', l) for l in (proc.stdout + proc.stderr).strip().splitlines()[-12:]]}
    if report['gpu_during']['vram_used_peak_mib'] is not None:
        report['vram_added_by_job_mib'] = round(report['gpu_during']['vram_used_peak_mib'] - start[1], 0)
    if wavs:
        report['output'] = measure_wav(music_dir / wavs[0])
        report['output']['silent'] = report['output']['integrated_lufs'] is None or report['output']['integrated_lufs'] < -60
        side = music_dir / (wavs[0][:-4] + '.meta.json')
        if side.is_file():
            report['sidecar'] = json.loads(side.read_text())
    report['status'] = 'PASS' if proc.returncode == 0 and wavs and not report['output']['silent'] else 'FAIL'
    Path(args.out).write_text(re.sub(r'/home/[A-Za-z0-9_.-]+', '~', json.dumps(report, indent=1, sort_keys=True)) + '\n', encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('status', 'wall_seconds', 'gpu_during', 'vram_added_by_job_mib') if k in report}, indent=1))
    return 0 if report['status'] == 'PASS' else 1


if __name__ == '__main__':
    sys.exit(main())
