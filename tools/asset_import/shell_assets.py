"""Ordered menu registries -> Lua imports, scene proxies, preview atlas and credits."""
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]

def artifacts(root=ROOT):
    from generate import lua
    worlds=json.loads((root/'game/content/worlds.json').read_text())
    tracks=json.loads((root/'game/content/tracks.json').read_text())
    errors=validate(worlds,tracks,root)
    if errors: raise ValueError('; '.join(errors))
    out={}; imports=[]; proxies=[]
    for world in worlds:
        data={**world,'proxy':'#showcase_'+world['id'],'texture':Path(world['preview']).stem}
        imports.append('do local w='+lua(data)+'; w.config=require '+json.dumps(world['module'])+'; worlds[#worlds+1]=w end')
        rel='game/app/showcase_'+world['id']+'.collectionproxy'
        out[rel]='collection: '+json.dumps(world['showcase'])+'\nexclude: false\n'
        proxies.append('components { id: "showcase_'+world['id']+'" component: "/'+rel+'" }\n')
    for track in tracks:
        data={**track,'proxy':'#race_'+track['id'],'texture':Path(track['preview']).stem}
        overlay='t.overlay=require '+json.dumps(track['overlay'])+'; ' if track.get('overlay') else ''
        imports.append('do local t='+lua(data)+'; t.runtime=require '+json.dumps(track['runtime_module'])+'; '+overlay+'t.laps=t.runtime.laps; tracks[#tracks+1]=t end')
        rel='game/app/race_'+track['id']+'.collectionproxy'
        out[rel]='collection: '+json.dumps(track['scene'])+'\nexclude: false\n'
        proxies.append('components { id: "race_'+track['id']+'" component: "/'+rel+'" }\n')
    out['game/content/registry.lua']='-- Generated from worlds.json / tracks.json.\nlocal worlds,tracks={},{}\n'+'\n'.join(imports)+'\nreturn {worlds=worlds,tracks=tracks}\n'
    base='components { id: "controller" component: "/game/app/controller.script" }\ncomponents { id: "shell" component: "/game/ui/shell.gui" }\ncomponents { id: "pulse" component: "/game/ui/common/pulse.sound" }\ncomponents { id: "cue" component: "/game/ui/common/cue.sound" }\n'
    import sys
    sys.path.insert(0,str(ROOT/'tools'))
    from audio_pipeline import content as audio_content
    base+=audio_content.components('ui',root)
    base+=audio_content.music.components(root)
    out['game/app/app.collection']='name: "app"\nembedded_instances { id: "app" data: '+json.dumps(base+''.join(proxies))+' }\n'
    previews=sorted({w['preview'] for w in worlds}|{t['preview'] for t in tracks})
    out['game/ui/previews.atlas']=''.join('images { image: '+json.dumps(p)+' }\n' for p in previews)+'margin: 2\nextrude_borders: 2\n'
    # Player credits reference the verified registry and exact license resources.
    import credits_parse
    out['game/content/credits.lua']=credits_parse.build(root)
    out['THIRD_PARTY_NOTICES.txt']=credits_parse.notices(root)
    foundation=root/'game/content/foundation'
    if foundation.is_dir():
        for path in sorted(foundation.glob('*.json')):
            out['game/content/foundation/'+path.stem+'.lua']='-- Generated from '+path.name+'.\nreturn '+lua(json.loads(path.read_text()))+'\n'
    # Model-only Garage roster: generated from the same IDs and model paths as the race roster.
    roster=json.loads((root/'game/content/racers.json').read_text())
    garage='components { id: "stage" component: "/game/ui/showcase/stage.script" }\ncomponents { id: "spark_factory" component: "/game/core/feedback/spark.factory" }\n'
    variants=[]
    # Drivers are previewed by their model asset (`driver_assets`), not by roster identity: several drivers may share a placeholder figure.
    for kind,table in (('kart','karts'),('driver','driver_assets')):
        for id,d in roster[table].items():variants.append((kind+'_'+id,'/game/content/'+kind+'s/'+Path(d['model']).stem+'.model'))
    variants.append(('wheel_factory','/game/content/wheels/kart-wheel.model'))
    for id,k in roster['karts'].items():
        if k.get('wheel_factory'):
            factory_id=k['wheel_factory'].split('#')[-1].removeprefix('wheels_')
            variants.append(('wheel_'+id,'/game/content/wheels/'+factory_id.replace('_','-')+'.model'))
    for id,model in variants:
        base='game/ui/showcase/roster/'+id
        out[base+'.go']='components { id: "model" component: '+json.dumps(model)+' }\n'
        out[base+'.factory']='prototype: "/'+base+'.go"\n'
        garage+='components { id: "garage_'+id+'" component: "/'+base+'.factory" }\n'
    out['game/ui/showcase/roster/garage_factories.go']=garage
    return out

