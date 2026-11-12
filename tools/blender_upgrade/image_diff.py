"""Sprint probe: pixel diff between PNGs using Blender's bundled numpy. blender -b --python image_diff.py -- A.png B.png [C.png ...]  (all pairs vs first)"""
import bpy, sys, json
import numpy as np
files = sys.argv[sys.argv.index("--") + 1:]
def load(p):
    im = bpy.data.images.load(p); a = np.array(im.pixels[:], dtype=np.float32).reshape(-1, 4); return a
base = load(files[0])
for f in files[1:]:
    o = load(f); d = np.abs(base[:, :3] - o[:, :3])
    print("IMGDIFF " + json.dumps({"a": files[0].split("/")[-1], "b": f.split("/")[-1], "mean_abs_diff_8bit": round(float(d.mean()) * 255, 4),
          "max_abs_diff_8bit": round(float(d.max()) * 255, 2), "pct_px_gt_2_of_255": round(float((d.max(axis=1) > 2/255).mean() * 100), 3),
          "pct_px_gt_16_of_255": round(float((d.max(axis=1) > 16/255).mean() * 100), 3)}))
