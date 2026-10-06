-- Development-only controls; input bindings are inert in release and without explicit opt-in.
local music=require "game.core.audio.music"
local state=require "game.app.state"
local content=require "game.content.catalog"
local M={}
function M.enabled()
    return require("game.core.build_info").dev_config("racing.music_debug","0")=="1"
end
function M.input(id,action)
    if not action.pressed or not M.enabled() or not music.state then return false end
    local track=content.for_world(content.worlds[state.world_index].id)[state.track_index]
    if id==hash("music_next") then
        if music.mode=="race" then music.enter_final_lap() else music.finish_race() end
    elseif id==hash("music_restart") then music.restart_music()
    elseif id==hash("music_final") then music.enter_final_lap()
    elseif id==hash("music_preview") then music.play_track_preview(track.id)
    elseif id==hash("music_mute") then music.muted=not music.muted
    else return false end
    local d=music.debug();print(string.format("MUSIC_DEBUG cue=%s time=%.2f banks=%d",d.cue,d.time,d.resident_banks))
    return true
end
return M
