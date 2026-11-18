local bridge=require "game.core.session"
local playback=require "game.core.rewind.playback"
local view=require "game.core.racers.view"
local cameras=require "game.main.cameras"
local M={}
function M.start(self,s)
    if s.rewind_player then return end
    s.race.paused=true
    local p=playback.new(s,s.rewind.clips)
    if not p then return end
    require("game.main.rewind_probe").start(p,s)
    s.rewind_player=p;bridge.presentation=p.scene
    require("game.core.audio.session").pause(true)
    require("game.core.audio.service").music_hook("menu",{world_id=require("game.app.state").launch.world_id,scene="rewind"})
    require("game.core.audio.service").play_ui("screen_transition")
    for _,id in ipairs(self.objects) do msg.post(msg.url(nil,id,"collision"),"disable") end
    p.audio=require("game.core.rewind.audio").new()
    require("game.core.feedback.effects").bind(self.effects,p.scene)
    require("game.render.weather_fx").reset()
    if self.marks then require("game.render.weather_marks").reset(self.marks) end
    view.reset(self.racer_view);cameras.publish(self,s)
end
function M.stop(self,s)
    if not s.rewind_player then return end
    require("game.main.rewind_probe").stop(s.rewind_player,s)
    require("game.core.rewind.audio").stop()
    s.rewind_player=nil;bridge.presentation=nil
    view.reset(self.racer_view)
    for i,k in ipairs(s.karts) do
        go.set_position(vmath.vector3(k.x,k.y,k.z),self.objects[i])
        go.set_rotation(vmath.quat_rotation_y(k.yaw),self.objects[i])
        msg.post(msg.url(nil,self.objects[i],"collision"),"enable")
    end
    require("game.core.feedback.effects").bind(self.effects,s)
    cameras.reset(self,s);cameras.publish(self,s)
end
-- NEXT HIGHLIGHT: leave the running highlight for the next one; the last one ends the edit (the flow then moves on exactly as at the natural end).
-- Only the presentation cursor moves (playback.advance, the same call the player makes when a clip ends); nothing is recorded, changed or saved.
function M.next(self,s)
    local p=s and s.rewind_player
    if not p or p.done or p.index<1 then return end
    local from=p.index
    playback.advance(p)
    require("game.main.rewind_probe").skipped(p,from)
end
function M.step(self,s,dt)
    local p=s.rewind_player
    local qa_start=p.before and socket.gettime()
    if require("game.app.state").current~="REWIND_PLAY" then
        p.scene.race.paused=true
        require("game.core.audio.service").pause_bank("race",true);return
    end
    p.scene.race.paused=false
    require("game.core.audio.service").pause_bank("race",false)
    if not playback.step(p,dt) then return end
    local scene=p.scene
    for i,k in ipairs(scene.karts) do
        go.set_position(vmath.vector3(k.x,k.y,k.z),self.objects[i])
        go.set_rotation(vmath.quat_rotation_y(k.yaw)*vmath.quat_rotation_x(k.pitch+view.pitch(self.racer_view,i))*vmath.quat_rotation_z(k.roll),self.objects[i])
    end
    require("game.core.rewind.director").step(p,dt)
    local cut=p.audio.last~=p.index
    if cut then
        require("game.core.feedback.effects").bind(self.effects,scene)
        if self.marks then require("game.render.weather_marks").reset(self.marks) end
    end
    view.step(self.racer_view,scene,dt*p.speed)
    require("game.core.rewind.audio").step(p.audio,p,dt)
    require("game.core.environment.life").step(self.life,scene,dt*p.speed)
    require("game.core.audio.presentation").step(scene)
    require("game.core.feedback.effects").step(self.effects,scene,dt*p.speed)
    if self.marks then require("game.render.weather_marks").step(self.marks,scene,scene.clock.time) end
    if qa_start then require("game.main.rewind_probe").frame(p,socket.gettime()-qa_start) end
end
return M
