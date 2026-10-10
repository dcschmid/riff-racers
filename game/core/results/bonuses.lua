local config=require "game.content.foundation.results"
local M={}
function M.evaluate(r,profile)
    local previous_total=require("game.core.progression.records").times((profile.records[r.track_id] or {}).overall,r.track_id,r.lap_count)
    local fastest=math.huge
    for _,d in ipairs(r.standings) do fastest=math.min(fastest,d.best_lap or math.huge) end
    local discovery=false
    for id in pairs(r.telemetry.routes) do if not (profile.discoveries[r.track_id] or {})[id] then discovery=true end end
    local checks={fastest_lap=r.best_lap and r.best_lap<=fastest,
        personal_best=previous_total and r.total_time<previous_total,
        clean_race=r.telemetry.collisions==0 and r.telemetry.respawns==0,
        no_respawn=r.telemetry.respawns==0,
        discovery=discovery,challenge=#r.challenges_completed>0}
    local bonuses,total={},0
    for _,b in ipairs(config.bonuses) do
        if checks[b.condition] or (b.condition=="route" and r.telemetry.routes[b.target]) then bonuses[#bonuses+1]={id=b.id,name=b.name,points=b.points};total=total+b.points end
    end
    return bonuses,total
end
return M
