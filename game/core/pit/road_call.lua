-- The compound the road under a kart asks for (Sprint 5 S5-17): the one arithmetic behind the advisor's "RAIN TYRES RECOMMENDED" and behind the set the lane offers a human by default,
-- so the message and the lane cannot disagree. Pure read. Nil = the rubber that is on suits the road well enough (or the flag is too near for a stop to pay).
local tyres=require "game.core.pit.tyres"
local M={}
M.MARGIN=.03                      -- how much better another compound must fit before the road asks for it (tyres.fit, 0..1)
M.MIN_LEFT=2                      -- laps still to drive after the running one: with fewer, no call is made
function M.compound(session,id,kart)
    local t=kart.tyres
    if not t or not session.race or not session.race.track then return end
    local laps=session.race.track.laps or 1
    local driver=session.race.drivers[id]
    local left=math.max(0,laps-1-(driver and driver.laps or 0))
    if left<M.MIN_LEFT then return end
    local gameplay=kart.road_gameplay or (session.weather and session.weather.gameplay)
    local wet,snow=tyres.road(gameplay)
    local fit=tyres.fit(t.compound,wet,snow)
    local best,gain=t.compound,0
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local f=tyres.fit(compound,wet,snow)
        if f>fit+M.MARGIN and f-fit>gain then best,gain=compound,f-fit end
    end
    if best~=t.compound then return best end
end
return M
