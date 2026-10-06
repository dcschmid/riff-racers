"""In-place contour and colour edits, plus a few added garment forms; the production body/clothing topology is kept.

Jacket and crop top are separated by value (violet-black shell over a near-black top, purple lining,
orange hem piping) so the jacket reads as a garment, not painted body geometry. Trousers get a baggy thigh
and a gathered ankle; boots and the elastic ankle cuff live in mika_boots.py.
"""
import math
import bpy
from mika_style import game,SKIN,PINK,ROSE,PURPLE,ORANGE,BLACK,PANTS,mix,smoothstep
from anime_forms import paint,loft,build
from hero_forms import curve,profile
from metal_kit_geometry import point
from mika_style import tagged

JACKET_SHELL=(.118,.092,.165)       # violet-black: lifts off the crop top without leaving the black palette
JACKET_LINING=(.24,.05,.52)
CROP_TOP=(.040,.030,.058)
HEM_ORANGE=(1,.265,.025)


def gaussian(x,c,w):
    return math.exp(-((x-c)/w)**2)


def jacket_color(p,n):
    outer=n.x*p.x+n.z*(p.z+.025)>=0
    if not outer:return JACKET_LINING
    if p.y<.198:return HEM_ORANGE,'satin'
    return mix(JACKET_SHELL,(.16,.125,.215),.5*smoothstep((p.y-.30)/.15))


# Trouser ring radii at hip, thigh, upper/lower thigh, knee, calf, ankle puff, cuff.
TROUSER_PATH_Y=[-.017,-.12,-.27,-.39,-.445,-.58,-.70,-.75]
TROUSER_RADII=[.075,.086,.081,.067,.064,.063,.061,.041]


def refine_forms(scene):
    for obj in list(scene.objects):
        if obj.type!='MESH':continue
        name=obj.name
        if obj.get('mika_contour_revision')==2:continue
        for v in obj.data.vertices:
            p=game(v.co);x,y,z=p
            if 'cropped-jacket' in name:
                scale=1+.068*gaussian(y,.40,.075)+.125*gaussian(y,.205,.045)
                v.co.x*=scale;v.co.y=-(-.025+(z+.025)*scale)
            elif 'sleeve-' in name:
                # Expand sleeve loft relative to the rest arm axis, not the origin.
                cx=(1 if x>0 else -1)*(.15+(.32-.15)*max(0,min(1,(.433-y)/.305)))
                puff=1+.10*gaussian(y,.31,.09)+.07*gaussian(y,.185,.04)
                v.co.x=cx+(x-cx)*puff;v.co.y=-(-.023+(z+.023)*puff)
            elif 'bare-forearm' in name:
                s=1 if x>0 else -1;cx=s*(.323+.052*max(0,min(1,(.137-y)/.172)))
                scale=.91+.07*gaussian(y,.08,.065)
                v.co.x=cx+(x-cx)*scale;v.co.y=-(-.023+(z+.023)*scale)
            elif 'trouser-leg' in name:
                s=1 if name.endswith('R') else -1
                path=[(s*.079,-.017,-.02),(s*.084,-.12,-.02),(s*.087,-.27,-.02),(s*.09,-.39,-.02),
                      (s*.091,-.445,-.02),(s*.092,-.58,-.02),(s*.094,-.70,-.02),(s*.094,-.75,-.02)]
                # Keep every existing vertex, cutout and boundary, refit its ring.
                points,radii=curve(path,TROUSER_RADII,36)
                j=(v.index%(36*32))//32;k=v.index%32;a=math.tau*k/32
                cx,yy,cz=points[j];r=radii[j]-(.003 if v.index>=36*32 else 0)
                # Knee fold, then a soft blouse above the cuff so the leg reads baggy-to-gathered.
                r*=1+.028*gaussian(yy,-.399,.027)+.105*gaussian(yy,-.678,.030)
                v.co.x=cx+r*math.cos(a);v.co.y=-(cz+r*math.sin(a));v.co.z=yy
        obj.data.update();obj['mika_contour_revision']=2
        if 'skin-' in name or 'bare-forearm' in name or name=='VIS_neck':
            if 'skin-head' not in name:paint(obj,lambda p,n:SKIN,'skin')
        if name=='VIS_neck':
            # Soft shade under the jaw so the neck separates from the chin.
            paint(obj,lambda p,n:mix(SKIN,(.84,.60,.56),.55*smoothstep((p.y-.50)/.075)),'skin')
        if 'cropped-jacket' in name:paint(obj,jacket_color,'matte',per_face=True)
        if name=='VIS_crop-top':paint(obj,lambda p,n:mix(CROP_TOP,(.06,.045,.085),.4*smoothstep((p.y-.30)/.18)),'matte')
        if 'sleeve-' in name:
            # Only the racing color panels receive satin, while black textile stays matte.
            attr=obj.data.color_attributes['Color']
            for c in attr.data:
                if c.color[0]>.25 and c.color[2]<.15:c.color[3]=.75
                elif c.color[0]<.12 and c.color[1]<.12 and c.color[2]<.16:c.color=(*JACKET_SHELL,c.color[3])
        if 'trouser-leg' in name:
            def trouser_color(p,n):
                s=1 if p.x>0 else -1
                if n.x*s>.69:return ORANGE if p.y<-.51 else PURPLE
                return mix(PANTS,(.14,.108,.18),.25*gaussian(p.y,-.19,.19))
            paint(obj,trouser_color,'matte',per_face=True)
        if 'hair-crown' in name:
            paint(obj,lambda p,n:mix(ROSE,PINK,.63+.23*max(0,n.y)+.10*max(0,n.z)),'hair')


