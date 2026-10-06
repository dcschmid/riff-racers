local chase=require "game.core.camera.chase"
local M={}
function M.reset(self,session)
    self.camera=chase.new();self.cameras={self.camera}
    if session.mode=="coop" then
        if not self.second_camera then self.second_camera=factory.create("#camera_factory") end
        self.cameras[2]=chase.new(self.second_camera,msg.url(nil,self.second_camera,"camera"))
    end
    M.step(self,session,1/60)
end
function M.step(self,session,dt)
    for i,p in ipairs(session.humans) do chase.step(self.cameras[i],session.karts[p.entrant_id],dt,session.world.camera) end
end
function M.publish(self,session)
    msg.post("@render:","race_views",{mode=session.mode=="coop" and "COOP_SPLITSCREEN" or "SOLO",
        camera1=msg.url("/camera#camera"),camera2=session.mode=="coop" and self.cameras[2].component or nil})
end
return M
