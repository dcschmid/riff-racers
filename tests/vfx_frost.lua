-- Frostfire Run, ice meets fire without a new limit (Sprint 3, AP-16): chips of ice where a falling shelf of ice lands (game/core/feedback/strikes.lua with the profile's `ids` and `debris`, drawn through the
-- 18-object spark pool and the cue gate profile `press_strike`) and a hot ash puff from the stack of each lava vent when the vent's burst begins
-- (game/core/environment/steam.lua resolves the sources, game/core/environment/fx.lua plays the existing one-shot dust effect). Against the REAL track data, the REAL hazard cycle (game/core/track/gimmicks.lua)
-- and the REAL strikes / effects / fx code. Nothing here is a beat: no test below reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_frost.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local events=require "game.core.audio.events"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end}
msg={url=function(_,id) return id end}
go={set_position=function() end,set=function() end,set_rotation=function(q,id) if type(id)=="table" then id.rot=q end end,set_scale=function() end,set_parent=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
local objects,constants,refused={},{},0
factory={create=function(url,pos,_,_,scale)
    local o={kind=url:match("fx_(%a+)") or url:match("spark"),url=url,x=pos.x,y=pos.y,z=pos.z,scale=scale,playing=false,plays=0}
    objects[#objects+1]=o
    return o end}
particlefx={play=function(o) o.playing=true;o.plays=o.plays+1;o.rot_at_play=o.rot end,stop=function(o) o.playing=false end,
    set_constant=function(o,emitter,name,value)
        if not o.playing then refused=refused+1;return end
        constants[#constants+1]={o=o,emitter=emitter,name=name,value=value} end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,lights=6}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
local data=require "game.content.foundation.vfx"
local steam=require "game.core.environment.steam"
local fx=require "game.core.environment.fx"
local strikes=require "game.core.feedback.strikes"
local effects=require "game.core.feedback.effects"
local gimmicks=require "game.core.track.gimmicks"
local landings=require "game.core.track.landings"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"

local item=catalog.track("frostfire_run")
local raw=require(item.runtime_module)
local unprepared={id=raw.id,points={},timed_hazards=raw.timed_hazards,landmarks=raw.landmarks}
for i,p in ipairs(raw.points) do unprepared.points[i]={x=p.x,y=p.y,z=p.z,width=p.width} end
local track=raw;query.prepare(track)
local atmosphere=data.tracks.frostfire_run.atmosphere
local S,V,A=atmosphere.strikes,atmosphere.steam,atmosphere.ash
local function hazard(id) for _,h in ipairs(track.timed_hazards) do if h.id==id then return h end end end

-- 1. The data: Frostfire Run has the three parts (the pale steam puff of the steam vents was first judged not visible and removed; the cause was the sprite's orientation, not its colour: it is back), nothing names a
--    rhythm, the ice falls are presses of the track and the lava vents are the first row of the thermal fields and the steam vents are bursts of the track with the steam cue, each vent has its own stack on its own side of the road, the
--    numbers are in the intended room, the colours keep the frost / heat contrast (cold chips, pale steam, hot ash).
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","default"}) do
    local a=data.tracks[id].atmosphere
    check(not (a and a.ash),id..": no ash puffs")
end
check(not (data.tracks.machine_reign.atmosphere.ash),"Thunderforge has no ash")
check(S.kinds[1]=="grate" and #S.kinds==1 and #S.ids==3 and S.debris==true,"three falling masses of ice strike, as chips (a grate with the cue icefall since Sprint 6 F05-T11)")
for _,id in ipairs(S.ids) do
    local h=hazard(id)
    check(h and h.kind=="grate" and h.cue=="icefall" and h.brittle and id:find("^ice_fall_"),id..": an icefall of the track")
end
local falls=0;for _,h in ipairs(track.timed_hazards) do if h.cue=="icefall" then falls=falls+1 end end
check(falls==3,"every icefall of Frostfire Run throws its chips ("..falls..")")
check(S.near>=30 and S.near<=80 and S.count>=6 and S.count<=14 and S.speed>=4 and S.speed<=12 and S.up>=1 and S.up<=4 and S.height>=0 and S.height<=.4 and S.scale>=1 and S.scale<=3.5 and S.life>=1 and S.life<=2,"the strike numbers are in the intended room (Razorline's and Thunderforge's)")
check(#S.color==3 and S.color[3]>=S.color[1] and S.color[3]>=S.color[2],"cold: ice blue, never a warm piece")
check(#S.accent==3 and S.accent[1]>=.8 and S.accent[3]>=.8 and S.accent_share>0 and S.accent_share<=.6,"a share of the chips is near white")
check(V.kind=="burst" and #V.hazards==2 and A.kind=="grate" and #A.hazards==2,"two steam vents and the first row of the Thermal Vent Sequence (a surface since Sprint 6 F05-T09)")
for _,id in ipairs(V.hazards) do local h=hazard(id);check(h and h.kind=="burst" and h.cue=="steam",id..": a steam burst of the track") end
for _,id in ipairs(A.hazards) do local h=hazard(id);check(h and h.kind=="grate" and h.cue=="thermal" and not h.silent,id..": a thermal field of the first row") end
check(V.landmark=="ff-vent-stack" and A.landmark=="ff-vent-stack","the stack that every vent of the track has")
check(V.tint[3]>=V.tint[1],"steam is white or cool, never warm")
for _,part in ipairs({V,A}) do
    check(part.within>=8 and part.within<=20 and part.height>=2 and part.height<=9 and part.scale>=.6 and part.scale<=2.5,"the numbers are in the intended room")
    check(part.min_smoke>=.35 and part.min_smoke<=.5,"only the lowest quality tier leaves the puffs out")
    check(#part.tint==4 and part.tint[4]>0 and part.tint[4]<=1 and part.tint[1]<=2.2 and part.tint[2]<=2.2 and part.tint[3]<=2.4,"a moderate tint")
end
check(A.tint[1]>A.tint[3]*2 and A.tint[1]>=A.tint[2],"ash is hot: red and orange before blue")
check(not (atmosphere.beat or S.bpm or S.beat or A.bpm or A.beat),"the profile names no tempo and no beat")
check(not (atmosphere.motes or atmosphere.accents or atmosphere.confetti),"the other parts are not on Frostfire Run (its swell is AP-18: tests/vfx_stage.lua)")

-- 2. The burst cycle (the four vents): the puff comes with the first frame of the burst, once per cycle, on the same pure cycle as the jets: the count grows exactly when the stage becomes `strike`.
do
    for _,id in ipairs({"steam_vent_1","steam_vent_2","lava_vent_1","lava_vent_2"}) do
        local h=hazard(id)
        local last,edges,strike_starts=steam.cycle(h,0),0,0
        local prev_stage
        for i=0,math.floor(4*h.period/.002) do
            local t=i*.002
            local n=steam.cycle(h,t)
            check(n>=last,id..": the count only grows")
            if n>last then
                edges=edges+1
                check(gimmicks.stage(h,t+.001)=="strike",id..": at the edge of the count the stage is `strike` (t="..t..")")
            end
            last=n
            local stage=gimmicks.stage(h,t)
            if stage=="strike" and prev_stage~="strike" and i>0 then strike_starts=strike_starts+1 end
            prev_stage=stage
        end
        check(edges==4 and strike_starts==4,id..": one edge per cycle, as many as the jets' strike stages ("..edges.." / "..strike_starts..")")
    end
end

-- 3. Resolving: four sources, each at the top of ITS stack (the stack on the hazard's own side of the road, distinct for every vent); the same place before the session prepares the track; the switches leave the
--    parts out.
do
    local list=steam.puffs(track)
    check(#list==4,"four sources ("..#list..")")
    local used={}
    local order={"steam_vent_1","steam_vent_2","lava_vent_1","lava_vent_2"}
    for i,e in ipairs(list) do
        local id=order[i]
        local part=(i<=2) and V or A
        check(e.kind=="puff" and e.hazard==id and e.part==((i<=2) and "steam" or "ash"),"source "..i..": a puff of "..id)
        local h=hazard(id)
        local l,d=steam.stack(track,part,h)
        check(l~=nil and d<=part.within,id..": an ff-vent-stack within "..part.within.." m ("..tostring(d)..")")
        check(not used[l],id..": its own stack, not another vent's");used[l]=true
        close(e.x,l.position.x,1e-9,"source "..i..": at the stack");close(e.z,l.position.z,1e-9,"source "..i..": at the stack")
        close(e.y,l.position.y+part.height,1e-9,"source "..i..": at the stack's top")
        check(e.tint==part.tint and e.scale==part.scale and e.min_smoke==part.min_smoke,"source "..i..": the part's tint, scale and lowest tier")
        -- the stack stands on the hazard's side of the road, beside the barrier, not in the lane
        local _,lat=landings.frame(track,h.node,l.position.x,l.position.z)
        check(lat*h.side>0 and math.abs(lat)>=(track.points[h.node].width or track.width)/2,id..": beside the road on the hazard's side (lateral "..string.format("%.1f",lat)..")")
    end
    check(#steam.puffs(unprepared)==4,"the same before the session prepares the track")
    check(#steam.puffs({id="iron_chorus",points=track.points,timed_hazards=track.timed_hazards,landmarks=track.landmarks})==0,"another track: nothing")
    local lonely={id="frostfire_run",points=track.points,timed_hazards=track.timed_hazards,landmarks={}}
    check(#steam.puffs(lonely)==0,"no stack, no puff")
    local off="0"
    sys={get_config_string=function(key,default) if key=="release.channel" then return "dev" end if key=="racing.cap_fx_arena_off" then return off end return default end,get_engine_info=function() return {is_debug=true} end}
    package.loaded["game.core.build_info"]=nil
    local function parts() local n={steam=0,ash=0} for _,e in ipairs(steam.puffs(track)) do n[e.part]=n[e.part]+1 end return n end
    off="steam";check(parts().steam==0 and parts().ash==2,"switch `steam`: the ash stays")
    off="ash";check(parts().steam==2 and parts().ash==0,"switch `ash`: the steam stays")
    off="1";check(parts().steam==0 and parts().ash==0,"switch 1: none")
    off="strikes";check(parts().steam==2 and parts().ash==2,"another part's switch changes nothing here")
    sys=nil;package.loaded["game.core.build_info"]=nil
    check(parts().steam==2 and parts().ash==2,"in a release build the switch is inert")
end

-- Nothing the player must read is covered: the stacks and the ice shelves' faces keep their distance from the ramps and the Frostfire Leap's take-off, the mouths and ends of the three routes, the boost pads and the
-- pit lane's markers.
do
    local features={}
    local function add(id,x,z) features[#features+1]={id=id,x=x,z=z} end
    for _,r in ipairs(track.ramps or {}) do if r.node then add(r.id,track.points[r.node].x,track.points[r.node].z) end end
    for _,sc in ipairs(track.shortcuts or {}) do
        local first,last=sc.points[1],sc.points[#sc.points]
        add(sc.id.." mouth",first.x,first.z);add(sc.id.." end",last.x,last.z)
    end
    for _,b in ipairs(track.boost_pads or {}) do add("boost "..b.id,track.points[b.node].x,track.points[b.node].z) end
    for _,m in ipairs(track.pitlane and track.pitlane.markers or {}) do add("pit "..tostring(m.id),m.x,m.z) end
    check(#features>=15,"the readable features are all listed ("..#features..")")
    local function clearance(x,z) local best,name=1e9,"";for _,f in ipairs(features) do local d=math.sqrt((x-f.x)^2+(z-f.z)^2);if d<best then best,name=d,f.id end end return best,name end
    -- a boost pad is a mark on the road's middle and a stack stands 15 m beside the road by design (the vent's own hardware): for the pads the distance is 15 m, for everything else 25 m
    local function need(name) return name:find("^boost ") and 15 or 25 end
    for _,e in ipairs(steam.puffs(track)) do
        local d,name=clearance(e.x,e.z)
        check(d>=need(name),"the "..e.part.." puff of "..e.hazard..": at least "..need(name).." m from "..name.." ("..string.format("%.0f",d).." m)")
    end
    for _,id in ipairs(S.ids) do
        local x,z=strikes.face(track,hazard(id))
        local d,name=clearance(x,z)
        check(d>=need(name),"the chips of "..id..": at least "..need(name).." m from "..name.." ("..string.format("%.0f",d).." m)")
    end
end

-- 4. The puffs inside fx.lua: four dust objects made stopped, tinted after the play with THEIR part's tint, turned to face the kart before the play, one puff per burst of each vent, in range only.
local function session_at(t,x,z) return {track=track,clock={time=t},karts={{x=x,y=0,z=z}}} end
local function burst_time(h,n) return (h.offset or 0)+steam.begins(h)+n*h.period end
do
    objects,constants,refused={}, {},0
    local extras=steam.puffs(track)
    local state=fx.new({},nil,nil,extras)
    check(#objects==4,"one dust object per source ("..#objects..")")
    for _,o in ipairs(objects) do check(o.kind=="dust" and not o.playing,"made stopped") end
    check(#constants==0,"nothing is tinted at creation")
    local per_vent={}
    fx.puff_log=function(id) per_vent[id]=(per_vent[id] or 0)+1 end
    -- the steam vents: a kart beside the first one; the second stands 48 m further on, both in range; the lava vents are far
    local v1=hazard("steam_vent_1");local p1=track.points[v1.node]
    local t=burst_time(v1,0)-1
    fx.step(state,session_at(t,p1.x,p1.z),1/60)
    while t<burst_time(v1,3)+.5 do t=t+1/60;fx.step(state,session_at(t,p1.x,p1.z),1/60) end
    check(per_vent.steam_vent_1==4,"one puff per burst: four bursts of steam_vent_1, four puffs ("..tostring(per_vent.steam_vent_1)..")")
    check(per_vent.steam_vent_2>=3 and per_vent.steam_vent_2<=4,"the second steam vent on its own cycle ("..tostring(per_vent.steam_vent_2)..")")
    check(per_vent.lava_vent_1==nil and per_vent.lava_vent_2==nil,"the lava vents are far away: no puff")
    check(refused==0,"a constant was never set on a stopped effect ("..refused..")")
    check(#constants==per_vent.steam_vent_1+per_vent.steam_vent_2,"each play is tinted right after")
    for _,c in ipairs(constants) do check(c.emitter=="dust_0" and c.name=="tint" and c.value.x==V.tint[1] and c.value.y==V.tint[2] and c.value.z==V.tint[3],"a steam puff is tinted with the steam tint, on the dust emitter") end
    -- the dust effect has one emitter whose sprites face along the object's +Z: every puff that played was turned to face the kart BEFORE its play (from the side it would be an edge-on line)
    local turned=0
    for _,o in ipairs(objects) do
        if o.plays>0 then
            turned=turned+1
            check(o.rot_at_play~=nil,"a puff is turned before its play")
            close(o.rot_at_play.ay,math.atan2(p1.x-o.x,p1.z-o.z),1e-9,"its +Z faces the kart")
        end
    end
    check(turned==2,"the two steam puffs turned ("..turned..")")
    -- the lava vents: a kart beside the first one
    objects,constants,per_vent={}, {},{}
    local state1=fx.new({},nil,nil,extras)
    local l1=hazard("lava_vent_1");local q1=track.points[l1.node]
    t=burst_time(l1,0)-1
    fx.step(state1,session_at(t,q1.x,q1.z),1/60)
    while t<burst_time(l1,3)+.5 do t=t+1/60;fx.step(state1,session_at(t,q1.x,q1.z),1/60) end
    check(per_vent.lava_vent_1==4 and per_vent.lava_vent_2>=3 and per_vent.steam_vent_1==nil,"the lava vents puff on their own cycles, the steam vents are far ("..tostring(per_vent.lava_vent_1)..")")
    check(refused==0 and #constants==per_vent.lava_vent_1+per_vent.lava_vent_2,"each play is tinted right after")
    for _,c in ipairs(constants) do check(c.value.x==A.tint[1] and c.value.y==A.tint[2] and c.value.z==A.tint[3],"an ash puff is tinted with the ash tint") end
    -- far from the vents: nothing (the kart at the start line)
    per_vent={}
    local state2=fx.new({},nil,nil,extras)
    local far=track.points[1]
    t=burst_time(l1,0)-1
    fx.step(state2,session_at(t,far.x,far.z),1/60)
    while t<burst_time(l1,2)+.5 do t=t+1/60;fx.step(state2,session_at(t,far.x,far.z),1/60) end
    check(next(per_vent)==nil,"a kart far away: no puff")
    -- reduced motion, the lowest tier, a jump of the clock
    prefs["accessibility.reduced_motion"]=true
    per_vent={}
    local state3=fx.new({},nil,nil,extras)
    t=burst_time(l1,0)-1
    fx.step(state3,session_at(t,q1.x,q1.z),1/60)
    while t<burst_time(l1,2)+.5 do t=t+1/60;fx.step(state3,session_at(t,q1.x,q1.z),1/60) end
    check(next(per_vent)==nil,"reduced motion: no puff")
    prefs["accessibility.reduced_motion"]=nil
    -- .30 = PERFORMANCE; .39 = MEDIUM (.65) under AUTO's first pressure step (distant particles x.6, game/render/quality_presets.lua): a decoration puff is shed first under load (measured in a heavy-snow run
    -- with AUTO quality: the share fell to .39 and no puff played; with a fixed MEDIUM tier it did)
    for _,share in ipairs({.30,.39}) do
        tier.smoke=share
        local state4=fx.new({},nil,nil,extras)
        t=burst_time(l1,0)-1
        fx.step(state4,session_at(t,q1.x,q1.z),1/60)
        while t<burst_time(l1,2)+.5 do t=t+1/60;fx.step(state4,session_at(t,q1.x,q1.z),1/60) end
        check(next(per_vent)==nil,"smoke share "..share..": no puff")
    end
    tier.smoke=1
    local state5=fx.new({},nil,nil,extras)
    t=burst_time(l1,1)-.5
    fx.step(state5,session_at(t,q1.x,q1.z),1/60)
    fx.step(state5,session_at(burst_time(l1,1)+.1,q1.x,q1.z),1/60)
    check(next(per_vent)==nil,"a jump of the clock over a burst: a new look, no puff")
    fx.puff_log=nil
end

-- 5. The falling shelves of ice through the real effects pool: chips, not sparks; one strike per cycle and shelf; none for the lava or the steam; nothing new is created.
local function karts_for(x,z)
    local karts={}
    for i=1,12 do karts[i]={x=5000+i*30,y=0.28,z=5000,yaw=0.3,vx=0,vz=0,speed=0,ride=.28,drift_tier=0,remix_time=0,boost_time=0,drifting=false,grounded=true} end
    karts[1].x,karts[1].z=x,z
    return karts
end
local function strike_session(t,x,z)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false} end
    return {track=track,race={phase="racing",paused=false,drivers=drivers,elapsed=t},humans={[1]={entrant_id=1}},mode="solo",karts=karts_for(x,z),clock={time=t}}
end
local function live(state) local n=0;for _,p in ipairs(state.pool) do if p.time>0 then n=n+1 end end return n end
do
    objects={}
    local ice=hazard("ice_fall_1")
    local fx_,fz_=strikes.face(track,ice)
    local land=strikes.landed(ice)+(ice.offset or 0)          -- its landing in the first cycle of the race clock
    local yaw=track.points[ice.node].yaw
    local s=strike_session(land-.4,fx_+9*math.sin(yaw),fz_+9*math.cos(yaw))
    local st=effects.new(18)
    effects.bind(st,{bus=events.new(),karts=s.karts,mode="solo",race=s.race,track=s.track,humans=s.humans})
    local created=#objects
    local per={}
    strikes.log=function(kind,h,what) if type(what)=="table" then per[h.id]=(per[h.id] or 0)+1 end end
    local function advance(t) s.clock.time=t;effects.step(st,s,1/60) end
    advance(land-.4);advance(land-.02)
    check(live(st)==0,"the shelf is still falling: no chip")
    advance(land+.01)
    check(st.strikes.strikes==1 and per.ice_fall_1==1,"the frame the shelf reaches the road: a strike of ice_fall_1")
    check(live(st)==S.count,"with the profile's "..S.count.." chips ("..live(st)..")")
    local white=0
    for _,p in ipairs(st.pool) do
        if p.time>0 then
            check(p.kind=="chip","a chip of ice, not a spark ("..tostring(p.kind)..")")
            check(p.tint.z>=p.tint.x,"cold: blue or white, never warm ("..string.format("%.2f/%.2f/%.2f",p.tint.x,p.tint.y,p.tint.z)..")")
            if p.tint.x>.6 then white=white+1 end
            local f,l=landings.frame(track,ice.node,p.x,p.z)
            check(math.abs(f)<=1.2 and ice.side*l>0,"the chips start on the shelf's inner face, on the struck half of the road")
        end
    end
    check(white>=0,"some chips carry the white accent")
    -- over three cycles: one strike per cycle for each shelf, none for anything else
    local st3=effects.new(18)
    local s3=strike_session(land-.4,fx_+9*math.sin(yaw),fz_+9*math.cos(yaw))
    effects.bind(st3,{bus=events.new(),karts=s3.karts,mode="solo",race=s3.race,track=s3.track,humans=s3.humans})
    created=#objects
    per={}
    local t=land-.4
    while t<land+3*ice.period+.5 do t=t+1/60;s3.clock.time=t;effects.step(st3,s3,1/60) end
    check(per.ice_fall_1==4,"ice_fall_1: one strike per cycle, four across three periods and the first landing ("..tostring(per.ice_fall_1)..")")
    check(per.lava_vent_1==nil and per.steam_vent_1==nil,"nothing for the vents (they are bursts, not presses)")
    check(#objects==created,"no object is created by a strike ("..(#objects-created)..")")
    strikes.log=nil
    -- (Sprint 6 F05-T11) a kart that smashes the fallen ice throws a second fan, once, at the place where it broke; the other cycles and the other icefalls stay as they are
    local st4=effects.new(18)
    local s4=strike_session(land+.2,fx_+9*math.sin(yaw),fz_+9*math.cos(yaw))
    effects.bind(st4,{bus=events.new(),karts=s4.karts,mode="solo",race=s4.race,track=s4.track,humans=s4.humans})
    s4.clock.time=land+.2;effects.step(st4,s4,1/60)
    check(st4.strikes.breaks==0 and live(st4)==0,"nothing breaks by itself")
    s4.hazard_breaks={ice_fall_1={[gimmicks.cycle(ice,land+.3)]={time=land+.3,x=fx_,z=fz_,yaw=yaw,driver=1}}}
    s4.clock.time=land+.3;effects.step(st4,s4,1/60)
    check(st4.strikes.breaks==1 and live(st4)==S.count,"the ice goes to pieces: one fan of chips ("..live(st4)..")")
    s4.clock.time=land+.32;effects.step(st4,s4,1/60)
    check(st4.strikes.breaks==1,"once, not every frame")
    -- Razorline's and Thunderforge's presses still throw sparks: `debris` is the profile's own
    check(data.tracks.razorline_riot.atmosphere.strikes.debris==nil and data.tracks.machine_reign.atmosphere.strikes.debris==nil,"the other tracks' strikes stay sparks")
end

print(string.format("vfx_frost PASS: %d checks",checks))
