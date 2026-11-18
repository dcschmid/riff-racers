#!/usr/bin/env python3
"""Runs the Python tests of ./tools/validate: one process per tests/test_*.py file, several at a time.

`python -m unittest discover` ran all 45 files in one process, one after another. The files are independent (each also passes on its
own), so they now run in a process pool; the output is the same `Ran N tests ... OK`. `--quick` leaves out the files listed in
QUICK_SKIP (long simulation or media tests, measured 2026-11-12) and says so.

    run_unittests.py [--quick] [--jobs N]        (jobs default: RIFF_VALIDATE_JOBS or half of the validation default)
"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import lua_suite

# Seconds per file measured on 2026-11-12 (isolated, 6 files at a time, nice 19); only files of 20 s or more are skipped by --quick.
QUICK_SKIP = {'test_collision_audit': 95, 'test_blender_art_pipeline': 37}


def main(argv):
    quick = '--quick' in argv
    jobs = int(argv[argv.index('--jobs') + 1]) if '--jobs' in argv else max(2, lua_suite.default_jobs() // 2)
    files = sorted(p.stem for p in (ROOT / 'tests').glob('test_*.py'))
    skipped = [f for f in files if quick and f in QUICK_SKIP]
    files = [f for f in files if f not in skipped]
    started = time.monotonic()

    def one(name):
        begin = time.monotonic()
        result = subprocess.run([sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-p', name + '.py'], cwd=ROOT, capture_output=True, text=True)
        return name, result.returncode, result.stdout + result.stderr, time.monotonic() - begin

    with ThreadPoolExecutor(jobs) as pool:
        results = list(pool.map(one, files))
    total = 0
    failed = []
    for name, code, output, seconds in results:
        match = re.search(r'^Ran (\d+) tests?', output, re.M)
        total += int(match.group(1)) if match else 0
        if code != 0:
            failed.append((name, output))
    for name, output in failed:
        print('FAIL: tests/%s.py\n%s' % (name, output.strip()))
    wall = time.monotonic() - started
    slowest = sorted(results, key=lambda r: -r[3])[:3]
    print('Ran %d tests in %.0fs (%d files, %d at a time; slowest: %s)' % (
        total, wall, len(files), jobs, ', '.join('%s %.0f s' % (r[0], r[3]) for r in slowest)))
    if quick and skipped:
        print('QUICK: skipped %d long test files (%s); the full run and every release run them' % (len(skipped), ', '.join(skipped)))
    print('FAILED (%d file%s)' % (len(failed), '' if len(failed) == 1 else 's') if failed else 'OK')
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
