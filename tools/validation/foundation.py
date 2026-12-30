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
    # Pitstop + tyre tuning (game/core/pit/*): the lane pace, the arcade rubber curve, the AI stint window.
    pit=data['pitstop']['pitstop']
    need(type(pit.get('enabled')) is bool,'pitstop.enabled must be boolean')
    need(pit.get('speed_cap_multiplier') is not None and number(pit['speed_cap_multiplier'],.5,1.5),'pitstop.speed_cap_multiplier must be .5..1.5')
    need(number(pit.get('service_time_min',-1),.5,20) and number(pit.get('service_time_max',-1),.5,30) and pit['service_time_min']<=pit['service_time_max'],'invalid pitstop service time window')
    need(number(pit.get('stop_radius',-1),1,10) and number(pit.get('queue_gap',-1),3,20) and number(pit.get('hold_time',-1),2,30),'invalid pitstop geometry/timeout')
    need(number(pit.get('stop_speed',-1),.1,3) and number(pit.get('halt_speed',-1),0,.5) and pit['halt_speed']<pit['stop_speed'],'pitstop.halt_speed must be below pitstop.stop_speed (the service starts after the halt)')
    need(number(pit.get('stop_heading_deg',-1),1,15) and number(pit.get('stop_across',-1),.05,1) and number(pit.get('stop_along',-1),.1,2),'invalid pitstop stop pose window (heading 1..15 deg, across .05..1 m, along .1..2 m)')
    need(number(pit.get('dock_floor',-1),.1,3) and number(pit.get('dock_gain',-1),.1,3) and number(pit.get('dock_look',-1),1,8) and number(pit.get('dock_hold',-1),0,2) and number(pit.get('halt_wait_max',-1),.2,5) and pit['dock_floor']<pit['stop_speed'],'invalid pitstop docking pace (dock_floor below stop_speed)')
    need(number(pit.get('approach_timeout',-1),5,60) and number(pit.get('approach_progress',-1),.2,5) and number(pit.get('approach_cap',-1),30,300) and pit['approach_cap']>=pit['approach_timeout'],'invalid pitstop approach limits (stall timeout 5..60 s, progress .2..5 m, cap 30..300 s and not below the stall timeout)')
    need(number(pit.get('merge_guard',-1),.5,6) and number(pit.get('merge_ahead',-1),0,3) and number(pit.get('merge_alongside',-1),0,20) and number(pit.get('merge_look',-1),0,400) and number(pit.get('merge_accel',-1),1,15) and number(pit.get('merge_line',-1),1,10) and number(pit.get('merge_zone',-1),5,80) and number(pit.get('merge_commit',-1),1,pit.get('merge_zone',30)) and number(pit.get('merge_hold_max',-1),0,30),'invalid pitstop merge numbers (guard .5..6 s, ahead 0..3 s, alongside 0..20 m, look 0..400 m, accel 1..15 m/s2, line 1..10 m, zone 5..80 m, commit 1 m up to the zone, hold 0..30 s)')
    need(type(pit.get('request_cancel')) is bool,'pitstop.request_cancel must be boolean')
    tyres=data['pitstop']['tyres']
    need(type(tyres.get('enabled')) is bool,'tyres.enabled must be boolean')
    need(number(tyres.get('base_wear',-1),0,.05),'tyres.base_wear must be 0..0.05 per second')
    need(number(tyres.get('speed_reference',-1),5,60),'tyres.speed_reference must be 5..60')
    for key in ('steer_load','drift_load','brake_load','wet_load','snow_load','wrong_compound_load'):
        need(number(tyres.get(key,-1),0,4),'tyres.'+key+' must be 0..4')
    loss=tyres.get('grip_loss',[])
    need(len(loss)==5 and all(number(v,0,.9) for v in loss) and loss==sorted(loss),'tyres.grip_loss must be five increasing losses')
    for compound in ('dry','wet','snow'):
        ideal=tyres.get('compounds',{}).get(compound,{})
        need(number(ideal.get('wet_ideal',-1),0,1) and number(ideal.get('snow_ideal',-1),0,1),'tyres.compounds.'+compound+' needs wet_ideal/snow_ideal 0..1')
    strategy=data['pitstop']['strategy']
    need(type(strategy.get('enabled')) is bool and type(strategy.get('ai_strategy_enabled')) is bool,'strategy flags must be boolean')
    need(number(strategy.get('pit_lane_time',-1),2,60),'strategy.pit_lane_time must be 2..60')
    need(number(strategy.get('late_stop_bias',-1),0,1) and number(strategy.get('window_variance',0),0,1),'strategy stint window must be 0..1')
    need(type(strategy.get('last_lap_lockout')) is int and 0<=strategy['last_lap_lockout']<=3,'strategy.last_lap_lockout must be 0..3')
    need(type(strategy.get('two_stop_laps')) is int and 6<=strategy['two_stop_laps']<=20,'strategy.two_stop_laps must be 6..20')

    # Tactical pit system (docs/pit-strategy.md): forecast, local surface, damage, AI tactics, assistant, highlights.
    ps=data['pitstop']
    need(set(ps['tyres'].get('labels',{}))=={'dry','wet','snow'} and all(isinstance(v,str) and v.isupper() and len(v)<=6 for v in ps['tyres']['labels'].values()),'tyres.labels needs SPEED/RAIN/FROST style names for dry/wet/snow')
    need(number(ps['tyres'].get('fit_slack',-1),0,.6) and number(ps['tyres'].get('fit_loss',-1),0,.5),'tyres.fit_slack 0..0.6 and fit_loss 0..0.5')
    need(number(ps['tyres'].get('pace_brake',0),0,1) and number(ps['tyres'].get('fresh_brake',0),0,.3),'tyres.pace_brake must be 0..1 (the share of the pace loss that lengthens the braking distance) and fresh_brake 0..0.3 (the extra braking force of a new set)')
    need(number(ps['tyres'].get('pace_speed',-1),0,1) and number(ps['tyres'].get('pace_traction',-1),0,1) and number(ps['tyres'].get('pace_loss_cap',-1),.05,.6),'tyres.pace_speed/pace_traction must be 0..1 and pace_loss_cap 0.05..0.6 (a driver who never stops stays finishable)')
    fc=ps.get('forecast',{})
    need(all(number(fc.get(k,-1),0,1) for k in ('error_base','error_lead','skill_relief','human_skill','chance_cap','confident_error','stint_share')) and type(fc.get('samples')) is int and 2<=fc['samples']<=12,'invalid forecast block')
    sf=ps.get('surface',{})
    need(number(sf.get('section_length',-1),10,200) and number(sf.get('step',-1),.05,2) and number(sf.get('band',-1),.05,.6),'invalid surface geometry')
    need(all(number(sf.get(k,-1),0,5) for k in ('line_gain','off_gain','line_dry','off_dry','traffic_dry','shelter_dry')),'invalid surface gain/dry multipliers')
    spots=sf.get('ice',{}).get('spots',{})
    need(isinstance(spots,dict) and len(spots)>=1 and all(isinstance(l,list) and l and all(number(v,0,1) for v in l) for l in spots.values()),'surface.ice.spots needs a list of fractions of the lap per track')
    dm=ps.get('damage',{})
    need(number(dm.get('collision_min',-1),5,30) and number(dm.get('collision_full',-1),6,40) and dm['collision_min']<dm['collision_full'],'damage.collision_min < collision_full')
    need(number(dm.get('landing_min',-1),10,40) and number(dm.get('landing_full',-1),11,50) and dm['landing_min']<dm['landing_full'],'damage.landing_min < landing_full')
    need(number(dm.get('landing_min',-1),16.5,40),'damage.landing_min must stay above the strongest authored risk-ramp landing (measured 15.9 m/s on Thunderforge/Cathedral)')
    need(number(dm.get('grip_loss',-1),0,.4) and number(dm.get('slide_loss',-1),0,.3) and number(dm.get('steer_loss',-1),0,.2),'damage effects must keep the kart controllable (grip<=0.4, slide<=0.3, steer<=0.2)')
    need(number(dm.get('scrub_cap',-1),0,.2) and dm['scrub_cap']<dm.get('pit_threshold',0),'damage.scrub_cap must stay below the pit threshold (a shortcut alone never forces a stop)')
    need(dm.get('warn',1)<dm.get('serious',0)<=dm.get('max',0)<=1,'damage warn < serious <= max <= 1')
    tc=ps.get('tactics',{})
    tracks={'iron_chorus','razorline_riot','cathedral_of_ash','machine_reign','frostfire_run'}
    need(set(tc.get('pit_loss',{}))==tracks and all(number(v,5,90) for v in tc['pit_loss'].values()),'tactics.pit_loss needs an estimate for each of the five tracks')
    need(number(tc.get('pace_quadratic',-1),.1,3) and number(tc.get('position_value',-1),0,20) and type(tc.get('min_stint_laps')) is int,'invalid tactics block')
    need(ps.get('assistant',{}).get('hold',0)>=2 and ps['assistant'].get('entry_distance',0)>=50,'assistant.hold >= 2 s and entry_distance >= 50 m')
    need(type(ps.get('highlights',{}).get('stop_window')) is int and ps['highlights']['stop_window']>=1,'highlights.stop_window must be a whole number of laps')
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
        need(set(d)<={'id','roster_index','display_name','available','driver_asset','kart_asset','portrait_asset','fixed_kart','short_name'},'unknown field on driver '+id+' (add it to this list and docs/roster.md first)')
        need('short_name' not in d or isinstance(d['short_name'],str) and d['short_name'] and d['short_name']==d['short_name'].strip() and len(d['short_name'])<len(d['display_name']),'driver '+id+' needs a clean short name that is shorter than the display name')
        need(d.get('driver_asset') is None or d['driver_asset'] in roster['driver_assets'],'driver '+id+' references an unknown driver asset')
        need(d.get('kart_asset') is None or d['kart_asset'] in roster['karts'],'driver '+id+' references an unknown kart asset')
        need(d.get('fixed_kart') is None or d['fixed_kart'] in roster['karts'],'driver '+id+' references an unknown fixed kart')
        need(d.get('portrait_asset') is None or isinstance(d['portrait_asset'],str),'driver '+id+' has an invalid portrait asset')
    need(all(d.get('driver_asset') for d in drivers.values()),'a driver without its own model (the placeholder pool was removed)')
    need(not roster.get('placeholders'),'the placeholder driver pool was removed')
    need(set(roster['driver_assets'])=={d['driver_asset'] for d in drivers.values()},'unused or missing driver assets')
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
    seeds=rv.get('seeds',[])
    need(len(seeds)==6 and all(isinstance(p,list) and len(p)==3 and p[0]!=p[1] and p[0] in drivers and p[1] in drivers and number(p[2],1,2) for p in seeds),'rivalry needs six valid directed-distinct seed relationships with a bond in 1..2')
    need(len({(min(p[0],p[1]),max(p[0],p[1])) for p in seeds})==6,'seed relationships must pair each driver at most once')
    last=None
    for mode in modes:
        row=rows.get(mode['id'],{})
        need(number(row.get('gain'),.1,2) and number(row.get('effect'),0,1) and number(row.get('hazard'),0,1) and number(row.get('cap'),10,100),'invalid rivalry difficulty row '+mode['id'])
        need(last is None or row.get('effect',0)>=last,'rivalry intensity must not fall with the difficulty');last=row.get('effect',0)
    need(rows.get('warm_up',{}).get('hazard')==0 and rows.get('opening_act',{}).get('hazard')==0,'no hazard-side pressure on the forgiving difficulties')
    # Character reactions (docs/character-reactions.md): twelve visual profiles, six drafted relationships that mirror the rivalry seeds, registered clips. Visual only.
    rx=data.get('reactions',{})
    names=rx.get('reactions',[])
    need(rx.get('enabled') in (0,1) and rx.get('status')=='creative_draft' and 'no speech' in str(rx.get('note','')),'reactions need enabled 0/1, the creative_draft status and the no-speech note')
    need(names==['focus','gaze','nod','shake','surprise','confident','disappointed'],'reactions list must be the eight-gesture vocabulary without the seated variants')
    clips=rx.get('clips',{});frames=clips.get('frames',{})
    flat=list(clips.get('seated',{}).values())+list(clips.get('standing',{}).values())       # (the select idle is as long as the driver's own standing idle)
    need(all(isinstance(c,str) and c in frames and type(frames[c]) is int and 10<=frames[c]<=130 for c in flat),'every reaction clip needs a frame count')
    for key,name in clips.get('seated',{}).items():
        for driver_id,asset in (( id,d.get('driver_asset')) for id,d in drivers.items()):
            need(roster['driver_assets'][asset].get('motion_clips',{}).get('react_'+key)==name,'driver '+driver_id+' must register seated reaction clip '+name)
    events=rx.get('events',{})
    need(all(type(e.get('priority')) is int and 1<=e['priority']<=5 and number(e.get('chance'),.01,1) and number(e.get('cooldown'),0,600) and e.get('level') in (1,2,3) and number(e.get('window'),0,10) for e in events.values()),'invalid reaction event configuration')
    need({'pre_race','race_start','overtake_completed','position_lost','close_duel','clean_pass','collision_received','collision_caused','hard_collision','near_miss','race_finished','podium_entered','championship_result'}<=set(events),'missing reaction events')
    def weights_ok(w):return isinstance(w,dict) and bool(w) and all(k in names and type(v) is int and 0<v<=20 for k,v in w.items())
    need(all(weights_ok(w) and e in events for e,w in rx.get('defaults',{}).items()),'invalid default reaction weights')
    profiles=rx.get('profiles',{})
    need(set(profiles)==set(drivers),'every driver needs exactly one reaction profile')
    for id,pr in profiles.items():
        need(number(pr.get('frequency'),.1,1.2) and number(pr.get('cooldown'),.5,2) and pr.get('face') in ('open','closed'),'invalid reaction profile '+id)
        need(isinstance(pr.get('latency'),list) and len(pr['latency'])==2 and 0<=pr['latency'][0]<pr['latency'][1]<=1.5,'invalid reaction latency '+id)
        need(isinstance(pr.get('rate'),list) and len(pr['rate'])==2 and .6<=pr['rate'][0]<pr['rate'][1]<=1.5,'invalid reaction rate range '+id)
        need(all(weights_ok(w) and e in events or e in rx.get('defaults',{}) and weights_ok(w) for e,w in pr.get('weights',{}).items()),'invalid reaction weights '+id)
        style=pr.get('style',{})
        need(all(number(style.get(k),lo,hi) for k,lo,hi in (('amp',.4,1.5),('snap',0,1),('tilt',-8,8),('chest',.4,1.6),('brow',.4,1.6),('mouth',.4,1.6),('eyes',.4,1.6)) ) and style.get('asym') in (-1,1),'invalid reaction style '+id)
        need(pr.get('idle',{}).get('kind') in ('sway','scan','relax','groove','bounce','elegant','breathe','steady') and number(pr.get('idle',{}).get('amp'),.2,1.5),'invalid select idle '+id)
        need(set(pr.get('finish',{}))=={'win','lost_lead','comeback'} and all(v in ('victory','victory_small','defeat','idle') for v in pr['finish'].values()),'invalid reaction finish table '+id)
    seed_pairs={(min(p[0],p[1]),max(p[0],p[1])):p[2] for p in rv.get('seeds',[])}
    rels=rx.get('relationships',[])
    need(len(rels)==6 and {(min(r.get('a'),r.get('b')),max(r.get('a'),r.get('b'))) for r in rels}==set(seed_pairs),'the six reaction relationships must be the six rivalry seed pairs')
    for r in rels:
        need(r.get('status')=='creative_draft' and r.get('bond')==seed_pairs.get((min(r.get('a'),r.get('b')),max(r.get('a'),r.get('b')))),'relationship '+str(r.get('a'))+'/'+str(r.get('b'))+' must stay a creative draft with the seed bond')
        need(number(r.get('chance'),0,.5) and isinstance(r.get('events'),dict),'invalid relationship '+str(r.get('a')))
        for event,sides in r.get('events',{}).items():
            need((event in events or event in rx.get('defaults',{})) and set(sides)<={r['a'],r['b']} and all(weights_ok(w) for w in sides.values()),'invalid relationship event '+event)
    lim=rx.get('limits',{})
    need(number(lim.get('sample_hz'),1,30) and len(lim.get('radius',[]))==3 and len(lim.get('active_max',[]))==3 and lim.get('modes')=={'FULL':3,'REDUCED':1,'OFF':0},'invalid reaction limits')
    from pathlib import Path as _P
    for id in drivers:
        folder=root/'assets/processed/drivers'/(id.replace('_','-')+'-animations')
        for clip in flat:
            need((folder/(clip+'.glb')).is_file(),'missing reaction clip '+id+'/'+clip+' (run tools/asset_import/reaction_clips.py)')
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
    enabled_worlds=set()
    for id,cup in data.get('championships',{}).items():
        need(bool(re.fullmatch('[a-z][a-z0-9_]*',id)) and bool(cup.get('name')),'invalid championship '+id)
        need(cup.get('world_id') in worlds,'championship '+id+' references an unknown world')
        if cup.get('enabled') is True:
            need(cup.get('world_id') not in enabled_worlds,'only one enabled championship per world')
            enabled_worlds.add(cup.get('world_id'))
            need(isinstance(cup.get('trophy_id'),str) and bool(cup.get('trophy_name')),'enabled championship needs trophy identity')
            need(len(cup.get('races',[]))==5,'enabled world championship needs five races')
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
