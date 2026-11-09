-- Audible tool passes share the visible service clock; no independent service timer.
local audio=require "game.core.audio.service"
local M={}
function M.step(state,session)
    state.pit_audio=state.pit_audio or {}
    local duck=false
    for i,k in ipairs(session.karts) do
        local p=k.pit
        local old=state.pit_audio[i] or -1
        if p and p.state=="PIT_SERVICING" then
            local t=p.service or 0
            local human=session.participants[i].type=="human"
            duck=duck or human
            local focus=session.karts[1]
            local distance=math.sqrt((k.x-focus.x)^2+(k.z-focus.z)^2)
            local gain=human and .75 or math.max(0,1-distance/32)*.45
            for _,at in ipairs({.14,.76}) do
                if old<at and t>=at and gain>0 then
                    audio.play_world("pit_wrench",{owner=i,gain=gain,pitch=.45/math.max(.15,(p.duration or 3)*.13)})
                end
            end
            if old<.74 and t>=.74 and gain>0 then audio.play_world("pit_mount",{owner=i,gain=gain}) end
            state.pit_audio[i]=t
        else state.pit_audio[i]=-1 end
    end
    if state.pit_music_duck~=duck then
        state.pit_music_duck=duck;audio.music_hook("duck",{reason="pit_service",active=duck})
    end
end
return M
