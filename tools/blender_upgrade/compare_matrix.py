#!/usr/bin/env python3
"""Compare matrix exports between variants (and against shipped GLBs). Usage: compare_matrix.py BASE_TAG TAG [TAG...] [--shipped]"""
import hashlib, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import glbinfo

ROOT = Path(__file__).resolve().parents[2]
EX = ROOT / "build/scratch/blender53/exports"
SHIPPED = {
    "mesh/mika-blaze.glb": "assets/processed/drivers/mika-blaze.glb",
    "mesh/hard-rock-kart.glb": "assets/processed/karts/hard-rock-kart.glb",
    "mesh/pit-chief.glb": "assets/processed/pit/pit-chief.glb",
    "mesh/pit-technician.glb": "assets/processed/pit/pit-technician.glb",
    "clips/drive_idle.glb": "assets/processed/drivers/mika-blaze-animations/drive_idle.glb",
    "clips/drive_left.glb": "assets/processed/drivers/mika-blaze-animations/drive_left.glb",
    "clips/drive_accel.glb": "assets/processed/drivers/mika-blaze-animations/drive_accel.glb",
    "clips/defeat.glb": "assets/processed/drivers/mika-blaze-animations/defeat.glb",
}
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
base, *tags = [a for a in sys.argv[1:] if not a.startswith("--")]
rows = []
for rel in sorted(p.relative_to(EX / base).as_posix() for p in (EX / base).rglob("*.glb")):
    b = EX / base / rel
    row = {"file": rel, "base_bytes": b.stat().st_size, "base_sha": sha(b)[:12]}
    for t in tags:
        o = EX / t / rel
        if not o.exists(): row[t] = "MISSING"; continue
        _, _, hard, soft = glbinfo.compare(b, o)
        row[t] = {"byte_identical": sha(o) == sha(b), "bytes": o.stat().st_size,
                  "bin_identical": glbinfo.summarize(o)["bin_sha256"] == glbinfo.summarize(b)["bin_sha256"],
                  "hard": [h[0] for h in hard], "soft": [s[0] for s in soft if s[0] not in ("file",)]}
    if "--shipped" in sys.argv and rel in SHIPPED:
        _, _, hard, soft = glbinfo.compare(ROOT / SHIPPED[rel], b)
        row["vs_shipped"] = {"hard": [(h[0], h[1], h[2]) for h in hard][:6], "soft": [s[0] for s in soft]}
    rows.append(row)
print(json.dumps(rows, indent=1, default=str))
