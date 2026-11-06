local config=require "game.content.foundation.progression"
local difficulty=require "game.core.race.difficulty"
local standings=require "game.core.results.standings"
local challenges=require "game.core.progression.challenges"
local records=require "game.core.progression.records"
local campaign=require "game.core.progression.campaign"
local M={}
function M.individual(session,launch,profile,id)
    local d=session.race.drivers[id];if not d.finished then return end
    local entry=session.entries[id]
    local s=session.scoring[id];local r={race_id=launch.race_id,track_id=launch.track_id or session.track.id,mode=session.mode or "solo",
        championship=launch.championship,finalized=false,world_id=launch.world_id,driver_id=entry.driver or launch.driver_id,kart_id=entry.kart or launch.kart_id,
        difficulty=session.difficulty.id,assists=session.assists,grid_size=#session.karts,lap_count=session.track.laps,
        player_position=d.position,total_time=d.finish_time,best_lap=d.best_lap,riff_score=s.total,
        telemetry={respawns=s.respawns,collisions=s.collisions,routes=s.routes,events=s.events},
        standings=standings.snapshot(session,true)}
    r.best_lap_counts=require("game.core.weather.manager").clean(session.weather)        -- false after a wet or snowy race: no lap record, no lap-time challenge
    r.challenges_completed,r.challenge_qualifying=challenges.evaluate(r,profile)
    local record_profile=profile
    if session.mode=="coop" then record_profile={records=profile.coop_records.players[session.participants[id].player_slot],discoveries=profile.discoveries} end
    r.bonuses,r.bonus_score=require("game.core.results.bonuses").evaluate(r,record_profile)
    r.position_reward=standings.points(r.player_position);r.race_score=r.position_reward+r.riff_score+r.bonus_score
    r.rating,r.rating_name,r.rating_score=require("game.core.results.rating").evaluate(r)
    local base=config.completion+r.position_reward*config.placement_weight+r.riff_score*config.riff_weight+r.bonus_score*config.bonus_weight
    r.progression_earned=math.floor(base*difficulty.get(r.difficulty).reward_multiplier)
    for _,c in ipairs(r.challenges_completed) do r.progression_earned=r.progression_earned+((c.reward or {}).fans or 0) end
    return r
end
function M.result(session,launch,profile)
    if session.mode=="coop" then return require("game.core.coop.results").result(session,launch,profile,M.individual) end
    return M.individual(session,launch,profile,1)
end
function M.commit(r,profile,save)
    if profile.awarded[r.race_id] then r.already_awarded=true;return false end
    if r.tour then
        local run=profile.coop_tours.active
        if not run or run.run_id~=r.tour.run_id or r.tour.leg~=#run.legs+1 then r.already_awarded=true;return false end
    end
    if r.championship then
        local accepted,reason=require("game.core.championship.manager").accept(profile,r)
        if not accepted then r.championship_error=reason;return false end
        r.championship_error=nil
    end
    profile.awarded[r.race_id]=true;profile.fans=profile.fans+r.progression_earned
    challenges.apply(r,profile)
    if r.mode=="coop" then require("game.core.coop.results").records(profile,r) else records.apply(profile,r) end
    -- Best finish, trophy and next-track unlock; the result carries the report for the results screen.
    local catalog=require "game.content.catalog";local track=catalog.track(r.track_id)
    r.campaign=campaign.apply(profile,r,catalog.track_ids(track and track.world_id),track and track.world_id)
    profile.discoveries[r.track_id]=profile.discoveries[r.track_id] or {}
    for id in pairs(r.telemetry.routes) do profile.discoveries[r.track_id][id]=true end
    if r.tour then require("game.core.coop.tour").apply(profile,r) end
    -- Bound the idempotency ledger while retaining the current result.
    local keys={};for id in pairs(profile.awarded) do keys[#keys+1]=id end;table.sort(keys)
    for i=1,#keys-64 do if keys[i]~=r.race_id then profile.awarded[keys[i]]=nil end end
    r.save_pending=save and not save(profile) or false
    return true
end
return M
