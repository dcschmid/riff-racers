"""Small model/factory and Lua-content exporter for separately configured race visuals."""
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]

def artifacts(root=ROOT):
    from generate import lua
    catalog=json.loads((root/'assets/presentation.json').read_text())
    result={}; components=[]
    for name,item in catalog.items():
        folder='game/content/'+item['category']; stem=folder+'/'+name
        material=item.get('material') or ('/game/render/sky.material' if item.get('sky') else '/game/render/lowpoly.material')
        result[stem+'.model']='mesh: '+json.dumps('/'+item['model'])+'\nmaterials { name: "Surface" material: '+json.dumps(material)+' }\n'
        if item.get('skeleton'):
            clips=item.get('clips',[])
            if not clips or item.get('default_animation') not in clips:
                raise ValueError('Animated presentation requires clips and a valid default: '+name)
            result[stem+'.model']+='skeleton: '+json.dumps('/'+item['skeleton'].lstrip('/'))+'\n'
            result[stem+'.model']+='animations: '+json.dumps('/'+stem+'.animationset')+'\n'
            result[stem+'.model']+='default_animation: '+json.dumps(item['default_animation'])+'\n'
            folder_path='/'+item['animation_dir'].strip('/')
            result[stem+'.animationset']=''.join('animations { animation: '+json.dumps(folder_path+'/'+clip+'.glb')+' }\n' for clip in clips)
        if item.get('sky'): result[stem+'.model']=result[stem+'.model'].replace(' }\n',' textures { sampler: "iron_night" texture: '+json.dumps(item.get('cubemap','/game/render/iron-night.cubemap'))+' } }\n')
        go='components { id: "model" component: '+json.dumps('/'+stem+'.model')
        if item['category']=='karts': go+=' position { x: 0 y: -0.28 z: 0 }'
        go+=' }\n'
        if item['category']=='karts':
            go+='components { id: "body" component: "/game/core/kart/body.script" }\ncomponents { id: "collision" component: "/game/core/kart/kart.collisionobject" position { x: 0 y: 0.6 z: 0 } }\n'
        result[stem+'.go']=go
        result[stem+'.factory']='prototype: '+json.dumps('/'+stem+'.go')+'\n'
        # Sky models belong to one track (default: the legacy circuit) so a race collection loads only its own cubemap.
        components.append((item.get('track') or (item.get('sky') and 'iron_chorus'),'components { id: '+json.dumps(item['factory'])+' component: '+json.dumps('/'+stem+'.factory')+' }\n'))
    import track_paths
    race_tracks=track_paths.tracks(root)
    for paths in race_tracks:
        path=root/paths.life_json
        if path.exists():
            entries=json.loads(path.read_text())
            for entry in entries:
                item=catalog[entry['asset']]; entry['factory']='#'+item['factory']
                if item.get('sky'): entry['sky']=True
            result[str(paths.life_lua)]='-- Generated from life.json.\nreturn '+lua(entries)+'\n'
    roster=root/'game/content/racers.json'
    if roster.exists(): result['game/content/racers.lua']='-- Generated from racers.json.\nreturn '+lua(json.loads(roster.read_text()))+'\n'
    base='components { id: "camera_factory" component: "/game/main/camera.factory" }\ncomponents { id: "animation_pivot_factory" component: "/game/core/environment/pivot.factory" }\ncomponents { id: "bootstrap" component: "/game/main/bootstrap.script" }\ncomponents { id: "kart_factory" component: "/game/main/kart.factory" }\ncomponents { id: "hud" component: "/game/ui/hud.gui" }\ncomponents { id: "music" component: "/game/main/music.sound" }\ncomponents { id: "spark_factory" component: "/game/core/feedback/spark.factory" }\n'
    # Rendering 2.0 particle effects (embers, smoke, sparks): hand-authored particlefx, spawned by game/core/environment/fx.lua.
    base+=''.join('components { id: "fx_'+name+'" component: "/game/content/fx/'+name+'.factory" }\n' for name in ('embers','smoke','sparks','rain','snow','dust'))
    # Weather volumes (rain, snow): static GPU meshes drawn by the render script's weather pass (game/render/weather_fx.lua).
    base+=''.join('components { id: "wx_'+name+'" component: "/game/content/fx/weather/wx_'+name+'.model" }\n' for name in ('rain','snow','spray','burst'))
    # Tyre marks: a mesh component whose vertex buffer the race script replaces at run time (game/render/weather_marks.lua).
    base+='components { id: "wx_marks" component: "/game/content/fx/weather/wx_marks.mesh" }\n'
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from audio_pipeline import content as audio_content
    result.update(audio_content.artifacts(root))
    for paths in race_tracks:
        # Each race collection carries the voices of its own ambience profile's bank (Iron Chorus: 'iron_chorus').
        profile=root/'game/content/audio/worlds'/(paths.id+'.json')
        bank=json.loads(profile.read_text()).get('bank','iron_chorus') if profile.is_file() else 'iron_chorus'
        banks=audio_content.components('race',root)+audio_content.components(bank,root)
        mine=''.join(line for owner,line in components if not owner or owner==paths.id)
        result[str(paths.race_collection)]='name: "main"\ninstances { id: "post" prototype: "/game/render/post.go" }\ninstances { id: "lighting" prototype: "/game/render/iron-lights.go" rotation { x: -0.551430306 y: 0.259496614 z: 0 w: 0.792834235 } }\ninstances { id: "camera" prototype: "/game/main/camera.go" position { x: 0 y: 7 z: 80 } }\ncollection_instances { id: "circuit" collection: "'+paths.defold(paths.collection)+'" }\nembedded_instances { id: "main" data: '+json.dumps(base+banks+mine)+' }\n'
    return result

