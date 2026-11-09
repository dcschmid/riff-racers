-- The pit assistant of the human wheel: what the rubber, the road, the weather and the order say about the laps that remain.
-- A suggestion, never a decision - the driver's fingers decide; a pit stop stays voluntary. It reads the same arithmetic the
-- twelve drivers think with (pit/tyres.lua, pit/strategy.lua, pit/rejoin.lua) and speaks in one short line plus one small line:
--   PIT RECOMMENDED / TYRES WORN / TYRE DAMAGE        the rubber, the damage
--   RAIN|FROST|SPEED TYRES RECOMMENDED                the road (this section of it) or the believed weather wants another compound
--   PIT ENTRY APPROACHING                             a requested stop and the lane mouth within `entry_distance`
--   STAY OUT - FINAL LAP                              worn rubber with the flag one lap away: no lane pays that back
--   EST. REJOIN P7-8                                  where a stop starting now would drop the racer back in: an ESTIMATE from the
--                                                     real gaps and the measured lane loss (pit/rejoin.lua), marked as such
-- Pure read: nothing here writes a state, a speed or a booking.
local tyres=require "game.core.pit.tyres"
local rejoin=require "game.core.pit.rejoin"
local strategy=require "game.core.pit.strategy"
local data=require "game.content.foundation.pitstop"
local A=data.assistant
local D=data.damage
local M={}
-- One advice for one racer, nil while the story is "everything is fine" (an advice the driver does not need is noise).
-- `status` picks the colour (PLAN=yellow, NOW=insistent); `text` is the line; `key` identifies the message for the hold/fade logic.
function M.advise(session,id,kart)
    local t=kart.tyres
    if not session.pit or not t then return end
    local laps=session.race.track.laps or 1
    local driver=session.race.drivers[id]
    local lap=driver and driver.laps or 0
    local left=math.max(0,laps-1-lap)                          -- the laps still to drive
    local gameplay=kart.road_gameplay or (session.weather and session.weather.gameplay)
    local wet,snow=tyres.road(gameplay)
    if (t.damage or 0)>=D.serious and left>0 then return {status="NOW",text="TYRE DAMAGE - PIT RECOMMENDED",key="damage",pit=true} end
    -- the road (or the believed weather) wants another compound, by a margin worth a stop - and there is time to change it
    local fit=tyres.fit(t.compound,wet,snow)
    local best,gain=t.compound,0
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local f=tyres.fit(compound,wet,snow)
        if f>fit+.03 and f-fit>gain then best,gain=compound,f-fit end
    end
    if best~=t.compound and left>=2 then
        return {status="PLAN",text=tyres.label(best).." TYRES RECOMMENDED",key="compound:"..best,pit=true}
    end
    if left==0 then
        if t.condition<=A.tyres_worn then return {status="PLAN",text="STAY OUT - FINAL LAP",key="final"} end
        return
    end
    if (t.damage or 0)>=D.warn then return {status="PLAN",text=A.damage_text,key="damage_minor",pit=true} end
    if t.condition<=A.recommend_condition then return {status="NOW",text="PIT RECOMMENDED",key="pit",pit=true} end
    if t.condition<=A.plan_condition then return {status="PLAN",text="TYRES WORN",key="worn",pit=true} end
end
-- The full assistant for the HUD: advise() plus the entry notice and the rejoin estimate. Cached for a moment (the arithmetic is
-- cheap but the HUD asks every frame). Returns {status,text,sub,key} or nil.
function M.assist(session,id,kart)
    if not A.enabled then return nil end
    local clock=session.clock and session.clock.time or 0
    local cache=kart.assist_cache
    if cache and clock-cache.time<.4 then return cache.value end
    local advice=M.advise(session,id,kart)
    local p=kart.pit
    local sub
    local requested=p and p.state=="PIT_REQUESTED"
    if requested then
        local distance=require("game.core.pit.manager").entry_distance(session,kart)
        if distance and distance<=A.entry_distance then
            advice={status="PLAN",text="PIT ENTRY APPROACHING",key="entry"}
            sub=string.format("%d M",math.floor(distance/10+.5)*10)
        end
    end
    -- the rejoin estimate accompanies every message that is about a stop (and a requested one)
    local driver=session.race.drivers[id]
    if (advice and (advice.pit or advice.key=="entry") or requested) and driver and driver.progress and session.race.track.checkpoints then
        local est=rejoin.estimate(session,id)
        local place=est.lo==est.hi and "P"..est.place or string.format("P%d-%d",est.lo,est.hi)
        local text="EST. REJOIN "..place
        sub=sub and sub.."  -  "..text or text
    end
    kart.assist_cache={time=clock,value=advice and {status=advice.status,text=advice.text,sub=sub,key=advice.key} or (sub and {status="INFO",text="",sub=sub,key="info"} or nil)}
    return kart.assist_cache.value
end
return M
