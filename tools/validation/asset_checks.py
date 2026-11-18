"""Parallel, cached GLB checks and a small fork-pool helper for tools/validation/validate.py.

The GLB inspection (art_quality.inspect over every processed GLB, 1800+ files parsed in pure Python) was 86 % of the Python stage of
`./tools/validate`. Each file is independent, so the inspections run in a process pool, and a result is stored under
build/validate-cache/assets/ keyed by the sha256 of the GLB (and of the animation clips it is checked against), the check parameters
and the sha256 of the checker code itself (art_quality.py, glb.py, this file): an unchanged asset is only ever inspected again after
the checker changed. Only successful inspections are cached, so a failing asset is re-checked on every run until it is fixed.
"""
import hashlib
import json
import multiprocessing
import os
import struct
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CACHE = ROOT / 'build/validate-cache/assets'
CODE_FILES = ('art_quality.py', 'glb.py', 'asset_checks.py')
_code_hash = None


def code_hash():
    global _code_hash
    if _code_hash is None:
        digest = hashlib.sha256()
        for name in CODE_FILES:
            digest.update((HERE / name).read_bytes())
        _code_hash = digest.hexdigest()
    return _code_hash


def file_hash(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cache_key(path, category, require_rig, clips, clip_names):
    digest = hashlib.sha256()
    for part in (code_hash(), file_hash(path), category, str(bool(require_rig)), json.dumps(sorted(clip_names or []))):
        digest.update(part.encode())
        digest.update(b'\0')
    for name in sorted(clips or {}):
        digest.update(name.encode() + b'=' + file_hash(clips[name]).encode() + b'\0')
    return digest.hexdigest()


def inspect_task(task):
    """Worker: ('ok', report, cached) or ('err', message, False) for one GLB. task = (path, category, require_rig, clips, clip_names, use_cache)."""
    path, category, require_rig, clips, clip_names, use_cache = task
    path = Path(path)
    key = cache_key(path, category, require_rig, clips, clip_names) if use_cache else None
    if key:
        entry = CACHE / (key + '.json')
        if entry.is_file():
            try:
                return 'ok', json.loads(entry.read_text()), True
            except (ValueError, OSError):
                pass
    from art_quality import inspect, check_driver_clips
    try:
        report = inspect(path, category, require_rig=require_rig)
        if clips:
            check_driver_clips(path, {name: Path(p) for name, p in clips.items()}, clip_names)
    except (ValueError, KeyError, IndexError, TypeError, struct.error, OSError) as exc:
        return 'err', 'invalid asset ' + str(path.relative_to(ROOT)) + ': ' + str(exc), False
    if key:
        CACHE.mkdir(parents=True, exist_ok=True)
        temporary = CACHE / (key + '.json.%d.tmp' % os.getpid())
        temporary.write_text(json.dumps(report))
        os.replace(temporary, CACHE / (key + '.json'))
    return 'ok', report, False


def pool(jobs):
    """A fork-based process pool (Linux): workers inherit the already imported modules, so functions of the main script can be mapped too."""
    return ProcessPoolExecutor(max_workers=jobs, mp_context=multiprocessing.get_context('fork'))


_job = None


def _call(index):
    function, items = _job
    return function(items[index])


def pmap(function, items, jobs, chunksize=1):
    """Like map(), in a fork pool. The function and the items are handed to the workers through a module global before the fork
    (so lambdas and closures work); only the integer index and the (picklable) result cross the process boundary."""
    global _job
    items = list(items)
    if jobs <= 1 or len(items) <= 1:
        return [function(item) for item in items]
    _job = (function, items)
    try:
        with pool(jobs) as executor:
            return list(executor.map(_call, range(len(items)), chunksize=chunksize))
    finally:
        _job = None


def inspect_all(tasks, jobs, use_cache=True):
    """Runs inspect_task for every task, keeping the order. Returns (results, stats)."""
    started = time.monotonic()
    tasks = [(*task, use_cache) for task in tasks]
    results = pmap(inspect_task, tasks, jobs, chunksize=8)
    hits = sum(1 for r in results if r[2])
    stats = dict(assets=len(results), cached=hits, inspected=len(results) - hits, seconds=time.monotonic() - started, jobs=jobs)
    return results, stats
