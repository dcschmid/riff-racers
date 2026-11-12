"""Sprint probe: geometric/attribute deviation between a reference GLB and a processed GLB (e.g. Draco).
blender -b --factory-startup --python geom_dev.py -- REF.glb OTHER.glb     (run with 5.3; imports both, nothing saved)
Reports: vertex/tri counts, max/mean nearest-vertex distance both ways (m), max normal angle (deg), max |skin weight diff|, max |color diff| (8 bit)."""
import bpy, sys, json, math
import numpy as np
from mathutils import Vector, kdtree
ref, oth = sys.argv[sys.argv.index("--") + 1:][:2]

def load(path):
    for o in list(bpy.data.objects): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.import_scene.gltf(filepath=path)
    pts, nrm, col, wts, tris = [], [], [], [], 0
    for ob in bpy.data.objects:
        if ob.type != "MESH": continue
        me = ob.data; mw = ob.matrix_world
        me.calc_loop_triangles(); tris += len(me.loop_triangles)
        names = {g.index: g.name for g in ob.vertex_groups}
        ca = next((c for c in me.color_attributes if c.name == "Color"), me.color_attributes[0] if len(me.color_attributes) else None)
        if ca is not None:
            if ca.domain == "CORNER":
                for d in ca.data: col.append(tuple(round(x, 4) for x in d.color))
            else:
                for d in ca.data: col.append(tuple(round(x, 4) for x in d.color))
        # per-vertex normals: use the split (loop) normals of the loops that touch each vertex (the importer stores custom normals per loop)
        ln = {}
        for lp in me.loops: ln.setdefault(lp.vertex_index, []).append((mw.to_3x3() @ me.corner_normals[lp.index].vector).normalized())
        for v in me.vertices:
            pts.append(mw @ v.co); nrm.append(ln.get(v.index, [(mw.to_3x3() @ v.normal).normalized()]))
            wts.append({names[g.group]: g.weight for g in v.groups if g.weight > 0})
    return pts, nrm, col, wts, tris

P0, N0, C0, W0, T0 = load(ref)
P1, N1, C1, W1, T1 = load(oth)
res = {"ref": ref.split("/")[-1], "other": oth.split("/")[-1], "verts": [len(P0), len(P1)], "tris": [T0, T1]}
def nearest(A, B):
    kd = kdtree.KDTree(len(B))
    for i, p in enumerate(B): kd.insert(p, i)
    kd.balance()
    out = []
    for p in A:
        co, idx, d = kd.find(p); out.append((d, idx))
    return out
kd1 = kdtree.KDTree(len(P1))
for i, p in enumerate(P1): kd1.insert(p, i)
kd1.balance()
dists, nang, wdiff = [], [], 0.0
for i, p in enumerate(P0):
    co, j0, d = kd1.find(p); dists.append(d)
    cands = [j for (_, j, _) in kd1.find_range(p, max(d * 1.5, 1e-4) + 2e-4)] or [j0]
    best = min(min(n0.angle(n1, 0.0) for n1 in N1[j]) for j in cands for n0 in N0[i][:1]) if False else None
    # every ref corner normal must have a matching other corner normal at the same position
    worst = 0.0
    for n0 in N0[i]:
        a = min(n0.angle(n1, 0.0) for j in cands for n1 in N1[j])
        worst = max(worst, a)
    nang.append(math.degrees(worst))
    if W0[i]:
        wdiff = max(wdiff, min(max(abs(W0[i].get(k, 0.0) - W1[j].get(k, 0.0)) for k in set(W0[i]) | set(W1[j])) for j in cands))
a = np.array(dists)
res["max_dist_ref_to_other_m"] = round(float(a.max()), 6); res["mean_dist_m"] = round(float(a.mean()), 7); res["p99_dist_m"] = round(float(np.percentile(a, 99)), 6)
res["max_normal_angle_deg"] = round(max(nang), 3); res["mean_normal_angle_deg"] = round(float(np.mean(nang)), 4)
res["max_skin_weight_diff"] = round(wdiff, 5) if any(W0) else None
U0 = sorted(set(C0)); U1 = np.array(sorted(set(C1)), dtype=np.float32) if C1 else None
if C0 and C1:
    cd = max(float(np.abs(U1 - np.array(c, dtype=np.float32)).max(axis=1).min()) for c in U0)
    res["unique_colors"] = [len(U0), len(U1)]
    res["max_color_diff_8bit_incl_alpha"] = round(cd * 255, 3)
    res["alpha_codes_ref"] = sorted({c[3] for c in U0})[:10]; res["alpha_codes_other"] = sorted({round(float(c[3]), 4) for c in U1})[:12]
print("GEOMDEV " + json.dumps(res))
