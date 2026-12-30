-- Sprint 3 / AP-23: the gameplay freeze, proven by a hash. A headless 12-kart race (the production race runtime, analytic ground, seeded) is run tick by tick and, once per race second, the WHOLE session state
-- (karts, race, AI, rivalry, weather, tyres, pit lane, scoring, results, bus listeners ...) is reduced to one digest per top-level key. The same script runs in the baseline tree (the sprint's base commit) and
-- in the tree under test; identical digests second by second are the proof that no race value changed. With `vfx=1` the whole presentation stack of the sprint runs on top of the same race (effects.bind + effects.step
-- + life.step with the engine API mocked, like tests/vfx_crowd.lua): identical digests against `vfx=0` are the proof that the effects only READ the race.
--   python3 tools/validation/run_lua.py tools/vfx_freeze_hash.lua TRACK SCENARIO SECONDS [vfx=0|1] [SEED] [DIFFICULTY] [INTERVAL]
--     SCENARIO: dry | weather (the weather system with the track's own timeline, tyres and the AI's pit decisions react) | finish (to the flag, SECONDS is the limit) | wfinish (weather and to the flag)
--     DIFFICULTY: warm_up (3 laps, default) ... legendary_set (11 laps); INTERVAL: one digest every INTERVAL race seconds (default 1)
-- Output lines: FREEZE_STATIC, FREEZE_T (one per race second), FREEZE_END. Read-only: nothing is written outside the session the script creates itself.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local args=ARGS or {}
local TRACK,SCENARIO,SECONDS=args[1] or "iron_chorus",args[2] or "dry",tonumber(args[3]) or 60
local VFX=tostring(args[4] or "vfx=0")=="vfx=1"
local SEED=tonumber(args[5]) or 731
local LEVEL=args[6] or "warm_up"
local INTERVAL=tonumber(args[7]) or 1
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local events=require "game.core.audio.events"

-- the hash: FNV-1a over 64 bits (Lua 5.4 integers wrap), numbers by %.12g, keys sorted, functions skipped
local PRIME=0x100000001b3
local function mix_string(h,s) for i=1,#s do h=(h ~ s:byte(i))*PRIME end return h end
local function rank(v) return type(v)=="number" and 0 or 1 end
local function key_less(a,b) if rank(a)~=rank(b) then return rank(a)<rank(b) end return a<b end
local function digest(h,v,depth,path)
    local t=type(v)
    if t=="number" then
        if v~=v then return mix_string(h,"nan") end
        if v==math.huge then return mix_string(h,"inf") elseif v==-math.huge then return mix_string(h,"-inf") end
        return mix_string(h,string.format("%.12g",v))
    elseif t=="string" then return mix_string(mix_string(h,"s"),v)
    elseif t=="boolean" then return mix_string(h,v and "T" or "F")
    elseif t=="table" then
        if path[v] then return mix_string(h,"cycle") end
        if depth>14 then return mix_string(h,"deep") end
        path[v]=true
        local keys={}
        for k,x in pairs(v) do if (type(k)=="string" or type(k)=="number") and type(x)~="function" and type(x)~="userdata" and type(x)~="thread" then keys[#keys+1]=k end end
        table.sort(keys,key_less)
        h=mix_string(h,"{")
        for _,k in ipairs(keys) do h=digest(mix_string(h,tostring(k)),v[k],depth+1,path) end
        path[v]=nil
        return mix_string(h,"}")
    end
    return mix_string(h,t)
end
local function hex(h) return string.format("%016x",h) end
-- keys that are constants of the race (the track, the world, the options): hashed once, not every second
local STATIC={track=true,world=true,env=true,difficulty=true,entries=true,ai_config=true,profiles=true,assists=true}
-- the bus carries closures only: what can be compared is how many listeners each event has
local function bus_shape(bus)
    local shape={}
    for name,list in pairs(bus.listeners) do shape[name]=#list end
    return shape
end

local item=catalog.track(TRACK)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local options={difficulty=LEVEL,seed=SEED,telemetry=true}
if SCENARIO=="weather" or SCENARIO=="wfinish" then options.weather={seed=11} end
local TO_FLAG=SCENARIO=="finish" or SCENARIO=="wfinish"
local session=runtime.new(world,track,harness.environment(track),options)
manager.start(session.race)

-- the sprint's own presentation stack on top of the same race (only with vfx=1)
local fx_state,life_state
if VFX then
    local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
    local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
    vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,
        quat_rotation_z=function(a) return quat(0,a) end,quat=function() return quat(0,0) end}
    msg={url=function(_,id) return id end,post=function() end}
    sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
    local values={}
    go={get=function(target,p) return values[tostring(target)..p] or 0 end,set=function(target,p,v) values[tostring(target)..p]=v end,
        set_position=function(p,id) if type(id)=="table" then id.pos=p end end,set_rotation=function() end,set_scale=function() end,set_parent=function() end,
        animate=function() end,cancel_animations=function() end}
    require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
    factory={create=function(url,pos) return {url=url,x=pos and pos.x,y=pos and pos.y,z=pos and pos.z} end}
    particlefx={play=function() end,stop=function() end,set_constant=function() end}
    local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
    package.loaded["game.render.quality"]={current=function() return tier end}
    package.loaded["game.core.preferences.runtime"]={get=function() return false end}
    local effects=require "game.core.feedback.effects"
    local life=require "game.core.environment.life"
    local depth=require "game.core.environment.depth"
    local steam=require "game.core.environment.steam"
    fx_state=effects.new(18)
    effects.bind(fx_state,session)
    local extras=depth.motes(track)
    for _,puff in ipairs(steam.puffs(track)) do extras[#extras+1]=puff end
    life_state=life.new(session.world.environment.life or {},vmath.vector4(.3,.3,.4,1),nil,extras)
    FREEZE_STEP=function(dt) effects.step(fx_state,session,dt);life.step(life_state,session,dt) end
end

-- what the race did, counted from the bus (the same wrapper in every run)
local counts={}
local emit=events.emit
events.emit=function(bus,name,data) counts[name]=(counts[name] or 0)+1;return emit(bus,name,data) end

local static=0xcbf29ce484222325
for _,key in ipairs({"track","world","env","difficulty","entries","ai_config","profiles","assists"}) do static=digest(mix_string(static,key),session[key],0,{}) end
print(string.format("FREEZE_STATIC track=%s scenario=%s vfx=%s seed=%d digest=%s",TRACK,SCENARIO,tostring(VFX),SEED,hex(static)))

local function names()
    local keys={}
    for k,v in pairs(session) do if not STATIC[k] and k~="bus" and type(v)~="function" and type(k)=="string" then keys[#keys+1]=k end end
    table.sort(keys)
    return keys
end
local last_second=-1
local ticks=0
local limit_ticks=(SECONDS+30)*60
local finished_at
local function sample()
    local all=0xcbf29ce484222325
    local parts={}
    for _,key in ipairs(names()) do
        local h=digest(mix_string(0xcbf29ce484222325,key),session[key],0,{})
        parts[#parts+1]=key.."="..hex(h)
        all=mix_string(all,key..hex(h))
    end
    local bus=digest(0xcbf29ce484222325,bus_shape(session.bus),0,{})
    parts[#parts+1]="bus="..hex(bus);all=mix_string(all,hex(bus))
    print(string.format("FREEZE_T t=%d all=%s %s",math.floor(session.race.elapsed),hex(all),table.concat(parts," ")))
end
while ticks<limit_ticks do
    runtime.step(session,nil,1/60,true)
    for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    if FREEZE_STEP then FREEZE_STEP(1/60) end
    ticks=ticks+1
    local second=math.floor(session.race.elapsed/INTERVAL)*INTERVAL
    if second~=last_second and session.race.phase~="countdown" then last_second=second;sample() end
    if TO_FLAG then
        if session.race.phase=="finished" then finished_at=finished_at or session.race.elapsed;if session.race.elapsed>finished_at+3 then break end end
        if session.race.elapsed>=SECONDS then break end
    elseif session.race.elapsed>=SECONDS then break end
end
sample()
local race=session.race
local laps,done=0,0
for _,d in ipairs(race.drivers) do laps=laps+d.laps;if d.finished then done=done+1 end end
local pits=0
for _ in pairs(session.pit_log or {}) do pits=pits+1 end
local names_sorted={};for name in pairs(counts) do names_sorted[#names_sorted+1]=name end
table.sort(names_sorted)
local list={};for _,name in ipairs(names_sorted) do list[#list+1]=name.."="..counts[name] end
print(string.format("FREEZE_END track=%s scenario=%s vfx=%s phase=%s elapsed=%.2f racers=%d laps=%d finished=%d pit_log=%d ticks=%d bus={%s}",TRACK,SCENARIO,tostring(VFX),race.phase,race.elapsed,#session.karts,laps,done,pits,ticks,table.concat(list,",")))
