-- Predictable track gimmicks driven only by the race clock: timed hazards and pulse boost lanes.
-- Phase functions are pure so visuals (environment/life.lua) and logic share one timeline.
-- Hazards never fill the road: a free lane stays open, and missing a pulse lane costs nothing.
-- A hazard `kind` only changes its footprint and visuals: piston (default), gate and doom slide in from
-- the wall as it extends; press drops a fixed footprint onto the road once it is nearly down.
local controller=require "game.core.kart.controller"
local events=require "game.core.audio.events"
local tuning=require "game.core.kart.tuning"
local landings=require "game.core.track.landings"
local M={}
local function smooth(f) return f*f*(3-2*f) end
-- Piston cycle: idle -> telegraph (lamp + slow creep) -> fast strike -> hold -> retract.
-- Returns extension 0..1 of the full reach and whether the warning lamp is lit.
function M.piston(h,t)
    local creep=(h.creep or 0)/h.reach
    local idle=h.period-h.telegraph-h.strike-h.extended-h.retract
    local u=(t-(h.offset or 0))%h.period
    if u<idle then return 0,false end
    u=u-idle
    if u<h.telegraph then return creep*(u/h.telegraph),true end
    u=u-h.telegraph
    if u<h.strike then return creep+(1-creep)*smooth(u/h.strike),false end
    u=u-h.strike
    if u<h.extended then return 1,false end
    u=u-h.extended
    return smooth(1-u/h.retract),false
end
-- How far (metres from the wall) a hazard's solid reaches at time t; 0 while it is harmless.
function M.extent(h,t)
    local e=M.piston(h,t)
    if h.kind=="press" then return e>=(h.solid or .7) and h.reach or 0 end
    return e>(h.creep or 0)/h.reach+.02 and e*h.reach or 0
end
function M.lane_active(lane,beat)
    return (beat/lane.period+lane.phase)%1<lane.duty
end
local function beat(session) return session.clock.time*session.world.music.bpm/60 end
-- Solid ram: resolve overlap along the shallower axis, capped per tick (no violent knockback).
function M.collide(session,id)
    local k,track=session.karts[id],session.track
    local t=session.clock.time
    for _,h in ipairs(track.timed_hazards or {}) do
        local reach=M.extent(h,t)
        if reach>0 then
            local p=track.points[h.node]
            local forward,lateral=landings.frame(track,h.node,k.x,k.z)
            local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25
            local front=wall-reach
            local r=tuning.radius
            local across=h.side*lateral+r-front
            local along=h.length/2+r-math.abs(forward)
            if across>0 and along>0 and h.side*lateral<wall+r then
                local nx,nz,depth
                if along<across then
                    local sign=forward>=0 and 1 or -1
                    nx,nz,depth=sign*math.sin(p.yaw),sign*math.cos(p.yaw),along
                else
                    nx,nz,depth=-h.side*math.cos(p.yaw),h.side*math.sin(p.yaw),across
                end
                controller.contact(k,nx,nz,math.min(depth,.35),tuning)
                local hit=session.hazard_hits[id]
                if not hit[h.id] then
                    hit[h.id]=true
                    events.emit(session.bus,"hazard_hit",{driver_id=id,hazard_id=h.id})
                end
            else session.hazard_hits[id][h.id]=nil end
        else session.hazard_hits[id][h.id]=nil end
    end
end
-- Alternating boost lanes: entering an active lane boosts once per activation.
function M.lanes(session,id)
    local k,track=session.karts[id],session.track
    local cool=session.lane_cooldowns[id]
    local b=beat(session)
    for _,lane in ipairs(track.pulse_lanes or {}) do
        local forward,side=landings.frame(track,lane.node,k.x,k.z)
        local inside=k.grounded and math.abs(forward)<=lane.length/2 and math.abs(side-lane.offset)<=lane.width/2
        local active=M.lane_active(lane,b)
        if inside and active and not cool[lane.id] then
            controller.boost(k,lane.strength,lane.duration)
            events.emit(session.bus,"boost_lane",{driver_id=id,lane_id=lane.id})
            cool[lane.id]=true
        elseif not (inside and active) then cool[lane.id]=nil end
    end
end
return M
