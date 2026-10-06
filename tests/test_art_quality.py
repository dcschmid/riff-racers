"""Behavioral regressions for artistic quotas and objective technical validity."""
import hashlib
import json
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'));sys.path.insert(0,str(ROOT/'tools/blender'))
from validation.art_quality import inspect, check_lods, check_driver_clips
from validation.art_policy import guidance, check_modifier, REDUCTION_DEFAULT
from asset_safety import output_path, runtime_path, unchanged_files


def fixture(path, triangles, change=None):
    binary=bytearray();views=[];accessors=[]
    def data(rows,kind,width,component=5126):
        start=len(binary);fmt='f' if component==5126 else 'I'
        for row in rows:binary.extend(struct.pack('<'+fmt*width,*row))
        views.append(dict(buffer=0,byteOffset=start,byteLength=len(binary)-start))
        accessors.append(dict(bufferView=len(views)-1,componentType=component,count=len(rows),type=kind))
        return len(accessors)-1
    attrs=dict(POSITION=data([(0,0,0),(1,0,0),(0,1,0)],'VEC3',3),
               NORMAL=data([(0,0,1)]*3,'VEC3',3),COLOR_0=data([(.5,.2,.8,.75)]*3,'VEC4',4))
    indices=data([(i%3,) for i in range(triangles*3)],'SCALAR',1,5125)
    doc=dict(asset=dict(version='2.0'),buffers=[dict(byteLength=len(binary))],bufferViews=views,accessors=accessors,
             materials=[dict(name='Surface')],meshes=[dict(primitives=[dict(attributes=attrs,indices=indices,material=0)])],
             nodes=[dict(mesh=0)],scenes=[dict(nodes=[0])],scene=0)
    if change:change(doc,binary)
    text=json.dumps(doc).encode();text+=b' '*((-len(text))%4)
    binary+=b'\0'*((-len(binary))%4)
    raw=struct.pack('<4sII',b'glTF',2,28+len(text)+len(binary))+struct.pack('<I4s',len(text),b'JSON')+text
    raw+=struct.pack('<I4s',len(binary),b'BIN\0')+binary;path.write_bytes(raw)
    return doc


