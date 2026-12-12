-- Sprint 3 / AP-23: the presentation of the sprint against the REAL scene of a Riff Rewind playback (game/core/rewind/playback.lua), not against a mock that happens to have every field.
-- A playback scene is a recorded copy of the karts with `race.drivers[i]={finished=false}`: no laps, no places, no go serial. The long run of AP-23 played a playback in the engine and found
-- `cheer.lua:53: attempt to compare number with nil` (d.laps): the tests of AP-12/AP-18 had given their mock drivers a `laps`, so validation was green. This module builds the scene with the
-- production code from a real race session on every track and steps the whole presentation stack on it (life.step with cheer + crowd + fx + lod, effects.bind/step with hits/strikes/jumps), with a human
-- kart that has "finished" and a track that has laps, for a few seconds of playback: nothing may raise, the swell stays 0 (a playback has no events), the race is not written.
--   python3 tools/validation/run_lua.py tests/vfx_playback.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,
    quat_rotation_z=function(a) return quat(0,a) end,quat=function() return quat(0,0) end,vector=function(t) return t end}
msg={url=function(_,id) return id end,post=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
local values={}
go={get=function(target,p) return values[tostring(target)..p] or 0 end,set=function(target,p,v) values[tostring(target)..p]=v end,
    set_position=function(p,id) if type(id)=="table" then id.pos=p end end,set_rotation=function() end,set_scale=function() end,set_parent=function() end,
    animate=function() end,cancel_animations=function() end}
go.PLAYBACK_ONCE_FORWARD,go.PLAYBACK_LOOP_FORWARD,go.PLAYBACK_LOOP_PINGPONG,go.PLAYBACK_ONCE_PINGPONG,go.PLAYBACK_LOOP_BACKWARD,go.PLAYBACK_ONCE_BACKWARD=1,2,3,4,5,6
go.EASING_LINEAR,go.EASING_INOUTSINE,go.EASING_INSINE,go.EASING_OUTSINE=1,2,3,4
factory={create=function(url,pos) return {url=url,x=pos and pos.x,y=pos and pos.y,z=pos and pos.z} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}

local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local playback=require "game.core.rewind.playback"
local effects=require "game.core.feedback.effects"
local life=require "game.core.environment.life"
local cheer=require "game.core.environment.cheer"
local depth=require "game.core.environment.depth"
local steam=require "game.core.environment.steam"
local presentation=require "game.core.audio.presentation"

local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}

local function shape(race,finished)
    -- the drivers of a playback scene: exactly the fields playback.lua writes (a field that appears later is a change of that file, and this test should be read again)
    for i,d in ipairs(race.drivers) do
        local n=0;for k in pairs(d) do n=n+1 end
        local names={};for k,v in pairs(d) do names[#names+1]=k.."="..tostring(v) end
        check(n==1 and d.finished==(i==1 and finished or false),"playback.lua gives a driver nothing but `finished` (driver "..i.." has "..table.concat(names,",")..")")
        check(d.laps==nil and d.position==nil,"a playback driver has no laps and no place")
    end
end

for _,id in ipairs(IDS) do
    local item=catalog.track(id)
    local world=catalog.world(item.world_id).config
    local track=require(item.runtime_module)
    local session=runtime.new(world,track,harness.environment(track),{difficulty="warm_up",seed=731,telemetry=true})
    manager.start(session.race)
    for _=1,60*4 do
        runtime.step(session,nil,1/60,true)
        for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    end
    local scene=playback.new(session,{{frames={{t=0},{t=1}},driver=1}})
    check(scene~=nil and scene.scene.rewind_playback==true,id..": the production code builds the playback scene")
    scene=scene.scene
    shape(scene.race)
    check(#scene.humans>=1,id..": the playback scene has a human participant (the case that raised)")
    local entries=require(WORLD[id])
    local extras=depth.motes(track)
    for _,puff in ipairs(steam.puffs(track)) do extras[#extras+1]=puff end
    local before=session.race.elapsed
    -- phase 1: the scene exactly as the production code builds it (the human driver is NOT finished, so the swell looks at his laps: the case that raised);
    -- phase 2: the human counts as finished (the case that would cheer the flag in a live race)
    for phase=1,2 do
        if phase==2 then scene.race.drivers[1].finished=true end
        local lstate=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,extras)
        local estate=effects.new(18)
        effects.bind(estate,scene)
        local raised
        for frame=1,60*6 do
            scene.clock.time=scene.clock.time+1/60
            local ok,err=pcall(function()
                life.step(lstate,scene,1/60)
                presentation.step(scene)
                effects.step(estate,scene,1/60)
            end)
            if not ok then raised=err;break end
        end
        check(raised==nil,id..": six seconds of playback (phase "..phase..") raise nothing: "..tostring(raised))
        check((scene.cheer or 0)==0,id..": a playback has no events, the swell stays 0 (phase "..phase..": "..tostring(scene.cheer)..")")
    end
    check(session.race.elapsed==before,id..": the live race was not touched by the playback")
    shape(scene.race,true)                                           -- the presentation stack added no field to a driver
    -- the swell itself still answers events in a LIVE race (the guard is only for the playback)
    local live=runtime.new(world,track,harness.environment(track),{difficulty="warm_up",seed=731})
    manager.start(live.race)
    live.race.phase="racing";live.race.go_serial=1
    local cstate=cheer.new()
    local profile_has=pcall(cheer.step,cstate,live,1/60)
    check(profile_has,id..": the live swell steps")
end
print("VFX PLAYBACK PASS: "..checks.." checks: the real playback scene of every track (drivers with no laps and no places) through life.step, presentation and effects for six seconds, no error, no swell, the live race untouched")
