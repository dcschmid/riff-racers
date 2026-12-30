-- The strategic decision model of a driver: when to stop, and for which rubber. Pure decisions - it reads the race, writes
-- nothing to a kart, and gives nobody speed, grip or a bonus. The physics every driver lives under is identical; what differs is
-- what each one believes (a noisy forecast, a noisy feel for its own wear and for the gaps) and how it weighs it (its personality).
--   cost(stay) / cost(pit)   seconds the rubber, the road and a stop cost over the laps that remain (grip curve, damage, compound fit
--                            on the BELIEVED weather, the lane loss, queue and traffic after the stop)
--   undercut                 a rival ahead close enough that fresh rubber would carry the driver past while the rival stays out
--   cover                    a rival behind that could do the same to the driver
--   overcut                  a rival ahead has just stopped (cold rubber, traffic): staying out is worth a little
--   track position           a stop that costs several places is delayed while the rubber still carries the pace
--   weather gamble           the believed coming weather decides the compound and the timing; wrong beliefs are possible
-- It runs on events and a slow clock (a new lap, a weather keyframe, new damage, somebody else's stop, every 10 s), never per frame.
local tyres=require "game.core.pit.tyres"
local forecast=require "game.core.pit.forecast"
local rejoin=require "game.core.pit.rejoin"
local random=require "game.core.ai.random"
local data=require "game.content.foundation.pitstop"
local T,S,D=data.tactics,data.strategy,data.damage
local M={}
local function clamp(v,low,high) return v<low and low or v>high and high or v end
local scratch={condition=1}
local function lose(c) scratch.condition=c;return tyres.lose(scratch) end
-- Seconds a lap costs at a total grip loss L (wear + damage + a compound that does not fit): the pace curve measured with the lap harness
-- (docs/pit-strategy.md): ~0.92 x L^2 of the lap time with the tyre pace coupling of pitstop.json `tyres.pace_*`.
local function lap_cost(lap_time,loss)
    if loss>data.tyres.pace_loss_cap then loss=data.tyres.pace_loss_cap end        -- the pace coupling saturates (tyres.pace)
    return lap_time*T.pace_quadratic*loss*loss
end
local function noise(session,key,lap,index) return random.choice(session.seed,"strategy:"..key,lap,index)-.5 end
-- How much a driver believes the forecast over what it sees on the road: bold drivers gamble on it.
local function trust(pers) return clamp(.45+.6*(pers.risk or .5),.3,1) end
-- The observer identity and weather skill of a driver (for the forecast).
function M.observer(session,id,ai)
    if session.participants and session.participants[id] and session.participants[id].type=="human" then
        return "human:"..id,data.forecast.human_skill
    end
    local entry=session.entries and session.entries[id]
    local key="ai:"..tostring(entry and entry.driver or id)
    local wx=ai and ai.resolved and ai.resolved.weather
    local snowy=session.weather and session.weather.profile and session.weather.profile.ladder=="snow"
    local skill=wx and (snowy and wx.snow_skill or wx.rain_skill) or .5
    return key,skill
end
-- Wear per lap of the current set: measured over the stint, the nominal figure of the tyre data before a lap exists.
local function wear_per_lap(ai,t,lap_time,laps_on)
    if laps_on>=.7 and ai.stint then return math.max(.01,(ai.stint.condition-t.condition)/laps_on) end
    return data.tyres.base_wear*lap_time*1.1
end
-- Seconds the rubber costs over `laps` more laps from condition c: grip lost to wear, damage and the compound's fit to the road.
local function stint_cost(ctx,laps,c,w,dmg,compound,skip)
    local total=0
    skip=skip or 0                                    -- laps that pass before this stint starts (the road is read from there)
    for k=1,math.ceil(laps) do
        local part=math.min(1,laps-(k-1))
        local ck=math.max(0,c-w*(1+D.wear_gain*dmg)*(k-.5))
        local wet,snow=ctx.road(k+skip)
        local grip=(1-lose(ck))*tyres.fit(compound,wet,snow)*(1-D.grip_loss*dmg)
        total=total+part*lap_cost(ctx.lap_time,1-grip)
    end
    return total
end
-- The road a driver expects for the k-th lap ahead: this lap is what it sees, later laps are its believed forecast (trusted by temperament).
local function make_road(session,key,skill,pers,now,total_laps,wet_now,snow_now)
    local w=session.weather
    local believe=trust(pers)
    local wet,snow={},{}                  -- one evaluation asks for the same few laps about a hundred times: each is worked out once (4 to 7 ms of one frame before)
    return function(k)
        if k<=1 or not w.enabled then return wet_now,snow_now end
        if not wet[k] then
            local p=math.min(.999,now+(k-1)/total_laps)
            local a,b=forecast.perceive(w,session.seed,key,skill,now,p)
            wet[k],snow[k]=wet_now+(a-wet_now)*believe,snow_now+(b-snow_now)*believe
        end
        return wet[k],snow[k]
    end
end
-- The compound a driver would fit for the rest of the race, by its own belief. Returns the id and the believed cost per compound.
function M.compound(session,id,ai,pers,t)
    local race=session.race
    local key,skill=M.observer(session,id,ai)
    local w=session.weather
    local now=w.enabled and w.race_progress or 0
    local laps=race.track.laps
    local road=session.weather.gameplay
    local wet_now,snow_now=tyres.road(road)
    local left=math.max(1,laps-(race.drivers[id].progress or 0)/#race.track.checkpoints)
    local ctx={lap_time=rejoin.lap_time(session),road=make_road(session,key,skill,pers or {},now,laps,wet_now,snow_now)}
    local best,cost,all="dry",math.huge,{}
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local c=stint_cost(ctx,math.min(left,6),1,wear_per_lap({},t,ctx.lap_time,0),0,compound)
        all[compound]=c
        if c<cost-1e-6 then best,cost=compound,c end
    end
    return best,all
end
local function rival_value(session,id,j)
    local rows=session.rivalry and session.rivalry.rows
    local row=rows and rows[id] and rows[id][j]
    return row and row.v or 0
end
-- The full evaluation for one driver. Returns {pit=bool,reason=string,advantage=seconds,compound=id,place=estimate} or nil when no stop can pay.
function M.evaluate(session,id,kart,ai,pers)
    local race,t=session.race,kart.tyres
    local d=race.drivers[id]
    local laps,per_lap=race.track.laps,#race.track.checkpoints
    local driven=(d.progress or 0)/per_lap
    local left=laps-driven
    local damaged=(t.damage or 0)>=D.pit_threshold
    if left<1.25 or (laps<=3 and not (damaged and left>=1.5)) then return nil end     -- the closing laps and Warm-Up belong to the track
    local lap=d.laps or 0
    local key,skill=M.observer(session,id,ai)
    local lap_time=rejoin.lap_time(session)
    local laps_on=driven-(ai.stint and ai.stint.driven or 0)
    local c=clamp(t.condition*(1+noise(session,key,lap,1)*2*T.wear_noise),0,1)           -- its feel for its own rubber is not exact
    local w=wear_per_lap(ai,t,lap_time,laps_on)
    local wet_now,snow_now=tyres.road(kart.road_gameplay or session.weather.gameplay)
    local now=session.weather.enabled and session.weather.race_progress or 0
    local ctx={lap_time=lap_time,road=make_road(session,key,skill,pers,now,laps,wet_now,snow_now)}
    local stay=stint_cost(ctx,left,c,w,t.damage or 0,t.compound)
    local pick,choices=M.compound(session,id,ai,pers,t)
    local est=rejoin.estimate(session,id)
    -- the lane: racers arriving, in a bay or leaving all take its capacity; a stop that would wait costs a service per car too many
    local lane=0
    for j,other in ipairs(session.karts) do
        local q=other.pit
        if j~=id and q and q.state~="RACING" and q.state~="PIT_EXIT" and q.state~="PIT_MERGE" then lane=lane+1 end
    end
    local excess=lane+1-#session.pit.anchors.bays
    local queue=(excess>0 and excess*T.queue_cost or 0)+math.max(0,lane-T.queue_free)*.5
    local overhead=est.loss+est.traffic*T.traffic_cost+queue
    local pit_cost=overhead+stint_cost(ctx,.5,c,w,t.damage or 0,t.compound)+stint_cost(ctx,left-.5,1,w,0,pick)
    -- A stop is worth making NOW only if it is not better to make it a little later (the old set still carries for a while, the fresh set
    -- then has fewer laps to wear): the cost of the same stop after k more laps, on the same believed weather. Damage asks at once.
    local later=math.huge
    for k=1,math.floor(left-1.5) do
        local c_k=overhead+stint_cost(ctx,k+.5,c,w,t.damage or 0,t.compound)+stint_cost(ctx,left-k-.5,1,w,0,pick,k+1)
        if c_k<later then later=c_k end
    end
    -- A cautious, impatient driver accepts a stop that is a few seconds worse than the optimum (it stops early); a patient, bold one waits for the optimum
    -- or past it (overcut). Same arithmetic, different temperament: the field spreads over the stint window instead of stopping on one lap.
    local eager=(1-(pers.patience or .3))*.6+(1-(pers.risk or .5))*.4
    local tolerance=T.delay_hysteresis*(.3+2.2*eager)
    local waiting=not damaged and pit_cost>later+tolerance                 -- the same stop a few laps later is cheaper: not yet
    local advantage=stay-pit_cost
    -- a damaged set also slips and steers worse (handling the pace cost above does not see): fixing it is worth `damage_urgency` seconds at full damage
    if damaged then advantage=advantage+T.damage_urgency*(t.damage or 0) end
    local reason=damaged and "DAMAGE" or pick~=t.compound and "WEATHER" or "TYRES"
    local held_back
    -- positions: the cars next to the driver, with the gap perceived with a little error
    local gaps=rejoin.gaps(session,id)
    local ahead,behind=rejoin.neighbours(session,id,gaps)
    local value=T.position_value
    local boldness=pers.risk or .5
    if ahead and ahead.id then
        local rival=session.karts[ahead.id].tyres
        local their=rival and (lose(rival.condition)+(D.grip_loss*(rival.damage or 0))) or 0
        local mine=lose(1)
        local delta=T.undercut_laps*(lap_cost(ctx.lap_time,their)-lap_cost(ctx.lap_time,mine))*(1+noise(session,key,lap,2)*T.gap_noise)
        local boost=rival_value(session,id,ahead.id)>=T.rival_value and T.rival_boost or 1
        if delta>ahead.gap and ahead.gap<=T.undercut_gap then
            advantage=advantage+value*T.undercut_scale*(.5+boldness)*boost;reason="UNDERCUT"
        end
        local kart_ahead=session.karts[ahead.id]
        if kart_ahead.pit and kart_ahead.pit.state~="RACING" then advantage=advantage-value*T.overcut_scale*(1-boldness*.5);reason=advantage>0 and reason or "OVERCUT" end
    end
    if behind and behind.id then
        local rival=session.karts[behind.id].tyres
        local their=rival and lose(rival.condition) or 0
        local mine=lose(c)
        local threat=T.undercut_laps*(lap_cost(ctx.lap_time,mine)-lap_cost(ctx.lap_time,their))
        if threat>behind.gap and behind.gap<est.loss then
            advantage=advantage+value*T.undercut_scale*.6*(rival_value(session,id,behind.id)>=T.rival_value and T.rival_boost or 1);reason="COVER"
        end
    end
    -- track position: a stop that drops several places is held back while the rubber still carries a pace
    local lost=est.place-d.position
    local grip_now=(1-lose(c))*tyres.fit(t.compound,wet_now,snow_now)*(1-D.grip_loss*(t.damage or 0))
    if not damaged and lost>=T.track_position_places and grip_now>=1-T.track_position_floor and pick==t.compound then
        local before=advantage
        advantage=advantage-value*lost*(.4+.6*(pers.stubborn or .3)+.3*(pers.patience or .3))
        held_back=before>0 and "TRACK POSITION" or nil          -- named only when it is what keeps the driver out
    end
    local margin=T.decision_margin+T.margin_patience*(pers.patience or .3)-T.margin_patience*.5*boldness+noise(session,key,lap,3)*T.margin_noise
    if damaged then margin=0 end
    local go=advantage>margin and not waiting and left>=1.25
    if damaged then reason="DAMAGE" end
    return {pit=go,reason=go and reason or waiting and advantage>margin and "NOT YET" or held_back or "STAY OUT",advantage=advantage,margin=margin,
        compound=pick,place=est.place,loss=est.loss,stay=stay,cost=pit_cost,choices=choices}
end
-- The slow clock: re-evaluate when something changed that a driver would react to.
function M.think(session,id,kart,ai,pers)
    if not S.enabled or not S.ai_strategy_enabled or not session.pit or not kart.tyres then return nil end
    local d=session.race.drivers[id]
    local w=session.weather
    local stamp=(d.laps or 0)*1000+(w.key or 0)*10+(kart.tyres.damage_events or 0)+#(session.pit_log or {})*100000+math.floor(session.clock.time/10)*7
    local plan=ai.pit_plan
    -- One full evaluation per slice of the clock for the whole field: twelve drivers that all notice a weather change in the same tick
    -- are served one after the other (a decision tick later each), never in one frame.
    local stale=not plan or plan.stamp~=stamp
    if stale and session.strategy_time and session.clock.time-session.strategy_time<T.eval_spacing then return plan and plan.pit and plan or nil end
    if stale then
        session.strategy_time=session.clock.time
        if not ai.stint or ai.stint.set~=kart.tyres.set then
            ai.stint={set=kart.tyres.set,condition=kart.tyres.condition,driven=(d.progress or 0)/#session.race.track.checkpoints}
        end
        local last=ai.pit_lap
        local ok=(not last or (d.laps or 0)-last>=T.min_stint_laps) and (not ai.retry_at or session.clock.time>=ai.retry_at)
        plan=ok and M.evaluate(session,id,kart,ai,pers) or {pit=false,reason="STAY OUT"}
        plan=plan or {pit=false,reason="STAY OUT"}
        plan.stamp=stamp
        ai.pit_plan=plan          -- its own field: `ai.plan` holds the route decisions of ai/navigation and ai/special ("<route>:<lap>"), which a replaced table lost (S5-30, O-125)
    end
    return plan.pit and plan or nil
end
return M
