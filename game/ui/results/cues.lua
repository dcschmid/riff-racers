-- Audio hooks of the results reveal. The reveal names a step ("trophy", "unlock"...); this table is the only place
-- that maps a step to registry sounds (content/audio/sounds.json), so a dedicated sound is a one-line change.
-- An entry is a sound id or a list of {id,delay,gain}. Nothing here owns playback or timing.
local M={map={
    reveal={{"screen_transition",0,.4}},
    trophy="reward_unlock",
    best="personal_best",
    record="personal_best",
    challenge="challenge_complete",
    reward="reward_unlock",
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
function M.play(step)
    local service=require "game.core.audio.service"
    if step=="record" then service.music_hook("new_record")
    elseif step=="unlock" or step=="reward" then service.music_hook("reward_unlock") end
    for _,e in ipairs(entries(step)) do
        local options=e[3] and {gain=e[3]} or nil
        if (e[2] or 0)>0 then service.schedule(e[1],e[2],options) else service.play_ui(e[1],options) end
    end
end
-- Co-op results keep their original page flow: the same three cues, scheduled when the field is classified.
function M.classified(r)
    local service=require "game.core.audio.service"
    local cp=r.campaign
    if r.record_broken then service.schedule("personal_best",.2);service.music_hook("new_record") end
    if #r.challenges_completed>0 then service.schedule("challenge_complete",.7) end
    if #r.rewards_unlocked>0 or (cp and cp.unlocked_id) then service.schedule("reward_unlock",1.2);service.music_hook("reward_unlock") end
end
return M
