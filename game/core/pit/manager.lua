-- Pit stop machine: one machine per racer (on the kart) plus the lane's shared bay table (on the session).
-- The lane stays the track's infrastructure (game/core/track/pitlane.lua); this is the gameplay that was
-- missing from it: request, entry, the lane's own pace, service bays and their queue, the service (fresh
-- rubber on the compound the road wants), release and the merge back. Player and AI obey one machine with
-- one pace; drivers differ only in what they decide (game/core/ai/pit.lua), never in what the lane gives
-- them. The caller (main/runtime.lua) turns the returned pace into the kart's speed scale in the window
-- where the weather writes its scalars (kart/controller.lua caller contract), multiplies kart.grip_scale
-- from kart.tyres there, and zeroes the controls while kart.pit_halt is set. Data: foundation/pitstop.json.
-- Debug trail: RIFF_PIT.
--   RACING -> PIT_REQUESTED -> PIT_ENTRY -> PIT_SPEED_LIMITED -> PIT_APPROACH [-> PIT_WAITING]
--   -> PIT_STOPPED -> PIT_SERVICING -> PIT_RELEASE -> PIT_EXIT -> PIT_MERGE -> RACING
-- No state teleports or hides a racer. A racer the lane lost for hold_time seconds races again; a queued
-- racer that finds no bay within hold_time leaves with the lane and rejoins (no service) - no timer ever
-- strands a driver in a pit state.
local pitlane=require "game.core.track.pitlane"
local bay_path=require "game.core.pit.bay_path"
local events=require "game.core.audio.events"
local tyres=require "game.core.pit.tyres"
local ai_pit=require "game.core.ai.pit"
local random=require "game.core.ai.random"
local data=require "game.content.foundation.pitstop"
local C=require "game.content.foundation.ai"
local P=data.pitstop
local M={}
M.STATES={"RACING","PIT_REQUESTED","PIT_ENTRY","PIT_SPEED_LIMITED","PIT_APPROACH","PIT_WAITING",
    "PIT_STOPPED","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE"}
-- The lane's fixed points, resolved once per track: entry, speed zone, merge, exit (metres along the lane)
-- and the service bays with their stopping point on the lane centre.
function M.anchors(track)
    local pit=track.pitlane
    if pit.anchors then return pit.anchors end
    local length=pit.path_length or 240
    local a={bays={},entry=0,speed_start=30,speed_end=length-40,merge=length-18,exit=length,length=length}
    for _,m in ipairs(pit.markers or {}) do
        if m.kind=="entry" then a.entry=m.s
        elseif m.kind=="speed_start" then a.speed_start=m.s
        elseif m.kind=="speed_end" then a.speed_end=m.s
        elseif m.kind=="merge" then a.merge=m.s
        elseif m.kind=="exit" then a.exit=m.s end
    end
    for i,bay in ipairs(pit.bays or {}) do a.bays[i]={s=bay.s,x=bay.x or bay.lane.x,z=bay.z or bay.lane.z,yaw=bay.yaw or 0} end
    pit.anchors=a
    return a
