-- S4-17/S4-18 follow-up (named exception S4-E4): the Riff Rewind playback's own sounds (game/core/rewind/audio.lua) use the models of the race for the drift loop, the flight loop and the landing.
-- Before: the drift loop and the flight loop were switched on and off by the frame (0.3 and 0.35 of the vehicle mix), and EVERY touch-down played `landing_medium` at 0.4, whatever the impact and however
-- often the kart touched down. What is tested: a drift swells and dies away and follows the slide, a flight swells and dies away, a touch-down is one landing by its impact, contact flutter is one
-- landing, a cut resets everything, slow motion and the fade-in do not break it, and the playback never writes into the recorded kart.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
hash=function(s) return s end
local started=0
sound={set_group_gain=function() end,pause=function() end,play=function() started=started+1;return started end,stop=function() end,set_gain=function() end,set_pan=function() end}
go={set=function() end}
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function near(a,b,eps) return math.abs(a-b)<=(eps or 1e-9) end
local DT=1/60

local audio=require "game.core.audio.service"
local voices=audio.voices
local rewind_audio=require "game.core.rewind.audio"
local air=require "game.core.audio.air"
local slide=require "game.core.audio.slide"
local catalog=require "game.content.catalog"
local overlay=require "game.core.overlay"
local runtime=require "game.main.runtime"
local harness=require "tests.lap_harness"

local item=catalog.track("razorline_riot")
local world=overlay.apply(catalog.world(item.world_id).config,item.overlay)
local track=require(item.runtime_module)

