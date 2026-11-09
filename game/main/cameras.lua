local chase=require "game.core.camera.chase"
local query=require "game.core.track.query"
local devcap=require "game.main.devcap"
local M={}
function M.reset(self,session)
    self.camera=chase.new();self.cameras={self.camera}
    if session.mode=="coop" then
        if not self.second_camera then self.second_camera=factory.create("#camera_factory") end
        self.cameras[2]=chase.new(self.second_camera,msg.url(nil,self.second_camera,"camera"))
    end
    devcap.attach(self,session)
    M.step(self,session,1/60)
end
-- The race opening: the presenter owns the frame while it lives (game.core.race.intro). The eye is kept
-- above the road and behind the first wall between the look target and the camera, the same rule the
-- chase rig plays by, so no shot can dive through a stand or the deck. On release the chase rig takes
-- over from behind the player, where the final pose already sits.
function M.step(self,session,dt)
    if devcap.step(self,session,dt) then return end
    local intro=session.intro
    if intro and not intro.released and session.shell_reveal then
        local pose=intro.out
        local focus=vmath.vector3(pose.tx,pose.ty,pose.tz)
        local eye=vmath.vector3(pose.x,pose.y,pose.z)
        local hit=physics.raycast(focus,eye,{hash("wall")})
        if hit then eye=hit.position+hit.normal*.6 end
        local node,along=query.nearest(session.track,eye.x,eye.z)
        local floor=query.height(session.track,node,along)+2.2
        if eye.y<floor then eye.y=floor end
        local view=vmath.matrix4_look_at(eye,vmath.vector3(pose.tx,pose.ty,pose.tz),vmath.vector3(0,1,0))
        go.set("/camera#camera","fov",math.rad(pose.fov))
        go.set_position(eye,"/camera")
        go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),"/camera")
        return
    end
    for i,p in ipairs(session.humans) do chase.step(self.cameras[i],session.karts[p.entrant_id],dt,session.world.camera) end
end
function M.publish(self,session)
    msg.post("@render:","race_views",{mode=session.mode=="coop" and not session.rewind_player and not session.shell_reveal and "COOP_SPLITSCREEN" or "SOLO",
        camera1=msg.url("/camera#camera"),camera2=session.mode=="coop" and self.cameras[2].component or nil})
end
return M
