-- S4-20: the sounds of a pit stop (game/core/audio/pit.lua). What is tested:
--   1. the markers: read off service_motion.sample (the function the wheels, hands and tools of pit_service.lua move by), every one of them a visible edge of a channel of that function; the sounded actions
--      are exactly the visible ones, in order;
--   2. a complete service at every duration the game uses (2 to 4 s): six cues, once each, in order, at the first frame at or after the marker, the player's at its level, the wrench as long as its window;
--   3. the cases the picture does not allow a sound for: a service first seen late, a hitch, a held release, a restart, a second service after the first, a crew that is not shown, a crew too far away;
--   4. the AI services: the nearest two within 90 m are shown (and heard), by distance and with a pan; the player's request, its withdrawal and the choice of the next set;
--   5. the ducking of the music (unchanged) and the counters.
-- The engine run of a complete player stop is replayed by tests/test_audio_pit_events.py (tests/fixtures/pit_stop_engine_1_14_1.json).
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
local pit=require "game.core.audio.pit"
local motion=require "game.core.racers.service_motion"

-- 1. the markers --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local EXPECT={tool_on_1=.14,wheels_off=.28,tool_off_1=.28,old_back=.44,old_down=.5,new_at_hub=.56,new_seated=.74,tool_on_2=.76,crew_back=.88,tool_off_2=.89}
for name,at in pairs(EXPECT) do check(pit.MARKS[name]==at,"the visible service has the marker "..name.." at "..at.." (found "..tostring(pit.MARKS[name])..")") end
local count=0;for _ in pairs(pit.MARKS) do count=count+1 end
check(count==10,"and no other marker ("..count..")")
-- every marker is an edge of a channel the picture moves by: just before it the channel is at rest, just after it has moved
local E=.003
local function edge(channel,at,rising) local a,b=channel(motion.sample(at-E)),channel(motion.sample(at+E));return rising and a<b or not rising and a>b end
check(not motion.sample(.14-E).tool and motion.sample(.14+E).tool,"tool_on_1: the tools appear at 0.14")
check(motion.sample(.28-E).tool and not motion.sample(.28+E).tool,"tool_off_1: they are gone at 0.28")
check(motion.sample(.28-E).old_out==0 and motion.sample(.28+E).old_out>0,"wheels_off: the old wheels start to leave the hubs at 0.28")
check(motion.sample(.44-E).old_back==0 and motion.sample(.44+E).old_back<0,"old_back: they are carried away from 0.44")
check(motion.sample(.5-E).old_back>-.65 and motion.sample(.5+E).old_back==-.65,"old_down: they are down at 0.50")
check(motion.sample(.56-E).new_ahead>0 and motion.sample(.56+E).new_ahead==0,"new_at_hub: the new wheels have arrived at the hubs at 0.56")
check(motion.sample(.74-E).new_out>0 and not motion.sample(.74-E).fitted and motion.sample(.74+E).fitted,"new_seated: they sit at 0.74 (the flag of the tyre change)")
check(not motion.sample(.76-E).tool and motion.sample(.76+E).tool,"tool_on_2: the tools are on the nuts again at 0.76")
check(motion.sample(.88-E).working==1 and motion.sample(.88+E).working<1,"crew_back: the crew steps back from 0.88")
check(motion.sample(.89-E).tool and not motion.sample(.89+E).tool,"tool_off_2: the tools are gone at 0.89")
-- the sounded actions: six, in the order of the picture, each at a marker, each a registered sound
local order={"tool_on_1","wheels_off","old_down","new_at_hub","new_seated","tool_on_2"}
check(#pit.ACTIONS==6,"six actions make a sound")
for i,a in ipairs(pit.ACTIONS) do
    check(a.marker==order[i] and a.at==pit.MARKS[a.marker],"action "..i..": "..a.marker.." at the marker")
    check(i==1 or a.at>=pit.ACTIONS[i-1].at,"in the order of the picture")
    check(require("game.content.audio.sounds")[a.sound]~=nil,a.sound.." is registered")
end
local silent={tool_off_1=true,old_back=true,crew_back=true,tool_off_2=true}
for _,a in ipairs(pit.ACTIONS) do check(not silent[a.marker],a.marker.." has no sound: it is a movement of no sound of its own") end

-- 2. a complete service ------------------------------------------------------------------------------------------------------------------------------------------------------------------------
local function rig()
    local out={cues={},ui={},hooks={},now=0}
    local real_world,real_ui,real_hook=audio.play_world,audio.play_ui,audio.music_hook
    audio.play_world=function(id,o) out.cues[#out.cues+1]={id=id,owner=o.owner,gain=o.gain,pan=o.pan,pitch=o.pitch,priority=o.priority,t=out.now};if out.refuse then return nil end;return {} end
    audio.play_ui=function(id,o) out.ui[#out.ui+1]={id=id,gain=o and o.gain,t=out.now};return {} end
    audio.music_hook=function(name,data) out.hooks[#out.hooks+1]={name=name,active=data.active} end
    function out.done() audio.play_world,audio.play_ui,audio.music_hook=real_world,real_ui,real_hook end
    out.state={}
    out.state.on_pit_cue=function(kart,marker,sound_id,gain,pan,service,pit_state,duration)
        if marker=="request" or marker=="cancel" or marker=="pick" then out.requests=(out.requests or 0)+1;return end        -- the cues of the player's buttons are tested apart
        out.log=out.log or {};out.log[#out.log+1]={kart=kart,marker=marker,sound=sound_id,service=service}
    end
    return out
end
local function kart(x,z,state,service,duration,extra)
    local k={x=x,z=z,y=.28,yaw=0,vx=0,vz=0,pit={state=state or "RACING",service=service or 0,duration=duration or 3,bay=1,stop=100,s=100}}
    if extra then for key,v in pairs(extra) do k.pit[key]=v end end
    return k
end
local function world(karts,humans)
    local participants,viewers={}, {}
    for i=1,#karts do
        participants[i]={type=humans and humans[i] and "human" or "ai"}
        if humans and humans[i] then viewers[#viewers+1]={entrant_id=i} end        -- session.humans of the real session: one entry per human, the kart it drives
    end
    return {karts=karts,participants=participants,humans=viewers}
end
-- one service of kart `i` stepped at 60 Hz from service 0 to 1 (and held at 1 for a second, as a held release does)
local function serve(r,s,i,duration,hold)
    local k=s.karts[i]
    k.pit.state="PIT_SERVICING";k.pit.duration=duration
    local frames=math.floor(duration*60)
    for f=0,frames+(hold or 0) do
        r.now=r.now+DT
        k.pit.service=math.min(1,f/frames)
        pit.step(r.state,s)
    end
end
for _,duration in ipairs({2,2.7,3.4,4}) do
    local r=rig()
    local s=world({kart(0,0)},{true})
    serve(r,s,1,duration,60)
    local ids={};for _,c in ipairs(r.cues) do ids[#ids+1]=c.id end
    check(table.concat(ids,",")=="pit_wrench,pit_wheel_off,pit_wheel_laydown,pit_wheel_fit,pit_mount,pit_wrench","a service of "..duration.." s: the six sounds in the order of the picture, once each ("..table.concat(ids,",")..")")
    for n,a in ipairs(pit.ACTIONS) do
        local c=r.log[n]
        check(c.marker==a.marker and c.service>=a.at and (c.service-a.at)*duration<=1/60+1e-6,"service of "..duration.." s: "..a.marker.." at "..string.format("%.3f",c.service).." (marker "..a.at..", at most one frame late)")
    end
    check(near(r.cues[1].gain,.75) and pit.HUMAN_GAIN==.75 and r.cues[1].pan==0 and r.cues[1].owner==1,"the player's crew is at the player's level (0.75, as before) and not panned")
    check(near(r.cues[1].pitch,.45/math.max(.15,duration*.13)) and near(r.cues[6].pitch,r.cues[1].pitch) and r.cues[2].pitch==nil,"the wrench is as long as its window, the impacts are not stretched")
    check(s.karts[1].pit.service==1 and #r.cues==6,"a service held at 1.0 for a second adds nothing")
    check(r.state.pit_audio.counts.services==1 and r.state.pit_audio.counts.cues==6 and r.state.pit_audio.counts.late==0,"counted")
    r.done()
end
-- a second service of the same kart (the stop after the next) plays again: the first one is over
do
    local r=rig()
    local s=world({kart(0,0)},{true})
    serve(r,s,1,3,10)
    s.karts[1].pit.state="PIT_RELEASE";pit.step(r.state,s)
    s.karts[1].pit.state="RACING";pit.step(r.state,s)
    serve(r,s,1,3,10)
    check(#r.cues==12 and r.state.pit_audio.counts.services==2,"a second stop of the same kart plays its six sounds again ("..#r.cues..")")
    r.done()
end

-- 3. what the picture does not allow ----------------------------------------------------------------------------------------------------------------------------------------------------------
-- first seen at 0.8 (a restart, a hot reload): the moments before are past, nothing is played at once; the two within a quarter of a second still are
do
    local r=rig()
    local s=world({kart(0,0)},{true})
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.service=.8;s.karts[1].pit.duration=3
    pit.step(r.state,s)
    check(#r.cues==2 and r.cues[1].id=="pit_mount" and r.cues[2].id=="pit_wrench" and r.state.pit_audio.counts.late==4,"a service first seen at 0.8 (3 s): the wheels sitting (0.18 s ago) and the tightening (0.12 s ago) play, four older moments are skipped ("..#r.cues.."/"..r.state.pit_audio.counts.late..")")
    r.done()
end
-- a hitch: the service jumps from 0.1 to 0.6 in one frame (1.5 s of a 3 s service): the moments within a quarter of a second of now play, in order; the older ones are past
do
    local r=rig()
    local s=world({kart(0,0)},{true})
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.duration=3
    s.karts[1].pit.service=.1;pit.step(r.state,s)
    s.karts[1].pit.service=.6;pit.step(r.state,s)
    local ids={};for _,c in ipairs(r.cues) do ids[#ids+1]=c.id end
    check(table.concat(ids,",")=="pit_wheel_fit" and r.state.pit_audio.counts.late==3,"a hitch of 0.5 of the service: the wheels arriving at the hubs (0.12 s ago) play, the three older moments are skipped ("..table.concat(ids,",")..")")
    r.done()
end
-- a service that is no stop: the state machine puts a kart into PIT_SERVICING and takes it out again (the queue gave up, a restart): nothing is left over
do
    local r=rig()
    local s=world({kart(0,0)},{true})
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.service=.2;s.karts[1].pit.duration=3
    pit.step(r.state,s)
    s.karts[1].pit.state="RACING";pit.step(r.state,s)
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.service=.0;pit.step(r.state,s)
    s.karts[1].pit.service=.15;pit.step(r.state,s)
    check(r.state.pit_audio.karts[1].fired.tool_on_1,"a new service starts with a clean slate")
    local wrenches=0;for _,c in ipairs(r.cues) do if c.id=="pit_wrench" then wrenches=wrenches+1 end end
    check(wrenches==1+1 or wrenches==2,"the loosening of the first and of the second service ("..wrenches..")")
    r.done()
end
-- no pit state at all (a kart without a pit, a race without a pit lane): nothing, and no error
do
    local r=rig()
    local s={karts={{x=0,z=0,yaw=0}},participants={{type="human"}}}
    pit.step(r.state,s);pit.step(r.state,s)
    check(#r.cues==0 and #r.ui==0,"a kart without a pit state is silent")
    r.done()
end

-- 4. the other crews ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------
-- four AI services at 10, 15, 20 and 50 m: the picture shows the nearest two; the third is well inside the hearing range (0.084 at 20 m) and still not heard: its crew is not on the screen
do
    local r=rig()
    local karts={kart(0,0)}
    for _,d in ipairs({10,15,20,50}) do karts[#karts+1]=kart(d,0,"PIT_SERVICING",0,3) end
    local s=world(karts,{true})
    local shown=pit.visible(s)
    check(shown[2] and near(shown[2],10) and shown[3] and near(shown[3],15) and not shown[4] and not shown[5] and shown[1]==nil,"the picture shows the services of the karts at 10 and 15 m (the player is not in PIT_SERVICING)")
    for f=0,90 do for i=2,5 do karts[i].pit.service=.3*f/90 end;pit.step(r.state,s) end
    local owners={};for _,c in ipairs(r.cues) do owners[c.owner]=(owners[c.owner] or 0)+1 end
    check(owners[2]==2 and owners[3]==2 and owners[4]==nil and owners[5]==nil,"the AI crews at 10 and 15 m are heard (the loosening and the wheels off: 2 each), the third (20 m, in range) and the fourth are not ("..tostring(owners[4])..","..tostring(owners[5])..")")
    check(r.state.pit_audio.counts.unseen==2*0+2 or r.state.pit_audio.counts.unseen>=2,"the unseen crew is counted ("..r.state.pit_audio.counts.unseen..")")
    local g10,g20=r.cues[1],nil;for _,c in ipairs(r.cues) do if c.owner==3 then g20=c;break end end
    check(near(g10.gain,.45*(1-10/32),1e-9) and near(g20.gain,.45*(1-15/32),1e-9) and g10.gain>g20.gain and pit.AI_GAIN==.45,"by the distance: linear to zero at 32 m, times 0.45: the loudness these crews had before (0.31 at 10 m, 0.24 at 15 m)")
    check(g10.pan<0 and g20.pan<0 and g10.pan>=-1,"and panned to the side the crew is on (a kart at yaw 0 looks along +z and +x is its LEFT, the listener model's own axis: "..string.format("%.2f",g10.pan)..")")
    r.done()
end
-- a crew at 31 m is inside the range and keeps a level of 0.014: nobody hears it, so no voice is spent on it
do
    local r=rig()
    local s=world({kart(0,0),kart(31,0,"PIT_SERVICING",0,3)},{true})
    for f=0,60 do s.karts[2].pit.service=.3*f/60;pit.step(r.state,s) end
    check(#r.cues==0 and r.state.pit_audio.counts.far>=2,"a crew at 31 m (level "..string.format("%.4f",pit.AI_GAIN*(1-31/32))..") makes no sound and is counted as far ("..r.state.pit_audio.counts.far..")")
    check(pit.AUDIBLE==.02 and pit.AI_GAIN*(1-30/32)>=pit.AUDIBLE and pit.AI_GAIN*(1-31/32)<pit.AUDIBLE,"the floor (0.02) cuts between 30 and 31 m")
    r.done()
end
-- the player's crew follows the picture, and since S4-E5 (A-18) the picture follows EVERY human's camera: the second human's crew is created wherever that kart is
do
    local r=rig()
    local s=world({kart(0,0),kart(500,0,"PIT_SERVICING",0,3)},{true,true})
    for f=0,90 do s.karts[2].pit.service=.3*f/90;pit.step(r.state,s) end
    local owners={};for _,c in ipairs(r.cues) do owners[c.owner]=true end
    check(#r.cues==2 and owners[2] and near(r.cues[1].gain,.75) and r.cues[1].pan==0 and r.state.pit_audio.counts.unseen==0,"the second human's service 500 m from the first kart has its crew on its own screen and is heard at the player's level ("..#r.cues.." sounds, "..r.state.pit_audio.counts.unseen.." unseen)")
    check(#r.hooks==1 and r.hooks[1].active==true,"(and the music gives way, as for every human's service)")
    r.done()
    -- the same scene with the second kart an AI: nobody looks there, no crew, no sound (what the picture shows is what the sound says)
    r=rig()
    s=world({kart(0,0),kart(500,0,"PIT_SERVICING",0,3)},{true,false})
    for f=0,90 do s.karts[2].pit.service=.3*f/90;pit.step(r.state,s) end
    check(#r.cues==0 and r.state.pit_audio.counts.unseen>=2,"an AI service 500 m from the only viewer: no crew in the picture, no sound ("..#r.cues.." sounds, "..r.state.pit_audio.counts.unseen.." unseen)")
    r.done()
    r=rig()
    s=world({kart(0,0),kart(40,0,"PIT_SERVICING",0,3)},{true,true})
    for f=0,90 do s.karts[2].pit.service=.3*f/90;pit.step(r.state,s) end
    owners={};for _,c in ipairs(r.cues) do owners[c.owner]=true end
    check(#r.cues==2 and owners[2] and near(r.cues[1].gain,.75) and near(r.cues[1].pan,0),"the second human 40 m from the first kart, crew in the picture: its service at the player's level ("..#r.cues..")")
    r.done()
    -- a capture target looks at that kart only (as before): the second human's far service is not in ITS picture
    r=rig()
    s=world({kart(0,0),kart(500,0,"PIT_SERVICING",0,3)},{true,true})
    s.devcap_target=1
    for f=0,90 do s.karts[2].pit.service=.3*f/90;pit.step(r.state,s) end
    check(#r.cues==0,"with a capture target on kart 1 the far service is not shown, so not heard")
    r.done()
    -- a service near the SECOND human's kart (an AI at its bay) is in the picture of the second human: shown, and heard by distance to the listener (the first kart, far: nothing)
    r=rig()
    s=world({kart(0,0),kart(400,0),kart(405,0,"PIT_SERVICING",0,3)},{true,true,false})
    for f=0,90 do s.karts[3].pit.service=.3*f/90;pit.step(r.state,s) end
    check(#r.cues==0 and r.state.pit_audio.counts.far==2 and r.state.pit_audio.counts.unseen==0,"an AI crew in the second human's picture but 405 m from the listener is shown and too far to be heard (far "..r.state.pit_audio.counts.far..", unseen "..r.state.pit_audio.counts.unseen..")")
    r.done()
end
-- 4b. the rule of the picture, RUN: pit_service.lua M.step on random scenes creates a crew for exactly the services that pit.visible names (the rule stands in both files; this is the proof that it is one)
do
    local created=0
    factory={create=function() created=created+1;return created end}
    model={play_anim=function() end}
    msg={url=function(_,id,component) return tostring(id).."#"..tostring(component) end}
    vmath={vector3=function(x,y,z) return {x=x,y=y,z=z} end,vector4=function(x,y,z,w) return {x=x,y=y,z=z,w=w} end,quat=function() return {} end,quat_rotation_y=function() return {} end}
    local real_go=go
    go={set=function() end,set_position=function() end,set_rotation=function() end,set_scale=function() end,delete=function() end,PLAYBACK_LOOP_FORWARD=1,PLAYBACK_ONCE_FORWARD=2}
    package.loaded["game.core.racers.pit_service"]=nil
    local service=require "game.core.racers.pit_service"
    local seed=20241125
    local function rnd() seed=(seed*1103515245+12345)%2147483648;return seed/2147483648 end
    local states={"RACING","PIT_REQUESTED","PIT_ENTRY","PIT_APPROACH","PIT_WAITING","PIT_STOPPED","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE"}
    local compared,shown,hidden,coop=0,0,0,0
    for scene=1,600 do
        local karts,entries={}, {}
        local count=2+math.floor(rnd()*11)
        for i=1,count do
            local state=states[1+math.floor(rnd()*#states)]
            local stop=rnd()*200
            karts[i]={x=(rnd()-.5)*220,z=(rnd()-.5)*220,y=.28,yaw=rnd()*6,vx=0,vz=0,pit={state=state,bay=math.floor(rnd()*4),stop=stop,s=stop-rnd()*60,service=rnd(),duration=3}}
            entries[i]={wheels={1,2,3,4},wheel_factories={"a","b","c","d"},anchors={{-.9,.3,1.2},{.9,.3,1.2},{-.9,.3,-1.2},{.9,.3,-1.2}},kart_scale=1,compound="dry"}
        end
        local session={karts=karts,pit={anchors={bays={{x=0,z=0,yaw=0},{x=5,z=0,yaw=0},{x=10,z=0,yaw=0},{x=15,z=0,yaw=0}}}},track={pitlane={segments={}}},world={environment={sky={.1,.2,.3}}},devcap_target=rnd()<.3 and math.floor(1+rnd()*count) or nil}
        if rnd()<.5 then                                        -- a co-op scene: two humans (entrant ids as in the real session), the cameras look at both
            local a,b=1,2+math.floor(rnd()*(count-1))
            session.humans={{entrant_id=a},{entrant_id=b}}
            coop=coop+1
        end
        service.step({entries=entries},session)
        local expect=pit.visible(session)
        for i=1,count do
            local got=entries[i].service~=nil
            check(got==(expect[i]~=nil),"scene "..scene..", kart "..i..": the picture shows a crew "..tostring(got).." and the sound says "..tostring(expect[i]~=nil))
            compared=compared+1;if got then shown=shown+1 else hidden=hidden+1 end
        end
    end
    check(shown>=200 and hidden>=3000,"the random scenes hold both: "..shown.." services in the picture, "..hidden.." karts without a crew ("..compared.." compared)")
    check(coop>=200,"and a good share of them are co-op scenes ("..coop..")")
    -- The change of crews (Sprint 6 F02): go.delete gives a model back only at the end of the frame, and Razorline Riot has room for two crews (18 models), not for three. In a race of eleven laps in the rain the
    -- crew of a nearer kart was made in the frame in which the old one left: 418 models at a limit of 416, and the script of the race stopped. So the models alive are counted as the engine counts them.
    local alive,dying,most,swaps=0,0,0,0
    factory.create=function() created=created+1;alive=alive+1;most=math.max(most,alive);return created end
    go.delete=function() dying=dying+1 end
    local karts,entries={},{}
    for i=1,12 do
        karts[i]={x=i*8,z=0,y=.28,yaw=0,vx=0,vz=0,pit={state="PIT_SERVICING",bay=i,stop=0,s=0,service=.4,duration=3}}
        entries[i]={wheels={1,2,3,4},wheel_factories={"a","b","c","d"},anchors={{-.9,.3,1.2},{.9,.3,1.2},{-.9,.3,-1.2},{.9,.3,-1.2}},kart_scale=1,compound="dry"}
    end
    local session={karts=karts,pit={anchors={bays={}}},track={pitlane={segments={}}},world={environment={sky={.1,.2,.3}}}}
    local before={}
    for frame=1,600 do
        if frame%5==0 then for i=2,12 do karts[i].x=karts[1].x+rnd()*85 end end          -- the field moves: other karts are the nearest now
        service.step({entries=entries},session)
        alive=alive-dying;dying=0
        local expect,right=pit.visible(session),true
        for i=1,12 do
            if expect[i] and not before[i] and frame>1 then swaps=swaps+1 end
            before[i]=expect[i]
            check(expect[i] or not entries[i].service,"frame "..frame..": kart "..i.." has a crew that the rule does not name")
            right=right and (entries[i].service~=nil)==(expect[i]~=nil)
        end
        if frame%5>0 then check(right,"frame "..frame..": one frame after a change the crews are the ones of the rule") end
    end
    check(swaps>=80,"the scene changes its crews often ("..swaps.." times)")
    check(most==18,"never more than two crews are alive, also in the frame of a change (most "..most.." models, two crews are 18)")
    go=real_go;package.loaded["game.core.racers.pit_service"]=nil
end

-- 4c. the voices: the wheel sounds have ONE voice, the wrench and the mount two (sounds.json max_voices); the voice service gives it to whoever asks first, and never asks again for what it refused ----------
local registry=require "game.content.audio.sounds"
check(registry.pit_wheel_off.max_voices==1 and registry.pit_wheel_laydown.max_voices==1 and registry.pit_wheel_fit.max_voices==1 and registry.pit_wrench.max_voices==2 and registry.pit_mount.max_voices==2,"the limits of voices this section is about")
-- the REAL voice service on a stubbed sound: a play that the service takes starts a voice, one it refuses does not
local function real_rig()
    audio.attach("race","main:/main#")
    local out={starts={},now=0,state={}}
    local real_world=audio.play_world
    audio.play_world=function(id,o) local h=real_world(id,o);if h then out.starts[#out.starts+1]={id=id,owner=o.owner,priority=o.priority,t=out.now} end;return h end
    out.state.on_pit_cue=function(kart,marker,sound_id,gain,pan,service,pit_state,duration,granted,taken) out.log=out.log or {};out.log[#out.log+1]={kart=kart,marker=marker,sound=sound_id,granted=granted,taken=taken} end
    function out.frame(s) out.now=out.now+DT;audio.update(DT);pit.step(out.state,s) end
    function out.done() audio.play_world=real_world;audio.detach("race") end
    return out
end
-- two other crews meet at one marker: the nearer plays, the other waits for it (and is not asked: one voice, nothing refused)
do
    local r=real_rig()
    local s=world({kart(0,0),kart(10,0,"PIT_SERVICING",0,3),kart(15,0,"PIT_SERVICING",0,3)},{true})
    for f=0,90 do s.karts[2].pit.service=.3*f/90;s.karts[3].pit.service=.3*f/90;r.frame(s) end
    local counts=r.state.pit_audio.counts
    local off={};for _,v in ipairs(r.starts) do if v.id=="pit_wheel_off" then off[#off+1]=v.owner end end
    check(#off==1 and off[1]==2,"two crews at the wheels-off marker: the nearer one (kart 2) has the voice ("..table.concat(off,",")..")")
    check(counts.masked==1 and counts.refused==0 and counts.cues==counts.heard,"the other is masked, not refused: "..counts.masked.." masked, "..counts.refused.." refused, "..counts.cues.." asked, "..counts.heard.." heard")
    local wrenches=0;for _,v in ipairs(r.starts) do if v.id=="pit_wrench" then wrenches=wrenches+1 end end
    check(wrenches==2,"the wrench has two voices: both crews are heard ("..wrenches..")")
    check(r.starts[1].priority==pit.AI_PRIORITY and pit.AI_PRIORITY<registry.pit_wrench.priority,"another racer's crew asks at a lower priority ("..tostring(r.starts[1].priority)..") than the sound's own ("..registry.pit_wrench.priority..")")
    r.done()
end
-- the order is by distance, not by the number of the kart: the NEARER crew has the voice even when the farther one has the lower index
do
    local r=real_rig()
    local s=world({kart(0,0),kart(15,0,"PIT_SERVICING",0,3),kart(10,0,"PIT_SERVICING",0,3)},{true})
    for f=0,90 do s.karts[2].pit.service=.3*f/90;s.karts[3].pit.service=.3*f/90;r.frame(s) end
    local off={};for _,v in ipairs(r.starts) do if v.id=="pit_wheel_off" then off[#off+1]=v.owner end end
    check(#off==1 and off[1]==3,"kart 2 stands 15 m away, kart 3 stands 10 m away: the nearer one (kart 3) has the voice ("..table.concat(off,",")..")")
    r.done()
end
-- the player's crew meets another crew that already has the voice: it takes it (a clank of another racer's crew is cut short, the player's own is never refused for it)
do
    local r=real_rig()
    local s=world({kart(0,0,"PIT_SERVICING",0,3),kart(12,0,"PIT_SERVICING",0,3)},{true})
    -- the AI crew is 0.1 s ahead of the player's: its wheels-off sound is still sounding when the player's marker comes
    for f=0,200 do
        local t=f/60
        s.karts[2].pit.service=math.min(1,(t+.1)/3);s.karts[1].pit.service=math.min(1,t/3)
        r.frame(s)
    end
    local counts=r.state.pit_audio.counts
    local mine={};for _,v in ipairs(r.starts) do if v.id=="pit_wheel_off" then mine[#mine+1]=v.owner end end
    check(#mine==2 and mine[1]==2 and mine[2]==1,"the AI crew's wheels-off sound began first, the player's followed ("..table.concat(mine,",")..")")
    check(counts.taken>=1 and counts.taken<=3 and counts.refused==0,"the player's cue took the voice of the other crew at each of the three wheel markers where it was still sounding, nothing was refused ("..counts.taken.." taken of 3, "..counts.refused.." refused)")
    local granted=true;for _,c in ipairs(r.log) do if c.kart==1 and c.marker~="request" and not c.granted then granted=false end end
    check(granted,"every sound of the player's own crew was granted")
    r.done()
end
-- at one frame the player's crew goes first, whatever the index of the karts
do
    local r=real_rig()
    local s=world({kart(40,0),kart(10,0,"PIT_SERVICING",0,3),kart(0,0,"PIT_SERVICING",0,3)},{true})
    s.karts[1],s.karts[3]=s.karts[3],s.karts[1]            -- the player is kart 1 at the origin; the AI crew (kart 2) stands 10 m away
    s.participants={{type="human"},{type="ai"},{type="ai"}}
    s.karts[3]=kart(60,0)
    for f=0,90 do for i=1,2 do s.karts[i].pit.service=.3*f/90 end;r.frame(s) end
    local off={};for _,v in ipairs(r.starts) do if v.id=="pit_wheel_off" then off[#off+1]=v.owner end end
    check(#off==1 and off[1]==1,"player and another crew at the same marker: the player's has the voice ("..table.concat(off,",")..")")
    r.done()
end
-- a service that refuses (a full category, a missing bank) is counted as refused, not as heard, and is not asked again for the same moment
do
    local r=rig();r.refuse=true
    local s=world({kart(0,0)},{true})
    serve(r,s,1,3,10)
    local c=r.state.pit_audio.counts
    check(c.cues==6 and c.heard==0 and c.refused==6,"a service that refuses everything: six asked, none heard, six refused ("..c.cues.."/"..c.heard.."/"..c.refused..")")
    r.done()
end

-- 4d. several stops, pauses, an abort, and a stop that is not touched by the sound -----------------------------------------------------------------------------------------------------------------------
-- three stops in a row of two karts, with their release between: every stop has its six sounds and leaves nothing
do
    local r=rig()
    local s=world({kart(0,0),kart(14,0)},{true})
    for n=1,3 do
        serve(r,s,1,2+n*.5,6);serve(r,s,2,2.5,6)
        for i=1,2 do s.karts[i].pit.state="PIT_RELEASE";pit.step(r.state,s);s.karts[i].pit.state="RACING";pit.step(r.state,s) end
        check(next(r.state.pit_audio.karts[1].fired)==nil and next(r.state.pit_audio.karts[2].fired)==nil and r.state.pit_audio.karts[1].t==-1,"after stop "..n..": nothing of it is left")
    end
    local c=r.state.pit_audio.counts
    check(c.services==6 and c.cues==36 and c.late==0 and c.heard==36,"three stops of two karts: six services, 36 sounds ("..c.services.."/"..c.cues..")")
    check(#r.hooks==6 and r.hooks[#r.hooks].active==false,"the music gave way and came back for each of the player's three stops ("..#r.hooks.." calls)")
    r.done()
end
-- a pause: the service clock stands still, the sound is stepped on (the rewind playback, a frozen frame): nothing repeats, nothing is lost
do
    local r=rig()
    local s=world({kart(0,0)},{true})
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.duration=3
    for f=0,100 do s.karts[1].pit.service=.5*f/100;pit.step(r.state,s) end
    local before=#r.cues
    for f=1,600 do pit.step(r.state,s) end              -- ten seconds of a frozen service
    check(#r.cues==before and before==3,"ten seconds of a frozen service at 0.5 add no sound ("..before.." before, "..#r.cues.." after)")
    for f=0,100 do s.karts[1].pit.service=.5+.5*f/100;pit.step(r.state,s) end
    check(#r.cues==6,"and the service goes on from where it stood: the six sounds are all there ("..#r.cues..")")
    r.done()
end
-- an abort in the middle of a service (a restart, the menu): the audio session of the race is torn down, nothing of it sounds, and the next race starts with a clean state
do
    local r=real_rig()
    local s=world({kart(0,0,"PIT_SERVICING",0,3)},{true})
    for f=0,80 do s.karts[1].pit.service=.5*f/80;r.frame(s) end
    local before=0;for _,h in pairs(audio.voices.active) do if h.id:find("^pit_") then before=before+1 end end
    check(before>=1 and r.state.pit_music_duck==true,"before the abort a pit sound sounds and the music gives way ("..before..")")
    audio.detach("race")                       -- what audio/session.lua M.stop does
    local after=0;for _,h in pairs(audio.voices.active) do if h.id:find("^pit_") then after=after+1 end end
    check(after==0,"after the abort no pit voice is left ("..after..")")
    local fresh={}
    audio.attach("race","main:/main#")
    s.karts[1].pit.service=.0;pit.step(fresh,s)
    check(next(fresh.pit_audio.karts[1].fired)==nil and fresh.pit_audio.counts.cues==0,"the next race's audio state knows nothing of the service")
    r.done()
end
-- the sound does not touch the stop: the REAL runtime with a service staged in a bay (the player's kart and another racer's), once with the sound stepping beside it and once without; the pit tables, the
-- clock of the service, the moments of every state and the karts must be equal frame by frame
do
    local catalog=require "game.content.catalog"
    local overlay=require "game.core.overlay"
    local runtime=require "game.main.runtime"
    local manager=require "game.core.race.manager"
    local harness=require "tests.lap_harness"
    local pit_manager=require "game.core.pit.manager"
    local item=catalog.track("razorline_riot")
    local w=overlay.apply(catalog.world(item.world_id).config,item.overlay)
    local track=require(item.runtime_module)
    local function trace(with_audio)
        local session=runtime.new(w,track,harness.environment(track),{difficulty="headliner",seed=731})
        manager.start(session.race)
        for _=1,60*12 do runtime.step(session,nil,DT,true) end
        local bays=session.pit.anchors.bays
        for n,id in ipairs({1,3}) do
            local bay=#bays-n+1
            local station=bays[bay].s
            local k=session.karts[id]
            for _,seg in ipairs(session.track.pitlane.segments) do
                if station>=seg.s and station<=seg.s+seg.length then k.x,k.y,k.z,k.yaw=seg.x+seg.dx*(station-seg.s),.28,seg.z+seg.dz*(station-seg.s),seg.yaw;break end
            end
            k.vx,k.vz,k.vy,k.speed=0,0,0,0
            k.pit=pit_manager.new()
            k.pit.state,k.pit.bay,k.pit.s,k.pit.stop="PIT_SERVICING",bay,station,station
            k.pit.duration=2.4+n*.8;k.pit.due=session.clock.time+k.pit.duration;k.pit.service=0
            session.pit.busy[bay]=id
        end
        local audio_state={}
        local real_world=audio.play_world;audio.play_world=function() return {} end
        local frames,rows={}, {}
        local released={}
        for f=1,60*14 do
            runtime.step(session,nil,DT,true)
            if with_audio then pit.step(audio_state,session) end
            for _,id in ipairs({1,3}) do
                local k,p=session.karts[id],session.karts[id].pit
                rows[#rows+1]=string.format("%d %d %s %.6f %.6f %.4f %.4f %s",f,id,p.state,p.service or -1,p.due or -1,k.x,k.z,tostring(p.fitted))
                if p.state=="PIT_RELEASE" and not released[id] then released[id]=f end
            end
        end
        audio.play_world=real_world
        return rows,released,audio_state
    end
    local with,released_with,st=trace(true)
    local without,released_without=trace(false)
    local same=#with==#without
    local first_difference
    for i=1,math.min(#with,#without) do if with[i]~=without[i] then same=false;first_difference=first_difference or i end end
    check(same,"the stop with the sound stepping beside it and without: "..#with.." rows of both karts are equal"..(first_difference and (" (first difference at row "..first_difference..": "..with[first_difference].." / "..without[first_difference]..")") or ""))
    check(released_with[1] and released_with[1]==released_without[1] and released_with[3]==released_without[3],"the frame of the release is the same with and without the sound (kart 1: "..tostring(released_with[1]).."/"..tostring(released_without[1])..", kart 3: "..tostring(released_with[3]).."/"..tostring(released_without[3])..")")
    check(st.pit_audio.counts.services==2 and st.pit_audio.counts.cues==12,"and the sound did hear both stops ("..st.pit_audio.counts.services.." services, "..st.pit_audio.counts.cues.." sounds)")
    -- the stop lasts what the game says it lasts: from PIT_SERVICING to PIT_RELEASE = duration + the chief's check of 0.5 s (a held release adds up to 3 s more, never the sound)
    local lasted=(released_with[1]-1)/60
    check(lasted>=3.2 and lasted<=3.2+.5+3+.1,"the player's stop lasted "..string.format("%.2f",lasted).." s for a duration of 3.2 s plus the chief's 0.5 s")
end

-- 5. the music and the counters ------------------------------------------------------------------------------------------------------------------------------------------------------------------
do
    local r=rig()
    local s=world({kart(0,0),kart(10,0)},{true})
    s.karts[2].pit.state="PIT_SERVICING";s.karts[2].pit.service=.5
    pit.step(r.state,s)
    check(#r.hooks==0,"an AI service does not duck the music")
    s.karts[1].pit.state="PIT_SERVICING";s.karts[1].pit.service=.5
    pit.step(r.state,s);pit.step(r.state,s)
    check(#r.hooks==1 and r.hooks[1].active==true,"the player's service ducks it once")
    s.karts[1].pit.state="RACING";pit.step(r.state,s)
    check(#r.hooks==2 and r.hooks[2].active==false,"and releases it")
    r.done()
end

-- 6. the pit limiter (A-19): engaged on the first limited state, released on PIT_MERGE, silent until the game registers a sound ----------------------------------------------------------------
do
    local registry=require "game.content.audio.sounds"
    check(registry.pit_limiter_on==nil and registry.pit_limiter_off==nil,"the game has no limiter sound registered: nothing may be heard of the limiter until the owner has listened (A-19)")
    -- the states of one real stop, in the order of the engine run (tests/fixtures/pit_stop_engine_1_14_1.json): PIT_SPEED_LIMITED lasts ONE step, PIT_MERGE a few
    local LANE={"RACING","PIT_REQUESTED","PIT_ENTRY","PIT_ENTRY","PIT_SPEED_LIMITED","PIT_APPROACH","PIT_APPROACH","PIT_STOPPED","PIT_SERVICING","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_EXIT","PIT_MERGE","PIT_MERGE","PIT_MERGE","RACING","RACING"}
    local function drive(r,s,i,lane)
        local at=function(name) return name end
        local seen={}
        for n,name in ipairs(lane) do
            r.now=r.now+DT
            s.karts[i].pit.state=at(name);s.karts[i].pit.service=name=="PIT_SERVICING" and 0 or 0
            pit.step(r.state,s)
            seen[n]=#r.edges
        end
        return seen
    end
    local function limiter_rig()
        local r=rig()
        r.edges={}
        r.state.on_pit_limiter=function(kart,event,sound,pit_state,registered,granted) r.edges[#r.edges+1]={kart=kart,event=event,sound=sound,state=pit_state,registered=registered,granted=granted,t=r.now} end
        return r
    end
    -- no sound registered (the game today): the edges are seen and counted, nothing is asked of the voice service
    do
        local r=limiter_rig()
        local s=world({kart(0,0)},{true})
        local seen=drive(r,s,1,LANE)
        check(#r.edges==2 and r.edges[1].event=="on" and r.edges[2].event=="off","one engage and one release per stop ("..#r.edges.." edges)")
        check(r.edges[1].state=="PIT_SPEED_LIMITED" and seen[4]==0 and seen[5]==1,"engaged on the one step of PIT_SPEED_LIMITED, not before (PIT_ENTRY is not limited yet)")
        check(r.edges[2].state=="PIT_MERGE" and seen[13]==1 and seen[14]==2,"released on the first step of PIT_MERGE, not at PIT_EXIT and not again at RACING")
        check(#r.cues==0,"with no registered sound nothing is asked of the voice service")
        local lc=r.state.pit_audio.limiter
        check(lc.silent==2 and lc.on==0 and lc.off==0 and lc.refused==0,"the two edges are counted as silent ("..lc.silent..")")
        check(not r.edges[1].registered and not r.edges[2].registered and not r.edges[1].granted,"and the hook says there was no sound")
        check(#(r.log or {})==0 and r.state.pit_audio.counts.cues==0,"the limiter is not a crew sound: the service counters stay at zero when the kart is not served")
        -- a second stop engages again
        drive(r,s,1,LANE)
        check(#r.edges==4 and r.edges[3].event=="on" and r.edges[4].event=="off","a second stop engages and releases again")
        r.done()
    end
    -- sounds registered (a stub, as S4-09 would register approved files): played once each, at the player's level, owned by the kart, not panned
    do
        local r=limiter_rig()
        registry.pit_limiter_on={category="sfx",bank="race",max_voices=1};registry.pit_limiter_off={category="sfx",bank="race",max_voices=1}
        local s=world({kart(0,0)},{true})
        drive(r,s,1,LANE)
        registry.pit_limiter_on=nil;registry.pit_limiter_off=nil
        check(#r.cues==2 and r.cues[1].id=="pit_limiter_on" and r.cues[2].id=="pit_limiter_off","engaged and released are two sounds in that order ("..#r.cues..")")
        check(near(r.cues[1].gain,pit.HUMAN_GAIN) and r.cues[1].pan==0 and r.cues[1].owner==1 and r.cues[2].owner==1,"at the player's level, not panned, owned by the player's kart")
        check(r.edges[1].registered and r.edges[1].granted and r.edges[2].registered and r.edges[2].granted,"the hook says both were asked and heard")
        local lc=r.state.pit_audio.limiter
        check(lc.on==1 and lc.off==1 and lc.silent==0 and lc.refused==0,"counted: one on, one off")
        r.done()
    end
    -- a refusal of the voice service is counted, not hidden
    do
        local r=limiter_rig();r.refuse=true
        registry.pit_limiter_on={category="sfx",bank="race",max_voices=1};registry.pit_limiter_off={category="sfx",bank="race",max_voices=1}
        local s=world({kart(0,0)},{true})
        drive(r,s,1,LANE)
        registry.pit_limiter_on=nil;registry.pit_limiter_off=nil
        local lc=r.state.pit_audio.limiter
        check(lc.refused==2 and lc.on==0 and lc.off==0 and not r.edges[1].granted,"two refused voices are counted as refused ("..lc.refused..")")
        r.done()
    end
    -- the first limited state the audio sees is PIT_APPROACH (a step of PIT_SPEED_LIMITED was not seen): engaged there, once
    do
        local r=limiter_rig()
        local s=world({kart(0,0)},{true})
        drive(r,s,1,{"RACING","PIT_ENTRY","PIT_APPROACH","PIT_APPROACH","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE","RACING"})
        check(#r.edges==2 and r.edges[1].state=="PIT_APPROACH" and r.edges[2].state=="PIT_MERGE","a missed PIT_SPEED_LIMITED engages on the first limited state seen ("..tostring(r.edges[1] and r.edges[1].state)..")")
        r.done()
    end
    -- a queue that gives up waiting in the lane still goes out through PIT_EXIT and PIT_MERGE; a kart that leaves the limited states by RACING directly releases once
    do
        local r=limiter_rig()
        local s=world({kart(0,0)},{true})
        drive(r,s,1,{"RACING","PIT_ENTRY","PIT_SPEED_LIMITED","PIT_WAITING","PIT_WAITING","RACING","RACING"})
        check(#r.edges==2 and r.edges[2].event=="off" and r.edges[2].state=="RACING","a kart that leaves the limited states without PIT_MERGE releases once, at RACING")
        -- a kart seen first in PIT_MERGE engaged nothing and releases nothing
        local r2=limiter_rig()
        local s2=world({kart(0,0)},{true})
        drive(r2,s2,1,{"PIT_MERGE","PIT_MERGE","RACING","RACING"})
        check(#r2.edges==0,"a kart first seen in PIT_MERGE makes no edge")
        -- a kart first seen in the middle of a service (a staged probe, a restored state) is bound by the limit but engages nothing; it is released at PIT_MERGE
        local r4=limiter_rig()
        local s4=world({kart(0,0)},{true})
        drive(r4,s4,1,{"PIT_SERVICING","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE","RACING"})
        check(#r4.edges==1 and r4.edges[1].event=="off" and r4.edges[1].state=="PIT_MERGE" and r4.state.pit_audio.limiter.joined==1,"a kart first seen in PIT_SERVICING engages nothing (counted as joined) and is released at PIT_MERGE ("..#r4.edges.." edges)")
        r4.done()
        -- a request taken back before the lane never engages
        local r3=limiter_rig()
        local s3=world({kart(0,0)},{true})
        drive(r3,s3,1,{"RACING","PIT_REQUESTED","RACING","RACING"})
        check(#r3.edges==0,"a request taken back before the lane makes no edge")
        r.done();r2.done();r3.done()
    end
    -- another racer's lane makes no sound of the player's limiter; the second human has its own
    do
        local r=limiter_rig()
        local s=world({kart(0,0),kart(10,0),kart(20,0)},{true,false,true})
        for n,name in ipairs(LANE) do
            r.now=r.now+DT
            for i=1,3 do s.karts[i].pit.state=name end
            pit.step(r.state,s)
        end
        local per={}
        for _,e in ipairs(r.edges) do per[e.kart]=(per[e.kart] or 0)+1 end
        check(per[1]==2 and per[2]==nil and per[3]==2,"both humans engage and release, the AI does not")
        r.done()
    end
    -- the limiter beside a complete service changes nothing of the six sounds of the crew
    do
        local r=limiter_rig()
        registry.pit_limiter_on={category="sfx",bank="race",max_voices=1};registry.pit_limiter_off={category="sfx",bank="race",max_voices=1}
        local s=world({kart(0,0)},{true})
        for _,name in ipairs({"PIT_ENTRY","PIT_SPEED_LIMITED","PIT_APPROACH","PIT_STOPPED"}) do s.karts[1].pit.state=name;pit.step(r.state,s) end
        serve(r,s,1,3,30)
        for _,name in ipairs({"PIT_RELEASE","PIT_EXIT","PIT_MERGE","RACING"}) do s.karts[1].pit.state=name;pit.step(r.state,s) end
        registry.pit_limiter_on=nil;registry.pit_limiter_off=nil
        local ids={};for _,c in ipairs(r.cues) do ids[#ids+1]=c.id end
        check(table.concat(ids,",")=="pit_limiter_on,pit_wrench,pit_wheel_off,pit_wheel_laydown,pit_wheel_fit,pit_mount,pit_wrench,pit_limiter_off","engaged, the six sounds of the service in the order of the picture, released ("..table.concat(ids,",")..")")
        check(r.state.pit_audio.counts.cues==6 and r.state.pit_audio.counts.services==1,"the service counters count the crew only")
        r.done()
    end
end

print("AUDIO PIT PASS: "..checks.." checks")
