#!/usr/bin/env python3
"""Run the export qualification matrix across Blender versions/variants and diff with glbinfo.

  run_matrix.py --variants A0=blender-5.2.2 A=blender-5.2 B=blender-5.3 [--assets all] [--out DIR]
  run_matrix.py --variants C_ktx=blender-5.3:'{"export_image_add_compressed_images": true}' ...

A variant is TAG=BINARY[:EXTRA_OPTS_JSON]. Each Blender run uses an isolated profile
(BLENDER_USER_CONFIG/SCRIPTS/EXTENSIONS under --profile-root) so the user's real Blender profile is never touched.
Masters are opened read-only in background mode and never saved.
"""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
MASTERS = {
    "mika_mesh": "assets/blender/drivers/mika-blaze.blend",
    "kart_body": "assets/blender/karts/hard-rock-kart.blend",
    "clip:drive_idle": "assets/blender/drivers/mika-blaze.blend",
    "clip:drive_left": "assets/blender/drivers/mika-blaze.blend",
    "clip:drive_accel": "assets/blender/drivers/mika-blaze.blend",
    "clip:defeat": "assets/blender/drivers/mika-blaze.blend",
    "chief_mesh": "assets/blender/pit-crew-chief.blend",
    "chief_clip:chief_ready": "assets/blender/pit-crew-chief.blend",
    "chief_clip:chief_check": "assets/blender/pit-crew-chief.blend",
    "tech_mesh": "assets/blender/pit-crew-chief.blend",
    "tech_clip:pit_service": "assets/blender/pit-crew-chief.blend",
}


def run_one(binary, master, asset, outdir, tag, extra, prof):
    env = dict(os.environ)
    env.update(BLENDER_USER_CONFIG=str(prof / "cfg"), BLENDER_USER_SCRIPTS=str(prof / "scr"),
               BLENDER_USER_EXTENSIONS=str(prof / "ext"), BLENDERMCP_NO_UPDATE_CHECK="1")
    cmd = [str(Path.home() / ".local/bin" / binary), "-b", "--factory-startup", str(ROOT / master),
           "--python", str(HERE / "export_matrix.py"), "--",
           "--asset", asset, "--out", str(outdir), "--tag", tag, "--opts", json.dumps(extra)]
    p = subprocess.run(cmd, env=env, capture_output=True, text=True, timeout=600)
    line = next((l for l in p.stdout.splitlines() if l.startswith("EXPORT_RESULT ")), None)
    fail = [l for l in p.stdout.splitlines() + p.stderr.splitlines() if "EXPORT_FAIL" in l or "Traceback" in l or "Error" in l]
    return (json.loads(line[len("EXPORT_RESULT "):]) if line else None), fail[:5], p.returncode


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--variants", nargs="+", required=True)
    ap.add_argument("--assets", default="all")
    ap.add_argument("--out", default=str(ROOT / "build/scratch/blender53/exports"))
    ap.add_argument("--profile-root", default=str(ROOT / "build/scratch/blender53/profiles"))
    ap.add_argument("--report", default=None)
    a = ap.parse_args()
    assets = list(MASTERS) if a.assets == "all" else a.assets.split(",")
    report = []
    for v in a.variants:
        tag, rest = v.split("=", 1)
        binary, _, extra_json = rest.partition(":")
        extra = json.loads(extra_json) if extra_json else {}
        prof = Path(a.profile_root) / binary
        for asset in assets:
            sub = Path(a.out) / tag / ("clips" if "clip" in asset else "mesh")
            res, fail, rc = run_one(binary, MASTERS[asset], asset, sub, tag, extra, prof)
            row = {"tag": tag, "binary": binary, "asset": asset, "rc": rc, "result": res, "fail": fail}
            report.append(row)
            print(json.dumps({k: row[k] for k in ("tag", "asset", "rc")} |
                             ({"s": res["seconds"], "bytes": res["bytes"]} if res else {"FAIL": fail})), flush=True)
    if a.report:
        Path(a.report).parent.mkdir(parents=True, exist_ok=True)
        Path(a.report).write_text(json.dumps(report, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
