-- Sprint 3 / AP-19: what the visibility LOD of the scenery costs the CPU per frame: a whole `life.step` of the REAL life data of every track (every entry, the Defold API mocked, nothing is drawn), the human kart on the start
-- grid and the other eleven karts bunched behind it, the arena quiet. Run it in two trees (the commit before AP-19 and the working tree: `git archive <commit> game tests tools/validation | tar -x -C DIR`) and compare:
-- it is Lua 5.4 (the test runner's), NOT the game's LuaJIT, so the absolute numbers are an upper bound and only the ratio of two runs on the same machine means anything. The machine's other load moves the numbers.
--   python3 tools/validation/run_lua.py tools/vfx_lod_bench.lua [FRAMES]
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local FRAMES=tonumber((ARGS or {})[1]) or 4000
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,
    quat_rotation_z=function(a) return quat(0,a) end,quat=function() return quat(0,0) end,vector=function(t) return t end}
msg={url=function(_,id) return id end,post=function() end}
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,get=function() return 0 end,set=function() end,set_position=function() end,set_rotation=function() end,
    set_scale=function() end,set_parent=function() end,animate=function() end,cancel_animations=function() end}
factory={create=function(url,pos) return {url=url} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
sys={get_config_string=function(_,default) return default end,get_engine_info=function() return {is_debug=true} end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=30,deco=1,storm=1} end}
package.loaded["game.core.preferences.runtime"]={get=function() return false end}
local life=require "game.core.environment.life"
local catalog=require "game.content.catalog"
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local function median(f) local r={};for i=1,5 do r[i]=f() end table.sort(r);return r[3] end
print(string.format("%-17s %8s %8s %12s","track","entries","classed","us per frame"))
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}) do
    local track=require(catalog.track(id).runtime_module)
    local spawn=track.points[track.spawns[1].node]
    local entries=require(WORLD[id])
    local classed=0
    for _,e in ipairs(entries) do if life.class(e.asset) and not (e.environment_animation and e.environment_animation.type=="timed") then classed=classed+1 end end
    local function session()
        local drivers={};for i=1,12 do drivers[i]={position=i,laps=0,finished=false} end
        local karts={};for i=1,12 do karts[i]={x=spawn.x+(i-1)*3,z=spawn.z-(i-1)*4,y=0,remix_time=0,grounded=true} end
        return {track=track,race={phase="racing",elapsed=30,paused=false,drivers=drivers},humans={{entrant_id=1}},karts=karts,clock={time=0},
            world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
    end
    local cost=median(function()
        local state=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,{})
        local s=session()
        for i=1,60 do s.clock.time=s.clock.time+1/60;life.step(state,s,1/60) end
        local c=os.clock()
        for i=1,FRAMES do s.clock.time=s.clock.time+1/60;life.step(state,s,1/60) end
        return (os.clock()-c)/FRAMES*1e6
    end)
    print(string.format("%-17s %8d %8d %12.1f",id,#entries,classed,cost))
end
