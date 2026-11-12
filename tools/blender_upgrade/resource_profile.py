#!/usr/bin/env python3
"""Defold 1.14.1 resource-loading profile of the real game on the five Metal World tracks (Phase F2).

  resource_profile.py --build-dir build/blender53/S --out DIR [--tracks a,b,...] [--runs 3] [--tag LABEL]

Runs the pinned game build (data + matching Extender engine from the same Bob run) once per run and track in a private nested Xwayland
with the benchmark start configuration of benchmarks/defold-1.14.1/load-time.py and the engine start override resource.profile=1
(game.project is NOT touched). The full engine log is kept; every `INFO:RESOURCE:` line is parsed:

  <path> took X ms (pre, read, create, post [n calls], queue, wait, result)

`took` of a collection/factory includes its nested loads (the engine reports nested numbers); this script therefore never sums `took`.
Ranking uses `took` (what the main thread waited, nested included) and the exclusive stage sum pre+read+create+post ("self").
Output: per-track JSON + one combined markdown report with top resources, per-type totals, repeated loads and run-to-run spread.
"""
import argparse
import collections
import json
import os
import re
import statistics
import subprocess
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TRACKS = ["iron_chorus", "razorline_riot", "cathedral_of_ash", "machine_reign", "frostfire_run"]
DEFAULTS = ['display.fullscreen=0', 'racing.display_sync=0', 'racing.boot_mode=race', 'racing.autoplay=1', 'racing.benchmark=1',
            'racing.preferences=graphics_benchmark', 'racing.graphics_quality=HIGH', 'racing.dynamic_resolution=OFF', 'racing.vsync=0',
            'racing.frame_limit=0', 'display.width=1280', 'display.height=800', 'display.high_dpi=0', 'display.vsync=0',
            'display.swap_interval=0', 'engine.run_while_iconified=1', 'profiler.port=0', 'sound.device=null',
            'racing.benchmark_racing=1', 'racing.benchmark_seconds=4', 'racing.benchmark_warmup=1']
LINE = re.compile(r"INFO:RESOURCE: (?P<path>\S+) took (?P<took>[\d.]+)ms \(pre: (?P<pre>[\d.]+)ms, read: (?P<read>[\d.]+)ms, create: (?P<create>[\d.]+)ms, "
                  r"post: (?P<post>[\d.]+)ms \[(?P<calls>\d+) calls\], queue: (?P<queue>[\d.]+)ms, wait: (?P<wait>[\d.]+)ms, result: (?P<result>\w+)\)")


class NestedX:
    def __init__(self):
        n = 300 + (os.getpid() % 600)
        while Path("/tmp/.X11-unix/X%d" % n).exists():
            n += 1
        self.display = ":%d" % n
        self.proc = subprocess.Popen(["Xwayland", self.display, "-geometry", "1280x800", "-noreset", "-ac"], stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(100):
            if Path("/tmp/.X11-unix/X%d" % n).exists():
                break
            time.sleep(.1)

    def close(self):
        self.proc.terminate()
        try:
            self.proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            self.proc.kill()


def mem_of(pid):
    """RSS/PSS from smaps_rollup plus DRM memory from fdinfo. Never add RSS and VRAM/GTT: this is an APU sharing system DRAM."""
    out = {}
    try:
        for line in Path("/proc/%d/smaps_rollup" % pid).read_text().splitlines():
            m = re.match(r"(Rss|Pss|Pss_Anon|Pss_File):\s+(\d+) kB", line)
            if m:
                out[m.group(1).lower() + "_mib"] = round(int(m.group(2)) / 1024, 1)
        for fd in Path("/proc/%d/fdinfo" % pid).iterdir():
            txt = fd.read_text()
            if "drm-driver" in txt:
                for k in ("drm-memory-vram", "drm-memory-gtt", "drm-resident-vram", "drm-resident-gtt"):
                    mm = re.search(k + r":\s+(\d+) KiB", txt)
                    if mm:
                        out[k] = max(out.get(k, 0), round(int(mm.group(1)) / 1024, 1))
    except OSError:
        pass
    return out


def one_run(engine, projectc, track, display, log_path, timeout=240):
    env = {**os.environ, "DISPLAY": display, "ALSOFT_DRIVERS": "null", "RIFF_NO_DIALOG": "1", "DM_SERVICE_PORT": "dynamic"}
    env.pop("WAYLAND_DISPLAY", None)
    cmd = [str(engine), "--graphics-adapter=vulkan", *["--config=" + c for c in DEFAULTS + ["racing.track=" + track, "resource.profile=1"]], str(projectc)]
    marks = {}
    t0 = time.monotonic()
    with log_path.open("w") as out:
        proc = subprocess.Popen(cmd, cwd=ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, bufsize=1, start_new_session=True)

        def reader():
            for line in proc.stdout:
                now = time.monotonic() - t0
                out.write(line)
                marks.setdefault("t_first_line", now)
                if "RIFF_BUILD" in line:
                    marks.setdefault("t_scripts", now)
                if "RENDER_BENCHMARK_WARMUP" in line:
                    marks.setdefault("t_racing", now)
                    threading.Timer(1.5, lambda: marks.__setitem__("mem_in_race", mem_of(proc.pid))).start()

        th = threading.Thread(target=reader, daemon=True)
        th.start()
        try:
            proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, 15)
            proc.wait(timeout=10)
        th.join(timeout=3)
    marks["exit"] = proc.returncode
    marks["to_scripts_s"] = round(marks["t_scripts"] - marks["t_first_line"], 2) if "t_scripts" in marks else None
    marks["to_racing_s"] = round(marks["t_racing"] - marks["t_first_line"], 2) if "t_racing" in marks else None
    return marks


