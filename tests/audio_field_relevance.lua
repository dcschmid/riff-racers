-- S4-15: twelve drivers. Which rivals get a voice (game/core/audio/field.lua, used by engine.lua), how a voice comes and goes, and what happens under overload.
-- Four parts: (1) the model's rules; (2) scripted fields (start grid, a jittering pair, an overtake, a distant field, a leaving rival, an arrival) on the real engine module with a service
-- stand-in that records every command; (3) overload on the REAL service and voice registry with counting natives; (4) the recorded field of a real race against the rule it replaced.
-- SKIP_REAL_LAP=true skips part 4's long replay (second interpreter lane).
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local checks=0
local function check(v,m) checks=checks+1;assert(v,m) end
local function near(a,b,tol) return math.abs(a-b)<=tol end
local DT=1/60

-- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- the service stand-in: every voice has a gain, and every command is logged with the frame it was given in
local frame=0
local stub={voices={active={}},serial=0,log={},starts=0,stops=0,live_peak=0}
function stub.start_loop(id,owner)
    local same=0;for _,h in pairs(stub.voices.active) do if h.id==id then same=same+1 end end
    local def=require("game.content.audio.sounds")[id]
    if def and same>=def.max_voices then stub.refused=(stub.refused or 0)+1;return nil end            -- the registry's rule: at most max_voices of one sound
    stub.serial=stub.serial+1;stub.starts=stub.starts+1
    local h={serial=stub.serial,id=id,owner=owner,gain=0,pitch=1,pan=0,born=frame,gains={}}
    stub.voices.active[h.serial]=h
    local n=0;for _ in pairs(stub.voices.active) do n=n+1 end
    if n>stub.live_peak then stub.live_peak=n end
    return h
