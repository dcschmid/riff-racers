-- Opt-in session telemetry. No sampling, event listeners or logging when disabled.
local events=require "game.core.audio.events"
local C=require "game.content.foundation.ai"
local routes=require "game.core.track.routes"
local query=require "game.core.track.query"
local M={}
local MAX_INCIDENTS=16
local counters={recovery="hard_resets",special_route_enter="shortcut_attempts",
    special_route_complete="shortcut_successes",special_route_failed="shortcut_failures",remix_activated="boost_uses"}
function M.new(session,enabled)
    local t={enabled=enabled==true,rows={},next_sample=0};session.telemetry=t
    if not t.enabled then return t end
    local risk={}
    for _,r in ipairs(session.track.ramps or {}) do risk[r.id]=r.variant=="risk" end
    for i,e in ipairs(session.entries) do
        local traits=session.ai_config.personalities[i]
        if type(traits)~="table" then traits={} end
        t.rows[i]={racer_id=i,driver=e.driver,personality=traits.archetype or "legacy",aggression=traits.aggression,
            difficulty=session.difficulty.id,lap_count=session.track.laps,sector_times={},lap_times={},
            contacts=0,significant_impacts=0,off_track_events=0,hard_resets=0,
            shortcut_attempts=0,shortcut_successes=0,shortcut_failures=0,
            risky_jump_attempts=0,risky_jump_successes=0,boost_uses=0,time_stuck=0,last_contact=-10,incidents={}}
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
        end)
    end
    for event,counter in pairs(counters) do
        events.on(session.bus,event,function(data)
            local row=t.rows[data.driver_id];row[counter]=row[counter]+1
        end)
    end
    events.on(session.bus,"significant_collision",function(data)
        local row=t.rows[data.driver_id];local now=session.race.elapsed
        if now-row.last_contact>C.contact_cooldown then
            row.contacts=row.contacts+1;row.last_contact=now
            if (data.impact_speed or 0)>=C.significant_impact then row.significant_impacts=row.significant_impacts+1 end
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
        print(string.format("RIFF_TELEMETRY id=%d driver=%s difficulty=%s position=%d laps=%d time=%.3f best=%.3f attempts=%d passes=%d defenses=%d mistakes=%d contacts=%d impacts=%d offtrack=%d shortcuts=%d/%d jumps=%d/%d recoveries=%d resets=%d decisions=%d boosts=%d",
            i,row.driver,row.difficulty,d.position,d.laps,d.finish_time or session.race.elapsed,d.best_lap or 0,
            row.overtakes_attempted or 0,row.overtakes_completed or 0,row.defensive_actions or 0,row.mistakes or 0,
            row.contacts,row.significant_impacts,row.off_track_events,row.shortcut_successes,row.shortcut_attempts,
            row.risky_jump_successes,row.risky_jump_attempts,row.recovery_events or 0,row.hard_resets,row.decisions or 0,row.boost_uses))
        local laps={}
        for n,value in ipairs(d.lap_times) do laps[n]=string.format("%.3f",value) end
        print("RIFF_LAPS id="..i.." values="..table.concat(laps,","))
        for _,incident in ipairs(row.incidents) do
            print(string.format("RIFF_INCIDENT id=%d event=%s route=%s reason=%s lap=%d time=%.3f x=%.2f y=%.2f z=%.2f speed=%.2f node=%s state=%s ramp=%s",
                i,incident.event,incident.route or "none",incident.reason or "none",incident.lap,incident.time,
                incident.x,incident.y,incident.z,incident.speed,tostring(incident.node or "none"),incident.ai_state or "none",incident.ramp or "none"))
        end
    end
end
return M
