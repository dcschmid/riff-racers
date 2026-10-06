-- Campaign progression: best finish and trophy per track, and one-by-one track unlocks per world.
-- Pure data logic (no gui, no content catalog): callers pass `ids`, the ordered track ids of ONE world.
-- Stored in profile.campaign = {tracks={[id]={best_position,trophy}}, unlocked={[id]=true},
-- worlds={[world_id]={complete,perfect}}}.
-- Completed = best finish within config.unlock_position. A trophy is derived from best_position, so
-- config changes and tampered saves can never leave a contradicting trophy behind.
-- World achievements (every track completed / every track won) are sticky flags: reached once, kept even if
-- tracks are added later, and the only way a result can report "first time" without a second database.
local config=require("game.content.foundation.progression").campaign
local M={config=config}
local EMPTY={tracks={},unlocked={},worlds={}}
local MAX_POSITION=1e6
local function map(v) return type(v)=="table" and v or {} end
local function read(profile) local c=profile and profile.campaign;return type(c)=="table" and c or EMPTY end
-- Finishing positions are whole numbers >= 1; anything else is not a result.
local function position(v) return type(v)=="number" and v==v and v>=1 and v<=MAX_POSITION and v%1==0 and v or nil end
function M.trophy_for(p)
    p=position(p)
    if not p then return end
    for _,t in ipairs(config.trophies) do if p<=t.position then return t.id end end
end
-- 0 = none, higher is better (gold is the highest rank).
function M.trophy_rank(id)
    for i,t in ipairs(config.trophies) do if t.id==id then return #config.trophies-i+1 end end
    return 0
end
-- Unknown or removed track ids are kept: harmless, and they return intact if a track is re-added.
function M.sanitize(data)
    data=map(data);local out={tracks={},unlocked={},worlds={}}
    for id,v in pairs(map(data.tracks)) do
        local best=type(id)=="string" and position(map(v).best_position)
        if best then out.tracks[id]={best_position=best,trophy=M.trophy_for(best)} end
    end
    for id,v in pairs(map(data.unlocked)) do if type(id)=="string" and v==true then out.unlocked[id]=true end end
    -- A perfect world is also a complete one, whatever the file claims.
    for id,v in pairs(map(data.worlds)) do
        v=map(v)
        if type(id)=="string" and (v.complete==true or v.perfect==true) then out.worlds[id]={complete=true,perfect=v.perfect==true} end
    end
    return out
end
function M.best(profile,id)
    local t=map(read(profile).tracks)[id]
    if t then return t.best_position,M.trophy_for(t.best_position) end
end
-- Pure verdict of one finish against the stored best position (nil = never raced). apply() records it and the in-race
-- finish card previews it, so what the card announces is exactly what the commit stores. Best only improves, so a
-- trophy upgrades but never downgrades. Returns nil for anything that is not a finishing position.
function M.judge(previous_best,pos)
    pos=position(pos)
    if not pos then return end
    previous_best=position(previous_best)
    local best=previous_best and math.min(previous_best,pos) or pos
    local trophy,previous_trophy=M.trophy_for(best),M.trophy_for(previous_best)
    return {position=pos,best_position=best,race_trophy=M.trophy_for(pos),trophy=trophy,previous_trophy=previous_trophy,
        previous_best=previous_best,new_best=previous_best==nil or best<previous_best,
        improved=M.trophy_rank(trophy)>M.trophy_rank(previous_trophy),completed=best<=config.unlock_position}
end
function M.completed(profile,id)
    local best=M.best(profile,id)
    return best~=nil and best<=config.unlock_position
end
-- Reachable = first of its world, flagged, already raced, or the previous track is completed.
-- The last rule makes a track appended later reachable after a finished finale; the flag keeps
-- earlier unlocks if the order or threshold changes.
function M.unlocked(profile,ids,i)
    local id=ids[i]
    if not id then return false end
    if i==1 or map(read(profile).unlocked)[id] or M.best(profile,id) then return true end
    return M.completed(profile,ids[i-1])
