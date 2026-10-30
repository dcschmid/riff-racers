#!/usr/bin/env python3
"""Traceable view crops from a composite reference sheet. Does not verify view orientation."""
import argparse
import hashlib
import json
from pathlib import Path


def crop(sheet: Path, layout: Path, output: Path, force: bool = False):
    from PIL import Image

    data = json.loads(layout.read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("views"), list) or not data["views"]:
        raise ValueError("Expected layout schema_version=1 with nonempty views")
    raw = sheet.read_bytes()
    with Image.open(sheet) as src:
        src.load()
        image = src.convert("RGB")
    width, height = image.size
    if "expected_size" in data and list(data["expected_size"]) != [width, height]:
        raise ValueError(f"Incorrect source dimensions; got {[width,height]}, expected {data['expected_size']}")
    planned, seen = [], set()
    for entry in data["views"]:
        if not isinstance(entry, dict) or not isinstance(entry.get("name"), str):
            raise ValueError("Every crop must have name and box")
        name = entry["name"]
        if not name or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in name):
            raise ValueError(f"Unsafe crop name: {name!r}")
        if name in seen:
            raise ValueError(f"Duplicate view name: {name}")
        seen.add(name)
        box = entry.get("box")
        if not isinstance(box, list) or len(box) != 4 or any(isinstance(n, bool) or not isinstance(n, (int, float)) for n in box):
            raise ValueError(f"{name}: box needs 4 numeric values")
        if entry.get("units", "px") == "fraction":
            x0, y0, x1, y1 = (round(box[i] * [width,height,width,height][i]) for i in range(4))
        elif entry.get("units", "px") == "px":
            if any(not float(n).is_integer() for n in box):
                raise ValueError(f"{name}: pixel coordinates must be integers")
            x0, y0, x1, y1 = map(int, box)
        else:
            raise ValueError(f"{name}: unsupported units")
        if not (0 <= x0 < x1 <= width and 0 <= y0 < y1 <= height):
            raise ValueError(f"{name}: crop out of bounds: {(x0,y0,x1,y1)}")
        planned.append((name, (x0, y0, x1, y1), entry.get("declared_view", name), entry.get("orientation_checked", False)))
    files = [output / f"{name}.png" for name, *_ in planned]
    index = output / "crop-provenance.json"
    if not force and any(p.exists() for p in [*files, index]):
        raise FileExistsError("Crop output already exists; use --force only after inspecting the destination")
    output.mkdir(parents=True, exist_ok=True)
    manifest = {"schema_version": 1, "source": str(sheet.resolve()), "sha256": hashlib.sha256(raw).hexdigest(),
                "source_dimensions_px": [width, height], "orientation_validated_by_tool": False, "views": []}
    for name, rectangle, declared, verified in planned:
        path = output / f"{name}.png"
        image.crop(rectangle).save(path)
        manifest["views"].append({"name": name, "declared_view": declared,
                                  "orientation_checked_in_source_layout": verified is True,
                                  "rectangle_px": list(rectangle), "file": str(path.resolve())})
    index.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return manifest


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--sheet", type=Path, required=True)
    p.add_argument("--layout", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--force", action="store_true")
    args = p.parse_args()
    try:
        m = crop(args.sheet, args.layout, args.out, args.force)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        p.error(str(exc))
    print(f"Cropped {len(m['views'])} views. Confirm direction and use high-resolution originals where available: {args.out}")


if __name__ == "__main__":
    main()
