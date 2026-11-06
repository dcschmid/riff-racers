-- Read-only derivations from the live race session for the HUD. Pure Lua: nothing here mutates gameplay
-- state or duplicates race rules; it only turns existing fields (race.drivers, karts, track) into display values.
local util=require "game.core.math"
local M={}
-- A player's displayed race time stops at their finish, even while other entrants are still racing.
function M.race_time(race,driver) return driver.finished and driver.finish_time or race.elapsed end
-- The same signed bearing is used by solo arrows and the compact co-op text.
function M.direction_label(angle)
    return angle>.3 and "< LEFT" or angle<-.3 and "RIGHT >" or "AHEAD"
end
local SUFFIX={"ST","ND","RD"}
function M.ordinal(n)
    n=math.floor(n or 1)
    local tens=n%100
    if tens>=11 and tens<=13 then return "TH" end
    return SUFFIX[n%10] or "TH"
end
-- "m:ss" and ".cc" apart so the decimal point stays fixed while digits change. Floors to centiseconds
-- ("%05.2f" would round 59.996 up to 60.00).
function M.clock_parts(seconds)
    local cs=math.floor(math.max(0,tonumber(seconds) or 0)*100+1e-6)
    local minutes=math.floor(cs/6000)
    local rest=cs-minutes*6000
    local whole=math.floor(rest/100)
    return string.format("%d:%02d",minutes,whole),string.format(".%02d",rest-whole*100)
end
function M.clock(seconds)
    local whole,frac=M.clock_parts(seconds)
    return whole..frac
end
-- Signed lap delta text such as "-0.52" / "+1.10"; nil without a reference.
function M.delta(seconds,reference)
    if not seconds or not reference then return nil end
    local d=math.floor(math.abs(seconds-reference)*100+.5)/100
    return string.format("%s%.2f",seconds<reference and "-" or "+",d)
end
-- Current lap (clamped once the race is done), lap count and whether this is the last lap.
function M.lap_state(d,track)
    local laps=track.laps
    return math.min(d.laps+1,laps),laps,(d.laps==laps-1 and not d.finished)
end
-- Driver ids at position-1 and position+1 (nil at the ends of the field).
function M.neighbors(race,id)
    local me=race.drivers[id]
    if not me then return nil,nil end
    local ahead,behind
    for i,d in ipairs(race.drivers) do
        if d.position==me.position-1 then ahead=i elseif d.position==me.position+1 then behind=i end
    end
    return ahead,behind
end
-- Distance from the finish gate to every gate along the lap, cached per track table.
local cache=setmetatable({},{__mode="k"})
function M.gate_distances(track)
    local g=cache[track]
    if g and g.length==track.length then return g end
    local gates,points,length=track.checkpoints,track.points,track.length
    g={length=length}
    local origin=points[gates[1].node].distance
    for k,gate in ipairs(gates) do g[k]=(points[gate.node].distance-origin)%length end
    cache[track]=g
    return g
end
-- Continuous distance travelled in metres, built from the race manager's own gate state: whole laps, the
-- last gate passed and the interpolated fraction toward the next one (only while its progress is valid).
function M.meters(track,d)
    local g=M.gate_distances(track)
    local length=track.length
    local span=(g[d.next_gate]-g[d.last_gate])%length
    if span<=0 then span=length end
    local frac=util.clamp((d.progress or d.passed)-d.passed,0,1)
    return d.laps*length+g[d.last_gate]+frac*span
end
-- Signed metres to another driver (positive = ahead of `mine`) and an approximate gap in seconds.
function M.gap(track,mine,other,k_mine,k_other)
    local dm=M.meters(track,other)-M.meters(track,mine)
    local chaser=dm>0 and k_mine or k_other
    return dm,math.abs(dm)/math.max(chaser and chaser.speed or 0,8)
end
function M.round_distance(m)
    local step=m<100 and 5 or 10
    return math.floor(m/step+.5)*step
end
-- Bearing to the next checkpoint relative to the kart nose (positive = target to the left; +steer turns left),
-- straight-line metres and the along-track distance when the driver is inside the validated gate interval.
function M.guidance(session,id)
    local track,d,k=session.track,session.race.drivers[id],session.karts[id]
    local p=track.points[track.checkpoints[d.next_gate].node]
    local dx,dz=p.x-k.x,p.z-k.z
    local straight=math.sqrt(dx*dx+dz*dz)
    local meters=straight
    if d.valid_progress and d.node then
        local along=(p.distance-track.points[d.node].distance)%track.length
        meters=math.max(straight,along)
    end
    return util.angle(util.atan2(dx,dz)-k.yaw),math.min(meters,track.length)
end
-- Same forward-velocity test the scoring module uses to validate progress (score.lua), on the cached nearest node.
function M.wrong_way_raw(session,id)
    local race,d,k=session.race,session.race.drivers[id],session.karts[id]
    if not d or not k or d.finished or race.phase~="racing" or race.paused then return false end
    if not k.grounded or k.speed<4 or not d.node then return false end
    local route=session.routes and session.routes[id]
    if route and route.active then return false end
    local p=session.track.points[d.node]
    if not p or not p.yaw then return false end
    local forward=k.vx*math.sin(p.yaw)+k.vz*math.cos(p.yaw)
    return forward<-.3*k.speed and forward<-1.5
end
return M
