"""Runs the Lua tests of ./tools/validate: one Lua state per module, several modules at a time.

The old validate.py concatenated all modules into two Lua chunks and ran them one after another (about half an hour of CPU in one
thread). Every module is independent (each passes on its own), so each one now gets its own Lua state in its own process and a pool runs
several at once. Nothing is skipped in the full run; `quick` leaves out the SLOW simulation soak tests (lua_modules.SLOW) and says so.

    RIFF_VALIDATE_JOBS=<n>   number of modules run at the same time (default: validation.default_jobs(), 1 = one after another)
"""
import json
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import lua_modules

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent

# What the two old chunks shared implicitly: the global `hash` stub from tests/shell.lua and the atan2 shim from tests/gameplay.lua.
PRELUDE = ("hash=hash or function(value) return value end\n"
           "math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end\n")


def default_jobs():
    env = os.environ.get('RIFF_VALIDATE_JOBS')
    if env:
        return max(1, int(env))
    return min(8, max(2, (os.cpu_count() or 4) // 3))


def run_source(source):
    """Run Lua source in a fresh interpreter process (tools/validation/lua.py picks the same Lua as before). Returns (returncode, output, seconds)."""
    code = "import sys;sys.path.insert(0,%r);import lua;sys.exit(lua.run(sys.stdin.read()))" % str(HERE)
    start = time.monotonic()
    result = subprocess.run([sys.executable, '-c', code], input=source, cwd=ROOT, capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr, time.monotonic() - start


def syntax_source(sources):
    return '\n'.join('assert(loadfile(' + json.dumps(str(p.relative_to(ROOT))) + '))' for p in sources)


def build_jobs(sources, world_check, quick, deep=False):
    """[(label, source)] in the order the old chunks ran. Base jobs first (syntax of every game source, world config, gameplay.lua and the
    two shell contract files), then every module as `require 'tests.<name>'`."""
    require = lambda name: PRELUDE + "package.path='./?.lua;'..package.path\nrequire 'tests.%s'" % name
    jobs = [('syntax+world', syntax_source(sources) + '\n' + world_check)]
    if not (quick and 'gameplay' in lua_modules.SLOW):
        jobs.append(('gameplay', PRELUDE + (ROOT / 'tests/gameplay.lua').read_text()))
    for name in lua_modules.CORE:
        if quick and name in lua_modules.SLOW: continue
        if name == 'tracks':
            depth = json.dumps('deep' if deep else 'smoke')
            jobs += [('tracks:' + shard, 'RIFF_TRACKS_ONLY=%s\nRIFF_TRACKS_DEPTH=%s\n' % (json.dumps(shard), depth) + require(name))
                     for shard in lua_modules.TRACK_SHARDS]
        else:
            jobs.append((name, require(name)))
    jobs.append(('shell', (ROOT / 'tests/shell.lua').read_text() + '\n' + (ROOT / 'tests/input_devices.lua').read_text()))
    jobs += [(name, require(name)) for name in lua_modules.UI if not (quick and name in lua_modules.SLOW)]
    return jobs


def run(sources, world_check, quick=False, jobs=None, deep=False):
    """Returns 0 when every module passed. Prints each module's output in the old order, then a timing summary."""
    todo = build_jobs(sources, world_check, quick, deep)
    workers = jobs or default_jobs()
    skipped = list(lua_modules.SLOW) if quick else []
    started = time.monotonic()
    # Longest jobs first so the slow simulations start at once and do not end up alone at the tail; the output keeps the old order.
    def expected(job):
        label = job[0].split(':')[0]
        return lua_modules.SLOW.get(label, 0) / (len(lua_modules.TRACK_SHARDS) if label == 'tracks' else 1)
    order = sorted(range(len(todo)), key=lambda i: -expected(todo[i]))
    with ThreadPoolExecutor(workers) as pool:
        done = list(pool.map(lambda i: (todo[i][0],) + run_source(todo[i][1]), order))
    results = [None] * len(todo)
    for position, result in zip(order, done): results[position] = result
    wall = time.monotonic() - started
    failed = [r for r in results if r[1] != 0]
    for label, code, output, seconds in results:
        if code == 0:
            text = output.strip()
            if text:
                print(text)
    for label, code, output, seconds in failed:
        print('\nFAIL: Lua module %s (exit %d)\n%s' % (label, code, output.strip()))
    cpu = sum(r[3] for r in results)
    slowest = sorted(results, key=lambda r: -r[3])[:3]
    print('LUA SUITE %s: %d modules in %.0f s wall (%.0f s of CPU time, %d at a time); slowest: %s' % (
        'FAIL' if failed else 'PASS', len(results), wall, cpu, workers,
        ', '.join('%s %.0f s' % (r[0], r[3]) for r in slowest)))
    if not quick:
        print('TRACKS: AI field race over %s' % ('the production length (--deep)' if deep else 'ONE lap per track (default; --deep runs the production length)'))
    if quick:
        print('QUICK: skipped %d slow simulation modules (lua_modules.SLOW); the full run and every release run them' % len(skipped))
    return 1 if failed else 0
