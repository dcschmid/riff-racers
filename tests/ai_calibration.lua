-- Competitive calibration regressions (docs/competitive-calibration.md): drift opportunities from geometry, drift execution by skill and driver,
-- the racing temperaments (composure, patience, grit, closer, stubborn, boost sense), launch faults and the absence of human-specific code.
-- Pace and race-shape numbers are measured by tools/validation/ai_matrix.py; this file pins the mechanisms.
local difficulty=require "game.core.race.difficulty"
local participants=require "game.core.race.participants"
local quality=require "game.core.ai.quality"
local traffic=require "game.core.ai.traffic"
local mistakes=require "game.core.ai.mistakes"
local random=require "game.core.ai.random"
local driver=require "game.core.ai.driver"
local special=require "game.core.ai.special"
local path=require "game.core.ai.path"
local controller=require "game.core.kart.controller"
local query=require "game.core.track.query"
local routes=require "game.core.track.routes"
local fixtures=require "tests.fixtures"
local world=require "game.worlds.metal.world"
local circuit=require "game.worlds.metal.track"
local C=require "game.content.foundation.ai"
local checks=0
local function check(ok,why) checks=checks+1;assert(ok,why) end
local entries=participants.entries(12,nil,731)

-- A drift is possible in any sustained bend; the authored flag only adds. Short kinks and straights never qualify.
do
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    local bend,straight=0,0
    for i,d in ipairs(track.ai_path) do
        check(track.points[i].drift==nil,"the fixture carries no authored drift hint")
        if math.abs(d.curvature)>=C.drift_curve_min then check(d.drift==true and d.run~=nil,"a sustained bend in the drift band is a drift opportunity");bend=bend+1
        elseif math.abs(d.curvature)<.002 then check(not d.drift and d.run==nil,"a straight is never a drift opportunity");straight=straight+1 end
    end
    check(bend>20 and straight>20,"the fixture has bends and straights")
    local runs={};for _,d in ipairs(track.ai_path) do if d.run then runs[d.run]=true end end
    local count=0;for _ in pairs(runs) do count=count+1 end
    check(count==2,"each bend of the loop is one decision (two semicircles)")
    -- a kink shorter than the minimum run is not a bend worth a drift
    local kink=fixtures.loop{radius=3,step=2};query.prepare(kink);path.prepare(kink)
    local any=false;for _,d in ipairs(kink.ai_path) do if d.run and math.abs(d.curvature)>C.drift_curve_max then any=true end end
    check(not any,"a corner tighter than the drift band is not a drift opportunity")
    -- Two of the five tracks have no authored hint at all; every track now offers drift opportunities.
    for _,id in ipairs({"iron_chorus","razorline_riot","machine_reign","cathedral_of_ash","frostfire_run"}) do
        local catalog=require "game.content.catalog"
        local item=catalog.track(id);local t=require(item.runtime_module);query.prepare(t);path.prepare(t)
        local n=0;for _,d in ipairs(t.ai_path) do if d.drift then n=n+1 end end
        check(n>=#t.ai_path*.25,id.." offers drift opportunities on at least a quarter of its road")
    end
end

-- Drift execution grows with the difficulty and keeps the driver's own style.
do
    local last
    for _,d in ipairs(difficulty.data) do
        local c=quality.config(world.ai,d,entries,731)
        local by={};for _,p in ipairs(c.personalities) do by[p.identity]=p end
        check(by.nia_solara.drift_exec>by.rhythm_kaur.drift_exec,"Nia drifts better than Rhythm on every difficulty")
        local mean=0;for _,p in ipairs(c.personalities) do mean=mean+p.drift_exec/12 end
        check(not last or mean>last,"drift execution rises with the difficulty");last=mean
        check(by.mika_blaze.drift_delay>=0 and by.mika_blaze.drift_delay<=C.drift_delay_max,"a late commitment is bounded")
    end
end

-- Racing temperament: each trait moves its own decision, in the direction its name says, and a missing trait is neutral.
do
    local function p_with(patch)
        local p={aggression=.6,overtaking=.7,defending=.7,decision_interval=.1,following_distance=3.1,reaction=.1,risk=.6,composure=.5,patience=.3,grit=.3,closer=0,stubborn=.3}
        for k,v in pairs(patch or {}) do p[k]=v end
        return p
    end
    local track=fixtures.loop();query.prepare(track);path.prepare(track)
    track.points[1].x,track.points[1].z,track.points[1].dx,track.points[1].dz,track.points[1].yaw=0,0,0,50,0
    track.ai_path[1].width=14
    local function attacks(patch,setup)
        local total=0
        for id=1,160 do
            local ai=driver.new(id);ai.random=random.seed(731,id)
            if setup then setup(ai) end
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local front=controller.new{x=0,z=9,y=.28,yaw=0};front.speed=21;front.vz=21        -- barely slower: a marginal chance
            local p=p_with(patch)
            for tick=1,40 do
                traffic.scan(ai,k,{k,front},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,0)
                if ai.state=="OVERTAKE" then total=total+1;break end
            end
        end
        return total
    end
    check(attacks{patience=.9}<attacks{patience=.1},"a patient driver attacks a marginal chance less often than an impatient one")
    check(attacks({grit=1},function(ai) ai.lost_ground=1 end)>attacks({grit=1},function(ai) ai.lost_ground=0 end),"a gritty driver attacks more after losing ground")
    check(attacks({grit=0},function(ai) ai.lost_ground=1 end)==attacks({grit=0},function(ai) ai.lost_ground=0 end),"a driver without grit does not react to lost ground")
    check(attacks({closer=1},function(ai) ai.stage=0 end)<attacks({closer=1},function(ai) ai.stage=1 end),"a closer holds back early and attacks late")
    check(attacks({closer=0},function(ai) ai.stage=0 end)==attacks({closer=0},function(ai) ai.stage=1 end),"without the trait the stage of the race changes nothing")
    check(attacks({closer=-1},function(ai) ai.stage=0 end)>attacks({closer=-1},function(ai) ai.stage=1 end),"an opener attacks hardest in the early race")
    local function defends(patch)
        local total=0
        for id=1,200 do
            local ai=driver.new(id);ai.random=random.seed(731,id)
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local rear=controller.new{x=0,z=-8,y=.28,yaw=0};rear.speed=26;rear.vz=26
            local p=p_with(patch)
            for tick=1,40 do
                traffic.scan(ai,k,{k,rear},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,.02)
                if ai.state=="DEFEND" then total=total+1;break end
            end
        end
        return total
    end
    check(defends{stubborn=1}>defends{stubborn=0},"a stubborn driver protects its position more often")
    -- composure: pressure and contact raise a nervous driver's error odds and leave a composed one alone
    local function slips(composure)
        local n=0
        for id=1,400 do
            local ai=driver.new(id);ai.random=random.seed(731,id);ai.pressure=1;ai.near_count=5;ai.contact_time=-1
            mistakes.think(ai,controller.new{x=0,z=0,y=.28,yaw=0},{mistake_rate=2.5,composure=composure,consistency=.8,severe=0},0.5,1,.04)
            if ai.mistake then n=n+1 end
        end
        return n
    end
    check(slips(0)>slips(1)*1.5,"pressure and contact disturb a nervous driver far more than a composed one")
    -- A chaser on the tail rattles the driver ahead of it: the sensing is wider than a pass lane (ai.json pressure_*), and the slip is larger, wider and more often a hesitation or a missed apex.
    local function pressure_of(rear_x,rear_z,rear_speed)
        local ai=driver.new(1);ai.random=random.seed(731,1)
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
        local rear=controller.new{x=rear_x,z=rear_z,y=.28,yaw=0};rear.speed=rear_speed;rear.vz=rear_speed
        traffic.scan(ai,k,{k,rear},track,1,0);traffic.think(ai,k,track,1,p_with(),1,0,0)
        return ai.pressure
    end
    check(pressure_of(0,-8,22)>0,"a kart on the tail, in the driver's own lane, is pressure")
    check(pressure_of(C.comfortable_clearance+.9,-8,22)>0,"a kart on the tail one lane over still is pressure (the pass-lane band alone missed it)")
    check(pressure_of(C.pressure_band+1,-8,22)==0,"a kart far beside the line is not pressure")
    check(pressure_of(0,-C.pressure_range-2,22)==0,"a kart beyond the pressure range is not pressure")
    check(pressure_of(0,8,22)==0,"a kart ahead is not pressure on the driver behind it")
    check(pressure_of(0,-5,22)>pressure_of(0,-12,22),"a closer chaser rattles more")
    check(pressure_of(0,-8,27)>pressure_of(0,-8,22),"a chaser that is closing rattles more than one holding station")
    local function slip_stats(pressure)
        local n,strength,lane,soft,cooldown=0,0,0,0,0
        for id=1,4000 do
            local ai=driver.new(id);ai.random=random.seed(731,id);ai.pressure=pressure;ai.near_count=5;ai.contact_time=-10        -- a pack around it, so a driver without a chaser still has a base demand
            mistakes.think(ai,controller.new{x=0,z=0,y=.28,yaw=0},{mistake_rate=2.5,composure=.5,consistency=.6,severe=0},0.5,1,.04)
            if ai.mistake then
                n=n+1;strength=strength+ai.mistake_strength;lane=lane+math.abs(ai.mistake_lane)
                if ai.mistake=="hesitation" or ai.mistake=="miss_apex" then soft=soft+1 end
                cooldown=cooldown+(ai.mistake_cooldown-ai.mistake_until)
            end
        end
        return n,strength/n,lane/n,soft/n,cooldown/n
    end
    local calm_n,calm_strength,calm_lane,calm_soft,calm_cooldown=slip_stats(0)
    local hot_n,hot_strength,hot_lane,hot_soft,hot_cooldown=slip_stats(1)
    check(hot_n>calm_n*1.4,"a driver with a chaser on the tail slips clearly more often")
    check(hot_strength>calm_strength*1.3 and hot_lane>calm_lane*1.3,"and a slip under pressure is bigger and wider (a chaser can use it)")
    check(hot_soft>calm_soft,"and is mostly a hesitation or a missed apex, not a late brake")
    check(hot_cooldown<calm_cooldown,"and the next one may come sooner")
    check(math.abs(calm_cooldown-C.mistake_cooldown)<1e-9,"a driver without a chaser keeps the plain cooldown")
    -- Position battles (docs/ai-pressure.md, racecraft): a driver stuck behind a kart gets impatient, followers shade their line, a bold driver closes the door on a kart
    -- abreast on the outside of a bend, and hazard pressure needs no grudge. Each is a decision parameter, off with its neutral value, and none reads a kart's speed target.
    local function stuck_attacks(patch,since)
        local total=0
        for id=1,200 do
            local ai=driver.new(1);ai.random=random.seed(731,id)        -- id 1 is the driver's own kart in the list; the stream varies
            if since then ai.stuck_since,ai.stuck_id=since,2 end
            local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
            local front=controller.new{x=0,z=8,y=.28,yaw=0};front.speed=22;front.vz=22        -- exactly as fast: no closing speed, no boost, no corner
            local p=p_with(patch)
            for tick=1,40 do
                traffic.scan(ai,k,{k,front},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,0)
                if ai.state=="OVERTAKE" then total=total+1;break end
            end
        end
        return total
    end
    do
        local gain=C.impatience_gain
        check(gain>0,"drivers get impatient behind a kart")
        check(stuck_attacks({patience=.1},nil)==0,"with no closing speed, no boost and no corner a fresh follower does not attack")
        check(stuck_attacks({patience=.1},-30)>20,"but after a long wait behind the same kart it tries something")
        check(stuck_attacks({patience=.9},-9)<stuck_attacks({patience=.1},-9),"a patient driver waits longer than an impatient one")
        C.impatience_gain=0
        check(stuck_attacks({patience=.1},-30)==0,"with the neutral value the wait changes nothing")
        C.impatience_gain=gain
    end
    do
        local ai=driver.new(1);ai.random=random.seed(731,1)
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
        local front=controller.new{x=0,z=10,y=.28,yaw=0};front.speed=22;front.vz=22
        local p=p_with({overtaking=.1,aggression=.9})
        traffic.scan(ai,k,{k,front},track,1,0);traffic.think(ai,k,track,1,p,1,0,0)
        check(ai.state=="FOLLOW" and math.abs(ai.target_lane)>.4 and math.abs(ai.target_lane)<=C.weave,"a follower shades its line off the leader's")
        local weave=C.weave;C.weave=0
        local quiet=driver.new(1);quiet.random=random.seed(731,1)
        traffic.scan(quiet,k,{k,front},track,1,0);traffic.think(quiet,k,track,1,p,1,0,0)
        check(quiet.state=="FOLLOW" and quiet.target_lane==0,"and holds the line with the neutral value")
        C.weave=weave
    end
    do
        -- Closing the door: a kart abreast on the OUTSIDE of a right-hand bend (curve > 0: the inside is on the right).
        local function squeezes(other_x,curve,patch)
            local total,lane=0,nil
            for id=1,300 do
                local ai=driver.new(1);ai.random=random.seed(731,id)
                local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
                local other=controller.new{x=other_x,z=.5,y=.28,yaw=0};other.speed=22;other.vz=22
                local p=p_with(patch or {aggression=.9,stubborn=.9})
                for tick=1,30 do
                    traffic.scan(ai,k,{k,other},track,1,0);traffic.think(ai,k,track,1,p,tick*.1,0,curve)
                    if ai.reason=="close the door" then total=total+1;lane=ai.target_lane;break end
                end
            end
            return total,lane
        end
        local n,lane=squeezes(-2.6,.02)
        check(n>20,"a bold driver on the inside closes the door on a kart abreast on the outside")
        check(lane>-.9 and lane<0,"by edging toward it to a gap just outside contact")
        check(squeezes(2.6,.02)==0,"never on the other side of the bend: it does not squeeze a kart on its inside")
        check(squeezes(-2.6,0)==0,"never on a straight")
        check(squeezes(-2.6,.02,{aggression=.2,stubborn=.1})<n/3,"a gentle driver does it far less")
        check(squeezes(-6,.02)==0,"and never to a kart well away from it")
        local keep=C.squeeze;C.squeeze=0
        check(squeezes(-2.6,.02)==0,"the neutral value switches it off")
        C.squeeze=keep
    end
    do
        -- Hazard pressure without a grudge: the strength is the driver's temperament, and a difficulty can switch it off.
        local revenge=require "game.core.ai.revenge"
        local ai=driver.new(1)
        local k=controller.new{x=0,z=0,y=.28,yaw=0}
        ai.rivals={scale={contest=1}}
        local g=revenge.contest(ai,k,2,{aggression=.9})
        check(g and g.contest and g.id==2 and math.abs(g.s-.9*require("game.content.foundation.rivalry").contest_strength)<1e-9,"a bold driver qualifies for hazard pressure on temperament alone")
        check(revenge.contest(ai,k,2,{aggression=.9})==g,"and reuses its record")
        ai.rivals.scale.contest=0
        check(revenge.contest(ai,k,2,{aggression=.9})==nil,"a difficulty with a zero scale switches it off")
        ai.rivals.scale.contest=1;ai.jump_approach=true
        check(revenge.contest(ai,k,2,{aggression=.9})==nil,"and a jump approach comes first, as for a grudge")
    end
    -- a clean driver (composed and consistent) leaves more room than a rough one
    local function room(patch)
        local ai=driver.new(1);ai.random=random.seed(731,1)
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=22;k.vz=22
        traffic.scan(ai,k,{k},track,1,0);traffic.think(ai,k,track,1,p_with(patch),1,0,0)
        return ai.clearance
    end
    check(room{composure=1,consistency=1}>room{composure=.2,consistency=.4}+.3,"a clean driver leaves more room beside other karts than a rough one")
    check(room{composure=1,consistency=1}<=C.comfortable_clearance+C.clean_margin*.25+1e-9,"the extra room stays bounded")
    -- boost sense: the quality config adds the trait to the difficulty's boost timing and never leaves [0,1]
    for _,d in ipairs(difficulty.data) do
        local c=quality.config(world.ai,d,entries,731);local by={};for _,p in ipairs(c.personalities) do by[p.identity]=p end
        check(by.zoe_volt.boost_skill>=by.tex_rivers.boost_skill and by.zoe_volt.boost_skill<=1 and by.tex_rivers.boost_skill>=0,"boost sense orders boost skill inside [0,1]")
    end
end

-- A launch over a gap can be misjudged with the odds the driver's own jump skill implies; a clean one commits.
do
    local track=circuit
    query.prepare(track);routes.prepare(track);special.prepare(track)
    local cut;for _,r in ipairs(track.shortcuts) do if r.id=="backstage_cut" then cut=r end end
    local saved_speed,saved_risk=cut.ai_info.jump_speed,cut.ai_info.risk
    cut.ai_info.jump_speed=10;cut.ai_info.risk=.85
    local function committed(skill)
        local c=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track).personalities[1]
        c.jump_skill=skill;c.shortcut_skill=1
        local node=cut.node-4;local n=0
        for trial=0,299 do
            local ai=driver.new(1);ai.seed=731+trial*7919
            local k=controller.new{x=track.points[node].x,z=track.points[node].z,y=track.points[node].y+.28,yaw=track.points[node].yaw};k.speed=22
            ai.plan[cut.id..":0"]=true
            special.think(ai,k,track,node,c,0,{next_gate=cut.entry_gate,position=6},1)
            if ai.route then n=n+1 end
        end
        return n/300
    end
    local clean,shaky=committed(.98),committed(.3)
    cut.ai_info.jump_speed,cut.ai_info.risk=saved_speed,saved_risk
    check(clean>.9,"a driver that clears the gap almost always commits to it")
    check(shaky<clean-.2,"a driver that often misjudges the launch backs out far more often")
