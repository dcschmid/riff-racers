-- Profile-only reward evaluation. rewards.unlock judges the one race that just finished; this module judges what the saved
-- profile already proves, so the Garage derives ownership and requirement progress from the authoritative progression data
-- (records, challenge tiers, campaign, Fans) instead of keeping a second copy of the achievements.
-- Pure: no gui, no copy. Requirements are structured items; the Garage view-model turns them into text.
-- A new reward condition key needs one branch here, one in rewards.unlock and one in tools/validation/foundation.py.
local tracks=require "game.content.foundation.tracks"
local difficulty=require "game.core.race.difficulty"
local M={}
local function map(v) return type(v)=="table" and v or {} end
-- Solo records and co-op team records both carry per-difficulty results; either one proves a finish.
local function tiers(profile,track)
    return {map(map(profile.records)[track]).difficulties,map(map(map(profile.coop_records).teams)[track]).difficulties}
end
-- Highest difficulty index with a finished race on the track (0 when never finished) and its id.
function M.best_tier(profile,track)
    local best,id=0,nil
    for _,set in ipairs(tiers(profile,track)) do
        for key,record in pairs(map(set)) do
            local index=difficulty.index(key)
            if index>best and next(map(record))~=nil then best,id=index,key end
        end
    end
    return best,id
end
-- Best finishing position on the track at or above the given difficulty index (0 = any), nil when none is recorded.
-- Per-difficulty positions exist from the version that added best_position; older saves only know the campaign best.
function M.best_position(profile,track,min)
    local best
    for _,set in ipairs(tiers(profile,track)) do
        for key,record in pairs(map(set)) do
            local p=map(record).best_position
            if type(p)=="number" and difficulty.index(key)>=(min or 0) and (not best or p<best) then best=p end
        end
    end
    local campaign=map(map(map(profile.campaign).tracks)[track])
    if (min or 0)==0 and type(campaign.best_position)=="number" and (not best or campaign.best_position<best) then best=campaign.best_position end
    return best
end
-- Every challenge of a track with whether it is completed and the highest difficulty index it qualified at.
function M.challenges(profile,track,min)
    local items,count={},0
    local done=map(map(profile.challenges)[track]);local qualified=map(map(profile.challenge_difficulties)[track])
    for _,c in ipairs((tracks[track] or {}).challenges or {}) do
        local tier=qualified[c.id] or 0
        local met=min and min>0 and tier>=min or ((not min or min==0) and done[c.id]==true)
        if met then count=count+1 end
        items[#items+1]={id=c.id,name=c.display_name,description=c.description,reward=c.reward,completed=done[c.id]==true,tier=tier,met=met}
    end
    return items,count
end
-- The reward's requirements as structured items, each with .met. An empty list means "no derivable requirement".
function M.requirements(profile,reward)
    local c,list=reward.condition or {},{}
    local track,min=c.track,difficulty.index(c.min_difficulty or "")
    if c.world then
        local catalog=require "game.content.catalog"
        local campaign=require "game.core.progression.campaign"
        local summary=campaign.summary(profile,catalog.track_ids(c.world),c.world)
        local earned=c.world_perfect and summary.perfect or (not c.world_perfect and summary.complete)
        list[#list+1]={kind="world",world=c.world,perfect=c.world_perfect,met=earned==true}
    end
    if c.fans then list[#list+1]={kind="fans",current=profile.fans or 0,target=c.fans,met=(profile.fans or 0)>=c.fans} end
    if c.challenge and track then
        local items=M.challenges(profile,track,0)
        local def;for _,item in ipairs(items) do if item.id==c.challenge then def=item end end
        list[#list+1]={kind="challenge",track=track,id=c.challenge,name=def and def.name,description=def and def.description,met=def~=nil and def.completed}
    end
    if c.all_challenges and track then
        local items,count=M.challenges(profile,track,min)
        list[#list+1]={kind="challenges",track=track,min=min,items=items,count=count,total=#items,met=#items>0 and count==#items}
    end
    if c.position and track then
        local best=M.best_position(profile,track,min)
        list[#list+1]={kind="position",track=track,min=min,position=c.position,best=best,raced=M.best_tier(profile,track)>=math.max(min,1),
            met=best~=nil and best<=c.position}
    elseif c.min_difficulty and track and not c.all_challenges then
        local best,id=M.best_tier(profile,track)
        list[#list+1]={kind="difficulty",track=track,min=min,best=best,best_id=id,met=best>=min}
    elseif track and not (c.challenge or c.all_challenges or c.fans) then
        list[#list+1]={kind="finish",track=track,met=M.best_tier(profile,track)>0}
    end
    return list
end
-- True when the profile alone proves every requirement.
function M.met(profile,reward)
    local list=M.requirements(profile,reward)
    if #list==0 then return false end
    for _,item in ipairs(list) do if not item.met then return false end end
    return true
end
return M
