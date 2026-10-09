-- Probe-only helper (racing.menu_probe=1): seeds a Garage test profile through the real progression rules, never in normal play.
-- racing.menu_garage=fresh | mid | new | full
--   fresh  nothing earned
--   mid    340 Fans and an Encore finish in last place: Chorus Orange is provable from the records but not stored yet
--   new    everything earned, ownership stored, nothing seen yet (NEW everywhere), nothing equipped
--   full   everything earned, seen and equipped
local rewards=require "game.core.progression.rewards"
local records=require "game.core.progression.records"
local challenges=require "game.core.progression.challenges"
local campaign=require "game.core.progression.campaign"
local catalog=require "game.content.catalog"
local M={}
local BEST={difficulty="legendary_set",position=1,routes={backstage_cut=true},riff=25000,respawns=0,best_lap=50}
local function race(p,o)
    local r={track_id=o.track or "iron_chorus",difficulty=o.difficulty,player_position=o.position,total_time=100,best_lap=o.best_lap or 70,
        riff_score=o.riff or 1000,rating="x",assists={auto_recovery=true,track_guidance=true},telemetry={routes=o.routes or {},respawns=o.respawns or 9}}
    r.challenges_completed,r.challenge_qualifying=challenges.evaluate(r,p)
    challenges.apply(r,p);records.apply(p,r);campaign.apply(p,r,catalog.track_ids("metal"),"metal")
    return r
end
function M.seed(p,spec)
    if spec=="milestone" then p.fans=9515
    elseif spec=="mid" then
        p.fans=340;race(p,{difficulty="encore",position=8})
    elseif spec=="new" or spec=="full" then
        p.fans=15000
        for _,id in ipairs(catalog.track_ids("metal")) do BEST.track=id;race(p,BEST) end
        rewards.sync(p);p.seen_rewards={}
        if spec=="full" then
            for _,r in ipairs(rewards.data) do p.seen_rewards[r.id]=true end
            p.equipped.kart_color="iron_chorus_orange";p.equipped.cosmetic_trail="chorus_cyan"
            p.equipped.title="legendary_chorus";p.equipped.badge="rising_fan"
        end
    end
    if spec and spec~="" then print("SHELL_GARAGE_SEED "..spec.." fans="..p.fans) end
end
return M
