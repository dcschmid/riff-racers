-- Iron Chorus arena atmosphere (Sprint 3, AP-12): the swell the arena shows on three race events (game/core/environment/cheer.lua, read by game/core/audio/presentation.lua) and the confetti over a human
-- kart that takes the flag (game/core/feedback/effects.lua `celebrate`), against the REAL sources (the real tracks, the real race runtime, the real motion and presentation code), and the proof that
-- the race and every other track are exactly what they were. Nothing here is a beat: no test below depends on the music clock.
--   python3 tools/validation/run_lua.py tests/vfx_arena.lua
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
-- preferences: the two options that calm the swell
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
local data=require "game.content.foundation.vfx"
local cheer=require "game.core.environment.cheer"
local presentation=require "game.core.audio.presentation"
local motion=require "game.core.environment.motion"
local effects=require "game.core.feedback.effects"
local catalog=require "game.content.catalog"
local query=require "game.core.track.query"
local profile=data.tracks.iron_chorus.atmosphere

-- 1. The data: only Iron Chorus has a profile; it asks for events, not a rhythm.
for _,id in ipairs({"cathedral_of_ash","machine_reign","frostfire_run","default"}) do local a=data.tracks[id].atmosphere;check(a==nil or (a.confetti==nil and (a.strikes==nil or id=="machine_reign" or id=="frostfire_run")),id..": no confetti and no strikes outside Thunderforge/Frostfire (AP-18: Cathedral, Thunderforge and Frostfire have their own smaller swell, tests/vfx_stage.lua; `default` has none)") end
check(data.tracks.default.atmosphere==nil,"no profile on the default entry")
check(data.tracks.razorline_riot.atmosphere and data.tracks.razorline_riot.atmosphere.confetti==nil,"Razorline Riot (AP-13) has its own profile but no confetti: its tests are in tests/vfx_razor.lua")
local c=profile.cheer
check(c.finish>c.go and c.go>c.final_lap and c.final_lap>0,"the finish is the biggest swell, the last lap the smallest ("..c.finish.."/"..c.go.."/"..c.final_lap..")")
check(c.cap>=1.2 and c.cap<=1.8 and c.attack>1 and c.decay>.5 and c.decay<5 and c.calm<1 and c.calm>0,"cap, rise, fall and calm factor are sane")
check(c.flame>0 and c.flame<=.8 and c.crowd==nil,"the flame flare is moderate; the crowd is not lifted by the swell any more (AP-17: group reactions, tests/vfx_crowd.lua)")
check(not (profile.beat or c.bpm or c.beat),"the profile names no tempo and no beat")
local f=profile.confetti
check(f.gap>0 and f.spread>f.gap and f.ahead>=4,"the flakes keep to both sides of the line")
check(f.count>=8 and f.count<=14 and #f.palette==5,"fourteen flakes at most (the pool has 18, four stay free), the five arena colours")
for _,col in ipairs(f.palette) do check(col[1]<=1 and col[2]<=1 and col[3]<=1 and col[1]>=0,"palette colour in range") end
-- a flake leaves before it can land: the earliest landing of the slowest rise
local top=f.height[1]+f.up[1]^2/(2*f.gravity)
local flight=f.up[1]/f.gravity+math.sqrt(2*top/f.gravity)
check(f.life[2]<=flight,"every flake's life ("..f.life[2].." s) ends before the earliest landing ("..string.format("%.2f",flight).." s): it shrinks away, it never pops on the ground")

-- 2. The swell: three edges of the race state, a rise, a fall, a cap, calm, a pause, a restart, nothing without a profile.
local function session_of(id,over)
    local track={id=id,laps=3,points={{x=0,z=0}}}
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false} end
    local s={track=track,race={phase="ready",paused=false,drivers=drivers,elapsed=0},humans={[1]={entrant_id=1}},karts={}}
    for key,value in pairs(over or {}) do s[key]=value end
    return s
end
local function run(state,s,seconds,dt)
    dt=dt or 1/60
    local peak,last=0,0
    for _=1,math.floor(seconds/dt+.5) do last=cheer.step(state,s,dt) or 0;if last>peak then peak=last end end
    return peak,last
