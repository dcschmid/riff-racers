local data=require "game.content.racers"
local M={data=data}
function M.resolve(entry)
    local driver,kart=data.drivers[entry.driver],data.karts[entry.kart]
    assert(driver and kart,"Unknown race entry driver/kart")
    return driver,kart
end
function M.profile(entry,base,world)
    local _,kart=M.resolve(entry)
    local h=kart.handling; local t={}; local w={}
    for k,v in pairs(base) do t[k]=v end
    for k,v in pairs(world) do w[k]=v end
    t.acceleration=t.acceleration*h.acceleration
    t.steering_strength=t.steering_strength*h.steering
    t.drift_charge_rate=t.drift_charge_rate*h.drift
    t.drift_boost_duration=t.drift_boost_duration*h.boost_retention
    w.speed_multiplier=(w.speed_multiplier or 1)*h.speed
    w.grip_multiplier=(w.grip_multiplier or 1)*h.grip
    return {tuning=t,handling=w,weight=h.weight}
end
return M
