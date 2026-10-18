-- Development only (racing.record_pace=1 in a dev build; dev_config returns the default everywhere else): records how a human entrant drove
-- a race and prints ONE compact JSON line (RIFF_HUMAN) when that entrant finishes. tools/validation/human_vs_ai.py compares the line with the
-- AI reference (the "ghost") lap by lap and segment by segment. The data is evidence for tuning; nothing in the game reads it back, so it can
-- never become a rubber band or an adaptive difficulty. Counts only events the human caused; no per-frame allocation after the first tick.
local events=require "game.core.audio.events"
local segments=require "game.core.race.segments"
local M={}
local function new_state() return {drift_boost={0,0,0},pads=0,remix=0,walls=0,hard_walls=0,resets=0,route_laps={},ticks=0,speed=0,boost=0,drift=0,max_speed=0,reported=false} end
function M.new() return {session=nil,stats={}} end
local function attach(b,session)
    b.session=session;b.stats={}
    for i,p in ipairs(session.participants or {}) do if p.type=="human" then b.stats[i]=new_state() end end
    local function mine(data) return b.stats[data.driver_id] end
    events.on(session.bus,"drift_boost",function(d) local s=mine(d);if s then s.drift_boost[d.tier]=s.drift_boost[d.tier]+1 end end)
    events.on(session.bus,"boost_pad",function(d) local s=mine(d);if s then s.pads=s.pads+1 end end)
    events.on(session.bus,"remix_activated",function(d) local s=mine(d);if s then s.remix=s.remix+1 end end)
    events.on(session.bus,"recovery",function(d) local s=mine(d);if s then s.resets=s.resets+1 end end)
    events.on(session.bus,"wall_contact",function(d)
        local s=mine(d);if s and (d.impact_speed or 0)>=2 then s.walls=s.walls+1;if d.impact_speed>=8 then s.hard_walls=s.hard_walls+1 end end
    end)
    events.on(session.bus,"special_route_enter",function(d) local s=mine(d);if s then s.route_laps[session.race.drivers[d.driver_id].laps+1]=true end end)
end
local function num(v) return string.format("%.3f",v):gsub("0+$",""):gsub("%.$","") end
local function list(values) local out={};for i,v in ipairs(values) do out[i]=num(v) end;return "["..table.concat(out,",").."]" end
local function report(session,i,s)
    local race,d,k=session.race,session.race.drivers[i],session.karts[i]
    local gates=#session.track.checkpoints          -- crossings per lap: the race starts behind gate 1, which is crossed again to finish each lap
    local incident={}
    local routes=0;for _ in pairs(s.route_laps) do routes=routes+1 end
    local flying,n={},0
    for lap=2,#d.lap_times do flying[#flying+1]=d.lap_times[lap] end
    local mean=0;for _,v in ipairs(flying) do mean=mean+v end;mean=#flying>0 and mean/#flying or (d.lap_times[1] or 0)
    local entry=session.entries[i]
    print(string.format('RIFF_HUMAN {"v":1,"track":"%s","difficulty":"%s","seed":%s,"laps":%d,"driver":"%s","kart":"%s","position":%d,"finish":%s,"best":%s,"mean_flying":%s,"lap_times":%s,"segments":%s,"drift_boosts":[%d,%d,%d],"pads":%d,"remix":%d,"route_laps":%d,"walls":%d,"hard_walls":%d,"resets":%d,"boost_share":%s,"drift_share":%s,"mean_speed":%s,"max_speed":%s}',
        session.track.id or "?",session.difficulty and session.difficulty.id or "?",tostring(session.seed or (session.entries[1] and session.entries[1].seed) or 0),d.laps,
        entry.driver,entry.kart,d.position,num(d.finish_time or race.elapsed),num(d.best_lap or 0),num(mean),list(d.lap_times),list(segments.mean(d,gates,8)),
        s.drift_boost[1],s.drift_boost[2],s.drift_boost[3],s.pads,s.remix,routes,s.walls,s.hard_walls,s.resets,
        num(s.boost/math.max(1,s.ticks)),num(s.drift/math.max(1,s.ticks)),num(s.speed/math.max(1,s.ticks)),num(s.max_speed)))
end
function M.check(b,session,dt)
    if b.session~=session then attach(b,session) end
    if session.race.phase~="racing" and session.race.phase~="finished" then return end
    for i,s in pairs(b.stats) do
        local d,k=session.race.drivers[i],session.karts[i]
        if not d.finished then
            s.ticks=s.ticks+1;s.speed=s.speed+k.speed;s.max_speed=math.max(s.max_speed,k.speed)
            if k.boost_time>0 then s.boost=s.boost+1 end
            if k.drifting then s.drift=s.drift+1 end
        elseif not s.reported then s.reported=true;report(session,i,s) end
    end
end
return M
