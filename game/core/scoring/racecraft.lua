local score=require "game.core.scoring.score"
local M={}
-- One claim per opponent and checkpoint interval. Recovery never clears these claims.
function M.step(session)
    local s=session.scoring[1];if s.frozen then return end
    s.opponents=s.opponents or {};s.near=s.near or {}
    local player=session.race.drivers[1];local a=session.karts[1]
    for i=2,#session.karts do
        local other,b=session.race.drivers[i],session.karts[i]
        local behind=(player.progress or 0)<(other.progress or 0)
        local key=i..":"..player.passed
        if s.opponents[i]==true and not behind and not other.finished then
            score.award(session,1,"overtake",key)
        end
        s.opponents[i]=behind
        local distance=math.sqrt((a.x-b.x)^2+(a.z-b.z)^2)
        if distance<1.8 or session.race.elapsed-(s.last_collision or -100)<.5 then s.near[i]=nil
        elseif math.abs(a.y-b.y)<1.2 and distance>1.8 and distance<3.2 then s.near[i]=key end
        if distance>4 and s.near[i] then score.award(session,1,"near_miss",s.near[i]);s.near[i]=nil end
    end
end
return M
