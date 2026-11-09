#!/usr/bin/env python3
"""Resumable, sequential local production. No generator code in the game."""
import argparse
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import shutil
import re

ROOT = Path(__file__).resolve().parents[2]
GAF = Path.home() / 'dev/github/game-audio-forge'
PROFILE = GAF / 'output/riff-racers-v2'
CATALOG = ROOT / 'docs/audio-production/catalog.json'


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n')
    temp.replace(path)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_catalog(catalog):
    seen=set()
    for cue in catalog['cues']:
        id=cue['id']
        if not re.fullmatch(r'[a-z][a-z0-9_]*',id) or id in seen:
            raise ValueError('invalid or duplicate audio ID: '+id)
        seen.add(id)
        if cue['group'] not in ('race','ui','ambience'):
            raise ValueError('unknown production group: '+id)
        if not 1<=len(cue['caption'])<=512:
            raise ValueError('caption must contain 1..512 characters: '+id)
        if not isinstance(cue['seed'],int) or cue['seed']<0 or not 10<=cue['duration_seconds']<=600:
            raise ValueError('invalid seed/duration: '+id)


def jobs(catalog):
    # Prove each style at short length before allocating long-form work.
    for cue in catalog['cues']:
        if cue['group'] == 'race':
            yield cue, 'style', 45, cue['seed'] + 10000
    for cue in catalog['cues']:
        if cue['group'] == 'race':
            for take in range(2):
                yield cue, 'AB'[take], cue['duration_seconds'], cue['seed'] + take * 100
        else:
            yield cue, 'A', cue['duration_seconds'], cue['seed']


def generate(dry_run=False, only=None):
    PROFILE.mkdir(parents=True, exist_ok=True)
    state = read(PROFILE / 'takes.json', {})
    failures = []
    with (PROFILE / 'generation.lock').open('w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        for cue, take, duration, seed in jobs(read(CATALOG)):
            key = cue['id'] + '_' + take
            if only and only not in key:
                continue
            request = dict(caption=cue['caption'], duration=duration, seed=seed,
                           backend='sa3' if cue['group'] == 'ambience' else 'acestep.cpp')
            fingerprint = hashlib.sha256(json.dumps(request, sort_keys=True).encode()).hexdigest()
            old = state.get(key, {})
            if old.get('request_sha256') == fingerprint and old.get('wav') and Path(old['wav']).is_file() and sha(Path(old['wav'])) == old.get('sha256'):
                print('RESUME', key, flush=True)
                continue
            print('GENERATE', key, duration, seed, flush=True)
            if dry_run:
                continue
            if shutil.disk_usage(PROFILE).free < 2 * 1024**3:
                raise RuntimeError('less than 2 GiB disk headroom; successful jobs retained')
            kind = 'sfx' if cue['group'] == 'ambience' else 'music'
            folder = GAF / 'output' / kind
            before = set(folder.glob('*.meta.json'))
            log = PROFILE / (key + '.log')
            # Pass arguments as argv, never interpolate captions into shell code.
            command = ['bash', '-c', 'source "$1/scripts/gaf-env"; shift; exec "$@"',
                       'gaf-production', str(GAF), str(GAF / 'scripts/gaf'), kind,
                       cue['caption'], '--duration', str(duration), '--seed', str(seed)]
            if kind == 'sfx':
                command += ['--backend', 'sa3']
            with log.open('w') as stream:
                result = subprocess.run(command, cwd=GAF, stdout=stream, stderr=subprocess.STDOUT)
            candidates = []
            for sidecar in set(folder.glob('*.meta.json')) - before:
                meta = read(sidecar)
                if meta.get('seed') == seed and meta.get('prompt') == cue['caption']:
                    candidates.append((sidecar, folder / meta['file']))
            if result.returncode or len(candidates) != 1:
                failures.append(key)
                state[key] = dict(request=request, request_sha256=fingerprint,
                                  status='blocked', log=str(log), exit_code=result.returncode)
            else:
                sidecar, wav = candidates[0]
                quality = subprocess.run([sys.executable, str(GAF / 'scripts/gaf-quality.py'), str(wav)],
                                         capture_output=True, text=True)
                try:
                    metrics = json.loads(quality.stdout)
                except ValueError:
                    metrics = {'error': quality.stderr}
                state[key] = dict(request=request, request_sha256=fingerprint, wav=str(wav),
                                  sidecar=str(sidecar), sha256=sha(wav), metrics=metrics,
                                  status='provisional', log=str(log))
                print('SAVED', key, str(wav), flush=True)
            write(PROFILE / 'takes.json', state)
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('phase', choices=['scan', 'generate', 'prepare', 'integrate', 'validate', 'all'])
    parser.add_argument('--dry-run', action='store_true')
    parser.add_argument('--only')
    args = parser.parse_args()
    validate_catalog(read(CATALOG))
    phases = ['scan', 'generate', 'prepare', 'integrate', 'validate'] if args.phase == 'all' else [args.phase]
    for phase in phases:
        if phase == 'scan':
            print(json.dumps(dict(project=str(ROOT), gaf=str(GAF), archive=str(PROFILE),
                                  cues=len(read(CATALOG)['cues']), takes=read(PROFILE / 'takes.json', {})), indent=2))
        elif phase == 'generate':
            if generate(args.dry_run, args.only):
                raise SystemExit('Some generation jobs failed; see takes.json. Successful takes retained.')
        elif args.dry_run:
            print('DRY RUN', phase)
        else:
            from prepare import prepare, integrate, validate
            {'prepare': prepare, 'integrate': integrate, 'validate': validate}[phase]()

if __name__ == '__main__':
    main()