COLLAR_ROWS=[(.436,.066,.058),(.474,.060,.053),(.514,.062,.054),(.548,.072,.062)]


def build_collar():
    """Stand-up jacket collar open at the front: violet-black shell, purple lining, orange top piping."""
    rows=profile(COLLAR_ROWS,14);C=34;R=len(rows);N=C*R;verts=[];faces=[]
    for inner in (False,True):
        for y,w,d in rows:
            for k in range(C):
                a=math.radians(128+k*284/(C-1));r=.93 if inner else 1
                verts.append(point((w*math.cos(a)*r,y,-.021+d*math.sin(a)*r)))
    for j in range(R-1):
        for k in range(C-1):
            a=j*C+k;faces.extend([(a,a+1,a+C+1,a+C),(N+a+1,N+a,N+a+C,N+a+C+1)])
    for j in (0,R-1):
        for k in range(C-1):
            a=j*C+k;faces.append((a,N+a,N+a+1,a+1))
    for k in (0,C-1):
        for j in range(R-1):
            a=j*C+k;faces.append((a,a+C,N+a+C,N+a))
    collar=build('jacket-collar',verts,faces,JACKET_SHELL,'matte')
    def color(p,n):
        outer=n.x*p.x+n.z*(p.z+.021)>=0
        if p.y>.5445:return HEM_ORANGE,'satin'
        return (JACKET_SHELL if outer else JACKET_LINING),'matte'
    paint(collar,color,'matte',per_face=True)
    return tagged(collar,'chest')


def preview_material(scene):
    mat=bpy.data.materials['Surface'];mat.use_nodes=True
    nodes=mat.node_tree.nodes;bsdf=next(n for n in nodes if n.type=='BSDF_PRINCIPLED')
    color=next((n for n in nodes if n.type=='VERTEX_COLOR'),None) or nodes.new('ShaderNodeVertexColor')
    color.layer_name='Color';mat.node_tree.links.new(color.outputs['Color'],bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value=.66;bsdf.inputs['Specular IOR Level'].default_value=.22
    # Runtime lighting stays in Defold. This provides a usable authoring preview.
    scene['material_note']='Vertex-colored stylized Surface; matte textile, satin accent panels, warm skin, hair response .25'
