#!/usr/bin/env python3
"""Distance of the race intro camera to the scenery of every track, including parts without collision.
Samples the real intro (intro_paths.lua: every grid slot, both flights, both sides, clear and fog, 20 Hz) and measures against the exported triangles. numpy only.
tests/test_intro_clearance.py runs it in every validation; on its own: python3 tools/validation/intro_geometry.py [track ...]
"""
import csv,json,subprocess,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(ROOT/'tools/validation'),str(ROOT/'tools/asset_import')]
import track_paths
from generate import shared_parts
from glb import GLB
LIMIT=.45                                   # m the camera keeps from everything, also between two samples
REACH=4.5                                   # m: farther away than this is only reported as "at least"
INDEX={5121:'u1',5123:'<u2',5125:'<u4'}
def poses():
    """{track id: rows of t, eye xyz, target xyz}; Lua writes to the real stdout, so it runs in a process of its own"""
    code='import sys;sys.path.insert(0,"tools/validation");import lua;sys.exit(lua.run("package.path=\\"./?.lua;\\"..package.path\\n"+open("tools/validation/intro_paths.lua").read()))'
    text=subprocess.run([sys.executable,'-c',code],cwd=ROOT,capture_output=True,text=True,check=True).stdout
    out={}
    for row in csv.reader(line for line in text.splitlines() if line.startswith('POSE,')):out.setdefault(row[1],[]).append([float(v) for v in row[3:]])
    return {name:np.array(rows) for name,rows in out.items()}
def triangles(file,item=None):
    glb,out=GLB(file),[]
    def read(index,kind,width):
        accessor=glb.doc['accessors'][index];view=glb.doc['bufferViews'][accessor['bufferView']]
        return np.frombuffer(glb.binary,kind,accessor['count']*width,view.get('byteOffset',0)+accessor.get('byteOffset',0))
    for part in (p for mesh in glb.doc['meshes'] for p in mesh['primitives']):
        points=read(part['attributes']['POSITION'],'<f4',3).reshape(-1,3).astype(float)
        out.append(points[read(part['indices'],INDEX[glb.doc['accessors'][part['indices']]['componentType']],1).astype('i8')].reshape(-1,3,3))
    out=np.concatenate(out)
    if item:                                # a part that is a model of its own (track['shared_parts']) at its place
        c,s=np.cos(item['yaw']),np.sin(item['yaw'])
        out=out*item.get('scale',[1])[0]@np.array([[c,0,s],[0,1,0],[-s,0,c]]).T+[item['position'][axis] for axis in 'xyz']
    return out
def distance(point,tri):
    """Each point (n,3) to its own triangle (n,3,3)."""
    a,b,c=tri[:,0],tri[:,1],tri[:,2]
    normal=np.cross(b-a,c-a);size=(normal*normal).sum(1)
    inside=size>1e-14                       # a triangle without area has only edges
    edge=np.full(len(point),np.inf)
    for u,v in ((a,b),(b,c),(c,a)):
        way,rel=v-u,point-u
        inside&=(np.cross(way,rel)*normal).sum(1)>=0
        along=np.clip((rel*way).sum(1)/np.maximum((way*way).sum(1),1e-18),0,1)
        edge=np.minimum(edge,((rel-along[:,None]*way)**2).sum(1))
    plane=((point-a)*normal).sum(1)**2/np.maximum(size,1e-14)
    return np.sqrt(np.where(inside,np.minimum(edge,plane),edge))
def clearance(eyes,tris):
    """Distance of each eye to the nearest triangle, at most REACH."""
    out=np.full(len(eyes),REACH);low,high=tris.min(1)-REACH,tris.max(1)+REACH
    cells=np.floor(eyes/3).astype(int)
    for cell in np.unique(cells,axis=0):
        mine=np.where((cells==cell).all(1))[0]
        near=np.where(((high>=eyes[mine].min(0))&(low<=eyes[mine].max(0))).all(1))[0]
        if len(near):
            i,k=np.meshgrid(mine,near,indexing='ij')
            out[mine]=np.minimum(out[mine],distance(eyes[i.ravel()],tris[k.ravel()]).reshape(i.shape).min(1))
    return out
def check(track_id,samples):
    paths=track_paths.for_id(track_id)
    built=[(ROOT/file,None) for file in sorted((ROOT/paths.glb_dir).glob('metal-circuit-*.glb'))]
    built+=[(ROOT/item['asset'],item) for item in shared_parts(json.loads((ROOT/paths.track_json).read_text()))]
    eye=samples[:,1:4];parts=[]
    for file,item in built:
        tri=triangles(file,item)
        parts.append(tri[((tri.max(1)>=eye.min(0)-REACH)&(tri.min(1)<=eye.max(0)+REACH)).all(1)])
    unique,inverse=np.unique(eye,axis=0,return_inverse=True)
    dist=clearance(unique,np.concatenate(parts))[inverse.ravel()]
    step=np.diff(samples[:,0]);same_run=(step>.01)&(step<.06)
    bound=np.minimum(dist[1:],dist[:-1])-np.linalg.norm(np.diff(eye,axis=0),axis=1)/2
    slow=same_run&(np.minimum(dist[1:],dist[:-1])<REACH)      # where nothing is within REACH the half step of the fast flight says nothing
    worst=int(dist.argmin())
    return dict(track=track_id,samples=len(eye),clearance_m=round(float(dist[worst]),4),
        continuous_lower_bound_m=round(float(bound[slow].min()),4) if slow.any() else REACH,worst_pose=samples[worst].tolist(),triangles=sum(map(len,parts)))
def report(tracks=None):
    return [check(name,rows) for name,rows in poses().items() if not tracks or name in tracks]
if __name__=='__main__':
    rows=report(sys.argv[1:])
    for row in rows:print(row,'' if row['continuous_lower_bound_m']>LIMIT else '<- closer than %.2f m: correct the path or intro.grid_side of the track'%LIMIT)
    sys.exit(any(row['continuous_lower_bound_m']<=LIMIT for row in rows))
