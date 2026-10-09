local data=require "game.content.foundation.rewards"
local tracks=require "game.content.foundation.tracks"
local difficulty=require "game.core.race.difficulty"
local progress=require "game.core.progression.reward_progress"
local M={data=data}
function M.unlock(result,profile)
    local unlocked={}
    for _,r in ipairs(data) do
        local c=r.condition or {};local valid=true
        if c.track and c.track~=result.track_id then valid=false end
        if c.fans and profile.fans<c.fans then valid=false end
        if c.position and result.player_position>c.position then valid=false end
        if c.min_difficulty and difficulty.index(result.difficulty)<difficulty.index(c.min_difficulty) then valid=false end
        if c.challenge and not (profile.challenges[result.track_id] or {})[c.challenge] then valid=false end
        if c.all_challenges then
            local tier=difficulty.index(c.min_difficulty or "warm_up")
            local definitions=(tracks[result.track_id] or {}).challenges or {}
            if #definitions==0 then valid=false end
            for _,ch in ipairs(definitions) do
                if ((profile.challenge_difficulties[result.track_id] or {})[ch.id] or 0)<tier then valid=false end
            end
        end
        if c.world and not progress.met(profile,r) then valid=false end
        profile.unlocks[r.type]=profile.unlocks[r.type] or {}
        if valid and not profile.unlocks[r.type][r.unlock_id] then
            profile.unlocks[r.type][r.unlock_id]=true;unlocked[#unlocked+1]=r
        end
    end
    return unlocked
end
-- Stored ownership (what equipping and racing honour) and whether the profile alone already proves the reward.
function M.stored(profile,reward) return ((profile.unlocks or {})[reward.type] or {})[reward.unlock_id]==true end
function M.owned(profile,reward) return M.stored(profile,reward) or progress.met(profile,reward) end
-- Writes ownership for every reward the profile already proves (content added or retuned after a race, or an older save)
-- and returns the newly owned rewards. Idempotent; stored ownership is never revoked.
function M.sync(profile)
    local unlocked={}
    profile.unlocks=profile.unlocks or {}
    for _,r in ipairs(data) do
        if not M.stored(profile,r) and progress.met(profile,r) then
            profile.unlocks[r.type]=profile.unlocks[r.type] or {};profile.unlocks[r.type][r.unlock_id]=true;unlocked[#unlocked+1]=r
        end
    end
    return unlocked
end
-- Rewards that are owned but not yet viewed in the Garage, in catalog order.
function M.unseen(profile)
    local list={};local seen=profile.seen_rewards or {}
    for _,r in ipairs(data) do if M.stored(profile,r) and not seen[r.id] then list[#list+1]=r end end
    return list
end
function M.mark_seen(profile,reward)
    profile.seen_rewards=profile.seen_rewards or {}
    if profile.seen_rewards[reward.id] then return false end
    profile.seen_rewards[reward.id]=true;return true
end
function M.equipped(profile,kind)
    local id=profile.equipped[kind]
    if not id or not (profile.unlocks[kind] or {})[id] then return end
    for _,r in ipairs(data) do if r.type==kind and r.unlock_id==id then return r end end
end
return M
