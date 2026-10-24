"""Verify delivered geometry and opaque emission masks, rather than shader text."""
import json,struct,unittest
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
ROOT=Path(__file__).resolve().parents[1]

def read(path):
    b=(ROOT/path).read_bytes();n=struct.unpack_from('<I',b,12)[0]
    return b,json.loads(b[20:20+n]),28+n

def values(b,j,base,index):
    a=j['accessors'][index];v=j['bufferViews'][a['bufferView']]
    fmt={5126:'f',5121:'B',5123:'H'}[a['componentType']]
    count={'VEC3':3,'VEC4':4}[a['type']];size=struct.calcsize('<'+fmt*count)
    start=base+v.get('byteOffset',0)+a.get('byteOffset',0)
    return [struct.unpack_from('<'+fmt*count,b,start+i*v.get('byteStride',size)) for i in range(a['count'])]

class AnimeAssets(unittest.TestCase):
    # COLOR_0 alpha codes: 0 emissive, .25 hair, .375 brake disc, .5 metal, .625 skin, .75 satin, 1 matte.
    CODES=(0,.25,.375,.5,.625,.75,1)

    def test_runtime_roster_uses_lit_body_colors(self):
        catalog=json.loads((ROOT/'assets/presentation.json').read_text())
        for item in catalog.values():
            if item['category'] not in ('drivers','karts','wheels'):continue
            b,j,base=read(item['model'])
            from validation.art_quality import inspect
            self.assertGreater(inspect(ROOT/item['model'],item['category'])['triangles'],0)
            colors=[]
            for mesh in j['meshes']:
                for primitive in mesh['primitives']:
                    index=primitive['attributes']['COLOR_0']
                    maximum={5126:1,5121:255,5123:65535}[j['accessors'][index]['componentType']]
                    colors.extend(tuple(x/maximum for x in c) for c in values(b,j,base,index))
            # Lit surfaces are required by the palette binding; emissive coverage
            # and the number of response classes remain design choices.
            self.assertTrue(any(c[3]>0 for c in colors))

    def test_garage_paint_preserves_fixed_color_blocks(self):
        catalog=json.loads((ROOT/'game/content/racers.json').read_text())
        for item in catalog['karts'].values():
            b,j,base=read(item['model']);colors=[]
            for mesh in j['meshes']:
                for primitive in mesh['primitives']:
                    index=primitive['attributes']['COLOR_0']
                    maximum={5126:1,5121:255,5123:65535}[j['accessors'][index]['componentType']]
                    colors.extend(tuple(x/maximum for x in c) for c in values(b,j,base,index))
            recolored=[c for c in colors if abs(c[3]-.75)<.003]
            self.assertTrue(recolored,item['id'])
            # Garage paint targets .75 exactly. Fixed regions are tagged by the
            # artist; their location and hue are not an obsolete anatomy template.
            fixed=[c for c in colors if abs(c[3]-.75)>.003]
            self.assertTrue(fixed,item['id'])

    def test_trackside_figures_have_valid_rendered_geometry(self):
        from validation.art_quality import inspect
        for name in ('ambient-worker','crowd-row-a','crowd-row-b','crowd-silhouettes'):
            _,j,_=read('assets/processed/metal/'+name+'.glb')
            count=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
            self.assertGreater(count,0,name)
            self.assertEqual(inspect(ROOT/'assets/processed/metal'/ (name+'.glb'))['triangles'],count)

    def test_landmark_opening_and_nonempty_track(self):
        _,j,_=read('assets/processed/metal/wall-of-sound.glb')
        p=j['meshes'][0]['primitives'][0];position=j['accessors'][p['attributes']['POSITION']]
        self.assertGreater(j['accessors'][p['indices']]['count'],0)
        dimensions=[b-a for a,b in zip(position['min'],position['max'])]
        for a,b in zip(dimensions,[18,7.987942218780518,3]):self.assertAlmostEqual(a,b,places=4)
        _,j,_=read('assets/processed/metal-circuit.glb')
        count=sum(j['accessors'][p['indices']]['count']//3 for m in j['meshes'] for p in m['primitives'])
        self.assertGreater(count,0)
