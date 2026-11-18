-- Scene-lifecycle hooks around the existing runtime, countdown and chase camera.
local app=require "game.app.state"
local content=require "game.content.catalog"
local bridge=require "game.core.session"
local input=require "game.core.kart.input"
local chase=require "game.core.camera.chase"
local race_manager=require "game.core.race.manager"
local M={}
function M.selected() return app.launch and content.track(app.launch.track_id) end
-- The grid waits for the person when the forecast asks for a weather call (pit/choice.lua hold_seconds; core/race/manager.lua hold): set before the opening
-- plays or the countdown would start. Development: racing.grid_hold=0 keeps the old automatic start (the shell probes that do not look at the grid use it).
local function grid_hold(session)
    if require("game.core.build_info").dev_config("racing.grid_hold","1")=="0" or session.race.phase~="ready" then return end
    local seconds=require("game.core.pit.choice").hold_seconds(session)
    if seconds then session.race.hold,session.race.hold_total=seconds,seconds end
end
function M.camera(self)
    local selected=M.selected();local shot=selected and selected.intro
    if not shot then return end
    local p,t=shot.position,shot.target
    local position=vmath.vector3(p[1],p[2],p[3])
    local view=vmath.matrix4_look_at(position,vmath.vector3(t[1],t[2],t[3]),vmath.vector3(0,1,0))
    go.set_position(position,"/camera");go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),"/camera")
end
function M.step(self,session)
    local intro=session.intro
    require("game.main.intro_probe").step(session)
    if not intro or not intro.finished or intro.released then return end
    intro.released=true
    if intro.ducked then require("game.core.audio.service").music_hook("duck",{seconds=-1}) end
    self.reveal=false;session.shell_reveal=false
    input.clear(self.input,true);require("game.core.input.devices").clear()
    require("game.main.cameras").reset(self,session)
    require("game.main.cameras").publish(self,session)
    msg.post("app:/app#controller","race_intro_done",{seen=intro.seen})
end
function M.message(self,id,message,restart)
    if id~=hash("shell_control") then return end
    local session=bridge.current;input.clear(self.input);require("game.core.input.devices").clear()
    local command=message.command
    if command=="rewind_start" then
        require("game.main.rewind").start(self,session)
    elseif command=="rewind_stop" then
        require("game.main.rewind").stop(self,session)
    elseif command=="rewind_next" then
        require("game.main.rewind").next(self,session)
    elseif command=="present" then
        grid_hold(session)
        if session.intro and not session.intro.finished then
            self.reveal=true;session.shell_reveal=true;session.intro.active=true;require("game.main.cameras").publish(self,session)
        else
            self.reveal=false;session.shell_reveal=false;race_manager.start(session.race)
            msg.post("app:/app#controller","race_intro_done",{seen=false})
        end
    elseif command=="start" then
          if session.intro then race_manager.skip_intro(session.race);M.step(self,session)
          else
              self.reveal=false;session.shell_reveal=false;require("game.main.cameras").reset(self,session);race_manager.start(session.race)
              msg.post("app:/app#controller","race_intro_done",{seen=false})
          end
    elseif command=="release_grid" then
        race_manager.release(session.race)        -- false when nothing waits (a second press, a click after the countdown began)
    elseif command=="pause" then session.race.paused=true;sound.pause("#music",true)
    elseif command=="resume" then session.race.paused=session.rewind_player and true or false;sound.pause("#music",false)
    elseif command=="retry" then
        self.reveal=false;self.race_options=require("game.app.race_options").runtime(false);restart(self);session=bridge.current
        session.track_name=M.selected().name
        grid_hold(session)
        if session.intro then self.reveal=true;session.shell_reveal=true;session.intro.active=true;require("game.main.cameras").publish(self,session)
        else
            race_manager.start(session.race)
            msg.post("app:/app#controller","race_intro_done",{seen=false})
        end
    end
end
return M