end

-- Pack pace (docs/ai-pressure.md section 7): the gaps in the running order move a driver's execution toward its kart's limit (behind) or lower its
-- throttle target (ahead). It never goes beyond a flawless driver of the same kart, never touches the brakes of a lifting driver, and 0 is the plain driver.
do
    local pace=require "game.core.ai.pace"
    local speed=require "game.core.ai.speed"
    local track=fixtures.loop();query.prepare(track)
    local gates=#track.checkpoints
    -- Score to metres: a lap of gates is a lap of road, and the distance only grows.
    check(math.abs(pace.metres(track,0))<1e-9,"the start line is metre 0")
    check(math.abs(pace.metres(track,gates)-track.length)<1e-6,"a lap of gates is a lap of road")
    check(math.abs(pace.metres(track,2*gates+1.5)-(2*track.length+pace.metres(track,1.5)))<1e-6,"laps add up")
    local last=-1;for s=0,3*gates,.25 do local m=pace.metres(track,s);check(m>last,"distance grows with the gate score");last=m end
    -- Sensing: the nearest unfinished kart ahead and behind, in seconds at the nominal pace; none is math.huge; a finished kart is no rival.
    local function kart_at(score,finished)
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.race_progress=score;k.race_finished=finished or false
        return k
    end
    local function seconds(a,b) return (pace.metres(track,b)-pace.metres(track,a))/C.pace_speed end
    do
        local ai=driver.new(1)
        local karts={kart_at(5.0),kart_at(5.4),kart_at(6.5),kart_at(4.7),kart_at(2.0),kart_at(9.0,true)}
        pace.sense(ai,karts[1],karts,track)
        check(math.abs(ai.pace_ahead-seconds(5.0,5.4))<1e-9,"the gap ahead is to the nearest kart in front, not to the leader")
        check(math.abs(ai.pace_behind-seconds(4.7,5.0))<1e-9,"and behind to the nearest kart behind")
        local leader=driver.new(1);pace.sense(leader,karts[3],{kart_at(6.5),kart_at(5.4),kart_at(9.0,true)},track)
        check(leader.pace_ahead==math.huge and leader.pace_behind>0 and leader.pace_behind<math.huge,"the leader has nobody ahead (a finished kart is no rival)")
        local tail=driver.new(1);pace.sense(tail,karts[5],{kart_at(2.0)},track)
        check(tail.pace_ahead==math.huge and tail.pace_behind==math.huge,"a lone kart has no neighbours")
        local none=driver.new(1);local bare=controller.new{x=0,z=0,y=.28,yaw=0}
        pace.sense(none,bare,{bare},track)
        check(none.pace_ahead==math.huge and none.pace_behind==math.huge,"a kart that publishes no standing senses nothing")
    end
    -- The gaps become a chase and a lift with a short lag; a zero strength does nothing at all.
    local function settle(p,ahead,behind)
        local ai=driver.new(1);ai.pace_ahead,ai.pace_behind=ahead,behind
        for _=1,200 do pace.update(ai,p,.1) end
        return ai
    end
    do
        local off=settle({pace=0},9,9)
        check((off.pace_chase or 0)==0 and (off.pace_lift or 0)==0,"a zero strength never chases or lifts")
        local far_ahead=settle({pace=1},C.pace_chase_free+C.pace_chase_range+5,math.huge)
        check(math.abs(far_ahead.pace_chase-1)<1e-3 and far_ahead.pace_lift==0,"a driver far behind the kart ahead chases fully, and does not lift")
        local far_behind=settle({pace=1},math.huge,C.pace_lift_free+C.pace_lift_range+5)
        check(math.abs(far_behind.pace_lift-1)<1e-3 and far_behind.pace_chase==0,"the head of the race far ahead of the kart behind lifts fully, and does not chase")
        local mid=settle({pace=1},C.pace_chase_free*.5,C.pace_lift_free+C.pace_lift_range+5)
        check(mid.pace_lift==0,"a kart with another in front never lifts for its followers")
        local close=settle({pace=1},C.pace_chase_free*.9,C.pace_lift_free*.9)
        check(close.pace_chase<1e-3 and close.pace_lift<1e-3,"inside the free gap neither applies: the fight is the driver's own")
        local half=settle({pace=1},C.pace_chase_free+C.pace_chase_range/2,math.huge)
        check(math.abs(half.pace_chase-.5)<1e-3,"and it grows in proportion between the free gap and the full range")
        local lag=driver.new(1);lag.pace_ahead,lag.pace_behind=99,math.huge;pace.update(lag,{pace=1},.1)
        check(lag.pace_chase>0 and lag.pace_chase<.2,"the pace follows the gap with a lag, never in one step")
    end
    -- A chase moves the execution traits toward a flawless driver and quiets the mistakes; it never exceeds 1 and never lowers a trait.
    do
        local traits={cornering=.7,braking=.75,raw_skill=.8,throttle=.9,boost_skill=.6,drift_exec=.5,precision=.6,shortcut_skill=.2,jump_skill=.4,routes={cut=.1,ramp=.15},mistake_rate=2,drift_delay=.4,reaction=.3,severe=.2,drift=true,pace=1}
        local ai=driver.new(1);ai.pace_chase=0
        local c={};for k,v in pairs(traits) do c[k]=v end
        pace.apply(ai,c)
        for k,v in pairs(traits) do if type(v)~="table" then check(c[k]==v,"without a chase "..k.." is untouched") end end
        ai.pace_chase=.5;pace.apply(ai,c)
        check(math.abs(c.shortcut_skill-.6)<1e-9 and math.abs(c.routes.cut/c.shortcut_skill-.1/.2)<1e-9 and math.abs(c.routes.ramp/c.shortcut_skill-.15/.2)<1e-9,"a route keeps its appetite (trait share) while the competence grows")
        check(math.abs(c.cornering-.85)<1e-9 and math.abs(c.drift_exec-.75)<1e-9,"half a chase goes half way to flawless")
        check(math.abs(c.mistake_rate-2*(1-C.pace_calm*.5))<1e-9 and math.abs(c.drift_delay-.2)<1e-9,"and quiets mistakes and shortens the drift delay")
        check(math.abs(c.severe-.1)<1e-9 and math.abs(c.reaction-.3*(1-C.pace_calm*.5))<1e-9,"and the rare overdrive and the reaction time")
        check(c.look_ahead>0 and math.abs(c.look_ahead-(C.look_ahead_base+C.look_ahead_skill*c.precision))<1e-9,"a sharper line is a longer look (the derived values follow the line accuracy)")
        ai.pace_chase=1;pace.apply(ai,c)
        for _,k in ipairs({"cornering","braking","raw_skill","throttle","boost_skill","drift_exec","precision","shortcut_skill","jump_skill"}) do check(c[k]<=1+1e-12 and c[k]>=traits[k] and math.abs(c[k]-1)<1e-9,k.." reaches the flawless value at most") end
        ai.pace_chase=0;pace.apply(ai,c)
        for k,v in pairs(traits) do if type(v)=="number" then check(math.abs(c[k]-v)<1e-9,"and the plain traits come back: "..k) end end
        local half=driver.new(1);half.pace_chase=1
        local d={cornering=.7,braking=.75,raw_skill=.8,throttle=.9,boost_skill=.6,drift_exec=.5,precision=.6,shortcut_skill=.2,jump_skill=.4,routes={cut=.1,ramp=.15},mistake_rate=2,drift_delay=.4,reaction=.3,severe=.2,drift=true,pace=.5}
        pace.apply(half,d)
        check(math.abs(d.cornering-.85)<1e-9,"the strength caps how far a chase goes")
        local zero={cornering=.7,pace=0};local z=driver.new(1);z.pace_chase=1;pace.apply(z,zero)
        check(zero.cornering==.7,"a zero strength leaves the traits alone")
    end
    -- The lift lowers the throttle target by at most pace_lift_max and only when asked; the brakes keep the plan.
    do
        local ai=driver.new(1);ai.pace_lift=1
        check(pace.hold(ai,{pace=0},30)==30,"a zero strength holds the plan")
        check(math.abs(pace.hold(ai,{pace=1},30)-30*(1-C.pace_lift_max))<1e-9,"a full lift lowers the throttle target by the maximum")
        ai.pace_lift=0
        check(pace.hold(ai,{pace=1},30)==30,"and no lift holds the plan")
        local k=controller.new{x=0,z=0,y=.28,yaw=0};k.speed=30;k.vz=30
        local plain,lifting=driver.new(1),driver.new(1)
        speed.controls(plain,k,31,{throttle=1},nil,0)
        speed.controls(lifting,k,31,{throttle=1},nil,0,28.5)
        check(plain.throttle>0 and lifting.throttle==0 and lifting.brake==0,"above its throttle target a lifting driver coasts: no throttle, no brake")
        k.speed=36;k.vz=36
        local braking=driver.new(1);speed.controls(braking,k,31,{throttle=1},nil,0,28.5)
        local same=driver.new(1);speed.controls(same,k,31,{throttle=1},nil,0)
        check(braking.brake==same.brake and braking.brake>0,"and still brakes for a corner exactly as the plain driver does")
    end
