#!/usr/bin/env python3
"""GLB analysis for the Blender 5.3 / Defold 1.14.1 pipeline sprint (stdlib only).

Usage:
  glbinfo.py FILE.glb [FILE2.glb ...]            -> one JSON summary per file
  glbinfo.py --compare A.glb B.glb               -> structural diff (exit 1 on a hard difference)

A summary contains everything the export comparison needs: node/mesh/primitive/skin/animation counts,
vertex and triangle counts, attribute sets, material and texture/image listing (with MIME type),
declared glTF extensions, per-accessor-derived bounding box, animation durations and channel counts,
file size and the sha256 of the *geometry-relevant* binary chunk.
"""
import hashlib
import json
import struct
import sys
from pathlib import Path

COMPONENT_SIZE = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
TYPE_COUNT = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT2": 4, "MAT3": 9, "MAT4": 16}


def read_glb(path):
    data = Path(path).read_bytes()
    magic, version, length = struct.unpack_from("<4sII", data, 0)
    if magic != b"glTF" or version != 2:
        raise ValueError(f"{path}: not a glTF 2.0 binary (magic={magic!r}, version={version})")
    if length != len(data):
        raise ValueError(f"{path}: header length {length} != file size {len(data)}")
    off = 12
    js = None
    binchunk = b""
    while off < len(data):
        clen, ctype = struct.unpack_from("<II", data, off)
        chunk = data[off + 8: off + 8 + clen]
        if ctype == 0x4E4F534A:
            js = json.loads(chunk.decode("utf-8"))
        elif ctype == 0x004E4942:
            binchunk = chunk
        off += 8 + clen
    return js, binchunk, len(data)


def accessor_minmax(js, idx):
    a = js["accessors"][idx]
    return a.get("min"), a.get("max")


def summarize(path):
    js, binchunk, size = read_glb(path)
    acc = js.get("accessors", [])
    out = {
        "file": str(path),
        "bytes": size,
        "bin_bytes": len(binchunk),
        "bin_sha256": hashlib.sha256(binchunk).hexdigest(),
        "generator": js.get("asset", {}).get("generator"),
        "extensionsUsed": sorted(js.get("extensionsUsed", [])),
        "extensionsRequired": sorted(js.get("extensionsRequired", [])),
        "nodes": len(js.get("nodes", [])),
        "scenes": len(js.get("scenes", [])),
        "meshes": len(js.get("meshes", [])),
        "skins": len(js.get("skins", [])),
        "joints": sum(len(s.get("joints", [])) for s in js.get("skins", [])),
        "materials": [m.get("name") for m in js.get("materials", [])],
        "textures": len(js.get("textures", [])),
        "images": [{"name": i.get("name"), "mime": i.get("mimeType"), "uri": (i.get("uri") or "")[:48]}
                   for i in js.get("images", [])],
        "samplers": len(js.get("samplers", [])),
        "cameras": len(js.get("cameras", [])),
    }
    prims = verts = tris = 0
    attrs = set()
    bmin = [float("inf")] * 3
    bmax = [float("-inf")] * 3
    morph = 0
    modes = set()
    for m in js.get("meshes", []):
        for p in m.get("primitives", []):
            prims += 1
            modes.add(p.get("mode", 4))
            attrs.update(p.get("attributes", {}).keys())
            pos = p["attributes"].get("POSITION")
            if pos is not None:
                verts += acc[pos]["count"]
                mn, mx = accessor_minmax(js, pos)
                if mn and mx:
                    for i in range(3):
                        bmin[i] = min(bmin[i], mn[i])
                        bmax[i] = max(bmax[i], mx[i])
            if "indices" in p:
                tris += acc[p["indices"]]["count"] // 3
            elif pos is not None:
                tris += acc[pos]["count"] // 3
            morph += len(p.get("targets", []))
    out.update({"primitives": prims, "vertices": verts, "triangles": tris, "attributes": sorted(attrs),
                "morph_targets": morph, "prim_modes": sorted(modes),
                "bbox_min": [round(v, 5) for v in bmin] if verts else None,
                "bbox_max": [round(v, 5) for v in bmax] if verts else None})
    anims = []
    for a in js.get("animations", []):
        tmax = 0.0
        for s in a.get("samplers", []):
            mn, mx = accessor_minmax(js, s["input"])
            if mx:
                tmax = max(tmax, mx[0])
        anims.append({"name": a.get("name"), "channels": len(a.get("channels", [])),
                      "duration_s": round(tmax, 5),
                      "targets": sorted({c["target"].get("path", "?") for c in a.get("channels", [])})})
    out["animations"] = anims
    # sparse accessors (project rule: not allowed)
    out["sparse_accessors"] = sum(1 for a in acc if "sparse" in a)
    # compressed/quantized data indicators
    out["quantized_accessors"] = sum(1 for a in acc if a.get("normalized"))
    out["accessor_component_types"] = sorted({a["componentType"] for a in acc})
    bv = js.get("bufferViews", [])
    out["bufferViews"] = len(bv)
    out["bufferViews_meshopt"] = sum(1 for b in bv if "EXT_meshopt_compression" in b.get("extensions", {}))
    out["draco_primitives"] = sum(1 for m in js.get("meshes", []) for p in m.get("primitives", [])
                                  if "KHR_draco_mesh_compression" in p.get("extensions", {}))
    return out


# keys whose difference is informational and not a regression signal
SOFT = {"file", "bytes", "bin_bytes", "bin_sha256", "generator"}


def compare(a, b):
    sa, sb = summarize(a), summarize(b)
    hard, soft = [], []
    for k in sorted(set(sa) | set(sb)):
        if sa.get(k) != sb.get(k):
            (soft if k in SOFT else hard).append((k, sa.get(k), sb.get(k)))
    return sa, sb, hard, soft


def main(argv):
    if len(argv) >= 3 and argv[1] == "--compare":
        sa, sb, hard, soft = compare(argv[2], argv[3])
        print(json.dumps({"hard_differences": [{"key": k, "a": x, "b": y} for k, x, y in hard],
                          "informational": [{"key": k, "a": x, "b": y} for k, x, y in soft]},
                         indent=2, default=str))
        return 1 if hard else 0
    for p in argv[1:]:
        print(json.dumps(summarize(p), indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
