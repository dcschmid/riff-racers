-- Into the Cathedral, monumental depth (Sprint 3, AP-14): the two parts of the track's atmosphere profile (vfx.json `tracks.cathedral_of_ash.atmosphere`: `motes`, `accents`), resolved from the real track's
-- nodes by game/core/environment/depth.lua, the extra ember sources of game/core/environment/fx.lua (the same range, density, emitter budget and stop rules as the world's own flames) and the light
-- pools of game/render/lighting.lua. Against the REAL track data and the REAL fx and lighting code. Nothing here is a beat: no test below reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_depth.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
-- the Defold API, with the semantics of tests/fx_lifecycle.lua (the embers of a stopped effect die out, a new play is a new instance)
local objects,constants={},{}
vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end,quat_rotation_y=function(a) return {a=a} end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set_parent=function() end}
local created=0
factory={create=function(url,pos,_,_,scale)
    created=created+1
    local o={kind=url:match("fx_(%a+)"),x=pos.x,y=pos.y,z=pos.z,scale=scale,playing=false,plays=0}
    objects[#objects+1]=o;return o end}
local refused=0
particlefx={play=function(o) o.playing=true;o.plays=o.plays+1 end,stop=function(o) o.playing=false end,
    set_constant=function(o,emitter,name,value)
        if not o.playing then refused=refused+1;return end          -- the engine: "Particle FX to set constant for could not be found. You need to start playing it before setting constants."
        constants[#constants+1]={o=o,emitter=emitter,name=name,value=value} end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,lights=6}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
local data=require "game.content.foundation.vfx"
local depth=require "game.core.environment.depth"
local fx=require "game.core.environment.fx"
local landings=require "game.core.track.landings"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"

local item=catalog.track("cathedral_of_ash")
local raw=require(item.runtime_module)
-- an UNPREPARED copy of the node list (as the world's life is created, before the race session prepares the track): points without a heading
local unprepared={id=raw.id,points={}}
for i,p in ipairs(raw.points) do unprepared.points[i]={x=p.x,y=p.y,z=p.z,width=p.width} end
local track=raw;query.prepare(track)
local atmosphere=data.tracks.cathedral_of_ash.atmosphere
local M,A=atmosphere.motes,atmosphere.accents

-- 1. The data: only the Cathedral has these parts; nothing names a rhythm; every number is in the intended room; every node exists; the motes stay over the road in the camera's view (low, inside
--    the road corridor, never behind a wall); the pools are cool or amber, never a red surface, and none has a music entry.
for _,id in ipairs({"iron_chorus","razorline_riot","machine_reign","frostfire_run","default"}) do
    local a=data.tracks[id].atmosphere
    check(not (a and (a.motes or a.accents)),id..": no motes, no accents")
end
check(not (M.bpm or M.beat or A.bpm or A.beat),"no tempo")
local words=0;for _,part in ipairs({M,A}) do for k in pairs(part) do if tostring(k):find("bpm") or tostring(k):find("beat") or tostring(k):find("music") then words=words+1 end end end
check(words==0,"no tempo or music key in either part")
check(#M.sources>=8 and #M.sources<=16,"a handful of ember sources ("..#M.sources..")")
check(M.scale>=1 and M.scale<=3.2 and M.tint[4]>0 and M.tint[4]<=1,"scale and tint are moderate (measured: at scale 1.2 an ember is 1 to 3 px from 60 m and not a mote, at 2.6 a few px bigger at 25 m)")
local zones={}
for _,z in ipairs({{"nave",1,23},{"north_transept",24,63},{"grand_apse",64,97},{"cloister",123,147},{"final_nave",322,388}}) do zones[#zones+1]=z end
local per_zone={}
for _,s in ipairs(M.sources) do
    local p=track.points[s.node]
    check(p~=nil,"node "..s.node.." exists")
    check(s.height>=2.5 and s.height<=8,"node "..s.node..": low enough to be in the picture (height "..s.height..")")
    check(math.abs(s.lateral)<=(p.width or track.width)/2,"node "..s.node..": over the road, inside the corridor, never behind a wall")
    for _,z in ipairs(zones) do if s.node>=z[2] and s.node<=z[3] then per_zone[z[1]]=(per_zone[z[1]] or 0)+1 end end
end
local total=0;for _,n in pairs(per_zone) do total=total+n end
check(total==#M.sources,"every source stands in one of the monumental sections (nave, north transept, apse, cloister, final nave): "..total.."/"..#M.sources)
check((per_zone.nave or 0)>=4,"the nave, where the arcade is the destination, has the most")
check(#A.pools>=3 and #A.pools<=8,"a few light pools ("..#A.pools..")")
for i,pool in ipairs(A.pools) do
    local r=pool.radius or A.radius
    local intensity=pool.intensity or A.intensity
    check(track.points[pool.node]~=nil,"pool "..i..": node exists")
    check(r>=10 and r<=22 and intensity>=1 and intensity<=2.5,"pool "..i..": radius and intensity in the room ("..r.." m, "..intensity..")")
    check(pool.music==nil and pool.pulse==nil and pool.flicker==nil,"pool "..i..": no music entry, no pulse, no flicker")
    local c=pool.color
    check(c[1]<=1 and c[2]<=1 and c[3]<=1 and c[1]>=0 and c[2]>=0 and c[3]>=0,"pool "..i..": a colour")
    check(not (c[1]>=.9 and c[2]<=.35 and c[3]<=.35),"pool "..i..": never a red surface")
    check(c[3]>=c[1] or (c[1]>=.9 and c[2]>=.6),"pool "..i..": a cool glass colour or the amber of the torches")
    check(math.abs(pool.lateral)<=(track.points[pool.node].width or track.width)/2,"pool "..i..": on the road or its verge")
end
-- no mote or pool stands near anything the player must read: the traps (rubble, gargoyles, the bell), the ramps, the mouths of the two cuts and the pit lane (entry, exit, speed zone, bays)
do
    local features={}
    local function add(id,x,z) features[#features+1]={id=id,x=x,z=z} end
    for _,h in ipairs(track.timed_hazards or {}) do add(h.id,track.points[h.node].x,track.points[h.node].z) end
    for _,r in ipairs(track.ramps or {}) do if r.node then add(r.id,track.points[r.node].x,track.points[r.node].z) end end
    for _,s in ipairs(track.shortcuts or {}) do
        local first,last=s.points[1],s.points[#s.points]
        add(s.id.." mouth",first.x,first.z);add(s.id.." end",last.x,last.z)
    end
    local markers=track.pitlane and track.pitlane.markers or {}
    for _,m in ipairs(markers) do add("pit "..tostring(m.id),m.x,m.z) end
    check(#features>=20,"the readable features are all listed ("..#features..")")
    local function clearance(x,z) local best,name=1e9,"";for _,f in ipairs(features) do local d=math.sqrt((x-f.x)^2+(z-f.z)^2);if d<best then best,name=d,f.id end end return best,name end
    for i,e in ipairs(depth.motes(track)) do
        local d,name=clearance(e.x,e.z)
        check(d>=30,"mote "..M.sources[i].node..": at least 30 m from "..name.." ("..string.format("%.0f",d).." m)")
    end
    for i,e in ipairs(depth.accents(track)) do
        local d,name=clearance(e.position[1],e.position[3])
        check(d>=20,"pool "..A.pools[i].node..": at least 20 m from "..name.." ("..string.format("%.0f",d).." m)")
    end
end
-- the apse pools stand on the side where the glazed bays are (the bays of the apse are on the left of the road, lateral < 0)
local apse_side=0
for _,l in ipairs(track.landmarks or {}) do
    if l.asset and l.asset:find("cath%-apse%-bay") then
        local best,bi=1e18,1
        for i,p in ipairs(track.points) do local d=(p.x-l.position.x)^2+(p.z-l.position.z)^2;if d<best then best,bi=d,i end end
        local _,lat=landings.frame(track,bi,l.position.x,l.position.z)
        apse_side=apse_side+(lat<0 and -1 or 1)
    end
end
for _,pool in ipairs(A.pools) do
    if pool.node>=64 and pool.node<=97 then check((pool.lateral<0 and apse_side<0) or (pool.lateral>0 and apse_side>0),"an apse pool stands on the side of the glass") end
end

-- 2. Resolving: the world position is the node, `lateral` to the right of the road, `height` above it; the same before and after the race session prepares the track; none on another track;
--    the development switch leaves a part out; the lists are empty without the profile.
do
    local list=depth.motes(track)
    check(#list==#M.sources,"one entry per source ("..#list..")")
    local worst=0
    for i,s in ipairs(M.sources) do
        local e=list[i]
        local f,lat=landings.frame(track,s.node,e.x,e.z)
        close(lat,s.lateral,1e-6,"source "..i..": lateral");close(f,0,1e-6,"source "..i..": on the node's own line across the road")
        close(e.y,(track.points[s.node].y or 0)+s.height,1e-9,"source "..i..": height above the node")
        check(e.scale==M.scale and e.tint==M.tint,"source "..i..": the profile's scale and tint")
        local u=depth.motes(unprepared)[i]
        worst=math.max(worst,math.sqrt((u.x-e.x)^2+(u.z-e.z)^2))
    end
    check(worst<.5,"the same place before the session has prepared the track (heading from the next node): at most "..string.format("%.3f",worst).." m apart")
    local pools=depth.accents(track)
    check(#pools==#A.pools,"one light pool per entry")
    for i,pool in ipairs(pools) do
        check(#pool.position==3 and pool.radius and pool.intensity and pool.priority and #pool.color==3,"pool "..i..": shaped like a track light pool (position, colour, radius, intensity, priority)")
    end
    -- another track: nothing
    local other={id="iron_chorus",points=track.points}
    check(#depth.motes(other)==0 and #depth.accents(other)==0,"another track: nothing")
    check(#depth.motes(nil)==0 and #depth.accents({})==0,"no track: nothing")
    -- the development switch (racing.cap_fx_arena_off), seen as a development build would
    local off="0"
    sys={get_config_string=function(key,default) if key=="release.channel" then return "dev" end if key=="racing.cap_fx_arena_off" then return off end return default end,get_engine_info=function() return {is_debug=true} end}
    package.loaded["game.core.build_info"]=nil
    off="motes";check(#depth.motes(track)==0 and #depth.accents(track)==#A.pools,"switch `motes`: no motes, the accents stay")
    off="accents";check(#depth.motes(track)==#M.sources and #depth.accents(track)==0,"switch `accents`: the motes stay, no accents")
    off="1";check(#depth.motes(track)==0 and #depth.accents(track)==0,"switch 1: both gone")
    off="strikes";check(#depth.motes(track)==#M.sources and #depth.accents(track)==#A.pools,"another part's switch changes nothing here")
    sys=nil;package.loaded["game.core.build_info"]=nil
    check(#depth.motes(track)==#M.sources,"in a release build the switch is inert")
end

-- 3. The extra ember sources inside fx.lua: made once, tinted once, then the world's own rules: range, density, the emitter budget, a restart, reduced motion.
local function session_at(x,z) return {karts={{x=x,y=0,z=z}}} end
local function playing(kind) local n=0 for _,o in ipairs(objects) do if o.playing and (not kind or o.kind==kind) then n=n+1 end end return n end
local function run(state,session,seconds) for _=1,math.floor(seconds/.1) do fx.step(state,session,.1) end end
do
    objects,constants,created={}, {},0
    local extras=depth.motes(track)
    local state=fx.new({},nil,nil,extras)
    check(created==#extras and #objects==#extras,"one embers object per source, nothing else ("..created..")")
    for _,o in ipairs(objects) do check(o.kind=="embers" and not o.playing,"an ember source starts stopped") end
    check(#constants==0,"nothing is tinted at creation (a constant can only be set on a playing effect: the engine warns otherwise)")
    for i,e in ipairs(extras) do close(objects[i].x,e.x,1e-9,"placed");close(objects[i].scale,M.scale,1e-9,"scaled") end
    -- range: a kart at the start sees the sources of the nave and none of the final nave
    local start=track.points[5]
    run(state,session_at(start.x,start.z),1)
    local near=playing("embers")
    check(near>=3 and near<#extras,"only the sources inside the range play ("..near.." of "..#extras..")")
    check(#constants==2*near,"each source that plays is tinted on both of its emitters, right after its play ("..#constants.." for "..near..")")
    for _,c in ipairs(constants) do check(c.o.playing and c.name=="tint" and (c.emitter=="embers_0" or c.emitter=="embers_1") and c.value.w==M.tint[4],"the tint constant of a playing ember emitter") end
    for _,o in ipairs(objects) do if o.playing then check((o.x-start.x)^2+(o.z-start.z)^2<110^2,"a playing source is inside the 110 m range") end end
    -- the density share of the quality tier thins them (fire = .3: the sources whose rank is above it stop)
    tier.fire=.3;run(state,session_at(start.x,start.z),1);check(playing("embers")<near,"a lower fire share thins the motes ("..playing("embers").." < "..near..")");tier.fire=1
    -- reduced motion: none of the extras play
    prefs["accessibility.reduced_motion"]=true
    run(state,session_at(start.x,start.z),1)
    check(playing("embers")==0,"reduced motion: no ember mote plays")
    check(refused==0,"no constant was ever set on a stopped effect (the engine would warn)")
    prefs={}
    run(state,session_at(start.x,start.z),1)
    check(playing("embers")==0,"(a source that was stopped keeps its emitters until its last ember has died: nothing restarts at once)")
    run(state,session_at(start.x,start.z),8)
    check(playing("embers")>=near-1,"and they come back when it is off, after the last ember of the stopped instance has died")
    -- a restart stops them
    fx.reset(state);check(playing("embers")==0,"a restart stops every source")
end
do
    -- the world's flames and the motes share ONE budget: 40 flames and the 15 motes around one kart never ask for more than 26 effects (52 emitters)
    objects,constants,created={}, {},0
    local life={}
    for i=1,40 do life[#life+1]={asset="flame-nave",position={track.points[5].x+(i%10)*6,0,track.points[5].z+math.floor(i/10)*6},scale=1} end
    local state=fx.new(life,nil,nil,depth.motes(track))
    local s=session_at(track.points[5].x,track.points[5].z)
    local peak=0
    for _=1,60 do fx.step(state,s,.1);local n=0;for _,o in ipairs(objects) do if o.playing then n=n+1 end end;if n>peak then peak=n end end
    -- a flame is two effects (embers and smoke), a mote one
    local effects=playing()
    check(effects*2<=52,"the playing effects never need more than the 52 emitters of the budget ("..effects.." effects)")
    check(peak*2<=52,"at no moment ("..peak..")")
    local motes=0;for _,o in ipairs(objects) do if o.playing and o.kind=="embers" and o.y>.5 then motes=motes+1 end end
end

-- 4. The real Cathedral: the sources and pools are the data; the quality tier's embers share; the track is unchanged by all of it.
do
    local before={}
    for i,p in ipairs(track.points) do before[i]=p.x*1.3+p.z*1.7+(p.y or 0)*.11 end
    depth.motes(track);depth.accents(track)
    local same=true
    for i,p in ipairs(track.points) do if math.abs(before[i]-(p.x*1.3+p.z*1.7+(p.y or 0)*.11))>1e-12 then same=false end end
    check(same,"resolving writes nothing into the track")
end

print("VFX DEPTH PASS: "..checks.." checks: only the Cathedral has the parts, no tempo, sources low and over the road inside the monumental sections, pools cool or amber and never red, resolved from the real nodes (also before the session prepares the track), the development switch, the extra embers inside fx.lua (made once, tinted once, range, density, one shared emitter budget, reduced motion, restart) and a track that nothing here changes")
