#!/usr/bin/env python3
"""Game Audio Forge preflight (Sprint 4, S4-04). Read-only: starts no generator, no GPU job, writes only --out.

Establishes, with commands that can be repeated, what the local GAF setup really is:
  * the GAF repository (commit, branch, remote, tracked changes, untracked paths) and its documentation/config/preset hashes
  * the generator checkouts (acestep.cpp, sa3.cpp, audiogen.cpp): commit, remote, LICENSE file present or missing (hash)
  * the built binaries (size, hash, unresolved shared libraries) and the model files (size, SHA-256) against the record of the 2026-11-08 production
  * CUDA toolkit, NVIDIA driver and the RTX 5070: name, VRAM total/used/free, utilisation and the processes that hold the GPU, and the kernel log since boot
  * `gaf help` / `gaf status` as the CLI reports them

    python3 tools/audio_pipeline/gaf_preflight.py [--gaf ~/dev/github/game-audio-forge] [--out docs/engineering/audio-sprint-4/gaf-preflight.json]

Nothing here assumes a component exists: a missing file is reported as MISSING. `nvidia-smi` runs under a hard timeout (the NVIDIA driver hung once on this machine).
"""
import argparse, concurrent.futures, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOME = str(Path.home())
VRAM_NEED_MIB = 4600            # GAF README: a music generation takes about 4.5 GB VRAM
GENERATORS = {'acestep.cpp': 'tools/acestep.cpp', 'sa3.cpp': 'tools/sa3.cpp', 'audiogen.cpp': 'tools/audiogen.cpp'}
BINARIES = {'ace-lm': 'tools/acestep.cpp/build/ace-lm', 'ace-synth': 'tools/acestep.cpp/build/ace-synth', 'ace-server': 'tools/acestep.cpp/build/ace-server',
            'sa3-generate': 'tools/sa3.cpp/build-cuda/bin/sa3-generate', 'dasheng-audiogen': 'tools/audiogen.cpp/build-cuda/dasheng-audiogen'}
MODEL_DIRS = {'acestep.cpp': 'tools/acestep.cpp/models', 'sa3.cpp': 'tools/sa3.cpp/models', 'audiogen.cpp': 'tools/audiogen.cpp/models'}


def sanitize(text, gaf=None):
    """No home path and no user name in a published file."""
    if gaf:
        text = text.replace(str(gaf), '<gaf>')
    text = text.replace(str(ROOT), '<repo>').replace(HOME, '~')
    return re.sub(r'/home/[A-Za-z0-9_.-]+', '~', text)


def run(cmd, timeout=60, env=None, cwd=None):
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env, cwd=cwd)
        return p.returncode, (p.stdout or '') + (p.stderr or '')
    except subprocess.TimeoutExpired:
        return 124, 'TIMEOUT after %s s' % timeout
    except FileNotFoundError:
        return 127, 'NOT FOUND: ' + cmd[0]


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(1 << 22), b''):
            h.update(block)
    return h.hexdigest()


def git(repo, *args):
    code, out = run(['git', '-C', str(repo), *args])
    return out.strip() if code == 0 else None


def compare_models(found, recorded):
    """found: {name: {bytes, sha256}}; recorded: {name: {bytes, sha256}} (docs/audio-production/environment.json). Returns per file the verdict."""
    out = {}
    for name, f in sorted(found.items()):
        r = recorded.get(name)
        if r is None:
            out[name] = 'NOT IN PRODUCTION RECORD'
        elif r['sha256'] == f['sha256'] and r['bytes'] == f['bytes']:
            out[name] = 'IDENTICAL'
        else:
            out[name] = 'DIFFERS'
    for name in sorted(set(recorded) - set(found)):
        out[name] = 'RECORDED BUT MISSING'
    return out


def vram_verdict(free_mib, need_mib=VRAM_NEED_MIB):
    if free_mib is None:
        return 'NOT MEASURED'
    return 'ENOUGH' if free_mib >= need_mib else 'TOO LITTLE (%d MiB free, %d MiB needed)' % (free_mib, need_mib)


