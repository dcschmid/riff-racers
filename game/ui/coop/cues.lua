-- Audio hooks of the co-op lobby. The lobby names an event ("join", "ready", ...); this table is the only place that
-- maps it to registry sounds (content/audio/sounds.json), so a dedicated sound is a one-line change. An entry is
-- {id,delay,gain,pitch}; each id plays one voice at a time, so P1 and P2 events use different ids or a delay.
local M={map={
    join={{"confirm",0,nil,1}},
    ready={{"confirm",0,nil,1.26}},
    unready={{"back",0,nil,.9}},
    leave={{"back",0,nil,.8}},
    lost={{"disabled",0,nil,.85}},
    refused={{"disabled",0,nil,1}},
    band={{"challenge_complete",.1},{"reward_unlock",.38}},
}}
function M.play(event)
    local service=require "game.core.audio.service"
    for _,e in ipairs(M.map[event] or {}) do
        local options={gain=e[3],pitch=e[4]}
        if (e[2] or 0)>0 then service.schedule(e[1],e[2],options) else service.play_ui(e[1],options) end
    end
end
-- The sound events a slot's change of status implies (prev/cur: "empty" | "joined" | "ready" | "lost").
function M.transition(prev,cur)
    if prev==cur then return end
    if cur=="lost" then return "lost" end
    if cur=="ready" and prev=="joined" then return "ready" end
    if cur=="joined" and prev=="ready" then return "unready" end
    if cur=="empty" then return "leave" end
    return "join"
end
return M
