-- The advisor of the human wheel: what the rubber and the road say about the laps that remain. A suggestion,
-- never a decision - the driver's fingers decide; a pit stop stays voluntary. It reads the same numbers the
-- AI thinks with (pit/tyres.lua, the strategy data) and tells the story in one HUD line: worn rubber in a
-- long race is a call, worn rubber with one lap to go is a race to run out on, and a road that wants other
-- rubber is a compound call. Pure read: nothing here writes a state, a speed or a booking.
local tyres=require "game.core.pit.tyres"
local M={}
-- One advice for one racer, nil while the story is "everything is fine" (an advice the driver does not need
-- is noise). `status` picks the colour (PLAN=yellow, NOW=insistent); `text` is the line.
function M.advise(session,id,kart)
    local t=kart.tyres
    if not session.pit or not t then return end
    local laps=session.race.track.laps or 1
    local lap=session.race.drivers[id] and session.race.drivers[id].laps or 0
    local left=math.max(0,laps-1-lap)                          -- the laps still to drive
    local wet,snow=tyres.road(session.weather and session.weather.gameplay)
    local fit=tyres.fit(t.compound,wet,snow)
    -- The road wants other rubber and there is time to change it: the compound call (a worn-slow race on
    -- mismatched rubber is what the fit number prices). Two laps minimum: no call on a one-lap approach.
    if fit<.985 and left>=2 then
        return {status="PLAN",text=snow>=wet and "SNOW TYRES RECOMMENDED" or "WET TYRES RECOMMENDED"}
    end
    if left==0 then return end                                 -- the last lap: no lane, no matter the rubber
    if t.condition<=.30 then return {status="NOW",text="PIT RECOMMENDED"} end      -- red: the check is due, the fingers decide
    -- Yellow is the plan zone: the race is long enough to reach the red band on the current rubber, so the
    -- window is worth choosing now (arcade wear is mild, so the bands are the advice, not a time equation).
    if t.condition<=.50 then return {status="PLAN",text="PIT STOP: PLAN IT"} end
end
return M
