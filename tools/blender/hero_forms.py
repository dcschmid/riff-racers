"""Opt-in curved construction for the Golden Sample; legacy builders are untouched."""
import bpy
from anime_forms import sweep, build
from metal_kit_geometry import point

HERO_TUBE_SIDES = 24
HERO_BEVEL_SEGMENTS = 5


def profile(keys, count):
    """C1 Hermite keyed curvature; retain station column and descending order."""
    reverse = keys[0][0] > keys[-1][0]
    rows = list(reversed(keys)) if reverse else list(keys)
    assert all(b[0] > a[0] for a, b in zip(rows, rows[1:]))
    tangents = []
    for i in range(len(rows)):
        a,b=rows[max(0,i-1)],rows[min(len(rows)-1,i+1)]
        tangents.append([(y-x)/(b[0]-a[0]) for x,y in zip(a[1:],b[1:])])
    result=[];j=0
    for i in range(count):
        t=rows[0][0]+(rows[-1][0]-rows[0][0])*i/(count-1)
        while j<len(rows)-2 and t>rows[j+1][0]:j+=1
        a,b=rows[j],rows[j+1];span=b[0]-a[0];u=(t-a[0])/span
        h0=2*u**3-3*u*u+1;h1=u**3-2*u*u+u;h2=-2*u**3+3*u*u;h3=u**3-u*u
        result.append([t]+[h0*x+h1*span*m+h2*y+h3*span*n
                           for x,y,m,n in zip(a[1:],b[1:],tangents[j],tangents[j+1])])
    return list(reversed(result)) if reverse else result


def profile_at(keys, ts):
    """Same C1 Hermite interpolation as profile(), sampled at explicit ascending stations.
    Lets a surface concentrate rows where detail is visible (a face) instead of spacing them evenly."""
    rows = list(keys)
    assert all(b[0] > a[0] for a, b in zip(rows, rows[1:]))
    tangents = []
    for i in range(len(rows)):
        a,b=rows[max(0,i-1)],rows[min(len(rows)-1,i+1)]
        tangents.append([(y-x)/(b[0]-a[0]) for x,y in zip(a[1:],b[1:])])
    result=[];j=0
    for t in ts:
        t=min(max(t,rows[0][0]),rows[-1][0])
        while j<len(rows)-2 and t>rows[j+1][0]:j+=1
        a,b=rows[j],rows[j+1];span=b[0]-a[0];u=(t-a[0])/span
        h0=2*u**3-3*u*u+1;h1=u**3-2*u*u+u;h2=-2*u**3+3*u*u;h3=u**3-u*u
        result.append([t]+[h0*x+h1*span*m+h2*y+h3*span*n
                           for x,y,m,n in zip(a[1:],b[1:],tangents[j],tangents[j+1])])
    return result


def curve(path,radii,count):
    rows=profile([(i,*p,r) for i,(p,r) in enumerate(zip(path,radii))],count)
    return [r[1:4] for r in rows],[max(.0003,r[4]) for r in rows]


def tube(name,path,radii,color,surface,steps=24,sides=HERO_TUBE_SIDES,**kw):
    p,r=curve(path,radii,steps)
    return sweep(name,p,r,color,surface,sides=sides,**kw)


def box(name,center,size,color,surface='matte',bevel=.008):
    x,y,z=center;w,h,d=(a/2 for a in size)
    verts=[point((x+a*w,y+b*h,z+c*d)) for a,b,c in
           [(-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1),(-1,1,-1),(1,1,-1),(1,1,1),(-1,1,1)]]
    obj=build(name,verts,[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],color,surface)
    mod=obj.modifiers.new('Hero edge radii','BEVEL');mod.width=min(bevel,min(size)*.3)
    mod.segments=HERO_BEVEL_SEGMENTS
    bpy.context.view_layer.objects.active=obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=obj.modifiers.new('Panel normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj
