-- Garage wording. Requirement text is generated from the structured requirements of core/progression/reward_progress.lua,
-- so the copy cannot drift from the rule that actually unlocks a reward. Pure Lua (reads the catalog and difficulty data only).
local catalog=require "game.content.catalog"
local difficulty=require "game.core.race.difficulty"
local format=require "game.ui.common.format"
local M={}
M.DISCLAIMER="Customize your ride and show what you've earned. Garage rewards do not change kart performance."
M.FANS_INFO="Earn Fans by racing. Higher difficulty can increase Fan rewards."
M.FRESH="Race to earn Fans and unlock customization."
M.ALL_MILESTONES="All Fan milestones reached"
-- What each reward type is and what equipping it does (one place, so every item answers the same three questions).
-- short is the one-word name used in "NEW TRAIL" style announcements (the results screen).
M.KIND={};M.DEFAULT={}
for _,slot in ipairs(require("game.content.foundation.garage").slots) do
    M.KIND[slot.id]={label=slot.kind_label,short=slot.result_label or slot.label,effect=slot.effect}
    M.DEFAULT[slot.id]=slot.default
end
function M.track_name(id) local t=catalog.track(id);return t and t.name or id end
function M.difficulty_name(index) local d=difficulty.data[index];return d and d.name or "" end
function M.ordinal(n)
    local last,teen=n%10,n%100>=11 and n%100<=13
    return n..(teen and "th" or last==1 and "st" or last==2 and "nd" or last==3 and "rd" or "th")
end
-- "Headliner or higher", or just the name for the top difficulty where "or higher" would mean nothing.
local function at_least(index)
    local name=M.difficulty_name(index)
    return index>=#difficulty.data and name or name.." or higher"
end
-- One structured requirement -> {text,met,detail?,progress?={text,fraction?},items?={{text,detail,met,tier}}}.
function M.describe(req)
    local out={met=req.met}
    local track=req.track and M.track_name(req.track)
    if req.kind=="world" then
        local w=catalog.world(req.world)
        out.text=(req.perfect and "Earn Gold on every track in " or "Earn a podium on every track in ")..(w and w.name or req.world)
        out.progress={text=req.met and "World milestone earned" or "Solo or local co-op; any difficulty"}
    elseif req.kind=="fans" then
        out.text="Reach "..format.thousands(req.target).." Fans"
        out.progress={text=format.thousands(math.min(req.current,req.target)).." / "..format.thousands(req.target).." Fans",fraction=math.min(1,req.current/req.target)}
    elseif req.kind=="challenge" then
        out.text="Complete the "..track.." challenge: "..(req.name or req.id);out.detail=req.description
    elseif req.kind=="challenges" then
        out.text="Complete every "..track.." challenge"..(req.min>0 and " on "..at_least(req.min) or "")
        out.progress={text=req.count.." / "..req.total.." challenges",fraction=req.total>0 and req.count/req.total or 0}
        out.items={}
        for i,item in ipairs(req.items) do out.items[i]={text=item.name,detail=item.description,met=item.met,tier=item.tier>0 and M.difficulty_name(item.tier) or nil} end
    elseif req.kind=="position" then
        local where=req.min>0 and " on "..at_least(req.min) or ""
        out.text=req.position==1 and "Win "..track..where or "Finish "..track.." in the top "..req.position..where
        local need=req.position==1 and "1st" or "top "..req.position
        out.progress={text=req.best and "Best finish: "..M.ordinal(req.best) or req.raced and "Raced - finish "..need.." to unlock" or "Not raced"..where.." yet"}
    elseif req.kind=="difficulty" then
        out.text="Finish "..track.." on "..at_least(req.min)
        out.progress={text=req.best>0 and "Best difficulty so far: "..M.difficulty_name(req.best) or "Not finished yet"}
    else
        out.text="Finish "..track;out.progress={text=req.met and "Finished" or "Not finished yet"}
    end
    return out
end
return M