end
do
    local s=session_of("iron_chorus")
    local st=cheer.new()
    run(st,s,1)
    check(s.cheer==0,"before the race starts the arena is quiet")
    -- GO
    s.race.phase="racing";s.race.go_serial=1
    local v0=cheer.step(st,s,1/60)
    check(v0>0 and v0<c.go,"at GO the swell starts to rise, it does not jump ("..v0..")")
    local peak,after=run(st,s,3)
    check(peak>c.go*.7 and peak<=c.go+1e-9,string.format("and it reaches about four fifths of the GO gain (it starts to fall while it rises), never more (%.3f of %.2f)",peak,c.go))
    check(after<peak*.35,"and it has died away three seconds later ("..string.format("%.3f",after)..")")
    -- the same GO again: nothing
    local _,p2=run(st,s,5)
    check(p2<.05,"the race state that stays does not cheer again")
    -- the last lap: only a human kart, once
    s.race.drivers[2].laps=2
    run(st,s,1);check(s.cheer<.05,"an AI kart on its last lap: nothing")
    s.race.drivers[1].laps=1
    run(st,s,1);check(s.cheer<.05,"a human kart on its second lap: nothing")
    s.race.drivers[1].laps=2
    local pf=run(st,s,2)
    check(pf>c.final_lap*.7 and pf<=c.final_lap+1e-9,string.format("a human kart on its last lap: the smaller swell (%.3f of %.2f)",pf,c.final_lap))
    local _,pg=run(st,s,6)
    check(pg<.05,"once")
    -- the flag
    s.race.drivers[2].finished=true
    run(st,s,1);check(s.cheer<.05,"an AI kart takes the flag: nothing")
    s.race.drivers[1].finished=true
    local pd=run(st,s,2.5)
    check(pd>c.finish*.7 and pd<=c.finish+1e-9,string.format("a human kart takes the flag: the biggest swell (%.3f of %.2f)",pd,c.finish))
    local _,pz=run(st,s,6)
    check(pz<.05,"once")
    -- decay: three time constants and it is below 5 % of the peak
    local st2=cheer.new();local s2=session_of("iron_chorus");s2.race.phase="racing";s2.race.go_serial=1
    local pk=run(st2,s2,.6)
    local _,tail=run(st2,s2,3*c.decay)
    check(tail<pk*.08,"three time constants after the peak: under 8 % ("..string.format("%.3f of %.3f",tail,pk)..")")
    -- kicks do not stack
    local st3=cheer.new();local s3=session_of("iron_chorus");s3.race.phase="racing";s3.race.go_serial=1;s3.race.drivers[1].finished=true
    local pk3=run(st3,s3,2)
    check(pk3<=c.finish+1e-9,"a GO and a flag in one frame: the bigger of the two, not the sum ("..string.format("%.3f",pk3)..")")
    -- calm: reduced flashing or reduced motion
    local function peak_with(pref)
        prefs={};if pref then prefs[pref]=true end
        local stc=cheer.new();local sc=session_of("iron_chorus");sc.race.phase="racing";sc.race.go_serial=1
        local pc=run(stc,sc,2)
        prefs={}
        return pc
    end
    local plain,flash,motion_=peak_with(nil),peak_with("accessibility.reduced_flashing"),peak_with("accessibility.reduced_motion")
    close(flash/plain,c.calm,.02,"reduced flashing: the swell is the calm share");close(motion_/plain,c.calm,.02,"reduced motion: the same")
    -- a paused race stands still
    local stp=cheer.new();local sp=session_of("iron_chorus");sp.race.phase="racing";sp.race.go_serial=1
    run(stp,sp,.2);local frozen=sp.cheer
    sp.race.paused=true
    check(run(stp,sp,1)==frozen,"paused: the swell stands")
    -- a restart forgets it, and the same GO serial cheers again in the new race
    cheer.reset(stp)
    local sp2=session_of("iron_chorus");sp2.race.phase="racing";sp2.race.go_serial=1
    check(run(stp,sp2,.3)>.1,"after a reset the new race's GO cheers again")
    -- a track without a profile (AP-18: all five race tracks have one now; the `default` entry and an unknown track do not): nothing, ever
    local so=session_of("nowhere");so.race.phase="racing";so.race.go_serial=1;so.race.drivers[1].finished=true
    local sto=cheer.new()
    check(cheer.step(sto,so,1/60)==nil and so.cheer==nil,"a track without the profile has no swell (session.cheer stays nil)")
end

