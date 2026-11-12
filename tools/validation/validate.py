#!/usr/bin/env python3
import hashlib, json, math, re, sys, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/asset_import'))
sys.path.insert(0,str(ROOT/'tools'))
from generate import lua, artifacts, signature, landmark_source_hashes
from lua import run
import expanded
# Avoid module name collision with generate.lua function; explicit imported aliases above are local.

def validate(track, registry, root=ROOT, collider_count=None):
    errors=[]
    def need(value,message):
        if not value: errors.append(message)
    points=track.get('points',[]); gates=track.get('checkpoints',[])
    need(bool(track.get('id')),'missing track id')
    need(bool(track.get('world_id')) and (root/'game/worlds'/track.get('world_id','')/'world.lua').is_file(),'world registration missing')
    need(track.get('laps',0)>0,'invalid laps')
    need(track.get('width',0)>0 and track.get('shoulder',-1)>=0,'invalid track width/shoulder')
    need(len(points)>=3,'missing AI racing line')
    for i,p in enumerate(points):
        need(all(isinstance(p.get(k),(int,float)) and math.isfinite(p[k]) for k in ('x','z','speed')),f'invalid racing node {i+1}')
        need(p.get('speed',0)>0,f'invalid speed at {i+1}')
        need(isinstance(p.get('width',track.get('width')),(int,float)) and p.get('width',track.get('width',0))>0,f'invalid road width at {i+1}')
        if points and i+1<len(points): need((p.get('x'),p.get('z'))!=(points[i+1].get('x'),points[i+1].get('z')),'duplicate consecutive racing node')
    need(len(gates)>=3,'missing checkpoints')
    need([g.get('order') for g in gates]==list(range(1,len(gates)+1)),'invalid checkpoint order')
    need(bool(track.get('finish')) and bool(gates) and gates[0].get('id')==track.get('finish'),'track has no valid finish line')
    need(len(track.get('spawns',[]))>=5,'missing player/AI kart spawns')
    ids=set()
    for group in ('checkpoints','spawns','boost_pads','ramps','music_triggers','remix_triggers','shortcuts','landmarks'):
        for item in track.get(group,[]):
            id=item.get('id'); need(bool(id) and id not in ids,f'missing/duplicate ID: {id}'); ids.add(id)
            if 'node' in item: need(isinstance(item['node'],int) and 1<=item['node']<=len(points),f'invalid node for {id}')
    need(bool(track.get('assets')),'missing asset references')
    for route in track.get('shortcuts',[]):
        name=route.get('id','route'); route_points=route.get('points',[])
        need(len(route_points)>=3,f'{name}: missing route geometry')
        need(isinstance(route.get('width'),(int,float)) and route.get('width',0)>2,f'{name}: invalid route width')
        need(isinstance(route.get('timeout'),(int,float)) and route.get('timeout',0)>0,f'{name}: invalid route timeout')
        entry,exit=route.get('node',0),route.get('exit_node',0)
        need(isinstance(exit,int) and entry<exit<=len(points),f'{name}: invalid route exit')
        expected=next((i+1 for i,g in enumerate(gates) if g.get('node',0)>entry),None)
        need(route.get('entry_gate')==expected,f'{name}: invalid route gate interval')
        need(not any(entry<g.get('node',0)<exit for g in gates),f'{name}: route skips mandatory checkpoint')
        for p in route_points:
            need(all(isinstance(p.get(k),(int,float)) and math.isfinite(p[k]) for k in ('x','y','z')),f'{name}: invalid route point')
        if len(route_points)>=3 and all(all(isinstance(p.get(k),(int,float)) for k in ('x','y','z')) for p in route_points):
            for a,b in zip(route_points,route_points[1:]):
                length=math.hypot(b['x']-a['x'],b['z']-a['z'])
                need(length>0,f'{name}: duplicate route point')
                need(a.get('air') or abs(b['y']-a['y'])<=length*.3,f'{name}: route slope too steep')
            if 1<=entry<exit<=len(points):
                for end,index in [(route_points[0],entry),(route_points[-1],exit)]:
                    p=points[index-1]
                    # a route starts on the road's centre line, or in the lane it declares (`start_lane`, Frostfire Run: the lane on the outside of the bend it cuts off) and then the whole deck lies inside the road
                    lane=abs(route.get('start_lane',0))
                    inside=lane==0 or lane+route['width']/2<=(p.get('width') or track.get('width',0))/2
                    need(inside and abs(math.hypot(end['x']-p['x'],end['z']-p['z'])-lane)<(.1 if lane==0 else .3),f'{name}: disconnected route endpoint')
                    need(abs(end['y']-p.get('y',0))<.1,f'{name}: route endpoint height differs from the main road')
                main=sum(math.hypot(b['x']-a['x'],b['z']-a['z']) for a,b in zip(points[entry-1:exit],points[entry:exit]))
                alternate=sum(math.hypot(b['x']-a['x'],b['z']-a['z']) for a,b in zip(route_points,route_points[1:]))
                need(alternate<main*.95,f'{name}: route has no distance advantage')
    for asset in track.get('assets',[]): need((root/asset).is_file(),f'missing asset reference: {asset}')
    for name,asset in track.get('visual_kit',{}).items():
        need(asset in track.get('assets',[]) and asset.startswith('assets/processed/metal/') and
            '..' not in Path(asset).parts and asset.endswith('.glb'),f'{name}: invalid visual kit asset')
    zone_nodes=[]; zone_ids=set()
    for zone in track.get('art_zones',[]):
        name=zone.get('id'); nodes=zone.get('nodes')
        need(bool(name) and name not in zone_ids and bool(zone.get('idea')),'invalid art zone identity'); zone_ids.add(name)
        good=isinstance(nodes,list) and len(nodes)==2 and all(isinstance(n,int) for n in nodes) and 1<=nodes[0]<=nodes[1]<=len(points)
        need(good,f'{name}: invalid art zone range')
        if good: zone_nodes.extend(range(nodes[0],nodes[1]+1))
    if track.get('art_zones'): need(sorted(zone_nodes)==list(range(1,len(points)+1)),'art zones must cover the lap exactly once')
    for hall in track.get('skyline_compounds',[]):
        need(all(isinstance(hall.get(k),(int,float)) and math.isfinite(hall[k]) for k in ('x','z','width','height','depth'))
            and all(hall.get(k,0)>0 for k in ('width','height','depth')),'invalid skyline compound')
    for item in track.get('landmarks',[]):
        if not item.get('asset'): continue
        name=item['id']; asset=item['asset']; p=item.get('position')
        need(asset in track.get('assets',[]) and asset.startswith('assets/processed/') and
            '..' not in Path(asset).parts and asset.endswith('.glb'),f'{name}: invalid landmark asset')
        need(isinstance(p,dict) and all(isinstance(p.get(k),(int,float)) and math.isfinite(p[k])
            for k in ('x','y','z')),f'{name}: invalid landmark position')
        need(isinstance(item.get('yaw'),(int,float)) and math.isfinite(item['yaw']),f'{name}: invalid landmark yaw')
        box_ids=set()
        for box in item.get('collision_boxes',[]):
            id=box.get('id'); p=box.get('position'); size=box.get('size')
            need(bool(id) and id not in box_ids,f'{name}: duplicate/missing collision box ID'); box_ids.add(id)
            need(isinstance(p,dict) and all(isinstance(p.get(k),(int,float)) and math.isfinite(p[k])
                for k in ('x','y','z')),f'{name}: invalid collision box position')
            need(isinstance(size,list) and len(size)==3 and all(isinstance(v,(int,float)) and
                math.isfinite(v) and v>0 for v in size),f'{name}: invalid collision box size')
    errors.extend(expanded.check(track, collider_count))
    packs=registry.get('packs',[]); pack_ids=set()
    for pack in packs:
        id=pack.get('id'); need(bool(id) and id not in pack_ids,f'duplicate pack ID {id}'); pack_ids.add(id)
        for key in ('creator','url','license','license_file','source','sha256','modifications'):
            need(bool(pack.get(key)),f'{id}: missing license metadata {key}')
        from audio_pipeline.music import project_original, project_generated
        from title_assets import supplied_logo
        need(pack.get('license') in ('CC0-1.0','MIT','BSD-2-Clause','BSD-3-Clause','CC-BY-4.0','OFL-1.1') or project_original(pack) or project_generated(pack) or supplied_logo(pack),f'{id}: license requires review')
        for key in ('license_file','source'):
            # A project original (git-ignored music master) may be absent; if it is present its checksum is verified below.
            if pack.get(key) and not (key=='source' and (project_original(pack) or project_generated(pack))): need((root/pack[key]).is_file(),f'{id}: missing {key}')
        if pack.get('source') and (root/pack['source']).is_file():
            need(hashlib.sha256((root/pack['source']).read_bytes()).hexdigest()==pack.get('sha256'),f'{id}: SOURCE ASSET MODIFIED')
    archives=list((root/'assets/source').rglob('*.zip'))
    registered={p.get('source') for p in packs}
    for archive in archives: need(str(archive.relative_to(root)) in registered,f'unregistered source pack: {archive.name}')
    return errors

