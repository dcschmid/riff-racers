"""Explicit authoring pass; normal asset builds only export approved .blend sources.

blender-run.sh --background --factory-startup --python-exit-code 1 \
  --python tools/blender/refine_roster.py [-- drivers/kira-volt ...]
Run validate_anime_assets.py afterwards, then tools/assets build and engine review.
"""
import bpy, sys, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/blender'))
from racer_assets import DRIVERS,KARTS,driver,kart,wheel
from benchmark_kart import new_scene
from anime_forms import triangles
from anime_polish import export
from anime_style import VERSION
from roster_figures import worker,crowd
from metal_kit_circuit_b import crowd_silhouettes


def main(selected=None):
    assert bpy.app.background, 'Authoring recipes require isolated background Blender'
    selected=list(selected) if selected is not None else (sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    publish='--publish' in selected
    selected=[n for n in selected if n!='--publish']
    if not selected: raise ValueError('Supply explicit category/name assets; implicit roster regeneration is disabled')
    from asset_safety import output_path
    output_root=ROOT if publish else ROOT/'build/scratch/art-candidates'
    items=[('drivers',name,lambda i=i:driver(i)) for i,name in enumerate(DRIVERS)]
    items += [('karts',name,lambda i=i:kart(i)) for i,name in enumerate(KARTS)]
    items += [('karts','kart-wheel',wheel),('metal','ambient-worker',worker),
              ('metal','crowd-row-a',lambda:crowd(0)),('metal','crowd-row-b',lambda:crowd(1)),
              ('metal','crowd-silhouettes',crowd_silhouettes)]
    from pulsefire import build_pulsefire,build_pulsefire_wheel
    from mika_driver import build_driver
    items += [('karts','pulsefire-gt-1',build_pulsefire),('karts','pulsefire-wheel',build_pulsefire_wheel),
              ('drivers','mika-blaze',build_driver)]
    unknown=set(selected)-{c+'/'+n for c,n,_ in items}
    if unknown: raise ValueError('Unknown assets: '+str(sorted(unknown)))
    for category,name,builder in items:
        if selected and category+'/'+name not in selected: continue
        for obj in list(bpy.data.objects): bpy.data.objects.remove(obj,do_unlink=True)
        scene=new_scene(name,'pivot' if name=='kart-wheel' else 'ground')
        for other in list(bpy.data.scenes):
            if other!=scene: bpy.data.scenes.remove(other)
        builder(); bpy.context.view_layer.update()
        # Static crowd geometry helpers store RGB; honor their response metadata.
        for obj in scene.objects:
            if obj.type!='MESH': continue
            attr=obj.data.color_attributes.get('Color')
            code=obj.get('surface_response',1)
            if category=='metal' and name=='crowd-silhouettes':
                for value in attr.data: value.color[3]=code
            obj['anime_style']=VERSION
        scene['anime_style']=VERSION; scene['anime_geometry']=6
        scene['style']='Anime street roster v2; chase-camera silhouette priority'
        scene['provenance']='Original project geometry (tools/blender/refine_roster.py and modular builders); CC0-1.0'
        scene['collision']='Visual only; existing gameplay collision authoritative'
        scene['paint_contract']='Kart .75 primary paint; fixed trim and cockpit matte/metal'
        count=triangles(list(scene.objects))
        from validation.art_policy import guidance,STYLE
        scene['style']=STYLE+'; candidate requiring visual review'
        print('GEOMETRY_GUIDANCE',json.dumps(guidance('wheels' if 'wheel' in name else category,count)))
        if name=='mika-blaze':
            import mika_clips
            rig=next(o for o in scene.objects if o.type=='ARMATURE')
            mika_clips.author(rig);scene['clips']=json.dumps(mika_clips.CLIPS)
            scene['runtime_export']='skinned'
        out=output_path(output_root/f'assets/blender/{category}/{name}.blend',publish)
        out.parent.mkdir(parents=True,exist_ok=True)
        bpy.data.libraries.write(str(out),{scene},fake_user=True)
        export(scene,category,name,root=output_root)
        print('ROSTER_ASSET',json.dumps(dict(category=category,name=name,triangles=count,parts=len(scene.objects))))


if __name__=='__main__': main()
