-- The strategy model (game/core/pit/strategy.lua + rejoin.lua): the AI decides from wear, damage, believed weather, gaps,
-- the real lane loss and its temperament; it spreads over the race, stays out when track position matters, covers and
-- undercuts, gambles on the weather, never runs per frame and never writes to a kart.
local weather=require "game.core.weather.manager"
local tyres=require "game.core.pit.tyres"
local strategy=require "game.core.pit.strategy"
local rejoin=require "game.core.pit.rejoin"
local ai_pit=require "game.core.ai.pit"
local data=require "game.content.foundation.pitstop"
local T=data.tactics
local count=0
local function check(ok,message) count=count+1;assert(ok,message) end

local GATES=8
local function field(over)
    over=over or {}
    local laps=over.laps or 9
    local w=over.weather or weather.disabled()
    local s={track={id="iron_chorus",laps=laps,length=3600,checkpoints={}},seed=over.seed or 5,clock={time=100},weather=w,
        pit={busy={},anchors={bays={{},{},{},{},{},{}}}},pit_log={},race={drivers={},track=nil},karts={},ai={},entries={},participants={}}
    for g=1,GATES do s.track.checkpoints[g]={} end
    s.race.track=s.track
    local lap=over.lap or 3
    for i=1,12 do
        local progress=(lap*GATES+(over.fraction or .3))-(i-1)*(over.spacing or .08)*GATES/ (over.lapfrac or 1)
        s.race.drivers[i]={laps=lap,progress=progress,position=i,finished=false,lap_times={88}}
        s.karts[i]={tyres=tyres.new("dry"),pit={state="RACING"}}
        s.karts[i].tyres.condition=over.condition or .8
        s.ai[i]={resolved={weather={rain_skill=.5,snow_skill=.5}},key=i}
        s.entries[i]={driver="driver"..i}
        s.participants[i]={type="ai"}
    end
    return s
end
local pers={risk=.5,patience=.3,stubborn=.3,composure=.5}

-- 1. worn rubber late in a long race stops; fresh rubber stays out
local s=field({condition=.15,lap=4})
local d=strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)
check(d and d.advantage>0 and d.pit,"a worn set with five laps to go stops: "..tostring(d and d.advantage))
s=field({condition=.95,lap=4})
d=strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)
check(d and not d.pit,"a fresh set stays out: "..tostring(d and d.advantage))
-- 2. the closing laps and Warm-Up belong to the track; damage is the exception
s=field({condition=.1,lap=8,fraction=.9,spacing=.01})
check(strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)==nil,"one lap from the flag nothing can pay")
s=field({condition=.1,lap=1,laps=3})
check(strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)==nil,"Warm-Up runs on one set")
s.karts[6].tyres.damage=.9
d=strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)
check(d and d.pit and d.reason=="DAMAGE","a damaged set stops even in Warm-Up: "..tostring(d and d.reason))
-- 3. the loss is measured: after real stops the estimate follows the lane
s=field()
local prior=rejoin.loss(s)
check(prior==T.pit_loss.iron_chorus,"before any stop the authored estimate")
for _=1,4 do rejoin.learn(s,60,260) end
check(rejoin.loss(s)>prior or rejoin.loss(s)<prior,"a measured stop moves the estimate")
check(rejoin.loss(s)>3 and rejoin.loss(s)<90,"and keeps it sane")
rejoin.learn(s,2,260)
local before=rejoin.loss(s);rejoin.learn(s,0.5,260)
check(rejoin.loss(s)==before,"a stop that says nothing is ignored")
-- 4. the rejoin place is arithmetic on real gaps
s=field({spacing=.25})
local est=rejoin.estimate(s,1)
check(est.place>=1 and est.lo<=est.place and est.place<=est.hi,"the estimate brackets itself")
local front=rejoin.estimate(s,1).place
s.race.drivers[1].progress=s.race.drivers[1].progress-3*GATES      -- the leader three laps back of the pack
check(rejoin.estimate(s,1).place>front or front==12,"a longer gap to the pack rejoins further back or equal")
s=field({spacing=.002})
check(rejoin.estimate(s,6).place<=12,"never beyond the field")
s=field({spacing=.2})
local gaps=rejoin.gaps(s,6)
check(gaps[5]>0 and gaps[7]<0 and gaps[6]==nil,"ahead is positive, behind negative")
-- a racer already in the lane has paid part of the stop and counts for it
s.karts[5].pit={state="PIT_SERVICING",service=.5}
check(rejoin.gaps(s,6)[5]<gaps[5],"a racer in the bay is already losing time")
-- 5. track position: a stop that would cost many places is held back while the rubber still carries
s=field({condition=.52,lap=4,spacing=.01})
d=strategy.evaluate(s,2,s.karts[2],s.ai[2],{risk=.5,patience=.3,stubborn=.9})
local free=field({condition=.52,lap=4,spacing=.9})
local d2=strategy.evaluate(free,2,free.karts[2],free.ai[2],{risk=.5,patience=.3,stubborn=.9})
check(d and d2 and d.advantage<d2.advantage,"a crowded pack makes a stop cost more than an empty road: "..d.advantage.." vs "..d2.advantage)
-- 6. undercut: a close rival ahead on a more worn set
s=field({condition=.6,lap=4,spacing=.01})
s.karts[5].tyres.condition=.2
local base=field({condition=.6,lap=4,spacing=.01})
base.karts[5].tyres.condition=.6
local with=strategy.evaluate(s,6,s.karts[6],s.ai[6],pers)
local without=strategy.evaluate(base,6,base.karts[6],base.ai[6],pers)
check(with.advantage>without.advantage,"a worn rival ahead makes the undercut attractive: "..with.advantage.." vs "..without.advantage)
-- 7. weather: a believed rain pays for a stop, a dry sky does not; a bold driver trusts the forecast more
local rain
for seed=1,400 do
    local w=weather.new("iron_chorus",{seed=seed,laps=9})
    local truth=0
    for _,key in ipairs(w.timeline.keyframes) do if key.progress>.1 and key.progress<.3 and w.rungs[key.rung].state.wet_cap>=.85 then truth=1 end end
    if truth==1 and w.rungs[w.timeline.keyframes[1].rung].state.wet_cap<.2 then rain=w;break end
