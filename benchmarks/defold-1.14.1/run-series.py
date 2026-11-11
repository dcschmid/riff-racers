#!/usr/bin/env python3
"""Interleaved A/B benchmark series (baseline 1.14.0 vs candidate 1.14.1), Level 1 only.

Both sides are clean worktrees of the SAME commit; the baseline differs by exactly the migration diff
(pin + 2 shader lines + licence/credits files). Each rep alternates which side runs first so thermal and
background drift hit both sides equally. A quiet gate waits for the machine before every run; whatever the
gate could not clean is flagged in the JSON (host.foreign_engines_max / host.other_cpu_pct) and never hidden.

Usage: run-series.py --baseline-root DIR --candidate-root DIR --out DIR
                     [--tracks iron_chorus,...] [--reps 3] [--warmup 30] [--measure 60]
                     [--include-static] [--max-wait 600]
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
ENGINE = 'build/engines/debug/combined/x86_64-linux/dmengine'
TRACKS = ['iron_chorus', 'razorline_riot', 'cathedral_of_ash', 'machine_reign', 'frostfire_run']


def busy_percent(seconds=6.0):
    def snap():
        f = [int(v) for v in Path('/proc/stat').read_text().splitlines()[0].split()[1:9]]
        return sum(f) - f[3] - f[4], sum(f)
    b0, t0 = snap(); time.sleep(seconds); b1, t1 = snap()
    return (b1 - b0) / (t1 - t0) * 100


FOREIGN_MARKERS = (b'tools/validate', b'bob.jar', b'tools/defold', b'/tools/validation/')


def foreign_engines(mine):
    """Other engines, validate runs and Bob builds on the machine (other sessions) - anything that is not this series."""
    count = 0
    for entry in Path('/proc').iterdir():
        if not entry.name.isdigit():
            continue
        try:
            argv = (entry / 'cmdline').read_bytes().split(b'\0')
            joined = b' '.join(argv)
            if any(m.encode() in joined for m in mine):
                continue
            if (argv and argv[0].endswith(b'dmengine')) or any(m in joined for m in FOREIGN_MARKERS):
                count += 1
        except OSError:
            continue
    return count


PAUSE_FILE = Path(os.environ.get('RIFF_SERIES_PAUSE', '/tmp/riff-series.pause'))


def quiet_gate(mine, max_wait, threshold):
    """Wait until no foreign engine runs and the machine is below `threshold` % busy; return (waited_s, ok, busy, engines)."""
    start = time.monotonic()
    while True:
        engines = foreign_engines(mine)
        busy = busy_percent() if engines == 0 else None
        if PAUSE_FILE.exists():           # the operator is running something of their own: hold the series (does not count against max_wait)
            start = time.monotonic()
            time.sleep(5)
            continue
        if engines == 0 and busy is not None and busy < threshold:
            return round(time.monotonic() - start), True, round(busy, 1), engines
        if time.monotonic() - start > max_wait:
            return round(time.monotonic() - start), False, None if busy is None else round(busy, 1), engines
        time.sleep(10)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--baseline-root', required=True); p.add_argument('--candidate-root', required=True)
    p.add_argument('--out', required=True); p.add_argument('--tracks', default=','.join(TRACKS))
    p.add_argument('--reps', type=int, default=3); p.add_argument('--warmup', type=int, default=30)
    p.add_argument('--measure', type=int, default=60); p.add_argument('--include-static', action='store_true')
    p.add_argument('--max-wait', type=int, default=600); p.add_argument('--busy-threshold', type=float, default=15.0)
    p.add_argument('--max-other-cpu', type=float, default=8.0, help='non-engine system CPU %% above which a run counts as loaded and is repeated')
    p.add_argument('--resolution', default='1280x800'); p.add_argument('--retries', type=int, default=5)
    a = p.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    roots = {'baseline': Path(a.baseline_root).resolve(), 'candidate': Path(a.candidate_root).resolve()}
    mine = [str(r) for r in roots.values()]
    # one private nested Xwayland for the whole series: real 1:1 pixels, no desktop scaling, no window manager
    n = 90
    while Path('/tmp/.X11-unix/X%d' % n).exists() or Path('/tmp/.X%d-lock' % n).exists():
        n += 1
    xway = subprocess.Popen(['Xwayland', ':%d' % n, '-geometry', a.resolution, '-noreset', '-ac'],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    display = ':%d' % n
    for _ in range(100):
        if Path('/tmp/.X11-unix/X%d' % n).exists():
            break
        time.sleep(.1)
    if xway.poll() is not None or not Path('/tmp/.X11-unix/X%d' % n).exists():
        raise SystemExit('nested Xwayland %s did not start (exit %s)' % (display, xway.poll()))
    scenarios = [(t, False) for t in a.tracks.split(',')]
    if a.include_static:
        scenarios.append(('iron_chorus', True))
    plan = []
    for track, static in scenarios:
        for rep in range(1, a.reps + 1):
            order = ('baseline', 'candidate') if rep % 2 else ('candidate', 'baseline')
            for side in order:
                plan.append((track, static, rep, side))
    status = out / 'series-status.jsonl'
    try:
        for index, (track, static, rep, side) in enumerate(plan, 1):
            name = ('grid12' if static else track)
            label = '%s_%s_r%d' % (side, name, rep)
            previous = json.loads((out / (label + '.json')).read_text()) if (out / (label + '.json')).exists() else {}
            def loaded(data):
                host = data.get('host', {})
                return bool(host.get('foreign_engines_max')) or (host.get('other_cpu_pct') or 0) > a.max_other_cpu
            if previous.get('valid') and not loaded(previous):
                continue                      # resume support: valid runs taken on a quiet machine are kept
            for attempt in range(a.retries + 1):
                last = attempt == a.retries
                waited, ok, busy, engines = quiet_gate(mine, a.max_wait, a.busy_threshold)
                cmd = [sys.executable, str(HERE / 'run-benchmark.py'), '--project-root', str(roots[side]),
                       '--engine', str(roots[side] / ENGINE), '--label', label, '--out', str(out), '--track', track,
                       '--resolution', a.resolution, '--warmup', str(a.warmup if not static else 3),
                       '--measure', str(a.measure if not static else 30), '--display', display, '--tool-root', str(HERE.parents[1])]
                if static:
                    cmd.append('--static')
                started = time.time()
                result = subprocess.run(cmd, capture_output=True, text=True)
                data = json.loads((out / (label + '.json')).read_text()) if (out / (label + '.json')).exists() else {}
                data.update(gate=dict(waited_s=waited, quiet=ok, busy_pct=busy, foreign_engines_at_start=engines), attempt=attempt + 1)
                (out / (label + '.json')).write_text(json.dumps(data, indent=2) + '\n')
                with status.open('a') as f:
                    f.write(json.dumps(dict(i=index, of=len(plan), label=label, valid=data.get('valid'), fps=data.get('fps'),
                                            quiet=ok, other_cpu=data.get('host', {}).get('other_cpu_pct'),
                                            foreign=data.get('host', {}).get('foreign_engines_max'),
                                            seconds=round(time.time() - started))) + '\n')
                dirty = loaded(data)
                if result.returncode == 0 and (not dirty or last):
                    break                     # clean run (or out of retries: kept, flagged contaminated)
                if result.returncode == 0 and dirty:
                    (out / (label + '.json')).rename(out / (label + '.contaminated-attempt%d.json' % (attempt + 1)))
                    continue
                if data.get('host', {}).get('error') and data.get('wall_seconds', 99) < 5:
                    raise SystemExit('run %s failed at once - aborting the series: %s' % (label, data.get('runner_stdout_tail')))
    finally:
        xway.terminate()
        try:
            xway.wait(timeout=5)
        except subprocess.TimeoutExpired:
            xway.kill()


if __name__ == '__main__':
    main()
