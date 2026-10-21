"""Bounded validation of the editable foundation JSON and its cross references."""
import json,math,re
from pathlib import Path
RETALIATION_STYLES=('impulsive','technical','stubborn','momentum','strategic','passionate','reckless','tactical','balanced','analytical','persistent','composed')
def validate(root):
    directory=root/'game/content/foundation'
    data={p.stem:json.loads(p.read_text()) for p in directory.glob('*.json')}
    errors=[]
    def need(ok,message):
        if not ok:errors.append('foundation: '+message)
    def number(value,low=0,high=1e12):
        return type(value) in (int,float) and math.isfinite(value) and low<=value<=high
    def ids(rows,label):
        seen=set()
        for row in rows:
            id=row.get('id');need(isinstance(id,str) and bool(re.fullmatch('[a-z][a-z0-9_]*',id)) and id not in seen,'invalid/duplicate '+label+' ID')
            if isinstance(id,str):seen.add(id)
        return seen
    modes=data['difficulties'];mode_ids=ids(modes,'difficulty')
    need('headliner' in mode_ids,'missing default Headliner')
    for mode in modes:
        need(type(mode.get('racer_count')) is int and mode['racer_count']==12,'every difficulty requires 12 racers')
        need(type(mode.get('lap_count')) is int and 1<=mode['lap_count']<=12,'lap_count must be 1..12')
        if 'solo_ai_count' in mode:need(mode['solo_ai_count']==mode.get('racer_count',0)-1,'Solo AI count must preserve the grid')
        if 'coop_ai_count' in mode:need(type(mode['coop_ai_count']) is int and mode['coop_ai_count']==mode.get('racer_count',0)-2,'invalid co-op AI count')
        need(mode.get('character') in ('FORGIVING','CASUAL','RECOMMENDED','SHARP','RELENTLESS'),'difficulty needs character')
        capabilities=mode.get('ai',{})
        normalized=('corner_execution','braking_execution','throttle_execution','overtaking','defending','shortcut_competence','jump_competence','line_accuracy','risk_tolerance','recovery_skill','boost_timing','mistake_severity','drift_execution')
        for key in normalized:need(number(capabilities.get(key),0,1),'invalid difficulty AI capability '+key)
        for key,bounds in {'following_distance':(1.7,12),'decision_hz':(4,15),'mistakes_per_minute':(.01,5),'reaction_delay':(.05,1)}.items():need(number(capabilities.get(key),*bounds),'invalid difficulty AI parameter '+key)
        need(bool(mode.get('name')) and bool(mode.get('description')),'difficulty needs display text')
        for key in ('ai_skill','ai_consistency'):need(number(mode.get(key),0,1),'invalid '+key)
        for key in ('ai_aggression_modifier','mistake_modifier','reward_multiplier'):need(number(mode.get(key),0,3),'invalid '+key)
        need(number(mode.get('rubber_band'),0,1),'invalid rubber_band (pack pace strength, ai/pace.lua)')
        need(number(mode.get('pace_lift'),0,1),'invalid pace_lift (share of the pack-pace lift, ai/pace.lua)')
    for key,value in data['ai'].items():need(number(value,0,120),'invalid AI parameter '+key)
    scoring=data['scoring'];style=scoring['style']
    need(len(style['levels'])==len(style['actions']) and style['levels'][0]==1 and style['levels'][-1]<=3,'invalid style tiers')
    need(style['actions']==sorted(set(style['actions'])),'style action thresholds must increase')
    for key,event in scoring['events'].items():
        need(event['id']==key and number(event.get('base_points')) and number(event.get('cooldown')) and number(event.get('min_speed')),'invalid score event '+key)
    for route,event in scoring['route_events'].items():need(event in scoring['events'],'unknown route score event')
    result=data['results'];ids(result['bonuses'],'bonus');ids(result['ratings'],'rating')
    need([r['threshold'] for r in result['ratings']]==sorted(set(r['threshold'] for r in result['ratings'])),'rating thresholds must increase')
    for key in ('position_rewards','championship_points'):need(bool(result[key]) and all(number(n) for n in result[key]),'invalid '+key)
    for b in result['bonuses']:need(b['condition'] in ('fastest_lap','personal_best','clean_race','no_respawn','route','discovery','challenge') and number(b['points']),'invalid bonus')
    tracks=json.loads((root/'game/content/tracks.json').read_text());track_ids={t['id'] for t in tracks}
    for id,track in data['tracks'].items():
        need(id in track_ids,'unknown challenge track '+id);ids(track['challenges'],'challenge')
        need('record_layout' not in track or (type(track['record_layout']) is int and 0<track['record_layout']<1000000),'record_layout must be a positive integer layout revision')
        for c in track['challenges']:
            need(c['condition'] in ('position','route','riff_score','respawns','best_lap'),'unknown challenge condition')
            need(bool(c.get('display_name')) and bool(c.get('description')),'missing challenge text')
            need(type(c['repeatable']) is bool and type(c['completed']) is bool,'challenge flags must be boolean')
            need(c.get('min_difficulty', 'headliner') in mode_ids,'unknown challenge difficulty')
            need(number(c['reward'].get('fans',0)),'invalid challenge Fans')
    reward_ids=ids(data['rewards'],'reward');seen=set()
    types={'driver','kart','kart_color','wheel_style','driver_outfit','boost_effect','cosmetic_trail','title','badge','track','world','special_effect'}
    for r in data['rewards']:
        need(r['type'] in types and bool(r.get('unlock_id')) and bool(r.get('name')),'invalid reward')
        key=(r['type'],r['unlock_id']);need(key not in seen,'duplicate reward unlock');seen.add(key)
        c=r['condition'];need(set(c)<= {'fans','track','position','min_difficulty','challenge','all_challenges','world','world_complete','world_perfect'},'unknown reward condition')
        need(c.get('min_difficulty','headliner') in mode_ids,'unknown reward difficulty')
        if c.get('track'):need(c['track'] in track_ids,'unknown reward track')
        if c.get('challenge'):need(c['challenge'] in {ch['id'] for ch in data['tracks'].get(c.get('track'),{}).get('challenges',[])},'unknown reward challenge')
        if 'color' in r:need(len(r['color'])==3 and all(number(v,0,1) for v in r['color']),'invalid cosmetic color')
        if c.get('fans') is not None:need(number(c['fans'],1),'invalid reward Fans')
        if c.get('world'):need(c['world'] in {w['id'] for w in json.loads((root/'game/content/worlds.json').read_text())} and (c.get('world_complete') or c.get('world_perfect')),'invalid world reward')
        need(r.get('rarity') in ('STANDARD','SPECIAL','RARE','LEGENDARY'),'invalid Garage style tier')
        need(r.get('compatible_with')=='all' or (isinstance(r.get('compatible_with'),list) and set(r['compatible_with'])<=set(json.loads((root/'game/content/racers.json').read_text())['karts'])),'invalid Garage compatibility')
        slot=next((s for s in data['garage']['slots'] if s['id']==r['type']),None)
        need(slot and slot['category']==r.get('category') and r.get('subcategory')==r['type'],'invalid Garage category')
        # The Garage answers WHAT IS IT for every reward it can show; the requirement text is generated from the condition.
        if r['type'] in ('kart_color','wheel_style','boost_effect','cosmetic_trail','title','badge'):need(isinstance(r.get('blurb'),str) and 0<len(r['blurb'])<=80,'reward '+r['id']+' needs a blurb of at most 80 characters')
        if r['type'] in ('kart_color','wheel_style','boost_effect','cosmetic_trail'):need('color' in r,'reward '+r['id']+' needs a color')
    garage=data.get('garage',{});categories=garage.get('categories',[]);slots=garage.get('slots',[])
    category_ids=ids(categories,'Garage category');slot_ids=ids(slots,'Garage slot')
    need(bool(categories) and bool(slots),'Garage needs categories and slots')
    for category in categories:
        need(bool(category.get('label')) and any(s.get('category')==category['id'] for s in slots),'Garage category needs a label and content')
    for slot in slots:
        need(slot.get('category') in category_ids,'Garage slot references unknown category')
        need(all(bool(slot.get(k)) for k in ('label','kind_label','effect','icon','result_label')),'Garage slot needs presentation copy')
        need(bool(slot.get('roster')) != bool(slot.get('default')),'Garage slot needs either roster or default')
        if slot.get('roster'):need(slot['roster'] in ('driver','kart'),'unknown Garage roster')
        if slot.get('default'):need(all(bool(slot['default'].get(k)) for k in ('name','blurb','effect')),'Garage default needs presentation copy')
    need(all(r['type'] in slot_ids for r in data['rewards']),'reward without Garage slot')
    roster=json.loads((root/'game/content/racers.json').read_text())
    traits=('aggression','shortcut_usage','drift_skill','consistency','mistake_rate','raw_skill','defensive_skill','overtaking_skill','braking_skill','cornering_skill','risk_tolerance','jump_confidence','mistake_resistance','recovery_skill','reaction_time','composure','patience','grit','closer','stubborn','boost_sense','grudge','revenge','forgive','rain_skill','snow_skill')
    drivers=roster['drivers'];field=max(m['racer_count'] for m in modes)
    # Official roster (docs/roster.md): permanent ids, stable slots 1..N, one driver per grid slot; assets are optional references.
    need(len(drivers)==field,'the roster needs exactly one driver per grid slot')
    need(sorted(d.get('roster_index') if type(d.get('roster_index')) is int else 0 for d in drivers.values())==list(range(1,len(drivers)+1)),'roster slots must be 1..N without gaps or repeats')
    names=[d.get('display_name') for d in drivers.values()]
    need(len(set(names))==len(names) and all(isinstance(n,str) and n and n==n.strip() for n in names),'driver display names must be unique and clean')
    for id,d in drivers.items():
        need(bool(re.fullmatch('[a-z][a-z0-9_]*',id)) and d.get('id')==id,'invalid driver id '+id)
        need(isinstance(d.get('available'),bool),'driver '+id+' needs available true/false')
        need(set(d)<={'id','roster_index','display_name','available','driver_asset','kart_asset','portrait_asset'},'unknown field on driver '+id+' (add it to this list and docs/roster.md first)')
        need(d.get('driver_asset') is None or d['driver_asset'] in roster['driver_assets'],'driver '+id+' references an unknown driver asset')
        need(d.get('kart_asset') is None or d['kart_asset'] in roster['karts'],'driver '+id+' references an unknown kart asset')
        need(d.get('portrait_asset') is None or isinstance(d['portrait_asset'],str),'driver '+id+' has an invalid portrait asset')
    pool=roster.get('placeholders',{}).get('driver_assets',[])
    need(bool(pool) and all(a in roster['driver_assets'] for a in pool),'invalid placeholder driver pool')
    for id,p in data['personalities'].items():
        need(id in drivers,'unknown AI personality driver')
        for key in traits:need(number(p.get(key),-1 if key=='closer' else 0,1),'invalid personality '+key)        # closer: -1 opener .. 0 .. 1 closer
        need(bool(p.get('archetype')),'personality needs an archetype')
        need(p.get('style') in RETALIATION_STYLES,'personality needs a known retaliation style')
    need(set(drivers)==set(data['personalities']),'every driver needs exactly one AI personality')
    # Dynamic rivalry (docs/rivalry.md): a bounded, directed, per-race memory. Every number is a decision parameter, never a physical one.
    rv=data.get('rivalry',{})
    need(rv.get('enabled') in (0,1),'rivalry.enabled must be 0 or 1')
    for key in ('sample_dt','window','episode_gap','aftermath','brush_speed','ordinary_speed','severe_speed','wall_impact','side_forward','overlap_forward','inline_lateral','cut_in','cut_in_clear','min_move','min_rate','pass_closing','lost_gain','swap_gain','slow_gain','slow_cap','off_gain','hazard_gain','pass_gain','cooldown','escalation_window','incident_cap','step_dt','decay','near_gap','far_gap','settle','resolve_lead','resolve_cooldown','min_clearance','defend_curve','momentum_closing','analytic_closing','hazard_min_time','hazard_range','hazard_hold','hazard_target_cooldown','hazard_protect','hazard_alongside','hazard_margin','hazard_rival_speed','leader_gap','cascade_window'):
        need(number(rv.get(key),0,1e4),'invalid rivalry parameter '+key)
    for key in ('cut_in_confidence','rear_confidence','quarter_confidence','min_confidence','ambiguous_scale','feud_scale','cooldown_share','escalation','near_scale','resolve_drop','decisive_quality','strategic_quality','wait_share','hazard_chance'):
        need(number(rv.get(key),0,1),'invalid rivalry fraction '+key)
    for key in ('far_scale','finish_scale'):need(number(rv.get(key),1,50),'invalid rivalry multiplier '+key)
    need(type(rv.get('history')) is int and rv['history']>=8 and type(rv.get('log_size')) is int and rv['log_size']>=8,'invalid rivalry history')
    need(type(rv.get('max_active')) is int and 1<=rv['max_active']<=6 and type(rv.get('escalation_cap')) is int and 1<=rv['escalation_cap']<=5,'invalid rivalry bounds')
    need(type(rv.get('hazard_per_race')) is int and 0<=rv['hazard_per_race']<=6,'invalid rivalry hazard budget')
    need(number(rv.get('brush_speed'),0,rv.get('ordinary_speed',0)) and rv.get('ordinary_speed',0)<rv.get('severe_speed',0),'rivalry contact classes must rise')
    need(rv.get('min_clearance',0)>=1.8,'a pass margin below a kart width plus a gap is not a valid gap')
    need(rv.get('window',0)>0 and rv.get('hazard_min_time',0)>=1.0,'a hazard-side rival must keep at least a second to react')
    levels=rv.get('levels',[])
    need(len(levels)==4 and levels==sorted(levels) and levels[0]>0 and levels[-1]<100,'rivalry levels must rise inside 0..100')
    gains=rv.get('gain',{})
    need(set(gains)=={'brush','ordinary','meaningful','severe'} and gains.get('brush')==0 and all(number(v,0,100) for v in gains.values()) and gains.get('ordinary',0)<=gains.get('meaningful',0)<=gains.get('severe',0),'invalid rivalry incident gains (harmless brushing must be worth nothing)')
    rows=rv.get('difficulty',{})
    need(set(rows)==mode_ids,'rivalry needs one intensity row per difficulty')
    last=None
    for mode in modes:
        row=rows.get(mode['id'],{})
        need(number(row.get('gain'),.1,2) and number(row.get('effect'),0,1) and number(row.get('hazard'),0,1) and number(row.get('cap'),10,100),'invalid rivalry difficulty row '+mode['id'])
        need(last is None or row.get('effect',0)>=last,'rivalry intensity must not fall with the difficulty');last=row.get('effect',0)
    need(rows.get('warm_up',{}).get('hazard')==0 and rows.get('opening_act',{}).get('hazard')==0,'no hazard-side pressure on the forgiving difficulties')
    race_entries=roster.get('race_entries',[])
    need(len(race_entries)==field,'competitive roster must fill the field')
    seen=set()
    for entry in race_entries:
        driver=entry.get('driver')
        need(driver in drivers and entry.get('kart') in roster['karts'],'invalid competitive entry')
        need(driver not in seen,'a driver appears twice in the competitive field');seen.add(driver)
    starters=roster.get('entries',[])
    need(len({e.get('driver') for e in starters})==len(starters) and all(e.get('driver') in drivers for e in starters),'starter entries need distinct roster drivers')
    need(set(data['progression']['initial_unlocks']['driver'])==set(drivers),'every roster driver must be unlocked from the start')
    worlds={w['id'] for w in json.loads((root/'game/content/worlds.json').read_text())}
    by_id={t['id']:t for t in tracks}
    for id,cup in data.get('championships',{}).items():
        need(bool(re.fullmatch('[a-z][a-z0-9_]*',id)) and bool(cup.get('name')),'invalid championship '+id)
        need(cup.get('world_id') in worlds,'championship '+id+' references an unknown world')
        races=cup.get('races',[])
        need(len(races)>=1 and len(set(races))==len(races),'championship '+id+' needs unique races')
        for race in races:
            need(race in by_id and by_id[race]['world_id']==cup.get('world_id'),'championship '+id+' references an unknown track '+str(race))
        need(cup.get('points') in data['results'],'championship '+id+' references unknown points table')
    coop=data.get('coop',{});ids(coop.get('bonuses',[]),'co-op bonus')
    for bonus in coop.get('bonuses',[]):
        need(bonus.get('condition') in ('finished','top','perfect') and number(bonus.get('points')),'invalid co-op bonus')
        if bonus.get('condition')=='top':need(type(bonus.get('threshold')) is int and bonus['threshold']>=2,'invalid team placement threshold')
    need(number(coop.get('vehicle_mix_gain'),0,1),'invalid co-op vehicle mix')
    for id,tour in coop.get('tours',{}).items():
        need(tour.get('championship') in data['championships'],'unknown co-op championship')
        thresholds=tour.get('thresholds',[])
        need(bool(thresholds) and all(number(t.get('points')) and bool(t.get('name')) for t in thresholds),'invalid tour thresholds')
        values=[t.get('points',0) for t in thresholds]
        need(values==sorted(set(values)),'tour thresholds must increase')
    for track in tracks:
        path=root/(track['runtime_module'].replace('.','/')+'.json')
        if path.exists():
            geometry=json.loads(path.read_text());capacity=geometry.get('max_grid_size',len(geometry['spawns']))
            need(type(capacity) is int and max(m['racer_count'] for m in modes)<=capacity<=len(geometry['spawns']),'track must support the complete race field')
    campaign=data['progression'].get('campaign',{});trophies=campaign.get('trophies',[]);ids(trophies,'trophy')
    positions=[t.get('position') for t in trophies]
    need(bool(trophies) and all(type(n) is int and n>=1 for n in positions) and positions==sorted(set(positions)),'trophy positions must be unique ascending integers')
    need(all(bool(t.get('name')) for t in trophies),'trophy needs a name')
    need(type(campaign.get('unlock_position')) is int and campaign['unlock_position']>=1,'invalid campaign unlock position')
    from weather_content import validate as validate_weather
    errors.extend(validate_weather(root,track_ids))
    return errors
