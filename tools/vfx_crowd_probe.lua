-- Sprint 3 / AP-17 (rewritten 2026-12-23, when the stands stopped moving as blocks): how much the start excites the crowd blocks of the five tracks, measured with the REAL life.step and the REAL crowd module (no engine, no
-- picture). Per track, for every crowd block: its distance from the first grid slot, the highest `crowd_react` in 6 s (0 = never told anything; the shader adds it to the mood of every person: game/render/crowd.vp) and when it
-- was first told.
--   python3 tools/validation/run_lua.py tools/vfx_crowd_probe.lua [section_energy]
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local ENERGY=tonumber((ARGS or {})[1]) or .5
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end}
msg={url=function(_,id) return id end,post=function() end}
go={set_position=function(p,id) if type(id)=="table" then id.pos=p end end,set=function() end,set_rotation=function() end,set_scale=function() end,set_parent=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
factory={create=function(url,pos) return {url=url} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1} end}
package.loaded["game.core.preferences.runtime"]={get=function() return false end}
local life=require "game.core.environment.life"
local catalog=require "game.content.catalog"
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local function dist(ax,az,bx,bz) return math.sqrt((ax-bx)^2+(az-bz)^2) end
print(string.format("%-17s %-26s %7s %9s %9s","track","block","d (m)","reaction","after (s)"))
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local track=require(catalog.track(id).runtime_module)
    local entries={}
    for _,e in ipairs(require(WORLD[id])) do if life.class(e.asset)=="crowd" then entries[#entries+1]=e end end
    local spawn=track.points[track.spawns[1].node]
    local state=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,{})
    local drivers={}
    for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
    local session={race={paused=false,phase="racing",elapsed=20,drivers=drivers,go_serial=1},humans={{entrant_id=1}},clock={time=0},track=track,
        karts={{x=spawn.x,z=spawn.z,y=0,remix_time=0,grounded=true}},world={environment={section_energy={chorus=ENERGY},solo_energy={}},music={bpm=148}},section="chorus"}
    for i=2,12 do session.karts[i]={x=spawn.x+i*8,z=spawn.z,y=0,remix_time=0,grounded=true} end
    local top,first,index={}, {}, {}
    for i,it in ipairs(state.objects) do index[it.model]=i end
    go.set=function(url,name,value) local i=index[url];if name=="crowd_react" and i then top[i]=math.max(top[i] or 0,value.x);first[i]=first[i] or session.clock.time end end
    for _=1,60*6 do session.clock.time=session.clock.time+1/60;life.step(state,session,1/60) end
    for i,e in ipairs(entries) do print(string.format("%-17s %-26s %7.0f %9.2f %9s",id,e.id,dist(e.position[1],e.position[3],spawn.x,spawn.z),top[i] or 0,first[i] and string.format("%.2f",first[i]) or "-")) end
end
