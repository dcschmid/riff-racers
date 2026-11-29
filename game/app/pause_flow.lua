-- Pause stack: Pause, Controls, Settings and Driving Assists opened from Pause. While `state.pause_ui` is set the race
-- stays frozen (flow.pause did that once), the race audio stays paused, the HUD stays hidden, menu music is not
-- restarted and only the pause owner's device may navigate. Entering any screen outside the stack clears it
-- (flow.enter), so the flag can never go stale. Only flow.resume leaves towards the race.
local state=require "game.app.state"
local M={STACK={PAUSE=true,HELP=true,SETTINGS=true,ASSISTS=true,RECONNECT=true},preview_gap=.12}
function M.keeps(pause_ui,name) return pause_ui==true and M.STACK[name]==true end
-- Clears everything the stack owns; the pause owner goes with it so a later focus-loss pause is not gated to it.
function M.clear(self)
    state.pause_ui=false;state.settings_return=nil;state.pause_focus=nil;self.pause_owner=nil
end
-- Which existing sound answers a volume change. SFX plays the `#cue` component (group sfx), Music plays `#pulse` (group
-- music) while a race is paused, since no menu music runs then. Everything else gets the navigate click: it is the real
-- preview for Master and UI, and plain tactile feedback for Ambience (no menu sound exists) and for Music in the menus
-- (the running menu music is the real preview).
function M.preview_for(category,pause_ui)
    if category=="sfx" then return "cue" end
    if category=="music" and pause_ui then return "pulse" end
    return "navigate"
end
local function preview(self,category,direction)
    local now=socket.gettime()
    if self.preview_at and now-self.preview_at<M.preview_gap then return end
    local which=M.preview_for(category,state.pause_ui)
    if not which then return end
    self.preview_at=now
    local audio=require "game.core.audio.service"
    if which=="navigate" then audio.play_ui("navigate",{pitch=direction=="down" and .9 or 1.12,exact=true})        -- (S4-32) the click is the preview of the level: the sound governor leaves it as it is
    elseif which=="pulse" then sound.play("#pulse")
    elseif which=="cue" and audio.volumes.sfx>0 and audio.apply_group("sfx") then sound.play("#cue") end
end
-- Returns true when the command belongs to the pause stack.
function M.command(self,command,flow)
    if command=="pause_settings" then
        if state.pause_ui then state.settings_return="PAUSE";flow.enter(self,"SETTINGS") end
    elseif command=="settings_back" then
        state.settings_return=nil
        if state.pause_ui then flow.enter(self,"PAUSE") else flow.command(self,"main_menu") end
    else
        local category,direction=tostring(command):match("^audio_preview:(%a+):(%a+)$")
        if not category then return false end
        preview(self,category,direction)
    end
    return true
end
return M