end
function stub.stop_loop(h) if h and stub.voices.active[h.serial]==h then stub.stops=stub.stops+1;h.ended=frame;stub.voices.active[h.serial]=nil;h.last_gain=h.gain end end
function stub.set_loop_gain(h,v) if h then h.gain=v;h.gains[#h.gains+1]=v end end
function stub.set_loop_pitch(h,v) if h then h.pitch=v end end
function stub.set_loop_pan(h,v) if h then h.pan=v end end
package.loaded["game.core.audio.service"]=stub
local engine=require "game.core.audio.engine"
local field=require "game.core.audio.field"
local L=require "game.core.audio.listener"
local registry=require "game.content.audio.sounds"

-- the camera: looking along +z from 10 m behind the kart (the game's chase camera, level)
local function orientation(heading)          -- the same independent construction as tests/audio_spatial_engine.lua: the camera looks along the horizontal heading
    local fx,fz=math.sin(heading),math.cos(heading)
    local rx,rz=-fz,fx
    local m={{rx,0,-fx},{0,1,0},{rz,0,-fz}}               -- columns: right, up, back
    local trace=m[1][1]+m[2][2]+m[3][3]
    if trace>0 then local s=math.sqrt(trace+1)*2;return {w=s/4,x=(m[3][2]-m[2][3])/s,y=(m[1][3]-m[3][1])/s,z=(m[2][1]-m[1][2])/s} end
    if m[1][1]>m[2][2] and m[1][1]>m[3][3] then local s=math.sqrt(1+m[1][1]-m[2][2]-m[3][3])*2;return {w=(m[3][2]-m[2][3])/s,x=s/4,y=(m[1][2]+m[2][1])/s,z=(m[1][3]+m[3][1])/s} end
    if m[2][2]>m[3][3] then local s=math.sqrt(1+m[2][2]-m[1][1]-m[3][3])*2;return {w=(m[1][3]-m[3][1])/s,x=(m[1][2]+m[2][1])/s,y=s/4,z=(m[2][3]+m[3][2])/s} end
    local s=math.sqrt(1+m[3][3]-m[1][1]-m[2][2])*2;return {w=(m[2][1]-m[1][2])/s,x=(m[1][3]+m[3][1])/s,y=(m[2][3]+m[3][2])/s,z=s/4}
end
local camera={x=0,y=5,z=-10,heading=0}
go={get_world_position=function() return {x=camera.x,y=camera.y,z=camera.z} end,
    get_world_rotation=function() return orientation(camera.heading) end}

-- a session of twelve karts, built by hand: the engine reads positions, speeds and the entry of every kart (the entries are copies of one real entry; only the pitch profile matters here)
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world';local track=require 'game.worlds.metal.track'
local real
harness.run{world=world,track=track,laps=1,max_time=2,on_tick=function(s,_k,tick) if not real and tick>=5 then real=s end end}
check(real and #real.karts>=2,"a real session to take the entries and the tuning from")
local function twelve()
    local s={mode="race",karts={},entries={},profiles={},race={paused=false}}
    for i=1,12 do
        local src=real.karts[(i-1)%#real.karts+1]
        local k={};for key,v in pairs(src) do k[key]=v end
        k.x,k.z,k.vx,k.vz,k.speed,k.yaw=1e5+i*100,1e5,0,0,0,0
        s.karts[i]=k;s.entries[i]=real.entries[(i-1)%#real.entries+1];s.profiles[i]=real.profiles[(i-1)%#real.profiles+1]
    end
    return s
end
local function place(s,i,x,z,vx,vz) local k=s.karts[i];k.x,k.z,k.vx,k.vz=x,z,vx or 0,vz or 0;k.speed=math.sqrt((vx or 0)^2+(vz or 0)^2) end
local function reset_stub() for id in pairs(stub.voices.active) do stub.voices.active[id]=nil end;stub.starts,stub.stops,stub.live_peak,stub.refused=0,0,0,0 end
local function step(state,s,frames,each)
    for i=1,frames do
        frame=frame+1
        if each then each(i) end
        L.sync(L.main,s.karts[1],false)
        engine.step(state,s,DT)
    end
end
local function voiced(state)
    local list={};for id,h in pairs(state.opponents) do list[#list+1]=id end;table.sort(list);return list
end
local function live_rival_voices() local n=0;for _,h in pairs(stub.voices.active) do if h.id=="engine_opponent" then n=n+1 end end;return n end

-- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- 1. the rules of the model ---------------------------------------------------------------------------------------------------------------------------------------------------------------
check(field.VOICES==4 and field.SPARE==2 and field.MAX_VOICES==6,"four rival voices at full level, two spare for the ones fading out")
check(registry.engine_opponent.max_voices==field.MAX_VOICES,"the sound's own voice limit is the model's maximum ("..tostring(registry.engine_opponent.max_voices)..")")
check(registry.engine_opponent.priority<registry.engine_low.priority and registry.engine_opponent.priority<registry.engine_high.priority,"a rival is evicted before the player's engine layers")
check(field.level(0,1)==1 and field.level(field.RANGE,1)==0 and field.level(field.RANGE*2,1)==0,"the level is 1 at the kart and 0 at the end of the range")
check(near(field.level(21,1),.25,1e-9) and near(field.level(21,.2),.05,1e-9),"half the range is a quarter of the level; behind the listener a fifth of it")
do
    local last=2;for d=0,60,.5 do local v=field.level(d,1);check(v<=last and v>=0,"the level never rises with the distance");last=v end
end
check(field.score(.4,false,30)==.4 and near(field.score(.4,true,30),.4+field.HOLD,1e-12),"a rival with a voice counts HOLD more than its level")
check(near(field.score(.4,false,5),.4+field.TIER,1e-12) and near(field.score(.4,true,12),.4+field.HOLD+field.TIER,1e-12),"a rival inside 12 m counts TIER more")
check(near(field.score(.4,false,13),.4+field.TIER/2,1e-12) and near(field.score(.4,false,14),.4,1e-12) and field.immediate(20)==0,"between 12 and 14 m the tier falls to zero, linearly")
check(field.NEAR_OUT>field.NEAR_IN and engine.NEAR==field.NEAR_IN,"the tier is complete up to the distance the field counters call near")
do      -- the guarantee of the tier: a rival inside 12 m, even directly behind the camera (the quietest side), outranks every rival beyond 12.5 m, even one that has a voice and is in front
    local worst=true
    for d_in=0,11.99,.5 do
        for d_out=12.5,34,.5 do
            local inside=field.score(field.level(d_in,1-L.BEHIND),false,d_in)
            local outside=field.score(field.level(d_out,1),true,d_out)
            if not (inside>outside) then worst=false end
        end
    end
    check(worst,"a rival inside 12 m (even behind the camera) outranks every holder beyond 12.5 m")
end
check(field.HOLD>0 and field.HOLD<=.3,"the hold bonus is a bias, not a lock (a rival at the full level beats any holder by more than that)")
do
    local a,b={id=1,d=5,score=.5},{id=2,d=4,score=.4}
    check(field.better(a,b) and not field.better(b,a),"a higher score ranks first")
    local c,e={id=3,d=4,score=.5},{id=4,d=5,score=.5}
    check(field.better(c,e) and not field.better(e,c),"equal scores: the nearer first")
    local f,g={id=5,d=4,score=.5},{id=6,d=4,score=.5}
    check(field.better(f,g) and not field.better(g,f),"equal scores and distances: the lower id first (deterministic)")
    check(not field.better(a,a),"a rival is not better than itself (a strict order)")
end
do
    local v=0;for _=1,100 do v=field.fade(v,true,DT) end
    check(v==1,"a wanted rival fades in to 1")
    local t=0;v=0;while v<1 do v=field.fade(v,true,DT);t=t+DT end
    check(near(t,field.FADE_IN,DT*1.5),"the fade-in takes FADE_IN seconds ("..string.format("%.3f",t)..")")
    t=0;v=1;while v>0 do v=field.fade(v,false,DT);t=t+DT end
    check(near(t,field.FADE_OUT,DT*1.5),"the fade-out takes FADE_OUT seconds ("..string.format("%.3f",t)..")")
    check(field.fade(.5,true,0)==.5 and field.fade(.5,false,0)==.5,"no time, no change")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- 2. scripted fields ----------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function new_state(s) reset_stub();L.main=L.new();return engine.new(s,1) end
local function aim(s,x,z) local k=s.karts[1];k.x,k.z,k.vx,k.vz,k.speed,k.yaw,k.throttle,k.boost_time,k.grounded=x,z,0,0,0,0,0,0,true;camera.x,camera.z=x,z-10 end

-- 2a. the start grid: two columns, twelve rows 8 m apart, the player in the middle of the field (row 6 left)
do
    local s=twelve();local state=new_state(s)
    for i=1,12 do local row=math.floor((i-1)/2);place(s,i,(i%2==1) and -2.5 or 2.5,-row*8) end
    aim(s,-2.5,-5*8)
    s.karts[1].x,s.karts[1].z=-2.5,-40
    camera.x,camera.z=-2.5,-50
    step(state,s,90)
    check(#voiced(state)==field.VOICES,"a start grid with eight rivals in earshot: exactly "..field.VOICES.." rival voices ("..#voiced(state)..")")
    check(live_rival_voices()==field.VOICES,"and no more voices than that are alive ("..live_rival_voices()..")")
    -- the four chosen are the four loudest
    local levels={}
    for i=2,12 do
        local o=s.karts[i];local d,lat=L.locate(L.main,o.x,o.z)
        levels[#levels+1]={id=i,level=field.level(d,L.behind_factor(L.main,o.x,o.z,L.BEHIND)),d=d}
    end
    table.sort(levels,function(a,b) return a.level>b.level end)
    local chosen={};for _,id in ipairs(voiced(state)) do chosen[id]=true end
    for n=1,field.VOICES do check(chosen[levels[n].id],"rival "..levels[n].id.." is one of the four loudest and has a voice") end
    -- the nearest rival (and every rival within 12 m) is among them
    local nearest=levels[1]
    for _,c in ipairs(levels) do if c.d<=engine.NEAR then check(chosen[c.id],"the immediate opponent "..c.id.." ("..string.format("%.1f",c.d).." m) has a voice") end end
    check(state.field.swaps==0,"a standing grid never changes hands ("..state.field.swaps..")")
    -- each voice came in softly: its first gains rise from nothing, in steps no bigger than DT/FADE_IN of its level
    for _,h in pairs(stub.voices.active) do if h.id=='engine_opponent' then
        check(h.gains[1]<=h.gains[#h.gains]*(DT/field.FADE_IN)*1.01+1e-9,"voice "..tostring(h.owner).." starts at "..string.format("%.4f",h.gains[1]).." of its final "..string.format("%.4f",h.gains[#h.gains]))
        local worst=0;for n=2,#h.gains do worst=math.max(worst,math.abs(h.gains[n]-h.gains[n-1])) end
        check(worst<=h.gains[#h.gains]*(DT/field.FADE_IN)*1.05+1e-9,"voice "..tostring(h.owner).." never steps more than one fade step ("..string.format("%.5f",worst)..")")
    end end
end

-- 2b. two rivals of about the same loudness that trade places all the time: nobody swaps voices back and forth
local function jitter_run(hold)
    local saved=field.HOLD;field.HOLD=hold
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=4,12 do place(s,i,1e5+i,1e5) end                   -- the others are far away
    -- three steady rivals at 6, 9 and 12 m ahead, a fourth and a fifth that weave around the fourth place: 21 m +- 1.5 m, in antiphase, at 0.7 Hz (a pair side by side that gains and loses
    -- a little all the time: the level ratio between the two never leaves 1 +- 1/3, the swing the hold bonus is made for)
    place(s,2,0,6);place(s,3,0,9);place(s,4,0,12)
    step(state,s,60)
    local before=state.field.swaps
    step(state,s,60*20,function(i)
        local t=i/60
        place(s,5,2,21+1.5*math.sin(2*math.pi*.7*t));place(s,6,-2,21-1.5*math.sin(2*math.pi*.7*t))
        place(s,7,1e5+7,1e5)
    end)
    local swaps=state.field.swaps-before
    field.HOLD=saved
    return swaps,state
end
do
    local plain,_=jitter_run(0)
    local held,state=jitter_run(field.HOLD)
    check(plain>=10,"without the hold bonus the pair swaps voices over and over ("..plain.." swaps in 20 s)")
    check(held<=1,"with the hold bonus they do not ("..held.." swaps in 20 s)")
    check(#voiced(state)==field.VOICES,"the four voices are all in use")
end

-- 2c. an overtake: a rival from behind passes the player at 2 m; the rival keeps ONE voice all through (no restart), its pan crosses, its level never jumps
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    place(s,2,3,-30,0,12)                                   -- 12 m/s faster than the (standing) player: it needs 5 s to arrive at the player and passes it
    step(state,s,10)
    local first=state.opponents[2]
    check(first~=nil and first.gain<field.level(30,1) and first.gain>.5*field.level(30,1),"30 m behind: in earshot, quiet, a little quieter than the same distance ahead ("..(first and string.format("%.4f",first.gain) or "nil").." of "..string.format("%.4f",field.level(30,1))..")")
    local worst,restarts,seen=0,0,nil
    local previous
    step(state,s,60*6,function(i)
        local k=s.karts[2];k.z=k.z+12*DT
        if state.opponents[2] and previous and state.opponents[2]~=previous then restarts=restarts+1 end
        if state.opponents[2] then previous=state.opponents[2] end
    end)
    check(restarts==0,"the passing rival never restarts its voice")
    check(state.field.starts==1,"the passing rival started ONE voice in all ("..state.field.starts..")")
    local h=previous
    check(h and #h.gains>10,"the rival has a voice that was steered all through the pass")
    local worst_step=0
    for n=2,#h.gains do worst_step=math.max(worst_step,math.abs(h.gains[n]-h.gains[n-1])) end
    check(worst_step<.1,"its level never jumps (largest step "..string.format("%.4f",worst_step)..")")
end

-- 2d. a distant field: eleven rivals beyond the range need no voice and cost no start
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=2,12 do place(s,i,60+i*10,60) end
    step(state,s,240)
    check(state.field.starts==0 and live_rival_voices()==0 and #voiced(state)==0,"a field out of earshot: no rival voice at all ("..state.field.starts.." starts)")
    check(state.field.in_range_peak==0,"nothing in range")
end

-- 2e. a rival arrives and fades in; another leaves the range and fades out
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=2,12 do place(s,i,1e5+i*10,1e5) end
    place(s,2,0,40)                                         -- just out of the entering radius (34 m)
    step(state,s,30)
    check(state.opponents[2]==nil,"40 m: not considered")
    s.karts[2].z=30
    step(state,s,2)
    local h=state.opponents[2]
    check(h~=nil,"30 m ahead: considered, the voice has started")
    step(state,s,15)
    check(h.gain<=field.level(30,1)+1e-9 and h.gain>0,"and it plays the level of its distance")
    -- it drives away to 50 m: the voice is kept to 42 m and goes out with the curve (level 0 there), then ends
    for n=1,200 do s.karts[2].z=s.karts[2].z+.2;step(state,s,1) end
    check(state.opponents[2]==nil and stub.voices.active[h.serial]==nil,"out of range: the voice has ended")
    check(live_rival_voices()==0,"no rival voice is left alive")
    check(state.field.leaves>=1,"counted as a rival that left the range")
end

-- 2f. five rivals appear around the player one after another and push each other out: never more than the maximum alive, the leavers fade
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=2,12 do place(s,i,1e5+i*10,1e5) end
    local dist={30,26,22,18,14,10,6}
    local order={2,3,4,5,6,7,8}
    local peak=0
    for n=1,#order do
        place(s,order[n],0,dist[n])
        step(state,s,25,function() local c=live_rival_voices();if c>peak then peak=c end end)
        check(live_rival_voices()<=field.MAX_VOICES,"never more than "..field.MAX_VOICES.." rival voices alive (arrival "..n..": "..live_rival_voices()..")")
    end
    step(state,s,60,function() local c=live_rival_voices();if c>peak then peak=c end end)
    check(live_rival_voices()==field.VOICES,"in the end the four loudest have the voices ("..live_rival_voices()..")")
    check(peak<=field.MAX_VOICES,"the peak of rival voices stayed within the maximum ("..peak..")")
    local chosen={};for _,id in ipairs(voiced(state)) do chosen[id]=true end
    check(chosen[8] and chosen[7] and chosen[6] and chosen[5],"the four nearest ones (8, 7, 6, 5) have them")
    check(state.field.swaps>=3,"the three that were pushed out were counted as swaps ("..state.field.swaps..")")
    check(stub.stops==state.field.starts-live_rival_voices(),"every rival start but the live ones has ended exactly once ("..state.field.starts.." starts, "..stub.stops.." stops, "..live_rival_voices().." alive)")
end

-- 2g. the nearest rival is never without a voice for longer than its fade-in, whatever the others do (the immediate opponent is always audible)
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=2,12 do place(s,i,1e5+i*10,1e5) end
    for i=2,6 do place(s,i,(i-4)*3,18+i) end
    step(state,s,60)
    place(s,7,1.5,3)                                        -- an opponent right beside the player
    local missing=0
    step(state,s,60,function() local h=state.opponents[7];if not h then missing=missing+1 end end)
    check(missing<=1,"the rival that arrives at 3 m has its voice at once ("..missing.." frames without)")
    local h=state.opponents[7]
    check(h and h.gain>=.3*field.level(3.2,1),"and it is loud after the fade-in ("..tostring(h and string.format("%.3f",h.gain))..")")
    check(live_rival_voices()<=field.MAX_VOICES,"within the voice maximum")
end

-- 2g2. immediate opponents come first: a rival that comes within 12 m takes a voice from a holder that is farther, however long that one has had it, and the edge is continuous
do
    local s=twelve();local state=new_state(s)
    aim(s,0,0)
    for i=2,12 do place(s,i,1e5+i*10,1e5) end
    for i=2,5 do place(s,i,(i-3)*3,16+i) end                -- four holders 18 to 21 m ahead
    step(state,s,120)
    check(#voiced(state)==4 and state.opponents[6]==nil,"four holders at about 20 m")
    place(s,6,1,11.5)                                       -- a fifth rival 11.5 m away: an immediate opponent, only a little louder than a holder at 18 m plus the hold bonus
    step(state,s,2)
    check(state.opponents[6]~=nil,"the immediate opponent has its voice within two frames")
    check(live_rival_voices()<=field.MAX_VOICES,"and the voices stay within the maximum")
    -- it weaves between 11 m and 13.5 m: it stays an immediate opponent (the edge is at 12 m in, 14 m out) and keeps its voice
    local swaps=state.field.swaps
    step(state,s,300,function(i) place(s,6,1,12.25+1.25*math.sin(i/9)) end)
    check(state.field.swaps==swaps and state.opponents[6]~=nil,"weaving between 11 m and 13.5 m it keeps its voice ("..(state.field.swaps-swaps).." swaps)")
end

-- 2h. coop: the second human's kart is no rival, the distance counts to the nearer of the two humans
do
    local s=twelve();s.mode="coop";local state=new_state(s)
    aim(s,0,0)
    place(s,2,0,100)                                        -- the second human, far from the first
    for i=3,12 do place(s,i,1e5+i*10,1e5) end
    place(s,3,0,100+20)                                     -- a rival 20 m from the second human, 120 m from the first
    step(state,s,60)
    check(state.opponents[2]==nil,"the second human is no rival of the first")
    check(state.opponents[3]~=nil,"a rival near the second human is heard (distance to the nearer human)")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- 3. overload on the real service and the real voice registry ----------------------------------------------------------------------------------------------------------------------------
package.loaded["game.core.audio.service"]=nil;package.loaded["game.core.audio.voices"]=nil;package.loaded["game.core.audio.engine"]=nil
local played,stopped={}, {}
local next_id=0
hash=function(x) return x end
sound={set_group_gain=function() end,pause=function() end,
    play=function(url,options) next_id=next_id+1;played[#played+1]={url=url,play_id=next_id};return next_id end,
    stop=function(url,options) stopped[#stopped+1]=options and options.play_id end,
    set_gain=function() end,set_pan=function() end}
go.set=function() end
local real_audio=require "game.core.audio.service"
local real_engine=require "game.core.audio.engine"
local voices=real_audio.voices
do
    real_audio.attach("race","main:/main#")
    local s=twelve();L.main=L.new();local state=real_engine.new(s,1)
    local function rival_count() local n=0;for _,h in pairs(voices.active) do if h.id=="engine_opponent" then n=n+1 end end;return n end
    local function layer_count() local n=0;for _,h in pairs(voices.active) do if h.id=="engine_low" or h.id=="engine_high" then n=n+1 end end;return n end
    aim(s,0,0)
    for i=2,12 do place(s,i,1e5+i*10,1e5) end
    for i=2,7 do place(s,i,(i-4)*4,14+i) end
    local function go_frames(n) for _=1,n do frame=frame+1;L.sync(L.main,s.karts[1],false);real_engine.step(state,s,DT) end end
    go_frames(90)
    check(layer_count()==2,"the player's two engine layers run")
    check(rival_count()==field.VOICES,"four rival voices")
    -- the sfx category is filled to its cap by sounds of a higher priority: the rivals are the first to go, the player's engine never
    local before_denied=voices.denied.category_full
    local fillers={}
    for n=1,40 do
        local h=real_audio.start_loop("tyre_skid","filler"..n)
        if h then fillers[#fillers+1]=h end
        go_frames(1)
        check(layer_count()==2,"the player's engine layers survive the overload (filler "..n..")")
    end
    check(voices.count("sfx")<=voices.limits.sfx,"the sfx category stays within its cap ("..voices.count("sfx").."/"..voices.limits.sfx..")")
    check(voices.count()<=33,"and the managed total within 33 ("..voices.count()..")")
    check(layer_count()==2,"after the overload the player's layers are still there")
    local starts_before=state.field.starts
    go_frames(60)
    -- the rivals asked again, but not in every frame: at most one start attempt per rival per M.RETRY
    local attempts=state.failed
    go_frames(60)
    local per_second=(state.failed-attempts)
    check(per_second<=field.MAX_VOICES*(1/real_engine.RETRY)+1,"refused rival starts are retried, not repeated every frame ("..per_second.." refused in the last second)")
    -- the pressure ends: the rivals come back by themselves
    for _,h in ipairs(fillers) do real_audio.stop_loop(h) end
    go_frames(90)
    check(rival_count()>=1 and rival_count()<=field.MAX_VOICES,"when the pressure is gone the rivals have their voices again ("..rival_count()..")")
    check(layer_count()==2,"the player's layers were never touched")
    local report=voices.audit()
    check(report.without_play_id==0 and report.duplicate_components==0 and report.duplicate_owners==0,"the registry is consistent")
    -- leaving the race frees every voice: no leak, over three restarts
    for round=1,3 do
        real_audio.detach("race");check(voices.count()==0,"detaching the bank ends every voice (round "..round..": "..voices.count()..")")
        real_audio.attach("race","main:/main#")
        state=real_engine.new(s,1);L.main=L.new();go_frames(120)
        check(rival_count()==field.VOICES and layer_count()==2,"a restart brings back the four rivals and the two layers (round "..round..")")
    end
    real_audio.detach("race")
    check(voices.count()==0,"nothing is left after the last detach")
    -- co-op: two humans (karts 1 and 2), ten rivals; both players have their two layers, the rivals follow the nearer of the two humans, the budget holds under the same overload
    real_audio.attach("race","main:/main#")
    local coop=twelve();coop.mode="coop";L.main=L.new()
    local c1,c2=real_engine.new(coop,1),real_engine.new(coop,2)
    aim(coop,0,0);place(coop,2,6,0)
    for i=3,12 do place(coop,i,1e5+i*10,1e5) end
    for i=3,8 do place(coop,i,(i-5)*4,12+i) end
    for _=1,120 do frame=frame+1;L.sync(L.main,coop.karts[1],false);real_engine.step(c1,coop,DT);real_engine.step(c2,coop,DT) end
    check(layer_count()==4,"co-op: four engine layers, two for each human ("..layer_count()..")")
    check(rival_count()==field.VOICES,"co-op: four rival voices for ten rivals ("..rival_count()..")")
    check(c1.opponents[2]==nil and c1.opponents[1]==nil,"co-op: the second human is no rival")
    local filler={}
    for n=1,40 do
        filler[#filler+1]=real_audio.start_loop("tyre_skid","coop_filler"..n)
        frame=frame+1;L.sync(L.main,coop.karts[1],false);real_engine.step(c1,coop,DT);real_engine.step(c2,coop,DT)
        check(layer_count()==4,"co-op: the four layers survive the overload (filler "..n..")")
    end
    check(voices.count("sfx")<=voices.limits.sfx and voices.count()<=33,"co-op: the category and the total cap hold ("..voices.count("sfx").."/"..voices.limits.sfx..", "..voices.count()..")")
    for _,h in ipairs(filler) do real_audio.stop_loop(h) end
    real_audio.detach("race")
    check(voices.count()==0,"co-op: nothing is left after the detach")
    for _,stop in pairs(voices.stopping) do check(stop.sound~=nil,"every stop in flight is known") end
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- 4. the recorded field of a real race ----------------------------------------------------------------------------------------------------------------------------------------------------
-- tests/fixtures/audio_field_engine_iron_chorus.csv: the real chase camera and every rival within 42 m, 75 s from the start of a real twelve-driver race, 20 Hz. It is replayed (a) as it
-- was, and (b) densified: the recorded movements of the rivals, copied with time shifts and offsets into a field of eleven around the player, which is what a start grid or an overtaking
-- group looks like with the real kinematics. Both are run through the rule that was in the game until S4-15 (the nearest four by distance, hard start, hard stop) and through engine.lua.
if SKIP_REAL_LAP then print("AUDIO FIELD RELEVANCE PASS: "..checks.." checks (no recorded field)");return end
local handle=assert(io.open("tests/fixtures/audio_field_engine_iron_chorus.csv","r"),"the recorded field is missing")
local expect,ticks={},{}
for line in handle:lines() do
    if line:sub(1,1)=="#" then
        local e=line:match("^# expect (.+)$")
        if e then for key,v in e:gmatch("([%w_]+)=([^%s]+)") do expect[key]=tonumber(v) end end
    else
        local f={};for v in line:gmatch("[^,]+") do f[#f+1]=v end
        if f[1]=="L" then
            ticks[#ticks+1]={t=tonumber(f[2]),kx=tonumber(f[3]),kz=tonumber(f[4]),yaw=tonumber(f[5]),cx=tonumber(f[6]),cy=tonumber(f[7]),cz=tonumber(f[8]),
                q={x=tonumber(f[9]),y=tonumber(f[10]),z=tonumber(f[11]),w=tonumber(f[12])},rivals={}}
        elseif f[1]=="O" then
            local last=ticks[#ticks]
            assert(last and tonumber(f[2])==last.t,"a rival row follows the listener row of its tick")
            last.rivals[tonumber(f[3])]={x=tonumber(f[4]),z=tonumber(f[5]),vx=tonumber(f[6]),vz=tonumber(f[7])}
        end
    end
end
handle:close()
local rows=0;for _,t in ipairs(ticks) do for _ in pairs(t.rivals) do rows=rows+1 end end
check(#ticks==expect.listener_rows and rows==expect.rival_rows and #ticks>1000,"the recorded field is complete ("..#ticks.." ticks, "..rows.." rival rows)")

-- the tracks of the recording, relative to the player (they are only recorded while within 42 m)
local base={}
for n,t in ipairs(ticks) do
    for id,r in pairs(t.rivals) do
        base[id]=base[id] or {}
        base[id][n]={dx=r.x-t.kx,dz=r.z-t.kz,vx=r.vx,vz=r.vz}
    end
end
local base_ids={};for id,track in pairs(base) do local c=0;for _ in pairs(track) do c=c+1 end;if c>=40 then base_ids[#base_ids+1]=id end end;table.sort(base_ids)
check(#base_ids>=3,"the recording has "..#base_ids.." rivals that stay in earshot for 2 s or more")

local SUB=3                                              -- the game steps at 60 Hz, the recording is 20 Hz
local function build_frames(densify)
    local frames={}
    for n=1,#ticks-1 do
        local a,b=ticks[n],ticks[n+1]
        for sub=0,SUB-1 do
            local f=sub/SUB
            local frame={cx=a.cx+(b.cx-a.cx)*f,cy=a.cy,cz=a.cz+(b.cz-a.cz)*f,q=a.q,kx=a.kx+(b.kx-a.kx)*f,kz=a.kz+(b.kz-a.kz)*f,yaw=a.yaw,rivals={}}
            if not densify then
                for id,r in pairs(a.rivals) do
                    local rb=b.rivals[id]
                    frame.rivals[id]=rb and {x=r.x+(rb.x-r.x)*f,z=r.z+(rb.z-r.z)*f,vx=r.vx,vz=r.vz} or {x=r.x,z=r.z,vx=r.vx,vz=r.vz}
                end
            else
                for c=0,10 do                            -- eleven rivals, each the track of a recorded one with its own shift and offset
                    local source=base[base_ids[c%#base_ids+1]]
                    local shift=math.floor(c/#base_ids)*34 +(c%3)*7             -- ticks (1.7 s steps and a little more)
                    local m=n+shift
                    local r=source[m]
                    if r then
                        local ox,oz=((c*7)%5-2)*2.2,((c*3)%7-3)*3
                        frame.rivals[c+2]={x=frame.kx+r.dx+ox,z=frame.kz+r.dz+oz,vx=r.vx,vz=r.vz}
                    end
                end
            end
            frames[#frames+1]=frame
        end
    end
    return frames
end

-- what a run is measured by: starts, swaps, leaves, the cuts (the level at which a voice starts or ends: a click if it is high), the biggest step of a voice, the level carried, the
-- immediate opponent, the peak of voices alive
local EDGE=.05          -- a start or an end at a level above this (about -26 dB of the full level) is called a hard edge
local function new_result() return {starts=0,swaps=0,leaves=0,hard_edges=0,max_edge=0,max_step=0,carried_num=0,carried_den=0,near=0,near_covered=0,crowded=0,peak=0,frames=0,in_range_peak=0} end
-- an edge is a voice that starts or ends at level g: the step from or to silence (it counts as the voice's biggest step, too)
local function edge(r,g) if g>r.max_edge then r.max_edge=g end;if g>r.max_step then r.max_step=g end;if g>EDGE then r.hard_edges=r.hard_edges+1 end end

local current_pose
go.get_world_position=function() return {x=current_pose.cx,y=current_pose.cy,z=current_pose.cz} end
go.get_world_rotation=function() return current_pose.q end

-- the rule until S4-15, run on the same frames with the same listener: the nearest four by distance, a voice starts and stops at once at the level of its place
local function run_before(frames)
    local r=new_result();local voices={}
    local s=twelve();L.main=L.new()
    for _,frame in ipairs(frames) do
        current_pose=frame
        local k=s.karts[1];k.x,k.z,k.yaw=frame.kx,frame.kz,frame.yaw
        for i=2,12 do local o=s.karts[i];local q=frame.rivals[i];if q then o.x,o.z,o.vx,o.vz=q.x,q.z,q.vx,q.vz else o.x,o.z,o.vx,o.vz=1e5+i*50,1e5,0,0 end end
        L.sync(L.main,k,false)
        local candidates={}
        for i=2,12 do
            local o=s.karts[i];local d=L.locate(L.main,o.x,o.z)
            if d<(voices[i] and 42 or 34) then candidates[#candidates+1]={id=i,d=d,level=field.level(d,L.behind_factor(L.main,o.x,o.z,L.BEHIND))} end
        end
        table.sort(candidates,function(a,b) return a.d<b.d end)
        local heard=math.min(4,#candidates)
        local selected={};for n=1,heard do selected[candidates[n].id]=true end
        local now={};for _,c in ipairs(candidates) do now[c.id]=c end
        for id,v in pairs(voices) do
            if not selected[id] then edge(r,v.gain);if now[id] then r.swaps=r.swaps+1 else r.leaves=r.leaves+1 end;voices[id]=nil end
        end
        local total,voiced=0,0
        for n,c in ipairs(candidates) do total=total+c.level;if n<=heard then voiced=voiced+c.level end end
        r.carried_num=r.carried_num+voiced;r.carried_den=r.carried_den+total
        for n=1,heard do
            local c=candidates[n]
            local v=voices[c.id]
            if not v then v={gain=c.level,fresh=true};voices[c.id]=v;r.starts=r.starts+1;edge(r,c.level)
            else r.max_step=math.max(r.max_step,math.abs(c.level-v.gain));v.gain=c.level end
        end
        local count=0;for _ in pairs(voices) do count=count+1 end
        if count>r.peak then r.peak=count end
        r.frames=r.frames+1;if #candidates>r.in_range_peak then r.in_range_peak=#candidates end
        local near_count,near_voiced=0,0
        for _,c in ipairs(candidates) do if c.d<engine.NEAR then near_count=near_count+1;if voices[c.id] then near_voiced=near_voiced+1 end end end
        if near_count>field.VOICES then r.crowded=r.crowded+1
        elseif near_count>0 then r.near=r.near+1;if near_voiced==near_count then r.near_covered=r.near_covered+1 end end
    end
    return r
end

-- the same frames through the real engine.lua with the service stand-in
package.loaded["game.core.audio.service"]=stub;package.loaded["game.core.audio.engine"]=nil
local engine_now=require "game.core.audio.engine"
local function run_after(frames)
    local r=new_result()
    reset_stub()
    local s=twelve();L.main=L.new();local state=engine_now.new(s,1)
    local previous={}
    for _,frame in ipairs(frames) do
        current_pose=frame
        local k=s.karts[1];k.x,k.z,k.yaw=frame.kx,frame.kz,frame.yaw
        for i=2,12 do local o=s.karts[i];local q=frame.rivals[i];if q then o.x,o.z,o.vx,o.vz=q.x,q.z,q.vx,q.vz else o.x,o.z,o.vx,o.vz=1e5+i*50,1e5,0,0 end end
        L.sync(L.main,k,false)
        local before={};for serial,h in pairs(stub.voices.active) do if h.id=="engine_opponent" then before[serial]=h end end
        local nf,nc=state.field.near_frames,state.field.near_covered
        engine_now.step(state,s,DT)
        if FIELD_TRACE and state.field.near_frames>nf and state.field.near_covered==nc then            -- (FIELD_TRACE=true prints the frames in which an immediate opponent had no voice although they all fit)
            local who={}
            for i=2,12 do local o=s.karts[i];local d=L.locate(L.main,o.x,o.z);if d<16 then local rec=state.rivals[i];who[#who+1]=string.format("%d:%.2f%s%s",i,d,rec and rec.h and "V" or "-",rec and rec.leaving and "L" or "") end end
            print("FIELD TRACE frame "..r.frames.." near "..table.concat(who," "))
        end
        local count=0
        for serial,h in pairs(stub.voices.active) do
            if h.id=="engine_opponent" then
                count=count+1
                if before[serial] then r.max_step=math.max(r.max_step,math.abs(h.gain-(previous[serial] or h.gain)))
                else edge(r,h.gain) end
                previous[serial]=h.gain
            end
        end
        for serial,h in pairs(before) do if not stub.voices.active[serial] then edge(r,previous[serial] or 0);previous[serial]=nil end end
        if count>r.peak then r.peak=count end
        if count>field.MAX_VOICES then error("more rival voices than the maximum: "..count) end
        r.frames=r.frames+1
    end
    local f=state.field
    r.starts,r.swaps,r.leaves=f.starts,f.swaps,f.leaves
    r.carried_num,r.carried_den=f.level_voiced,f.level_total
    r.near,r.near_covered,r.crowded=f.near_frames,f.near_covered,f.crowded_frames
    r.in_range_peak=f.in_range_peak
    return r
end
local function carried(r) return r.carried_den>0 and r.carried_num/r.carried_den or 1 end
local function show(name,r) return string.format("%s: starts %d swaps %d leaves %d hard edges %d (largest %.3f) largest step %.3f carried %.3f immediate opponents covered %d/%d (crowded %d) peak %d in range %d",name,r.starts,r.swaps,r.leaves,r.hard_edges,r.max_edge,r.max_step,carried(r),r.near_covered,r.near,r.crowded,r.peak,r.in_range_peak) end

local real_frames=build_frames(false)
local before,after=run_before(real_frames),run_after(real_frames)
print("FIELD REPLAY real    "..show("before",before));print("FIELD REPLAY real    "..show("after ",after))
check(before.starts>=4 and before.in_range_peak>=4,"the recorded race has a start grid and rivals coming and going ("..before.starts.." voice starts, "..before.in_range_peak.." in range at most)")
check(after.starts==before.starts and after.swaps==before.swaps and after.leaves==before.leaves,"on the real field nothing changes hands that did not before: the same starts, swaps and leaves")
check(after.near==before.near and after.crowded==before.crowded and after.near_covered==after.near,"every immediate opponent has a voice in every frame it fits into the voices ("..after.near_covered.."/"..after.near..")")
check(near(carried(after),carried(before),.002),"the same share of the audible level is carried ("..string.format("%.3f vs %.3f",carried(after),carried(before))..")")
check(after.max_edge<=before.max_edge+1e-9 and after.max_step<=before.max_step+1e-9,"no voice starts, ends or steps harder than before")

local dense_frames=build_frames(true)
if FIELD_SWEEP then            -- the table of docs/engineering/audio-sprint-4/10-mixing.md: the densified field with other hold bonuses (FIELD_SWEEP=true prints it, the test does not run it)
    local saved_hold=field.HOLD
    for _,hold in ipairs({0,.04,.08,.12,.16,.2,.25,.3,.4}) do
        field.HOLD=hold
        local r=run_after(dense_frames)
        print(string.format("FIELD SWEEP hold %.2f: swaps %d starts %d hard edges %d largest edge %.3f carried %.3f immediate %.1f%% (crowded %d) peak %d",hold,r.swaps,r.starts,r.hard_edges,r.max_edge,carried(r),100*r.near_covered/math.max(1,r.near),r.crowded,r.peak))
    end
    field.HOLD=saved_hold
end
local d_before,d_after=run_before(dense_frames),run_after(dense_frames)
print("FIELD REPLAY dense   "..show("before",d_before));print("FIELD REPLAY dense   "..show("after ",d_after))
check(d_before.in_range_peak>=7,"the densified field puts "..d_before.in_range_peak.." rivals in earshot at once")
check(d_before.swaps>=10,"the rule until S4-15 changes hands "..d_before.swaps.." times in 75 s")
check(d_after.swaps<=d_before.swaps*.5,"the new rule changes hands at most half as often ("..d_after.swaps.." against "..d_before.swaps..")")
check(d_after.max_edge<=d_before.max_edge*.5 and d_after.hard_edges<=d_before.hard_edges*.5,"and the edges are soft: "..d_after.hard_edges.." hard edges against "..d_before.hard_edges)
check(d_after.max_step<=d_before.max_step,"no voice steps harder than before ("..string.format("%.3f vs %.3f",d_after.max_step,d_before.max_step)..")")
check(d_before.near_covered==d_before.near,"the old rule gives every immediate opponent a voice when they fit (it takes the nearest four)")
check(d_after.near_covered>=d_after.near*.995,"every immediate opponent has a voice in "..string.format("%.1f",100*d_after.near_covered/math.max(1,d_after.near)).." % of the frames in which they fit into the voices ("..d_after.near.." frames, "..d_after.crowded.." crowded)")
check(carried(d_after)>=carried(d_before)-.03,"nearly as much of the audible level is carried ("..string.format("%.3f vs %.3f",carried(d_after),carried(d_before))..")")
check(d_after.peak<=field.MAX_VOICES and d_after.peak>=field.VOICES,"rival voices peaked at "..d_after.peak.." (maximum "..field.MAX_VOICES..")")

print("AUDIO FIELD RELEVANCE PASS: "..checks.." checks incl. the recorded field of a real race ("..#ticks.." ticks) and its densified copy")