end
-- Every track cleared / every track won, from the stored best finishes of one world's ordered ids.
local function tally(profile,ids)
    local gold=config.trophies[1].id
    local complete,perfect=#ids>0,#ids>0
    for _,id in ipairs(ids) do
        local best,trophy=M.best(profile,id)
        if not (best and best<=config.unlock_position) then complete=false end
        if trophy~=gold then perfect=false end
    end
    return complete,perfect
end
-- Derived progress OR the sticky flags: a world stays complete/perfect once it has been earned.
function M.world_state(profile,ids,world_id)
    local flags=world_id and map(map(read(profile).worlds)[world_id]) or {}
    local complete,perfect=tally(profile,ids)
    perfect=perfect or flags.perfect==true
    return {complete=complete or perfect or flags.complete==true,perfect=perfect}
end
function M.status(profile,ids,i)
    if not M.unlocked(profile,ids,i) then return "locked" end
    return M.completed(profile,ids[i]) and "completed" or "unlocked"
end
-- The track to pre-select: the first reachable one that is not completed yet (else the finale).
function M.suggested(profile,ids)
    for i in ipairs(ids) do if M.status(profile,ids,i)=="unlocked" then return i end end
    return math.max(1,#ids)
end
-- Records one finished race. Best position only improves, so a trophy upgrades but never downgrades.
-- Returns nil for a result without a valid track id or position (for example a DNF).
-- world_id (default result.world_id) enables the world achievements: world_complete / world_perfect are true
-- only on the race that reaches them for the first time; world_state is the standing afterwards.
function M.apply(profile,result,ids,world_id)
    local id,pos=result and result.track_id,position(result and result.player_position)
    if type(id)~="string" or not pos then return end
    ids=ids or {}
    world_id=world_id or result.world_id
    local c=profile.campaign
    if type(c)~="table" then c={tracks={},unlocked={},worlds={}};profile.campaign=c end
    c.tracks=c.tracks or {};c.unlocked=c.unlocked or {};c.worlds=c.worlds or {}
    local index;for i,t in ipairs(ids) do if t==id then index=i end end
    local next_id=index and ids[index+1]
    -- Whether the next track and the world were already reachable/earned must be read before this result is stored.
    local next_was=next_id and M.unlocked(profile,ids,index+1)
    local world_was=type(world_id)=="string" and #ids>0 and M.world_state(profile,ids,world_id)
    local report=M.judge((M.best(profile,id)),pos)
    c.tracks[id]={best_position=report.best_position,trophy=report.trophy};c.unlocked[id]=true
    local unlocked_id
    if next_id and pos<=config.unlock_position then
        if not next_was then unlocked_id=next_id end
        c.unlocked[next_id]=true
    end
    report.track_id=id
    report.unlocked_id,report.next_id,report.next_open=unlocked_id,next_id,next_id~=nil and M.unlocked(profile,ids,index+1)
    if world_was then
        local now=M.world_state(profile,ids,world_id)
        -- Only earned achievements are stored, exactly what sanitize keeps, so a reload never changes the table.
        if now.complete or now.perfect then c.worlds[world_id]={complete=now.complete,perfect=now.perfect} end
        report.world_id,report.world_state=world_id,now
        report.world_complete=now.complete and not world_was.complete
        report.world_perfect=now.perfect and not world_was.perfect
    end
    return report
end
-- world_id (optional) folds in the sticky world flags, so a World Select marker survives later content changes.
function M.summary(profile,ids,world_id)
    local s={total=#ids,unlocked=0,completed=0,trophies={},trophy_total=0}
    for _,t in ipairs(config.trophies) do s.trophies[t.id]=0 end
    for i,id in ipairs(ids) do
        if M.unlocked(profile,ids,i) then s.unlocked=s.unlocked+1 end
        if M.completed(profile,id) then s.completed=s.completed+1 end
        local _,trophy=M.best(profile,id)
        if trophy then s.trophies[trophy]=s.trophies[trophy]+1;s.trophy_total=s.trophy_total+1 end
    end
    s.complete=s.total>0 and s.completed==s.total
    s.perfect=s.total>0 and s.trophies[config.trophies[1].id]==s.total
    if world_id then local w=M.world_state(profile,ids,world_id);s.complete,s.perfect=w.complete,w.perfect end
    return s
end
return M
