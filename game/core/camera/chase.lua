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
    local forward=vmath.vector3(math.sin(state.yaw),0,math.cos(state.yaw))
    local side=vmath.vector3(math.cos(state.yaw),0,-math.sin(state.yaw))
    local origin=vmath.vector3(kart.x,state.height+1.1,kart.z)
    local frame=kart.drifting and -kart.roll*c.drift_frame*5 or 0
    local desired=origin-forward*(c.distance+math.min(kart.speed,38)*c.speed_distance)
        +vmath.vector3(0,c.height,0)+side*frame
    if not state.position then state.position=desired end
    -- Recovery/respawn teleports: tracks with large drops opt in via camera.snap_distance.
    if c.snap_distance and vmath.length(desired-state.position)>c.snap_distance then
        state.position=desired; state.height=kart.y
    end
    local position=vmath.lerp(1-math.exp(-c.follow*dt),state.position,desired)
    -- Clamp the smoothed position too: smoothing must not move back inside a wall.
    local hit=physics.raycast(origin,position,{hash("wall")})
    if hit then position=hit.position+hit.normal*.6 end
    state.position=position
    local target=origin+forward*(c.look_ahead+kart.speed*c.speed_look)+side*frame*.5
    local view=vmath.matrix4_look_at(state.position,target,vmath.vector3(0,1,0))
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
