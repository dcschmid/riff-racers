-- Probe-only helper (racing.menu_probe=1): seeds a Garage test profile through the real progression rules, never in normal play.
-- racing.menu_garage=fresh | mid | new | full
--   fresh  nothing earned
--   mid    340 Fans and an Encore finish in last place: Chorus Orange is provable from the records but not stored yet
--   new    everything earned, ownership stored, nothing seen yet (NEW everywhere), nothing equipped
--   full   everything earned, seen and equipped
local rewards=require "game.core.progression.rewards"
local records=require "game.core.progression.records"
local challenges=require "game.core.progression.challenges"
local M={}
local BEST={difficulty="legendary_set",position=1,routes={backstage_cut=true},riff=23000,respawns=0,best_lap=50}
local function race(p,o)
    local r={track_id=o.track or "iron_chorus",difficulty=o.difficulty,player_position=o.position,total_time=100,best_lap=o.best_lap or 70,
        riff_score=o.riff or 1000,rating="x",assists={auto_recovery=true,track_guidance=true},telemetry={routes=o.routes or {},respawns=o.respawns or 9}}
    r.challenges_completed,r.challenge_qualifying=challenges.evaluate(r,p)
    challenges.apply(r,p);records.apply(p,r)
    return r
end
function M.seed(p,spec)
    if spec=="mid" then
        p.fans=340;race(p,{difficulty="encore",position=8})
    elseif spec=="new" or spec=="full" then
        p.fans=900;rewards.unlock(race(p,BEST),p);p.seen_rewards={}
        if spec=="full" then
            for _,r in ipairs(rewards.data) do p.seen_rewards[r.id]=true;p.equipped[r.type]=r.unlock_id end
        end
    end
    if spec and spec~="" then print("SHELL_GARAGE_SEED "..spec.." fans="..p.fans) end
end
return M
