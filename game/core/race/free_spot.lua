-- A recovery never drops a kart onto another one (Sprint 6, G03 finding 1). When the usual spot is taken, the same place on the road is tried further to
-- the side: never further ahead, so the gate interval and the lap stay as they are. A free usual spot is returned unchanged.
local util=require "game.core.math"
local tuning=require "game.core.kart.tuning"
local M={}
M.CLEAR=tuning.radius*2+.3      -- metres between kart centres that count as free
M.AHEAD=.5                      -- seconds: a kart that will be on the spot by then counts as being there
-- Whether no other racing kart is on the spot or about to drive over it. A finished kart never hits anyone (race/contact.lua).
function M.free(race,karts,id,spot)
    for i,o in ipairs(karts) do
        if i~=id and not race.drivers[i].finished and math.abs((o.y or 0)-spot.y)<1.2 then
            local vx,vz=(o.vx or 0)*M.AHEAD,(o.vz or 0)*M.AHEAD
            local length=vx*vx+vz*vz
            local u=length>0 and util.clamp(((spot.x-o.x)*vx+(spot.z-o.z)*vz)/length,0,1) or 0
            if (spot.x-o.x-vx*u)^2+(spot.z-o.z-vz*u)^2<M.CLEAR*M.CLEAR then return false end
        end
    end
    return true
end
-- `make(lane)` builds the spot that many metres right of the middle. The usual `lane` first, then `others`; with nothing free the usual one stays.
function M.pick(race,karts,id,make,lane,others)
    local usual=make(lane)
    if not karts or M.free(race,karts,id,usual) then return usual end
    for _,other in ipairs(others) do
        local spot=make(other)
        if M.free(race,karts,id,spot) then return spot end
    end
    return usual
end
return M