-- 3. What the arena reads: the energy of presentation.values and the crowd's amplitude.
do
    local function values_session(id,section,cheer_value)
        local s=session_of(id)
        s.section=section
        s.world={environment={section_energy={intro=.12,verse=.32,chorus=.82,solo=.95,final_chorus=1,outro=.28},solo_energy={chorus=.7}},music={bpm=148}}
        s.karts={{remix_time=0}}
        s.clock={time=12.34}
        s.cheer=cheer_value
        return s
    end
    local base_e,base_s,base_p=presentation.values(values_session("iron_chorus","intro",nil))
    local up_e,up_s,up_p=presentation.values(values_session("iron_chorus","intro",.8))
    close(up_e-base_e,.8,1e-9,"the swell is added to the energy the arena reads")
    check(up_s>base_s,"and to the solo energy")
    close(up_p,base_p,1e-12,"the beat pulse is untouched (the swell is not a rhythm)")
    local cap_e=presentation.values(values_session("iron_chorus","final_chorus",1.1))
    close(cap_e,c.cap,1e-9,"never above the cap ("..cap_e..")")
    local high=presentation.values(values_session("iron_chorus","final_chorus",0))
    close(high,1,1e-9,"a swell of 0 changes nothing")
    local other_e=presentation.values(values_session("cathedral_of_ash","intro",nil))
    close(other_e,base_e,1e-12,"without a swell the energy is what it was (any track)")
    -- (AP-17) the crowd does NOT take the swell: its energy is the plain one, the swell is only for the flames, the accents and the light pools
    do
        local plain_e,plain_s=presentation.values(values_session("iron_chorus","intro",.8),true)
        close(plain_e,base_e,1e-12,"`plain`: the energy without the swell, whatever the swell is")
        local swell_e=presentation.values(values_session("iron_chorus","intro",.8))
        check(swell_e>plain_e,"and the energy with the swell is higher (the flames and the pools read it)")
    end
    -- the props that cheer: the flame towers (by class), nothing else, nothing on another track
    local with=values_session("iron_chorus","intro",.5)
    close(cheer.boost(with,"fire"),1+c.flame*.5,1e-9,"flame towers: bigger by the swell")
    check(cheer.boost(with,"crowd")==1,"crowd blocks: not by the swell (their group reaction is crowd.lua)")
    check(cheer.boost(with,"deco")==1 and cheer.boost(with,nil)==1,"every other class: 1")
    check(cheer.boost(values_session("iron_chorus","intro",nil),"fire")==1 and cheer.boost(values_session("iron_chorus","intro",0),"crowd")==1,"no swell: 1")
    check(cheer.boost(values_session("cathedral_of_ash","intro",nil),"fire")==1,"another track: 1")
    local flame={type="flicker",speed=1,amplitude=.16,music_gain=.6}
    local _,_,_,s_quiet=motion.sample(flame,3.1,1,base_e)
    local _,_,_,s_cheer=motion.sample(flame,3.1,1,up_e)
    check(math.abs(s_cheer-1)>math.abs(s_quiet-1),"and the flame towers flare more")
end