def repo_facts(gaf):
    facts = {'path': '<gaf>', 'head': git(gaf, 'rev-parse', 'HEAD'), 'branch': git(gaf, 'rev-parse', '--abbrev-ref', 'HEAD'),
             'remote': git(gaf, 'remote', 'get-url', 'origin'), 'last_commit': git(gaf, 'log', '-1', '--format=%h %ad %s', '--date=short')}
    status = run(['git', '-C', str(gaf), 'status', '--short'])[1].rstrip('\n')          # raw: git() strips, which would eat the leading blank of ' M file'
    facts['tracked_changes'] = [l for l in status.splitlines() if l and not l.startswith('??')]
    facts['untracked'] = [l[3:] for l in status.splitlines() if l.startswith('??')]
    files = {}
    for rel in ['scripts/gaf', 'scripts/gaf-env', 'scripts/setup.sh', 'config/gaf.json', 'docs/LICENSES.md', 'docs/SETUP.md', 'docs/PROMPTING.md', 'README.md',
                *sorted(str(p.relative_to(gaf)) for p in (gaf / 'presets').rglob('*.json'))]:
        p = gaf / rel
        files[rel] = sha256(p) if p.is_file() else 'MISSING'
    facts['file_sha256'] = files
    facts['presets'] = sorted(k for k in files if k.startswith('presets/'))
    cfg = gaf / 'config/gaf.json'
    if cfg.is_file():
        c = json.loads(cfg.read_text())
        facts['config'] = {'music': {k: c['music'].get(k) for k in ('lm_model', 'synth_model', 'duration', 'device', 'output_format')},
                           'sfx': {k: c['sfx'].get(k) for k in ('backend', 'encoding', 'steps', 'duration', 'device')}, 'ffmpeg': c.get('ffmpeg')}
    out = gaf / 'output'
    facts['output_dir'] = {'exists': out.is_dir(), 'top_level': sorted(p.name for p in out.iterdir()) if out.is_dir() else []}
    return facts


def generator_facts(gaf):
    out = {}
    for name, rel in GENERATORS.items():
        d = gaf / rel
        if not d.is_dir():
            out[name] = 'MISSING'
            continue
        lic = sorted(p.name for p in d.iterdir() if re.match(r'(?i)(licen[sc]e|copying)', p.name))
        entry = {'commit': git(d, 'rev-parse', 'HEAD'), 'describe': git(d, 'describe', '--tags', '--always'), 'remote': git(d, 'remote', 'get-url', 'origin'),
                 'tracked_changes': len([l for l in (git(d, 'status', '--short') or '').splitlines() if l and not l.startswith('??')]),
                 'license_files': {n: {'sha256': sha256(d / n), 'first_line': (d / n).read_text(errors='replace').strip().splitlines()[0] if (d / n).stat().st_size else ''} for n in lic},
                 'submodules': [l.strip() for l in (git(d, 'submodule', 'status') or '').splitlines()]}
        if not lic:
            entry['license_files'] = 'NONE: no LICENSE/COPYING file in the checkout'
        out[name] = entry
    return out


def binary_facts(gaf):
    libdirs = ['tools/cuda/cuda-12.8/lib64', 'tools/acestep.cpp/build', 'tools/sa3.cpp/build-cuda', 'tools/sa3.cpp/build-cuda/ggml/src', 'tools/sa3.cpp/build-cuda/ggml/src/ggml-cuda',
               'tools/audiogen.cpp/build-cuda', 'tools/audiogen.cpp/build-cuda/third_party/ggml/src', 'tools/audiogen.cpp/build-cuda/third_party/ggml/src/ggml-cuda']
    env = {**os.environ, 'LD_LIBRARY_PATH': ':'.join(str(gaf / d) for d in libdirs) + ':' + os.environ.get('LD_LIBRARY_PATH', '')}
    out = {}
    for name, rel in BINARIES.items():
        p = gaf / rel
        if not p.is_file() or not os.access(p, os.X_OK):
            out[name] = 'MISSING'
            continue
        code, ldd = run(['ldd', str(p)], env=env)
        out[name] = {'path': rel, 'bytes': p.stat().st_size, 'sha256': sha256(p), 'built': time.strftime('%Y-%m-%d %H:%M', time.localtime(p.stat().st_mtime)),
                     'unresolved_libraries': sorted(set(re.findall(r'(\S+) => not found', ldd)))}
    return out


def model_facts(gaf, record_path):
    recorded = {}
    if record_path.is_file():
        for gen in json.loads(record_path.read_text()).get('generators', {}).values():
            recorded.update(gen.get('models', {}))
    files = [(g, p) for g, rel in MODEL_DIRS.items() if (gaf / rel).is_dir() for p in sorted((gaf / rel).iterdir()) if p.suffix in ('.gguf', '.model')]
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
        hashes = list(pool.map(lambda gp: sha256(gp[1]), files))
    out = {}
    for (g, p), h in zip(files, hashes):
        out.setdefault(g, {})[p.name] = {'bytes': p.stat().st_size, 'sha256': h}
    # the record lists the models of acestep.cpp and sa3.cpp together: judge each file against it, and report recorded files that no directory holds
    flat = {n: m for found in out.values() for n, m in found.items()}
    return {'files': out, 'against_production_record': compare_models(flat, recorded), 'production_record_models': len(recorded)}


