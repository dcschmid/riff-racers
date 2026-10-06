-- Timed-lap budget: skill bots must land in the design bands on the actual circuit data.
-- Bots are calibrated proxies (see docs/worlds/iron-chorus.md), not human playtests.
local harness=require 'tests.lap_harness'
local world=require 'game.worlds.metal.world'
local track=require 'game.worlds.metal.track'
local checks=0
local function check(v,m) assert(v,m); checks=checks+1 end
local function config(over,p)
    local c={}; for k,v in pairs(world.ai) do c[k]=v end
    for k,v in pairs(over or {}) do c[k]=v end
    c.personalities={p,p,p,p,p}; return c
end
local function lap(over,p)
    local r=harness.run{world=world,track=track,ai=config(over,p),laps=2,max_time=200}
    assert(r.finished,'bot did not finish')
    return harness.flying(r),r
end
local both={solo_bridge=1,maintenance_corridor=1}
local novice=lap(nil,{speed=1.0})
local normal,normal_run=lap(nil,{speed=1.2})
local expert=lap(nil,{speed=1.7,drift=true,routes=both})
check(novice>=53 and novice<=66,string.format('new-player pace %.1fs must be 53-66s',novice))
check(normal>=46 and normal<=55,string.format('normal pace %.1fs must be 46-55s',normal))
check(expert>=38 and expert<=47,string.format('expert pace %.1fs must be 38-47s',expert))
check(novice>normal and normal>expert,'skill tiers are ordered')
check(normal_run.events.recovery==0 and normal_run.events.hazard_hit<=2,'a clean lap needs no recovery and few ram hits')
local safe=lap(nil,world.ai.personalities[2])
local aggressive=lap(nil,world.ai.personalities[4])
check(safe>=50 and safe<=66,string.format('safe AI %.1fs',safe))
check(aggressive<safe and aggressive>=44 and aggressive<=58,string.format('aggressive AI %.1fs',aggressive))
local solo=lap(nil,{speed=1.2,routes={solo_bridge=1}})
local maintenance=lap(nil,{speed=1.2,routes={maintenance_corridor=1}})
local solo_saving,maintenance_saving=normal-solo,normal-maintenance
check(solo_saving>=1.3 and solo_saving<=3.2,string.format('clean Solo saves %.2fs (1.5-3s target)',solo_saving))
check(maintenance_saving>=.5 and maintenance_saving<=1.9,string.format('Maintenance saves %.2fs (0.5-1.5s target)',maintenance_saving))
local fast=lap(nil,{speed=1.7})
local sloppy,sloppy_run=lap({steering=.9,look_ahead=3},{speed=1.7,routes={solo_bridge=1}})
check(sloppy>=fast+1,string.format('a sloppy Solo attempt (%.1fs) must cost time vs the main route (%.1fs)',sloppy,fast))
local failed=(sloppy_run.route_events.solo_bridge or {}).special_route_failed or 0
check(failed>=1,'a sloppy attempt actually fails the route (no free shortcut)')
print(string.format('LAP BUDGET PASS: %d checks; novice %.1f normal %.1f expert %.1f; safe AI %.1f aggressive AI %.1f; Solo -%.2f Maintenance -%.2f',
    checks,novice,normal,expert,safe,aggressive,solo_saving,maintenance_saving))
return checks
