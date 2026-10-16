local runtime=require 'game.main.runtime'
local harness=require 'tests.lap_harness'
local catalog=require 'game.content.catalog'
local difficulty=require 'game.core.race.difficulty'
local profile=require 'game.core.progression.profile'
local complete=require 'game.core.results.complete'
local bonuses=require 'game.core.coop.results'
local tour=require 'game.core.coop.tour'
local participants=require 'game.core.race.participants'
local layout=require 'game.render.layout'
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end
local function session(track,tier)
    return runtime.new(require("game.core.overlay").apply(catalog.world(track.world_id).config,track.overlay),track.runtime,harness.environment(track.runtime),{mode='coop',difficulty=tier,seed=17})
end
local function finish(s,id,place)
    local d=s.race.drivers[id];d.finished=true;d.position=place;d.finish_time=150+place;d.best_lap=50
    d.laps=s.track.laps;s.scoring[id].total=1000*id
    -- Synthetic finishes must give the rest of the field unique places too.
    -- Seeded starting slots can otherwise duplicate the fixture's P1/P2 finish.
    local occupied={};for _,other in ipairs(s.race.drivers) do if other.finished then occupied[other.position]=true end end
    local next_place=1
    for _,other in ipairs(s.race.drivers) do
        if not other.finished then
            while occupied[next_place] do next_place=next_place+1 end
            other.position=next_place;occupied[next_place]=true
        end
    end
end
local expected={12,12,12,12,12}
for _,track in ipairs(catalog.tracks) do
    for i,tier in ipairs(difficulty.data) do
        local s=session(track,tier.id);s.race.phase='racing'
        check(#s.karts==expected[i] and #s.humans==2,'shared configured grid '..track.id..' '..tier.id)
        local controls={{throttle=1,brake=0,steer=0,drift=false},{throttle=0,brake=0,steer=0,drift=false}}
        for tick=1,45 do runtime.step(s,nil,1/60,false,controls) end
        check(s.karts[1].speed>s.karts[2].speed+2 and s.race.elapsed<.76,'one simulation / independent human driving')
        check(s.participants[3].type=='ai' and s.participants[2].player_slot==2,'generic participant identity')
    end
end
local commands=session(catalog.tracks[1],'headliner');commands.race.phase='racing'
commands.karts[2].groove=commands.world.groove.maximum
local before=commands.karts[2].groove
runtime.step(commands,nil,1/60,false,{{throttle=0,brake=0,steer=0},{throttle=0,brake=0,steer=0,boost=true}})
check(commands.karts[2].remix_time>0 and commands.karts[2].groove==before-commands.world.remix.cost and commands.karts[1].remix_time==0,'P2 boost consumes existing Groove only')
local score=require 'game.core.scoring.score'
commands.race.drivers[2].valid_progress=true;commands.race.drivers[2].progress=2
check(score.award(commands,2,'drift')==0,'P2 stationary farming prevented')
local point=commands.track.points[20];local k=commands.karts[2]
k.x,k.z,k.yaw,k.speed=point.x,point.z,point.yaw,18;k.vx,k.vz=math.sin(point.yaw)*18,math.cos(point.yaw)*18
commands.race.elapsed=5
check(score.award(commands,2,'jump','coop_ramp')==80 and score.award(commands,2,'jump','coop_ramp')==0,'P2 existing once-per-lap scoring')
check(commands.scoring[1].total==0,'P2 score belongs to P2')
local gate=commands.race.drivers[2].next_gate
runtime.step(commands,nil,1/60,false,{{throttle=0,brake=0,steer=0},{throttle=0,brake=0,steer=0,recover=true}})
check(commands.race.drivers[2].next_gate==gate and commands.scoring[2].respawns==1,'P2 recovery keeps checkpoint and telemetry')
local s=session(catalog.tracks[1],'headliner');s.race.phase='racing';finish(s,1,1)
check(not participants.finished(s) and not complete.result(s,{race_id='incomplete'},profile.sanitize{}),'wait for both human finishes')
s.race.elapsed=400;check(not participants.finished(s),'no forced human DNF after twenty seconds')
finish(s,2,2);check(participants.finished(s) and participants.last_finish(s)==152,'last human finish anchors classification')
local p=profile.sanitize{version=2,fans=25,records={iron_chorus={overall={best_total=140}}}}
local launch={race_id='coop_1',track_id='iron_chorus',world_id='metal'}
local r=complete.result(s,launch,p)
check(r.team_riff_score==4750 and #r.team_bonuses==4 and r.team_result=='PERFECT DUO','stacking team bonuses use existing scores')
check(#r.standings==difficulty.get('headliner').racer_count and r.standings[1].player_slot==1 and r.standings[2].player_slot==2,'all humans and AI in one order')
local seen={};local challenge_fans=0
for _,c in ipairs(r.challenges_completed) do check(not seen[c.id],'shared challenge paid once');seen[c.id]=true;challenge_fans=challenge_fans+(c.reward.fans or 0) end
local config=require 'game.content.foundation.progression'
local base=config.completion+r.position_reward*config.placement_weight+3000*config.riff_weight+r.bonus_score*config.bonus_weight
check(r.progression_earned==math.floor(base*difficulty.get('headliner').reward_multiplier)+challenge_fans,'one completion, one multiplier')
local writes=0;check(complete.commit(r,p,function() writes=writes+1;return true end),'shared progression commit')
local fans=p.fans;check(not complete.commit(r,p) and p.fans==fans and writes==1,'idempotent rewards')
check(p.records.iron_chorus.overall.best_total==140 and p.coop_records.players[2].iron_chorus.overall.best_riff==2000,'Solo record preserved, separate co-op records')
local reloaded=profile.sanitize(p);check(reloaded.fans==fans and reloaded.version==profile.VERSION,'v2 migration and restart')
for _,positions in ipairs({{1,12,200},{4,5,500},{2,3,1000},{2,1,1750}}) do
    local _,total=bonuses.bonuses{{player_position=positions[1],total_time=1},{player_position=positions[2],total_time=2}}
    check(total==positions[3],'team result permits a weak finish')
end
local locked={auto_recovery=false,track_guidance=true}
local run=tour.start(p,'metal_world_1','headliner',locked,{{player_slot=1},{player_slot=2}});locked.auto_recovery=true
check(not run.assists.auto_recovery,'tour locks assists')
for leg,track_id in ipairs(tour.tracks('metal_world_1')) do
    local race=session(catalog.track(track_id),'headliner');finish(race,1,1);finish(race,2,#race.karts)
    local result=complete.result(race,{race_id='tour_'..leg,track_id=track_id,world_id='metal',tour={run_id=run.run_id,leg=leg}},p)
    check(complete.commit(result,p) and not complete.commit(result,p),'tour leg rewards once')
    p=profile.sanitize(p);run=p.coop_tours.active or p.coop_tours.completed.metal_world_1.headliner
    check(#run.legs==leg and run.p1_points==15*leg,'tour resumes next shared track after restart')
    check(run.championship.standings.PLAYER_1.points==15*leg,'championship standings persist between tour legs')
end
check(run.completed and run.team_points>=60 and not p.coop_tours.active,'weaker second finishes still complete tour')
local views={{},{}};layout.update(views,1280,721,true)
check(views[1].y==360 and views[1].height==361 and views[2].height==360,'odd-height viewports cover window')
layout.update(views,1920,1080,true);check(views[1].width/views[1].height==1920/540,'split aspect on resize')
layout.update(views,800,600,false);check(views[1].height==600 and views[1].y==0,'Solo full viewport')
print('CO-OP PASS: '..count..' five-track/five-tier, results, persistence, tour and viewport assertions')
