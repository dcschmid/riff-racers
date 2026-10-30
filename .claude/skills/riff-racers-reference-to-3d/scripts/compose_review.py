#!/usr/bin/env python3
"""Create reference/render/overlay/difference sheet. No automatic likeness claims."""
import argparse
from pathlib import Path


def compose(reference, render, output, allow_resize=False):
    try:
        from PIL import Image, ImageOps, ImageDraw, ImageChops
    except ImportError as exc:
        raise SystemExit("Pillow is needed. Install with `python3 -m pip install --user Pillow`.") from exc

    def rgb(path):
        with Image.open(path) as src:
            rgba = src.convert("RGBA")
        white = Image.new("RGBA", rgba.size, (244, 244, 244, 255))
        return Image.alpha_composite(white, rgba).convert("RGB")

    left = rgb(reference)
    right = rgb(render)
    if left.size != right.size:
        if not allow_resize:
            raise ValueError(f"Reference {left.size} vs render {right.size}; match your camera/render framing or use --allow-resize (diagnostic only)")
        right = right.resize(left.size, Image.Resampling.LANCZOS)
    width, height = left.size
    overlay = Image.blend(left, right, 0.5)
    difference = ImageChops.difference(left, right)
    # Brighten only for readability; still a raw pixel diff, NOT a similarity metric.
    difference = difference.point(lambda v: min(255, round(v * 2.5)))
    tiles = [("REFERENCE", left), ("BLENDER RENDER", right), ("50% OVERLAY", overlay), ("DIFFERENCE (enhanced)", difference)]
    margin, label_h = 16, 30
    sheet = Image.new("RGB", (2 * width + 3 * margin, 2 * (height + label_h) + 3 * margin), (28, 31, 36))
    drawer = ImageDraw.Draw(sheet)
    for i, (label, tile) in enumerate(tiles):
        x = margin + (i % 2) * (width + margin)
        y = margin + (i // 2) * (height + label_h + margin)
        drawer.text((x + 5, y + 7), label, fill=(245, 245, 245))
        sheet.paste(tile, (x, y + label_h))
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return sheet.size


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--reference", required=True, type=Path)
    ap.add_argument("--render", required=True, type=Path)
    ap.add_argument("--output", required=True, type=Path)
    ap.add_argument("--allow-resize", action="store_true")
    args = ap.parse_args()
    try:
        size = compose(args.reference, args.render, args.output, args.allow_resize)
    except (ValueError, OSError) as exc:
        ap.error(str(exc))
    print(f"Created: {args.output} ({size[0]}x{size[1]}); reference and render must share camera/framing for valid comparison")


if __name__ == "__main__":
    main()
