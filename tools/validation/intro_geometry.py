#!/usr/bin/env python3
"""Check exported real intro samples against the processed track triangles, including noncollision art.
QA-only dependencies: numpy, trimesh, scipy, rtree. Run intro_paths.lua first.
"""
import csv,json,sys
from pathlib import Path
import numpy as np
import trimesh
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'asset_import'))
from track_paths import TrackPaths
rows=list(csv.reader(Path('build/intro-poses.csv').open()))
report=[]
for entry in json.loads(Path('game/content/tracks.json').read_text()):
    paths=TrackPaths(entry)
    samples=np.array([[float(v) for v in r[3:]] for r in rows if r[1]==entry['id']])
    eye=samples[:,1:4]
    low,high=eye.min(axis=0)-40,eye.max(axis=0)+40
    parts=[]
    for file in sorted(paths.glb_dir.glob('metal-circuit-*.glb')):
        scene=trimesh.load(file)
        if np.any(scene.bounds[1]<low) or np.any(scene.bounds[0]>high):continue
        mesh=scene.to_geometry()
        tri=mesh.triangles
        keep=np.all(tri.max(axis=1)>=low,axis=1)&np.all(tri.min(axis=1)<=high,axis=1)
        if keep.any():parts.append(trimesh.Trimesh(vertices=tri[keep].reshape(-1,3),faces=np.arange(keep.sum()*3).reshape(-1,3),process=False))
    mesh=trimesh.util.concatenate(parts)
    unique,inverse=np.unique(eye,axis=0,return_inverse=True)
    _,distances,_=trimesh.proximity.closest_point(mesh,unique)
    distance=distances[inverse]
    consecutive=(np.diff(samples[:,0])>.01)&(np.diff(samples[:,0])<.06)
    segment=np.linalg.norm(np.diff(eye,axis=0),axis=1)
    bound=np.minimum(distance[1:],distance[:-1])-segment/2
    continuous=float(bound[consecutive].min())
    worst=int(distance.argmin())
    result=dict(track=entry['id'],samples=len(eye),clearance_m=round(float(distance[worst]),4),continuous_lower_bound_m=round(continuous,4),worst_pose=samples[worst].tolist(),triangles=len(mesh.faces))
    report.append(result);print(result,flush=True)
Path('build/intro-geometry.json').write_text(json.dumps(report,indent=2)+'\n')
assert all(r['continuous_lower_bound_m']>.45 for r in report),'Camera approaches art within .45 m; correct anchors/path'
