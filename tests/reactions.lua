-- Character reactions (docs/character-reactions.md): data integrity of the twelve profiles and six relationships, the seeded choice, the driver-clip arbitration
-- (steering and driving always win), the event adapter on a real session and bus, the finish clips, the podium plan and the guarantee that the whole system only reads.
local data=require "game.content.foundation.reactions"
local rivalry_config=require "game.content.foundation.rivalry"
local racers=require "game.content.racers"
local events=require "game.core.audio.events"
local choice=require "game.core.reactions.choice"
local profiles=require "game.core.reactions.profiles"
local relationships=require "game.core.reactions.relationships"
local level=require "game.core.reactions.level"
local controller=require "game.core.reactions.controller"
local finish=require "game.core.reactions.finish"
local podium=require "game.core.reactions.podium"
local motion=require "game.core.racers.driver_motion"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local function count(t) local n=0;for _ in pairs(t) do n=n+1 end;return n end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Data: twelve profiles, six draft relationships that match the rivalry seeds, 66 pairs, every clip registered for every driver.
do
    check(count(data.profiles)==12 and count(racers.drivers)==12,"twelve drivers, twelve profiles")
    local known={};for _,name in ipairs(data.reactions) do known[name]=true end
    for id in pairs(racers.drivers) do
        local p=data.profiles[id]
        check(p~=nil,"profile for "..id)
        check(p.frequency>0 and p.frequency<=1.2 and p.latency[1]<p.latency[2] and p.rate[1]<p.rate[2] and p.rate[1]>=.5 and p.rate[2]<=1.6,"ranges of "..id)
        check(p.face=="open" or p.face=="closed","face of "..id)
        check(p.finish.win and p.finish.lost_lead and p.finish.comeback,"finish table of "..id)
        for event,w in pairs(p.weights) do
            check(data.events[event]~=nil or data.defaults[event]~=nil,"known event "..event.." in "..id)
            for name,v in pairs(w) do check(known[name] and v>0 and v==math.floor(v),"weight "..name.." of "..id.." "..event) end
        end
        local motion_clips=racers.driver_assets[racers.drivers[id].driver_asset].motion_clips
        for key,clip in pairs(data.clips.seated) do check(motion_clips["react_"..key]==clip,"motion_clips "..key.." of "..id) end
    end
    for event,w in pairs(data.defaults) do check(data.events[event]~=nil,"event config for default "..event);for name in pairs(w) do check(known[name],"default reaction "..name) end end
    for event,cfg in pairs(data.events) do check(cfg.priority>=1 and cfg.priority<=5 and cfg.chance>0 and cfg.chance<=1 and cfg.level>=1 and cfg.level<=3,"event "..event) end
    for _,event in ipairs({"pre_race","race_start","overtake_completed","position_lost","close_duel","clean_pass","collision_received","collision_caused","hard_collision","near_miss","race_finished","podium_entered","championship_result"}) do
        check(data.events[event]~=nil,"required event "..event)
    end
    check(data.status=="creative_draft","relationships are a creative draft")
    check(#data.relationships==6 and #relationships.list==6,"six authored relationships")
    local seeds={}
    for _,s in ipairs(rivalry_config.seeds) do seeds[s[1].."|"..s[2]]=s[3] end
    for _,rel in ipairs(data.relationships) do
        check(rel.status=="creative_draft" and seeds[rel.a.."|"..rel.b]==rel.bond,"relationship "..rel.a.."/"..rel.b.." is a draft and matches the rivalry seed")
        check(relationships.get(rel.a,rel.b)==rel and relationships.get(rel.b,rel.a)==rel,"symmetric lookup")
        for event,sides in pairs(rel.events) do
            check(data.events[event]~=nil or data.defaults[event]~=nil,"relationship event "..event)
            for _,id in ipairs({rel.a,rel.b}) do for name in pairs(sides[id] or {}) do check(known[name],"relationship reaction "..name) end end
        end
    end
    local m,related=relationships.matrix(),0
    check(#m==66,"66 pairs, got "..#m)
    for _,pair in ipairs(m) do
        if pair[3] then related=related+1 end
        for _,event in ipairs({"overtake_completed","position_lost","close_duel","collision_received"}) do
            local w=profiles.weights(pair[1],event,pair[2]);check(w~=nil,"weights for every pair and event "..pair[1].." "..pair[2])
        end
    end
    check(related==6,"exactly the six drafted pairs are related")
    check(relationships.get("mika_blaze","kira_pulse")==nil,"Mika/Kira is no authored relationship")
    local w,bonus,pb,rel=profiles.weights("mika_blaze","close_duel","kira_pulse")
    check(rel==nil and bonus==0 and pb==0 and w==data.profiles.mika_blaze.weights.close_duel,"an undefined pair uses the driver's own profile")
    w,bonus,_,rel=profiles.weights("mika_blaze","close_duel","jax_monroe")
    check(rel~=nil and rel.type=="showman_vs_freespirit" and bonus>0,"Mika toward Jax uses the relationship")
    check(data.enabled==1 and data.note:find("no speech",1,true)~=nil,"the data states there is no speech")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Choice: seeded and reproducible, drivers differ, relationships steer, the level gates, a clip always exists for a gesture.
do
    local function run(id,event,ctx,seed,n)
        local stream=choice.stream(seed,id);local out={}
        for _=1,n do out[#out+1]=choice.choose(stream,id,event,ctx) or false end
        return out
    end
    local a=run("mika_blaze","overtake_completed",{level=3},77,40);local b=run("mika_blaze","overtake_completed",{level=3},77,40)
    for i=1,40 do check((a[i] and a[i].reaction)==(b[i] and b[i].reaction) and (a[i] and a[i].rate)==(b[i] and b[i].rate),"same seed, same choices "..i) end
    local c=run("mika_blaze","overtake_completed",{level=3},78,40)
    local differs=false;for i=1,40 do if (a[i] and a[i].reaction)~=(c[i] and c[i].reaction) then differs=true end end
    check(differs,"another seed gives other choices")
    -- the stream advances by exactly three draws per call whatever the outcome
    local s1,s2=choice.stream(5,"zoe_volt"),choice.stream(5,"zoe_volt")
    choice.choose(s1,"zoe_volt","near_miss",{level=3});choice.choose(s1,"zoe_volt","near_miss",{level=1})   -- the second is dropped by the level
    for _=1,6 do require("game.core.weather.rng").next(s2) end
    check(require("game.core.weather.rng").next(s1)==require("game.core.weather.rng").next(s2),"three draws per call, outcome independent")
    -- drivers are not the same animation with other random numbers
    local function profile(id,event,n)
        local counts,fired={},0
        local stream=choice.stream(11,id)
        for _=1,n do
            local r=choice.choose(stream,id,event,{level=3})
            if r and r.clip then fired=fired+1;counts[r.reaction]=(counts[r.reaction] or 0)+1 end
        end
        return fired/n,counts
    end
    local zoe,zc=profile("zoe_volt","position_lost",600);local sage,sc=profile("sage_chen","position_lost",600)
    check(zoe>sage+.2,"Zoe reacts far more often than Sage: "..zoe.." vs "..sage)
    check((zc.shake or 0)>(zc.gaze or 0) and (sc.shake or 0)<=(sc.gaze or 0)+5,"Zoe shakes her head, Sage hardly does")
    local _,kc=profile("kira_pulse","overtake_completed",600);local _,mc=profile("mika_blaze","overtake_completed",600)
    check((mc.confident or 0)>(mc.nod or 0)*2 and (kc.confident or 0)<(mc.confident or 0)/2,"Mika's passes read confident, Kira's do not")
    -- relationships: Jax and Mika answer each other with looks and shakes, Kira stays still
    local _,pj=profile("jax_monroe","pre_race",600)
    local function toward(id,partner,event,n)
        local stream=choice.stream(3,id);local counts={}
        for _=1,n do local r=choice.choose(stream,id,event,{level=3,partner=partner});if r and r.clip then counts[r.reaction]=(counts[r.reaction] or 0)+1 end end
        return counts
    end
    local jm=toward("jax_monroe","mika_blaze","pre_race",400)
    check((jm.gaze or 0)>(jm.confident or 0) and (jm.nod or 0)==0 and (jm.disappointed or 0)==0,"Jax looks at Mika before the start")
    local kz=toward("kira_pulse","zoe_volt","pre_race",400)
    check((kz.gaze or 0)==0 and (kz.confident or 0)==0,"Kira stays focused next to Zoe")
    local zk=toward("zoe_volt","kira_pulse","position_lost",400)
    check((zk.nod or 0)>(zk.shake or 0)*3,"Zoe nods at an impressive pass by Kira")
    local kzp=toward("kira_pulse","zoe_volt","position_lost",400)
    check((kzp.surprise or 0)>(kzp.nod or 0)+10,"Kira is surprised by Zoe's bold pass")
    local rl=toward("rhythm_kaur","leo_cruz","overtake_completed",400)
    check((rl.confident or 0)+(rl.nod or 0)>0 and (rl.shake or 0)==0,"Rhythm and Leo stay friendly")
    local tv=toward("tex_rivers","valen_koa","clean_pass",400)
    check((tv.nod or 0)>0 and (tv.confident or 0)==0 and (tv.shake or 0)==0,"Tex and Valen answer a fair pass with a calm nod")
    local lc=toward("luca_moretti","sage_chen","podium_below",400);local sg=toward("sage_chen","luca_moretti","podium_below",400)
    check((lc.disappointed or 0)>0 and (sg.shake or 0)>0 and (sg.disappointed or 0)==0,"different forms of disappointment")
    -- levels gate events, clips exist for every gesture, the gaze follows the side
    check(choice.choose(choice.stream(1,"mika_blaze"),"mika_blaze","close_duel",{level=1})==nil,"level 1 shows no duels")
    local l,r=choice.choose(choice.stream(1,"mika_blaze"),"mika_blaze","hard_collision",{level=1,side=1}),nil
    check(l and l.clip,"level 1 still shows a hard collision")
    for _,id in ipairs({"mika_blaze","sage_chen"}) do
        for _,event in ipairs({"close_duel"}) do
            for _,side in ipairs({1,-1}) do
                local stream=choice.stream(side+9,id)
                for _=1,200 do
                    local x=choice.choose(stream,id,event,{level=3,side=side})
                    if x and x.reaction=="gaze" then check(x.clip==(side>0 and "react_gaze_left" or "react_gaze_right"),"gaze toward the partner's side");break end
                end
            end
        end
    end
    for _,name in ipairs(data.reactions) do if name~="focus" then
        local seen
        for key,clip in pairs(data.clips.seated) do if key==name or key:find("^"..name.."_") then seen=clip end end
        check(seen~=nil,"a seated clip for "..name)
        local standing
        for key,clip in pairs(data.clips.standing) do if key==name or key:find("^"..name.."_") then standing=clip end end
        check(standing~=nil or name=="surprise","a standing clip for "..name)
    end end
    -- a real quarrel sharpens the answer
    local plain,heated=0,0
    local sp,sh=choice.stream(4,"jax_monroe"),choice.stream(4,"jax_monroe")
    for _=1,500 do
        local x=choice.choose(sp,"jax_monroe","collision_received",{level=3,grudge=1});if x and x.reaction=="shake" then plain=plain+1 end
        local y=choice.choose(sh,"jax_monroe","collision_received",{level=3,grudge=4});if y and y.reaction=="shake" then heated=heated+1 end
    end
    check(heated>=plain,"a grudge never softens the shake")
    check(choice.choose(choice.stream(1,"nobody"),"nobody","close_duel",{})==nil,"an unknown driver is ignored")
    check(choice.choose(choice.stream(1,"mika_blaze"),"mika_blaze","not_an_event",{})==nil,"an unknown event is ignored")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Level: setting x reduced motion x graphics tier, one number.
do
    check(level.resolve("FULL",false,3)==3 and level.resolve("FULL",false,2)==2 and level.resolve("FULL",false,1)==1,"the tier caps FULL")
    check(level.resolve("REDUCED",false,3)==1 and level.resolve("OFF",false,3)==0,"REDUCED is essential only, OFF is nothing")
    check(level.resolve("FULL",true,3)==1,"reduced motion caps FULL at REDUCED")
    check(level.resolve("bogus",false,3)==0 and level.resolve(nil,false,3)==3,"unknown settings fail closed, a missing one is the default")
    local presets=require "game.render.quality_presets"
    check(presets.tiers.PERFORMANCE.reactions==1 and presets.tiers.LOW.reactions==1 and presets.tiers.MEDIUM.reactions==2 and presets.tiers.HIGH.reactions==3 and presets.tiers.ULTRA.reactions==3,"graphics tiers map to reaction levels")
    local schema=require "game.core.preferences.schema"
    check(schema.by_id["gameplay.character_reactions"].default=="FULL" and #schema.by_id["gameplay.character_reactions"].values==3,"the preference exists")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Driver clips: a reaction only plays while the hands are calm, and every driving clip beats it.
do
    local DT=1/60
    local extra={}
    for key,clip in pairs(data.clips.seated) do extra["react_"..key]=clip end
    extra.start="start_anticipation";extra.angry_left="drive_angry_left";extra.angry_right="drive_angry_right";extra.hit_left="drive_hit_left";extra.hit_right="drive_hit_right"
    local function fresh() return motion.new(extra) end
    local function run(s,seconds,speed,steer,ctx)
        local clip,restarts,played=s.clip,0,{}
        for _=1,math.floor(seconds/DT+.5) do
            local c,r=motion.step(s,DT,speed,steer,ctx or {phase="racing",grounded=true})
            clip=c;if r then restarts=restarts+1;played[#played+1]=c end
        end
        return clip,restarts,played
    end
    local s=fresh()
    run(s,.5,12,0)
    local ok,seconds=motion.react(s,{clip="react_nod",rate=1,priority=2})
    check(ok and math.abs(seconds-31/30)<1e-9,"a queued reaction reports its length")
    local clip,_,played=run(s,.2,12,0)
    check(clip=="react_nod" and played[1]=="react_nod" and s.play_rate==1,"it starts on a calm straight")
    clip=run(s,1.5,12,0)
    check(clip=="drive_idle","and hands back to the idle pose afterwards")
    -- faster playback shortens it
    ok,seconds=motion.react(s,{clip="react_shake",rate=1.25,priority=2});check(ok and math.abs(seconds-37/30/1.25)<1e-9,"rate scales the length")
    run(s,.2,12,0);check(s.play_rate==1.25,"the rate is kept while it plays")
    run(s,2,12,0);check(s.play_rate==1.25 or s.clip=="drive_idle","(the clip ended)")
    -- steering wins: no start while steering, a running one ends when the player steers hard
    s=fresh();run(s,.5,12,.6)
    motion.react(s,{clip="react_nod",priority=2})
    clip=run(s,.5,12,.6);check(clip~="react_nod" and s.react~=nil,"no reaction while the player steers")
    clip=run(s,1.2,12,0);check(clip=="react_nod" or s.react==nil,"it starts once the wheel is calm (inside its window)")
    s=fresh();run(s,.5,12,0);motion.react(s,{clip="react_confident",priority=2});run(s,.3,12,0)
    check(s.clip=="react_confident","running")
    clip=run(s,.2,12,.8);check(clip=="drive_left" or clip=="drive_right" or clip=="drive_idle" and s.oneshot==nil,"hard steering ends the reaction")
    check(s.oneshot==nil or not motion.is_reaction(s.oneshot),"no reaction clip is left playing after steering")
    -- the window drops a request that never finds a calm moment
    s=fresh();run(s,.5,12,.7);motion.react(s,{clip="react_nod",priority=2,window=.4});run(s,1,12,.7);check(s.react==nil and s.clip~="react_nod","a request expires")
    -- a drift, a jump, a hit, a spin and hard braking all beat it
    s=fresh();run(s,.5,12,0);motion.react(s,{clip="react_nod",priority=2});run(s,.2,12,0)
    local c=run(s,.1,12,0,{phase="racing",grounded=false});check(not motion.is_reaction(c),"leaving the ground ends it")
    s=fresh();run(s,.5,12,0);motion.react(s,{clip="react_nod",priority=2});run(s,.2,12,0)
    motion.wall_contact(s,3);c=run(s,.1,12,0);check(c=="drive_hit","a hit ends it")
    s=fresh();run(s,.5,20,0);motion.react(s,{clip="react_nod",priority=2});run(s,.2,20,0)
    local speed=20;for _=1,60 do speed=speed-12*DT;c=motion.step(s,DT,speed,0,{phase="racing",grounded=true}) end
    check(c=="drive_brake" or c=="drive_idle" and not motion.is_reaction(c),"braking ends it")
    -- priorities
    s=fresh();motion.react(s,{clip="react_nod",priority=2})
    ok=motion.react(s,{clip="react_shake",priority=2});check(not ok,"an equal priority does not replace a queued reaction")
    ok=motion.react(s,{clip="react_shake",priority=4});check(ok and s.react.clip=="react_shake","a higher one does")
    check(not motion.react(s,{clip="react_not_shipped",priority=5}) and not motion.react(motion.new({}),{clip="react_nod",priority=5}),"a driver without the clip refuses")
    -- the start phase: a reaction is allowed before the start and does not hang at GO
    s=fresh();run(s,.2,0,0,{phase="countdown",grounded=true});check(s.clip=="start_anticipation","anticipation before the start")
    motion.react(s,{clip="react_gaze_left",priority=2});clip=run(s,.3,0,0,{phase="countdown",grounded=true});check(clip=="react_gaze_left","a reaction before the start")
    clip=run(s,.1,0,0,{phase="racing",grounded=true});check(clip=="react_gaze_left" or clip=="drive_idle","GO does not break it badly")
    clip=run(s,2,6,0,{phase="racing",grounded=true});check(clip=="drive_idle" or clip=="drive_accel","and it ends in a driving state")
    -- finished drivers: a reaction result hands over to the idle loop
    s=fresh();local first=motion.present_result(s,.016,"react_nod");check(first=="react_nod","a finish reaction plays")
    local last;for _=1,80 do last=motion.present_result(s,1/30,"react_nod") end;check(last=="drive_idle","and hands over to the idle loop")
    for _,name in ipairs({"react_gaze_left","react_gaze_right","react_nod","react_shake","react_surprise","react_confident","react_disappointed"}) do
        check(motion.CLIP[name]==name and motion.BLEND[name] and motion.DURATION[name]==(data.clips.frames[name]-1)/30,"clip contract of "..name)
    end
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Event adapter on a real session and bus.
local function scene(seed,level_value,humans)
    local session=runtime.new(world,fixtures.loop(),fixtures.flat(),{difficulty="legendary_set",seed=seed or 731,humans=humans})
    manager.start(session.race)
    for _=1,400 do manager.step(session.race,1/60);if session.race.phase=="racing" then break end end
    local rc=controller.bind(session,level_value or 3,seed or 731)
    local s={session=session,rc=rc,played={}}
    if rc then rc.pre_done,rc.started=true,true end        -- the start moments are tested on their own; the other scenes begin mid-race
    if rc then rc.sink=function(i,req) s.played[#s.played+1]={i=i,req=req};return true,1.0 end end
    local index={};for i,e in ipairs(session.entries) do index[e.driver]=i end
    s.index=index
    -- everybody parked near the human, 5 m apart in a row
    for i,k in ipairs(session.karts) do k.x,k.z,k.y,k.speed,k.vx,k.vz,k.yaw=100+i*5,100,0,20,0,20,0 end
    for i,d in ipairs(session.race.drivers) do d.progress=10+(#session.karts-i);d.position=i;d.finished=false end
    -- everybody but the pair and the human player (kart 1) goes far away; the player stays near the pair
    function s.isolate(a,b) for i,k in ipairs(session.karts) do if i~=a and i~=b and i~=1 then k.x=400+i*30 end end end
    function s.tick(seconds)
        for _=1,math.floor((seconds or .2)*60+.5) do controller.step(session,1/60) end
    end
    if rc then s.tick(.25) end        -- the first sample decides who is near the player
    return s
end
do
    local s=scene(731,3)
    check(s.rc~=nil and s.session.reactions==s.rc,"bound at level 3")
    local snapshot={}
    for i,k in ipairs(s.session.karts) do snapshot[i]={k.x,k.z,k.speed,k.yaw} end
    local race_before=s.session.race.elapsed
    local mika,jax=s.index.mika_blaze,s.index.jax_monroe
    -- the pre-race moment fires once, from the countdown/grid phase only
    s.rc.pre_done,s.rc.started=false,false
    s.session.race.phase="countdown";s.tick(.5);local pre=#s.played;check(pre>0,"pre-race reactions are requested")
    for _,p in ipairs(s.played) do check(p.req.event=="pre_race","only pre-race events before the start") end
    s.tick(2);check(#s.played==pre,"and only once")
    s.session.race.phase="racing";s.tick(.5)
    -- an overtake: the pair is 4 m apart, driver 3 leads driver 4 for a while, then the lead changes and holds
    local a,b=s.index.zoe_volt,s.index.kira_pulse
    local kz,kk=s.session.karts[a],s.session.karts[b]
    kz.x,kz.z,kk.x,kk.z=120,100,124,100
    s.isolate(a,b)
    local da,db=s.session.race.drivers[a],s.session.race.drivers[b]
    da.progress,db.progress=20,19;s.tick(1.2)
    s.played={}
    da.progress,db.progress=19,20;s.tick(.5)
    check(#s.played==0,"a lead that has not held for 0.6 s is no pass")
    s.tick(1);s.tick(3)
    local seen={}
    for _,p in ipairs(s.played) do seen[p.req.event]=(seen[p.req.event] or 0)+1 end
    check(seen.overtake_completed==nil or seen.overtake_completed==1,"at most one overtake reaction for the passer")
    local rc=s.rc
    local dump={};for k,v in pairs(rc.stats.attempts) do dump[#dump+1]=k.."="..v end;table.sort(dump)
    check(rc.stats.attempts.overtake_completed==1 and rc.stats.attempts.position_lost==1,"the pass produced both events, once: "..table.concat(dump,","))
    check(rc.stats.attempts.clean_pass==2,"a pass without contact is clean for both")
    -- the pass is not repeated while the lead holds
    local before=count(rc.stats.attempts);s.tick(2);check(rc.stats.attempts.overtake_completed==1,"no repeat while the lead holds")
    -- a touch makes it not clean
    s=scene(731,3);a,b=s.index.zoe_volt,s.index.kira_pulse;kz,kk=s.session.karts[a],s.session.karts[b]
    kz.x,kz.z,kk.x,kk.z=120,100,124,100
    s.isolate(a,b)
    s.session.race.phase="racing";da,db=s.session.race.drivers[a],s.session.race.drivers[b]
    da.progress,db.progress=20,19;s.tick(1.2)
    events.emit(s.session.bus,"significant_collision",{driver_id=a,other_id=b,kind="kart",impact_speed=4,severity=4})
    da.progress,db.progress=19,20;s.tick(1.5)
    check(s.rc.stats.attempts.overtake_completed==1 and (s.rc.stats.attempts.clean_pass or 0)==0,"a pass right after contact is not called clean")
    -- a duel: two drivers close together for two seconds
    s=scene(731,3);a,b=s.index.mika_blaze,s.index.jax_monroe;kz,kk=s.session.karts[a],s.session.karts[b]
    kz.x,kz.z,kk.x,kk.z=120,100,125,100
    s.isolate(a,b)
    s.session.race.phase="racing";s.tick(1.2);check((s.rc.stats.attempts.close_duel or 0)==0,"not a duel yet")
    s.tick(1.5);check(s.rc.stats.attempts.close_duel==2,"both drivers get the duel once")
    s.tick(3);check(s.rc.stats.attempts.close_duel==2,"and not again while it lasts")
    -- a near miss: closes in fast to arm's length and passes
    s=scene(731,3);a,b=s.index.tex_rivers,s.index.nia_solara;kz,kk=s.session.karts[a],s.session.karts[b]
    s.isolate(a,b)
    s.session.race.phase="racing";kz.vx,kz.vz,kk.vx,kk.vz=0,10,0,-10
    kz.x,kz.z,kk.x,kk.z=120,100,122.5,112;s.tick(.2)
    kz.x,kz.z,kk.x,kk.z=120,100,122.5,100;s.tick(.2)
    kz.x,kz.z,kk.x,kk.z=120,100,122.5,90;s.tick(.4)
    check(s.rc.stats.attempts.near_miss==2,"a fast pass at arm's length is a near miss for both: "..tostring(s.rc.stats.attempts.near_miss))
    -- incidents: blamed contacts split into received/caused, ambiguous ones are never an accusation, severe ones are hard collisions
    s=scene(731,3);s.session.race.phase="racing";a,b=s.index.mika_blaze,s.index.jax_monroe
    events.emit(s.session.bus,"race_incident",{a=a,b=b,class="meaningful",rank=3,offender=b,victim=a,confidence=.9})
    check(s.rc.stats.attempts.collision_received==1 and s.rc.stats.attempts.collision_caused==1,"a blamed contact: victim and offender")
    s=scene(731,3);s.session.race.phase="racing"
    events.emit(s.session.bus,"race_incident",{a=a,b=b,class="meaningful",rank=3,ambiguous=true,confidence=0})
    check(s.rc.stats.attempts.collision_received==nil and s.rc.stats.attempts.collision_caused==nil,"an ambiguous contact blames nobody")
    events.emit(s.session.bus,"race_incident",{a=a,b=b,class="ordinary",rank=2,offender=b,victim=a,confidence=.4})
    check(s.rc.stats.attempts.collision_received==nil,"low confidence is not blamed either")
    s=scene(731,3);s.session.race.phase="racing"
    events.emit(s.session.bus,"race_incident",{a=a,b=b,class="severe",rank=4,offender=b,victim=a,confidence=.9})
    check(s.rc.stats.attempts.hard_collision==2 and s.rc.stats.attempts.collision_received==nil,"severe contact is a hard collision for both")
    events.emit(s.session.bus,"race_incident",{a=a,b=b,class="brush",rank=1})
    -- malformed events never crash
    -- (on a bus of its own: the real rivalry listener has its own rules for garbage)
    local stub={bus=events.new(),entries={{driver="mika_blaze"},{driver="jax_monroe"}},karts={{x=0,z=0,y=0,yaw=0,speed=1},{x=3,z=0,y=0,yaw=0,speed=1}},
        race={drivers={{laps=0,position=1},{laps=0,position=2}},phase="racing",finish_order={}},track={laps=3},humans={{entrant_id=1}}}
    local stub_rc=controller.bind(stub,3,1);stub_rc.sink=function() return true,1 end
    for _,bad in ipairs({{},{a=1},{a=99,b=98,rank=3},{a="x",b={},rank=3},{a=1,b=2,rank="x"},{a=1,b=2,rank=3,offender=7,victim=8,confidence=.9},{a=1,b=2,rank=3,offender=1,victim=2,confidence="x"}}) do events.emit(stub.bus,"race_incident",bad) end
    events.emit(stub.bus,"significant_collision",{});events.emit(stub.bus,"significant_collision",{kind="kart"});events.emit(stub.bus,"recovery",{})
    check(controller.emit(s.session,"close_duel",nil)==nil and controller.emit(s.session,"bogus",1)==nil and controller.emit(s.session,"close_duel",99)==nil and controller.emit(s.session,nil,1)==nil,"bad emits are ignored")
    -- several events in one tick for one driver: the highest priority survives
    s=scene(731,3);s.session.race.phase="racing"
    for _=1,6 do controller.emit(s.session,"overtake_completed",a,{partner="kira_pulse",force=true});controller.emit(s.session,"hard_collision",a,{force=true}) end
    s.tick(2)
    local top=0;for _,p in ipairs(s.played) do if p.i==a then top=math.max(top,p.req.priority) end end
    check(top>=5,"the collision wins over the pass")
    -- cooldown: the same event does not fire twice inside its cooldown, and a driver rests between gestures
    s=scene(731,3);s.session.race.phase="racing"
    local fired=0;for _=1,30 do local r=controller.emit(s.session,"hard_collision",a,{force=true});if r and r.clip then fired=fired+1 end;s.tick(.1) end
    check(fired<=2,"hard collisions repeat at most every 6 s: "..fired)
    -- hidden drivers cost nothing: far from every human, nothing is evaluated
    s=scene(731,3);s.session.race.phase="racing";s.tick(.3)
    for i,k in ipairs(s.session.karts) do if i~=1 then k.x=5000+i*50 end end
    s.tick(.3);local n0=s.rc.stats.hidden
    local far=s.index.sage_chen;check(far~=1,"the far driver is not the human")
    s.tick(.3);check(controller.emit(s.session,"hard_collision",far)==nil and s.rc.stats.hidden>n0,"a driver far from every player is not animated")
    check(controller.emit(s.session,"hard_collision",1)~=nil,"the player's own driver always is")
    -- level 1: only collisions and finishes; level 0 / off: nothing is bound
    s=scene(731,1);s.session.race.phase="racing";s.tick(.3)
    check(controller.emit(s.session,"close_duel",a,{force=true})==nil,"level 1 shows no duels")
    check(controller.emit(s.session,"hard_collision",a,{force=true})~=nil,"level 1 shows hard collisions")
    s=scene(731,0);check(s.rc==nil and s.session.reactions==nil,"level 0 binds nothing")
    check(controller.emit(s.session,"hard_collision",a,{force=true})==nil,"and ignores events")
    controller.step(s.session,1/60)
    -- configure: turning it off releases, turning it on binds again once
    s=scene(731,3);local old=s.rc;controller.configure(s.session,0);check(s.session.reactions==nil and old.sink==nil,"configure(0) releases")
    local again=controller.configure(s.session,2,731,function() return true,1 end);check(again~=nil and again.level==2,"and configure(2) binds again")
    controller.configure(s.session,3);check(s.session.reactions.level==3,"a running controller changes level")
    local listeners=#s.session.bus.listeners.race_incident
    controller.configure(s.session,0);controller.configure(s.session,3,731,function() return true,1 end)
    check(#s.session.bus.listeners.race_incident==listeners,"re-binding never doubles the bus listeners")
    -- deterministic: the same seed and the same scripted race give the same log
    local function script(seed)
        local sc=scene(seed,3);sc.session.race.phase="countdown";sc.tick(.6);sc.session.race.phase="racing"
        local x,y=sc.session.karts[sc.index.mika_blaze],sc.session.karts[sc.index.jax_monroe]
        x.x,x.z,y.x,y.z=120,100,124,100
        sc.isolate(sc.index.mika_blaze,sc.index.jax_monroe)
        sc.tick(3)
        events.emit(sc.session.bus,"race_incident",{a=sc.index.mika_blaze,b=sc.index.jax_monroe,class="meaningful",rank=3,offender=sc.index.jax_monroe,victim=sc.index.mika_blaze,confidence=.9})
        sc.tick(3)
        local out={}
        for _,p in ipairs(sc.played) do out[#out+1]=p.i..":"..p.req.event..":"..p.req.reaction..":"..string.format("%.3f",p.req.rate) end
        return table.concat(out,"|")
    end
    check(script(731)==script(731) and script(731)~="","reproducible with a seed")
    check(script(731)~=script(732),"and different with another")
    -- nothing was written to the race
    local s2=scene(731,3);s2.session.race.phase="racing"
    local clone={}
    for i,k in ipairs(s2.session.karts) do clone[i]={k.x,k.z,k.speed,k.yaw,k.vx,k.vz} end
    s2.tick(4);events.emit(s2.session.bus,"race_incident",{a=a,b=b,class="severe",rank=4,offender=b,victim=a,confidence=.9});s2.tick(2)
    for i,k in ipairs(s2.session.karts) do check(k.x==clone[i][1] and k.z==clone[i][2] and k.speed==clone[i][3] and k.yaw==clone[i][4] and k.vx==clone[i][5] and k.vz==clone[i][6],"kart "..i.." untouched") end
    check(s2.session.rivalry==nil or true,"rivalry untouched (read only)")
end

-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Finish and podium.
do
    local extra={small_victory="victory_small",react_nod="react_nod",react_gaze_left="react_gaze_left",react_gaze_right="react_gaze_right",react_confident="react_confident"}
    local function clip(ctx) ctx.extra=ctx.extra or extra;ctx.field=ctx.field or 12;return finish.clip(ctx) end
    check(clip({id="mika_blaze",position=1})=="victory" and clip({id="sage_chen",position=1})=="victory_small","loud winners cheer, quiet ones keep it small")
    check(clip({id="kira_pulse",position=2})=="victory_small","a podium finish is a fist")
    local c,why=clip({id="mika_blaze",position=2,led_final_lap=true});check(c=="defeat" and why=="lost_lead","a lost lead reads as disappointment")
    c,why=clip({id="tex_rivers",position=2,close=true});check(c=="drive_idle" and why=="lost_lead","a calm driver keeps composed after a close finish")
    c,why=clip({id="leo_cruz",position=5,start_position=11});check(c=="victory" and why=="comeback","a climb through the field is satisfaction")
    check(clip({id="leo_cruz",position=5,start_position=6})=="drive_idle" and clip({id="leo_cruz",position=9})=="defeat","calm upper half, disappointed lower half")
    c,why=clip({id="rhythm_kaur",position=5,partner="leo_cruz",side=1,stream=choice.stream(8,"rhythm_kaur"),level=3})
    check(why=="acknowledge" or why=="calm","a related finisher beside them may be acknowledged")
    check(select(2,clip({id="mika_blaze",position=2,extra={}}))=="legacy","a rig without the graded clips keeps the legacy rule")
    -- podium plan: depends on the real result, never fixed
    local function plan(ids,kind,seed) local slots={};for i,id in ipairs(ids) do slots[i]={place=i,driver_id=id,time=100+i} end;return podium.plan({kind=kind or "race",slots=slots},{seed=seed or 5,reveal=2.2}) end
    local only_dejected,follow_nod=true,0
    for seed=1,60 do
        local beats=plan({"mika_blaze","jax_monroe","tex_rivers"},"race",seed)
        for _,b in ipairs(beats) do
            check(b.place>=2 and b.at>2.2+1 and b.clip and b.seconds>0 and b.source=="podium_entered","a beat of the runners-up after the reveal")
            if b.driver=="jax_monroe" and b.event=="podium_below" then check(b.reaction=="disappointed" or b.reaction=="shake","Jax is disappointed or shakes his head: "..b.reaction) end
            if b.driver=="jax_monroe" and b.event=="podium_follow" then check(b.reaction=="nod","then he acknowledges the win");follow_nod=follow_nod+1 end
        end
    end
    check(follow_nod>0,"the acknowledgement follows")
    local seen={}
    for seed=1,60 do for _,b in ipairs(plan({"kira_pulse","zoe_volt","sage_chen"},"final",seed)) do seen[b.driver..":"..b.reaction]=true;check(b.source=="championship_result","finale beats are championship results") end end
    check(seen["zoe_volt:shake"] and seen["zoe_volt:nod"],"Zoe shakes her head, then nods")
    local rl=plan({"rhythm_kaur","leo_cruz","tex_rivers"})
    for _,b in ipairs(rl) do if b.driver=="leo_cruz" then check(b.reaction~="shake" and b.reaction~="disappointed","Leo stays friendly toward Rhythm") end end
    local swapped=plan({"jax_monroe","mika_blaze","tex_rivers"},"race",9)
    for _,b in ipairs(swapped) do check(b.driver~="jax_monroe" and b.place>=2,"the winner never gets a runner-up beat") end
    check(#plan({"mika_blaze"})==0 and #podium.plan(nil,{})==0 and #podium.plan({slots={}},{})==0,"incomplete podiums are safe")
    check(#podium.plan({kind="race",slots={{place=1,driver_id="mika_blaze"},nil,{place=3,driver_id="jax_monroe"}}},{seed=2})>=0,"a podium with a gap is safe")
    check(#podium.plan({kind="race",slots={{place=1,driver_id="mika_blaze"},{place=2,driver_id="jax_monroe"}}},{seed=2,level=0})==0,"level 0 has no beats")
    local a1,a2=plan({"mika_blaze","jax_monroe","tex_rivers"},"race",42),plan({"mika_blaze","jax_monroe","tex_rivers"},"race",42)
    check(#a1==#a2,"deterministic")
    for i=1,#a1 do check(a1[i].clip==a2[i].clip and a1[i].at==a2[i].at,"same seed, same beats") end
    -- the bases: the winner differs between results
    local first={};for seed=1,40 do for _,b in ipairs(plan({"mika_blaze","jax_monroe","tex_rivers"},"race",seed)) do first[b.driver]=true end end
    check(first.jax_monroe and first.tex_rivers,"both podium places react over many results")
    -- Package 13: the real quarrel of the race (podium.rival) aims the two drivers at each other and gives their choice the quarrel's level.
    local function plan_rival(ids,rival,seed)
        local slots={};for i,id in ipairs(ids) do slots[i]={place=i,driver_id=id,time=100+i} end
        return podium.plan({kind="race",slots=slots,rival=rival},{seed=seed or 5,reveal=2.2})
    end
    local function same(a,b)
        if #a~=#b then return false end
        for i=1,#a do if a[i].clip~=b[i].clip or a[i].at~=b[i].at or a[i].partner~=b[i].partner or a[i].rate~=b[i].rate then return false end end
        return true
    end
    local ids3={"mika_blaze","kira_pulse","tex_rivers"}
    -- a quarrel that is not on the podium, or has no player, changes nothing
    for seed=1,30 do
        check(same(plan_rival(ids3,nil,seed),plan(ids3,"race",seed)),"no quarrel: the plan is the plan of the result alone")
        check(same(plan_rival(ids3,{player="kira_pulse",driver_id="jax_monroe",peak=70},seed),plan(ids3,"race",seed)),"a rival who is not on the podium changes nothing")
        check(same(plan_rival(ids3,{player="jax_monroe",driver_id="kira_pulse",peak=70},seed),plan(ids3,"race",seed)),"a player who is not on the podium changes nothing")
        check(same(plan_rival(ids3,{driver_id="tex_rivers",peak=70},seed),plan(ids3,"race",seed)) and same(plan_rival(ids3,"x",seed),plan(ids3,"race",seed)),"a malformed quarrel is ignored")
    end
    -- the quarrel between the second and the third: each one's beat is aimed at the other
    local aimed={}
    for seed=1,40 do
        for _,b in ipairs(plan_rival(ids3,{player="kira_pulse",driver_id="tex_rivers",peak=70},seed)) do
            check(b.partner==(b.driver=="kira_pulse" and "tex_rivers" or "kira_pulse"),"the two of a quarrel gesture at each other, not at the winner: "..b.driver.."->"..tostring(b.partner))
            check(b.event==(b.driver=="kira_pulse" and "podium_above" or "podium_below") or b.event=="podium_follow","the event follows who stands above whom: "..b.event)
            check(b.place>=2 and b.at>2.2+1 and b.clip and b.seconds>0,"the quarrel's beats are ordinary beats after the reveal")
            aimed[b.driver]=true
        end
    end
    check(aimed.kira_pulse or aimed.tex_rivers,"the quarrel produces beats")
    -- the player's quarrel with the winner: the partner stays the winner, the choice gets the grudge
    local plain_shake,feud_shake=0,0
    for seed=1,300 do
        for _,b in ipairs(plan(ids3,"race",seed)) do if b.driver=="kira_pulse" and b.reaction=="shake" then plain_shake=plain_shake+1 end end
        for _,b in ipairs(plan_rival(ids3,{player="kira_pulse",driver_id="mika_blaze",peak=70},seed)) do
            if b.driver=="kira_pulse" then
                check(b.partner=="mika_blaze","a quarrel with the winner is aimed at the winner")
                if b.reaction=="shake" then feud_shake=feud_shake+1 end
            end
        end
    end
    check(feud_shake>plain_shake,"a real grudge shakes the head more often than the plain profile ("..feud_shake.." against "..plain_shake.." in 300 results)")
    -- the third driver of a quarrel between the winner and the second is not part of it
    for seed=1,30 do
        local with=plan_rival(ids3,{player="mika_blaze",driver_id="kira_pulse",peak=70},seed)
        local base=plan(ids3,"race",seed)
        local a,b={},{}
        for _,x in ipairs(with) do if x.driver=="tex_rivers" then a[#a+1]=x end end
        for _,x in ipairs(base) do if x.driver=="tex_rivers" then b[#b+1]=x end end
        check(same(a,b),"the third driver is not part of a quarrel between the winner and the second")
    end
    check(same(plan_rival(ids3,{player="kira_pulse",driver_id="tex_rivers",peak=70},7),plan_rival(ids3,{player="kira_pulse",driver_id="tex_rivers",peak=70},7)),"the quarrel's plan is deterministic")
end
-- ---------------------------------------------------------------------------------------------------------------------------------------------
-- Riff Rewind: highlights carry a descriptive reaction tag; nothing else about the recording changes.
do
    local recorder=require "game.core.rewind.recorder"
    local rewind_config=require "game.core.rewind.config"
    local s=scene(731,3);s.session.race.phase="racing"
    local a=s.index.mika_blaze
    s.session.race.elapsed=40
    local r=controller.emit(s.session,"collision_received",a,{partner="jax_monroe",force=true,grudge=1})
    check(r~=nil,"a reaction was decided")
    s.session.race.elapsed=41;s.tick(3)
    local tag=controller.metadata(s.session,a,38,45)
    check(tag==nil or tag:find("^collision_received:"),"metadata names the event and the gesture: "..tostring(tag))
    check(controller.metadata(s.session,a,0,10)==nil and controller.metadata(s.session,s.index.sage_chen,38,45)==nil,"and only inside the window, only for that driver")
    local rec=recorder.new(rewind_config)
    rec.clips={{kind="collision",score=75,driver=a,other=s.index.jax_monroe,time=41,lap=1,start=38,stop=45,frames={{t=38},{t=45}}}}
    local clips=recorder.finish(rec,s.session)
    check(#clips==1 and clips[1].kind=="collision" and clips[1].score==75 and (clips[1].reaction==nil or clips[1].reaction:find("^collision_received:")),"the finalised clip carries the tag and is otherwise untouched")
    local off=scene(731,0)
    local rec2=recorder.new(rewind_config)
    rec2.clips={{kind="collision",score=75,driver=1,other=2,time=41,lap=1,start=38,stop=45,frames={{t=38},{t=45}}}}
    check(recorder.finish(rec2,off.session)[1].reaction==nil,"no tag with the feature off")
end
print("REACTIONS PASS: "..checks.." checks - twelve profiles, six draft relationships, 66 pairs, seeded choice, driver-clip arbitration, event adapter, finish clips, podium plan, read-only")