end
-- The lane's authored pace at `s` (its own speed profile through the prepared segments, measured against
-- the arcade kart, continuous between lane points) scaled by the cap from the data.
function M.cap(track,s)
    local sg=track.pitlane.segments
    local i=1
    while i<#sg and sg[i+1].s<=s do i=i+1 end
    local a,b=sg[i],sg[math.min(i+1,#sg)]
    local t=(a==b) and 0 or math.min(1,math.max(0,(s-a.s)/math.max(1e-3,b.s-a.s)))
    return ((a.speed or 19)+((b.speed or 19)-(a.speed or 19))*t)*P.speed_cap_multiplier
end
function M.new()
    return {state="RACING",bay=0,stop=0,due=0,service=0,duration=nil,fitted=nil,s=0,off=0,wait=0}
end
-- The session's lane table: the bays and the decision clock. On the session, never global.
function M.session(track)
    if not track.pitlane then return end
    return {anchors=M.anchors(track),busy={},decide={}}
end
local function transit(session,p,state)
    if p.state==state then return end
    p.state=state
    print(string.format("RIFF_PIT state=%s s=%.1f bay=%d",state,p.s,p.bay))
end
-- A bay for a racer: the first free one at or ahead of it (a kart never reverses for a bay; a booking is
-- held once given). nil while no bay ahead is free -> the racer queues behind the last held bay.
local function book(session,p,id,s)
    local owner=session.pit
    if p.bay>0 and owner.busy[p.bay]==id then return p.bay end
    if p.bay>0 then p.bay=0 end -- an old lease cannot clear another racer's ownership
    for i,bay in ipairs(owner.anchors.bays) do
        if not owner.busy[i] and bay.s>=s-1 then p.bay,p.stop=i,bay.s;owner.busy[i]=id;return i end
    end
end
-- The stopping point: the racer's bay, or before the nearest occupied bay ahead (gap apart in the lane,
-- never side by side, never inside a held bay).
local function stop_at(session,p)
    local owner=session.pit
    if p.bay>0 then return owner.anchors.bays[p.bay].s end
    local first
    for index,holder in pairs(owner.busy) do
        local bay=owner.anchors.bays[index]
        if holder and bay and bay.s>=p.s-1 and (not first or bay.s<first) then first=bay.s end
    end
    return first and math.max(p.s,first-P.queue_gap) or owner.anchors.speed_end+P.queue_gap
end
local function leave(session,p,id)
    if p.bay>0 and session.pit.busy[p.bay]==id then session.pit.busy[p.bay]=nil end
end
-- The service: fresh rubber on the compound the road wants (once per stop; damage repair would hook here
-- too - no damage model exists, none is invented). The fit follows the road, never the sky label.
local function service(session,id,p)
    if p.fitted then return end
    p.fitted=true
    local kart=session.karts[id]
    kart.tyres=kart.tyres or tyres.new("dry")
    local wet,snow=tyres.road(session.weather and session.weather.gameplay)
    local pick,fit="dry",-1
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local f=tyres.fit(compound,wet,snow)
        if f>fit then fit,pick=f,compound end
    end
    tyres.reset(kart.tyres,pick)
    print(string.format("RIFF_PIT service=tyres compound=%s lap=%d",pick,
        session.race.drivers[id] and session.race.drivers[id].laps or 0))
end
-- One fixed step of one racer. Returns the pace the caller writes as the kart's speed scale (nil: the lane
-- does not govern this racer this tick) and sets kart.pit_halt while stopped or under service. The rubber
-- wears every tick (the caller reads its grip from kart.tyres in the same multiplier window).
function M.step(session,id,kart,dt)
    kart.pit_halt=nil
    local owner=session.pit
    -- Rubber lives with the lane: on a track without one nothing here touches a kart, so the road's own
    -- multipliers stay exactly the road's (the weather tests hold every session that has no lane).
    if not owner or not P.enabled then return end
    kart.tyres=kart.tyres or tyres.new("dry")
    local gameplay=session.weather and session.weather.gameplay
    if not kart.pit then kart.pit=M.new() end
    local p=kart.pit
    local ai=session.ai[id]
    -- Where the racer stands on the lane: locate projects every point, so the polygon distance is the test.
    local index,fraction,_,outside=pitlane.locate(session.track,kart.x,kart.z)
    local on=index and outside<=(pitlane.EDGE+1)
    -- Off-lane grace has no new projection. Keep the last measured station;
    -- the existing hold_time reset releases ownership if the lane remains lost.
    local s=p.s
    if on then
        local sg=session.track.pitlane.segments[index]
        s=sg.s+sg.length*fraction
        p.s,p.off=s,0
    else p.off=p.off+dt end
    -- The lane lost this racer (a recovery onto the racing line): it races again.
    if p.off>P.hold_time and p.state~="RACING" then
        leave(session,p,id)
        p.state="RACING";p.bay,p.wait=0,0;p.duration,p.service,p.fitted=nil,nil,nil
    end
    local a=owner.anchors
    if p.state=="RACING" then
        -- The layered AI asks on its own clock (a few decisions a second, never per frame; the numeric
        -- calibration configs have no resolved personality and never ask). One machine for both racers.
        local personality=ai and ai.resolved
        if personality and session.participants[id].type=="ai" then
            if session.clock.time>=(owner.decide[id] or 0) then
                owner.decide[id]=session.clock.time+(personality.decision_interval or .12)*4
                ai_pit.think(ai,kart,session.track,personality,
                    session.race.track.laps or 1,session.race.drivers[id].laps or 0)
                if ai.pit then
                    ai.pit=nil
                    M.request(session,id,kart)               -- the same request the player's button raises
                end
            end
        end
        tyres.step(kart.tyres,kart,gameplay,dt)
        return
    end
    -- A driver on the lane drives the lane's own line (its route machinery follows it; nothing teleports).
    -- A requested driver is handed the line on the approach (within the plan distance of its start), so it
    -- never cuts across the field for it.
    local route=session.track.pitlane.ai_route
    if ai and session.participants[id].type=="ai" and not ai.route and route then
        local take=p.state~="PIT_REQUESTED" or on
        if not take and ai.node then
            local distance=(session.track.points[route.node].distance-session.track.points[ai.node].distance)%session.track.length
            take=distance<C.route_plan_distance
        end
        if take then
            ai.route=route;ai.route_state=nil;ai.route_entered=false;ai.route_validated=false;ai.route_since=session.clock.time
        end
    end
    if p.state=="PIT_REQUESTED" and not on then        -- approach route must be handed over BEFORE this road-side return
        tyres.step(kart.tyres,kart,gameplay,dt)
        return
    end
    if p.state=="PIT_REQUESTED" then transit(session,p,"PIT_ENTRY") end
    if p.state=="PIT_ENTRY" and s>=a.speed_start then transit(session,p,"PIT_SPEED_LIMITED")
    elseif p.state=="PIT_SPEED_LIMITED" then
        -- speed_end is the lane's exit limit marker, AFTER the service bays on real tracks.
        -- Book on entering the speed zone so the approach can stop at a bay ahead.
        if book(session,p,id,s) then transit(session,p,"PIT_APPROACH") else transit(session,p,"PIT_WAITING") end
    elseif p.state=="PIT_APPROACH" or p.state=="PIT_WAITING" then
        if p.bay==0 and book(session,p,id,s) then transit(session,p,"PIT_APPROACH") end
        if p.bay>0 then
            p.wait=0
            if book(session,p,id,s) then p.stop=a.bays[p.bay].s end         -- the booking holds while it is free
            local bay=a.bays[p.bay]
            local distance=math.sqrt((kart.x-bay.x)^2+(kart.z-bay.z)^2)
            if p.stop-p.s<P.stop_radius and distance<1.2 and kart.speed<P.stop_speed then
                transit(session,p,"PIT_STOPPED")
            elseif p.stop-p.s<-1 then transit(session,p,"PIT_RELEASE")      -- swept past: drive out
            end
        else
            p.wait=p.wait+dt
            p.stop=stop_at(session,p)                                       -- queue end behind the bays
            if p.wait>P.hold_time or p.stop-p.s<-1 then                     -- no bay in sight: rejoin
                transit(session,p,"PIT_RELEASE");p.due=session.clock.time
            end
        end
    elseif p.state=="PIT_STOPPED" then
        if not p.duration then
            local lap=session.race.drivers[id] and session.race.drivers[id].laps or 0
            p.duration=P.service_time_min+(P.service_time_max-P.service_time_min)*
                random.choice(session.seed,"service:"..id..":"..lap,0,0)
        end
        transit(session,p,"PIT_SERVICING");p.due=session.clock.time+p.duration;p.service=0
    elseif p.state=="PIT_SERVICING" then
        p.service=math.min(1,math.max(0,1-(p.due-session.clock.time)/math.max(.1,p.duration)))
        -- Rubber becomes fresh when the visible replacement has reached all four hubs.
        if p.service>=.74 then service(session,id,p) end                    -- once (p.fitted)
        if session.clock.time>=p.due then
            transit(session,p,"PIT_RELEASE");p.due=session.clock.time+1.5
            -- the let-go moment: visuals and the mechanic's ear ride the same event the machine crossed
            if session.bus then events.emit(session.bus,"pit_release",{driver_id=id,bay=p.bay}) end
        end
    elseif p.state=="PIT_RELEASE" then
        leave(session,p,id)                                                 -- the bay serves the next racer
        if session.clock.time>=p.due then transit(session,p,"PIT_EXIT") end
    elseif p.state=="PIT_EXIT" and s>=a.merge-2 then transit(session,p,"PIT_MERGE")
    elseif p.state=="PIT_MERGE" and s>a.merge then
        leave(session,p,id)
        p.state="RACING";p.bay,p.wait=0,0;p.duration,p.service,p.fitted=nil,nil,nil
        if ai and session.participants[id].type=="ai" then
            ai.pit_lap=session.race.drivers[id] and session.race.drivers[id].laps or 0
            ai.pit_done=(ai.pit_done or 0)+1
        end
        print(string.format("RIFF_PIT state=RACING released lap=%d",session.race.drivers[id] and session.race.drivers[id].laps or 0))
        tyres.step(kart.tyres,kart,gameplay,dt)
        return
    end
    if p.bay>0 and ai and session.participants[id].type=="ai" and ai.route
        and ai.route.service_bay~=p.bay then
        ai.route=bay_path.route(session.track,p.bay);ai.route_state=nil
    end
    -- The lane governs the racer: pace by state, controls held at the bay.
    kart.pit_halt=p.state=="PIT_STOPPED" or p.state=="PIT_SERVICING"
    tyres.step(kart.tyres,kart,gameplay,dt)
    if p.state=="PIT_ENTRY" or p.state=="PIT_SPEED_LIMITED" or p.state=="PIT_EXIT" or p.state=="PIT_MERGE" then
        return M.cap(session.track,p.s)
    end
    if p.state=="PIT_APPROACH" then
        local bay=a.bays[p.bay]
        local distance=math.sqrt((kart.x-bay.x)^2+(kart.z-bay.z)^2)
        return math.min(M.cap(session.track,p.s),distance*2)
    end
    if p.state=="PIT_WAITING" then return math.min(M.cap(session.track,p.s),math.max(0,(p.stop-p.s)*2)) end
    if p.state=="PIT_RELEASE" then return M.cap(session.track,p.s)*math.min(1,(session.clock.time-(p.due-1.5))/1.5)+3 end
    return 0
end
-- The racer's request (the player's one-shot action; a second press before the lane cancels it). The AI
-- decision (game/core/ai/pit.lua) rides the same entry - one machine, one rule, for both.
function M.request(session,id,kart)
    if not P.enabled then return end
    local p=session.pit and kart.pit
    if session.pit and not p then p=M.new();kart.pit=p end
    if not p then return end
    if p.state=="PIT_REQUESTED" then
        p.state="RACING";print(string.format("RIFF_PIT state=RACING driver=%d cancelled",id))
        return
    end
    if p.state~="RACING" then return end
    p.state="PIT_REQUESTED";p.stop,p.bay,p.off,p.wait=0,0,0,0
    print(string.format("RIFF_PIT state=PIT_REQUESTED driver=%d",id))
end
-- What the HUD reads for one racer (nil while it races).
function M.readout(session,kart)
    local p=kart.pit
    if not p or p.state=="RACING" then return end
    return {state=p.state,service=p.service or 0,bay=p.bay,service_done=p.fitted and true or false}
end
return M