def check_track(paths,registry,errors):
    """Per-track content, generated-file freshness and Blender manifest checks."""
    tag='' if paths.legacy else paths.id+': '
    track=json.loads((ROOT/paths.track_json).read_text())
    config,scene=artifacts(track,paths)
    errors.extend(tag+e for e in validate(track,registry,collider_count=scene.count('embedded_instances')))
    errors.extend(tag+e for e in expanded.layout_sync(track,paths))
    from presentation_assets import validate_content
    catalog=json.loads((ROOT/'assets/presentation.json').read_text())
    errors.extend(tag+e for e in validate_content(catalog,json.loads((ROOT/'game/content/racers.json').read_text()),json.loads((ROOT/paths.life_json).read_text()),chunk_count=len(track.get('chunks',[])),model_limit=int(re.search(r'\[model\]\s*max_count\s*=\s*(\d+)',(ROOT/'game.project').read_text()).group(1))))
    expected='-- Generated by tools/asset_import/generate.py. Edit track.json.\nreturn '+lua(track)+'\n'
    if (ROOT/paths.track_lua).read_text()!=expected: errors.append(tag+'track.lua stale: run ./tools/assets data')
    if (ROOT/paths.collection).read_text()!=scene: errors.append(tag+'collision scene stale: run ./tools/assets data')
    manifest_path=ROOT/paths.manifest
    if not manifest_path.is_file(): errors.append(tag+'missing asset build manifest: run ./tools/assets build')
    else:
        manifest=json.loads(manifest_path.read_text())
        if manifest.get('track_geometry_sha256')!=signature(track): errors.append(tag+'GLB geometry stale: run ./tools/assets build')
        if manifest.get('builder_sha256')!=hashlib.sha256((ROOT/'tools/blender/build.py').read_bytes()).hexdigest(): errors.append(tag+'Blender builder changed: run ./tools/assets build')
        if manifest.get('props_sha256')!=hashlib.sha256((ROOT/'tools/blender/metal_props.py').read_bytes()).hexdigest(): errors.append(tag+'Concert props changed: run ./tools/assets build')
        if manifest.get('generator_sha256')!=hashlib.sha256((ROOT/'tools/asset_import/generate.py').read_bytes()).hexdigest(): errors.append(tag+'Geometry generator changed: run ./tools/assets build')
        if manifest.get('landmark_sources_sha256',{})!=landmark_source_hashes(track): errors.append(tag+'Landmark source changed: run ./tools/assets build')
        for name,relative in MODULES:
            if manifest.get('modules_sha256',{}).get(name)!=hashlib.sha256((ROOT/relative).read_bytes()).hexdigest(): errors.append(tag+name+' changed: run ./tools/assets build')
        for chunk in track.get('chunks',[]):
            if not (ROOT/paths.glb(chunk['id'])).is_file(): errors.append(tag+'missing circuit chunk GLB: '+chunk['id'])

