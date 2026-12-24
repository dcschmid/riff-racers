-- Stage light and banners (Sprint 3, AP-18; docs/engineering/vfx-sprint-3/05-crowd-and-event-reactions.md, chapter Light and banners): the arena's swell (game/core/environment/cheer.lua) now has a profile on every
-- race track, answers a PASS (game/core/environment/passes.lua, the definition the tribunes use too) besides the start, the last lap and the flag, and drives the BANNERS' sweep (`flutter`, applied by
-- life.lua, as a second sway on the banner's pivot). Against the REAL cheer, passes, native animation and life code, the REAL profiles (game/content/foundation/vfx.json) and the REAL banner entries
-- of the tracks. Nothing here is a beat: no test below reads the music clock or an audio event.
--   python3 tools/validation/run_lua.py tests/vfx_stage.lua
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function close(a,b,eps,why) checks=checks+1;assert(type(a)=="number" and type(b)=="number",(why or "")..": a number is missing ("..tostring(a).." / "..tostring(b)..")");assert(math.abs(a-b)<=(eps or 1e-6),(why or "").." ("..a.." vs "..b..")") end
local function vec(x,y,z,w) return {x=x,y=y,z=z,w=w} end
local function quat(x,y) return setmetatable({ay=y or 0,ax=x or 0},{__mul=function(a,b) return setmetatable({ay=a.ay+b.ay,ax=a.ax+b.ax},getmetatable(a)) end}) end
vmath={vector3=function(x,y,z) return vec(x,y,z) end,vector4=function(x,y,z,w) return vec(x,y,z,w) end,quat_rotation_y=function(a) return quat(0,a) end,quat_rotation_x=function(a) return quat(a,0) end,quat_rotation_z=function(a) return quat(0,a) end,
    quat=function() return quat(0,0) end,vector=function(t) return t end}
