-- Settings ("YOUR MIX"): AUDIO on the left as five equalizer-bar sliders, DRIVING (assists link, built-in deadzone) and GAME
-- (Replay Intro, an action) on the right. Left/right (or confirm) steps the focused slider by 10 %; every change is applied
-- and saved at once through the normal profile path (save_settings -> preferences.apply + save). Reached from the main menu
-- and from Pause; from Pause BACK returns to Pause (state.settings_return) and Replay Intro is unavailable.
local view=require "game.ui.common.view"
local chrome=require "game.ui.common.chrome"
local audio=require "game.ui.common.audio"
local slider=require "game.ui.common.slider"
local transition=require "game.ui.common.transition"
local state=require "game.app.state"
local content=require "game.content.catalog"
local model=require "game.ui.settings.model"
local sections=require "game.ui.settings.sections"
local M={}
local BACK={x=1116,w=120}
local function probe() return require("game.core.build_info").dev_config("racing.menu_probe","0")=="1" end
local function back_command() return state.settings_return=="PAUSE" and "settings_back" or "main_menu" end
function M.enter(self)
    local paused=state.pause_ui
    local launch=state.launch or {}
    local world=paused and launch.world_id and content.world(launch.world_id) or nil
    local track=paused and launch.track_id and content.track(launch.track_id) or nil
    chrome.begin(self,{accent=paused and chrome.world_accent(world) or view.accent,opacity=paused and .8 or .94,
        tint=world and (world.menu_background or world.config.environment.sky),kicker="YOUR MIX",title="SETTINGS",
        context=model.context(paused,track and track.name)})
    local body=chrome.layer(self,"body",{dx=transition.OFFSET.x,dy=transition.OFFSET.y})
    local panel=chrome.layer(self,"panel",{delay=transition.PANEL_DELAY,dx=transition.PANEL_DX})
    self.into=body.node
    self.sliders=sections.audio(self)
    self.into=panel.node
    sections.right(self,paused,launch.locked)
    self.into=body.node
    view.button(self,BACK.x,chrome.bar_y,BACK.w,"BACK",back_command(),{size=24,pad=22,nudge=false})
    if require("game.core.launcher").available() then
        view.button(self,644,202,568,"CHECK FOR UPDATES","check_updates",{h=44,size=20,pad=24,marker=false})
        view.text(self,644,166,require("game.core.build_info").label().." / "..require("game.core.build_info").channel(),14,view.muted)
    end
    if state.error then view.text(self,70,160,state.error,16,self.accent) end
    self.into=nil
    chrome.finish(self,nil,function(v) M.help_words(v) end)
    M.help_words(self)
end
-- Slider rows say ADJUST; the other buttons keep the widget's default MOVE / CONFIRM / BACK words.
function M.help_words(self)
    local on_slider=self.focus<=model.COUNT
    if on_slider~=self.words_slider then self.words_slider=on_slider;self.help.mode(on_slider and model.SLIDER_HELP or nil) end
end
function M.update(self,dt)
    chrome.update(self,dt)
    for i,s in ipairs(self.sliders) do slider.update(s,self.time,self.buttons[i].k,self.accent) end
    M.help_words(self)
end
local function step(self,index,dir)
    local row=model.SLIDERS[index]
    local value,changed=model.step(state.settings[row.id],dir)
    local s=self.sliders[index]
    if not changed then audio.play("disabled");slider.blocked(s,self.time);return end
    state.settings[row.id]=value
    -- The click is played by the preview command AFTER the new gain is applied, so Master / UI previews are heard at the new level.
    view.send("save_settings",true)
    view.send("audio_preview:"..row.id..":"..(dir>0 and "up" or "down"),true)
    slider.set(s,value,self.time,dir)
    if probe() then print(string.format("SHELL_VOLUME %s %.1f",row.id,value)) end
end
function M.action(self,name,action)
    if view.move(self,name) then return end
    local on_slider=self.focus<=model.COUNT
    if name=="confirm" and action.x then
        local command=view.hit(self,action.x,action.y)
        if not command then return end
        if self.focus>model.COUNT then view.send(command);return end
    end
    if name=="left" or name=="right" or (name=="confirm" and on_slider) then
        if on_slider then step(self,self.focus,name=="left" and -1 or 1) end
    elseif name=="confirm" then
        local command,why=view.target(self,action)
        if why=="disabled" then audio.play("disabled") else view.send(command) end
    elseif name=="back" then view.send(back_command()) end
end
return M
