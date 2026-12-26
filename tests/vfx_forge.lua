-- Thunderforge, the forge shows where it works (Sprint 3, AP-15): sparks where the steel head of a hammer lands (game/core/feedback/strikes.lua with the profile's `ids`, drawn through the 18-object spark pool and
-- the cue gate profile `press_strike`) and one steam puff from the stack of a steam vent when the vent's burst begins (game/core/environment/steam.lua resolves the source, game/core/environment/fx.lua plays
-- the existing one-shot dust effect). Against the REAL track data, the REAL hazard cycle (game/core/track/gimmicks.lua) and the REAL strikes / effects / fx code. Nothing here is a beat: no test below reads the
-- music clock.
--   python3 tools/validation/run_lua.py tests/vfx_forge.lua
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
-- the Defold particle API with the semantics measured in 1.14.1 (tests/fx_lifecycle.lua): a stopped effect holds nothing, a play is a new instance, a constant can only be set on a PLAYING effect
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

local item=catalog.track("machine_reign")
local raw=require(item.runtime_module)
-- an UNPREPARED copy (as the world's life is created, before the race session prepares the track): points without a heading; the hazards and landmarks are the same tables
local unprepared={id=raw.id,points={},timed_hazards=raw.timed_hazards,landmarks=raw.landmarks}
for i,p in ipairs(raw.points) do unprepared.points[i]={x=p.x,y=p.y,z=p.z,width=p.width} end
local track=raw;query.prepare(track)
local atmosphere=data.tracks.machine_reign.atmosphere
local S,V=atmosphere.strikes,atmosphere.steam
local function hazard(id) for _,h in ipairs(track.timed_hazards) do if h.id==id then return h end end end

-- 1. The data: Thunderforge has the profile, nothing names a rhythm, the hammers are steel presses and the vents are steam bursts of the track, each vent has a stack beside it, the numbers are in the intended room.
for _,id in ipairs({"iron_chorus","razorline_riot","cathedral_of_ash","default"}) do
    local a=data.tracks[id].atmosphere
    check(not (a and a.steam),id..": no steam puffs")
end
check(data.tracks.razorline_riot.atmosphere.strikes.ids==nil,"Razorline Riot's strikes still take every press (no `ids`)")
check(S.kinds[1]=="press" and #S.kinds==1 and #S.ids==2,"two hazards strike")
local list={}
for _,h in ipairs(track.timed_hazards) do if h.kind=="press" then list[#list+1]=h.id end end
check(#list==4,"Thunderforge has four presses: the two rockfalls of the Cliff Run and the two hammers ("..#list..")")
for _,id in ipairs(S.ids) do
    local h=hazard(id)
    check(h and h.kind=="press" and id:find("^hammer_"),id..": a hammer, a press of the track")
end
check(hazard("rockfall_1").kind=="press" and hazard("rockfall_2").kind=="press","the falling rocks are presses too (the reason for `ids`)")
check(S.near>=30 and S.near<=80 and S.count>=6 and S.count<=14 and S.speed>=4 and S.speed<=12 and S.up>=1 and S.up<=4 and S.height>=0 and S.height<=.4 and S.scale>=1 and S.scale<=3.5 and S.life>=1 and S.life<=2,"the strike numbers are in the intended room (Razorline's)")
check(#S.color==3 and S.color[1]>=S.color[2] and S.color[2]>=S.color[3],"warm: orange/yellow, never a red surface")
check(V.kind=="grate" and #V.hazards==2,"two vents puff")
for _,id in ipairs(V.hazards) do
    local h=hazard(id)
    check(h and h.kind=="grate" and h.cue=="steam",id..": a steam vent of the track (a slick field since Sprint 6 T04-T10)")
    local l,d=steam.stack(track,V,h)
    check(l~=nil and d<=V.within,id..": a "..V.landmark.." within "..V.within.." m of its node ("..tostring(d)..")")
end
check(V.within>=8 and V.within<=20 and V.height>=2 and V.height<=9 and V.scale>=.6 and V.scale<=2.5,"the steam numbers are in the intended room")
check(V.min_smoke>=.35 and V.min_smoke<=.5,"only the lowest quality tier (smoke share .30) leaves the puffs out; LOW (.45) and above show them all ("..tostring(V.min_smoke)..")")
check(#V.tint==4 and V.tint[4]>0 and V.tint[4]<=1 and V.tint[1]<=2.2 and V.tint[3]<=2.4,"a pale tint, in a moderate room")
check(V.tint[3]>=V.tint[1],"steam is white or cool, never warm")
check(not (atmosphere.beat or S.bpm or S.beat or V.bpm or V.beat),"the profile names no tempo and no beat")
check(not (atmosphere.motes or atmosphere.accents or atmosphere.confetti),"the other parts are not on Thunderforge (its swell is AP-18: tests/vfx_stage.lua)")

-- 2. The burst cycle: the puff comes with the first frame of the burst, once per cycle, on the same pure cycle as the jets (gimmicks.stage): the stage becomes `strike` exactly when the cycle count grows.
do
    for _,id in ipairs(V.hazards) do
        local h=hazard(id)
        close(steam.begins(h),h.period-h.strike-h.extended-h.retract,1e-12,id..": the burst begins at the end of the telegraph")
        local last,edges,strike_starts=steam.cycle(h,0),0,0
        local prev_stage
        for i=0,math.floor(4*h.period/.002) do
            local t=i*.002
            local n=steam.cycle(h,t)
            check(n>=last,id..": the count only grows")
            if n>last then
                edges=edges+1
                local stage=gimmicks.stage(h,t+.001)         -- (a hair after the edge: the two functions round the same boundary one ulp apart)
                check(stage=="strike","at the edge of the count the hazard's stage is `strike` (t="..t..", "..stage..")")
            end
            last=n
            local stage=gimmicks.stage(h,t)
            if stage=="strike" and prev_stage~="strike" and i>0 then strike_starts=strike_starts+1 end
            prev_stage=stage
        end
        check(edges==4 and strike_starts==4,id..": one edge per cycle, as many as the jets' strike stages ("..edges.." / "..strike_starts..")")
        check(steam.cycle(h,-1)==-2 or steam.cycle(h,-1)<0,id..": before the first burst: negative")
    end
end

-- 3. Resolving the source: the top of the stack that stands beside the vent; the same place before and after the session prepares the track; none on another track; the development switch leaves it out.
do
    local list=steam.puffs(track)
    check(#list==2,"two sources ("..#list..")")
    for i,e in ipairs(list) do
        local id=V.hazards[i]
        local l=steam.stack(track,V,hazard(id))
        check(e.kind=="puff" and e.hazard==id,"source "..i..": a puff of "..id)
        close(e.x,l.position.x,1e-9,"source "..i..": at the stack");close(e.z,l.position.z,1e-9,"source "..i..": at the stack")
        close(e.y,l.position.y+V.height,1e-9,"source "..i..": at the stack's top")
        check(e.scale==V.scale and e.tint==V.tint and e.min_smoke==V.min_smoke,"source "..i..": the profile's scale, tint and lowest tier")
        local p=track.points[hazard(id).node]
        check(math.sqrt((e.x-p.x)^2+(e.z-p.z)^2)<=V.within,"source "..i..": beside the vent, not a free-floating emitter")
    end
    check(#steam.puffs(unprepared)==2,"the same before the session prepares the track")
    check(#steam.puffs({id="iron_chorus",points=track.points,timed_hazards=track.timed_hazards,landmarks=track.landmarks})==0,"another track: nothing")
    check(#steam.puffs(nil)==0 and #steam.puffs({})==0,"no track: nothing")
    -- a vent without a stack beside it gets no source
    local lonely={id="machine_reign",points=track.points,timed_hazards=track.timed_hazards,landmarks={}}
    check(#steam.puffs(lonely)==0,"no stack, no puff")
    -- the development switch (racing.cap_fx_arena_off)
    local off="0"
    sys={get_config_string=function(key,default) if key=="release.channel" then return "dev" end if key=="racing.cap_fx_arena_off" then return off end return default end,get_engine_info=function() return {is_debug=true} end}
    package.loaded["game.core.build_info"]=nil
    off="steam";check(#steam.puffs(track)==0,"switch `steam`: no puffs")
    off="1";check(#steam.puffs(track)==0,"switch 1: no puffs")
    off="strikes";check(#steam.puffs(track)==2,"another part's switch changes nothing here")
    sys=nil;package.loaded["game.core.build_info"]=nil
    check(#steam.puffs(track)==2,"in a release build the switch is inert")
end

-- Nothing the player must read is covered: the puffs' stacks and the hammers' faces keep their distance from the ramps and the twin ramps' landing zones, the mouths and ends of the three shortcuts, the boost pads
-- and the pit lane (entry, exit, bays: its markers), and the two kinds of effect stay clear of each other's hazards.
do
    local features={}
    local function add(id,x,z) features[#features+1]={id=id,x=x,z=z} end
    for _,r in ipairs(track.ramps or {}) do if r.node then add(r.id,track.points[r.node].x,track.points[r.node].z) end end
    for _,sc in ipairs(track.shortcuts or {}) do
        local first,last=sc.points[1],sc.points[#sc.points]
        add(sc.id.." mouth",first.x,first.z);add(sc.id.." end",last.x,last.z)
    end
    for _,b in ipairs(track.boost_pads or {}) do add(b.id,track.points[b.node].x,track.points[b.node].z) end
    for _,m in ipairs(track.pitlane and track.pitlane.markers or {}) do add("pit "..tostring(m.id),m.x,m.z) end
    check(#features>=15,"the readable features are all listed ("..#features..")")
    local function clearance(x,z) local best,name=1e9,"";for _,f in ipairs(features) do local d=math.sqrt((x-f.x)^2+(z-f.z)^2);if d<best then best,name=d,f.id end end return best,name end
    for _,e in ipairs(steam.puffs(track)) do
        local d,name=clearance(e.x,e.z)
        check(d>=25,"the puff of "..e.hazard..": at least 25 m from "..name.." ("..string.format("%.0f",d).." m)")
    end
    for _,id in ipairs(S.ids) do
        local x,z=strikes.face(track,hazard(id))
        local d,name=clearance(x,z)
        check(d>=25,"the sparks of "..id..": at least 25 m from "..name.." ("..string.format("%.0f",d).." m)")
    end
    -- the two kinds of hazard do not share a place: the puffs' stacks are far from the hammers and the hammers far from the vents
    for _,e in ipairs(steam.puffs(track)) do
        for _,id in ipairs(S.ids) do
            local x,z=strikes.face(track,hazard(id))
            check(math.sqrt((e.x-x)^2+(e.z-z)^2)>=60,"the puff of "..e.hazard.." is far from "..id)
        end
    end
end

-- 4. The puff inside fx.lua: made once, stopped, tinted only after its play, one per burst, only near the focus kart, thinned by the smoke share, none with reduced motion, inside the shared emitter budget.
local function session_at(t,x,z) return {track=track,clock={time=t},karts={{x=x,y=0,z=z}}} end
local function playing() local n=0 for _,o in ipairs(objects) do if o.playing then n=n+1 end end return n end
local v1=hazard("steam_vent_1")
local p1=track.points[v1.node]
local function burst_time(h,n) return (h.offset or 0)+steam.begins(h)+n*h.period end        -- the race second at which burst number n begins
do
    objects,constants,refused={}, {},0
    local extras=steam.puffs(track)
    local state=fx.new({},nil,nil,extras)
    check(#objects==2 and objects[1].kind=="dust" and objects[2].kind=="dust","one dust object per source, nothing else ("..#objects..")")
    check(not objects[1].playing and not objects[2].playing and #constants==0,"made stopped, nothing tinted at creation")
    close(objects[1].y,extras[1].y,1e-9,"placed at the stack's top");close(objects[1].scale,V.scale,1e-9,"scaled")
    local plays,per_vent=0,{}
    fx.puff_log=function(id,t) plays=plays+1;per_vent[id]=(per_vent[id] or 0)+1 end
    -- run the race clock at 60 Hz across three bursts of vent 1, the kart beside it (vent 2 is 44 m away: inside the range, it puffs on its own cycle)
    local t0=burst_time(v1,0)-1
    fx.step(state,session_at(t0,p1.x,p1.z),1/60)
    check(plays==0 and objects[1].plays==0,"the first frame only looks")
    local t=t0
    local seen={}
    while t<burst_time(v1,3)+.5 do
        t=t+1/60
        fx.step(state,session_at(t,p1.x,p1.z),1/60)
        if objects[1].plays>(seen.n or 0) then seen.n=objects[1].plays;seen[#seen+1]=t end
    end
    check(objects[1].plays==4 and per_vent.steam_vent_1==4,"one puff per burst: four bursts, four puffs ("..objects[1].plays.." / "..tostring(per_vent.steam_vent_1)..")")
    for i,when in ipairs(seen) do check(math.abs(when-burst_time(v1,i-1))<=1/60+1e-9,"puff "..i.." plays on the frame the burst begins ("..when.." vs "..burst_time(v1,i-1)..")") end
    check(per_vent.steam_vent_2==objects[2].plays and objects[2].plays>=3 and objects[2].plays<=4,"the second vent puffs on its own cycle, once per burst ("..objects[2].plays..")")
    check(plays==objects[1].plays+objects[2].plays,"every puff is one play")
    check(refused==0,"a constant was never set on a stopped effect ("..refused..")")
    -- (AP-16) the dust effect has one emitter whose sprites face along the object's +Z: the object is turned to face the kart BEFORE the play, so the puff is a cloud and not an edge-on line from the side
    for i,o in ipairs(objects) do
        check(o.plays==0 or o.rot_at_play~=nil,"puff "..i..": turned before its play")
        if o.rot_at_play then close(o.rot_at_play.ay,math.atan2(p1.x-o.x,p1.z-o.z),1e-9,"puff "..i..": its +Z faces the kart") end
    end
    check(#constants==plays and constants[1].emitter=="dust_0" and constants[1].name=="tint" and constants[1].value.x==V.tint[1] and constants[1].o.playing,"each play is tinted right after, on the dust emitter ("..#constants.." for "..plays..")")
    -- far from the vents (and the stack of the second one is 44 m from the first): the kart at the start line sees nothing
    objects[1].plays,objects[2].plays,plays=0,0,0
    local state2=fx.new({},nil,nil,extras)
    local far=track.points[1]
    t=burst_time(v1,0)-1
    fx.step(state2,session_at(t,far.x,far.z),1/60)
    while t<burst_time(v1,2)+.5 do t=t+1/60;fx.step(state2,session_at(t,far.x,far.z),1/60) end
    check(plays==0,"a kart far away: no puff ("..plays..")")
    -- the quality tier: PERFORMANCE (smoke share .30) leaves the puffs out, LOW (.45), MEDIUM (.65), HIGH and ULTRA show every one of them (a random share of two sources would take both out at MEDIUM)
    -- .30 = PERFORMANCE; .39 = MEDIUM (.65) under AUTO's first pressure step, which sheds distant particles by x.6 (game/render/quality_presets.lua): a decoration puff is shed first under load
    for _,share in ipairs({0,.30,.39}) do
        local state3=fx.new({},nil,nil,extras)
        tier.smoke=share
        t=burst_time(v1,0)-1
        fx.step(state3,session_at(t,p1.x,p1.z),1/60)
        while t<burst_time(v1,2)+.5 do t=t+1/60;fx.step(state3,session_at(t,p1.x,p1.z),1/60) end
        check(plays==0,"smoke share "..share..": no puff")
    end
    for _,share in ipairs({.45,.65,1,1.25}) do
        local before=plays
        local state3=fx.new({},nil,nil,extras)
        tier.smoke=share
        t=burst_time(v1,0)-1
        fx.step(state3,session_at(t,p1.x,p1.z),1/60)
        while t<burst_time(v1,1)+.5 do t=t+1/60;fx.step(state3,session_at(t,p1.x,p1.z),1/60) end
        check(plays-before>=2,"smoke share "..share..": the puffs play (both vents are in range: "..(plays-before)..")")
    end
    tier.smoke=1
    plays=0
    -- reduced motion
    prefs["accessibility.reduced_motion"]=true
    local state4=fx.new({},nil,nil,extras)
    t=burst_time(v1,0)-1
    fx.step(state4,session_at(t,p1.x,p1.z),1/60)
    while t<burst_time(v1,2)+.5 do t=t+1/60;fx.step(state4,session_at(t,p1.x,p1.z),1/60) end
    check(plays==0,"reduced motion: no puff")
    prefs["accessibility.reduced_motion"]=nil
    -- a clock that went back (a restart) or jumped (a cut) is a new look, not a burst
    local state5=fx.new({},nil,nil,extras)
    t=burst_time(v1,1)-.5
    fx.step(state5,session_at(t,p1.x,p1.z),1/60)
    fx.step(state5,session_at(burst_time(v1,1)+.1,p1.x,p1.z),1/60)       -- a jump of .6 s over the burst: nothing
    check(plays==0,"a jump of the clock over a burst: a new look, no puff")
    local first=burst_time(v1,0)
    fx.step(state5,session_at(first-.3,p1.x,p1.z),1/60)                   -- the clock goes back (before the first burst)
    check(plays==0,"a clock that went back: no puff for the cycles it left behind")
    fx.step(state5,session_at(first-.2,p1.x,p1.z),1/60)
    check(plays==0,"and none before the burst")
    fx.step(state5,session_at(first+.02,p1.x,p1.z),1/60)
    check(plays>=1,"the first real burst of the new clock puffs")
    -- reset (a restart) clears and forgets
    fx.reset(state5)
    local alive=0;for _,puff in ipairs(state5.puffs) do if puff.url.playing then alive=alive+1 end end
    check(alive==0 and state5.puff_clock==nil,"nothing plays after a restart, and the clock is forgotten")
    check(refused==0,"still no constant on a stopped effect")
end
-- the shared budget: a puff asks for one emitter of the world's 52 and is refused when the world's own effects hold them all
do
    objects,constants,refused={}, {},0
    local extras=steam.puffs(track)
    -- 40 burning sources around the vent: more than the budget (26 effects of two emitters) can run
    local config={}
    for i=1,40 do config[i]={asset="flame-big",position={p1.x+i,p1.y or 0,p1.z},scale=1} end
    local state=fx.new(config,nil,nil,extras)
    local plays=0
    fx.puff_log=function() plays=plays+1 end
    local t=burst_time(v1,0)-1
    local s=session_at(t,p1.x,p1.z)
    for _=1,40 do t=t+.1;s.clock.time=t;fx.step(state,s,.1) end       -- let the world's own sources take their emitters
    local burning=0
    for _,o in ipairs(objects) do if o.playing and o.kind~="dust" then burning=burning+1 end end
    check(burning>=24,"the world's own sources fill the budget ("..burning..")")
    t=burst_time(v1,1)-.2
    s.clock.time=t;fx.step(state,s,.016)
    local before=plays
    for _=1,40 do t=t+1/60;s.clock.time=t;fx.step(state,s,1/60) end
    check(plays==before,"the budget is full: the puff waits for a free emitter instead of taking one over the engine's limit")
    local used=0
    for _,o in ipairs(objects) do if o.playing then used=used+(o.kind=="dust" and 1 or 2) end end
    check(used<=52,"never more than 52 emitters ("..used..")")
end
fx.puff_log=nil

-- 5. The hammers through the real effects pool: one strike per hammer cycle, only the hammers (never a rock), on the real face of the head; nothing new is created.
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
    local hammer=hazard("hammer_1")
    local rock=hazard("rockfall_1")
    local face_x,face_z=strikes.face(track,hammer)
    local land=strikes.landed(hammer)
    local s=strike_session(land-.4,face_x+8*math.sin(track.points[hammer.node].yaw),face_z+8*math.cos(track.points[hammer.node].yaw))
    local st=effects.new(18)
    local created=#objects
    effects.bind(st,{bus=events.new(),karts=s.karts,mode="solo",race=s.race,track=s.track,humans=s.humans})
    local per={}
    strikes.log=function(kind,h,what) if type(what)=="table" then per[h.id]=(per[h.id] or 0)+1 end end
    local function advance(t) s.clock.time=t;effects.step(st,s,1/60) end
    advance(land-.4);advance(land-.02)
    check(live(st)==0,"the head is still falling: no spark")
    advance(land+.01)
    check(st.strikes.strikes==1 and per.hammer_1==1,"the frame the hammer's head reaches the road: a strike of hammer_1")
    check(live(st)==S.count,"with the profile's "..S.count.." sparks ("..live(st)..")")
    -- the rock lands in its own cycle at the same race clock times: no strike
    local rock_land=strikes.landed(rock)
    local rs=strike_session(rock_land-.4,0,0)
    local rface_x,rface_z=strikes.face(track,rock)
    rs.karts[1].x,rs.karts[1].z=rface_x+6,rface_z
    local st2=effects.new(18)
    effects.bind(st2,{bus=events.new(),karts=rs.karts,mode="solo",race=rs.race,track=rs.track,humans=rs.humans})
    per={}
    local function advance2(t) rs.clock.time=t;effects.step(st2,rs,1/60) end
    advance2(rock_land-.4);advance2(rock_land-.02);advance2(rock_land+.01)
    check(st2.strikes.strikes==0 and next(per)==nil,"a falling rock throws no sparks (`ids` lists the hammers only)")
    -- over three full cycles of a hammer the count is one per cycle, nothing for the rocks
    local st3=effects.new(18)
    local s3=strike_session(land-.4,face_x+8*math.sin(track.points[hammer.node].yaw),face_z+8*math.cos(track.points[hammer.node].yaw))
    effects.bind(st3,{bus=events.new(),karts=s3.karts,mode="solo",race=s3.race,track=s3.track,humans=s3.humans})
    created=#objects          -- (the pool of 18 is made with `effects.new`; what is counted is what the strikes make while they run)
    per={}
    local t=land-.4
    while t<land+3*hammer.period+.5 do t=t+1/60;s3.clock.time=t;effects.step(st3,s3,1/60) end
    check(per.hammer_1==4,"hammer_1: one strike per cycle, four across three periods and the first landing ("..tostring(per.hammer_1)..")")
    check(per.rockfall_1==nil and per.rockfall_2==nil,"no strike for the rocks")
    check(#objects==created,"no object is created by a strike ("..(#objects-created)..")")
    strikes.log=nil
end

print(string.format("vfx_forge PASS: %d checks",checks))
