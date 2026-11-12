#!/usr/bin/env python3
"""Measure provably lossless waste in track chunk GLBs (Blender 5.3 sprint, FR-6). Needs numpy.

  chunk_waste.py [--out report.json] [GLB ...]       (default: every assets/processed/metal/*/metal-circuit-*.glb)

Per chunk and in total: triangles, vertices, unused vertices (not referenced by any index), degenerate triangles (area 0),
exact duplicate triangles (same three positions at 1e-5 m resolution, any order), and the vertices that become unused if the
degenerate/duplicate triangles are dropped. Only these removals leave the rendered image unchanged by construction; everything
else (hidden faces, decimation, splitting) is a content decision and is not measured here.
"""
import argparse
import glob
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glbinfo import read_glb  # noqa: E402

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
TC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


def accessor(js, binchunk, index):
    a = js["accessors"][index]
    bv = js["bufferViews"][a["bufferView"]]
    dtype = np.dtype(CT[a["componentType"]])
    n = TC[a["type"]]
    offset = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride") or dtype.itemsize * n
    if stride == dtype.itemsize * n:
        return np.frombuffer(binchunk, dtype=dtype, count=a["count"] * n, offset=offset).reshape(a["count"], n)
    out = np.empty((a["count"], n), dtype=dtype)
    for k in range(a["count"]):
        out[k] = np.frombuffer(binchunk, dtype=dtype, count=n, offset=offset + k * stride)
    return out


def analyse(path):
    js, binchunk, size = read_glb(path)
    tri_total = vert_total = unused = degenerate = duplicate = freed = 0
    for mesh in js["meshes"]:
        for prim in mesh["primitives"]:
            pos = accessor(js, binchunk, prim["attributes"]["POSITION"]).astype(np.float64)
            idx = accessor(js, binchunk, prim["indices"]).reshape(-1, 3).astype(np.int64)
            tri_total += len(idx)
            vert_total += len(pos)
            used = np.zeros(len(pos), bool)
            used[idx.ravel()] = True
            unused += int((~used).sum())
            a, b, c = pos[idx[:, 0]], pos[idx[:, 1]], pos[idx[:, 2]]
            area = np.linalg.norm(np.cross(b - a, c - a), axis=1) * 0.5
            degen = area <= 1e-12
            degenerate += int(degen.sum())
            q = np.round(np.stack([a, b, c], 1) * 1e5).astype(np.int64)             # (n, 3 corners, 3 coords)
            h = q[:, :, 0] * 73856093 ^ q[:, :, 1] * 19349663 ^ q[:, :, 2] * 83492791
            tri_key = np.sort(h, axis=1)
            _, first = np.unique(tri_key, axis=0, return_index=True)
            keep_first = np.zeros(len(idx), bool)
            keep_first[first] = True
            dup = (~keep_first) & (~degen)
            duplicate += int(dup.sum())
            kept = idx[keep_first & ~degen]
            used_after = np.zeros(len(pos), bool)
            used_after[kept.ravel()] = True
            freed += int((used & ~used_after).sum())
    return {"file": str(path), "bytes": size, "triangles": tri_total, "vertices": vert_total, "unused_vertices": unused,
            "degenerate_triangles": degenerate, "duplicate_triangles": duplicate, "vertices_freed_by_removal": freed}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out")
    ap.add_argument("files", nargs="*")
    a = ap.parse_args()
    files = a.files or sorted(glob.glob("assets/processed/metal/*/metal-circuit-*.glb"))
    rows = [analyse(f) for f in files]
    tot = {k: sum(r[k] for r in rows) for k in ("bytes", "triangles", "vertices", "unused_vertices", "degenerate_triangles",
                                                "duplicate_triangles", "vertices_freed_by_removal")}
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps({"total": tot, "files": rows}, indent=1))
    pct = lambda k, of: "%.4f%%" % (100.0 * tot[k] / max(tot[of], 1))
    print("chunks=%d triangles=%d vertices=%d" % (len(rows), tot["triangles"], tot["vertices"]))
    print("unused vertices %d (%s)  degenerate triangles %d (%s)  duplicate triangles %d (%s)  vertices freed %d (%s)" % (
        tot["unused_vertices"], pct("unused_vertices", "vertices"), tot["degenerate_triangles"], pct("degenerate_triangles", "triangles"),
        tot["duplicate_triangles"], pct("duplicate_triangles", "triangles"), tot["vertices_freed_by_removal"], pct("vertices_freed_by_removal", "vertices")))
    for r in sorted(rows, key=lambda r: -(r["degenerate_triangles"] + r["duplicate_triangles"] + r["unused_vertices"]))[:5]:
        print(" ", r["file"].split("/", 3)[-1], {k: r[k] for k in ("triangles", "unused_vertices", "degenerate_triangles", "duplicate_triangles")})


if __name__ == "__main__":
    main()
