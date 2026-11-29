-- Audio hooks of the results reveal. The reveal names a step ("trophy", "unlock"...); this table is the only place
-- that maps a step to registry sounds (content/audio/sounds.json), so a dedicated sound is a one-line change.
-- An entry is a sound id or a list of {id,delay,gain}. Nothing here owns playback or timing.
local M={map={
    reveal={{"screen_transition",0,.4}},
    trophy="reward_unlock",
    best="personal_best",
    record="personal_best",
    challenge="challenge_complete",
    unlock="reward_unlock",
    world={"challenge_complete",{"reward_unlock",.28}},
    perfect={"challenge_complete",{"reward_unlock",.28},{"personal_best",.56}},
}}
local function entries(step)
    local entry=M.map[step]
    if type(entry)=="string" then return {{entry,0}} end
    local list={}
    for i,e in ipairs(entry or {}) do list[i]=type(e)=="string" and {e,0} or e end
    return list
end
-- Delays live on the existing view clock. Dropping the view drops every unplayed entry.
function M.expand(cues)
    local out={}
    for _,cue in ipairs(cues) do
        for i,e in ipairs(entries(cue.name)) do
            out[#out+1]={id=e[1],t=cue.t+(e[2] or 0),gain=e[3],hook=i==1 and cue.name or nil,
                key=cue.name..":"..cue.t..":"..i}
        end
    end
    return out
end
-- The steps that are a visible music moment, and the stinger each one asks for (S4-31). The hook carries the id of the result it is about: the coordinator plays a stinger once for a result,
-- whatever the screens do (a page that is built again, a return from the saved highlights). A banner that completes a world or is perfect is at least as much of a moment as an unlocked track.
local HOOK={record="new_record",unlock="reward_unlock",world="reward_unlock",perfect="reward_unlock"}
local function stinger(step,result)
    local name=HOOK[step]
    if name then require("game.core.audio.service").music_hook(name,{result=result}) end
end
local function result_id() local r=require("game.app.state").result;return r and r.race_id end
function M.emit(cue)
    local service=require "game.core.audio.service"
    if cue.hook then stinger(cue.hook,result_id()) end
    service.play_ui(cue.id,cue.gain and {gain=cue.gain} or nil)
    if require("game.core.build_info").dev_config("racing.ui_feedback_probe","0")=="1" then print("UI_RESULT_CUE "..cue.id.." "..cue.key) end
end
-- played belongs to one result page. Skipping consumes due entries without replaying them on rebuild.
function M.step(list,played,clock,skip,emit,prefix)
    for _,cue in ipairs(list) do
        local key=(prefix or "")..cue.key
        if not played[key] and clock>=cue.t then
            played[key]=true
            if not skip then emit(cue) end
        end
    end
end
function M.play(step)
    local service=require "game.core.audio.service"
    stinger(step,result_id())
    for _,e in ipairs(entries(step)) do
        local options=e[3] and {gain=e[3]} or nil
        if (e[2] or 0)>0 then service.schedule(e[1],e[2],options) else service.play_ui(e[1],options) end
    end
end
-- Co-op results keep their original page flow: the same three cues, scheduled when the field is classified.
function M.classified(r)
    local service=require "game.core.audio.service"
    local cp=r.campaign
    if r.record_broken then service.schedule("personal_best",.2);service.music_hook("new_record",{result=r.race_id}) end
    if #r.challenges_completed>0 then service.schedule("challenge_complete",.7) end
    if cp and cp.unlocked_id then service.schedule("reward_unlock",1.2);service.music_hook("reward_unlock",{result=r.race_id}) end
end
return M
