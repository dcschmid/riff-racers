-- Scene-lifecycle hooks around the existing runtime, countdown and chase camera.
local app=require "game.app.state"
local content=require "game.content.catalog"
local bridge=require "game.core.session"
local input=require "game.core.kart.input"
local chase=require "game.core.camera.chase"
local race_manager=require "game.core.race.manager"
local M={}
function M.selected() return app.launch and content.track(app.launch.track_id) end
function M.camera(self)
    local selected=M.selected();local shot=selected and selected.intro
    if not shot then return end
    local p,t=shot.position,shot.target
    local position=vmath.vector3(p[1],p[2],p[3])
    local view=vmath.matrix4_look_at(position,vmath.vector3(t[1],t[2],t[3]),vmath.vector3(0,1,0))
    go.set_position(position,"/camera");go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),"/camera")
end
function M.message(self,id,message,restart)
    if id~=hash("shell_control") then return end
    local session=bridge.current;input.clear(self.input);require("game.core.input.devices").clear()
    local command=message.command
    if command=="rewind_start" then
        require("game.main.rewind").start(self,session)
    elseif command=="rewind_stop" then
        require("game.main.rewind").stop(self,session)
    elseif command=="present" then self.reveal=true;session.shell_reveal=true
    elseif command=="start" then
          self.reveal=false;session.shell_reveal=false;require("game.main.cameras").reset(self,session);race_manager.start(session.race)
    elseif command=="pause" then session.race.paused=true;sound.pause("#music",true)
    elseif command=="resume" then session.race.paused=session.rewind_player and true or false;sound.pause("#music",false)
    elseif command=="retry" then
        self.reveal=false;self.race_options=require("game.app.race_options").runtime(false);restart(self);session=bridge.current
        session.track_name=M.selected().name;race_manager.start(session.race)
    end
end
return M
