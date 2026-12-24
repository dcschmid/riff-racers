-- Razorline Riot controlled intensity (Sprint 3, AP-13): the sparks where a press ram lands (game/core/feedback/strikes.lua, drawn by game/core/feedback/effects.lua through the 18-object spark pool and
-- the cue gate profile `press_strike`) and the riot's swell on GO / last lap / flag / a landing on the Catwalk Cut (game/core/environment/cheer.lua with the track's own, smaller numbers), against the REAL
-- sources: the real track data, the real hazard cycle (game/core/track/gimmicks.lua), the real race runtime with twelve karts. Nothing here is a beat: no test below reads the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_razor.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local events=require "game.core.audio.events"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end}
msg={url=function(_,id) return id end}
local calls={create=0,tint={},pos={}}
go={set_position=function(p,id) calls.pos[id]=p end,set=function(id,name,value) if name=="tint" then calls.tint[id]=value end end,set_rotation=function() end,set_scale=function() end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
local objects=0
factory={create=function() calls.create=calls.create+1;objects=objects+1;return "go"..objects end}
local tier={sparks=1,smoke=1,particles=1,fire=1,rain=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
local data=require "game.content.foundation.vfx"
local strikes=require "game.core.feedback.strikes"
local cheer=require "game.core.environment.cheer"
local presentation=require "game.core.audio.presentation"
local effects=require "game.core.feedback.effects"
local gimmicks=require "game.core.track.gimmicks"
local landings=require "game.core.track.landings"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"

local item=catalog.track("razorline_riot")
local track=require(item.runtime_module);query.prepare(track)
local atmosphere=data.tracks.razorline_riot.atmosphere
local S,C=atmosphere.strikes,atmosphere.cheer
local IRON=data.tracks.iron_chorus.atmosphere.cheer

-- 1. The data: Razorline Riot has a profile, none of it names a rhythm, every number is in the intended room, the gate profile exists and is a gated polled source.
for _,id in ipairs({"iron_chorus","cathedral_of_ash","default"}) do check(data.tracks[id].atmosphere==nil or data.tracks[id].atmosphere.strikes==nil,id..": no press strikes") end
-- (AP-15) Thunderforge asks for strikes too, but only for its two steel hammers (`ids`: tests/vfx_forge.lua); the falling rocks of its Cliff Run are presses and throw nothing
check(data.tracks.machine_reign.atmosphere.strikes.ids~=nil,"machine_reign: the strikes name their hazards")
check(data.tracks.frostfire_run.atmosphere.strikes.ids~=nil,"frostfire_run (AP-16): the strikes name their hazards")
local presses={}
for _,h in ipairs(track.timed_hazards) do if h.kind=="press" then presses[#presses+1]=h end end
check(#presses==6,"the Core Pit has six presses ("..#presses..")")
check(S.kinds[1]=="press" and #S.kinds==1,"only presses strike")
check(S.near>=30 and S.near<=80 and S.count>=6 and S.count<=14 and S.speed>=4 and S.speed<=12 and S.up>=1 and S.up<=4 and S.height>=0 and S.height<=.4,"the strike numbers are in the intended room")
check(S.scale>=1 and S.scale<=3.5 and S.life>=1 and S.life<=2,"bigger and longer than a contact spark, in a moderate room (measured: at contact size the strike was not visible beyond 25 m)")
check(#S.color==3 and S.color[1]>=S.color[2] and S.color[2]>=S.color[3],"warm: orange/yellow, never a red surface")
check(C.go>0 and C.final_lap>0 and C.finish>C.final_lap and C.route_landing>=C.go,"the landing on the Catwalk Cut and the flag are the big moments, the last lap the smallest")
for _,key in ipairs({"go","final_lap","finish","cap"}) do check(C[key]<=IRON[key],"controlled: the "..key.." number is not above Iron Chorus ("..C[key].." / "..IRON[key]..")") end
-- the flame pylons are this track's main show, so their gain is higher per unit of swell: what counts is the strongest flare a swell can cause
local function strongest(cfg) return math.max(cfg.go,cfg.final_lap,cfg.finish,cfg.route_landing or 0)*cfg.flame end
check(strongest(C)<=strongest(IRON),"controlled: the strongest flare of the flame pylons is not above Iron Chorus's ("..string.format("%.2f / %.2f",strongest(C),strongest(IRON))..")")
check(C.energy>0 and C.energy<=.6,"only a share of the swell lifts the music energy that the red neon and the light pools read ("..C.energy..")")
check(C.cap>=1.1 and C.cap<=1.4 and C.attack>1 and C.decay>.5 and C.decay<5 and C.calm>0 and C.calm<1,"cap, rise, fall and calm factor are sane")
check(C.flame>0 and C.flame<=.8 and C.crowd==nil,"the flame flare is moderate; the riot terraces answer by groups since AP-17 (tests/vfx_crowd.lua)")
check(not (atmosphere.beat or C.bpm or C.beat or S.bpm or S.beat),"the profile names no tempo and no beat")
check(atmosphere.confetti==nil,"no confetti on Razorline Riot")
local gate_profile=data.profiles.press_strike
check(gate_profile and gate_profile.source.type=="polled" and gate_profile.priority=="signal" and gate_profile.max_active>=2 and gate_profile.quality=="sparks" and gate_profile.reduced==nil,"the cue gate profile of the strikes: a polled signal, limited, thinned by the spark tier, calm with reduced flashing")

-- 2. The cycle: one strike per hazard cycle, found exactly where the ram reaches the road (the end of the strike stage), and never before the footprint is solid.
do
    local dt=1/120
    local total=0
    for _,h in ipairs(presses) do
        local prev=strikes.cycle(h,0)
        local found,last_t={}, nil
        for i=1,math.floor(60/dt) do
            local t=i*dt
            local n=strikes.cycle(h,t)
            if n~=prev then
                check(n==prev+1,h.id..": one strike at a time")
                local stage,u=gimmicks.stage(h,t)
                local before=gimmicks.stage(h,t-dt)
                -- (the two functions find the same boundary; at the very sample that crosses it the float rounding of `%` may still say "strike" with its progress at 1)
                local arrived=stage=="extended" and u<=dt/h.extended+1e-9 or stage=="strike" and u>1-1e-6
                check(before=="strike" and arrived,h.id..": the strike is found in the frame in which the ram arrives ("..before.." -> "..stage.." "..u..")")
                check(gimmicks.extent(h,t)==h.reach,h.id..": the footprint is solid when the sparks fly (never before)")
                found[#found+1]=t
                last_t=t
            end
            prev=n
        end
        local expected=0
        local first=((h.offset or 0)+strikes.landed(h))%h.period       -- the first landing after the clock starts (a press whose offset is half a cycle lands early in the race too)
        if first<=60 then expected=math.floor((60-first)/h.period)+1 end
        check(#found==expected,h.id..": "..expected.." strikes in 60 s ("..#found..")")
        close(found[1]-first,0,dt+1e-9,h.id..": the first strike at its authored time")
        total=total+#found
    end
    check(total>=6*13,"all six presses strike about every 4.09 s ("..total..")")
end

-- 3. Where the sparks start: on the ram's inner face (the struck half of the road), at road level, never over the open lane.
do
    for _,h in ipairs(presses) do
        local x,z,y,sin,cos=strikes.face(track,h)
        local forward,lateral=landings.frame(track,h.node,x,z)
        local p=track.points[h.node]
        local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
        close(forward,0,1e-6,h.id..": on the hazard's own line across the road")
        close(h.side*lateral,wall-h.reach,1e-6,h.id..": on the ram's inner face")
        check(h.side*lateral>0,h.id..": on the struck half, past the middle of the road")
        close(sin,math.sin(p.yaw),1e-9,h.id..": the unit vector runs along the road");close(cos,math.cos(p.yaw),1e-9,h.id)
        close(y,p.y or 0,1e-9,h.id..": at the road's height")
    end
end

-- 4. The step against the real effects pool: first sight silent, once per cycle, only near a human kart, thinned by quality and reduced flashing, silent when paused / in a playback / without a profile, a human's
--    own sparks are never taken, no object is created.
local function karts_for(x,z)
    local karts={}
    for i=1,12 do karts[i]={x=5000+i*30,y=0.28,z=5000,yaw=0.3,vx=0,vz=0,speed=0,ride=.28,drift_tier=0,remix_time=0,boost_time=0,drifting=false,grounded=true} end
    karts[1].x,karts[1].z=x,z
    return karts
end
local function session_at(t,x,z,over)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false} end
    local s={track=track,race={phase="racing",paused=false,drivers=drivers,elapsed=t},humans={[1]={entrant_id=1}},mode="solo",karts=karts_for(x,z),clock={time=t}}
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
local function live(state) local n=0;for _,p in ipairs(state.pool) do if p.time>0 then n=n+1 end end return n end
local function live_rank(state,rank) local n=0;for _,p in ipairs(state.pool) do if p.time>0 and p.rank==rank then n=n+1 end end return n end
local a1=presses[1]
check(a1.id=="core_press_a1" and (a1.offset or 0)==0,"the first press is core_press_a1 at offset 0")
local fx,fz=strikes.face(track,a1)
local land_a1=strikes.landed(a1)
local function fresh(x,z,t0)
    local s=session_at(t0 or land_a1-.4,x,z)
    local st=effects.new(18)
    effects.bind(st,{bus=events.new(),karts=s.karts,mode="solo",race=s.race,track=s.track,humans=s.humans})
    return st,s
end
local function advance(st,s,t,dt)
    dt=dt or 1/60
    s.clock.time=t
    effects.step(st,s,dt)
end
do
    local made=calls.create
    -- near the press (10 m from the face): the first frame only looks, the strike comes with its frame, once
    local st,s=fresh(fx+10*math.sin(track.points[a1.node].yaw),fz+10*math.cos(track.points[a1.node].yaw))
    local per={}
    strikes.log=function(kind,h,what) if type(what)=="table" then per[h.id]=(per[h.id] or 0)+1 end end
    advance(st,s,land_a1-.4)
    check(live(st)==0 and st.strikes.strikes==0,"the first frame of a race only looks")
    advance(st,s,land_a1-.02)
    check(live(st)==0,"the ram is still falling: no spark")
    advance(st,s,land_a1+.01)
    check(st.strikes.strikes==1,"the frame the ram reaches the road: a strike")
    check(live(st)==S.count,"with the profile's "..S.count.." sparks ("..live(st)..")")
    check(live_rank(st,2)==S.count,"at rank 2 (a human kart within 25 m)")
    -- direction and start: along the road, half each way, on the inner face
    local p0=track.points[a1.node]
    local fwd,back=0,0
    local cone=math.sin(.9)+1e-6
    local starts_ok,cone_ok=true,true
    for _,p in ipairs(st.pool) do
        if p.time>0 then
            local along=p.vx*math.sin(p0.yaw)+p.vz*math.cos(p0.yaw)
            local across=p.vx*math.cos(p0.yaw)-p.vz*math.sin(p0.yaw)
            if along>0 then fwd=fwd+1 else back=back+1 end
            if math.abs(across)>math.sqrt(p.vx*p.vx+p.vz*p.vz)*cone then cone_ok=false end
            local f,l=landings.frame(track,a1.node,p.x,p.z)
            if math.abs(f)>1.2 or math.abs(a1.side*l-(((p0.width or track.width)/2+(p0.shoulder or track.shoulder)-.25)-a1.reach))>.9 then starts_ok=false end
            check(p.rank==2 and p.kind=="spark" and p.streak,"a hot spark of the pool")
        end
    end
    check(fwd==S.count/2 and back==S.count/2,"half of them fly ahead, half behind ("..fwd.." / "..back..")")
    local size_ok,life_ok=true,true
    for _,p in ipairs(st.pool) do
        if p.time>0 then
            if p.size<data.sparks.size[1]*S.scale-1e-9 or p.size>data.sparks.size[2]*S.scale+1e-9 then size_ok=false end
            if p.life<data.sparks.life[1]*.7*S.life-1e-9 or p.life>data.sparks.life[2]*S.life+1e-9 then life_ok=false end
        end
    end
    check(size_ok,"each spark is the profile's scale times a contact spark")
    check(life_ok,"and lives the profile's life times as long")
    check(cone_ok,"inside the burst's cone about the road axis: none is thrown across the road")
    check(starts_ok,"they start at the ram's inner face")
    -- the same cycle: nothing more
    advance(st,s,land_a1+.05);advance(st,s,land_a1+.5)
    check(st.strikes.strikes==1,"one strike per cycle")
    -- the cycle after
    local clock=land_a1+.5
    while clock<land_a1+a1.period+.01 do clock=clock+1/60;advance(st,s,clock) end
    strikes.log=nil
    check(per.core_press_a1==2,"and the next cycle strikes again: core_press_a1 twice in all ("..tostring(per.core_press_a1)..")")
    check(st.strikes.strikes>=2,"(the neighbouring presses of the row, near the same human kart, struck too: "..st.strikes.strikes..")")
    check(calls.create==made+18,"no object was created besides the pool's 18 ("..calls.create-made..")")
    check(live(st)<=18,"the pool never holds more than 18")
end
-- far from every human kart: nothing; and the refusal is counted
do
    local st,s=fresh(fx+120,fz)
    advance(st,s,land_a1-.4);advance(st,s,land_a1+.01)
    check(st.strikes.strikes==0 and live(st)==0 and st.strikes.refused.far==1,"a press 120 m from the human kart asks for nothing (far counted)")
    -- rank 1: beyond 25 m, inside the reach
    local yaw=track.points[a1.node].yaw
    local st1,s1=fresh(fx+45*math.sin(yaw),fz+45*math.cos(yaw))
    advance(st1,s1,land_a1-.4);advance(st1,s1,land_a1+.01)
    check(live_rank(st1,1)==S.count and st1.strikes.strikes==1,"45 m away: rank 1 ("..live_rank(st1,1)..")")
    -- a human's own sparks are never taken by a strike, rank 1 or 2
    for _,kartpos in ipairs({{10,0},{45,0}}) do
        local stp,sp=fresh(fx+kartpos[1]*math.sin(yaw),fz+kartpos[1]*math.cos(yaw))
        advance(stp,sp,land_a1-.4)
        for _=1,18 do effects.burst(stp,{x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=1,color={1,.8,.4},kind="collision_wall",metal=false,rank=3}) end
        check(live_rank(stp,3)==18,"the pool is full of the player's own sparks")
        advance(stp,sp,land_a1+.01)
        check(live_rank(stp,3)==18 and live(stp)==18,"a strike finds nothing to take: the player's sparks stay ("..live_rank(stp,3)..")")
        check(stp.strikes.strikes==1,"(the strike was asked for, the pool had no room)")
    end
end
-- quality and reduced flashing
do
    local yaw=track.points[a1.node].yaw
    local px,pz=fx+10*math.sin(yaw),fz+10*math.cos(yaw)
    tier.sparks=.5
    local st,s=fresh(px,pz);advance(st,s,land_a1-.4);advance(st,s,land_a1+.01)
    check(live(st)==2*math.floor(S.count/2*.5+.5),"spark tier .5: about half the sparks ("..live(st)..")")
    tier.sparks=1
    local st0,s0=fresh(px,pz);advance(st0,s0,land_a1-.4);advance(st0,s0,land_a1+.01)
    prefs["accessibility.reduced_flashing"]=true
    local st2,s2=fresh(px,pz);advance(st2,s2,land_a1-.4);advance(st2,s2,land_a1+.01)
    check(live(st2)==live(st0),"reduced flashing (AP-20): the strike is a hazard's own feedback, a signal: its sparks are NOT thinned ("..live(st2).." against "..live(st0)..")")
    prefs={}
    tier.sparks=0
    local st3,s3=fresh(px,pz);advance(st3,s3,land_a1-.4);advance(st3,s3,land_a1+.01)
    check(live(st3)==0,"spark tier 0 (off): none")
    tier.sparks=1
end
-- paused, a playback, a track without the profile, a restart, a clock that jumps
do
    local yaw=track.points[a1.node].yaw
    local px,pz=fx+10*math.sin(yaw),fz+10*math.cos(yaw)
    local st,s=fresh(px,pz);advance(st,s,land_a1-.4);advance(st,s,land_a1-.02)
    s.race.paused=true
    for _=1,120 do advance(st,s,land_a1-.02) end             -- the race clock stands while the race is paused
    check(live(st)==0 and st.strikes.strikes==0,"paused: nothing, and the cycle stands with the clock")
    s.race.paused=false;advance(st,s,land_a1+.01)
    check(st.strikes.strikes==1 and live(st)==S.count,"the strike comes when the unpaused clock reaches the ram's arrival, neither lost nor doubled")
    local stb,sb=fresh(px,pz);advance(stb,sb,land_a1-.4);sb.rewind_playback=true;advance(stb,sb,land_a1+.01)
    check(live(stb)==0,"a Riff Rewind playback: none")
    local other={}
    for k,v in pairs(track) do other[k]=v end
    other.id="cathedral_of_ash"
    local sc=session_at(land_a1-.4,px,pz,{track=other})
    local stc=effects.new(18);effects.bind(stc,{bus=events.new(),karts=sc.karts,mode="solo",race=sc.race,track=sc.track,humans=sc.humans})
    advance(stc,sc,land_a1-.4);advance(stc,sc,land_a1+.01)
    check(live(stc)==0 and stc.strikes.strikes==0,"a track without the profile: none")
    -- the clock jumps back or far ahead (a restart, a cut, a hitch): a new look, not a strike
    local stj,sj=fresh(px,pz);advance(stj,sj,land_a1-.4)
    advance(stj,sj,land_a1+.01);check(stj.strikes.strikes==1,"(a strike)")
    advance(stj,sj,5);advance(stj,sj,land_a1+.01)
    check(stj.strikes.strikes==1,"the clock went back: the same cycle is not struck again")
    advance(stj,sj,land_a1+3*a1.period+.01)
    check(stj.strikes.strikes==1,"a jump of more than half a second ahead is a new look, not a strike")
    local c=land_a1+3*a1.period+.01
    local before=stj.strikes.strikes
    while c<land_a1+4*a1.period+.01 do c=c+1/60;advance(stj,sj,c) end
    check(stj.strikes.strikes>before,"and the next real cycle after the jump strikes ("..before.." -> "..stj.strikes.strikes..")")
    -- a restart (bind again on a new bus): a new look, the first frame only looks
    effects.bind(stj,{bus=events.new(),karts=sj.karts,mode="solo",race=sj.race,track=sj.track,humans=sj.humans})
    advance(stj,sj,c+.02)
    check(stj.strikes.strikes==0,"a restart builds a new strike state: the first frame only looks ("..stj.strikes.strikes..")")
end
-- the gate: three strikes at once are the most that are alive; a fourth waits for room
do
    local st,s=fresh(fx+10*math.sin(track.points[a1.node].yaw),fz+10*math.cos(track.points[a1.node].yaw))
    advance(st,s,land_a1-.4)
    local emitted=0
    local fakes={}
    for i=1,5 do fakes[i]={id="fake"..i,kind="press",node=a1.node,side=1,offset=0,reach=a1.reach,period=a1.period,telegraph=a1.telegraph,strike=a1.strike,extended=a1.extended,retract=a1.retract,length=a1.length,creep=a1.creep,solid=a1.solid} end
    local copy={};for k,v in pairs(track) do copy[k]=v end
    copy.timed_hazards=fakes
    s.track=copy
    advance(st,s,land_a1-.4)
    advance(st,s,land_a1+.01)
    check(st.strikes.strikes==math.floor(gate_profile.max_active*1+.5) or st.strikes.strikes==3,"five presses landing in one frame: no more strikes alive than the profile allows ("..st.strikes.strikes..")")
    check((st.strikes.refused.kind_full or 0)+(st.strikes.refused.reserved or 0)+(st.strikes.refused.budget or 0)==5-st.strikes.strikes,"the rest were refused for room, and counted")
end

-- 5. The swell on this track: its own numbers, the landing on a route, the energy share, nothing for a fall into the pit.
local function csession(id,over)
    local tr={id=id,laps=3,points={{x=0,z=0}}}
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false} end
    local s={track=tr,race={phase="racing",paused=false,drivers=drivers,elapsed=0},humans={[1]={entrant_id=1}},karts={{grounded=true}},routes={{}}}
    for k,v in pairs(over or {}) do s[k]=v end
    return s
end
local function crun(st,s,seconds,dt)
    dt=dt or 1/60
    local peak,last=0,0
    for _=1,math.floor(seconds/dt+.5) do last=cheer.step(st,s,dt) or 0;if last>peak then peak=last end end
    return peak,last
end
do
    -- GO swells to its own, smaller gain
    local st,s=cheer.new(),csession("razorline_riot");s.race.go_serial=1
    local peak=crun(st,s,3)
    check(peak>C.go*.7 and peak<=C.go+1e-9,string.format("GO swells the riot to about four fifths of its gain, never more (%.3f of %.2f)",peak,C.go))
    -- a human kart that lands a long flight on an active route: the big swell
    local st2,s2=cheer.new(),csession("razorline_riot")
    crun(st2,s2,.2)
    check(s2.cheer==0,"quiet while nothing happens")
    s2.routes[1].active={id="catwalk_cut"}
    s2.karts[1].grounded=false
    crun(st2,s2,1.2)
    check(s2.cheer==0,"in the air on the route: still quiet (the swell comes with the landing)")
    s2.karts[1].grounded=true
    local pk=crun(st2,s2,3)
    check(pk>C.route_landing*.7 and pk<=C.route_landing+1e-9,string.format("the landing on the route swells the riot (%.3f of %.2f)",pk,C.route_landing))
    -- a short hop (a bump at the ramp's foot) is not a flight
    local st3,s3=cheer.new(),csession("razorline_riot");s3.routes[1].active={id="catwalk_cut"}
    s3.karts[1].grounded=false;crun(st3,s3,.2);s3.karts[1].grounded=true
    check(crun(st3,s3,2)==0,"a hop of 0.2 s is no flight")
    -- the flight falls short of the deck: the route has ended in the same tick, nobody cheers for the pit
    local st4,s4=cheer.new(),csession("razorline_riot");s4.routes[1].active={id="catwalk_cut"}
    s4.karts[1].grounded=false;crun(st4,s4,1.2);s4.routes[1].active=nil;s4.karts[1].grounded=true
    check(crun(st4,s4,2)==0,"a fall into the pit is not cheered")
    -- a jump off any route (the Riot Kicker) is not cheered by this trigger
    local st5,s5=cheer.new(),csession("razorline_riot")
    s5.karts[1].grounded=false;crun(st5,s5,1.2);s5.karts[1].grounded=true
    check(crun(st5,s5,2)==0,"a jump that is not on a route: nothing")
    -- an AI kart on the route: nothing (only a human's landing)
    local st6,s6=cheer.new(),csession("razorline_riot",{humans={[1]={entrant_id=1}},karts={{grounded=true},{grounded=false}},routes={{},{active={id="catwalk_cut"}}}})
    crun(st6,s6,1.2);s6.karts[2].grounded=true
    check(crun(st6,s6,2)==0,"an AI kart's landing: nothing")
    -- one landing, one swell; a playback: none; a pause: it stands
    local st7,s7=cheer.new(),csession("razorline_riot");s7.routes[1].active={id="catwalk_cut"};s7.rewind_playback=true
    s7.karts[1].grounded=false;crun(st7,s7,1.2);s7.karts[1].grounded=true
    check(crun(st7,s7,2)==0,"a Riff Rewind playback: no landing is cheered")
    -- the other track's profile does not know the trigger: the route landing does nothing on Iron Chorus
    local st8,s8=cheer.new(),csession("iron_chorus");s8.routes[1].active={id="x"}
    s8.karts[1].grounded=false;crun(st8,s8,1.2);s8.karts[1].grounded=true
    check(crun(st8,s8,2)==0,"a track whose profile has no route_landing never looks")
    -- calm
    prefs["accessibility.reduced_flashing"]=true
    local st9,s9=cheer.new(),csession("razorline_riot");s9.race.go_serial=1
    local calm=crun(st9,s9,2)
    prefs={}
    local st10,s10=cheer.new(),csession("razorline_riot");s10.race.go_serial=1
    local plain=crun(st10,s10,2)
    close(calm/plain,C.calm,.02,"reduced flashing: the calm share")
end
-- what the riot reads: only the profile's share of the swell lifts the energy, flames and crowd take all of it, the beat pulse is untouched
do
    local function values_session(id,section,value)
        local s=csession(id)
        s.section=section
        s.world={environment={section_energy={intro=.12,verse=.32,chorus=.82,solo=.95,final_chorus=1,outro=.28},solo_energy={chorus=.7}},music={bpm=148}}
        s.karts={{remix_time=0}}
        s.clock={time=12.34}
        s.cheer=value
        return s
    end
    local base_e,base_s,base_p=presentation.values(values_session("razorline_riot","intro",nil))
    local up_e,up_s,up_p=presentation.values(values_session("razorline_riot","intro",.8))
    close(up_e-base_e,.8*C.energy,1e-9,"the music energy takes the profile's share of the swell ("..C.energy..")")
    check(up_s>base_s,"and the solo energy")
    close(up_p,base_p,1e-12,"the beat pulse is untouched")
    local cap_e=presentation.values(values_session("razorline_riot","final_chorus",1.3))
    check(cap_e<=C.cap+1e-9,"never above the cap ("..cap_e..")")
    local iron_e0=presentation.values(values_session("iron_chorus","intro",nil))
    local iron_e1=presentation.values(values_session("iron_chorus","intro",.8))
    close(iron_e1-iron_e0,.8,1e-9,"Iron Chorus still adds the whole swell (the energy share is Razorline's own)")
    close(cheer.boost(values_session("razorline_riot","intro",.5),"fire")-1,C.flame*.5,1e-9,"the flame pylons take the whole swell")
    check(cheer.boost(values_session("razorline_riot","intro",.5),"crowd")==1,"the riot terraces take none of it: they answer by groups (AP-17)")
    check(cheer.boost(values_session("razorline_riot","intro",.5),"deco")==1,"nothing else")
end

-- 6. The real race: twelve karts, the real runtime, Razorline Riot. The presses strike at the hazard clock's times and only near the human kart; the race is identical with and without the effects.
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local function play(listen,seconds)
        local world=catalog.world(item.world_id).config
        local trk=require(item.runtime_module);query.prepare(trk)
        local session=runtime.new(world,trk,harness.environment(trk),{difficulty="warm_up",seed=731})
        session.humans=session.humans or {}
        if not next(session.humans) then session.humans={[1]={entrant_id=1}} end
        manager.start(session.race)
        local pool=effects.new(18)
        local st=cheer.new()
        local log={}
        local peak,live_peak=0,0
        if listen then
            effects.bind(pool,session)
            strikes.log=function(kind,h,what)
                local k=session.karts[1]
                local x,z=strikes.face(session.track,h)
                log[#log+1]={t=session.clock.time,h=h.id,accepted=type(what)=="table",why=type(what)=="string" and what or nil,dist=math.sqrt((x-k.x)^2+(z-k.z)^2)}
            end
        end
        for _=1,math.floor(seconds*60) do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if listen then
                local v=cheer.step(st,session,1/60) or 0
                if v>peak then peak=v end
                effects.step(pool,session,1/60)
                local n=live(pool);if n>live_peak then live_peak=n end
            end
        end
        strikes.log=nil
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw+k.boost_time end
        return sum,log,pool,peak,live_peak,session
    end
    local a=play(false,75)
    local b,log,pool,peak,live_peak,session=play(true,75)
    check(a==b,"the race is identical with the effects listening ("..a.." / "..b..")")
    local accepted,far=0,0
    for _,e in ipairs(log) do
        if e.accepted then
            accepted=accepted+1
            check(e.dist<=S.near+.01,"every accepted strike is within the profile's reach of the human kart ("..string.format("%.0f m, %s at %.2f s",e.dist,e.h,e.t)..")")
        end
    end
    for h,_ in pairs(pool.strikes.refused) do far=far+1 end
    print(string.format("   Razorline Riot, twelve karts, 75 s: %d strikes accepted, %d sparks asked for, refused %s, most sparks alive %d, GO swell %.2f",pool.strikes.strikes,pool.strikes.spawned,
        (function() local t={};for k,v in pairs(pool.strikes.refused) do t[#t+1]=k.."="..v end table.sort(t);return table.concat(t,",") end)(),live_peak,peak))
    check(pool.strikes.strikes>=2,"the human kart passes the press rows in 75 s and sees at least two strikes ("..pool.strikes.strikes..")")
    check(live_peak<=18,"the pool never holds more than 18")
    check(peak>C.go*.7 and peak<=C.cap+1e-9,"GO swells the riot in the real race and never above the cap ("..string.format("%.2f",peak)..")")
    -- the strikes came at the hazard clock's own moments: every logged time is within one frame of a hazard cycle edge
    local hazards={};for _,h in ipairs(session.track.timed_hazards) do hazards[h.id]=h end
    for _,e in ipairs(log) do
        local h=hazards[e.h]
        local phase=(e.t-(h.offset or 0)-strikes.landed(h))%h.period
        check(phase<=1/60+1e-6 or phase>=h.period-1e-6,string.format("%s struck at %.3f s, %.3f s after its landing moment",e.h,e.t,phase))
    end
end

print("VFX RAZOR PASS: "..checks.." checks: the profile (own numbers, no tempo), the press cycle found exactly where the ram arrives, the face the sparks start on, the strike through the real pool and gate (once per cycle, near humans only, tiers, calm, pause, playback, restart, clock jumps, the player's sparks kept), the riot's swell (GO, route landing, no pit, no AI, energy share, no beat change) and the real twelve-kart race")
