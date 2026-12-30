"""Protect original likeness, skeleton compatibility and visible trophy lift contracts."""
import hashlib,json,math,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
from glb import GLB
from art_quality import inspect,check_driver_clips

def mul(a,b):return [[sum(a[i][k]*b[k][j] for k in range(4)) for j in range(4)] for i in range(4)]
def world(asset,frame_index,bone):
    doc=asset.doc;nodes=doc['nodes'];trs={}
    for c in doc['animations'][0]['channels']:
        if c['target']['path']=='weights':continue          # the face
        s=doc['animations'][0]['samplers'][c['sampler']];values=list(asset.values(s['output']))
        trs.setdefault(c['target']['node'],{})[c['target']['path']]=values[min(frame_index,len(values)-1)]
    parents={child:i for i,n in enumerate(nodes) for child in n.get('children',[])}
    def matrix(i):
        n=nodes[i];v={**n,**trs.get(i,{})};x,y,z,w=v.get('rotation',(0,0,0,1));sx,sy,sz=v.get('scale',(1,1,1));tx,ty,tz=v.get('translation',(0,0,0))
        m=[[(1-2*(y*y+z*z))*sx,2*(x*y-z*w)*sy,2*(x*z+y*w)*sz,tx],
           [2*(x*y+z*w)*sx,(1-2*(x*x+z*z))*sy,2*(y*z-x*w)*sz,ty],
           [2*(x*z-y*w)*sx,2*(y*z+x*w)*sy,(1-2*(x*x+y*y))*sz,tz],[0,0,0,1]]
        return mul(matrix(parents[i]),m) if i in parents else m
    return matrix(next(i for i,n in enumerate(nodes) if n.get('name')==bone))

class ChampionshipShow(unittest.TestCase):
    def test_sources_preserved_and_exports_registered(self):
        m=json.loads((ROOT/'assets/processed/presentation/manifest.json').read_text())
        for path,sha in {**m['source_sha256'],**m['outputs']}.items():
            with self.subTest(path=path):self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),sha)
    def test_clips_match_each_original_skeleton_and_raise_hand(self):
        # Rig folders hold the trophy clips; `concept/` holds the cut-out concept art of drivers without a rig and is checked below.
        folders=[f for f in sorted((ROOT/'assets/processed/presentation').iterdir()) if f.is_dir() and (f/'trophy_raise.glb').exists()]
        self.assertEqual(len(folders),12,'every integrated driver rig keeps its trophy clips')
        for folder in folders:
            with self.subTest(driver=folder.name):
                mesh=ROOT/'assets/processed/drivers'/(folder.name+'.glb')
                clips={name:folder/(name+'.glb') for name in ('trophy_raise','trophy_hold')}
                check_driver_clips(mesh,clips,clips.keys())
                lift=GLB(clips['trophy_raise']);hold=GLB(clips['trophy_hold'])
                start=world(lift,0,'hand.R');end=world(lift,179,'hand.R');head=world(lift,179,'head')        # 180 frames: driver_preview.lua TROPHY_RAISE
                self.assertGreater(end[1][3]-start[1][3],.28)
                self.assertGreater(end[1][3],head[1][3]+.12)
                for axis in range(3):self.assertAlmostEqual(end[axis][3],world(hold,0,'hand.R')[axis][3],places=4)
    def test_concept_art_cutouts_are_registered_and_transparent(self):
        # The fallback cut-outs (no driver is shown from them any more) are kept; they are shown from approved hero art with the backdrop removed (tools/asset_import/concept_cutouts.py).
        from PIL import Image
        m=json.loads((ROOT/'assets/processed/presentation/manifest.json').read_text())['concept_art']
        for driver in ('imani_reed',):
            for suffix in ('','_head'):
                path='assets/processed/presentation/concept/'+driver+suffix+'.png'
                with self.subTest(path=path):
                    self.assertEqual(hashlib.sha256((ROOT/path).read_bytes()).hexdigest(),m['outputs'][path])
                    image=Image.open(ROOT/path);self.assertEqual(image.mode,'RGBA')
                    alpha=image.getchannel('A');lo,hi=alpha.getextrema()
                    self.assertEqual((lo,hi),(0,255),'cut-out has both transparent backdrop and opaque figure')
                    self.assertEqual(alpha.getpixel((2,2)),0,'corner is backdrop')
    def test_props_use_real_surface_geometry(self):
        for name in ('championship-stage','championship-trophy'):
            result=inspect(ROOT/'assets/processed/presentation'/(name+'.glb'))
            self.assertGreater(result['triangles'],100)
