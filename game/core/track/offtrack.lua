-- Off-track watchdog: a racer that is lost goes back to the latest recovery point of its validated gate interval.
-- It never grants checkpoint credit (runtime.respawn -> race_manager.recovery_spawn) and applies to every racer, human or
-- AI, independent of the assist settings: walls keep karts on the road, this is the fail-safe for any gap that remains.
--   off_road  seconds of continuous driving on the terrain (shoulder, infield) before the reset
--   outside   seconds beyond the barrier line (walls plus `margin` metres) before the reset
-- Airborne time (ramps, falls) pauses both timers; a short return to the road drains them.
local query=require "game.core.track.query"
local M={config={off_road=3.0,outside=1.0,margin=3.0,drain=2.0}}
function M.new() return {off=0,outside=0} end
function M.reset(state) state.off,state.outside=0,0 end
-- Returns true when the racer must be recovered now.
function M.step(state,session,id,dt)
    local kart,track,c=session.karts[id],session.track,M.config
    if not kart.grounded then return false end
    if kart.surface~="offroad" then
        state.off=math.max(0,state.off-dt*c.drain)
        state.outside=math.max(0,state.outside-dt*c.drain)
        return false
    end
    state.off=state.off+dt
    local node,_,distance=query.nearest(track,kart.x,kart.z,kart.y)
    local p=track.points[node]
    if distance>(p.width or track.width)/2+(p.shoulder or track.shoulder)+c.margin then state.outside=state.outside+dt end
    return state.off>=c.off_road or state.outside>=c.outside
end
-- True while the "BACK ON TRACK" notice is showing (a section banner must not cover it).
function M.notice(session,id) local b=session.banners[id]; return b~=nil and b.text=="BACK ON TRACK" and b.time>0 end
-- Recover through `respawn(session,id)` (runtime.respawn) and tell a human driver.
function M.recover(session,id,respawn)
    respawn(session,id,"offtrack")
    if session.participants[id].type=="human" then
        session.banners[id]={text="BACK ON TRACK",time=2.0}
        if id==1 then session.banner=session.banners[id] end
    end
end
return M