def build(root=ROOT):
    for relative,text in artifacts(root).items():
        path=root/relative; path.parent.mkdir(parents=True,exist_ok=True); path.write_text(text)

def validate_content(catalog,roster,life,chunk_count=0,model_limit=256):      # default = game.project [model] max_count (validate.py passes the real value)
    """Guard combinable roster definitions and bounded visual-only content."""
    import math,re
    errors=[]
    def need(ok,message):
        if not ok: errors.append(message)
    def vector(v): return isinstance(v,list) and len(v)==3 and all(isinstance(x,(float,int)) and math.isfinite(x) for x in v)
    factories=set()
    for name,item in catalog.items():
        need(bool(re.fullmatch(r'[a-z0-9-]+',name)),'invalid asset name')
        f=item.get('factory',''); need(bool(re.fullmatch(r'[a-z0-9_]+',f)) and f not in factories,'invalid/duplicate factory'); factories.add(f)
        need(item.get('category') in ('environment','drivers','karts','wheels'),'invalid presentation category')
    need(bool(roster.get('entries',[])),'roster requires race entries')
    refs={'#'+f for f in factories}
    # `drivers` are identities (checked in tools/validation/foundation.py); the figures they show are `driver_assets`.
    for group in ('driver_assets','karts'):
        items=roster.get(group,{})
        need(bool(items),'nonempty definitions required: '+group)
        for key,item in items.items():
            need(item.get('id')==key and (group=='driver_assets' or bool(item.get('display_name'))),'invalid racer identity')
            need(item.get('factory') in refs,'missing racer factory')
            need(any(c['model']==item.get('model') and '#'+c['factory']==item.get('factory') and c['category']==('drivers' if group=='driver_assets' else group) for c in catalog.values()),'racer model/factory mismatch')
            if group=='karts':
                h=item.get('handling',{})
                need(set(h)=={'speed','acceleration','grip','drift','steering','weight','boost_retention'} and all(isinstance(x,(float,int)) and math.isfinite(x) and .9<=x<=1.1 for x in h.values()),'kart profile outside starter bounds')
                need(vector(item.get('seat')),'invalid driver seat')
                need(len(item.get('wheels',[]))==4 and all(vector(v) for v in item['wheels']),'invalid wheel anchors')
                # Optional hero wheel: its own factory and tyre radius (visual spin rate); other karts share the roster wheel.
                need(item.get('wheel_factory',roster.get('wheel_factory')) in refs,'missing kart wheel factory')
                need('wheel_radius' not in item or (isinstance(item['wheel_radius'],(float,int)) and .2<=item['wheel_radius']<=.6),'invalid wheel radius')
    for e in roster.get('entries',[]):
        need(e.get('driver') in roster.get('drivers',{}) and e.get('kart') in roster.get('karts',{}),'unknown race combination')
    placeholders=roster.get('placeholders',{}).get('driver_assets',[])
    need(all(a in roster.get('driver_assets',{}) for a in placeholders) and all(d.get('driver_asset') in (None,*roster.get('driver_assets',{})) for d in roster.get('drivers',{}).values()),'driver references an unknown driver asset')
    need(roster.get('wheel_factory') in refs,'missing wheel factory')
    # Twelve complete assemblies (body+driver+4 wheels), 18 feedback shards,
    # eight reserved presentation models, plus this track's actual static chunks.
    need(len(life)+chunk_count+12*6+18+8<=model_limit,'configured model component capacity exceeded')
    ids=set()
    for entry in life:
        need(entry.get('id') and entry['id'] not in ids,'duplicate environment id'); ids.add(entry.get('id'))
        need(entry.get('asset') in catalog and vector(entry.get('position')),'invalid environment asset/position')
        c=entry.get('environment_animation')
        if c:
            need(c.get('type') in ('rotate','oscillate','pulse','blink','scroll','sweep','timed','flicker'),'unknown motion type')
            need(c.get('axis','y') in ('x','y','z'),'invalid animation axis')
            need(all(isinstance(v,(int,float)) and math.isfinite(v) for k,v in c.items() if k not in ('type','axis','bpm_sync','hazard','lane','lamp','fixed','swing','fall','shadow','grow')),'invalid motion numeric parameter')
    return errors
