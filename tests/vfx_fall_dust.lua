-- The dust of the falling blocks (Sprint 3, AP-16 follow-up; game/core/environment/life.lua: Cathedral's ruin blocks, Thunderforge's rocks, Frostfire Run's shelves of ice): the dust effect (game/content/fx/dust.particlefx)
-- has ONE emitter whose sprites face along the object's +Z, so seen from the side they are edge-on lines. life.lua turns the two dust objects of a block to face the followed kart BEFORE they play (the same turn as the
-- steam puffs of game/core/environment/fx.lua). Against the REAL life.lua, the REAL hazard cycle (game/core/track/gimmicks.lua) and the REAL entries of the three tracks.
--   python3 tools/validation/run_lua.py tests/vfx_fall_dust.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end}
msg={url=function(_,id) return id end,post=function() end}
local objects={}
go={set_position=function(p,id) if type(id)=="table" then id.pos=p end end,set=function() end,set_rotation=function(q,id) if type(id)=="table" then id.rot=q end end,set_scale=function() end,set_parent=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
factory={create=function(url,pos)
    local o={url=url,x=pos.x,y=pos.y,z=pos.z,playing=false,plays=0,rot_log={}}
    objects[#objects+1]=o
    return o end}
particlefx={play=function(o) o.playing=true;o.plays=o.plays+1;o.rot_at_play=o.rot;o.rot_log[#o.rot_log+1]=o.rot end,stop=function(o) o.playing=false end,set_constant=function() end}
package.loaded["game.render.quality"]={current=function() return {prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=30,deco=1,storm=1} end}
package.loaded["game.core.preferences.runtime"]={get=function() return false end}
package.loaded["game.core.audio.presentation"]={values=function() return .3,.3,0,0 end}
package.loaded["game.core.environment.cheer"]={new=function() return {} end,reset=function() end,step=function() end,energy=function(_,e) return e end,flutter=function() return 0 end}
local life=require "game.core.environment.life"
local gimmicks=require "game.core.track.gimmicks"
local catalog=require "game.content.catalog"

local function config_for(world_module,hazard)
    local entries={}
    for _,e in ipairs(require(world_module)) do
        if e.id:find("^"..hazard) then entries[#entries+1]=e end
    end
    return entries
end
local TRACKS={
    {id="frostfire_run",life="game.worlds.metal.frostfire_run.life",hazard="ice_fall_1",block="ice_fall_1_ice"},
    {id="machine_reign",life="game.worlds.metal.machine_reign.life",hazard="rockfall_1",block="rockfall_1_rock"},
    {id="cathedral_of_ash",life="game.worlds.metal.cathedral_of_ash.life",hazard="ruin_fall_1",block="ruin_fall_1_block"},
}
local function find(list,id) for _,e in ipairs(list) do if e.id==id then return e end end end
for _,spec in ipairs(TRACKS) do
    local track=require(catalog.track(spec.id).runtime_module)
    local h;for _,x in ipairs(track.timed_hazards) do if x.id==spec.hazard then h=x end end
    local entries=config_for(spec.life,spec.hazard)
    local block=find(entries,spec.block)
    check(h and block and block.environment_animation.fall,spec.id..": "..spec.hazard.." is a falling block of the track")
    local p=block.position
    -- the kart 40 m from the block, off the +Z axis (the case where an unturned sprite is edge-on)
    local function run(kx,kz,dev_off)
        objects={}
        local off=dev_off and "0" or "1"
        sys={get_config_string=function(key,default) if key=="release.channel" then return "dev" end if key=="racing.cap_dust_face" then return off end return default end,get_engine_info=function() return {is_debug=true} end}
        package.loaded["game.core.build_info"]=nil
        local state=life.new(entries,vmath.vector4(.3,.3,.4,1),nil,{})
        local dust={}
        for _,o in ipairs(objects) do if o.url=="#fx_dust" then dust[#dust+1]=o end end
        check(#dust==2,spec.id..": two dust objects for the block ("..#dust..")")
        local session={race={paused=false},karts={{x=kx,y=0,z=kz,remix_time=0}},clock={time=0},track=track,world={music={bpm=120}}}
        local t=0
        while t<h.period*2+.5 do
            t=t+1/60
            session.clock.time=t
            life.step(state,session,1/60)
        end
        return dust
    end
    local kx,kz=p[1]+31,p[3]+26                    -- ~40 m away, within the 160 m of the dust
    local dust=run(kx,kz,false)
    local high,low=dust[1],dust[2]
    check(high.plays>=1 and low.plays>=1,spec.id..": the dust plays in two cycles (telegraph "..high.plays..", landing "..low.plays..")")
    for _,o in ipairs(dust) do
        for _,r in ipairs(o.rot_log) do
            check(r~=nil,spec.id..": turned before the play")
            close(r.ay,math.atan2(kx-p[1],kz-p[3]),1e-9,spec.id..": its +Z faces the followed kart")
        end
        check(#o.rot_log==o.plays,spec.id..": every play had its turn")
    end
    -- a kart farther than 160 m: no dust at all (as before)
    local far=run(p[1]+500,p[3],false)
    check(far[1].plays==0 and far[2].plays==0,spec.id..": a kart far away: no dust")
    -- the development switch leaves the turn out (same build A/B films), the dust still plays
    local plain=run(kx,kz,true)
    check(plain[1].plays>=1 and plain[2].plays>=1,spec.id..": without the turn the dust still plays")
    for _,o in ipairs(plain) do for _,r in ipairs(o.rot_log) do check(r==nil,spec.id..": the switch leaves the turn out") end end
    sys=nil;package.loaded["game.core.build_info"]=nil
    -- in a release build the switch is inert: turned
    local release=run(kx,kz,false)
    check(release[1].plays>=1,spec.id..": release build plays")
    for _,o in ipairs(release) do for _,r in ipairs(o.rot_log) do check(r~=nil,spec.id..": in a release build the dust is turned") end end
end

print(string.format("vfx_fall_dust PASS: %d checks",checks))
