local config=require "game.content.foundation.coop"
local progression=require "game.content.foundation.progression"
local difficulty=require "game.core.race.difficulty"
local records=require "game.core.progression.records"
local M={}
function M.bonuses(players)
    local bonuses,total={},0
    local a,b=players[1],players[2]
    for _,bonus in ipairs(config.bonuses) do
        local valid=bonus.condition=="finished" and a.total_time and b.total_time
            or bonus.condition=="top" and a.player_position<=bonus.threshold and b.player_position<=bonus.threshold
            or bonus.condition=="perfect" and a.player_position+b.player_position==3
        if valid then bonuses[#bonuses+1]=bonus;total=total+bonus.points end
    end
    return bonuses,total
end
function M.result(session,launch,profile,individual)
    local players={}
    for _,p in ipairs(session.humans) do
        local r=individual(session,launch,profile,p.entrant_id)
        if not r then return end
        r.player_slot=p.player_slot;players[p.player_slot]=r
    end
    local r={};for key,value in pairs(players[1]) do r[key]=value end
    r.mode="coop";r.players=players;r.tour=launch.tour
    r.challenges_completed={};r.challenge_qualifying={};r.telemetry={routes={},collisions=0,respawns=0}
    local seen,shared={},{};local placement,riff,bonuses=0,0,0
    for _,p in ipairs(players) do
        placement=placement+p.position_reward;riff=riff+p.riff_score
        for _,b in ipairs(p.bonuses) do
            local once=b.id=="shortcut_discovery" or b.id=="track_challenge_completion"
            if not once or not shared[b.id] then bonuses=bonuses+b.points end
            shared[b.id]=true
        end
        for _,c in ipairs(p.challenges_completed) do
            if not seen[c.id] then r.challenges_completed[#r.challenges_completed+1]=c;seen[c.id]=true end
        end
        for id,tier in pairs(p.challenge_qualifying) do r.challenge_qualifying[id]=math.max(r.challenge_qualifying[id] or 0,tier) end
        for id in pairs(p.telemetry.routes) do r.telemetry.routes[id]=true end
        r.telemetry.collisions=r.telemetry.collisions+p.telemetry.collisions
        r.telemetry.respawns=r.telemetry.respawns+p.telemetry.respawns
    end
    r.team_bonuses,r.coop_bonus_score=M.bonuses(players)
    r.team_riff_score=riff+r.coop_bonus_score;r.riff_score=r.team_riff_score
    r.team_result=r.team_bonuses[#r.team_bonuses].name;r.rating_name=r.team_result
    r.bonuses=r.team_bonuses;r.bonus_score=bonuses+r.coop_bonus_score
    r.position_reward=placement;r.player_position=math.min(players[1].player_position,players[2].player_position)
    r.total_time=math.max(players[1].total_time,players[2].total_time)
    r.best_lap=math.min(players[1].best_lap or math.huge,players[2].best_lap or math.huge)
    if r.best_lap==math.huge then r.best_lap=nil end
    r.best_lap_counts=players[1].best_lap_counts~=false and players[2].best_lap_counts~=false
    r.race_score=placement+riff+r.bonus_score
    local base=progression.completion+placement*progression.placement_weight+riff*progression.riff_weight+r.bonus_score*progression.bonus_weight
    r.progression_earned=math.floor(base*difficulty.get(r.difficulty).reward_multiplier)
    for _,c in ipairs(r.challenges_completed) do r.progression_earned=r.progression_earned+((c.reward or {}).fans or 0) end
    r.rewards_unlocked={};return r
end
function M.records(profile,r)
    for number,p in ipairs(r.players) do
        records.apply({records=profile.coop_records.players[number]},p)
    end
    records.apply({records=profile.coop_records.teams},r)
end
return M
