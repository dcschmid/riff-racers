local events=require "game.core.audio.events"
local M={}
function M.gain(session,id,amount,reason)
    if session.race.phase~="racing" or session.race.drivers[id].finished then return end
    local k=session.karts[id]
    local previous=k.groove
    k.groove=math.min(session.world.groove.maximum,k.groove+amount)
    local gain=k.groove-previous
    if gain>0 then
        events.emit(session.bus,"groove_gain",{driver_id=id,amount=gain,reason=reason})
        local feedback=session.feedbacks and session.feedbacks[id] or (id==1 and session.feedback)
        if feedback then feedback.text,feedback.time="+"..gain.." GROOVE / "..reason,1.5 end
    end
end
-- Per-lap budget for one reward source: stopping and repeating a trigger cannot farm Groove.
-- The budget refreshes when the driver completes a validated lap.
local function claim(session,id,source,cap,amount)
    local lap=session.race.drivers[id].laps
    local c=session.claims[id]
    if not c or c.lap~=lap then c={lap=lap,spent={}}; session.claims[id]=c end
    local grant=math.min(amount,cap-(c.spent[source] or 0))
    if grant<=0 then return 0 end
    c.spent[source]=(c.spent[source] or 0)+grant
    return grant
end
function M.award(session,id,source,cap,amount,reason)
    local grant=claim(session,id,source,cap,amount)
    if grant>0 then M.gain(session,id,grant,reason) end
end
local function section(session,id)
    local d=session.race.drivers[id]
    local zones=session.track.zone_of
    return zones and zones[d.node or 0] or 0
end
-- Clean chains: a second boost soon after the previous one pays a small, section-capped bonus.
local function chain(session,id,source)
    local c=session.world.groove.chain
    if not c then return end
    local state=session.chain[id]
    local now=session.clock.time
    -- Repeating the same trigger back to back restarts the chain; different boosts extend it.
    state.count=(now-state.time<=c.window and state.source~=source) and state.count+1 or 1
    state.time,state.source=now,source
    if state.count>=2 then
        local bonus=c.bonus[math.min(state.count-1,#c.bonus)]
        M.award(session,id,"chain:"..section(session,id),c.cap,bonus,"CHAIN x"..state.count)
    end
end
function M.bind(session)
    local c=session.world.groove
    local function drift(data,amount,reason)
        M.award(session,data.driver_id,"drift:"..section(session,data.driver_id),c.drift_section_cap or 1e9,amount,reason)
    end
    events.on(session.bus,"drift_charge",function(data)
        drift(data,c.drift_charge[data.tier],"RIFF "..data.tier)
    end)
    events.on(session.bus,"drift_boost",function(data)
        drift(data,c.drift_release[data.tier],"RELEASE")
        chain(session,data.driver_id,"drift")
    end)
    events.on(session.bus,"land",function(data)
        -- Only a launch from a ramp counts; falls and ground hops never pay.
        if data.ramp_id and (data.airtime or 0)>=c.minimum_airtime then
            M.award(session,data.driver_id,"landing:"..data.ramp_id,c.landing,c.landing,"AIRTIME")
        end
    end)
    events.on(session.bus,"jump_landing",function(data)
        M.award(session,data.driver_id,"landing_zone:"..data.zone_id,c.landing_perfect,c.landing_perfect,"PERFECT LANDING")
        if data.quality=="perfect" then chain(session,data.driver_id,"landing:"..data.zone_id) end
    end)
    events.on(session.bus,"special_route_complete",function(data)
        local amount=(c.routes and c.routes[data.reward or data.route_id]) or c.route
        M.award(session,data.driver_id,"route:"..data.route_id,amount,amount,string.upper(data.reward or "SOLO"))
        chain(session,data.driver_id,"route:"..data.route_id)
    end)
    events.on(session.bus,"boost_pad",function(data) chain(session,data.driver_id,"pad:"..data.pad_id) end)
    events.on(session.bus,"boost_lane",function(data) chain(session,data.driver_id,"lane:"..data.lane_id) end)
end
return M