MODULES=(('circuit_features','tools/blender/circuit_features.py'),('circuit_chunks','tools/blender/circuit_chunks.py'),('circuit_wear','tools/blender/circuit_wear.py'),('circuit_masonry','tools/blender/circuit_masonry.py'),('track_geometry','tools/asset_import/track_geometry.py'))

def main():
    import os
    os.chdir(ROOT)
    import track_paths
    registry=json.loads((ROOT/'assets/licenses/registry.json').read_text())
    errors=[]
    for paths in track_paths.tracks(ROOT): check_track(paths,registry,errors)
    sys.path.insert(0,str(ROOT/"tools"))
    from audio_pipeline.content import check as check_audio
    errors.extend(check_audio(ROOT))
    # Defold capacity gate (docs/DEFOLD_CAPACITY_MANAGEMENT.md): a proven overrun of a game.project limit is an error, 80 % and more is printed as a warning.
    from riff_capacity import gate as capacity_gate
    capacity_errors,capacity_warnings,_=capacity_gate.evaluate(ROOT)
    errors.extend(capacity_errors)
    for line in capacity_warnings: print('WARN: '+line)
    from presentation_assets import artifacts as presentation_artifacts
    for relative,text in presentation_artifacts().items():
        if not (ROOT/relative).is_file() or (ROOT/relative).read_text()!=text:
            errors.append('presentation resource stale: '+relative)
    from shell_assets import artifacts as shell_artifacts
    for relative,text in shell_artifacts().items():
        if not (ROOT/relative).is_file() or (ROOT/relative).read_text()!=text:
            errors.append('shell resource stale: '+relative)
    from credits_parse import audit as credits_audit
    errors.extend('credits fidelity: '+e for e in credits_audit(ROOT))
    catalog=json.loads((ROOT/'assets/presentation.json').read_text())
    factories=set()
    for name,item in catalog.items():
        if item['factory'] in factories: errors.append('duplicate presentation factory: '+name)
        factories.add(item['factory'])
        if not (ROOT/item['model']).is_file(): errors.append('missing presentation mesh: '+name)
    from art_quality import inspect, check_lods
    reports=[]
    by_model={item['model']:item for item in catalog.values()}
    for path in (ROOT/'assets/processed').rglob('*.glb'):
        if path.parent==ROOT/'assets/processed/weather':
            # GPU-driven weather meshes (tools/asset_import/weather_volumes.py): COLOR_0 / TEXCOORD_0 carry per-quad random numbers and indices for the
            # wx_* vertex programs, not the opaque Surface contract of visible art; tests/test_weather_assets.py pins their layout.
            continue
        try:
            category='wheels' if 'wheel' in path.stem else next((c for c in ('drivers','karts') if c in path.parts),'environment')
            item=by_model.get(str(path.relative_to(ROOT)),{})
            reports.append(inspect(path,category,require_rig=bool(item.get('skeleton'))))
            if item.get('skeleton'):
                from art_quality import check_driver_clips
                clips={n:ROOT/item['animation_dir']/(n+'.glb') for n in item['clips']}
                check_driver_clips(path,clips,item['clips'])
        except (ValueError,KeyError,IndexError,TypeError,struct.error,OSError) as exc:
            errors.append('invalid asset '+str(path.relative_to(ROOT))+': '+str(exc))
    for path in (ROOT/'assets/blender').rglob('*.lods.json'):
        try: check_lods(json.loads(path.read_text()))
        except (ValueError,KeyError,OSError) as exc: errors.append('invalid LOD manifest: '+str(exc))
    report_path=ROOT/'build/evidence/art-quality.json'
    report_path.parent.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(reports,indent=2)+'\n')
    from foundation import validate as validate_foundation
    errors.extend(validate_foundation(ROOT))
    if errors:
        print('\n'.join('FAIL: '+e for e in errors)); return 1
    sources=[p for p in (ROOT/'game').rglob('*') if p.suffix in ('.lua','.script','.gui_script','.render_script')]
    syntax='\n'.join('assert(loadfile('+json.dumps(str(p.relative_to(ROOT)))+'))' for p in sources)
    world_check='''local w=require 'game.worlds.metal.world'; assert(w.id and w.name and w.handling and w.music and w.environment and w.remix,'missing required world config'); assert(w.handling.speed_multiplier>0 and w.handling.grip_multiplier>0); assert(w.music.bpm>0 and #w.music.sections>0 and w.music.beats_per_section>0)'''
    if run(syntax+'\n'+world_check+'\n'+(ROOT/'tests/gameplay.lua').read_text()+"\nrequire 'tests.polish'\nrequire 'tests.world_life'\nrequire 'tests.racers'\nrequire 'tests.roster'\nrequire 'tests.track_features'\nrequire 'tests.lap_budget'\nrequire 'tests.foundation'\nrequire 'tests.championship'\nrequire 'tests.championship_commit'\nrequire 'tests.competitive_ai'\nrequire 'tests.final_polish'\nrequire 'tests.race_polish'\nrequire 'tests.race_intro'\nrequire 'tests.race_intro_shell'\nrequire 'tests.ai_random'\nrequire 'tests.ai_calibration'\nrequire 'tests.rivalry'\nrequire 'tests.pitstop'\nrequire 'tests.surface_lines'\nrequire 'tests.forecast'\nrequire 'tests.tyre_damage'\nrequire 'tests.tyre_choice'\nrequire 'tests.strategy'\nrequire 'tests.tactics_highlights'\nrequire 'tests.revenge'\nrequire 'tests.human_benchmark'\nrequire 'tests.automation_bridge'\nrequire 'tests.devtools'\nrequire 'tests.audio'\nrequire 'tests.elevation'\nrequire 'tests.hazards'\nrequire 'tests.zones'\nrequire 'tests.tracks'\nrequire 'tests.razorline_cut'\nrequire 'tests.razorline_circuit'\nrequire 'tests.razorline_pit'\nrequire 'tests.razorline_exploit'\nrequire 'tests.cathedral_circuit'\nrequire 'tests.cathedral_cuts'\nrequire 'tests.cathedral_pit'\nrequire 'tests.cathedral_exploit'\nrequire 'tests.thunderforge_circuit'\nrequire 'tests.thunderforge_cuts'\nrequire 'tests.thunderforge_pit'\nrequire 'tests.thunderforge_exploit'\nrequire 'tests.frostfire_circuit'\nrequire 'tests.frostfire_cuts'\nrequire 'tests.frostfire_pit'\nrequire 'tests.frostfire_exploit'\nrequire 'tests.frostfire_world'\nrequire 'tests.iron_chorus'\nrequire 'tests.iron_chorus_pit'\nrequire 'tests.iron_chorus_exploit'\nrequire 'tests.offtrack'\nrequire 'tests.coop'\nrequire 'tests.campaign'\nrequire 'tests.releases'\nrequire 'tests.driver_motion'\nrequire 'tests.reactions'\nrequire 'tests.reactions_isolation'\nrequire 'tests.racers_view'\nrequire 'tests.racers_tyres'\nrequire 'tests.audio_tyres'\nrequire 'tests.graphics_quality'\nrequire 'tests.display_mode'\nrequire 'tests.look'\nrequire 'tests.weather_model'\nrequire 'tests.weather_timeline'\nrequire 'tests.weather_gameplay'\nrequire 'tests.weather_isolation'\nrequire 'tests.weather_ai'\nrequire 'tests.weather_fx'\nrequire 'tests.weather_gpu'\nrequire 'tests.weather_audio'\nrequire 'tests.weather_dry_identity'\nrequire 'tests.weather_puddle_ai'\nrequire 'tests.weather_snow_kinds'\nrequire 'tests.weather_hydro'\nrequire 'tests.weather_look'\nrequire 'tests.weather_perf'\nrequire 'tests.weather_progression'\nrequire 'tests.weather_scenarios'\nrequire 'tests.weather_debug'\nrequire 'tests.weather_atmosphere'"): return 1
    if run((ROOT/"tests/shell.lua").read_text()+"\n"+(ROOT/"tests/input_devices.lua").read_text()+"\nrequire 'tests.championship_navigation'\nrequire 'tests.championship_setup'\nrequire 'tests.championship_hub'\nrequire 'tests.championship_finish'\nrequire 'tests.ui_motion'\nrequire 'tests.ui_accessibility'\nrequire 'tests.select_model'\nrequire 'tests.setup_model'\nrequire 'tests.results_model'\nrequire 'tests.hud_ui'\nrequire 'tests.hud_model'\nrequire 'tests.hud_map'\nrequire 'tests.hud_shapes'\nrequire 'tests.pause_model'\nrequire 'tests.settings_model'\nrequire 'tests.controls_model'\nrequire 'tests.credits_ui'\nrequire 'tests.lobby_model'\nrequire 'tests.lobby_router'"): return 1
    print(f'VALIDATION PASS: track, licenses, source hashes, {len(sources)} Lua files, world config and gameplay')
    return 0
if __name__=='__main__': sys.exit(main())