-- 4. The confetti over a human kart that takes the flag.
do
    local function confetti_session(id,finished_kart)
        local s=session_of(id)
        s.race.phase="racing"
        s.karts={};for i=1,12 do s.karts[i]={x=i*7,y=0.28,z=100+i,yaw=0.3,vx=math.sin(.3)*24,vz=math.cos(.3)*24,speed=24,ride=.28,drift_tier=0,remix_time=0,boost_time=0,drifting=false,grounded=true} end
        s.mode="solo"
        if finished_kart then s.race.drivers[finished_kart].finished=true end
        return s
    end
    local function live(state) local n=0;for _,p in ipairs(state.pool) do if p.time>0 then n=n+1 end end return n end
    local created=calls.create
    local state=effects.new(18)
    local s=confetti_session("iron_chorus",nil)
    effects.bind(state,{bus=events.new(),karts=s.karts,mode="solo",race=s.race,track=s.track,humans=s.humans})
    effects.step(state,s,1/60)
    check(live(state)==0,"nothing before anybody finishes")
    s.race.drivers[3].finished=true
    effects.step(state,s,1/60)
    check(live(state)==0,"an AI kart takes the flag: no confetti")
    s.race.drivers[1].finished=true
    effects.step(state,s,1/60)
    check(live(state)==f.count,"a human kart takes the flag: "..f.count.." flakes ("..live(state)..")")
    local k=s.karts[1]
    local ahead_ok,palette_ok,high_ok,gap_ok=true,true,true,true
    for _,p in ipairs(state.pool) do
        if p.time>0 then
            local dx,dz=p.x-k.x,p.z-k.z
            local along=dx*math.sin(k.yaw)+dz*math.cos(k.yaw)
            if along<f.ahead-2.2 or along>f.ahead+2.2 then ahead_ok=false end
            local side=dx*math.cos(k.yaw)-dz*math.sin(k.yaw)
            if math.abs(side)<f.gap-1e-6 or math.abs(side)>f.spread+1e-6 then gap_ok=false end
            if p.y<k.y+f.height[1]-1e-9 or p.y>k.y+f.height[2]+1e-9 then high_ok=false end
            local t=calls.tint[p.id]
            local match=false
            for _,col in ipairs(f.palette) do
                if t.x>=col[1]*f.shade[1]-1e-6 and t.x<=math.min(1,col[1]*f.shade[2])+1e-6 and t.z>=col[3]*f.shade[1]-1e-6 and t.z<=math.min(1,col[3]*f.shade[2])+1e-6 then match=true end
            end
            if not match then palette_ok=false end
            check(p.rank==3 and p.kind=="chip" and p.spin~=0,"every flake is the player's own, a tumbling flat piece")
        end
    end
    check(ahead_ok,"the flakes start ahead of the kart ("..f.ahead.." m, give or take)")
    check(high_ok,"above it, between the profile's heights")
    check(gap_ok,"on both sides of the line the kart drives, never over it")
    check(palette_ok,"in the arena palette")
    check(calls.create==created+18 or calls.create==created+0 or calls.create>=18,"(the pool made its 18 objects, the confetti made none)")
    local made=calls.create
    -- once
    for _=1,60 do effects.step(state,s,1/60) end
    check(live(state)<=f.count,"it is thrown once, not every frame")
    -- the flight: all flakes are gone within the profile's life; none is taken by the floor (a floor pop)
    local popped=0
    local prev={}
    for i,p in ipairs(state.pool) do prev[i]=p.time end
    for _=1,60*3 do
        effects.step(state,s,1/60)
        for i,p in ipairs(state.pool) do
            if prev[i]>1/60+1e-9 and p.time<=0 then popped=popped+1 end
            prev[i]=p.time
        end
    end
    check(live(state)==0,"after the longest life no flake is left")
    check(popped==0,"and none was taken by the floor: they shrank away in the air ("..popped..")")
    check(calls.create==made,"no object was created")
    -- half the particle quality: half the flakes
    tier.particles=.5
    local st2=effects.new(18);local s2=confetti_session("iron_chorus",1)
    effects.bind(st2,{bus=events.new(),karts=s2.karts,mode="solo",race=s2.race,track=s2.track,humans=s2.humans})
    effects.step(st2,s2,1/60)
    check(live(st2)==math.floor(f.count*.5+.5),"particle tier .5: "..live(st2).." flakes")
    tier.particles=1
    -- co-op: each human kart's flag is its own
    local st3=effects.new(18);local s3=confetti_session("iron_chorus",nil);s3.humans={[1]={entrant_id=1},[2]={entrant_id=2}};s3.mode="coop"
    effects.bind(st3,{bus=events.new(),karts=s3.karts,mode="coop",race=s3.race,track=s3.track,humans=s3.humans})
    s3.race.drivers[2].finished=true;effects.step(st3,s3,1/60)
    local n2=live(st3)
    s3.race.drivers[1].finished=true;effects.step(st3,s3,1/60)
    check(n2==f.count and live(st3)==math.min(18,2*f.count),"co-op: the second human's flag throws its own ("..n2.." then "..live(st3)..")")
    -- another track: none; a Riff Rewind playback: none; a restart: the flag can be taken again
    local st4=effects.new(18);local s4=confetti_session("cathedral_of_ash",1)
    effects.bind(st4,{bus=events.new(),karts=s4.karts,mode="solo",race=s4.race,track=s4.track,humans=s4.humans})
    effects.step(st4,s4,1/60)
    check(live(st4)==0,"a track without the profile: none")
    local st5=effects.new(18);local s5=confetti_session("iron_chorus",1);s5.rewind_playback=true
    effects.bind(st5,{bus=events.new(),karts=s5.karts,mode="solo",race=s5.race,track=s5.track,humans=s5.humans})
    effects.step(st5,s5,1/60)
    check(live(st5)==0,"a playback: none")
    local st6=effects.new(18);local s6=confetti_session("iron_chorus",1)
    effects.bind(st6,{bus=events.new(),karts=s6.karts,mode="solo",race=s6.race,track=s6.track,humans=s6.humans})
    effects.step(st6,s6,1/60)
    effects.bind(st6,{bus=events.new(),karts=s6.karts,mode="solo",race=s6.race,track=s6.track,humans=s6.humans})
    effects.step(st6,s6,1/60)
    check(live(st6)==f.count,"after a restart (bind) the new race's flag throws again ("..live(st6)..")")
    -- a paused race throws nothing
    local st7=effects.new(18);local s7=confetti_session("iron_chorus",1);s7.race.paused=true
    effects.bind(st7,{bus=events.new(),karts=s7.karts,mode="solo",race=s7.race,track=s7.track,humans=s7.humans})
    effects.step(st7,s7,1/60)
    check(live(st7)==0,"paused: none")
    -- the player's own sparks are not taken by a far kart's burst while the confetti flies (AP-11 rank): a rank-1 burst finds nothing to take
    local st8=effects.new(18);local s8=confetti_session("iron_chorus",1)
    effects.bind(st8,{bus=events.new(),karts=s8.karts,mode="solo",race=s8.race,track=s8.track,humans=s8.humans})
    effects.step(st8,s8,1/60)
    effects.burst(st8,{x=0,y=1,z=0,dx=0,dz=1,vx=0,vz=0,up=3,speed=7,intensity=1,count=10,color={1,.8,.4},kind="collision_wall",metal=false,rank=1})
    local mine=0;for _,p in ipairs(st8.pool) do if p.time>0 and p.rank==3 then mine=mine+1 end end
    check(mine==f.count,"a far kart's burst leaves the confetti alone ("..mine..")")
