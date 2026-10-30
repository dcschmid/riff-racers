#!/usr/bin/env python3
"""Compute aligned binary-silhouette overlap/width diagnostics; NEVER face identity."""
import argparse
import json
from pathlib import Path


def _bounding_box(points):
    if not points:
        return None
    xx = [p[0] for p in points]
    yy = [p[1] for p in points]
    return [min(xx), min(yy), max(xx) + 1, max(yy) + 1]


def measure(reference: Path, render: Path, threshold=128, invert=False, bands=10):
    from PIL import Image
    if not 1 <= bands <= 100:
        raise ValueError("bands must be 1..100")
    with Image.open(reference) as im:
        ref = im.convert("L")
    with Image.open(render) as im:
        cmp = im.convert("L")
    if ref.size != cmp.size:
        raise ValueError("Masks must be same resolution and camera registration; resizing is forbidden for calibrated metrics")
    w, h = ref.size
    def foreground(img):
        pixels = img.load()
        return {(x,y) for y in range(h) for x in range(w) if ((pixels[x,y] >= threshold) != invert)}
    a, b = foreground(ref), foreground(cmp)
    if not a or not b:
        raise ValueError("Empty foreground mask: supply explicit binary subject silhouettes (white subject on black background by default)")
    intersection = len(a & b)
    union = len(a | b)
    def center(coords):
        return [round(sum(p[i] for p in coords)/len(coords)/[w,h][i], 5) for i in (0,1)]
    profile=[]
    for i in range(bands):
        y0, y1 = (i*h)//bands, ((i+1)*h)//bands
        def width_ratio(points):
            xs = [x for x,y in points if y0 <= y < y1]
            return 0.0 if not xs else (max(xs)-min(xs)+1)/w
        rw, mw=width_ratio(a),width_ratio(b)
        profile.append({"band": i+1,"y_range_px":[y0,y1],"reference_width_fraction":round(rw,5),
                        "render_width_fraction":round(mw,5),"delta_fraction":round(mw-rw,5)})
    return {"input_type":"explicit_binary_silhouette_masks", "camera_registration":"assumed_checked_by_operator",
            "resolution_px":[w,h], "threshold":threshold, "inverted": invert,
            "silhouette_iou":round(intersection/union,5),
            "reference_bbox_px":_bounding_box(a), "render_bbox_px":_bounding_box(b),
            "reference_centroid":center(a), "render_centroid":center(b), "bands":profile,
            "warning":"Silhouette similarity is NOT facial identity or a 90/100 fidelity score."}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--reference-mask", type=Path, required=True)
    p.add_argument("--render-mask", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--threshold", type=int, default=128)
    p.add_argument("--invert", action="store_true")
    p.add_argument("--bands", type=int, default=10)
    args = p.parse_args()
    if not 1 <= args.threshold <= 255:
        p.error("threshold must be 1..255")
    try:
        result = measure(args.reference_mask, args.render_mask, args.threshold, args.invert, args.bands)
    except (OSError, ValueError) as exc:
        p.error(str(exc))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"Silhouette IoU = {result['silhouette_iou']}; NOT an identity score. Saved {args.output}")


if __name__ == "__main__":
    main()
