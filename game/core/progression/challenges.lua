local tracks=require "game.content.foundation.tracks"
local difficulty=require "game.core.race.difficulty"
local M={}
local conditions={
    position=function(r,c) return r.player_position<=c.target end,
    route=function(r,c) return r.telemetry.routes[c.target]==true end,
    riff_score=function(r,c) return r.riff_score>=c.target end,
    respawns=function(r,c) return r.telemetry.respawns<=c.target end,
    best_lap=function(r,c) return r.best_lap and r.best_lap_counts~=false and r.best_lap<c.target end,
}
function M.evaluate(result,profile)
    local completed,qualifying={},{}
    local track=tracks[result.track_id] or {};local saved=profile.challenges[result.track_id] or {}
    local tiers=profile.challenge_difficulties[result.track_id] or {}
    for _,c in ipairs(track.challenges or {}) do
        local allowed=not c.min_difficulty or difficulty.index(result.difficulty)>=difficulty.index(c.min_difficulty)
        for id,value in pairs(c.assists or {}) do if result.assists[id]~=value then allowed=false end end
        local fn=conditions[c.condition]
        if allowed and fn and fn(result,c) then
            qualifying[c.id]=math.max(tiers[c.id] or 0,difficulty.index(result.difficulty))
            if c.repeatable or not (saved[c.id] or c.completed) then
                completed[#completed+1]={id=c.id,name=c.display_name,description=c.description,
                    reward=c.reward,repeatable=c.repeatable}
            end
        end
    end
    return completed,qualifying
end
function M.apply(result,profile)
    local id=result.track_id
    profile.challenges[id]=profile.challenges[id] or {};profile.challenge_difficulties[id]=profile.challenge_difficulties[id] or {}
    for _,c in ipairs(result.challenges_completed) do profile.challenges[id][c.id]=true end
    for key,tier in pairs(result.challenge_qualifying) do profile.challenge_difficulties[id][key]=tier end
end
return M
