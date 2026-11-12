#!/usr/bin/env python3
"""Open every project master .blend read-only in two Blender versions (background) and diff the inspect summaries.
  open_all.py blender-5.2 blender-5.3 [--glob 'assets/blender/**/*.blend'] --report OUT.json
"""
import argparse, json, os, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
ap = argparse.ArgumentParser(); ap.add_argument("bins", nargs="+"); ap.add_argument("--glob", default="assets/blender/**/*.blend")
ap.add_argument("--report", required=True); ap.add_argument("--profile-root", default=str(ROOT / "build/scratch/blender53/profiles")); a = ap.parse_args()
files = sorted(p for p in ROOT.glob(a.glob) if p.suffix == ".blend")
rep = {}
for b in a.bins:
    prof = Path(a.profile_root) / b
    env = dict(os.environ, BLENDER_USER_CONFIG=str(prof / "cfg"), BLENDER_USER_SCRIPTS=str(prof / "scr"), BLENDER_USER_EXTENSIONS=str(prof / "ext"))
    for f in files:
        out = ROOT / "build/scratch/blender53/inspect" / b / (f.relative_to(ROOT).as_posix().replace("/", "__") + ".json")
        out.parent.mkdir(parents=True, exist_ok=True)
        if out.exists(): out.unlink()
        t = time.perf_counter()
        p = subprocess.run([str(Path.home() / ".local/bin" / b), "-b", "--factory-startup", str(f), "--python", str(HERE / "inspect_blend.py"), "--", str(out)],
                           env=env, capture_output=True, text=True, timeout=600)
        dt = time.perf_counter() - t
        err = [l for l in (p.stdout + p.stderr).splitlines() if "Traceback" in l or "Error:" in l or "Blender quit" in l or "Segmentation" in l]
        rep.setdefault(f.relative_to(ROOT).as_posix(), {})[b] = {"rc": p.returncode, "seconds": round(dt, 2), "errors": err[:3],
            "data": json.loads(out.read_text()) if out.exists() else None}
        print(f"{b:13} {f.relative_to(ROOT).as_posix():55} rc={p.returncode} {dt:5.1f}s {'OK' if out.exists() else 'NO-OUTPUT'}", flush=True)
Path(a.report).write_text(json.dumps(rep, indent=1))