def parse(log_path):
    rows = []
    for line in log_path.read_text(errors="replace").splitlines():
        m = LINE.search(line)
        if m:
            d = m.groupdict()
            r = {k: float(v) for k, v in d.items() if k not in ("path", "result", "calls")}
            r.update(path=d["path"], result=d["result"], calls=int(d["calls"]))
            r["self"] = r["pre"] + r["read"] + r["create"] + r["post"]
            r["ext"] = Path(d["path"]).suffix or "(none)"
            rows.append(r)
    return rows


CATEGORY = {".modelc": "model", ".meshsetc": "model data", ".skeletonc": "model data", ".animationsetc": "animation", ".animc": "animation",
            ".texturec": "texture", ".atlasc": "texture", ".tilemapc": "texture", ".cubemapc": "texture",
            ".soundc": "audio", ".wavc": "audio", ".oggc": "audio", ".opusc": "audio",
            ".collectionc": "collection", ".goc": "collection", ".collectionfactoryc": "collection", ".factoryc": "collection",
            ".collectionproxyc": "collection", ".materialc": "material", ".vpc": "shader", ".fpc": "shader", ".spc": "shader",
            ".particlefxc": "particle fx", ".fontc": "font", ".glyph_bankc": "font", ".gui_scriptc": "script", ".scriptc": "script",
            ".luac": "script", ".guic": "gui", ".render_scriptc": "script", ".collisionobjectc": "physics", ".convexshapec": "physics",
            ".meshc": "model data", ".bufferc": "data", ".gamepadsc": "data", ".input_bindingc": "data", ".dmanifest": "data", ".spc ": "shader"}


def category(row):
    p = row["path"]
    if p.endswith(".opus") or "/audio/" in p:
        return "audio"
    return CATEGORY.get(row["ext"], "other:" + row["ext"])


def summarize(track, runs_rows, runs_marks):
    per_path = collections.defaultdict(list)
    counts = collections.defaultdict(list)
    for rows in runs_rows:
        c = collections.Counter(r["path"] for r in rows)
        for r in rows:
            per_path[r["path"]].append(r)
        for p, n in c.items():
            counts[p].append(n)
    agg = []
    for p, rs in per_path.items():
        agg.append({"path": p, "ext": rs[0]["ext"], "cat": category(rs[0]), "took_ms": round(statistics.median(r["took"] for r in rs), 3),
                    "self_ms": round(statistics.median(r["self"] for r in rs), 3), "create_ms": round(statistics.median(r["create"] for r in rs), 3),
                    "read_ms": round(statistics.median(r["read"] for r in rs), 3), "pre_ms": round(statistics.median(r["pre"] for r in rs), 3),
                    "queue_wait_ms": round(statistics.median(r["queue"] + r["wait"] for r in rs), 3), "calls": max(r["calls"] for r in rs),
                    "loads_per_run": max(counts[p]), "result": rs[0]["result"]})
    cats = collections.defaultdict(lambda: {"count": 0, "self_ms": 0.0, "took_ms_sum_nested": 0.0})
    for a in agg:
        c = cats[a["cat"]]
        c["count"] += 1
        c["self_ms"] += a["self_ms"]
        c["took_ms_sum_nested"] += a["took_ms"]
    spread = {k: [m[k] for m in runs_marks if m.get(k) is not None] for k in ("to_scripts_s", "to_racing_s")}
    return {"track": track, "runs": len(runs_marks), "resources": len(agg), "total_self_ms": round(sum(a["self_ms"] for a in agg), 1),
            "failed_resources": [a["path"] for a in agg if a["result"] != "OK"][:20],
            "marks": runs_marks, "spread": {k: {"min": min(v), "median": statistics.median(v), "max": max(v)} for k, v in spread.items() if v},
            "categories": {k: {kk: round(vv, 1) for kk, vv in v.items()} for k, v in sorted(cats.items(), key=lambda kv: -kv[1]["self_ms"])},
            "top_took": sorted(agg, key=lambda a: -a["took_ms"])[:25], "top_self": sorted(agg, key=lambda a: -a["self_ms"])[:25],
            "repeated": sorted([a for a in agg if a["loads_per_run"] > 1], key=lambda a: -(a["loads_per_run"] * a["self_ms"]))[:20]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--build-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tracks", default=",".join(TRACKS))
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--tag", default="candidate")
    a = ap.parse_args()
    build = (ROOT / a.build_dir).resolve()
    engine, projectc = build / "engine/x86_64-linux/dmengine", build / "game.projectc"
    assert engine.is_file() and projectc.is_file(), (engine, projectc)
    out = Path(a.out).resolve()
    out.mkdir(parents=True, exist_ok=True)
    x = NestedX()
    results = []
    try:
        for track in a.tracks.split(","):
            rows_all, marks_all = [], []
            for i in range(1, a.runs + 1):
                log = out / f"{a.tag}-{track}-run{i}.log"
                m = one_run(engine, projectc, track, x.display, log)
                rows = parse(log)
                rows_all.append(rows)
                marks_all.append(m)
                print(f"{track:18} run{i}: exit={m['exit']} scripts={m['to_scripts_s']}s racing={m['to_racing_s']}s resources={len(rows)}", flush=True)
            s = summarize(track, rows_all, marks_all)
            (out / f"{a.tag}-{track}.json").write_text(json.dumps(s, indent=1))
            results.append(s)
    finally:
        x.close()
    (out / f"{a.tag}-summary.json").write_text(json.dumps(results, indent=1))


if __name__ == "__main__":
    sys.exit(main())