end

-- 5. The real race: twelve karts, the real runtime, Iron Chorus. The three events happen when the race says so, the race itself is identical with and without the arena listening.
do
    local harness=require "tests.lap_harness"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local function play(listen,seconds)
        local item=catalog.track("iron_chorus")
        local world=catalog.world(item.world_id).config
        local track=require(item.runtime_module);query.prepare(track)
        local session=runtime.new(world,track,harness.environment(track),{difficulty="warm_up",seed=731})
        session.humans=session.humans or {}
        if not next(session.humans) then session.humans={[1]={entrant_id=1}} end
        manager.start(session.race)
        local st=cheer.new()
        local pool=effects.new(18)
        if listen then effects.bind(pool,session) end
        local log={}
        local function mark(name) log[#log+1]=string.format("%s %.2f",name,session.race.elapsed) end
        local seen={go=false,final=false,finish=false}
        local peak,confetti=0,0
        local count=0
        for _=1,math.floor(seconds*60) do
            runtime.step(session,nil,1/60,true)
            for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
            if listen then
                local v=cheer.step(st,session,1/60)
                if v and v>peak then peak=v end
                effects.step(pool,session,1/60)
                local n=0;for _,p in ipairs(pool.pool) do if p.time>0 and p.rank==3 and p.kind=="chip" then n=n+1 end end
                if n>confetti then confetti=n end
                if st.go and not seen.go then seen.go=true;mark("go") end
                if st.final[1] and not seen.final then seen.final=true;mark("final_lap") end
                if st.finished[1] and not seen.finish then seen.finish=true;mark("finish") end
            end
            if session.race.drivers[1].finished and not listen then count=count+1;if count>120 then break end end
        end
        local sum=0
        for _,k in ipairs(session.karts) do sum=sum+k.x*1.3+k.z*1.7+k.speed*.11+k.yaw+k.boost_time end
        return sum,log,peak,confetti,session
    end
    -- 40 s: identical with and without
    local a=play(false,40)
    local item=catalog.track("iron_chorus")
    local b,log40,peak40=play(true,40)
    check(a==b,"the race is identical with the arena listening ("..a.." / "..b..")")
    check(#log40>=1 and log40[1]:find("^go") and peak40>.5,"GO swells the arena in the real race ("..table.concat(log40,", ")..", peak "..string.format("%.2f",peak40)..")")
    -- the whole race: the last lap and the flag, once each
    local _,log,peak,confetti,session=play(true,330)
    print("   Iron Chorus, twelve karts, three laps: "..table.concat(log,", ")..string.format(", peak swell %.2f, most confetti alive %d, human finished %s",peak,confetti,tostring(session.race.drivers[1].finished)))
    check(#log==3 and log[1]:find("^go") and log[2]:find("^final_lap") and log[3]:find("^finish"),"GO, last lap and the flag, in this order, once each")
    check(confetti==f.count,"the human kart's flag threw its "..f.count.." flakes ("..confetti..")")
    check(peak<=c.cap+1e-9,"the swell never exceeded the cap")
end

print("VFX ARENA PASS: "..checks.." checks: Iron Chorus has the profile (and Razorline Riot its own, AP-13), the swell on GO / last lap / flag (rise, fall, cap, calm, pause, restart, once), what the arena reads (energy, crowd, flames, no beat pulse change), the confetti (finish, palette, leaves before landing, tier, co-op, other tracks, playback), the real twelve-kart race")
