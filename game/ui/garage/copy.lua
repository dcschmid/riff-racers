-- Garage wording. Requirement text is generated from the structured requirements of core/progression/reward_progress.lua,
-- so the copy cannot drift from the rule that actually unlocks a reward. Pure Lua (reads the catalog and difficulty data only).
local catalog=require "game.content.catalog"
local difficulty=require "game.core.race.difficulty"
local M={}
M.DISCLAIMER="Customize your ride and show what you've earned. Garage rewards do not change kart performance."
M.FANS_INFO="Earn Fans by racing. Higher difficulty can increase Fan rewards."
M.FRESH="Race to earn Fans and unlock customization."
M.ALL_MILESTONES="All Fan milestones reached"
-- What each reward type is and what equipping it does (one place, so every item answers the same three questions).
-- short is the one-word name used in "NEW TRAIL" style announcements (the results screen).
M.KIND={
    kart_color={label="KART COLOR",short="KART COLOR",effect="Your kart body, in the Garage and in every race."},
    cosmetic_trail={label="COSMETIC TRAIL",short="TRAIL",effect="Your boost sparks glow in this color behind your kart in every race."},
    title={label="TITLE",short="TITLE",effect="Under your Fans on the main menu and on your Player Card."},
    badge={label="BADGE",short="BADGE",effect="Beside your title on the main menu and on your Player Card."},
}
-- The always-available entry of each type: choosing it clears the equipped reward.
M.DEFAULT={
    kart_color={name="Factory Paint",blurb="The standard paint your kart ships with.",effect="Keeps the original kart colors."},
    cosmetic_trail={name="Standard Sparks",blurb="The usual amber and blue drift and boost sparks.",effect="Boost sparks keep their standard colors."},
    title={name="No Title",blurb="Show no title on your profile.",effect="Your Player Card shows no title."},
    badge={name="No Badge",blurb="Show no badge on your profile.",effect="Your Player Card shows no badge."},
}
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
    if req.kind=="fans" then
        out.text="Earn "..req.target.." Fans"
        out.progress={text=math.min(req.current,req.target).." / "..req.target.." Fans",fraction=math.min(1,req.current/req.target)}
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
