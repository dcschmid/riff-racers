-- Reuse the native pause chrome; a completed race exposes replay actions instead of race restart/quit copy.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local buttons=require "game.ui.common.buttons"
local audio=require "game.ui.common.audio"
local state=require "game.app.state"
local content=require "game.content.catalog"
local core=require "game.ui.common.tokens"
local M={}
local ITEMS={{"RESUME","resume"},{"SETTINGS","pause_settings"},{"END HIGHLIGHTS","rewind_skip"},{"CONTROLS","help"}}
function M.enter(self)
    self.core_style=true
    local launch=state.launch or {};local track=content.track(launch.track_id)
    local world=content.world(launch.world_id) or content.worlds[state.world_index]
    local theme=require("game.ui.common.theme").resolve(world,track and track.overlay and track.overlay.environment,self.theme_definitions)
    chrome.begin(self,{theme=theme,accent=core.action.primary,scrim={tint=theme.background,dim=.26,ramp=.72},kicker="RIFF REWIND",title="REPLAY PAUSED"})
    if state.pause_focus then self.focus=state.pause_focus;state.pause_focus=nil end
    self.into=chrome.layer(self,"body",{dx=26}).node
    for i,item in ipairs(ITEMS) do buttons.build(self,70,488-(i-1)*64,440,item[1],item[2],{size=26,primary=i==1}) end
    self.into=nil
    view.text(self,816,480,track and string.upper(track.name) or "RACE HIGHLIGHTS",26,view.accent)
    view.text(self,816,434,"The race result is final.",22,view.white)
    view.text(self,816,398,"Your encore is on hold.",22,view.muted)
    chrome.finish(self,require("game.ui.pause.model").HELP)
    if require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" then
        print("SHELL_PAUSE_ACTIONS resume|pause_settings|rewind_skip|help")
    end
end
function M.update(self,dt)
    local _,leave=chrome.update(self,dt)
    local c=self.carry
    if c.leave_at and leave>=1 and not c.sent then c.sent=true;view.send("resume",true) end
end
function M.action(self,name,action)
    local c=self.carry;if c.leave_at then return end
    if view.move(self,name) then return end
    local command=(name=="back" or name=="resume") and "resume" or name=="confirm" and view.target(self,action)
    if command=="resume" then c.leave_at=self.time;audio.play("back")
    elseif command then
        if command=="help" or command=="pause_settings" then state.pause_focus=self.focus end
        view.send(command)
    end
end
return M
