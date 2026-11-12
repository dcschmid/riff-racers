-- Development only (Sprint 6): passive event markers for bug reports and capture notes. Strictly read-only, like game/main/human_benchmark.lua:
-- it listens on the session bus (a listener only reads the payload) and polls session state; nothing here writes to a kart, an AI driver, the
-- race, a setting or a save, and it draws no random number. Output is one `RR_EV {json}` line per event and `RR_CTX {json}` snapshots, which
-- tools/dev_lib/bugreport.py collects from the engine log. Loaded only when game.app.devtools is active (development engine, racing.devtools=1).
local events=require "game.core.audio.events"
local M={}
-- Bus events that matter when reading a race back: jumps, contact, recoveries, pit work, weather and the grudge layer.
M.BUS={"jump","jump_landing","significant_collision","race_incident","recovery","boost_pad","hazard_hit","pit_release","pit_stop_done",
    "tyres_fitted","tyre_damage","weather_change","rivalry_change","rivalry_resolved","special_route_enter","special_route_complete","special_route_failed","remix_activated"}
local function round(v) return math.floor(v*1000+.5)/1000 end
local function flat(data)
    local out={}
    for k,v in pairs(data or {}) do
        local t=type(v)
        if t=="number" then out[tostring(k)]=round(v) elseif t=="string" or t=="boolean" then out[tostring(k)]=v end
    end
    return out
end
local function quote(s) return '"'..s:gsub('[%c"\\]',function(c) return string.format("\\u%04x",c:byte()) end)..'"' end
local function encode(map)
    local keys={};for k in pairs(map) do keys[#keys+1]=k end
    table.sort(keys)
    local parts={}
    for _,k in ipairs(keys) do
        local v=map[k]
        parts[#parts+1]=quote(k)..":"..(type(v)=="string" and quote(v) or tostring(v))
    end
    return "{"..table.concat(parts,",").."}"
end
M.encode=encode
local function try(fn,...) local ok,v=pcall(fn,...);if ok then return v end end
local function humans(session)
    local out={}
    for i,p in ipairs(session.participants or {}) do if p.type=="human" then out[#out+1]=i end end
    return out
end
-- What a bug report needs about the moment: track, difficulty, seed, laps, phase, the human's lap/position/speed/tyres/pit state, the weather.
function M.context(session)
    if not session then return {session="none"} end
    local c={}
    c.track=try(function() return session.track.id end) or "unknown"
    c.difficulty=try(function() return session.difficulty and session.difficulty.id end) or "unknown"
    c.seed=try(function() return session.seed or session.entries[1].seed end) or -1
    c.laps_total=try(function() return session.track.laps end) or -1
    c.phase=try(function() return session.race.phase end) or "unknown"
    c.elapsed=round(try(function() return session.race.elapsed end) or 0)
    c.weather=try(function() return session.weather.current_state end) or "none"
    c.racers=try(function() return #session.karts end) or 0
    local id=humans(session)[1]
    if id then
        local d,k,e=session.race.drivers[id],session.karts[id],session.entries and session.entries[id]
        c.driver=e and e.driver or "unknown"
        c.kart=e and e.kart or "unknown"
        c.lap=d.laps+1;c.position=d.position;c.speed=round(k.speed or 0)
        c.pit_state=try(function() return k.pit.state end) or "none"
        for key,value in pairs(flat(k.tyres)) do c["tyre_"..key]=value end
    end
    return c
end
function M.new(log,wall)
    return {log=log,wall=wall,session=nil,serial=0,markers=0,seen={}}
end
local function write(m,tag,session,payload)
    payload.w=round(m.wall())
    local now=round(try(function() return session.race.elapsed end) or 0)
    if payload.t then payload.te=now else payload.t=now end      -- an event that carries its own time keeps it; te = when it was logged
    m.log(tag.." "..encode(payload))
end
function M.event(m,session,name,data)
    local payload=flat(data);payload.event=name
    if type(data)=="table" and type(data.entry)=="table" then      -- pit_stop_done carries the stop's record
        for key,value in pairs(flat(data.entry)) do payload["entry_"..key]=value end
    end
    write(m,"RR_EV",session,payload)
end
local function attach(m,session)
    m.session=session;m.seen={}
    if session.bus then
        for _,name in ipairs(M.BUS) do
            events.on(session.bus,name,function(d) if m.session==session then M.event(m,session,name,d) end end)
        end
    end
    M.event(m,session,"session",M.context(session))
end
-- Called every frame by game.app.devtools: new session -> attach; polled transitions -> one marker each.
function M.step(m,session)
    if not session or not session.race then return end
    if m.session~=session then attach(m,session) end
    local seen=m.seen
    local phase=session.race.phase
    if seen.phase~=phase then seen.phase=phase;M.event(m,session,"phase",{phase=phase}) end
    for _,id in ipairs(humans(session)) do
        local d,k=session.race.drivers[id],session.karts[id]
        local lap=seen["lap"..id]
        if lap~=d.laps then seen["lap"..id]=d.laps;if lap then M.event(m,session,"lap",{driver_id=id,lap=d.laps,position=d.position,best=d.best_lap}) end end
        local drifting=k.drifting and true or false
        local was=seen["drift"..id]
        seen["drift"..id]=drifting
        if was~=nil and was~=drifting then M.event(m,session,drifting and "drift_start" or "drift_end",{driver_id=id,speed=k.speed}) end
        local pit=try(function() return k.pit.state end)
        if pit and seen["pit"..id]~=pit then
            if seen["pit"..id] then M.event(m,session,"pit_state",{driver_id=id,from=seen["pit"..id],to=pit}) end
            seen["pit"..id]=pit
        end
        if d.finished and not seen["finish"..id] then seen["finish"..id]=true;M.event(m,session,"finish",{driver_id=id,position=d.position,time=d.finish_time}) end
    end
    local clips=try(function() return #session.rewind.clips end)
    if clips and seen.clips~=clips then
        if seen.clips and clips>seen.clips then M.event(m,session,"rewind_highlight",{clips=clips,kind=try(function() return session.rewind.clips[clips].kind end)}) end
        seen.clips=clips
    end
end
-- Developer marker (End/Del key or the dev tool): a numbered note plus a full context line.
function M.marker(m,session,text)
    m.markers=m.markers+1
    M.event(m,session,"marker",{id=m.markers,note=text or ""})
    local ctx=M.context(session);ctx.marker=m.markers
    write(m,"RR_CTX",session,ctx)
    return m.markers
end
return M
