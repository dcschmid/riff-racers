-- Development race runner (analytic harness, no engine): one full race -> one compact JSON line.
-- Not part of validate. Aggregation, matrices and summaries: tools/validation/ai_matrix.py. See docs/competitive-calibration.md.
--   python3 tools/validation/run_lua.py tests/ai_race.lua TRACK DIFFICULTY SEED [LAPS|-] [OPTIONS]
-- OPTIONS: comma list.
--   ghost[:driver[:kart]]  entrant 1 is a mistake-free reference driver (default Nia profile, Riff Runner) controlled by the same AI code:
--                          it brackets what a strong human can do with the shared kart and toolbox; it is NOT a recording of a human.
--   ghost_scale=X          the ghost drives at X (0.985 = 1.5% slower) of the speed it plans: how a strong but imperfect human would fare
--   ghost_loss=N           ghost loses N seconds of control (speed x0.35 and idle) once, at 30% of the race
--   set:KEY=VALUE          override one ai.json parameter (before the session is built)
--   preset=H:T:V           (repeatable) holder H starts the race with grudge V (0..100) against T: the retaliation can be watched on purpose
--   rv:KEY=VALUE           override one rivalry.json parameter (rv:enabled=0 switches the whole rivalry system off)
--   report                 also print the telemetry report after the AIRACE line (the rivalry story of the race)
--   diff:LEVEL.KEY=VALUE   one value of a difficulty row (LEVEL or all; the row or its ai table), for ladder experiments without regenerating the data
--   rb=X                   pack-pace strength X (0..1) on every difficulty instead of the data value (ai/pace.lua)
--   solo                   park every other kart (clean-air pace)
--   segments=N             per-driver mean time of N equal gate groups on clean laps (default 8)
-- Output: AIRACE {json}. Fields: track difficulty seed laps finished elapsed order[] metrics{} drivers[].
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local definitions=require "game.core.racers.definitions"
local quality=require "game.core.ai.quality"
local difficulty=require "game.core.race.difficulty"
local tuning=require "game.core.kart.tuning"
local events=require "game.core.audio.events"
local C=require "game.content.foundation.ai"
local args=ARGS or {}
local id,level,seed=args[1] or "iron_chorus",args[2] or "legendary_set",tonumber(args[3]) or 731
local laps=tonumber(args[4])
local presets={}
local want_report=false
local opts={};local ghost,ghost_driver,ghost_kart,ghost_loss,ghost_scale,solo,segments=false,"nia_solara","hard_rock_kart",0,1,false,8
for item in tostring(args[5] or ""):gmatch("[^,]+") do
    local name,rest=item:match("^([%w_]+)[:=]?(.*)$")
    if item:match("^set:") then local key,value=item:match("^set:([%w_]+)=([%-%d%.]+)$");if key then C[key]=tonumber(value) end
    elseif item:match("^diff:") then
        -- diff:LEVEL.KEY=VALUE (LEVEL may be "all"): one value of a difficulty row, in the row or in its `ai` table, before the session is built
        local level,key,value=item:match("^diff:([%w_]+)%.([%w_]+)=([%-%d%.]+)$")
        if level then for _,row in ipairs(difficulty.data) do
            if level=="all" or row.id==level then
                if row.ai and row.ai[key]~=nil then row.ai[key]=tonumber(value) else row[key]=tonumber(value) end
            end
        end end
    elseif item:match("^rv:") then local key,value=item:match("^rv:([%w_]+)=([%-%d%.]+)$");if key then require("game.content.foundation.rivalry")[key]=tonumber(value) end
    elseif name=="ghost" then ghost=true;local d,k=rest:match("^([%w_]*):?([%w_]*)$");if d and d~="" then ghost_driver=d end;if k and k~="" then ghost_kart=k end
    elseif name=="ghost_loss" then ghost_loss=tonumber(rest) or 0
    elseif name=="ghost_scale" then ghost_scale=tonumber(rest) or 1
    elseif name=="preset" then presets[#presets+1]=rest         -- preset=jax_monroe:mika_blaze:60 (repeatable): start with a grudge so a retaliation can be watched on purpose
    elseif name=="report" then want_report=true                    -- also print the telemetry report (RIFF_RIVALRY, RIFF_RIVAL, RIFF_INCIDENT_KART ...): the story of the race
    elseif name=="rb" then for _,row in ipairs(difficulty.data) do row.rubber_band=tonumber(rest) or 0 end        -- rb=X: pack-pace strength X on every difficulty (ai/pace.lua)
    elseif name=="solo" then solo=true
    elseif name=="segments" then segments=tonumber(rest) or 8 end
end
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=seed,telemetry=true,rivalry_preset=table.concat(presets,",")})
if laps and laps>0 then session.track.laps=laps end
laps=session.track.laps
if ghost then
    -- The reference uses every part of the toolbox a human has (all shortcuts, jumps and drifts, no random errors, Legendary-level execution).
    local traits=require "game.content.foundation.personalities"
    local base=traits[ghost_driver] or traits.nia_solara
    local synthetic={};for k,v in pairs(base) do synthetic[k]=v end
    for _,k in ipairs({"shortcut_usage","shortcut_affinity","drift_skill","risk_tolerance","jump_confidence","raw_skill","cornering_skill","braking_skill","overtaking_skill","defensive_skill","recovery_skill","reaction_time"}) do synthetic[k]=1 end
    synthetic.mistake_rate=0;synthetic.mistake_resistance=1;synthetic.consistency=1;synthetic.aggression=.6
    traits.ghost_reference=synthetic
    -- The ghost's own capabilities are fixed here, not read from the Legendary row, so tuning the ladder never moves the yardstick.
    local top={ai_skill=1,ai_consistency=1,ai_aggression_modifier=1,mistake_modifier=0,rubber_band=0,id="ghost",
        ai={corner_execution=1,braking_execution=1,throttle_execution=1,overtaking=1,defending=1,following_distance=3,decision_hz=12,
            shortcut_competence=1,jump_competence=1,mistakes_per_minute=.01,reaction_delay=.08,line_accuracy=1,risk_tolerance=1,
            recovery_skill=1,boost_timing=1,mistake_severity=0,drift_execution=1,kart_mastery=1}}
    local reference=quality.config(world.ai,top,{{driver="ghost_reference"}},seed,session.track).personalities[1]
    reference.mistake_rate=0;reference.severe=0;reference.identity="ghost:"..ghost_driver
    session.ai_config.personalities[1]=reference
    session.entries[1].driver="ghost";session.entries[1].kart=ghost_kart
    session.profiles[1]=definitions.profile({driver=ghost_driver,kart=ghost_kart},tuning,world.handling)
    if ghost_scale~=1 then
        -- A strong but imperfect human: the same kart, every limit (top speed and the boost ceiling) a fixed share lower. The planner follows the
        -- lower limits, so the lap is about that much longer (checked: scale 0.985 adds 1.4-1.6% to a clean lap).
        local profile=session.profiles[1]
        profile.handling.speed_multiplier=(profile.handling.speed_multiplier or 1)*ghost_scale
        profile.tuning.maximum_boost_speed=profile.tuning.maximum_boost_speed*ghost_scale
    end
