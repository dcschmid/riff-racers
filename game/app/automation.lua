-- Local development observation only. Read the existing shell/session, never own gameplay state.
local build=require "game.core.build_info"
local M={}
function M.snapshot(controller)
    local state=require "game.app.state"
    local content=require "game.content.catalog"
    local tracks=content.for_world(content.worlds[state.world_index].id)
    local track=tracks[state.track_index]
    local session=require("game.core.session").current
    local loaded=controller.loader and controller.loader.loaded
    return {screen=state.current,scene=loaded and loaded.kind or "none",scene_ready=state.scene_ready,
        track=track and track.id,track_stage=state.track_stage,difficulty=state.settings and state.settings.difficulty,
        revision=state.revision,phase=session and session.race.phase or "none",
        solo_selection="Not available: Solo uses the default driver and kart"}
end
function M.new()
    local api=rawget(_G,"automation_bridge")
    if not api or not build.is_development() or build.dev_config("racing.automation","1")~="1" then return nil end
    local ok,err=pcall(api.describe,"state","riff_racers.app",{description="Read-only live shell screen, loaded scene, selected track/difficulty and race phase. No profile data."})
    if not ok then print("AUTOMATION_ERROR shell registration: "..tostring(err));return nil end
    return {api=api,next_publish=0}
end
function M.update(a,controller,dt)
    if a.dead then return end
    a.next_publish=a.next_publish-dt
    if a.next_publish>0 then return end
    a.next_publish=.1
    local ok,err=pcall(function() a.api.publish("riff_racers.app",M.snapshot(controller)) end)
    if not ok then a.dead=true;print("AUTOMATION_ERROR shell channel off: "..tostring(err)) end
end
return M
