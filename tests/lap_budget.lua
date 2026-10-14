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
    local r=harness.run{world=world,track=track,ai=config(over,p),laps=2,max_time=260}
    assert(r.finished,'bot did not finish')
    return harness.flying(r),r
end
local both={amp_cut=1,backstage_cut=1}
local novice=lap(nil,{speed=1.0})
local normal,normal_run=lap(nil,{speed=1.2})
local expert=lap(nil,{speed=1.7,drift=true,routes=both})
check(novice>=78 and novice<=92,string.format('new-player pace %.1fs must be 78-92s',novice))
check(normal>=70 and normal<=80,string.format('normal pace %.1fs must be 70-80s',normal))
-- The shared boost ceiling is now enforced; the old band depended on overspeed acceleration.
check(expert>=65 and expert<=72,string.format('expert pace %.1fs must be 65-72s with capped boosts',expert))
check(novice>normal and normal>expert,'skill tiers are ordered')
check(normal_run.events.recovery==0 and normal_run.events.hazard_hit<=2,'a clean lap needs no recovery and few ram hits')
local safe=lap(nil,world.ai.personalities[2])
local aggressive=lap(nil,world.ai.personalities[4])
check(safe>=74 and safe<=88,string.format('safe AI %.1fs',safe))
check(aggressive<safe and aggressive>=66 and aggressive<=77,string.format('aggressive AI %.1fs',aggressive))
local amp=lap(nil,{speed=1.2,routes={amp_cut=1}})
local backstage=lap(nil,{speed=1.2,routes={backstage_cut=1}})
local amp_saving,backstage_saving=normal-amp,normal-backstage
-- The canyon lifts (2026-10-13 gameplay pass) cost the normal line a dodge of about half a second per lap that a bot on the Amp Cut route does not take (it follows its route from seven nodes before the fork), so the
-- cut saves 2.2 s in the model (1.8 s before) and 2.0 s in the real-engine lap probe; the Backstage Cut stays the bigger shortcut.
check(amp_saving>=.7 and amp_saving<=2.4,string.format('clean Amp Cut saves %.2fs (about 1-2.3s target)',amp_saving))
check(backstage_saving>=1.8 and backstage_saving<=3.8,string.format('clean Backstage Cut saves %.2fs (about 2-3.5s target)',backstage_saving))
check(backstage_saving>amp_saving,'the Backstage Cut is the bigger shortcut')
local fast=lap(nil,{speed=1.7})
local sloppy,sloppy_run=lap({steering=.9,look_ahead=3},{speed=1.7,routes={backstage_cut=1}})
check(sloppy>=fast+.5,string.format('a sloppy Backstage attempt (%.1fs) must cost time vs the main route (%.1fs)',sloppy,fast))
local amp_sloppy=lap({steering=.9,look_ahead=3},{speed=1.7,routes={amp_cut=1}})
check(amp_sloppy>=fast+1,string.format('a sloppy Amp Cut attempt (%.1fs) must cost time vs the main route (%.1fs)',amp_sloppy,fast))
print(string.format('LAP BUDGET PASS: %d checks; novice %.1f normal %.1f expert %.1f; safe AI %.1f aggressive AI %.1f; Amp Cut -%.2f Backstage Cut -%.2f',
    checks,novice,normal,expert,safe,aggressive,amp_saving,backstage_saving))
return checks