MUREKA_HOOKS=('menu','preview','race','final_lap','results','victory','amplify')

def validate_mureka(m,tid):
    """Prepared (not yet playing) Mureka soundtrack hooks: a stable music id plus per-hook cue ids."""
    import math
    errors=[]
    def need(ok,message):
        if not ok: errors.append(message+': '+tid)
    need(isinstance(m,dict),'mureka must be an object')
    if not isinstance(m,dict): return errors
    need(isinstance(m.get('music_id'),str) and bool(m.get('music_id')),'mureka needs a music_id')
    need(m.get('status') in ('pending','assigned'),'mureka status must be pending or assigned')
    need(isinstance(m.get('genre'),str) and bool(m.get('genre')),'mureka needs a genre')
    need(type(m.get('bpm')) in (int,float) and math.isfinite(m['bpm']) and 40<=m['bpm']<=240,'mureka bpm must be 40..240')
    hooks=m.get('hooks')
    need(isinstance(hooks,dict) and set(hooks)<=set(MUREKA_HOOKS) and all(isinstance(v,str) and v for v in hooks.values()),'mureka hooks invalid')
    need(isinstance(hooks,dict) and {'race','results'}<=set(hooks),'mureka needs race and results hooks')
    return errors

def validate(worlds,tracks,root=ROOT):
    import math,re
    errors=[]
    def need(ok,message):
        if not ok: errors.append(message)
    ids=set(); previews={}
    for w in worlds:
        wid=w.get('id')
        need(isinstance(wid,str) and bool(re.fullmatch(r'[a-z][a-z0-9_]*',wid)) and wid not in ids,'invalid/duplicate world id')
        if isinstance(wid,str):ids.add(wid)
        need((root/(w.get('module','').replace('.','/')+'.lua')).is_file(),'missing world module')
        need((root/w.get('showcase','').lstrip('/')).is_file(),'missing showcase collection')
        need(bool(w.get('showcase_camera')),'missing showcase camera')
        # Optional select-screen copy: the world card wraps the description at about three lines.
        for key,limit in (('tagline',40),('description',110)):
            if key in w: need(isinstance(w[key],str) and 0<len(w[key])<=limit,f'world {key} must be 1..{limit} characters')
    tids=set()
    for t in tracks:
        tid=t.get('id')
        need(isinstance(tid,str) and bool(re.fullmatch(r'[a-z][a-z0-9_]*',tid)) and tid not in tids,'invalid/duplicate track id')
        if isinstance(tid,str):tids.add(tid)
        need(t.get('world_id') in ids,'unknown track world')
        need(bool(t.get('name')) and bool(t.get('description')),'missing track text')
        need(type(t.get('difficulty')) is int and 1<=t['difficulty']<=5,'difficulty must be 1..5')
        need((root/(t.get('runtime_module','').replace('.','/')+'.lua')).is_file(),'missing track runtime')
        need((root/t.get('scene','').lstrip('/')).is_file(),'missing race collection')
        need(bool(t.get('camera')),'missing race camera')
        if t.get('overlay') is not None:
            need(isinstance(t['overlay'],str) and (root/(t['overlay'].replace('.','/')+'.lua')).is_file(),'missing track overlay module')
        if t.get('mureka') is not None: errors.extend(validate_mureka(t['mureka'],str(tid)))
        intro=t.get('intro')
        if intro is not None:
            need(isinstance(intro,dict),'invalid intro camera')
            if isinstance(intro,dict):
                for field in ('position','target'):
                    v=intro.get(field)
                    need(isinstance(v,list) and len(v)==3 and all(type(n) in (int,float) and math.isfinite(n) for n in v),'invalid intro '+field)
                need(intro.get('position')!=intro.get('target'),'intro camera cannot look at itself')
    for w in worlds: need(any(t.get('world_id')==w.get('id') for t in tracks),'world has no tracks')
    for item in worlds+tracks:
        path=item.get('preview',''); need((root/path.lstrip('/')).is_file(),'missing preview')
        stem=Path(path).stem
        need(stem not in previews or previews[stem]==path,'preview filenames must be unique')
        previews[stem]=path
    need(bool(worlds) and bool(tracks),'registry is empty')
    return errors

def build(root=ROOT):
    import credits_parse
    errors=credits_parse.audit(root)
    if errors: raise ValueError('credits fidelity: '+'; '.join(errors))
    for relative,content in artifacts(root).items():
        path=root/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
if __name__=='__main__': build()