end
-- Without a ghost the field is AI only: the human slot's driver performs like the starter kart too (the default human kart would otherwise leak in).
if not ghost then session.profiles[1]=definitions.profile(session.entries[1],tuning,world.handling,true) end
local count=#session.karts
if solo then for i=2,count do session.race.drivers[i].finished=true;session.karts[i].x=2000+i*20;session.karts[i].z=2000 end end
-- Event counters per driver.
local stat={}
for i=1,count do stat[i]={hazard_hits=0,drift_boost=0,pads=0,remix=0,boost_ticks=0,drift_ticks=0,ticks=0,speed_sum=0,brake_ticks=0,walls=0,hard_walls=0,tier={0,0,0}} end
events.on(session.bus,"drift_boost",function(d) local s=stat[d.driver_id];s.drift_boost=s.drift_boost+1;s.tier[d.tier]=s.tier[d.tier]+1 end)
events.on(session.bus,"hazard_hit",function(d) if not session.race.drivers[d.driver_id].finished then stat[d.driver_id].hazard_hits=stat[d.driver_id].hazard_hits+1 end end)
events.on(session.bus,"boost_pad",function(d) stat[d.driver_id].pads=stat[d.driver_id].pads+1 end)
events.on(session.bus,"remix_activated",function(d) stat[d.driver_id].remix=stat[d.driver_id].remix+1 end)
events.on(session.bus,"wall_contact",function(d)
    if (d.impact_speed or 0)>=2 and not session.race.drivers[d.driver_id].finished then
        local s=stat[d.driver_id];s.walls=s.walls+1;if d.impact_speed>=8 then s.hard_walls=s.hard_walls+1 end
    end
end)
-- Stone-ramp cheeks (the solid bodies beside a plank): the analytic ground has no bodies, so count a grounded kart centre entering a cheek strip at speed.
local cheeks={}
if session.track.palette and session.track.palette.masonry then
    for _,r in ipairs(session.track.ramps or {}) do
        if r.frame and not r.route then
            local half=(r.width or 5)/2
            cheeks[#cheeks+1]={r=r,half=half,offset=r.offset or 0,margin=C.ramp_cheek_margin}
        end
    end
end
local cheek_in,cheek_hits,cheek_hard={}, {0}, {0}
for i=1,count do cheek_in[i]=false end
local function cheek_step(i,k)
    local inside=false
    for _,c in ipairs(cheeks) do
        local f=c.r.frame
        local fwd=(k.x-f.x)*math.sin(f.yaw)+(k.z-f.z)*math.cos(f.yaw)
        local side=(k.x-f.x)*math.cos(f.yaw)-(k.z-f.z)*math.sin(f.yaw)-c.offset
        if k.grounded and math.abs(fwd)<(c.r.length or 8)/2 and math.abs(side)<=c.half and math.abs(side)>=c.half-c.margin then inside=true end
    end
    if inside and not cheek_in[i] and k.speed>8 then cheek_hits[1]=cheek_hits[1]+1;if k.speed>15 then cheek_hard[1]=cheek_hard[1]+1 end end
    cheek_in[i]=inside
end
-- Preset pairs: what happened between the holder and its rival (incidents by blame, resolved passes).
local pair_stats={}
if #presets>0 then
    local index={};for i,e in ipairs(session.entries) do index[e.driver]=i end
    for _,text in ipairs(presets) do
        for holder,target in text:gmatch("([%w_]+):([%w_]+):[%d%.]+") do
            if index[holder] and index[target] then
                local h,t=index[holder],index[target]
                local st={holder=holder,target=target,holder_blamed=0,target_blamed=0,ambiguous=0,meaningful_or_worse=0,resolved=0,contacts=0}
                pair_stats[#pair_stats+1]=st
                events.on(session.bus,"race_incident",function(inc)
                    if not ((inc.a==h and inc.b==t) or (inc.a==t and inc.b==h)) then return end
                    st.contacts=st.contacts+1
                    if inc.rank>=3 then st.meaningful_or_worse=st.meaningful_or_worse+1 end
                    if inc.offender==h then st.holder_blamed=st.holder_blamed+1 elseif inc.offender==t then st.target_blamed=st.target_blamed+1 else st.ambiguous=st.ambiguous+1 end
                end)
                events.on(session.bus,"rivalry_resolved",function(e) if e.holder==h and e.target==t then st.resolved=st.resolved+1 end end)
            end
        end
    end
end
-- Order tracking: sampled every 0.25 s of race time.
local order_changes,gains,leader,lead_changes,last_pos,last_sample={},{},nil,0,{},-1
for i=1,count do gains[i]=0 end
-- What the person at the controls would feel (ghost runs only): how often somebody is on the ghost's tail (time gap behind it), how often a kart ahead of it makes an
-- error it can use, how many places it loses and gains. Pure observation of the race; nothing here feeds back into it.
local feel={ticks=0,tail15=0,tail06=0,lead_ticks=0,lead_tail15=0,chances=0,lost=0,gained=0,gap_sum=0,gap_n=0}
local prev_mistake={}
local function feel_step(race)
    local g=session.karts[1];local length=session.track.length;local gates=#session.track.checkpoints
    if race.drivers[1].finished or not g.track_distance then return end
    local speed=math.max(g.speed,8);local nearest=math.huge
    for j=2,count do
        local k,d=session.karts[j],race.drivers[j]
        if not d.finished and k.track_distance and math.abs(d.passed-race.drivers[1].passed)<gates/2 then
            local gap=(g.track_distance-k.track_distance+length/2)%length-length/2       -- > 0: kart j is behind the ghost
            if gap>0 and gap<nearest then nearest=gap end
            local m=session.ai[j].mistake
            if m and not prev_mistake[j] and gap<-4 and gap>-60 then feel.chances=feel.chances+1 end
            prev_mistake[j]=m
        end
    end
    feel.ticks=feel.ticks+1
    local lead=race.drivers[1].position==1
    if lead then feel.lead_ticks=feel.lead_ticks+1 end
    if nearest<math.huge then
        feel.gap_sum=feel.gap_sum+math.min(nearest/speed,10);feel.gap_n=feel.gap_n+1
        if nearest/speed<=1.5 then feel.tail15=feel.tail15+1;if lead then feel.lead_tail15=feel.lead_tail15+1 end end
        if nearest/speed<=.6 then feel.tail06=feel.tail06+1 end
    end
end
manager.start(session.race)
local stalled=false
local limit=laps*140*60
for _=1,limit do
    runtime.step(session,nil,1/60,true)
    for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    local race=session.race
    if race.phase=="racing" then
        if #cheeks>0 then for i,k in ipairs(session.karts) do if not race.drivers[i].finished then cheek_step(i,k) end end end
        if ghost then feel_step(race) end
        for i,k in ipairs(session.karts) do
            local s=stat[i]
            if not race.drivers[i].finished then
                s.ticks=s.ticks+1;s.speed_sum=s.speed_sum+k.speed
                if k.boost_time>0 then s.boost_ticks=s.boost_ticks+1 end
                if k.drifting then s.drift_ticks=s.drift_ticks+1 end
                if session.ai[i].brake>0.1 then s.brake_ticks=s.brake_ticks+1 end
            end
        end
        if race.elapsed-last_sample>=.25 then
            last_sample=race.elapsed
            for i,d in ipairs(race.drivers) do
                if i==1 and last_pos[1] and d.position>last_pos[1] and not d.finished then feel.lost=feel.lost+d.position-last_pos[1] end
                if last_pos[i] and d.position<last_pos[i] and not d.finished then gains[i]=gains[i]+last_pos[i]-d.position end
                last_pos[i]=d.position
                if d.position==1 and not d.finished and leader~=i then
                    if leader and race.elapsed>6 then lead_changes=lead_changes+1 end
                    leader=i
                end
            end
        end
        if ghost and ghost_loss>0 and not stalled and race.drivers[1].passed>=.3*laps*(#session.track.checkpoints-1) then
            stalled=true;session.ai[1].reset_until=session.clock.time+ghost_loss
            local k=session.karts[1];k.speed,k.vx,k.vz=k.speed*.35,k.vx*.35,k.vz*.35
        end
    end
    if race.phase=="finished" then break end
end
local race=session.race
-- JSON encoding (compact, numbers rounded).
local function num(v) if v~=v or v==math.huge or v==-math.huge then return "null" end;local s=string.format("%.3f",v);s=s:gsub("0+$",""):gsub("%.$","");return s end
local function enc(v)
    local t=type(v)
    if t=="number" then return num(v) elseif t=="boolean" then return tostring(v) elseif t=="string" then return '"'..v:gsub('"','\\"')..'"' elseif t=="nil" then return "null" end
    if #v>0 or next(v)==nil then local out={};for i,x in ipairs(v) do out[i]=enc(x) end;return "["..table.concat(out,",").."]" end
    local keys={};for k in pairs(v) do keys[#keys+1]=k end;table.sort(keys)
    local out={};for _,k in ipairs(keys) do out[#out+1]=enc(k)..":"..enc(v[k]) end
    return "{"..table.concat(out,",").."}"
end
local telemetry=require "game.core.race.telemetry"
local segs=require "game.core.race.segments"
telemetry.step(session,0)
local per_lap_gates=#session.track.checkpoints
local function median(list) if #list==0 then return nil end;local c={};for i,v in ipairs(list) do c[i]=v end;table.sort(c);return c[math.ceil(#c/2)] end
local function rank_at(gate,i)
    local mine=race.drivers[i].gate_times[gate];if not mine then return nil end
    local r=1
    for j,d in ipairs(race.drivers) do if j~=i and d.gate_times[gate] and d.gate_times[gate]<mine then r=r+1 end end
    return r
end
local drivers={}
for i,d in ipairs(race.drivers) do
    local row=session.telemetry.rows[i];local s=stat[i];local ai=session.ai[i]
    local flying={};for n=2,#d.lap_times do flying[#flying+1]=d.lap_times[n] end
    local mean=0;for _,v in ipairs(flying) do mean=mean+v end;mean=#flying>0 and mean/#flying or (d.lap_times[1] or 0)
    -- Clean laps: no contact, mistake, reset or route incident on the lap (the median of those is the pace the driver can sustain).
    local clean={};for n=2,#d.lap_times do if not row.incident_laps[n] and not (row.lap_contacts[n] and (row.lap_contacts[n][1]+row.lap_contacts[n][2])>0) then clean[#clean+1]=d.lap_times[n] end end
    local seg=segments>0 and segs.mean(d,per_lap_gates,segments,row.incident_laps) or {}
    local routes={};for r=1,d.laps do if row.route_laps[r] then routes[#routes+1]=r end end
    local incidents={};for r=1,d.laps do if row.incident_laps[r] then incidents[#incidents+1]=r end end
    drivers[i]={entrant=i,driver=(ghost and i==1) and "ghost" or row.driver,profile=row.profile,kart=session.entries[i].kart,grid=d.grid_slot,position=d.position,
        time=d.finish_time or race.elapsed,best=d.best_lap or 0,mean=mean,median_clean=median(clean) or mean,clean_laps=#clean,lap_times=d.lap_times,incident_laps=incidents,
        segments=seg,aggression=row.aggression,
        squeezes=row.squeezes or 0,chased=row.chased or 0,lifted=row.lifted or 0,attempts=row.overtakes_attempted or 0,passes=row.overtakes_completed or 0,aborted=row.passes_aborted or 0,defenses=row.defensive_actions or 0,
        mistakes=row.mistakes or 0,severe=row.severe_mistakes or 0,kart_contacts=row.kart_contacts,wall_contacts=row.wall_contacts,impacts=row.significant_impacts,
        resets=row.hard_resets,recoveries=row.recovery_events or 0,shortcut_att=row.shortcut_attempts,shortcut_ok=row.shortcut_successes,
        route_laps=#routes,jump_att=row.risky_jump_attempts,jump_ok=row.risky_jump_successes,boosts=row.boost_uses,
        drift_boosts=s.drift_boost,tier3=s.tier[3],pads=s.pads,remix=s.remix,boost_share=s.boost_ticks/math.max(1,s.ticks),drift_share=s.drift_ticks/math.max(1,s.ticks),
        brake_share=s.brake_ticks/math.max(1,s.ticks),mean_speed=s.speed_sum/math.max(1,s.ticks),walls=s.walls,hard_walls=s.hard_walls,
        lap1_gain=(d.grid_slot or i)-(rank_at(per_lap_gates,i) or (d.grid_slot or i)),final_gain=(rank_at(math.max(1,(laps-1)*per_lap_gates),i) or d.position)-d.position,time_leading=row.time_leading,time_battles=row.time_in_battles,gains=gains[i],late_gains=row.late_position_gains or 0,
        start_contacts=row.start_contacts,declined=row.ramps_declined or 0,
        revenge_attempts=row.revenge_attempts or 0,revenge_defences=row.revenge_defences or 0,hazard_pressure=row.hazard_pressure or 0,hazard_yields=row.hazard_yields or 0,hazard_hits=s.hazard_hits,pk_boost=row.pk_boost or 0,pk_boost_ok=row.pk_boost_ok or 0,pk_closing=row.pk_closing or 0,pk_closing_ok=row.pk_closing_ok or 0,pk_corner=row.pk_corner or 0,pk_corner_ok=row.pk_corner_ok or 0,abort_gone=row.abort_gone or 0,abort_timeout=row.abort_timeout or 0,abort_edge=row.abort_edge or 0,abort_blocked=row.abort_blocked or 0,abort_pulled_away=row.abort_pulled_away or 0,abort_jump=row.abort_jump or 0,
        grudges=row.rivalry_formed or 0,escalated=row.rivalry_escalated or 0,heated=row.rivalry_heated or 0,resolved=row.rivalry_resolved or 0,
        as_offender=row.rivalry_as_offender or 0,as_victim=row.rivalry_as_victim or 0,mutual=row.rivalry_mutual or 0,rival_peak=row.rivalry_peak or 0}
end
-- Gap between first and second at every gate every driver has passed (arrival order, not final order).
local gaps,maxgap,gapsum,gapn={},0,0,0
local common=math.huge;for _,d in ipairs(race.drivers) do common=math.min(common,d.passed) end
for g=per_lap_gates,common do
    local times={};for _,d in ipairs(race.drivers) do times[#times+1]=d.gate_times[g] end
    table.sort(times)
    if times[2] and times[1] then local gap=times[2]-times[1];gapsum=gapsum+gap;gapn=gapn+1;maxgap=math.max(maxgap,gap) end
end
-- AI trains: at every gate, how many cars have another within 0.8 s ahead (tight) and the longest chain of such cars.
local tight_sum,chain_sum,chain_max,gates_n,train_gates=0,0,0,0,0
for g=per_lap_gates,common do
    local times={};for _,d in ipairs(race.drivers) do times[#times+1]=d.gate_times[g] end
    table.sort(times)
    local tight,run,longest=0,1,1
    for n=2,#times do
        if times[n]-times[n-1]<.8 then tight=tight+1;run=run+1;longest=math.max(longest,run) else run=1 end
    end
    tight_sum=tight_sum+tight;chain_sum=chain_sum+longest;chain_max=math.max(chain_max,longest);gates_n=gates_n+1
    if longest>=4 then train_gates=train_gates+1 end
end
local order={};for i,d in ipairs(race.drivers) do order[i]=i end
table.sort(order,function(a,b) return race.drivers[a].position<race.drivers[b].position end)
local winner,last=race.drivers[order[1]],race.drivers[order[#order]]
local second=race.drivers[order[2]]
local unique=0;for i=1,count do if gains[i]>0 then unique=unique+1 end end
local total_gains=0;for i=1,count do total_gains=total_gains+gains[i] end
local sum=function(f) local t=0;for _,d in ipairs(drivers) do t=t+(d[f] or 0) end;return t end
local ghost_row=ghost and drivers[1] or nil
-- Rivalry evidence: incident classes, the directed pairs that fell out (strongest first), hazard-side pressure events.
local totals=session.incidents and session.incidents.totals or {}
local rivals={}
if session.rivalry then
    local list={};for _,p in pairs(session.rivalry.pairs) do list[#list+1]=p end
    table.sort(list,function(a,b) return a.peak>b.peak or (a.peak==b.peak and a.holder*64+a.target<b.holder*64+b.target) end)
    for n=1,math.min(#list,8) do local p=list[n];rivals[n]={holder=drivers[p.holder].driver,target=drivers[p.target].driver,peak=p.peak,incidents=p.incidents,first=p.first,last=p.last,class=p.class} end
end
local reasons={}
for _,inc in ipairs(session.incidents and session.incidents.log or {}) do
    if inc.rank>=3 then local key=inc.class..":"..inc.reason;reasons[key]=(reasons[key] or 0)+1 end
end
local hazard_log={}
if session.rivalry then for n,e in ipairs(session.rivalry.log) do hazard_log[n]={t=e.t,holder=drivers[e.holder].driver,target=drivers[e.target].driver,level=e.level,eta=e.eta} end end
local result={v=1,track=id,difficulty=level,seed=seed,laps=laps,ghost=ghost and ghost_driver..":"..ghost_kart or false,ghost_loss=ghost_loss,ghost_scale=ghost_scale,solo=solo,
    finished=race.phase=="finished",elapsed=race.elapsed,winner=drivers[order[1]].driver,winner_entrant=order[1],
    ghost_position=ghost_row and ghost_row.position or nil,ghost_gap=ghost_row and ghost_row.time-winner.finish_time or nil,
    ghost_lead=ghost_row and ghost_row.position==1 and (second.finish_time or 0)-(ghost_row.time) or nil,
    metrics={position_gains=total_gains,unique_gainers=unique,lead_changes=lead_changes,p1p2_avg=gapn>0 and gapsum/gapn or 0,p1p2_max=maxgap,
        winner_margin=(second.finish_time or 0)-(winner.finish_time or 0),spread=(last.finish_time or race.elapsed)-(winner.finish_time or 0),
        kart_contacts=sum("kart_contacts"),wall_contacts=sum("wall_contacts"),impacts=sum("impacts"),mistakes=sum("mistakes"),severe=sum("severe"),
        shortcut_att=sum("shortcut_att"),shortcut_ok=sum("shortcut_ok"),resets=sum("resets"),recoveries=sum("recoveries"),squeezes=sum("squeezes"),chased=sum("chased"),lifted=sum("lifted"),attempts=sum("attempts"),
        passes=sum("passes"),aborted=sum("aborted"),defenses=sum("defenses"),start_contacts=sum("start_contacts"),hard_walls=sum("hard_walls"),
        cheek_hits=cheek_hits[1],cheek_hard=cheek_hard[1],jumps_att=sum("jump_att"),jumps_ok=sum("jump_ok"),mean_lap=sum("mean")/count,
        incidents=totals.episodes or 0,incidents_ordinary=totals.ordinary or 0,incidents_meaningful=totals.meaningful or 0,incidents_severe=totals.severe or 0,incidents_ambiguous=totals.ambiguous or 0,
        grudges=sum("grudges"),escalations=sum("escalated"),heated=sum("heated"),resolutions=sum("resolved"),mutual=sum("mutual"),revenge_attempts=sum("revenge_attempts"),revenge_defences=sum("revenge_defences"),
        hazard_pressure=sum("hazard_pressure"),hazard_yields=sum("hazard_yields"),hazard_hits=sum("hazard_hits"),
        tight_share=gates_n>0 and tight_sum/(gates_n*(count-1)) or 0,chain_avg=gates_n>0 and chain_sum/gates_n or 0,chain_max=chain_max,train_share=gates_n>0 and train_gates/gates_n or 0},
    drivers=drivers,rivals=rivals,hazard_log=hazard_log,incident_reasons=reasons,hazard_funnel=session.rivalry and session.rivalry.funnel or {},preset_pairs=pair_stats}
if ghost then
    local t=math.max(1,feel.ticks)
    result.ghost_feel={tail15=feel.tail15/t,tail06=feel.tail06/t,lead_share=feel.lead_ticks/t,lead_tail15=feel.lead_ticks>0 and feel.lead_tail15/feel.lead_ticks or 0,
        mean_gap=feel.gap_n>0 and feel.gap_sum/feel.gap_n or 10,chances=feel.chances,lost=feel.lost,gained=gains[1],seconds=feel.ticks/60}
end
print("AIRACE "..enc(result))
if want_report then telemetry.report(session) end
