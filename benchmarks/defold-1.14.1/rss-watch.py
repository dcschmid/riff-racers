#!/usr/bin/env python3
"""Attach to the engine of one worktree and record its memory over a whole probe run (F4: repeated world changes).

Usage: rss-watch.py --root DIR --out FILE.csv [--interval 2] [--timeout 5400]

Samples every `interval` s while a dmengine whose command line names DIR is alive (one CSV per run, the engine may be restarted
by the probe - the process id column shows that): VmRSS, PSS, anon PSS, amdgpu fdinfo vram/gtt and thread count. RSS, PSS and the
driver categories are different views of the same DRAM on this APU and are never added. Use alongside e.g.
  ./tools/defold championship-smoke      (several race worlds loaded and unloaded in one engine session)
Summary printed at the end: per process id first/last/peak RSS and the straight-line slope of RSS in kB/min.
"""
import argparse, csv, importlib.util, statistics, time
from pathlib import Path

spec = importlib.util.spec_from_file_location('rb', Path(__file__).with_name('run-benchmark.py'))
rb = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rb)


def write(out, rows):
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=['t', 'pid', 'rss_kb', 'pss_kb', 'pss_anon_kb', 'drm_vram_kib', 'drm_gtt_kib', 'threads'])
        w.writeheader()
        w.writerows(rows)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--root', required=True)
    p.add_argument('--out', required=True)
    p.add_argument('--interval', type=float, default=2.0)
    p.add_argument('--timeout', type=float, default=5400)
    p.add_argument('--idle', type=float, default=60, help='stop after this many seconds without an engine (after the first one was seen)')
    a = p.parse_args()
    root = Path(a.root).resolve()
    rows = []
    t0 = time.monotonic()
    seen = False
    idle_since = None
    while time.monotonic() - t0 < a.timeout:
        pids = rb.find_engine_pids(root)
        if pids:
            seen, idle_since = True, None
            pid = pids[0]
            smaps = rb.smaps_rollup(pid)
            drm = rb.drm_fdinfo(pid) or {}
            rows.append(dict(t=round(time.monotonic() - t0, 1), pid=pid, rss_kb=rb.status_kb(pid, 'VmRSS'), pss_kb=smaps.get('Pss'),
                             pss_anon_kb=smaps.get('Pss_Anon'), drm_vram_kib=drm.get('vram_kib'), drm_gtt_kib=drm.get('gtt_kib'),
                             threads=rb.status_kb(pid, 'Threads')))
        elif seen:
            idle_since = idle_since or time.monotonic()
            if time.monotonic() - idle_since > a.idle:      # no engine for a while after the last one: the probe is over
                break
        if len(rows) % 20 == 0 and rows:
            write(Path(a.out), rows)              # keep the file current so the run can be inspected (or killed) at any time
        time.sleep(a.interval)
    write(Path(a.out), rows)
    for pid in sorted({r['pid'] for r in rows}):
        part = [r for r in rows if r['pid'] == pid and r['rss_kb']]
        if len(part) < 3:
            continue
        mt = statistics.mean(r['t'] for r in part)
        mv = statistics.mean(r['rss_kb'] for r in part)
        den = sum((r['t'] - mt) ** 2 for r in part)
        slope = sum((r['t'] - mt) * (r['rss_kb'] - mv) for r in part) / den * 60 if den else 0
        print('pid %d: %d samples, %.0f s, RSS first %d / last %d / peak %d MiB, slope %+.0f kB/min' % (
            pid, len(part), part[-1]['t'] - part[0]['t'], part[0]['rss_kb'] / 1024, part[-1]['rss_kb'] / 1024,
            max(r['rss_kb'] for r in part) / 1024, slope))


if __name__ == '__main__':
    main()
