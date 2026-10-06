local events = require "game.core.audio.events"
local controller = require "game.core.kart.controller"
local M = {}
-- Preserve the request hook; a session listener decides whether activation is legal.
function M.request(bus, kart, driver_id, world_id)
    events.emit(bus,"remix_requested",{driver_id=driver_id, world_id=world_id, groove=kart.groove})
end
function M.bind(session)
    events.on(session.bus,"remix_requested",function(data)
        local c=session.world.remix
        local k=session.karts[data.driver_id]
        if not k or not c.enabled or data.world_id~=session.world.id then return end
        if session.race.phase~="racing" or session.race.paused or session.race.drivers[data.driver_id].finished then return end
        if k.remix_time>0 or k.groove<c.cost then return end
        k.groove=k.groove-c.cost
        k.remix_time=c.duration
        events.emit(session.bus,"remix_activated",{driver_id=data.driver_id,world_id=data.world_id,duration=c.duration})
        local feedback=session.feedbacks and session.feedbacks[data.driver_id] or (data.driver_id==1 and session.feedback)
        if feedback then feedback.text,feedback.time=c.name.."!",2 end
    end)
end
function M.step(session,id,dt)
    local k,c=session.karts[id],session.world.remix
    if k.remix_time<=0 then return end
    k.remix_time=math.max(0,k.remix_time-dt)
    if k.remix_time>0 then controller.boost(k,c.strength,dt*2)
    else events.emit(session.bus,"remix_ended",{driver_id=id}) end
end
return M
