"""Protect original likeness, skeleton compatibility and visible trophy lift contracts."""
import hashlib,json,math,re,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'tools/validation'),str(ROOT/'tools/asset_import')]
import numpy as np
import reaction_clips,trophy_lift
from forma_racers import Source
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
                self.assertGreater(end[1][3],head[1][3])                                                     # the trophy stands on the hand, so all of it is above this
                for axis in range(3):self.assertAlmostEqual(end[axis][3],world(hold,0,'hand.R')[axis][3],places=4)
    def test_the_trophy_stands_on_the_open_hand_and_touches_nobody(self):
        # docs/trophies.md. The trophy is moved by driver_preview.lua, the hand by trophy_lift.py: both must use the same numbers.
        lua=(ROOT/'game/ui/presentation/driver_preview.lua').read_text()
        held=dict(re.findall(r'(\w+)=([^,{}]+)',re.search(r'M\.HELD=\{(.+)\}',lua).group(1)))
        size,under,seen,lands,turns,up=(float(np.prod([float(x) for x in held[k].split('*')])) for k in ('scale','under','seen','lands','turns','up'))
        self.assertEqual([size,lands,turns,up],[trophy_lift.HELD,trophy_lift.LANDS,trophy_lift.LIFT,trophy_lift.UP]);self.assertAlmostEqual(under,trophy_lift.UNDER,places=6);self.assertLess(seen,lands)
        turn=math.radians(float(re.search(r'rad\((-?\d+)\)',held['turn']).group(1)))
        cup=Source(ROOT/'assets/processed/presentation/metal-champion-trophy.glb');part=cup.doc['meshes'][0]['primitives'][0]
        v=cup.read(part['attributes']['POSITION']).astype(float)*size;tri=v[cup.read(part['indices']).reshape(-1,3).astype(int)]
        self.assertAlmostEqual(v[:,1].min(),-under,places=3);self.assertLess(np.hypot(*v[v[:,1]<.01-under][:,[0,2]].T).max(),trophy_lift.FOOT)      # the underside
        grid=[(a/14,b/14) for a in range(15) for b in range(15-a)]
        surface=np.concatenate([tri[:,0]*(1-a-b)+tri[:,1]*a+tri[:,2]*b for a,b in grid])
        cell=lambda p:np.clip(((p[:,:2]+1)*100).astype(int),0,199)                                          # 1 cm squares seen from the front: the trophy fills each from its first to its last surface
        near,far=np.full((200,200),9.),np.full((200,200),-9.);c=cell(surface)
        np.minimum.at(near,(c[:,0],c[:,1]),surface[:,2]);np.maximum.at(far,(c[:,0],c[:,1]),surface[:,2])
        assets=json.loads((ROOT/'game/content/racers.json').read_text())['driver_assets']
        fingers=('hand','index','middle','ring','pinky','thumb')
        for driver,asset in assets.items():
            slug=driver.replace('_','-');mesh=Source(ROOT/asset['model']);names=[mesh.names[j] for j in mesh.doc['skins'][0]['joints']]
            bind=mesh.read(mesh.doc['skins'][0]['inverseBindMatrices']).astype(float).reshape(-1,4,4).transpose(0,2,1)
            own=reaction_clips.Clip(ROOT/'assets/processed/drivers'/(slug+'-animations')/'standing_idle.glb')
            self.assertEqual(asset['trophy_hand'],trophy_lift.open_hand(mesh,own,driver)['rest'],driver)
            parts=[p['attributes'] for m in mesh.doc['meshes'] for p in m['primitives']]
            points=np.concatenate([mesh.read(a['POSITION']).astype(float) for a in parts]);joints=np.concatenate([mesh.read(a['JOINTS_0']) for a in parts]);weights=np.concatenate([mesh.read(a['WEIGHTS_0']).astype(float) for a in parts])
            weights/=weights.sum(1,keepdims=True)
            body=np.array([not(names[j].endswith('.R') and names[j].split('_')[0].split('.')[0] in fingers) for j in joints[np.arange(len(joints)),weights.argmax(1)]])
            for name,frames in (('trophy_raise',(32,45,60,75,90,179)),('trophy_hold',(0,40,80))):
                clip=reaction_clips.Clip(ROOT/'assets/processed/presentation'/slug/(name+'.glb'));turned={b:clip.world_rot(b) for b in names};at={b:clip.world_pos(b) for b in names}
                row,ahead,palm=trophy_lift.hand_frame(clip,'.R')
                for f in frames:
                    with self.subTest(driver=driver,clip=name,frame=f):
                        self.assertGreater(reaction_clips.qrot(turned['hand.R'][f:f+1],palm)[0][1],.93,'the palm points up')
                        skin=np.zeros((len(points),3))
                        for k in range(4):
                            j=joints[:,k]
                            local=np.einsum('nij,nj->ni',bind[j][:,:3,:3],points)+bind[j][:,:3,3]
                            skin+=weights[:,k:k+1]*(reaction_clips.qrot(np.stack([turned[n][f] for n in names])[j],local)+np.stack([at[n][f] for n in names])[j])
                        stand=at['hand.R'][f]+reaction_clips.qrot(turned['hand.R'][f:f+1],np.array(asset['trophy_hand']))[0]+[0,under,0]
                        t=f/30 if name=='trophy_raise' else up;r=min(1,max(0,(t-turns)/(up-turns)));yaw=turn*(1-r*r*r*(r*(6*r-15)+10))
                        p=(skin[body]-stand)@np.array([[math.cos(yaw),0,math.sin(yaw)],[0,1,0],[-math.sin(yaw),0,math.cos(yaw)]]);p=p[(abs(p[:,0])<.9)&(abs(p[:,1])<.9)]
                        inside=np.ones(len(p),bool)                                                          # a corner is inside when everything 8 mm around it is
                        for dx,dy in ((.008,0),(-.008,0),(0,.008),(0,-.008)):
                            c=cell(p+[dx,dy,0]);inside&=(p[:,2]>near[c[:,0],c[:,1]]+.008)&(p[:,2]<far[c[:,0],c[:,1]]-.008)
                        self.assertEqual(int(inside.sum()),0,'corners of the figure inside the trophy')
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
        for name in ('championship-stage','championship-trophy','metal-champion-trophy'):
            result=inspect(ROOT/'assets/processed/presentation'/(name+'.glb'))
            self.assertGreater(result['triangles'],100)
