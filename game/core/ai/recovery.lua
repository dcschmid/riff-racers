-- Steering/reverse stages precede the existing checkpoint-safe hard reset.
local util=require "game.core.math"
local C=require "game.content.foundation.ai"
local M={}
function M.step(ai,kart,error,distance,dt,p)
    local troubled=kart.grounded and ((math.abs(error)>1.65 and kart.speed<8) or (kart.stuck>.4 and kart.speed<2))
    ai.trouble=troubled and (ai.trouble or 0)+dt or math.max(0,(ai.trouble or 0)-dt*2)
    local recovering=ai.trouble>C.recover_turn_after or ai.reverse_until and ai.time<ai.reverse_until
    if not recovering then
        ai.recovering=false
        local forward=kart.vx*math.sin(kart.yaw)+kart.vz*math.cos(kart.yaw)
        local clear=kart.grounded and math.abs(error)<.8 and forward>6 and distance<6
        ai.recovery_clear=clear and (ai.recovery_clear or 0)+dt or 0
        if ai.recovery_clear>C.recover_turn_after then ai.recovery_elapsed=0 end
        return false
    end
    if not ai.recovering then ai.stats.recovery_events=(ai.stats.recovery_events or 0)+1 end
    ai.recovering=true
    ai.recovery_clear=0
    ai.recovery_elapsed=(ai.recovery_elapsed or 0)+dt
    ai.hard_reset_requested=ai.recovery_elapsed>C.recover_reset_after
    ai.state="RECOVER";ai.reason="correct heading and rejoin"
    ai.drift=false;ai.boost=false
    if ai.trouble>C.recover_reverse_after and not ai.reverse_until then
        ai.reverse_until=ai.time+C.recover_reverse_duration*(1.2-.2*p.recovery)
    end
    if ai.reverse_until then
        if ai.time<ai.reverse_until then ai.throttle=0;ai.brake=1;ai.steer=-util.clamp(error*2,-1,1)
        else ai.reverse_until=nil;ai.trouble=0;ai.throttle=.6;ai.brake=0 end
    else ai.throttle=.55;ai.brake=0;ai.steer=util.clamp(error*2,-1,1) end
    return true
end
return M
