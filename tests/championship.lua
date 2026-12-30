local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local rules=require "game.core.championship.rules"
local career=require "game.core.progression.career"
local difficulty=require "game.core.race.difficulty"
local worlds=require "game.core.championship.worlds"
local count=0
local function check(v,label) count=count+1;assert(v,label) end
local function clone(v) if type(v)~="table" then return v end;local r={};for k,x in pairs(v) do r[k]=clone(x) end;return r end
local function result(run,place,status)
    local ids={run.driver_id};for _,id in ipairs(run.driver_ids) do if id~=run.driver_id then ids[#ids+1]=id end end
    local rows={};local next_ai=2
    for i=1,12 do
        local id=i==place and run.driver_id or ids[next_ai];if i~=place then next_ai=next_ai+1 end
        rows[i]={driver_id=id,position=i,status=i==place and (status or "finished") or "finished",championship_points=999}
    end
    return {race_id=manager.race_id(run),world_id=run.world_id,track_id=manager.next(run),driver_id=run.driver_id,
        difficulty=run.difficulty,mode="solo",lap_count=difficulty.get(run.difficulty).lap_count,finalized=true,
        championship={instance_id=run.instance_id,race_index=#run.results+1},standings=rows}
end
local p=profile.sanitize({})
check(#rules.grid()==12 and rules.grid()[1]=="mika_blaze" and rules.grid()[2]=="daniel_stormforge","confirmed twelve-driver registry")
local expected={25,20,16,13,11,9,7,5,4,3,2,1}
for i=1,12 do check(rules.score(i,"finished")==expected[i],"position points "..i);check(rules.score(i,"dnf")==0 and rules.score(i,"dsq")==0,"DNF/DSQ "..i) end
check(worlds.get("metal")~=nil and worlds.get("__uninstalled_fixture__")==nil,"uninstalled worlds are not playable")
local run=assert(manager.start(p,"metal","daniel_stormforge","headliner"))
check(not career.complete(p,run) and career.overview(p).completed==0,"unfinished series cannot enter career")
for _,s in ipairs(rules.table(run)) do check(s.points==0,"new series starts at zero") end
check(not manager.start(p,"metal","daniel_stormforge","warm_up"),"restart requires confirmation")
local bad=result(run,2);bad.finalized=false;check(not manager.accept(p,bad),"unfinished result refused")
bad=result(run,2);bad.difficulty="warm_up";check(not manager.accept(p,bad),"difficulty locked")
bad=result(run,2);bad.lap_count=3;check(not manager.accept(p,bad),"length locked")
bad=result(run,2);bad.standings[12].driver_id=bad.standings[1].driver_id;check(not manager.accept(p,bad),"duplicate drivers rejected")
bad=result(run,2);bad.standings[12].position=1;check(not manager.accept(p,bad),"duplicate positions rejected")
bad=result(run,2);bad.standings[12].status="racing";check(not manager.accept(p,bad),"live field rejected")
local tracks={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local dq=result(run,2);dq.standings[1].status="dsq";dq.standings[2].status="disqualified"
local classified=assert(rules.classify(dq.standings,run.driver_ids))
check(#classified==12 and classified[1].points==0 and classified[2].points==0,"DSQ classification retains both drivers at zero points")
local original_instance=run.instance_id
for i,id in ipairs(tracks) do
    check(manager.next(run)==id,"ordered track "..i)
    local r=result(run,2);check(manager.accept(p,r),"real classification "..i)
    check(not manager.accept(p,r),"duplicate classification "..i)
    check(#rules.table(run)==12,"all drivers kept "..i)
    if i<5 then check(career.overview(p).points==0,"in-progress points separate") end
    p=profile.sanitize(clone(p));run=manager.active(p,"metal")
    check(run.instance_id==original_instance and #run.results==i,"restart restores consistent state "..i)
    check(not manager.accept(p,r),"duplicate after reload "..i)
end
check(run.completed and run.champion_id~=run.driver_id and manager.next(run)==nil,"AI is the real champion")
check(career.overview(p).points==100 and career.overview(p).completed==1,"first completed best")
check(not career.complete(p,run) and career.overview(p).completed==1,"completion idempotency")
for _,place in ipairs({1,12,2}) do
    run=assert(manager.start(p,"metal","mika_blaze","headliner",true))
    for i=1,5 do check(manager.accept(p,result(run,place)),"repeat classification") end
    check(career.overview(p).points==125,"repeats improve once, never farm or lower")
end
local b=p.career.worlds.metal.headliner
check(b.best_points.points==125 and b.best_points.driver_id=="mika_blaze" and b.best_finish.position==1,"records retain actual attempt and driver")
check(b.trophy and b.trophy.instance_id==b.best_points.instance_id and b.completed==4 and b.attempts==4,"permanent trophy and genuine attempts")
check(career.overview(p).race_wins==5 and career.overview(p).podiums==15 and career.overview(p).races==20,"defined completed championship statistics")
for _,d in ipairs(difficulty.data) do
    local q=profile.sanitize({});local r=assert(manager.start(q,"metal","imani_reed",d.id))
    check(d.racer_count==12 and d.lap_count==({3,5,7,9,11})[difficulty.index(d.id)],"five race formats")
    for i=1,5 do check(manager.accept(q,result(r,1)),"difficulty progression") end
    check(career.overview(q,d.id).points==125 and q.career.worlds.metal[d.id].trophy~=nil,"difficulty trophy")
end
run=assert(manager.start(p,"metal","jax_monroe","warm_up",true))
for i=1,5 do check(manager.accept(p,result(run,12,"dnf")),"DNF field") end
check(career.overview(p).points==125 and career.overview(p,"warm_up").points==0,"tiers independent including zero result")
-- Same points/countback: only the final race, then stable identity, can break the tie.
local tie={driver_ids={"a","b"},results={
    {rows={{driver_id="a",position=1,status="finished",points=25},{driver_id="b",position=2,status="finished",points=20}}},
    {rows={{driver_id="b",position=1,status="finished",points=25},{driver_id="a",position=2,status="finished",points=20}}}}}
check(rules.table(tie)[1].driver_id=="b","last-race countback")
tie.results={};check(rules.table(tie)[1].driver_id=="a","stable id final tie break")
tie.results={{rows={{driver_id="a",position=1,status="finished",points=20},{driver_id="b",position=2,status="finished",points=20}}}}
check(rules.table(tie)[1].driver_id=="a","wins countback")
-- Saved totals and derived progress are never trusted.
local raw=clone(p);raw.championships.active.metal.current_race_index=99;raw.championships.active.metal.results[1].rows[1].points=999
local clean=profile.sanitize(raw);check(clean.championships.active.metal.current_race_index==6,"rebuild progress from journal")
raw.championships.active.metal.results[2].rows[2].driver_id="bad"
clean=profile.sanitize(raw);check(not clean.championships.active.metal and clean.championships.recovery.metal,"retain uncertain damaged run for explicit restart")
local migration=require("game.core.progression.migrations").run({version=4,fans=888,campaign={unlocked={razorline_riot=true}}},5)
clean=profile.sanitize(migration);check(clean.fans==888 and clean.campaign.unlocked.razorline_riot and next(clean.career.worlds)==nil,"v4 migration preserves progression")
-- Another installed world uses the same adapter; no central Metal branch or stale global totals.
local catalog=require "game.content.catalog";local cups=require "game.content.foundation.championships"
catalog.worlds[#catalog.worlds+1]={id="test_world",config={name="Test World"}}
cups.test_cup={world_id="test_world",name="Test Championship",enabled=true,races={}}
for i=1,5 do local id="test_track_"..i;catalog.tracks[#catalog.tracks+1]={id=id,world_id="test_world",proxy="#test"};cups.test_cup.races[i]=id end
run=assert(manager.start(p,"test_world","daniel_stormforge","headliner"))
for i=1,5 do check(manager.accept(p,result(run,1)),"second-world progression") end
check(career.overview(p).points==250 and p.career.worlds.metal.headliner.best_points.points==125,"worlds independent")
cups.test_cup=nil;catalog.worlds[#catalog.worlds]=nil;for i=1,5 do catalog.tracks[#catalog.tracks]=nil end
check(career.overview(p).points==125 and profile.sanitize(p).career.worlds.test_world.headliner.best_points.points==125,"absent content retains records")
print("CHAMPIONSHIP PASS: "..count.." scoring, classifications, progression, career, migration and content assertions")
