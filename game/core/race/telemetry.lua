-- Opt-in session telemetry. No sampling, event listeners or logging when disabled.
local events=require "game.core.audio.events"
local C=require "game.content.foundation.ai"
local R=require "game.content.foundation.rivalry"
local routes=require "game.core.track.routes"
local query=require "game.core.track.query"
local M={}
local MAX_INCIDENTS=16
local START_WINDOW=15      -- seconds after the green light that count as the start
local MAP_BUCKET=10        -- track nodes per contact-map bucket
local counters={recovery="hard_resets",special_route_enter="shortcut_attempts",
    special_route_complete="shortcut_successes",special_route_failed="shortcut_failures",remix_activated="boost_uses"}
function M.new(session,enabled)
    local t={enabled=enabled==true,rows={},next_sample=0,contact_map={kart={},wall={}},wall_ids={},hits={}};session.telemetry=t
    if not t.enabled then return t end
    local risk={}
    for _,r in ipairs(session.track.ramps or {}) do risk[r.id]=r.variant=="risk" end
    for i,e in ipairs(session.entries) do
        local traits=session.ai_config.personalities[i]
        if type(traits)~="table" then traits={} end
        t.rows[i]={racer_id=i,driver=e.driver,profile=traits.identity or e.driver,personality=traits.archetype or "legacy",aggression=traits.aggression,
            difficulty=session.difficulty.id,lap_count=session.track.laps,sector_times={},lap_times={},
            contacts=0,kart_contacts=0,wall_contacts=0,significant_impacts=0,off_track_events=0,hard_resets=0,
            shortcut_attempts=0,shortcut_successes=0,shortcut_failures=0,
            risky_jump_attempts=0,risky_jump_successes=0,boost_uses=0,time_stuck=0,last_contact=-10,last_impact=-10,
            time_leading=0,time_in_battles=0,position_gains=0,late_position_gains=0,incident_laps={},incidents={},
            lap_contacts={},start_contacts=0,route_laps={}}
    end
    for _,name in ipairs({"special_route_failed","recovery"}) do
        events.on(session.bus,name,function(data)
            local row,k,ai=t.rows[data.driver_id],session.karts[data.driver_id],session.ai[data.driver_id]
            local list=row.incidents
            if #list>=MAX_INCIDENTS then table.remove(list,1) end
            list[#list+1]={event=name,route=data.route_id,reason=data.reason,time=session.race.elapsed,
                x=data.x or k.x,y=data.y or k.y,z=data.z or k.z,speed=data.speed or k.speed,lap=session.race.drivers[data.driver_id].laps+1,
                node=data.node or k.track_node,ai_state=data.ai_state or ai.state,ramp=data.ramp_id or k.ramp,
                airtime=data.airtime or k.airtime,surface=data.surface or k.surface}
            row.incident_laps[session.race.drivers[data.driver_id].laps+1]=true
        end)
    end
    events.on(session.bus,"special_route_enter",function(data)
        local row=t.rows[data.driver_id];row.route_laps[session.race.drivers[data.driver_id].laps+1]=true
    end)
    -- Rivalry (docs/rivalry.md): escalations and resolved quarrels, bounded.
    t.rivalry_events={}
    for _,name in ipairs({"rivalry_change","rivalry_resolved"}) do
        events.on(session.bus,name,function(data)
            if #t.rivalry_events>=R.log_size*2 then return end
            local row={event=name};for k,v in pairs(data) do row[k]=v end
            t.rivalry_events[#t.rivalry_events+1]=row
        end)
    end
    for event,counter in pairs(counters) do
        events.on(session.bus,event,function(data)
            local row=t.rows[data.driver_id];row[counter]=row[counter]+1
        end)
    end
    events.on(session.bus,"significant_collision",function(data)
        -- A finished kart only coasts (idle controls); contacts after the flag are not racing and are not counted.
        if session.race.drivers[data.driver_id].finished then return end
        local row=t.rows[data.driver_id];local now=session.race.elapsed
        if now-row.last_contact>C.contact_cooldown then
            row.contacts=row.contacts+1;row.last_contact=now
            local category=data.kind=="kart" and "kart_contacts" or "wall_contacts"
            row[category]=row[category]+1
            local lap=session.race.drivers[data.driver_id].laps+1
            local per_lap=row.lap_contacts[lap] or {0,0};row.lap_contacts[lap]=per_lap
            local slot=data.kind=="kart" and 1 or 2;per_lap[slot]=per_lap[slot]+1
            if now<START_WINDOW then row.start_contacts=row.start_contacts+1 end
            -- A kart pair emits one event per kart: count it once, at the lower id.
            local lower=data.kind~="kart" or tonumber(tostring(data.contact_id):match("^kart:(%d+):"))==data.driver_id
            local node=session.karts[data.driver_id].track_node
            if lower and node then
                local map=t.contact_map[data.kind=="kart" and "kart" or "wall"]
                local bucket=math.floor(node/MAP_BUCKET)*MAP_BUCKET
                map[bucket]=(map[bucket] or 0)+1
            end
        end
        if (data.impact_speed or 0)>=C.significant_impact and now-row.last_impact>C.contact_cooldown then
            row.significant_impacts=row.significant_impacts+1;row.last_impact=now
            row.incident_laps[session.race.drivers[data.driver_id].laps+1]=true
        end
    end)
    -- Which solid object a kart met (barrier piece, prop, ramp support), by track bucket; identifies repeated wall hits.
    events.on(session.bus,"wall_contact",function(data)
        local row=t.rows[data.driver_id]
        local node=session.karts[data.driver_id].track_node
        if not row or not node or (data.impact_speed or 0)<2 or session.race.drivers[data.driver_id].finished then return end
        local object=tostring(data.contact_id):gsub("^hash: %[(.*)%]$","%1")
        local key=math.floor(node/MAP_BUCKET)*MAP_BUCKET.." "..object
        t.wall_ids[key]=(t.wall_ids[key] or 0)+1
        if #t.hits<40 and (data.impact_speed or 0)>=4 then
            local k,ai=session.karts[data.driver_id],session.ai[data.driver_id]
            t.hits[#t.hits+1]=string.format("RIFF_WALL_HIT id=%d profile=%s t=%.1f lap=%d node=%d object=%s x=%.1f z=%.1f speed=%.1f impact=%.1f planned=%.1f target=%.1f state=%s reason=%s lane=%.2f lateral=%.2f target_lane=%.2f mistake=%s ramp=%s",
                data.driver_id,row.profile,session.race.elapsed,session.race.drivers[data.driver_id].laps+1,node,object,k.x,k.z,k.speed,data.impact_speed or 0,
                ai.planned_speed or 0,ai.speed_target or 0,tostring(ai.state),tostring(ai.reason),ai.lane or 0,ai.lateral or 0,ai.target_lane or 0,tostring(ai.mistake),ai.jump_ramp and ai.jump_ramp.id or "none")
        end
    end)
    events.on(session.bus,"jump",function(data)
        if risk[data.ramp_id] then local row=t.rows[data.driver_id];row.risky_jump_attempts=row.risky_jump_attempts+1 end
    end)
    events.on(session.bus,"jump_landing",function(data)
        -- Authored landing event carries variant; generic land alone cannot prove a safe jump.
        if risk[data.ramp_id] then local row=t.rows[data.driver_id];row.perfect_risky_landings=(row.perfect_risky_landings or 0)+1 end
    end)
    events.on(session.bus,"land",function(data)
        local k=session.karts[data.driver_id]
        local safe=k.surface=="road"
        if safe and session.track.elevated then
            local node,u=query.nearest(session.track,k.x,k.z,k.y)
            safe=k.y>=query.height(session.track,node,u)-.35
        end
        local state=session.routes[data.driver_id];local r=state and state.active
        if r then
            local deck,leg=routes.on_deck(r,k)
            safe=safe or (deck and not r.points[leg].air)
        end
        if risk[data.ramp_id] and safe then local row=t.rows[data.driver_id];row.risky_jump_successes=row.risky_jump_successes+1 end
    end)
    return t
end
function M.step(session,dt)
    local t=session.telemetry;if not t or not t.enabled then return end
    local race=session.race
    for i,k in ipairs(session.karts) do
        local row=t.rows[i]
        local d,ai=race.drivers[i],session.ai[i]
        if not d.finished then
            if (ai.stats.mistakes or 0)>(row.last_mistakes or 0) then row.incident_laps[d.laps+1]=true end
            row.last_mistakes=ai.stats.mistakes or 0
            if d.position==1 then row.time_leading=row.time_leading+dt end
            local battling=false
            for n=1,ai.near_count or 0 do if math.abs(ai.near[n].forward)<18 then battling=true;break end end
            if battling then row.time_in_battles=row.time_in_battles+dt end
            if row.last_position and d.position<row.last_position then
                local gain=row.last_position-d.position;row.position_gains=row.position_gains+gain
                if d.laps>=2 then row.late_position_gains=row.late_position_gains+gain end
            end
            row.last_position=d.position
        end
        if k.stuck>.4 then row.time_stuck=row.time_stuck+dt end
        if k.grounded and k.surface=="offroad" and not row.offtrack then row.off_track_events=row.off_track_events+1 end
        row.offtrack=k.grounded and k.surface=="offroad"
    end
    if race.elapsed<t.next_sample then return end
    t.next_sample=race.elapsed+1/C.telemetry_hz
    local places={};for i,d in ipairs(race.drivers) do places[d.position]=i end
    for i,d in ipairs(race.drivers) do
        local row,ai=t.rows[i],session.ai[i]
        row.current_position=d.position;row.finish_position=d.finished and d.position or nil
        row.completed_laps=d.laps;row.current_lap_time=d.finished and 0 or race.elapsed-d.lap_start
        row.best_lap=d.best_lap;row.average_lap=d.laps>0 and d.lap_start/d.laps or nil
        row.lap_times=d.lap_times;row.sector_times=d.sector_times
        row.state=ai.state;row.target=ai.target
        row.passing_side=ai.pass_side;row.line_offset=ai.lane;row.speed_target=ai.speed_target;row.reason=ai.reason
        for name,value in pairs(ai.stats) do row[name]=value end
        local rv=session.rivalry
        if rv then for name,value in pairs(rv.stats[i]) do row["rivalry_"..name]=value end end
        for _,side in ipairs({"ahead","behind"}) do
            local other=places[d.position+(side=="ahead" and -1 or 1)]
            if other then
                local od=race.drivers[other];local common=math.min(d.passed,od.passed)
                local a,b=d.gate_times[common],od.gate_times[common]
                row["gap_"..side]=a and b and math.abs(a-b) or nil
            else row["gap_"..side]=nil end
        end
    end
end
function M.report(session)
    local t=session.telemetry;if not t or not t.enabled then return end
    t.next_sample=0;M.step(session,0)
    for i,row in ipairs(t.rows) do
        local d=session.race.drivers[i]
        print(string.format("RIFF_TELEMETRY id=%d driver=%s difficulty=%s position=%d laps=%d time=%.3f best=%.3f attempts=%d passes=%d defenses=%d mistakes=%d contacts=%d impacts=%d offtrack=%d shortcuts=%d/%d jumps=%d/%d recoveries=%d resets=%d decisions=%d boosts=%d profile=%s kart_contacts=%d wall_contacts=%d leading=%.2f battles=%.2f gains=%d late_gains=%d aborted=%d start_contacts=%d severe=%d declined=%d",
            i,row.driver,row.difficulty,d.position,d.laps,d.finish_time or session.race.elapsed,d.best_lap or 0,
            row.overtakes_attempted or 0,row.overtakes_completed or 0,row.defensive_actions or 0,row.mistakes or 0,
            row.contacts,row.significant_impacts,row.off_track_events,row.shortcut_successes,row.shortcut_attempts,
            row.risky_jump_successes,row.risky_jump_attempts,row.recovery_events or 0,row.hard_resets,row.decisions or 0,row.boost_uses,
            row.profile,row.kart_contacts,row.wall_contacts,row.time_leading,row.time_in_battles,row.position_gains,row.late_position_gains,
            row.passes_aborted or 0,row.start_contacts,row.severe_mistakes or 0,row.ramps_declined or 0))
        local laps={}
        for n,value in ipairs(d.lap_times) do laps[n]=string.format("%.3f",value) end
        print("RIFF_LAPS id="..i.." values="..table.concat(laps,","))
        local incidents={};for n=1,#d.lap_times do if row.incident_laps[n] then incidents[#incidents+1]=n end end
        print("RIFF_LAP_EVENTS id="..i.." incident_laps="..table.concat(incidents,","))
        local route={};for n=1,#d.lap_times do if row.route_laps[n] then route[#route+1]=n end end
        print("RIFF_ROUTE_LAPS id="..i.." laps="..table.concat(route,","))
        local karts,walls={},{}
        for n=1,math.max(#d.lap_times,1) do local c=row.lap_contacts[n] or {0,0};karts[n],walls[n]=c[1],c[2] end
        print("RIFF_LAP_CONTACTS id="..i.." kart="..table.concat(karts,",").." wall="..table.concat(walls,","))
        for _,incident in ipairs(row.incidents) do
            print(string.format("RIFF_INCIDENT id=%d event=%s route=%s reason=%s lap=%d time=%.3f x=%.2f y=%.2f z=%.2f speed=%.2f node=%s state=%s ramp=%s",
                i,incident.event,incident.route or "none",incident.reason or "none",incident.lap,incident.time,
                incident.x,incident.y,incident.z,incident.speed,tostring(incident.node or "none"),incident.ai_state or "none",incident.ramp or "none"))
        end
    end
    local rv=session.rivalry
    if rv then
        local totals=session.incidents and session.incidents.totals or {}
        print(string.format("RIFF_INCIDENTS episodes=%d brush=%d ordinary=%d meaningful=%d severe=%d ambiguous=%d",totals.episodes or 0,totals.brush or 0,totals.ordinary or 0,totals.meaningful or 0,totals.severe or 0,totals.ambiguous or 0))
        for i,row in ipairs(t.rows) do
            local s=rv.stats[i]
            print(string.format("RIFF_RIVALRY id=%d driver=%s formed=%d escalated=%d heated=%d resolved=%d attempts=%d defences=%d offender=%d victim=%d mutual=%d peak=%.1f hazard_pressure=%d hazard_yields=%d",
                i,row.driver,s.formed,s.escalated,s.heated,s.resolved,row.revenge_attempts or 0,row.revenge_defences or 0,s.as_offender,s.as_victim,s.mutual,s.peak,row.hazard_pressure or 0,row.hazard_yields or 0))
        end
        local pairs_list={};for _,p in pairs(rv.pairs) do pairs_list[#pairs_list+1]=p end
        table.sort(pairs_list,function(a,b) return a.peak>b.peak or (a.peak==b.peak and a.holder*64+a.target<b.holder*64+b.target) end)
        for n=1,math.min(#pairs_list,24) do
            local p=pairs_list[n]
            print(string.format("RIFF_RIVAL holder=%d(%s) target=%d(%s) peak=%.1f incidents=%d first=%.1f last=%.1f class=%s",p.holder,t.rows[p.holder].driver,p.target,t.rows[p.target].driver,p.peak,p.incidents,p.first,p.last,p.class))
        end
        for _,inc in ipairs(session.incidents and session.incidents.log or {}) do
            if inc.rank>=3 then
                print(string.format("RIFF_INCIDENT_KART t=%.1f a=%d b=%d class=%s peak=%.1f offender=%s victim=%s confidence=%.2f reason=%s lost=%d swapped=%s slow=%.2f off=%s",inc.t,inc.a,inc.b,inc.class,inc.peak,tostring(inc.offender),tostring(inc.victim),inc.confidence,inc.reason,inc.lost,tostring(inc.swapped),inc.speed_loss,tostring(inc.off)))
            end
        end
        local funnel={};for name,count in pairs(rv.funnel) do funnel[#funnel+1]=name.."="..count end
        table.sort(funnel)
        print("RIFF_HAZARD_FUNNEL "..table.concat(funnel," "))
        for _,e in ipairs(rv.log) do
            print(string.format("RIFF_HAZARD_PRESSURE t=%.1f holder=%d target=%d hazard=%s level=%d distance=%.1f eta=%.2f",e.t,e.holder,e.target,e.hazard,e.level,e.distance,e.eta))
        end
        for _,e in ipairs(t.rivalry_events) do
            print(string.format("RIFF_RIVALRY_EVENT event=%s t=%.1f holder=%d target=%d to=%s value=%.1f",e.event,e.time or 0,e.holder,e.target,tostring(e.to or "-"),e.value or 0))
        end
    end
    -- Where on the track the field touched each other and the barriers (bucket start node : events), busiest first.
    for _,kind in ipairs({"kart","wall"}) do
        local list={};for bucket,n in pairs(t.contact_map[kind]) do list[#list+1]={bucket,n} end
        table.sort(list,function(a,b) return a[2]>b[2] or (a[2]==b[2] and a[1]<b[1]) end)
        local parts={};for n=1,math.min(#list,16) do parts[n]=list[n][1]..":"..list[n][2] end
        print("RIFF_CONTACT_MAP kind="..kind.." bucket="..MAP_BUCKET.." top="..table.concat(parts,","))
    end
    local ids={};for key,n in pairs(t.wall_ids) do ids[#ids+1]={key,n} end
    table.sort(ids,function(a,b) return a[2]>b[2] or (a[2]==b[2] and a[1]<b[1]) end)
    for n=1,math.min(#ids,14) do print("RIFF_WALL_OBJECT bucket_and_object="..ids[n][1].." events="..ids[n][2]) end
    for _,line in ipairs(t.hits) do print(line) end
end
return M
