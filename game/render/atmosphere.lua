-- Reused vectors, shared per race/view. No material-instance writes or render targets.
local quality=require "game.render.quality"
local M={}
local preferences=require "game.core.preferences.runtime"
local settings=require("game.content.foundation.weather").atmosphere
function M.new()
    local safe=settings.safety
    local s={gain=tonumber(require("game.core.build_info").dev_config("racing.fog_scale","1")) or 1,fog=vmath.vector4(0,100,300,0),color=vmath.vector4(0,0,0,0),height=vmath.vector4(0,0,0,0),
        safety=vmath.vector4(safe.near_clear,safe.maximum_speed*safe.reaction_seconds+safe.camera_allowance,safe.local_cap,1-safe.minimum_contrast),
        zones={},shape={}}
    for i=1,4 do s.zones[i]=vmath.vector4(0,0,0,1);s.shape[i]=vmath.vector4(1,0,settings.bank_extinction,0) end
    return s
end
function M.sample(s,session)
    local w=session and session.weather
    local a=w and w.enabled and w.atmosphere
    local q=quality.current()
    local tier=q.fog_detail or 1
    local gain=preferences.get("accessibility.reduced_fog") and .45 or 1
    gain=gain*s.gain
    gain=math.max(0,math.min(1,gain)) -- presentation only; no timeline or gameplay mutation
    if a then
        s.fog.x,s.fog.y,s.fog.z,s.fog.w=a.fog_density*gain,a.fog_start_distance,a.fog_end_distance,a.haze_amount*gain
        s.color.x,s.color.y,s.color.z,s.color.w=a.fog_color[1],a.fog_color[2],a.fog_color[3],1
        s.height.x,s.height.y,s.height.z,s.height.w=a.fog_height,a.fog_height_falloff,a.ground_fog_amount*gain,tier
    else s.fog.x,s.fog.w,s.height.z,s.height.w=0,0,0,0 end
    for i=1,4 do
        local zone=a and a.zones[i]
        local z,h=s.zones[i],s.shape[i]
        h.y=0
        if zone and tier>0 then
            local drift=math.sin(a.elapsed*.035+i*1.7)*zone.drift*math.min(1,.2+a.wind_strength*.2)
            z.x,z.y,z.z,z.w=zone.x+a.wind_x*drift,zone.y,zone.z+a.wind_z*drift,zone.radius
            h.x,h.y=zone.height,a.ground_fog_amount*gain
        end
    end
end
function M.apply(s,c,camera)
    c.atm_camera=camera
    c.atm_fog=s.fog;c.atm_color=s.color;c.atm_height=s.height
    c.atm_safety=s.safety
    c.atm_zone=s.zones;c.atm_shape=s.shape
end
return M
