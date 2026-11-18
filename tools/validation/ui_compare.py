#!/usr/bin/env python3
"""Before/after screenshot comparison for the UI/UX sprint (docs/engineering/ui-ux-sprint-2/09-visual-comparison.md).

    python3 tools/validation/ui_compare.py BEFORE_DIR AFTER_DIR OUT_DIR [--width 640] [--min-changed 0.0005]

Walks BEFORE_DIR recursively, pairs every PNG with the file of the same relative path in AFTER_DIR and writes, for each pair that
changed by more than --min-changed of its pixels, a side-by-side sheet (before | after | changed-pixel mask) plus `index.json`
with the changed-pixel ratio per screen. Unchanged screens are listed in the index but get no sheet, so a reviewer only looks at
what moved. Needs Pillow (the .cache/ui-qa interpreter has it).
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


def changed_ratio(a, b, threshold=24):
    """Share of pixels whose largest channel difference exceeds `threshold` (0..255)."""
    if a.size != b.size:
        return 1.0, None
    diff = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    mask = diff.convert("L").point(lambda v: 255 if v > threshold else 0)
    changed = mask.histogram()[255]
    return changed / (a.size[0] * a.size[1]), mask


def label(img, text):
    out = img.copy()
    draw = ImageDraw.Draw(out)
    draw.rectangle((0, 0, 8 * len(text) + 12, 20), fill=(0, 0, 0))
    draw.text((6, 4), text, fill=(255, 255, 255))
    return out


def sheet(before, after, mask, width):
    scale = width / before.size[0]
    size = (width, round(before.size[1] * scale))
    panels = [label(before.convert("RGB").resize(size, Image.LANCZOS), "BEFORE"),
              label(after.convert("RGB").resize(size, Image.LANCZOS), "AFTER")]
    if mask is not None:
        panels.append(label(mask.convert("RGB").resize(size, Image.NEAREST), "CHANGED"))
    out = Image.new("RGB", (size[0] * len(panels) + 8 * (len(panels) - 1), size[1]), (24, 24, 24))
    for i, panel in enumerate(panels):
        out.paste(panel, (i * (size[0] + 8), 0))
    return out


def main(argv):
    if len(argv) < 4:
        print(__doc__)
        return 2
    before_dir, after_dir, out_dir = (Path(p) for p in argv[1:4])
    width = int(argv[argv.index("--width") + 1]) if "--width" in argv else 640
    minimum = float(argv[argv.index("--min-changed") + 1]) if "--min-changed" in argv else 0.0005
    out_dir.mkdir(parents=True, exist_ok=True)
    index = []
    for path in sorted(before_dir.rglob("*.png")):
        rel = path.relative_to(before_dir)
        other = after_dir / rel
        entry = {"screen": str(rel), "status": "missing-after"}
        if other.is_file():
            a, b = Image.open(path), Image.open(other)
            ratio, mask = changed_ratio(a, b)
            entry.update(changed=round(ratio, 5), before_size=list(a.size), after_size=list(b.size))
            if ratio > minimum:
                target = out_dir / (str(rel).replace("/", "__")[:-4] + "-compare.png")
                sheet(a, b, mask, width).save(target)
                entry.update(status="changed", sheet=target.name)
            else:
                entry["status"] = "unchanged"
        index.append(entry)
    (out_dir / "index.json").write_text(json.dumps(index, indent=2) + "\n")
    counts = {}
    for entry in index:
        counts[entry["status"]] = counts.get(entry["status"], 0) + 1
    print("UI COMPARE", counts, "->", out_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