def gpu_facts():
    out = {}
    code, text = run(['sh', '-c', 'cat /proc/driver/nvidia/version 2>&1 | head -1'], timeout=10)
    out['kernel_module'] = sanitize(text.strip())
    code, text = run(['sh', '-c', 'journalctl -k -b --no-pager 2>/dev/null | grep -c "NVRM"'], timeout=20)
    out['nvrm_messages_since_boot'] = int(text.strip() or 0) if text.strip().isdigit() else 'NOT MEASURED'
    code, text = run(['nvidia-smi', '--query-gpu=name,memory.total,memory.used,memory.free,driver_version,compute_cap,utilization.gpu,temperature.gpu', '--format=csv,noheader,nounits'], timeout=20)
    if code == 0 and text.count(',') >= 7:
        v = [x.strip() for x in text.strip().splitlines()[0].split(',')]
        out['gpu'] = {'name': v[0], 'vram_total_mib': int(v[1]), 'vram_used_mib': int(v[2]), 'vram_free_mib': int(v[3]), 'driver': v[4], 'compute_capability': v[5],
                      'utilization_pct': int(v[6]), 'temperature_c': float(v[7])}
        out['vram_verdict_for_music'] = vram_verdict(int(v[3]))
        code2, apps = run(['nvidia-smi', '--query-compute-apps=pid,process_name,used_memory', '--format=csv,noheader,nounits'], timeout=20)
        out['compute_apps'] = [{'process': os.path.basename(x.split(',')[1].strip()), 'vram_mib': int(x.split(',')[2])} for x in apps.strip().splitlines() if x.count(',') == 2] if code2 == 0 else 'NOT MEASURED'
    else:
        out['gpu'] = 'NOT MEASURED (nvidia-smi: exit %s: %s)' % (code, sanitize(text.strip())[:120])
    return out


def cli_facts(gaf):
    env_script = gaf / 'scripts/gaf-env'
    out = {}
    for sub in ('help', 'status'):
        code, text = run(['bash', '-c', 'source "%s" >/dev/null 2>&1; timeout -s KILL 60 "%s/scripts/gaf" %s' % (env_script, gaf, sub)], timeout=90)
        out[sub] = {'exit': code, 'lines': len(text.splitlines()), 'head': sanitize(text, gaf).splitlines()[:6] if sub == 'help' else sanitize(text, gaf).splitlines()}
    code, text = run(['bash', '-c', 'source "%s" >/dev/null 2>&1; nvcc --version 2>&1 | tail -2' % env_script], timeout=30)
    out['nvcc'] = text.strip().splitlines()
    code, text = run(['ffmpeg', '-version'], timeout=10)
    out['ffmpeg'] = text.splitlines()[0] if code == 0 else 'MISSING'
    return out


def drift(gaf, record_path):
    if not record_path.is_file():
        return 'NO PRODUCTION RECORD'
    rec = json.loads(record_path.read_text())
    out = {'gaf_commit_recorded': rec.get('gaf_commit')}
    head = git(gaf, 'rev-parse', 'HEAD')
    anc = run(['git', '-C', str(gaf), 'merge-base', '--is-ancestor', rec.get('gaf_commit', ''), 'HEAD'])[0] == 0
    out['recorded_commit_is_ancestor_of_head'] = anc
    out['gaf_head_now'] = head
    for name, g in rec.get('generators', {}).items():
        d = gaf / GENERATORS.get(name, 'tools/' + name)
        now = git(d, 'rev-parse', 'HEAD') if d.is_dir() else None
        out[name] = {'recorded': g.get('commit'), 'now': now, 'same': g.get('commit') == now}
    return out


def main():
    ap = argparse.ArgumentParser(description=(__doc__ or '').split('\n')[0])
    ap.add_argument('--gaf', default=os.environ.get('GAF_HOME', str(Path.home() / 'dev/github/game-audio-forge')))
    ap.add_argument('--out', default=str(ROOT / 'docs/engineering/audio-sprint-4/gaf-preflight.json'))
    ap.add_argument('--skip-gpu', action='store_true', help='do not call nvidia-smi (tests)')
    args = ap.parse_args()
    gaf = Path(args.gaf).expanduser().resolve()
    if not gaf.is_dir():
        print('BLOCKED: GAF directory not found', file=sys.stderr)
        return 2
    record = ROOT / 'docs/audio-production/environment.json'
    report = {'tool': 'tools/audio_pipeline/gaf_preflight.py', 'checked_utc': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()), 'repository': repo_facts(gaf),
              'generators': generator_facts(gaf), 'binaries': binary_facts(gaf), 'models': model_facts(gaf, record), 'production_drift': drift(gaf, record)}
    report['gpu'] = {'skipped': True} if args.skip_gpu else gpu_facts()
    report['cli'] = cli_facts(gaf) if (gaf / 'scripts/gaf').is_file() else 'MISSING scripts/gaf'
    text = sanitize(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False), gaf)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text + '\n', encoding='utf-8')
    verdict = {'gaf_head': report['repository']['head'][:7] if report['repository']['head'] else None, 'untracked': report['repository']['untracked'],
               'binaries_missing': [k for k, v in report['binaries'].items() if v == 'MISSING'],
               'models_not_identical': {k: v for k, v in report['models']['against_production_record'].items() if v != 'IDENTICAL'},
               'generators_without_license': [k for k, v in report['generators'].items() if isinstance(v, dict) and isinstance(v['license_files'], str)]}
    if not args.skip_gpu and isinstance(report['gpu'].get('gpu'), dict):
        verdict['vram'] = report['gpu']['vram_verdict_for_music']
    print(json.dumps(verdict, indent=1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
