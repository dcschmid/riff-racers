-- Opt-in real-Bullet field validation. Does not write the player's profile.
local M={}
function M.new(session)
    local laps=tonumber(require("game.core.build_info").dev_config("racing.foundation_laps","0"))
    if laps and laps>=1 and laps<session.track.laps then session.track.laps=math.floor(laps) end
    for i,a in ipairs(session.karts) do
        for j=1,i-1 do
            local b=session.karts[j]
            assert((a.x-b.x)^2+(a.z-b.z)^2>2.6^2,"unsafe grid spacing")
        end
    end
    print("FOUNDATION_READY difficulty="..session.difficulty.id.." grid="..#session.karts.." laps="..session.track.laps)
    local trace=tonumber(require("game.core.build_info").dev_config("racing.foundation_trace","0"))
    local probe={done=false,time=0,incidents=0,trace=trace and trace>=1 and trace<=#session.karts and math.floor(trace) or nil,
        trace_start=tonumber(require("game.core.build_info").dev_config("racing.foundation_trace_start","0")) or 0,
        trace_interval=math.max(.25,tonumber(require("game.core.build_info").dev_config("racing.foundation_trace_interval",".25")) or .25)}
    require("game.core.audio.events").on(session.bus,"recovery",function(d)
        if probe.incidents>=16 then return end
        probe.incidents=probe.incidents+1
        print(string.format("FOUNDATION_RECOVERY id=%d time=%.2f reason=%s node=%s state=%s route=%s ramp=%s x=%.2f y=%.2f z=%.2f speed=%.2f airtime=%.2f surface=%s",
            d.driver_id,session.race.elapsed,d.reason,tostring(d.node),d.ai_state or "none",d.route_id or "none",d.ramp_id or "none",
            d.x,d.y,d.z,d.speed,d.airtime or 0,d.surface or "none"))
    end)
    -- How often the timed hazards (presses, lifts, flame jets) caught the field: per hazard, hits by driver. A trap that catches the same driver on every lap is a design fault.
    probe.hazard_hits={}
    require("game.core.audio.events").on(session.bus,"hazard_hit",function(d)
        local by=probe.hazard_hits[d.hazard_id] or {};probe.hazard_hits[d.hazard_id]=by
        by[d.driver_id]=(by[d.driver_id] or 0)+1
    end)
    -- Per route: who entered, completed and failed it (R02-T06: with two shortcuts the per-driver `routes=` word below names one route only), and where karts touched each other.
    probe.route_use,probe.kart_contacts={},{}
    local function use(d,key)
        local u=probe.route_use[d.route_id] or {enter=0,complete=0,failed=0,drivers={}};probe.route_use[d.route_id]=u
        u[key]=u[key]+1;u.drivers[d.driver_id]=true
    end
    require("game.core.audio.events").on(session.bus,"special_route_enter",function(d) use(d,"enter") end)
    require("game.core.audio.events").on(session.bus,"special_route_complete",function(d) use(d,"complete") end)
    require("game.core.audio.events").on(session.bus,"special_route_failed",function(d) use(d,"failed") end)
    require("game.core.audio.events").on(session.bus,"significant_collision",function(d)
        if d.kind=="barrier" or not d.other_id or d.driver_id>d.other_id then return end       -- one record per touching pair
        local k,o=session.karts[d.driver_id],session.karts[d.other_id]
        if not (k and o) then return end
        local function lane(id) local r=session.routes[id] and session.routes[id].active;return r and r.id or "road" end
        probe.kart_contacts[#probe.kart_contacts+1]={id=d.driver_id,other=d.other_id,node=(require("game.core.track.query").nearest(session.track,k.x,k.z,k.y)),impact=d.impact_speed or 0,
            lane=lane(d.driver_id),other_lane=lane(d.other_id),speed=k.speed,other_speed=o.speed,x=k.x,z=k.z,y=k.y,time=session.race.elapsed}
    end)
    require("game.core.audio.events").on(session.bus,"special_route_failed",function(d)
        if (probe.route_incidents or 0)>=16 then return end
        probe.route_incidents=(probe.route_incidents or 0)+1
        local k,ai,state=session.karts[d.driver_id],session.ai[d.driver_id],session.routes[d.driver_id]
        print(string.format("FOUNDATION_ROUTE_FAILED id=%d time=%.2f route=%s reason=%s next=%s x=%.2f y=%.2f z=%.2f speed=%.2f yaw=%.2f target_x=%.2f target_z=%.2f steer=%.2f target_speed=%.2f impact=%.1f contact=%s",
            d.driver_id,session.race.elapsed,d.route_id,d.reason,tostring(state.next),k.x,k.y,k.z,k.speed,k.yaw,
            ai.target_x or k.x,ai.target_z or k.z,ai.steer,ai.speed_target or 0,d.impact or 0,tostring(d.contact)))
    end)
    -- Weather (racing.weather_* development settings): every change of the sky and a sample every 15 s, so a native race shows what the field drove through.
    if session.weather and session.weather.enabled then
        probe.weather_changes,probe.weather_peak={},{precipitation=0,road_wetness=0,snow_amount=0,severity=0}
        require("game.core.audio.events").on(session.bus,"weather_change",function(d)
            probe.weather_changes[#probe.weather_changes+1]=d.to
            print(string.format("FOUNDATION_WEATHER_CHANGE time=%.2f progress=%.3f from=%s to=%s",session.race.elapsed,session.weather.race_progress,d.from,d.to))
        end)
        print(string.format("FOUNDATION_WEATHER_START seed=%d scenario=%s track=%s",session.weather.seed,session.weather.scenario,session.track.id))
    end
    return probe
end
local function weather_sample(probe,session)
    local w=session.weather
    if not probe.weather_peak then return end
    for _,key in ipairs({"precipitation","road_wetness","snow_amount"}) do probe.weather_peak[key]=math.max(probe.weather_peak[key],w[key]) end
    probe.weather_peak.severity=math.max(probe.weather_peak.severity,w.gameplay.severity)
    if session.race.elapsed<(probe.weather_next or 0) then return end
    probe.weather_next=session.race.elapsed+15
    print("FOUNDATION_ATMOSPHERE time="..session.race.elapsed.." "..require("game.core.weather.atmosphere").line(w.atmosphere))
    print(string.format("FOUNDATION_WEATHER_SAMPLE time=%.1f progress=%.3f state=%s target=%s cloud=%.2f precip=%.2f wet=%.2f snow=%.2f dark=%.2f grip=%.3f spray=%.2f packed=%.2f warm=%.2f",
        session.race.elapsed,w.race_progress,w.current_state,w.target_state,w.cloud_amount,w.precipitation,w.road_wetness,w.snow_amount,w.ambient_darkness,w.gameplay.grip,w.spray_intensity,w.snow_packed or 0,w.warm or 0))
end
local function trace(probe,session)
    if not probe.trace or (probe.trace_count or 0)>=120 or session.race.elapsed<math.max(probe.trace_start,probe.trace_next or 0) then return end
    probe.trace_next=session.race.elapsed+probe.trace_interval
    local id=probe.trace;local k,a=session.karts[id],session.ai[id]
    if not (a.route_candidate or a.jump_approach or k.ramp or session.routes[id].active) then return end
    probe.trace_count=(probe.trace_count or 0)+1
    print(string.format("FOUNDATION_TRACE id=%d time=%.2f node=%s x=%.2f y=%.2f z=%.2f yaw=%.2f speed=%.2f grounded=%s ramp=%s state=%s lane=%.2f target_lane=%.2f target_x=%.2f target_z=%.2f target_speed=%.2f blocked=%s reason=%s",
        id,session.race.elapsed,tostring(k.track_node),k.x,k.y,k.z,k.yaw,k.speed,tostring(k.grounded),k.ramp or "none",a.state,a.lane,a.target_lane or 0,
        a.target_x or 0,a.target_z or 0,a.speed_target or 0,tostring(a.safe_entry_blocked),a.reason))
end
-- Pit lane: a RACING AI kart must never drive onto lane-only ground. A kart whose pit machine is running
-- (game/core/pit/manager.lua) is a legal visitor - request, lane, bay, service, release - and is counted
-- apart (pit_visits); only a kart that reaches the lane while racing is an intrusion (0 expected).
-- A kart that has crossed the line is on its cool-down lap: it may follow the jump approach beside the pit exit, and in the wet the field spreads out so that
-- the first finishers drive on for ten seconds or more. Those ticks are counted apart (FOUNDATION_PIT after_finish=), not hidden.
local function pit_intrusions(probe,session)
    local track=session.track
    if not track.pitlane then return end
    local query,pitlane=require "game.core.track.query",require "game.core.track.pitlane"
    probe.pit_ticks,probe.pit_karts=probe.pit_ticks or 0,probe.pit_karts or {}
    probe.pit_visits,probe.pit_visitors=probe.pit_visits or 0,probe.pit_visitors or {}
    probe.pit_after_finish=probe.pit_after_finish or 0
    for i,k in ipairs(session.karts) do
        if session.participants[i].type=="ai" then
            local node,_,distance=query.nearest(track,k.x,k.z,k.y)
            local p=track.points[node]
            if distance>(p.width or track.width)/2+(p.shoulder or track.shoulder)+.5 and pitlane.contains(track,k.x,k.z,0) then
                local machine=k.pit
                local servicing=machine and machine.state~="RACING"
                local done=session.race.drivers[i].finished==true
                -- A lane with a `merge` marker before its exit (Thunderforge, Frostfire Run: 93 m of exit arc) hands the kart back to the race at the merge (manager.lua,
                -- PIT_MERGE -> RACING) while it is still on lane ground. After a COMPLETED stop that stretch is the way out, not an intrusion: counted apart (exit_run=).
                local leaving=false
                if not servicing and not done and session.ai[i] and (session.ai[i].pit_done or 0)>0 then
                    local merge
                    for _,m in ipairs(track.pitlane.markers or {}) do if m.kind=="merge" then merge=m.s end end
                    leaving=merge~=nil and (pitlane.progress(track,k.x,k.z) or 0)>=merge-3
                end
                if servicing then
                    probe.pit_visits=probe.pit_visits+1;probe.pit_visitors[i]=true
                elseif done then probe.pit_after_finish=probe.pit_after_finish+1
                elseif leaving then probe.pit_exit_run=(probe.pit_exit_run or 0)+1
                else probe.pit_ticks=probe.pit_ticks+1 end
                if not probe.pit_karts[i] and not servicing and not leaving then      -- the first tick of every intruder, with what the kart was doing (a weather side effect shows here)
                    local st=session.puddle_state and session.puddle_state[i] or {}
                    local a=session.ai[i] or {}
                    print(string.format("FOUNDATION_PIT_FIRST kart=%d driver=%s t=%.1f node=%s x=%.1f z=%.1f speed=%.1f drifting=%s ai_state=%s lane=%.2f lat=%.2f dist=%.1f hydro=%.2f depth=%.2f recent_hydro=%s finished=%s finish_time=%s",
                        i,tostring(session.entries[i] and session.entries[i].driver),session.race.elapsed,tostring(node),k.x,k.z,k.speed,tostring(k.drifting),tostring(a.state),a.lane or 0,a.lateral or 0,distance,st.hydro or 0,st.depth or 0,tostring(st.planing),tostring(session.race.drivers[i].finished),tostring(session.race.drivers[i].finish_time)))
                end
                probe.pit_karts[i]=true
            end
        end
    end
end
function M.check(probe,session,dt)
    if probe.done then return end
    probe.time=probe.time+dt
    if session.race.phase=="racing" then pit_intrusions(probe,session);trace(probe,session);weather_sample(probe,session) end
    if session.race.phase=="finished" then
        probe.done=true
        require("game.core.race.telemetry").report(session)
        for i,d in ipairs(session.race.drivers) do
            local s=session.scoring[i]
            assert(d.finished and d.laps==session.track.laps and d.finish_time and d.best_lap,"missing valid finish")
            print(string.format("FOUNDATION_DRIVER entrant=%d driver=%s time=%.3f lap=%.3f riff=%d recoveries=%d routes=%s",
                i,session.entries[i].driver,d.finish_time,d.best_lap,s.total,s.respawns,next(s.routes) or "none"))
        end
        local rids={};for id in pairs(probe.route_use) do rids[#rids+1]=id end;table.sort(rids)
        for _,id in ipairs(rids) do
            local u,n=probe.route_use[id],0;for _ in pairs(u.drivers) do n=n+1 end
            print(string.format("FOUNDATION_ROUTE_USE route=%s enter=%d complete=%d failed=%d drivers=%d of %d",id,u.enter,u.complete,u.failed,n,#session.karts))
        end
        for _,c in ipairs(probe.kart_contacts) do print(string.format("FOUNDATION_KART_CONTACT id=%d other=%d node=%s impact=%.1f lane=%s other_lane=%s speed=%.1f other_speed=%.1f x=%.1f y=%.2f z=%.1f t=%.1f",c.id,c.other,tostring(c.node),c.impact,c.lane,c.other_lane,c.speed,c.other_speed,c.x,c.y,c.z,c.time)) end
        local ids={};for id in pairs(probe.hazard_hits) do ids[#ids+1]=id end;table.sort(ids)
        local total,worst=0,0
        for _,id in ipairs(ids) do
            local drivers,count,most=0,0,0
            for _,n in pairs(probe.hazard_hits[id]) do drivers=drivers+1;count=count+n;most=math.max(most,n) end
            total=total+count;worst=math.max(worst,most)
            print(string.format("FOUNDATION_HAZARD id=%s hits=%d drivers=%d most_by_one_driver=%d",id,count,drivers,most))
        end
        print(string.format("FOUNDATION_HAZARDS total_hits=%d worst_repeat=%d hazards_hit=%d of %d laps=%d",total,worst,#ids,#(session.track.timed_hazards or {}),session.track.laps))
        assert(worst<=session.track.laps,"a hazard caught one driver more than once per lap")
        if session.track.pitlane then print(string.format("FOUNDATION_PIT ai_ticks_on_lane_only_ground=%d pit_visits=%d visitors=%d after_finish=%d exit_run=%d karts=%d",probe.pit_ticks or 0,probe.pit_visits or 0,(function() local n=0;for _ in pairs(probe.pit_visitors or {}) do n=n+1 end;return n end)(),probe.pit_after_finish or 0,probe.pit_exit_run or 0,(function() local n=0;for _ in pairs(probe.pit_karts or {}) do n=n+1 end;return n end)())) end
        assert(not session.track.pitlane or (probe.pit_ticks or 0)==0,"an AI kart drove onto the pit lane")
        if probe.weather_peak then
            local w,peak=session.weather,probe.weather_peak
            print(string.format("FOUNDATION_WEATHER seed=%d scenario=%s changes=%d final=%s peak_precip=%.2f peak_wet=%.2f peak_snow=%.2f peak_severity=%.2f",
                w.seed,w.scenario,#probe.weather_changes,w.current_state,peak.precipitation,peak.road_wetness,peak.snow_amount,peak.severity))
        end
        print("FOUNDATION_PASS difficulty="..session.difficulty.id.." grid="..#session.karts.." time="..session.race.elapsed)
        sys.exit(0)
    elseif probe.time>session.track.laps*130 then
        probe.done=true
        for i,d in ipairs(session.race.drivers) do
            local k,a=session.karts[i],session.ai[i]
            print(string.format("FOUNDATION_STUCK id=%d laps=%d next=%d x=%.3f y=%.3f z=%.3f speed=%.3f target=%.3f state=%s blocked=%s near=%d route=%s reason=%s",
                i,d.laps,d.next_gate,k.x,k.y,k.z,k.speed,a.speed_target or 0,a.state,tostring(a.safe_entry_blocked),a.near_count or 0,a.route and a.route.id or "none",a.reason))
        end
        print("FOUNDATION_FAIL timeout");sys.exit(1)
    end
end
return M