-- a playback scene: a real session (the engine layer of the playback needs one) whose first kart the test scripts frame by frame
local function new_playback()
    audio.attach("race","main:/main#")
    local scene=runtime.new(world,track,harness.environment(track))
    local k=scene.karts[1]
    k.x,k.y,k.z,k.yaw,k.vx,k.vz,k.speed=0,.28,0,0,0,30,30
    k.grounded,k.airtime,k.drifting,k.drift_tier,k.throttle,k.brake=true,0,false,0,1,0
    local p={scene=scene,index=1,clip={driver=1,kind="jump",time=1e9},intro=2,speed=1,time=0,fade=1}
    local state=rewind_audio.new()
    local log={landings={},gain={},drift={},flight={},stops={drift=0,wind=0},biggest={drift=0,wind=0}}
    local real_sfx,real_start,real_gain,real_stop=audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop
    local handles,last={}, {}
    audio.play_sfx=function(id,o) if id:find("^landing_") then log.landings[#log.landings+1]={id=id,gain=o and o.gain,t=p.time} end;return real_sfx(id,o) end
    audio.start_loop=function(id,owner) local h=real_start(id,owner);if h then handles[h]=id end;return h end
    audio.set_loop_gain=function(h,g,...) local id=handles[h];if id=="drift_loop" or id=="airtime" then local key=id=="drift_loop" and "drift" or "wind";log.current=log.current or {};log.current[key]=g;last[key]=g end;return real_gain(h,g,...) end
    audio.stop_loop=function(h,...) local id=handles[h];if id=="drift_loop" then log.stops.drift=log.stops.drift+1;log.drift_stop_level=last.drift elseif id=="airtime" then log.stops.wind=log.stops.wind+1;log.wind_stop_level=last.wind end;return real_stop(h,...) end
    local prev={drift=0,wind=0}
    local function frame(script)
        p.time=p.time+DT*p.speed
        if script then script(k,p) end
        log.current={}
        rewind_audio.step(state,p,DT)
        for _,key in ipairs({"drift","wind"}) do
            local g=log.current[key] or 0
            local d=math.abs(g-prev[key]);if d>log.biggest[key] then log.biggest[key]=d end
            prev[key]=g
            log[key=="drift" and "drift" or "flight"][#log[key=="drift" and "drift" or "flight"]+1]=g
        end
    end
    local function done() audio.play_sfx,audio.start_loop,audio.set_loop_gain,audio.stop_loop=real_sfx,real_start,real_gain,real_stop;audio.detach("race") end
    return p,k,state,log,frame,done
end
local function copy(t) local c={};for key,v in pairs(t) do c[key]=v end return c end
local function sliding(k,share) k.vx=k.speed*share;k.vz=k.speed*math.sqrt(1-share*share) end

-- driving on the ground: nothing of a drift, a flight or a landing
do
    local p,k,state,log,frame,done=new_playback()
    for _=1,300 do frame() end
    check(#log.landings==0 and log.stops.drift==0 and log.stops.wind==0 and log.biggest.drift==0 and log.biggest.wind==0,"driving on the ground: no drift loop, no flight loop, no landing")
    done()
end
-- a drift: it swells in, follows the slide, dies away at the end and is stopped when silent; the scene's kart is never written
do
    local p,k,state,log,frame,done=new_playback()
    local before=copy(k)
    for i=1,720 do
        frame(function(kk) local on=i>60 and i<=420;kk.drifting=on;kk.drift_tier=on and 3 or 0;if on then sliding(kk,.1) else kk.vx,kk.vz=0,kk.speed end end)
    end
    local peak=0;for _,g in ipairs(log.drift) do peak=math.max(peak,g) end
    check(peak>.1 and peak<=.3*.72+1e-9,"a drift is heard at the level of the playback mix ("..peak..")")
    check(log.drift[61]<.05,"it begins quietly (first frame "..log.drift[61]..")")
    check(log.biggest.drift<=.03,"and no frame moves it by more than 0.03 (the old switch jumped by 0.216) ("..log.biggest.drift..")")
    check(log.stops.drift==1 and (log.drift_stop_level or 1)<=.003,"one voice, stopped only when it has died away ("..tostring(log.drift_stop_level)..")")
    check(log.drift[719]==0,"and nothing is left")
    -- the playback only reads the recorded kart: the fields the playback owns (position, speed, grounded, tier, airtime) are what the script left them
    check(k.x==before.x and k.z==before.z and k.speed==before.speed and k.yaw==before.yaw and k.drift_tier==0 and k.airtime==before.airtime,"the playback writes nothing into the kart it plays")
    done()
end
-- the drift follows the slide: a drift that slides hard is louder than one that does not slide
do
    local function steady(share)
        local p,k,state,log,frame,done=new_playback()
        for i=1,300 do frame(function(kk) kk.drifting=true;kk.drift_tier=3;sliding(kk,share) end) end
        local g=log.drift[#log.drift];done();return g
    end
    local a,b,c=steady(0),steady(.04),steady(.12)
    check(a>0 and a<b and b<c,"the level follows the slide: "..string.format("%.3f %.3f %.3f",a,b,c))
end
-- a flight: the loop begins after 0.4 s, swells, dies away at the touch-down
do
    local p,k,state,log,frame,done=new_playback()
    for i=1,540 do
        frame(function(kk)
            local t=i*DT
            if t>2 and t<3.4 then kk.grounded=false;kk.airtime=t-2;kk.y=.28+8*(t-2)-4.9*(t-2)^2 elseif t>=3.4 then kk.grounded=true;kk.airtime=0;kk.y=.28 end
        end)
    end
    check(log.flight[math.floor(2.3*60)]==0 and log.flight[math.floor(2.8*60)]>0,"the flight loop begins after 0.4 s in the air")
    check(log.biggest.wind<=.1,"swelling and dying away: no step above 0.1 (the old switch: 0.25) ("..log.biggest.wind..")")
    check(log.stops.wind==1 and (log.wind_stop_level or 1)<=.011,"one loop, stopped only when silent ("..tostring(log.wind_stop_level)..")")
    done()
end
-- a touch-down: one landing, by its impact; the vertical speed is derived from the height, as the particles of the playback do
do
    local function landing_after(fall_speed)
        local p,k,state,log,frame,done=new_playback()
        local y=3
        for i=1,300 do
            frame(function(kk)
                if i<30 then kk.grounded=true;kk.y=.28;kk.airtime=0
                elseif y>.28 and i<260 then kk.grounded=false;y=math.max(.28,y-fall_speed*DT);kk.y=y;kk.airtime=(i-30)*DT
                else kk.grounded=true;kk.y=.28;kk.airtime=0 end
            end)
        end
        local out=log.landings;done();return out
    end
    local hard=landing_after(11)
    check(#hard==1 and hard[1].id=="landing_heavy","a fall at 11 m/s: one heavy landing ("..#hard..")")
    check(near(hard[1].gain,.5*air.landing_gain(11),.5*.2),"as loud as its impact, within the error of a height difference per frame ("..hard[1].gain.." for "..(.5*air.landing_gain(11))..")")
    local soft=landing_after(3)
    check(#soft==1 and soft[1].id=="landing_light" and soft[1].gain<hard[1].gain,"a fall at 3 m/s: a lighter and quieter one ("..#soft..")")
end
-- contact flutter: six touch-downs in 0.6 s are ONE landing (the old playback played six)
do
    local p,k,state,log,frame,done=new_playback()
    local touchdowns=0
    for i=1,300 do
        frame(function(kk)
            local phase=(i-60)%6
            if i>=60 and i<96 then
                local wasg=kk.grounded
                kk.grounded=phase>=3;kk.y=kk.grounded and .28 or .6;kk.airtime=kk.grounded and 0 or .12
                if kk.grounded and not wasg then touchdowns=touchdowns+1 end
            else kk.grounded=true;kk.y=.28;kk.airtime=0 end
        end)
    end
    check(touchdowns>=5,"the kart touches down "..touchdowns.." times in 0.6 s")
    check(#log.landings<=1,"and the playback plays at most one landing for it ("..#log.landings..")")
    done()
end
-- a cut: the next clip begins with nothing of the last one; a touch-down right after a cut is not a landing of the old flight
do
    local p,k,state,log,frame,done=new_playback()
    for i=1,120 do frame(function(kk) kk.grounded=false;kk.airtime=i*DT;kk.y=3 end) end
    check(state.wind~=nil,"in a flight the loop runs")
    p.index=2
    frame(function(kk) kk.grounded=true;kk.airtime=0;kk.y=.28 end)
    check(#log.landings==0,"a cut: the touch-down at the first frame of the next clip is no landing")
    for _=1,60 do frame() end
    check(state.wind==nil and state.drift==nil,"and the loops of the clip before are gone")
    done()
end
-- slow motion and the fade-in
do
    local p,k,state,log,frame,done=new_playback()
    p.speed=.5
    for i=1,200 do frame(function(kk) kk.drifting=i>40 and i<120;kk.drift_tier=2;sliding(kk,.1) end) end
    check(log.biggest.drift<=.02,"in slow motion the drift is just as smooth ("..log.biggest.drift..")")
    p.intro=.5
    local ok=pcall(function() for _=1,10 do frame() end end)
    check(ok,"the fade-in (no sound yet) does not raise")
    done()
end

print("AUDIO REWIND PASS: "..checks.." checks")