msg={url=function(_,id) return id end,post=function() end}
-- the engine, as far as the code under test uses it: every animation the code starts is written down (target, property, playback, to, duration), a cancel too
local animations,cancels,values,cancelled={},0,{},{}
go={PLAYBACK_ONCE_FORWARD=1,PLAYBACK_LOOP_FORWARD=2,PLAYBACK_LOOP_PINGPONG=3,EASING_LINEAR=1,EASING_INOUTSINE=2,
    get=function(target,p) return values[tostring(target)..p] or 0 end,
    set=function(target,p,v) values[tostring(target)..p]=v end,
    set_position=function() end,set_rotation=function() end,set_scale=function() end,set_parent=function() end,
    animate=function(target,property,playback,to,easing,duration,delay,callback) animations[#animations+1]={target=target,property=property,playback=playback,to=to,duration=duration} end,
    cancel_animations=function(target) cancels=cancels+1;cancelled[target]=(cancelled[target] or 0)+1 end}
require("tools.validation.engine_copies")(go)          -- the engine copies a vector at the call
factory={create=function(url,pos) return {url=url,x=pos and pos.x,z=pos and pos.z} end}
particlefx={play=function() end,stop=function() end,set_constant=function() end}
sys={get_config_string=function(key,default) return default end,get_engine_info=function() return {is_debug=true} end}
local tier={prop_distance=1,fire=1,smoke=1,sparks=1,rain=1,particles=1,crowd=1,crowd_rate=60,deco=1,storm=1}
package.loaded["game.render.quality"]={current=function() return tier end}
local prefs={}
package.loaded["game.core.preferences.runtime"]={get=function(key) return prefs[key]==true end}
local data=require "game.content.foundation.vfx"
local cheer=require "game.core.environment.cheer"
local passes=require "game.core.environment.passes"
local native=require "game.core.environment.native_animation"
local life=require "game.core.environment.life"
local catalog=require "game.content.catalog"
local IDS={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local WORLD={iron_chorus="game.worlds.metal.life",razorline_riot="game.worlds.metal.razorline_riot.life",cathedral_of_ash="game.worlds.metal.cathedral_of_ash.life",
    machine_reign="game.worlds.metal.machine_reign.life",frostfire_run="game.worlds.metal.frostfire_run.life"}
local function banners_of(id)
    local list={}
    for _,e in ipairs(require(WORLD[id])) do if life.banner(e.asset) then list[#list+1]=e end end
    return list
end

-- 1. The data: every race track has a swell profile of its own; the pass is the smallest swell; a banner share only where the track has banners; nothing names a tempo, a beat or the audio.
local N_BANNERS={iron_chorus=0,razorline_riot=5,cathedral_of_ash=35,machine_reign=0,frostfire_run=28}
for _,id in ipairs(IDS) do
    local p=data.tracks[id].atmosphere.cheer
    check(p~=nil,id..": a swell profile")
    check(p.finish>=p.go and p.go>=p.final_lap and p.final_lap>=p.pass and p.pass>0,id..": the flag is the biggest swell, the pass the smallest ("..p.finish.."/"..p.go.."/"..p.final_lap.."/"..p.pass..")")
    check(p.pass_cooldown>=4 and p.pass_cooldown<=12,id..": at most one pass swell per "..p.pass_cooldown.." s")
    check(p.cap>=1.2 and p.cap<=1.8 and p.attack>1 and p.decay>.5 and p.decay<5 and p.calm>0 and p.calm<1 and p.flame>0 and p.flame<=.8,id..": cap, rise, fall, calm factor and flare are sane")
    check(#banners_of(id)==N_BANNERS[id],id..": its banners are the "..N_BANNERS[id].." `*-flag-*` entries of its life data ("..#banners_of(id)..")")
    check((p.banner~=nil)==(N_BANNERS[id]>0),id..": a banner share exactly where the track has banners")
    if p.banner then check(p.banner>0 and p.banner<=1.2,id..": the banner share is moderate ("..p.banner..")") end
    local text=""
    for k in pairs(p) do text=text..k.." " end
    check(not text:find("bpm") and not text:find("beat") and not text:find("tempo") and not text:find("music") and not text:find("audio") and not text:find("rhythm"),id..": the profile names no tempo, no beat and no audio")
end
check(data.tracks.default.atmosphere==nil,"no profile on the default entry")
check(life.banner("cath-flag-a") and life.banner("ff-flag-b") and life.banner("riot-flag-a"),"the banners are the flag assets")
check(not life.banner("tf-windsock") and not life.banner("flame-big") and not life.banner("crowd-cath-a") and not life.banner("cath-lantern-hang") and not life.banner(nil),"a windsock, a flame, a crowd block and a lantern are not banners")

-- 2. The pass swell: the same definition as the tribunes, one small swell per cooldown, humans only, never at the start, never from the pit lane, never far away, never in a playback.
local function session_of(id)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false,position=i} end
    local karts={};for i=1,12 do karts[i]={x=i*10,z=0,y=0,grounded=true} end
    return {track={id=id,laps=3,points={{x=0,z=0}}},race={phase="racing",paused=false,drivers=drivers,elapsed=30,go_serial=1},humans={[1]={entrant_id=1}},karts=karts}
end
local function frames(st,s,seconds,dt)
    dt=dt or 1/60
    local peak=0
    for _=1,math.floor(seconds/dt+.5) do
        s.race.elapsed=s.race.elapsed+dt
        local v=cheer.step(st,s,dt) or 0
        if v>peak then peak=v end
    end
    return peak
end
for _,id in ipairs(IDS) do
    local p=data.tracks[id].atmosphere.cheer
    local s=session_of(id)
    s.race.go_serial=nil
    -- the human kart (1) is 6th, kart 5 is 5th and 10 m ahead of it
    s.race.drivers[1].position=6;s.race.drivers[5].position=5;s.karts[5].x=s.karts[1].x+10
    local st=cheer.new()
    frames(st,s,2)                                              -- the ranks are remembered
    check(s.cheer==0,id..": a quiet field: no swell")
    s.race.drivers[1].position=5;s.race.drivers[5].position=6    -- the pass
    local early=frames(st,s,1.2)
    check(early>p.pass*.6 and early<=p.pass+1e-9,string.format("%s: a pass lifts the swell to about its gain (%.3f of %.2f)",id,early,p.pass))
    local first=st.last_pass
    check(first>0,id..": the pass was counted")
    frames(st,s,6)
    check(s.cheer<.02,id..": and the swell has died away six seconds later ("..string.format("%.3f",s.cheer)..")")
    -- a second pass inside the cooldown is folded (the cooldown counts the race's own frames, not a clock)
    local st2=cheer.new();local s2=session_of(id);s2.race.go_serial=nil
    s2.race.drivers[1].position=6;s2.race.drivers[5].position=5;s2.karts[5].x=s2.karts[1].x+10
    frames(st2,s2,2)
    s2.race.drivers[1].position=5;s2.race.drivers[5].position=6;frames(st2,s2,1.2)
    local lp=st2.last_pass
    frames(st2,s2,1.5)
    s2.race.drivers[1].position=4;s2.race.drivers[4].position=5;s2.karts[4].x=s2.karts[1].x-10
    frames(st2,s2,1.2)
    check(st2.last_pass==lp,id..": a second pass inside the cooldown of "..p.pass_cooldown.." s is folded")
    -- after the cooldown a pass counts again
    frames(st2,s2,p.pass_cooldown+1)
    s2.race.drivers[1].position=3;s2.race.drivers[3].position=4;s2.karts[3].x=s2.karts[1].x-10
    local later=frames(st2,s2,1.2)
    check(st2.last_pass>lp and later>p.pass*.6,id..": after the cooldown the next pass counts ("..string.format("%.3f",later)..")")
end
do
    local id="cathedral_of_ash"
    local p=data.tracks[id].atmosphere.cheer
    local function fresh()
        local s=session_of(id);s.race.go_serial=nil
        s.race.drivers[1].position=6;s.race.drivers[5].position=5;s.karts[5].x=s.karts[1].x+10
        local st=cheer.new();frames(st,s,2);return st,s
    end
    local function gain(st,s) s.race.drivers[1].position=5;s.race.drivers[5].position=6;return frames(st,s,1.5) end
    local st,s=fresh();s.race.elapsed=3;frames(st,s,.3)           -- inside the first 8 s: the ranks are looked at, never remembered
    check(gain(st,s)<.02 and s.race.elapsed<8,"a pass in the first seconds of the race (the start's scramble) is not cheered")
    st,s=fresh();s.karts[5].pit={state="PIT_SERVICING"}
    check(gain(st,s)<.02,"a kart that sits in the pit lane is not a passed kart")
    st,s=fresh()
    s.race.drivers[1].position=5;s.race.drivers[5].position=6;s.karts[5].x=s.karts[1].x-120
    check(frames(st,s,1.5)<.02,"a kart 120 m away is not a passed kart")
    st,s=fresh()
    s.race.drivers[1].position=5;s.race.drivers[5].position=6
    frames(st,s,.3);s.race.drivers[1].position=6;s.race.drivers[5].position=5       -- the rank does not hold for 0.6 s
    check(frames(st,s,2)<.02,"a rank that does not hold is not a pass")
    st,s=fresh();s.rewind_playback=true
    check(gain(st,s)<.02,"no pass swell in a Riff Rewind playback")
    st,s=fresh();s.race.paused=true
    check(gain(st,s)<.02,"no pass swell while the race is paused")
    st,s=fresh();s.race.drivers[3].position=4;s.race.drivers[4].position=3;s.karts[3].x=s.karts[1].x-10
    check(frames(st,s,1.5)<.02,"an AI kart passing another: nothing (humans only)")
    st,s=fresh();s.race.drivers[1].finished=true
    local pk=gain(st,s)
    check(pk>=p.finish*.6,"a kart that has taken the flag gives the flag's swell and no pass swell ("..string.format("%.3f",pk)..")")
    st,s=fresh();s.race.phase="countdown"
    check(gain(st,s)<.02,"nothing before the race runs")
    -- restart: the ranks and the cooldown are forgotten
    st,s=fresh();gain(st,s);cheer.reset(st)
    check(st.age==0 and st.last_pass<-1e8 and next(st.passes.stable)==nil,"a restart forgets the ranks and the cooldown")
end
-- the tribunes and the swell read the same definition: the same frames give the same pass
do
    local s=session_of("cathedral_of_ash");s.race.go_serial=nil
    s.race.drivers[1].position=6;s.race.drivers[5].position=5;s.karts[5].x=s.karts[1].x+10
    local a=passes.new()
    local fired,frame=0,0
    for k=1,300 do
        s.race.elapsed=s.race.elapsed+1/60
        if k==60 then s.race.drivers[1].position=5;s.race.drivers[5].position=6 end
        if passes.step(a,nil,nil,nil,s,1,1/60) then fired=fired+1;frame=k end
    end
    check(fired==1 and frame>=60+math.ceil(passes.HOLD*60)-1 and frame<=60+math.ceil(passes.HOLD*60)+2,"the shared definition fires exactly once, after the rank held ("..fired.." at frame "..frame..")")
end

-- 3. The banners' flutter: the swell times the profile's banner share; nothing without a profile, without the share, or under reduced motion.
do
    local function swelling(id,value)
        local s=session_of(id);s.cheer=value;return s
    end
    for _,id in ipairs(IDS) do
        local p=data.tracks[id].atmosphere.cheer
        close(cheer.flutter(swelling(id,0)),0,0,id..": no swell, no flutter")
        if p.banner then
            close(cheer.flutter(swelling(id,.5)),.5*p.banner,1e-9,id..": the flutter is the swell times the banner share")
            prefs["accessibility.reduced_motion"]=true
            close(cheer.flutter(swelling(id,.5)),0,0,id..": under reduced motion the banners get no extra sweep")
            prefs={}
            prefs["accessibility.reduced_flashing"]=true
            local st=cheer.new();local s=session_of(id);s.race.go_serial=1
            frames(st,s,.8)
            local calm_flutter=cheer.flutter(s)
            prefs={}
            local st2=cheer.new();local s2=session_of(id);s2.race.go_serial=1
            frames(st2,s2,.8)
            check(calm_flutter<cheer.flutter(s2)*.6 and calm_flutter>0,id..": reduced flashing calms the swell and the banners follow it ("..string.format("%.3f of %.3f",calm_flutter,cheer.flutter(s2))..")")
        else
            close(cheer.flutter(swelling(id,.8)),0,0,id..": no banner share, no flutter however loud the swell")
        end
    end
    local cathedral=data.tracks.cathedral_of_ash.atmosphere.cheer
    local keep=cathedral.banner
    cathedral.banner=.5
    close(cheer.flutter(swelling("cathedral_of_ash",.6)),.3,1e-9,"the banner share is a control: half the share, half the flutter")
    cathedral.banner=keep
    close(cheer.flutter(swelling("cathedral_of_ash",2)),cheer.FLUTTER_MAX,1e-9,"the extra sway is capped: never more than "..cheer.FLUTTER_MAX.." of the banner's own amplitude")
    close(cheer.flutter({track={id="nowhere"},cheer=.8}),0,0,"a track without a profile: no flutter")
    close(cheer.flutter({track={id="cathedral_of_ash"}}),0,0,"no swell value at all: no flutter")
end

-- 4. The banners' pivot sway (and the native sweep that is left alone): the flutter is a second, quicker sway turned on the banner's stationary pivot, on top of the native sweep that nothing touches: no animation is restarted, so the sum is smooth by
--    construction. The REAL life.step with the REAL banner entries of the three tracks.
local rotations={}
local real_set_rotation=go.set_rotation
go.set_rotation=function(q,id) if type(id)=="table" then rotations[id]=q end end
require("tools.validation.engine_copies")(go)
local function life_session(track,focus)
    local drivers={};for i=1,12 do drivers[i]={laps=0,finished=false,position=i} end
    local karts={};for i=1,12 do karts[i]={x=focus.x+i*8,z=focus.z,y=0,remix_time=0,grounded=true} end
    karts[1].x,karts[1].z=focus.x,focus.z
    return {track=track,race={paused=false,phase="racing",elapsed=20,drivers=drivers,go_serial=nil},humans={{entrant_id=1}},clock={time=0},karts=karts,
        world={environment={section_energy={chorus=.5},solo_energy={}},music={bpm=148}},section="chorus"}
end
-- runs a track for `seconds` after GO; returns the state, the session, the banners and, per banner, its extra sway (radians) at every frame
local function pivot_run(id,seconds,configure)
    local track=require(catalog.track(id).runtime_module)
    animations,cancels,rotations,cancelled={},0,{},{}
    local state=life.new(require(WORLD[id]),vmath.vector4(.3,.3,.4,1),nil,{})
    local s=life_session(track,track.points[track.spawns[1].node])
    local t=0
    local function frame() t=t+1/60;s.clock.time=t;s.race.elapsed=s.race.elapsed+1/60;life.step(state,s,1/60) end
    for _=1,30 do frame() end
    if configure then configure(s,state) end
    s.race.go_serial=1
    local list,series={}, {}
    for _,it in ipairs(state.objects) do if it.banner then list[#list+1]=it;series[it]={} end end
    for _=1,math.floor(seconds*60) do
        frame()
        for _,it in ipairs(list) do
            local q=rotations[it.pivot]
            series[it][#series[it]+1]=q and (q.ay-it.base.ay) or 0
        end
    end
    return state,s,list,series,frame
end
for _,id in ipairs({"razorline_riot","cathedral_of_ash","frostfire_run"}) do
    local p=data.tracks[id].atmosphere.cheer
    local state,s,list,series,frame=pivot_run(id,4)
    check(#list==N_BANNERS[id],id..": "..#list.." banners")
    local widest=0
    for _,it in ipairs(list) do
        local c=it.config.environment_animation
        local A=c.amplitude
        local peak,jump=0,0
        local x=series[it]
        for k=1,#x do
            peak=math.max(peak,math.abs(x[k]))
            if k>1 then jump=math.max(jump,math.abs(x[k]-x[k-1])) end
        end
        check(it.class==nil and it.native~=nil and it.pivot~=nil,id..": a banner is not a class (never thinned, hidden or lifted), sweeps natively and has a pivot")
        check(peak>=.1*A and peak<=cheer.FLUTTER_MAX*A+1e-9,string.format("%s: the extra sway is between a tenth and %.1f of the banner's own amplitude (%.3f of %.2f rad)",id,cheer.FLUTTER_MAX,peak,A))
        -- smooth: from one frame to the next the extra sway changes by far less than a hop (derivative bound: the swell's rise plus the fastest of the two terms)
        check(jump<=.25*A,string.format("%s: no jump in the extra sway (%.4f rad of %.2f rad per frame)",id,jump,A))
        check(math.abs(x[1])<=.05*A,id..": it starts from nothing, not with a pop ("..string.format("%.4f",x[1])..")")
        widest=math.max(widest,peak/A)
    end
    check(widest>=.2,id..": at its best a banner sways at least a fifth of its own amplitude extra ("..string.format("%.2f",widest)..")")
    -- nothing of the native animation was touched: no restart for the flutter (the sweeps started once each, at the first frames), the other props' pivots never turned
    local starts=0
    for _,a in ipairs(animations) do if a.playback==go.PLAYBACK_ONCE_FORWARD and a.property=="euler.y" then starts=starts+1 end end
    for _,it in ipairs(list) do check(cancelled[it.id]==nil,id..": the native sweep of a banner was never cancelled or restarted while the arena cheered") end
    for _,it in ipairs(state.objects) do
        if not it.banner and it.pivot then check(rotations[it.pivot]==nil,id..": the pivot of a prop that is not a banner was never turned ("..tostring(it.config.asset)..")") end
    end
    -- the swell has gone: every banner's pivot is back at its own rotation, once
    for _=1,60*9 do frame() end
    for _,it in ipairs(list) do
        check(it.fluttering==false and rotations[it.pivot].ay==it.base.ay,id..": nine seconds later a banner's pivot is back at its own rotation")
    end
end
-- reduced motion: no extra sway at all; paused: none; a restart puts the pivots back
do
    local id="cathedral_of_ash"
    prefs["accessibility.reduced_motion"]=true
    local _,_,list,series=pivot_run(id,3)
    prefs={}
    local any=0
    for _,it in ipairs(list) do for _,v in ipairs(series[it]) do if v~=0 then any=any+1 end end;check(rotations[it.pivot]==nil,"reduced motion: the pivot of a banner is never turned") end
    check(any==0,"reduced motion: no extra sway")
    local state,s,list2=pivot_run(id,1.2)
    local turned=0
    for _,it in ipairs(list2) do if it.fluttering then turned=turned+1 end end
    check(turned==#list2,"all banners flutter in the second after GO ("..turned..")")
    s.race.paused=true
    local before={}
    for _,it in ipairs(list2) do before[it]=rotations[it.pivot].ay end
    for _=1,30 do life.step(state,s,1/60) end
    for _,it in ipairs(list2) do check(rotations[it.pivot].ay==before[it],"paused: a banner's pivot stands still") end
    s.race.paused=false
    life.reset(state)
    for _,it in ipairs(list2) do check(not it.fluttering and rotations[it.pivot].ay==it.base.ay,"a restart puts the pivots back at their own rotation") end
end
-- a crowd terrace that sweeps by itself (Cathedral's native terraces) does not take the arena's swell (AP-17: the crowd answers by groups), a prop that is not a crowd does (the same music gain)
do
    local id="cathedral_of_ash"
    local track=require(catalog.track(id).runtime_module)
    local function entry(asset,factory) return {id=asset,asset=asset,factory=factory,position={track.points[1].x+20,0,track.points[1].z},yaw=0,environment_animation={type="sweep",amplitude=.3,speed=.5,axis="y",music_gain=.6}} end
    animations={}
    local state=life.new({entry("crowd-cath-a","#env_crowd_cath_a"),entry("cath-lantern-hang","#env_cath_lantern_hang")},vmath.vector4(.3,.3,.4,1),nil,{})
    local terrace,lantern=state.objects[1],state.objects[2]
    check(terrace.class=="crowd" and lantern.class==nil and not terrace.banner and not lantern.banner,"a crowd terrace is a crowd, a lantern is neither a crowd nor a banner")
    local s=life_session(track,track.points[track.spawns[1].node])
    local t=0
    local function run(frames_) for _=1,frames_ do t=t+1/60;s.clock.time=t;s.race.elapsed=s.race.elapsed+1/60;life.step(state,s,1/60) end end
    run(30)
    local function extent(item) for k=#animations,1,-1 do local a=animations[k];if a.target==item.id and a.playback==go.PLAYBACK_ONCE_FORWARD then return -a.to end end end
    local e_lantern=extent(lantern)
    check(extent(terrace)==nil,"a crowd terrace is never swung as one block: its people move on their own (crowd.vp)")
    s.race.go_serial=1
    run(60)
    check(extent(terrace)==nil,"nor while the arena cheers")
    check(extent(lantern)>e_lantern*1.1,"a sweeping lantern with the same music gain widens with the swell ("..string.format("%.1f to %.1f",e_lantern,extent(lantern))..")")
end
-- Iron Chorus and Thunderforge have no banner: the same swell, no pivot turned
for _,id in ipairs({"iron_chorus","machine_reign"}) do
    local state,_,list=pivot_run(id,3)
    check(#list==0,id..": no banner")
    local turned=0
    for _,it in ipairs(state.objects) do if it.pivot and (rotations[it.pivot]~=nil or it.fluttering) then turned=turned+1 end end
    check(turned==0,id..": no pivot was turned by the swell")
end

-- 6. Nothing reaches the road: the widest sweep of every banner (its own amplitude plus the flutter's largest extra, 1.6 times in all) stays well clear of the road's edge in plan. The cloth is 2.6 m (Cathedral), 3.7 m (Frostfire) and 3.0 m (Razorline)
--    long from its pole (the models' own extents, pinned against the GLB files in tests/test_vfx_stage.py) and hangs high above the ground.
local LENGTH={["cath-flag-a"]=2.62,["cath-flag-b"]=2.62,["ff-flag-a"]=3.72,["ff-flag-b"]=3.72,["riot-flag-a"]=3.0,["riot-flag-b"]=3.0}
local function segment(px,pz,ax,az,bx,bz,wa,wb)
    local dx,dz=bx-ax,bz-az;local l2=dx*dx+dz*dz
    local t=l2>0 and math.max(0,math.min(1,((px-ax)*dx+(pz-az)*dz)/l2)) or 0
    local cx,cz=ax+t*dx,az+t*dz
    return math.sqrt((px-cx)^2+(pz-cz)^2),(wa+(wb-wa)*t)/2
end
for _,id in ipairs({"razorline_riot","cathedral_of_ash","frostfire_run"}) do
    local track=require(catalog.track(id).runtime_module)
    local pts=track.points
    local worst0,worst1=1e9,1e9
    for _,e in ipairs(banners_of(id)) do
        local L=LENGTH[e.asset]
        check(L~=nil,id..": the length of "..e.asset.." is known")
        local function clearance(A)
            local worst=1e9
            for k=0,24 do
                local phi=-A+2*A*k/24
                local tx=e.position[1]+L*math.cos((e.yaw or 0)+phi);local tz=e.position[3]-L*math.sin((e.yaw or 0)+phi)
                for i=1,#pts do
                    local a,b=pts[i],pts[i%#pts+1]
                    local d,half=segment(tx,tz,a.x,a.z,b.x,b.z,a.width or track.width,b.width or track.width)
                    if d-half<worst then worst=d-half end
                end
            end
            return worst
        end
        local A=e.environment_animation.amplitude or .4
        worst0=math.min(worst0,clearance(A));worst1=math.min(worst1,clearance(A*(1+cheer.FLUTTER_MAX)))
    end
    check(worst1>=3,string.format("%s: at the widest sweep the nearest banner tip stays %.1f m clear of the road's edge (%.1f m without the flutter)",id,worst1,worst0))
    check(worst0-worst1<=1.5,id..": the flutter takes at most 1.5 m of the clearance away ("..string.format("%.2f",worst0-worst1)..")")
end

print(string.format("vfx_stage PASS: %d checks",checks))
