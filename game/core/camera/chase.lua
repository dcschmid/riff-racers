local util=require "game.core.math"
local M = {}
local defaults={distance=7.1,speed_distance=.065,height=3.8,follow=8,
    heading_follow=5,look_ahead=4,speed_look=.10,drift_frame=.75,
    base_fov=58,speed_fov=.16,boost_fov=3,fov_follow=5,jump_follow=3,pit_fov=6}
function M.new(object,component) return {position=nil,yaw=nil,height=nil,fov=nil,object=object or "/camera",component=component or "/camera#camera"} end
function M.step(state,kart,dt,config)
    local c=config or defaults
    state.yaw=state.yaw or kart.yaw
    state.yaw=state.yaw+util.angle(kart.yaw-state.yaw)*(1-math.exp(-c.heading_follow*dt))
    state.height=state.height or kart.y
    state.height=state.height+(kart.y-state.height)*(1-math.exp(-(kart.grounded and c.follow or c.jump_follow)*dt))
    -- In numbers, with four vectors kept for the life of the camera: this runs in every frame (docs/performance.md).
    local fx,fz=math.sin(state.yaw),math.cos(state.yaw)          -- forward; the side is (fz, 0, -fx)
    local ox,oy,oz=kart.x,state.height+1.1,kart.z
    local frame=kart.drifting and -kart.roll*c.drift_frame*5 or 0
    local back=c.distance+math.min(kart.speed,38)*c.speed_distance
    local x,y,z=ox-fx*back+fz*frame,oy+c.height,oz-fz*back-fx*frame
    if not state.position then
        state.position=vmath.vector3(x,y,z)
        state.origin,state.target,state.up,state.groups=vmath.vector3(),vmath.vector3(),vmath.vector3(0,1,0),{hash("wall")}
        state.px,state.py,state.pz=x,y,z
    end
    -- Recovery/respawn teleports: tracks with large drops opt in via camera.snap_distance.
    if c.snap_distance and (x-state.px)^2+(y-state.py)^2+(z-state.pz)^2>c.snap_distance^2 then
        state.px,state.py,state.pz=x,y,z; state.height=kart.y
    end
    local t=1-math.exp(-c.follow*dt)
    local px,py,pz=state.px+(x-state.px)*t,state.py+(y-state.py)*t,state.pz+(z-state.pz)*t
    local position,origin,target=state.position,state.origin,state.target
    position.x,position.y,position.z=px,py,pz
    origin.x,origin.y,origin.z=ox,oy,oz
    -- Clamp the smoothed position too: smoothing must not move back inside a wall.
    local hit=physics.raycast(origin,position,state.groups)
    if hit then
        local p,n=hit.position,hit.normal
        px,py,pz=p.x+n.x*.6,p.y+n.y*.6,p.z+n.z*.6
        position.x,position.y,position.z=px,py,pz
    end
    state.px,state.py,state.pz=px,py,pz
    local ahead=c.look_ahead+kart.speed*c.speed_look
    target.x,target.y,target.z=ox+fx*ahead+fz*frame*.5,oy,oz+fz*ahead-fx*frame*.5
    local view=vmath.matrix4_look_at(position,target,state.up)
    go.set_position(state.position,state.object)
    go.set_rotation(vmath.quat_matrix4(vmath.inv(view)),state.object)
    local mode=require("game.core.preferences.runtime").get("gameplay.speed_effects")
    -- S5-10 (O-43): REDUCED MOTION calms the lens too: a FULL speed camera runs as LOW, the stored choice stays what the player picked (a chosen LOW or OFF is never raised).
    if mode~="OFF" and mode~="LOW" and require("game.core.environment.comfort").motion() then mode="LOW" end
    local strength=mode=="OFF" and 0 or mode=="LOW" and .5 or 1
    -- A racer standing at its bay gets the wider frame: the crew and the four wheels read in view, no cut,
    -- the same follow math (fov_follow smooths in and out; speed effects leave the pit window alone).
    local standing=kart.pit and (kart.pit.state=="PIT_STOPPED" or kart.pit.state=="PIT_SERVICING")
    local fov=c.base_fov+(standing and c.pit_fov or 0)+strength*(math.min(kart.speed,38)*c.speed_fov+(kart.boost_time>0 and c.boost_fov or 0))
    state.fov=state.fov or fov
    state.fov=state.fov+(fov-state.fov)*(1-math.exp(-c.fov_follow*dt))
    go.set(state.component,"fov",math.rad(state.fov))
end
return M
