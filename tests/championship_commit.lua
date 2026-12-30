-- The production finish transaction pays legacy rewards and series progress in one save, exactly once.
local runtime=require "game.main.runtime"
local catalog=require "game.content.catalog"
local profile=require "game.core.progression.profile"
local manager=require "game.core.championship.manager"
local complete=require "game.core.results.complete"
local p=profile.sanitize({})
local run=assert(manager.start(p,"metal","daniel_stormforge","headliner"))
local track=catalog.track(manager.next(run));local world=catalog.world("metal")
local s=runtime.new(world.config,track.runtime,require("tests.lap_harness").environment(track.runtime),
    {difficulty=run.difficulty,humans={{driver_id=run.driver_id,player_slot=1}},seed=731})
-- Unit fixture only. Native championship_probe drives complete real races separately.
for i,d in ipairs(s.race.drivers) do d.finished=true;d.position=i;d.finish_time=300+i;d.best_lap=40+i end
local launch={race_id=manager.race_id(run),world_id="metal",track_id=track.id,
    championship={instance_id=run.instance_id,race_index=1}}
local r=complete.result(s,launch,p)
assert(not complete.commit(r,p) and p.fans==0 and #run.results==0,"unfinalized event cannot award either system")
r.finalized=true
local calls=0
assert(complete.commit(r,p,function(saved)
    calls=calls+1;assert(saved.fans>0 and #saved.championships.active.metal.results==1)
    return false -- Full disk: one coherent in-memory result remains pending for retry.
end))
assert(calls==1 and r.save_pending and #run.results==1 and r.championship_error==nil)
local fans=p.fans
assert(not complete.commit(r,p) and p.fans==fans and #run.results==1)
local reloaded=profile.sanitize(p)
assert(not complete.commit(r,reloaded) and reloaded.fans==fans and #reloaded.championships.active.metal.results==1)
-- Retried aborted race uses the same series race identity; no progress until a finalized finish.
assert(manager.race_id(run)==run.instance_id.."/race/2")
local replacement=assert(manager.start(p,"metal","tex_rivers","warm_up",true))
assert(not manager.accept(p,r) and #replacement.results==0 and p.fans==fans,"stale previous-instance event refused")
local quick=complete.result(s,{race_id="quick-independent",world_id="metal",track_id=track.id},p)
assert(complete.commit(quick,p) and #replacement.results==0 and require("game.core.progression.career").overview(p).points==0)
-- Every place in the countback, not only podiums, decides tied points.
local rules=require "game.core.championship.rules"
for place=1,12 do
    local positions={};for i=1,12 do positions[i]=i end
    local a,b="driver_a","driver_b"
    local tie={driver_ids={b,a},results={{rows={{driver_id=a,position=place,status="finished",points=0},{driver_id=b,position=13,status="dnf",points=0}}}}}
    assert(rules.table(tie)[1].driver_id==a,"countback at place "..place)
end
print("CHAMPIONSHIP COMMIT PASS: finalized transaction, save failure, reload, stale instance, Quick Race and all countback places")
