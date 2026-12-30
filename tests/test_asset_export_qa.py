"""Export QA gate (A09): collider names, unapplied transforms, QAL, provenance list."""
import json,struct,sys,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools/validation'))
import asset_export_qa as qa

def glb(nodes,vertex_count=3,joints=None):
    doc={'asset':{'version':'2.0'},'buffers':[{'byteLength':vertex_count*12}],'bufferViews':[{'buffer':0,'byteLength':vertex_count*12}],
         'accessors':[{'bufferView':0,'componentType':5126,'count':vertex_count,'type':'VEC3','min':[0,0,0],'max':[1,1,0]}],
         'meshes':[{'name':'m','primitives':[{'attributes':{'POSITION':0}}]}],'materials':[{'name':'Surface'}],'nodes':nodes}
    if joints:doc['skins']=[{'joints':joints}]
    text=json.dumps(doc).encode();text+=b' '*(-len(text)%4);binary=bytes(vertex_count*12)
    body=struct.pack('<I4s',len(text),b'JSON')+text+struct.pack('<I4s',len(binary),b'BIN\0')+binary
    return struct.pack('<4sII',b'glTF',2,12+len(body))+body

class ExportQa(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        (self.root/'assets/processed/metal').mkdir(parents=True);(self.root/'assets/licenses').mkdir(parents=True)
        self.registry={'packs':[],'local_assets':[{'id':'own','license':'LicenseRef-Project-Original','output':'assets/processed/metal/','source':'x'}]}
    def tearDown(self):self.tmp.cleanup()
    def put(self,name,nodes,joints=None):
        (self.root/'assets/processed/metal'/(name+'.glb')).write_bytes(glb(nodes,joints=joints))
    def run_scan(self):return qa.scan(self.root,self.registry)
    def test_clean_module_passes_and_is_listed_with_hash_and_provenance(self):
        self.put('plain',[{'name':'plain','mesh':0}])
        records,errors,_=self.run_scan()
        self.assertEqual(errors,[])
        self.assertEqual((records[0]['triangles'],records[0]['provenance'],records[0]['registry_ids']),(1,'REGISTRY','own'))
        self.assertEqual(len(records[0]['sha256']),64)
    def test_collider_and_lod_names_fail(self):
        for name in ('UCX_plain','plain_collision','plain.LOD1','COL_wall'):
            with self.subTest(name=name):
                self.put('plain',[{'name':name,'mesh':0}])
                self.assertTrue(any('collider or LOD' in e for e in self.run_scan()[1]))
    def test_names_that_merely_contain_letters_pass(self):
        for name in ('collar','coliseum','scholar','color-bar'):
            with self.subTest(name=name):
                self.put('plain',[{'name':name,'mesh':0}])
                self.assertEqual(self.run_scan()[1],[])
    def test_unapplied_transform_fails_also_through_a_parent(self):
        self.put('plain',[{'name':'plain','mesh':0,'scale':[2,2,2]}])
        self.assertTrue(any('unapplied transform' in e for e in self.run_scan()[1]))
        self.put('plain',[{'name':'root','children':[1],'translation':[0,1,0]},{'name':'plain','mesh':0}])
        self.assertTrue(any('unapplied transform' in e for e in self.run_scan()[1]))
        self.put('plain',[{'name':'plain','mesh':0,'scale':[-1,1,1]}])
        self.assertTrue(any('unapplied transform' in e for e in self.run_scan()[1]))
    def test_a_part_may_hang_clean_on_a_moved_bone(self):
        bone={'name':'chassis','children':[1],'translation':[0,.3,0],'rotation':[.6,0,0,.8]}
        self.put('plain',[bone,{'name':'plain','mesh':0}],[0])
        self.assertEqual(self.run_scan()[1],[])
        for nodes,joints in (([bone,{'name':'plain','mesh':0}],[1]),                                     # the parent is no bone
                             ([bone,{'name':'plain','mesh':0,'translation':[0,.1,0]}],[0]),              # the part has an offset of its own
                             ([{**bone,'scale':[2,2,2]},{'name':'plain','mesh':0}],[0]),                 # a scaled bone
                             ([{**bone,'scale':[-1,1,1]},{'name':'plain','mesh':0}],[0])):               # a mirrored bone
            with self.subTest(nodes=nodes,joints=joints):
                self.put('plain',nodes,joints)
                self.assertTrue(any('unapplied transform' in e for e in self.run_scan()[1]))
    def test_file_named_by_no_registry_entry_fails(self):
        self.registry['local_assets'][0]['output']='assets/processed/other/'
        self.put('plain',[{'name':'plain','mesh':0}])
        records,errors,_=self.run_scan()
        self.assertEqual(records[0]['provenance'],'UNMAPPED')
        self.assertTrue(any('no entry in assets/licenses/registry.json' in e for e in errors))
    def test_qal_entry_fails(self):
        self.registry['packs'].append({'id':'bad','license':'Quaternius Asset License (QAL)'})
        self.assertTrue(any('QAL' in e for e in self.run_scan()[1]))
    def test_shipped_repository_passes(self):
        records,errors,_=qa.scan(ROOT)
        self.assertEqual(errors,[])
        self.assertGreater(len(records),1000)

if __name__=='__main__':unittest.main()
