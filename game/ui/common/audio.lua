-- Selectors use the shared soundtrack hook boundary; filenames remain content data.
local audio=require "game.core.audio.service"
local M={listeners={}}
local context
-- Foreground shell context contains data only. Race/Boot clear it; no UI view or session is retained.
function M.set_theme(theme)
    context=theme
    if require("game.core.build_info").dev_config("racing.ui_feedback_probe","0")=="1" then
        print("UI_AUDIO_CONTEXT "..json.encode({theme=theme and theme.id or "default",queued=#audio.queue}))
    end
end
function M.on_world_highlighted(world)
    audio.music_hook("world_preview",{world=world,asset=world.preview_music})
    if M.listeners.world then M.listeners.world(world,world.preview_music) end
end
function M.on_track_highlighted(track)
    audio.music_hook("world_preview",{track=track,asset=track.preview_music})
    if M.listeners.track then M.listeners.track(track,track.preview_music) end
end
function M.stop_preview() audio.music_hook("stop_preview");if M.listeners.stop then M.listeners.stop() end end
function M.play(id)
    local options=context and context.ui_cues and context.ui_cues[id]
    local h=audio.play_ui(id,options)
    if require("game.core.build_info").dev_config("racing.ui_feedback_probe","0")=="1" then
        print("UI_FEEDBACK "..json.encode({id=id,theme=context and context.id or "default",played=h~=nil,
            bank=h and h.bank,category=h and h.category,pitch=h and h.pitch,gain=h and h.gain,ui_volume=audio.volumes.ui}))
    end
    return h
end
function M.cue() return M.play("navigate") end
return M
