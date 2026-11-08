-- Leaving the results reveal for the track screens. The result is already committed and saved by results_flow, so
-- navigation only points the existing selection state (world_index / track_index / track_stage) at a track and reuses
-- the normal showcase -> difficulty -> launch flow. Nothing here starts a race or touches progress.
local state=require "game.app.state"
local content=require "game.content.catalog"
local model=require "game.ui.track_select.model"
local M={}
local function indices(track)
    local wi,ti=state.world_index,state.track_index
    for i,w in ipairs(content.worlds) do if w.id==track.world_id then wi=i end end
    for i,t in ipairs(content.for_world(track.world_id)) do if t.id==track.id then ti=i end end
    return wi,ti
end
local function point_at(track)
    state.world_index,state.track_index=indices(track)
    state.track_memory=state.track_memory or {};state.track_memory[track.world_id]=state.track_index
end
M.point_at=point_at
local function reset() state.error=nil;state.tour_run=nil;state.tour_pending=nil;state.mode="solo" end
-- The existing finalized solo result points back to the same track's setup. No race starts here.
function M.difficulty(self,flow)
    local r=state.result
    local track=r and r.mode~="coop" and not r.tour and content.track(r.track_id)
    if not track then return false end
    local wi,ti=indices(track)
    if model.selected_locked({world_index=wi,track_index=ti},state.settings,content) then return false end
    reset();point_at(track);state.track_stage="track"
    flow.showcase(self,"DIFFICULTY");return true
end
-- NEXT TRACK: the track that follows the one just raced, straight into race setup (difficulty). The race never
-- starts without that confirmation. A locked or missing next track is refused with the disabled cue.
function M.next_track(self,flow)
    local cp=state.result and state.result.campaign
    local track=cp and cp.next_id and content.track(cp.next_id)
    if track then
        local wi,ti=indices(track)
        if cp.next_open and not model.selected_locked({world_index=wi,track_index=ti},state.settings,content) then
            reset();point_at(track);state.new_unlock=nil;state.track_stage="track"
            flow.showcase(self,"DIFFICULTY");return true
        end
    end
    require("game.core.audio.service").play_ui("disabled")
end
-- TRACK SELECT: the track stage of the raced track's world, on that track (a fresh unlock keeps its NEW tag).
-- CONTINUE: the world stage, where the world progress hub shows world-complete and all-gold markers.
function M.select(self,flow,stage)
    local track=state.result and content.track(state.result.track_id)
    reset()
    if track then point_at(track) end
    if stage=="world" then state.track_index=1 end
    state.track_stage=stage
    flow.showcase(self,"TRACK_SELECT")
end
return M
