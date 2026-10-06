-- Web audio starts on a browser user gesture; desktop keeps immediate startup.
local music=require "game.core.audio.music"
local content=require "game.content.catalog"
local M={}
local function start(self)
    self.audio_ready=true
    if self.music_enabled then
        music.init("app:/app#",content.worlds[1].id)
        if html5 then music.play_menu_music(content.worlds[1].id) end
    end
    if self.intro_pulse_pending then sound.play("#pulse");self.intro_pulse_pending=nil end
end
function M.init(self,enabled)
    self.music_enabled=enabled
    if html5 and html5.set_interaction_listener then
        html5.set_interaction_listener(function(instance)
            html5.set_interaction_listener(nil);start(instance)
        end)
    else start(self) end
end
function M.pulse(self)
    if self.audio_ready then sound.play("#pulse") else self.intro_pulse_pending=true end
end
function M.final()
    if html5 and html5.set_interaction_listener then html5.set_interaction_listener(nil) end
end
return M
