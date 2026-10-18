"""Check actual approved meshes in all 25 assemblies and steering/lean extremes.

Background Blender, --python-exit-code 1. Intentional seat/glove contact and
mechanical hub/suspension interfaces are excluded; body/wheel penetrations fail.
"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from metal_kit_geometry import point


def kart_seat(name, explicit=None):
    """Candidate assemblies can be reviewed before catalog integration."""
    if explicit is not None:return explicit
    config=json.loads((ROOT/'game/content/racers.json').read_text())
    key=name.replace('-','_')
    if key not in config['karts']:
        raise ValueError('Unregistered candidate kart '+name+'; supply its authored --seat x y z')
    return config['karts'][key]['seat']


def meshes(category,name):
    with bpy.data.libraries.load(str(ROOT/f'assets/blender/{category}/{name}.blend'),link=False) as (src,dst):
        dst.objects=list(src.objects)
    return [o for o in dst.objects if o and o.type=='MESH']


def tree(objects,matrix=Matrix.Identity(4)):
    vertices=[];faces=[]
    for obj in objects:
        off=len(vertices);vertices.extend(matrix@obj.matrix_world@v.co for v in obj.data.vertices)
        faces.extend(tuple(off+i for i in p.vertices) for p in obj.data.polygons)
    return BVHTree.FromPolygons(vertices,faces,all_triangles=False)


def center(obj):
    return sum((obj.matrix_world@Vector(v) for v in obj.bound_box),Vector())/8


def main():
    config=json.loads((ROOT/'game/content/racers.json').read_text())
    drivers={key:meshes('drivers',key.replace('_','-')) for key in config['driver_assets']}
    karts={key:meshes('karts',key.replace('_','-')) for key in config['karts']}
    wheel=meshes('karts','kart-wheel');report=[]
    for kid,kart in karts.items():
        spec=config['karts'][kid];seat=Matrix.Translation(point(spec['seat']))
        grips=[o for o in kart if o.name.startswith('VIS_yoke-grip')]
        body=[o for o in kart if any(o.name.startswith('VIS_'+prefix) for prefix in
              ('nose-shell','cockpit-side-rail','speaker-side-pod','rear-fairing','fender-crown','fender-mount','armor-shoulder','pulse-rear-blade','dash-cowl'))]
        body_tree=tree(body)
        for angle in (-.32,0,.32):
            for x,y,z in spec['wheels']:
                transform=Matrix.Translation(point((x,y,z)))@Matrix.Rotation(angle if z>0 else 0,4,'Z')
                hits=body_tree.overlap(tree(wheel,transform))
                assert not hits,(kid,'wheel/body intersection',angle,x,z,len(hits))
        for did,driver in drivers.items():
            gloves=[o for o in driver if o.name.startswith('VIS_glove') and not any(s in o.name for s in ('thumb','knuckle'))]
            maximum=0
            for lean in (-.065,0,.065):
                transform=seat@Matrix.Rotation(-lean,4,'Y')
                for glove in gloves:
                    distance=min((transform@center(glove)-center(grip)).length for grip in grips)
                    maximum=max(maximum,distance)
                    assert distance<.065,(did,kid,'hand/grip',distance)
                visible=[o for o in driver if any(o.name.startswith('VIS_'+prefix) for prefix in
                         ('trouser-leg','sleeve','skin-head','glove'))]
                hits=body_tree.overlap(tree(visible,transform))
                assert not hits,(did,kid,'figure/body intersection',lean,len(hits))
            report.append(dict(driver=did,kart=kid,max_hand_offset_m=round(maximum,4)))
    out=ROOT/'build/evidence/roster-streetstyle/assembly.json';out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(combinations=report,wheel_steer_radians=[-.32,0,.32],driver_lean_radians=[-.065,0,.065]),indent=2)+'\n')
    print('ROSTER_ASSEMBLY_PASS',len(report),'combinations; steering, lean, hand contacts')


if __name__=='__main__': main()