class ArtQuality(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.path=self.root/'hero.glb'

    def test_old_caps_and_soft_range_excess_do_not_reject_exports(self):
        for category,count in [('drivers',30001),('karts',40001),('wheels',6001),('landmark',210001)]:
            with self.subTest(category=category):
                fixture(self.path,count)
                report=inspect(self.path,category)
                self.assertEqual(report['triangles'],count)
        self.assertTrue(report['warnings'])

    def test_unexpected_growth_is_advisory_only(self):
        for category in ('drivers','karts','wheels','architecture','vegetation','set-piece'):
            self.assertTrue(guidance(category,10000000)['warnings'])
        self.assertIsNone(guidance('drivers',18000,lod=1)['preferred_range'])

    def test_empty_and_corrupt_geometry_still_fail(self):
        fixture(self.path,0)
        with self.assertRaises(ValueError):inspect(self.path)
        fixture(self.path,1,lambda j,b:j['bufferViews'][0].update(byteLength=len(b)+1))
        with self.assertRaises(ValueError):inspect(self.path)
        fixture(self.path,1,lambda j,b:b.__setitem__(slice(len(b)-4,len(b)),struct.pack('<I',9)))
        with self.assertRaisesRegex(ValueError,'index'):inspect(self.path)

    def test_missing_material_normals_and_rig_still_fail(self):
        fixture(self.path,1,lambda j,b:j['meshes'][0]['primitives'][0]['attributes'].pop('NORMAL'))
        with self.assertRaisesRegex(ValueError,'normal'):inspect(self.path)
        fixture(self.path,1,lambda j,b:j['materials'][0].update(name='Unbound'))
        with self.assertRaisesRegex(ValueError,'Surface'):inspect(self.path)
        fixture(self.path,1,lambda j,b:j['materials'].clear())
        with self.assertRaisesRegex(ValueError,'material'):inspect(self.path)
        fixture(self.path,1,lambda j,b:j['nodes'][0].update(scale=[1,1]))
        with self.assertRaisesRegex(ValueError,'transform'):inspect(self.path)
        fixture(self.path,1,lambda j,b:j.update(textures=[dict(source=0)]))
        with self.assertRaisesRegex(ValueError,'image'):inspect(self.path)
        fixture(self.path,1)
        with self.assertRaisesRegex(ValueError,'rig'):inspect(self.path,'drivers',require_rig=True)

    def test_reduction_is_never_default_or_lod0(self):
        self.assertIsNone(REDUCTION_DEFAULT)
        for kind in ('DECIMATE','REMESH','WELD'):
            with self.assertRaises(ValueError):check_modifier(kind)
            with self.assertRaises(ValueError):check_modifier(kind,0,True)
            with self.assertRaises(ValueError):check_modifier(kind,1,False)
            check_modifier(kind,1,True)
        for kind in ('BEVEL','SUBSURF','WEIGHTED_NORMAL','TRIANGULATE','ARMATURE'):check_modifier(kind)

    def test_required_animation_states_are_a_minimum_not_a_clip_cap(self):
        def rig(doc,binary):
            doc['nodes'].append(dict(name='Root'))
            doc['skins']=[dict(joints=[1])]
        fixture(self.path,1,rig)
        clip=self.root/'extra-selection.glb'
        def animation(doc,binary):
            doc['meshes']=[];doc['nodes']=[dict(name='Root')]
            doc['accessors']=[];doc['bufferViews']=[]
            binary.clear()
            for rows,kind,width in [([(0,),(1,)],'SCALAR',1),([(0,0,0),(0,1,0)],'VEC3',3)]:
                start=len(binary)
                for row in rows:binary.extend(struct.pack('<'+'f'*width,*row))
                doc['bufferViews'].append(dict(buffer=0,byteOffset=start,byteLength=len(binary)-start))
                doc['accessors'].append(dict(bufferView=len(doc['bufferViews'])-1,componentType=5126,count=2,type=kind))
            doc['buffers'][0]['byteLength']=len(binary)
            doc['animations']=[dict(name='selection',samplers=[dict(input=0,output=1)],
                channels=[dict(sampler=0,target=dict(node=0,path='translation'))])]
        fixture(clip,1,animation)
        check_driver_clips(self.path,{'idle':clip,'selection':clip},['idle'])
        with self.assertRaisesRegex(ValueError,'Missing required'):
            check_driver_clips(self.path,{'selection':clip},['idle'])

    def test_source_and_runtime_candidates_are_protected(self):
        for folder in ('assets/source','assets/blender','assets/processed'):
            with self.assertRaises(ValueError):output_path(ROOT/folder/'hero.blend')
        with self.assertRaises(ValueError):output_path(ROOT/'assets/source/hero.blend',publish=True)
        with self.assertRaises(ValueError):runtime_path(ROOT/'assets/blender/hero.glb')
        with self.assertRaises(ValueError):runtime_path(ROOT/'assets/processed/hero.glb',lod=1)
        runtime_path(ROOT/'assets/processed/hero-lod1.glb',lod=1)
        fixture(self.path,1)
        with unchanged_files([self.path]):inspect(self.path)
        with self.assertRaises(RuntimeError):
            with unchanged_files([self.path]):self.path.write_bytes(b'changed')

    def test_lod_missing_master_changes_and_aliasing_fail(self):
        fixture(self.path,1);variant=self.root/'lod1.glb';fixture(variant,1)
        manifest=dict(master='hero.glb',master_sha256=hashlib.sha256(self.path.read_bytes()).hexdigest(),
                      required_levels=[1],lods=[dict(level=1,path='lod1.glb',category='wheels')])
        self.assertEqual(len(check_lods(manifest,self.root)),1)
        manifest['lods'][0]['path']='hero.glb'
        with self.assertRaisesRegex(ValueError,'master'):check_lods(manifest,self.root)
        manifest['lods'][0]['path']='lod1.glb';manifest['required_levels']=[1,2]
        with self.assertRaisesRegex(ValueError,'missing'):check_lods(manifest,self.root)
        manifest['required_levels']=[1]
        runtime=self.root/'runtime.glb';fixture(runtime,1)
        manifest.update(lod0='runtime.glb',lod0_sha256=hashlib.sha256(runtime.read_bytes()).hexdigest())
        manifest['lods'][0]['path']='runtime.glb'
        with self.assertRaisesRegex(ValueError,'master'):check_lods(manifest,self.root)
        manifest['lods'][0]['path']='lod1.glb';runtime.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'runtime changed'):check_lods(manifest,self.root)
        self.path.write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'master changed'):check_lods(manifest,self.root)
