-- Selectors use the shared soundtrack hook boundary; filenames remain content data.
local audio=require "game.core.audio.service"
local M={listeners={}}
function M.on_world_highlighted(world)
    audio.music_hook("world_preview",{world=world,asset=world.preview_music})
    if M.listeners.world then M.listeners.world(world,world.preview_music) end
end
function M.on_track_highlighted(track)
    audio.music_hook("world_preview",{track=track,asset=track.preview_music})
    if M.listeners.track then M.listeners.track(track,track.preview_music) end
end
function M.stop_preview() audio.music_hook("stop_preview");if M.listeners.stop then M.listeners.stop() end end
function M.cue() audio.play_ui("navigate") end
function M.play(id) audio.play_ui(id) end
return M