end

-- Drift and Remix decisions through the driver (docs/ai-pressure.md section 8): every driver takes some bends sideways, a follower may drift with room ahead, and a charged
-- Remix is spent with room ahead and a modest boost timing. Each key has a neutral value that gives back the old behaviour.
do
    local track=fixtures.loop();query.prepare(track);path.prepare(track);special.prepare(track)
    local bend;for i,d in ipairs(track.ai_path) do if d.run then bend=i+8;break end end         -- well inside the first semicircle
    check(bend~=nil and track.ai_path[bend].run~=nil,"the fixture has a bend")
    local function place(node,speed,x_shift)
        local p=track.points[node]
        local k=controller.new{x=p.x+(x_shift or 0),z=p.z,y=.28,yaw=p.yaw or 0}
        k.speed=speed;k.vx=speed*math.sin(k.yaw);k.vz=speed*math.cos(k.yaw)
        return k,p
    end
    local function set(patch,body)
        local saved={};for key,value in pairs(patch) do saved[key]=C[key];C[key]=value end
        local result={pcall(body)}
        for key,value in pairs(saved) do C[key]=value end
        assert(result[1],result[2]);return (unpack or table.unpack)(result,2)
    end
    -- The chance that a driver takes a bend sideways is floor + (1 - floor) * drift execution.
    local function take(floor)
        return set({drift_take_floor=floor},function()
            local n=0
            for seed=1,400 do
                local cfg=quality.config(world.ai,difficulty.get("warm_up"),entries,seed,track)
                local k=place(bend,22)
                local ai=driver.new(1);driver.step(ai,k,track,{k},cfg,0,1,nil,1/60)
                if ai.drift_take then n=n+1 end
            end
            return n/400
        end)
    end
    local exec=quality.config(world.ai,difficulty.get("warm_up"),entries,731,track).personalities[1].drift_exec
    check(math.abs(take(0)-exec)<.07,"with the neutral floor a driver takes a bend sideways with the chance of its drift execution")
    check(math.abs(take(.85)-(.85+.15*exec))<.07,"with the shipped floor almost every driver takes it")
    check(take(.85)>take(0)+.3,"a low drift execution no longer means hardly ever drifting")
    -- A follower may drift when the kart in front is far enough ahead, and not when it is close.
    local function following_drifts(gap_key,distance)
        return set({drift_follow_gap=gap_key,drift_take_floor=1},function()
            local cfg=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track)
            local me=cfg.personalities[1];me.mistake_rate=0;me.overtaking=0;me.aggression=0;me.patience=1      -- a follower that stays a follower
            local k,p=place(bend,20)
            local front=place(bend,20);front.x,front.z=k.x+math.sin(k.yaw)*distance,k.z+math.cos(k.yaw)*distance
            local ai=driver.new(1);local drifted=false
            for t=1,240 do
                driver.step(ai,k,track,{k,front},cfg,0,10+t/60,nil,1/60)
                if ai.drift then drifted=true end
            end
            return drifted,ai.state
        end)
    end
    local shipped,state=following_drifts(10,16)
    check(state=="FOLLOW","the staging is a follower ("..tostring(state)..")")
    check(shipped,"a follower 16 m behind another may drift when the follow gap is 10 m")
    check(not following_drifts(120,16),"and with the neutral gap it does not")
    check(not following_drifts(10,8),"and not when the kart in front is closer than the gap")
    -- A charged Remix on a straight: gated by the boost timing and by the kart in front.
    local function boosts(patch,front_distance,skill)
        return set(patch,function()
            local cfg=quality.config(world.ai,difficulty.get("legendary_set"),entries,731,track)
            local me=cfg.personalities[1];me.mistake_rate=0;me.severe=0;me.boost_skill=skill
            local node=3
            local k=place(node,20)
            local ks={k}
            if front_distance then
                local front=place(node,20);front.x,front.z=k.x+math.sin(k.yaw)*front_distance,k.z+math.cos(k.yaw)*front_distance;ks[2]=front
            end
            k.boost_ready=false          -- the wish for a Remix is the driver's; an attack with a ready Remix is another decision (section 3.4)
            local ai=driver.new(1)
            for t=1,400 do
                driver.step(ai,k,track,ks,cfg,0,10+t/60,nil,1/60)
                if ai.boost then return true,t end
            end
            return false
        end)
    end
    check(boosts({},nil,.9),"a sharp driver on an empty straight spends a charged Remix")
    check(not boosts({boost_follow_gap=120},25,.9),"with the neutral follow gap it holds the Remix behind a kart 25 m ahead")
    check(boosts({boost_follow_gap=12},25,.9),"with the shipped gap it spends it")
    check(not boosts({boost_follow_gap=12},8,.9),"but not with a kart 8 m ahead")
    check(not boosts({boost_gate=.4},nil,.3),"a driver below the neutral boost timing never fires")
    check(boosts({boost_gate=.1,boost_latency=2},nil,.3),"with the shipped gate it fires, after a wait")
    local _,quick=boosts({boost_gate=.1,boost_latency=2},nil,.3);local _,slow=boosts({boost_gate=.1,boost_latency=5},nil,.3)
    check(quick and slow and quick<slow,"and sooner with the shorter latency")
end

-- Nothing in the AI knows who is human: the only inputs are positions, speeds, the standings every kart publishes, the road and the driver's traits.
for _,name in ipairs({"driver","quality","speed","special","traffic","mistakes","navigation","path","recovery","random","route_cost","pace"}) do
    local file=assert(io.open("game/core/ai/"..name..".lua","r"));local text=file:read("a");file:close()
    check(not text:find("participants",1,true) and not text:find("%.type%s*==%s*[\"']human") and not text:find("player_slot",1,true),"AI module "..name.." does not special-case the human player")
end
print('AI CALIBRATION PASS: '..checks..' drift opportunity, execution, temperament, launch-fault and no-special-casing assertions')
