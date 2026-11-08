-- Copies of existing runtime data for the development channel. No queries mutate a session.
local M={}
function M.vehicle(k)
    return {position={x=k.x,y=k.y,z=k.z},rotation={yaw=k.yaw,pitch=k.pitch,roll=k.roll},
        throttle=k.throttle,brake=k.brake,steer=k.visual_steer,grip_scale=k.grip_scale,
        pit_state=k.pit and k.pit.state or "Not available",collision="Not available",
        tyre_condition=k.tyres and k.tyres.condition,compound=k.tyres and k.tyres.compound}
end
function M.weather(session)
    local w=session.weather
    if not w then return {available=false} end
    local g=w.gameplay
    return {available=true,enabled=w.enabled,state=w.current_state,scenario=w.scenario,seed=w.seed,
        wetness=w.road_wetness,snow=w.snow_amount,packed=w.snow_packed,
        grip=g and g.grip,brake=g and g.brake,traction=g and g.traction}
end
return M
