-- Wheel and drift spray: a small pool of particle emitters that follows the karts nearest to the player while the road is wet
-- (or snowy). Visual only: it reads the shared weather state and the karts, and changes nothing in the simulation.
--   spray = road wetness x speed, stronger in a drift or a slide, nothing in the air and nothing on a dry road.
-- Cost is bounded by construction: SLOTS emitters (of the 64 the engine plays at once; environment/fx.lua keeps them free), one particle
-- effect each, only for karts within RANGE of a human kart, nearest first; every slot is stopped while its kart is dry, slow or far.
local quality=require "game.render.quality"
local M={SLOTS=require("game.core.environment.fx").SPRAY_SLOTS}
local RANGE=70
local LEAVE=85                         -- a kart keeps its slot until it is this far away (no churn at the edge of the range)
local MIN_POWER,STOP_POWER=.07,.03
local WATER=vmath.vector4(.80,.88,.98,1)
local SLUSH=vmath.vector4(.94,.97,1,1)
local function clamp(v,low,high) return v<low and low or v>high and high or v end
function M.new()
    local state={slots={},kinds={},clock=0}
    for i=1,M.SLOTS do
        local id=factory.create("#fx_spray",vmath.vector3(0,-100,0))
        local url=msg.url(nil,id,"fx")
        particlefx.stop(url)
        state.slots[i]={id=id,url=url,kart=nil,playing=false,alpha=0,pos=vmath.vector3(0,-100,0),tint=vmath.vector4(1,1,1,0),slush=false}
    end
    return state
end
local function stop(slot,clear)
    if slot.playing then slot.playing=false;particlefx.stop(slot.url,{clear=clear==true}) end
    slot.kart=nil;slot.alpha=0
end
function M.reset(state)
    for _,slot in ipairs(state.slots) do stop(slot,true);slot.pos.y=-100;go.set_position(slot.pos,slot.id) end
end
-- How hard a kart throws spray this frame, 0..1: the road's wetness, the kart's speed, a drift or a slide on top.
local function power(k,w)
    if not k.grounded or k.surface=="offroad" then return 0 end
    local speed=clamp((k.speed-3)/18,0,1)
    if speed<=0 then return 0 end
    local slide=0
    if k.speed>4 then
        local sx,sz=math.sin(k.yaw),math.cos(k.yaw)
        slide=clamp(math.abs(k.vx*sz-k.vz*sx)/k.speed*5,0,1)
    end
    return clamp(w.spray_intensity*speed^1.1*(1+.45*(k.drifting and 1 or 0)+.4*slide),0,1)
end
local function by_distance(a,b) return a.distance<b.distance end
-- Eligible karts, nearest to a human kart first: {index, power, distance squared}; no table is kept between frames.
local function nearest(state,session)
    local list=state.list or {};state.list=list
    local n=0
    local w=session.weather
    local humans=session.humans or {}
    local focus=state.focus or {};state.focus=focus
    local count=0
    for _,h in pairs(humans) do count=count+1;focus[count]=session.karts[h.entrant_id or 1] end
    if count==0 then count=1;focus[1]=session.karts[1] end
    for i,k in ipairs(session.karts) do
        local p=power(k,w)
        local slot_holds=state.owner and state.owner[i]
        if p>(slot_holds and STOP_POWER or MIN_POWER) then
            local best=math.huge
            for f=1,count do
                local dx,dz=k.x-focus[f].x,k.z-focus[f].z
                local d=dx*dx+dz*dz
                if d<best then best=d end
            end
            local reach=slot_holds and LEAVE or RANGE
            if best<reach*reach and not session.race.drivers[i].finished then
                n=n+1
                local row=list[n] or {};list[n]=row
                row.index,row.power,row.distance=i,p,best
            end
        end
    end
    for i=n+1,#list do list[i]=nil end
    table.sort(list,by_distance)
    return list
end
function M.step(state,session,dt)
    local w=session.weather
    if session.race.paused then return end
    local active=w.enabled and w.spray_intensity>.02
    if not active then
        if state.running then
            for _,slot in ipairs(state.slots) do stop(slot,false) end
            state.owner=nil;state.running=false
        end
        return
    end
    state.running=true
    state.frames=(state.frames or 0)+1
    local budget=math.min(M.SLOTS,math.max(1,math.ceil(M.SLOTS*math.min(1,quality.current().particles or 1))))
    local list=nearest(state,session)
    local owner=state.owner or {};state.owner=owner
    -- Slots whose kart is no longer wanted (dry, slow, far, finished, or beyond the quality budget) are released; their last puffs fade out.
    local wanted=state.wanted or {};state.wanted=wanted
    for k in pairs(wanted) do wanted[k]=nil end
    for rank=1,math.min(#list,budget) do wanted[list[rank].index]=list[rank].power end
    for _,slot in ipairs(state.slots) do
        if slot.kart and not wanted[slot.kart] then owner[slot.kart]=nil;stop(slot,false) end
    end
    for index,p in pairs(wanted) do
        local slot
        for _,candidate in ipairs(state.slots) do
            if candidate.kart==index then slot=candidate;break end
        end
        if not slot then
            for _,candidate in ipairs(state.slots) do
                if not candidate.kart then slot=candidate;break end
            end
        end
        if slot then
            local k=session.karts[index]
            slot.kart=index;owner[index]=true
            slot.pos.x,slot.pos.y,slot.pos.z=k.x-math.sin(k.yaw)*.9,k.y+.05,k.z-math.cos(k.yaw)*.9
            go.set_position(slot.pos,slot.id)
            local slush=w.snow_amount*.7>w.road_wetness
            if not slot.playing then slot.playing=true;slot.started=state.frames;slot.alpha=-1;particlefx.play(slot.url) end
            -- the engine creates the effect on the next update: a constant can only be set from the second frame on
            if slot.started~=state.frames and (math.abs(p-slot.alpha)>.05 or slush~=slot.slush) then
                local c=slush and SLUSH or WATER
                slot.tint.x,slot.tint.y,slot.tint.z,slot.tint.w=c.x,c.y,c.z,clamp(p*1.25,.15,1)
                particlefx.set_constant(slot.url,"spray_0","tint",slot.tint)
                go.set_scale(.75+.75*p,slot.id)
                slot.alpha,slot.slush=p,slush
            end
        end
    end
end
return M