end
check(rain,"found a seed that dries first and rains later")
local wet=field({weather=rain,seed=1,lap=1,condition=.9})
rain.race_progress=.1
local plan=strategy.evaluate(wet,4,wet.karts[4],wet.ai[4],{risk=1,patience=.1,stubborn=.3})
check(plan and plan.choices.wet<plan.choices.dry,"the believed rain makes RAIN cheaper than SPEED for the rest of the race")
local dry=field({lap=1,condition=.9})
local dplan=strategy.evaluate(dry,4,dry.karts[4],dry.ai[4],pers)
check(dplan.choices.dry<dplan.choices.wet and dplan.compound=="dry","a dry sky keeps SPEED")
-- 8. the field spreads: twelve temperaments on one situation do not all stop on the same lap
local laps_stopped={}
for i=1,12 do
    local p={risk=.2+.06*i,patience=.9-.06*i,stubborn=.1+.07*i,composure=.5}
    for lap=1,9 do
        -- wear of 0.08 a lap: the sweep was 0.10 while the authored lane loss was 24-30 s; the measured lane (S5-18, 13-16 s) makes a stop pay earlier, so the same
        -- temperaments need a gentler wear to show the same spread (whole races: the spread of the stop laps is unchanged, 03 section 14)
        local f=field({laps=11,condition=math.max(.05,1-.08*lap),lap=lap,seed=i*17})
        local r=strategy.evaluate(f,6,f.karts[6],f.ai[6],p)
        if r and r.pit then laps_stopped[i]=lap;break end
    end
end
local distinct,seen,stopped={},0,0
for _,lap in pairs(laps_stopped) do stopped=stopped+1;if not distinct[lap] then distinct[lap]=true;seen=seen+1 end end
check(stopped>=8 and seen>=3,"a twelve-temperament field spreads over several laps: "..stopped.." stopped on "..seen.." distinct laps")
-- 9. never every frame: one evaluation per stamp, re-evaluated when something happens
local calls=0
local original=strategy.evaluate
strategy.evaluate=function(...) calls=calls+1;return original(...) end
s=field({condition=.15,lap=4});local ai=s.ai[6];ai.resolved.risk=.5
for _=1,600 do strategy.think(s,6,s.karts[6],ai,pers) end
check(calls==1,"600 ticks, one evaluation: "..calls)
s.clock.time=s.clock.time+.1
s.race.drivers[6].laps=5;s.race.drivers[6].progress=s.race.drivers[6].progress+GATES
strategy.think(s,6,s.karts[6],ai,pers)
check(calls==2,"a new lap is a new evaluation")
s.clock.time=s.clock.time+.1
s.karts[6].tyres.damage_events=1;strategy.think(s,6,s.karts[6],ai,pers)
check(calls==3,"new damage is a new evaluation")
s.clock.time=s.clock.time+.1
s.pit_log[#s.pit_log+1]={}
strategy.think(s,6,s.karts[6],ai,pers)
check(calls==4,"somebody else's stop is a new evaluation")
-- twelve drivers noticing the same thing in one tick are served one per slice of the clock, never in one frame
calls=0
local crowd=field({condition=.5,lap=4})
for i=1,12 do crowd.ai[i].resolved.risk=.5 end
for i=1,12 do strategy.think(crowd,i,crowd.karts[i],crowd.ai[i],pers) end
check(calls==1,"the first tick serves one driver, not twelve: "..calls)
for step=1,12 do crowd.clock.time=crowd.clock.time+.06;for i=1,12 do strategy.think(crowd,i,crowd.karts[i],crowd.ai[i],pers) end end
check(calls==12,"each later slice serves the next driver until all twelve have a plan: "..calls)
strategy.evaluate=original
-- 10. fairness: the model never writes to a kart
s=field({condition=.15,lap=4})
local snapshot={}
for k,v in pairs(s.karts[6]) do snapshot[k]=v end
local tsnap={}
for k,v in pairs(s.karts[6].tyres) do tsnap[k]=v end
strategy.think(s,6,s.karts[6],s.ai[6],pers)
for k,v in pairs(snapshot) do check(s.karts[6][k]==v,"kart field untouched: "..k) end
for k,v in pairs(tsnap) do check(s.karts[6].tyres[k]==v,"tyre field untouched: "..k) end
-- 11. the baseline AI keeps its API
check(type(ai_pit.think)=="function" and type(ai_pit.noticed)=="function","the previous AI pit API is preserved")
print(string.format("STRATEGY PASS: %d assertions",count))
