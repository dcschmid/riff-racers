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
local strategy=require "game.core.pit.strategy"
local road_call=require "game.core.pit.road_call"
local rejoin=require "game.core.pit.rejoin"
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
    -- `id` is the slot's stable name from the track data (pit_bay_01..), the index is its place in the lane
    for i,bay in ipairs(pit.bays or {}) do a.bays[i]={id=bay.id,s=bay.s,x=bay.x or bay.lane.x,z=bay.z or bay.lane.z,yaw=bay.yaw or 0} end
    pit.anchors=a
    return a
end
-- The authored speed at lane station `s` (continuous between lane points, no scaling).
function M.profile_at(sg,s)
    local i=1
    while i<#sg and sg[i+1].s<=s do i=i+1 end
    local a,b=sg[i],sg[math.min(i+1,#sg)]
    local t=(a==b) and 0 or math.min(1,math.max(0,(s-a.s)/math.max(1e-3,b.s-a.s)))
    return (a.speed or 19)+((b.speed or 19)-(a.speed or 19))*t
end
-- The lane's authored pace at `s` (its own speed profile through the prepared segments, measured against
-- the arcade kart, continuous between lane points) scaled by the cap from the data.
function M.cap(track,s)
    local sg=track.pitlane.segments
    local i=1
    while i<#sg and sg[i+1].s<=s do i=i+1 end
    local a,b=sg[i],sg[math.min(i+1,#sg)]
    local t=(a==b) and 0 or math.min(1,math.max(0,(s-a.s)/math.max(1e-3,b.s-a.s)))
    local v=(a.speed or 19)+((b.speed or 19)-(a.speed or 19))*t
    -- The limit is announced by the PIT ENTRY gantry (the speed_start marker): the lane's own profile may reach it earlier (Iron Chorus, Razorline,
    -- Cathedral 14-20 m before), but the enforced pace eases down to it linearly from the lane's first speed, so the limiter never bites before the sign.
    local gate=M.anchors(track).speed_start
    if gate and gate>0 and s<gate then
        local v0,vg=sg[1].speed or 19,M.profile_at(sg,gate)
        v=math.max(v,v0+(vg-v0)*math.max(0,s)/gate)
    end
    return v*P.speed_cap_multiplier
end
-- The stable slot identity of a booked bay (its id from the track data, e.g. "pit_bay_07"); nil while the racer holds none. The index `p.bay` is the bay's place in the lane.
function M.slot_id(session,p)
    local bay=p and p.bay and p.bay>0 and session.pit and session.pit.anchors.bays[p.bay]
    return bay and bay.id or nil
end
-- The pose of a kart in a bay's own frame (Sprint 6 P03): `along` metres past the bay point in the lane's direction, `across` metres sideways (positive towards the
-- lane's right), `heading` radians the kart is turned from the bay's axis (-pi..pi). The bay's yaw is the lane's heading there; the same frame the route uses.
function M.pose(bay,kart)
    local yaw=bay.yaw or 0
    local dx,dz=kart.x-bay.x,kart.z-bay.z
    local heading=((kart.yaw or yaw)-yaw+math.pi)%(2*math.pi)-math.pi
    return {along=dx*math.sin(yaw)+dz*math.cos(yaw),across=dx*math.cos(yaw)-dz*math.sin(yaw),heading=heading}
end
-- The stop pose the service needs: centred on the bay point (along and across), the kart's axis within `stop_heading_deg` of the bay's axis, and almost still.
-- The numbers are the pocket's: a 3.2 m kart turned by 10 degrees is 3.74 m deep in a pocket of 3.8 m (tools/validation/pitlane.py keeps that fit).
function M.pose_ok(pose,speed)
    return math.abs(pose.across)<=P.stop_across and math.abs(pose.along)<=P.stop_along
        and math.abs(pose.heading)<=math.rad(P.stop_heading_deg) and (speed or 0)<P.stop_speed
end
-- The pace the lane allows a kart `distance` metres from its bay point: it falls to a crawl exactly at the bay (the hand-off from the driver's brake to the lane's), so a kart
-- arrives slow enough to steer into the pose and to halt without the lane pushing it. Never above the lane's own limit.
function M.dock_pace(cap,distance)
    -- (Sprint 6 P07) the floor holds from `dock_hold` metres before the bay point: the stop needs a speed under stop_speed, and a pace that only reached its floor AT the point left a window of 0.1 m
    -- (measured: lone racers on Cathedral of Ash rolled through it at 0.81-0.84 m/s and were sent out without service; the AI's recovery reverse, now ended, had been turning them round)
    return math.min(cap,P.dock_floor+P.dock_gain*math.max(0,distance-(P.dock_hold or 0)))
end
function M.new()
    return {state="RACING",bay=0,stop=0,due=0,service=0,duration=nil,fitted=nil,s=0,off=0,wait=0}
end
-- The session's lane table: the bays and the decision clock. On the session, never global.
function M.session(track)
    if not track.pitlane then return end
    -- (Sprint 6 P09) The service route of a bay is built on its first use and cached on the lane (`bay_path.route`). It walks every wall piece and the whole racing line, and cost 1.3-18 ms per bay
    -- in the reference Lua (bays 1 and 2 of Machine Reign and Frostfire Run: 18 / 9 ms), so the first stop of a race landed as one slow tick. The route depends on the track data only, so it is
    -- built here, while the race is made. A route that cannot be built (a synthetic lane in a test) is left to its first use, which then fails or not exactly as before.
    for index=1,#(track.pitlane.bays or {}) do pcall(bay_path.route,track,index) end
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
-- The compound a service fits: by what the racer believes about the rest of the race (a driver's own forecast with its own error,
-- the player's panel for a human), on top of the road it sees now. Without weather it is the road's best fit (as before).
local function pick_compound(session,id,kart)
    local ai=session.ai and session.ai[id]
    if session.weather and session.weather.enabled and session.race.drivers[id].progress then
        local human=session.participants[id].type=="human"
        local pers=(ai and ai.resolved) or {}
        local pick=strategy.compound(session,id,ai or {},human and {risk=.5} or pers,kart.tyres)
        return pick
    end
    local wet,snow=tyres.road(session.weather and session.weather.gameplay)
    local pick,fit="dry",-1
    for _,compound in ipairs(tyres.COMPOUNDS) do
        local f=tyres.fit(compound,wet,snow)
        if f>fit then fit,pick=f,compound end
    end
    return pick
end
-- The service: fresh rubber on the compound the racer chose (once per stop, p.fitted). It is the ONLY place that gives a set back its
-- condition and repairs damage (tyres.reset); nothing else resets rubber, so there is no free repair and no double change.
local function service(session,id,p)
    if p.fitted then return end
    p.fitted=true
    local kart=session.karts[id]
    kart.tyres=kart.tyres or tyres.new("dry")
    local from,damage=kart.tyres.compound,kart.tyres.damage or 0
    -- the human's choice in the lane, else the default the lane showed (next_set, frozen for the visit), else the racer's own call
    local pick=p.pick or (p.pick_cache and p.pick_cache.value) or pick_compound(session,id,kart)
    tyres.reset(kart.tyres,pick)
    local entry=p.log
    if entry then entry.compound_to,entry.damage_repaired,entry.fitted_at=pick,damage,session.clock.time end
    print(string.format("RIFF_PIT service=tyres compound=%s from=%s lap=%d damage=%.2f",pick,from,
        session.race.drivers[id] and session.race.drivers[id].laps or 0,damage))
    if session.bus then events.emit(session.bus,"tyres_fitted",{driver_id=id,compound=pick,from=from,damage=damage,bay=p.bay,slot_id=M.slot_id(session,p)}) end
end
-- Metres along the road from a kart to the lane mouth (nil without a lane or a position yet).
function M.entry_distance(session,kart)
    local pit=session.track and session.track.pitlane
    if not pit or not pit.entry_node or not kart.track_distance or not session.track.points or not session.track.length then return nil end
    local mouth=session.track.points[pit.entry_node]
    if not mouth or not mouth.distance then return nil end
    return (mouth.distance-kart.track_distance)%session.track.length
end
-- True while some held bay is actively served (its service is not overdue): the queue is moving.
local SERVED={PIT_STOPPED=true,PIT_SERVICING=true,PIT_RELEASE=true}
function M.queue_moves(session)
    for _,holder in pairs(session.pit.busy) do
        local q=session.karts[holder] and session.karts[holder].pit
        if q and SERVED[q.state] and q.due and session.clock.time<=q.due+1.5 then return true end
    end
    return false
end
-- Seconds a kart at `speed` needs to cover `distance` metres while it accelerates at `merge_accel`. With a `track` and the lane station `s` it starts from, the lane's own speed cap
-- (M.cap) limits it on the way, 2 m at a time: the racer does not get faster than the lane lets it (measured: the plain formula was 0.3-2.1 s too optimistic on Iron Chorus).
function M.merge_eta(speed,distance,track,s)
    local a=P.merge_accel
    local v=math.max(0,speed or 0)
    distance=math.max(0,distance)
    if not track then return (math.sqrt(v*v+2*a*distance)-v)/a end
    local t,done,step=0,0,2
    while done<distance do
        local ds=math.min(step,distance-done)
        local nxt=math.min(math.sqrt(v*v+2*a*ds),M.cap(track,s+done+ds))
        nxt=math.max(nxt,.5)
        t=t+2*ds/(math.max(v,.5)+nxt)
        v=nxt;done=done+ds
    end
    return t
end
-- The merge (Sprint 6 P06): racing traffic keeps its line and its right of way; the racer that leaves the lane yields. A racer that races (not in the lane, not finished)
-- and would reach the lane's join with the racing line from `merge_ahead` seconds before the merging racer to `merge_guard` seconds after it (or is alongside the join, `merge_alongside`
-- metres past it) makes the merge unsafe. Racers more than `merge_look` metres behind the join are not looked at. Returns the verdict, the racer and its time gap (s, + = behind).
function M.merge_conflict(session,id,kart,p)
    local track=session.track
    local node=track.pitlane.exit_node and track.points[track.pitlane.exit_node]
    local length=track.length
    if P.merge_look<=0 or not node or not node.distance or not length then return false end
    local t_pit=M.merge_eta(kart.speed,M.anchors(track).exit-p.s,track,p.s)
    for j,other in ipairs(session.karts) do
        local q=other.pit
        local d=session.race.drivers[j]
        if j~=id and (not q or q.state=="RACING") and other.track_distance and not (d and d.finished) then
            local ahead=(node.distance-other.track_distance)%length
            if ahead>length-P.merge_alongside then ahead=ahead-length end
            if ahead<P.merge_look then
                local gap=math.max(0,ahead)/math.max(other.speed or 0,8)-t_pit
                if gap>=-P.merge_ahead and gap<=P.merge_guard then return true,j,gap end
            end
        end
    end
    return false
end
-- The crew chief's check before the let-go: nobody may be rolling through the lane right behind or beside the bay. A racer in the lane
-- (any state but waiting/stopped/servicing in its own bay) within `release_clear_behind` metres behind or `release_clear_ahead` ahead of
-- this bay and still moving makes the release unsafe. The wait is bounded (`release_hold_max`), so a busy lane never strands a racer.
local MOVING={PIT_ENTRY=true,PIT_SPEED_LIMITED=true,PIT_APPROACH=true,PIT_EXIT=true,PIT_MERGE=true,PIT_RELEASE=true}
function M.release_clear(session,id,p)
    for j,other in ipairs(session.karts) do
        local q=other.pit
        if j~=id and q and MOVING[q.state] and (other.speed or 0)>1 then
            local gap=q.s-p.s
            if gap>-P.release_clear_behind and gap<P.release_clear_ahead then return false end
        end
    end
    return true
end
-- The record of one stop (session.pit_log): what the strategy and the highlights know about it. Opened at the lane entry (the
-- moment everybody can see it), completed by the service and the merge. Scalars only: it lives for the race, never longer.
function M.open_log(session,id,kart,p)
    local d=session.race.drivers[id]
    local ai=session.ai[id]
    local reason=session.participants[id].type=="human" and "PLAYER" or ai and ai.pit_reason or "AI"
    local entry={id=id,lap=d.laps or 0,time=session.clock.time,place=d.position,reason=reason,
        compound_from=kart.tyres.compound,condition=kart.tyres.condition,damage=kart.tyres.damage or 0,
        damage_cause=kart.tyres.damage_cause,weather_key=session.weather and session.weather.key or 0,
        wet=session.weather and session.weather.road_wetness or 0,progress=d.progress}
    if d.progress and session.race.track.checkpoints then entry.expected_loss=rejoin.estimate(session,id).place-d.position end
    -- the decision's own numbers (the strategy's last plan for this racer, seconds): why it stopped, readable after the race. Scalars only.
    local plan=ai and ai.pit_plan
    if plan and plan.pit and session.participants[id].type~="human" then
        entry.plan_advantage,entry.plan_margin,entry.plan_stay,entry.plan_cost,entry.plan_loss=plan.advantage,plan.margin,plan.stay,plan.cost,plan.loss
    end
    session.pit_log=session.pit_log or {}
    session.pit_log[#session.pit_log+1]=entry
    p.log,p.t_in=entry,session.clock.time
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
    kart.tyres=kart.tyres or tyres.new(session.grid_tyres and session.grid_tyres[id] or "dry")
    -- the road under THIS kart (its band of the local surface, written by the runtime last tick), else the race's road
    local gameplay=kart.road_gameplay or (session.weather and session.weather.gameplay)
    if not kart.pit then kart.pit=M.new() end
    local p=kart.pit
    local ai=session.ai[id]
    -- Where the racer stands on the lane: locate projects every point, so the polygon distance is the test.
    -- (outside the lane's box the distance is more than two metres: no projection is needed to know that the racer is not on the lane)
    local index,fraction,_,outside
    if pitlane.close(session.track,kart.x,kart.z) then index,fraction,_,outside=pitlane.locate(session.track,kart.x,kart.z) end
    local on=index and outside<=(pitlane.EDGE+1)
    -- Off-lane grace has no new projection. Keep the last measured station;
    -- the existing hold_time reset releases ownership if the lane remains lost.
    local s=p.s
    local sg=on and session.track.pitlane.segments[index]
    local station=sg and sg.s+sg.length*fraction
    -- The lane's exit comes back on to the road of the start straight. A racer that asked there (it missed the entry, or asks early) wants the NEXT entry: past the bays
    -- the lane does not take a request, or it would run through the whole visit in a second, stop the kart on the racing line and lose the request (Sprint 6 T04-T16).
    if station and p.state=="PIT_REQUESTED" and station>=session.pit.anchors.speed_end then on=false end
    if on then
        s=station
        p.s,p.off=s,0
    elseif p.state=="PIT_REQUESTED" and not p.near then
        -- A requested racer that has not yet come within `request_distance` of the mouth is still racing towards it: the hold clock starts there
        -- (a human who presses the button early is not dropped back to racing after hold_time seconds on the road).
        local d=M.entry_distance(session,kart)
        if not d or d<=P.request_distance then p.near=true;p.off=p.off+dt else p.off=0 end
    else p.off=p.off+dt end
    -- The lane lost this racer (a recovery onto the racing line): it races again.
    if p.off>P.hold_time and p.state~="RACING" then
        leave(session,p,id)
        -- The visit ends here and its record is closed with it (S5-15): a visit the lane lost before the service is a visit, not a stop (aborted, as at the merge);
        -- one lost after the service keeps its fitted set but never merged. Without this the entry stayed open for the whole race and counted as a served stop.
        if p.log then p.log.lane_lost_at=session.clock.time;p.log.aborted=not p.fitted or nil;p.log=nil end
        p.state="RACING";p.bay,p.wait,p.approach,p.stall,p.nearest=0,0,0,0,nil;p.duration,p.service,p.fitted=nil,nil,nil;p.merge_wait,p.merge_hold,p.merge_go=nil,nil,nil
        -- An AI that was handed the pit route on its approach and never reached the lane (the request timed out in traffic) races again: it must not go on
        -- along the lane's route at racing speed without the machine (Frostfire Run, Encore, seed 606: a kart drove the lane's entry at 18 m/s).
        if ai and ai.route and ai.route.kind=="pit" then ai.route,ai.route_state=nil,nil end
    end
    local a=owner.anchors
    if p.state=="RACING" then
        -- The layered AI asks on its own clock (a few decisions a second, never per frame; the numeric
        -- calibration configs have no resolved personality and never ask). One machine for both racers.
        local personality=ai and ai.resolved
        if personality and session.participants[id].type=="ai" then
            if session.clock.time>=(owner.decide[id] or 0) then
                owner.decide[id]=session.clock.time+(personality.decision_interval or .12)*4
                ai_pit.decide(session,id,kart,ai,personality)
                if ai.pit then
                    ai.pit=nil
                    -- The request is committed only close to the lane mouth (`request_distance`): a request made a lap away would time out
                    -- (hold_time) and be asked again and again. The plan stays cached and asks again on the next decision tick.
                    local distance=M.entry_distance(session,kart)
                    if not distance or distance<=P.request_distance then M.request(session,id,kart) end   -- the same request the player's button raises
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
    if p.state=="PIT_REQUESTED" then
        transit(session,p,"PIT_ENTRY")
        M.open_log(session,id,kart,p)
    end
    if p.state=="PIT_ENTRY" and s>=a.speed_start then transit(session,p,"PIT_SPEED_LIMITED")
    elseif p.state=="PIT_SPEED_LIMITED" then
        -- speed_end is the lane's exit limit marker, AFTER the service bays on real tracks.
        -- Book on entering the speed zone so the approach can stop at a bay ahead.
        if book(session,p,id,s) then transit(session,p,"PIT_APPROACH") else transit(session,p,"PIT_WAITING") end
    elseif p.state=="PIT_APPROACH" or p.state=="PIT_WAITING" then
        -- (Sprint 6 P07) a racer that rolls up the column or waits for its bay is not stuck: the AI's recovery counts "throttle down, speed under 2 m/s" and reversed a kart in the middle of the
        -- lane (measured: one reverse of 1.7 s at bay 3, Iron Chorus, 12 asking). The machine ends these two states itself (stall clock, approach cap, queue wait), so the counter is held at zero here.
        kart.stuck=0
        if p.bay==0 and book(session,p,id,s) then transit(session,p,"PIT_APPROACH") end
        if p.bay>0 then
            p.wait=0
            if book(session,p,id,s) then p.stop=a.bays[p.bay].s end         -- the booking holds while it is free
            local bay=a.bays[p.bay]
            p.approach=(p.approach or 0)+dt
            -- The approach is bounded by getting nowhere, not by the length of the lane (Sprint 6 P05): the clock `p.stall` runs while the racer comes no closer to its
            -- bay (`approach_progress` metres better than ever before resets it) AND no served bay is moving the queue on; a racer behind other services is waiting its
            -- turn, not stuck. `approach_cap` bounds the whole approach whatever happens. (A flat 25 s from the speed limit marker sent the tail of a full lane out unserved.)
            local gap=math.sqrt((kart.x-bay.x)^2+(kart.z-bay.z)^2)
            if not p.nearest or gap<p.nearest-P.approach_progress then p.nearest,p.stall=gap,0
            elseif not M.queue_moves(session) then p.stall=(p.stall or 0)+dt end
            if p.stop-p.s<P.stop_radius and M.pose_ok(M.pose(bay,kart),kart.speed) then
                transit(session,p,"PIT_STOPPED");p.halt=0
                if p.log then p.log.bay,p.log.slot_id,p.log.stopped_at=p.bay,M.slot_id(session,p),session.clock.time end
                if not p.duration then
                    local lap=session.race.drivers[id] and session.race.drivers[id].laps or 0
                    p.duration=P.service_time_min+(P.service_time_max-P.service_time_min)*
                        random.choice(session.seed,"service:"..id..":"..lap,0,0)
                end
            elseif p.stop-p.s<-1 or p.stall>P.approach_timeout or p.approach>P.approach_cap then      -- swept past, or the bay is not getting any closer (or never reached): drive out (no service)
                transit(session,p,"PIT_RELEASE")
            end
        else
            p.wait=p.wait+dt
            p.stop=stop_at(session,p)                                       -- queue end behind the bays
            -- A queue behind bays that are being served moves: wait up to queue_wait_max. A queue behind bays that make no progress
            -- (a stuck racer) still ends after hold_time - the anti-softlock rule is unchanged.
            local limit=M.queue_moves(session) and P.queue_wait_max or P.hold_time
            if p.wait>limit or p.stop-p.s<-1 then                           -- no bay in sight: rejoin
                transit(session,p,"PIT_RELEASE");p.due=session.clock.time
            end
        end
    elseif p.state=="PIT_STOPPED" then
        -- The service (and with it every crew animation) starts when the kart stands: the lane has set the pace to zero and the controls are held (below), the kart brakes the last
        -- of its rolling. Bounded by halt_wait_max: no state waits for ever.
        p.halt=(p.halt or 0)+dt
        if kart.speed<=P.halt_speed or p.halt>=P.halt_wait_max then
            transit(session,p,"PIT_SERVICING");p.due=session.clock.time+p.duration;p.service=0
            if p.log then p.log.service_at,p.log.service_duration=session.clock.time,p.duration end
        end
    elseif p.state=="PIT_SERVICING" then
        p.service=math.min(1,math.max(0,1-(p.due-session.clock.time)/math.max(.1,p.duration)))
        -- Rubber becomes fresh when the visible replacement has reached all four hubs.
        if p.service>=.74 then service(session,id,p) end                    -- once (p.fitted)
        -- The chief looks (release_check) and lets the racer go only when the lane is clear; a busy lane holds it, bounded by release_hold_max.
        local ready=session.clock.time>=p.due+P.release_check
        p.held=ready and not M.release_clear(session,id,p) and session.clock.time<p.due+P.release_check+P.release_hold_max
        if ready and not p.held then
            transit(session,p,"PIT_RELEASE");p.due=session.clock.time+1.5;p.held=nil
            if p.log then p.log.released_at=session.clock.time end
            -- the let-go moment: visuals and the mechanic's ear ride the same event the machine crossed
            if session.bus then events.emit(session.bus,"pit_release",{driver_id=id,bay=p.bay,slot_id=M.slot_id(session,p)}) end
        end
    elseif p.state=="PIT_RELEASE" then
        leave(session,p,id)                                                 -- the bay serves the next racer
        if session.clock.time>=p.due then transit(session,p,"PIT_EXIT") end
    elseif p.state=="PIT_EXIT" then
        -- Release is not the merge: at the line before the merge marker the racer looks at the racing traffic and waits for a gap (`merge_guard`), at most `merge_hold_max` seconds in all.
        -- Once the gap is there the racer is committed (no stop-and-go while it accelerates).
        p.merge_wait=nil
        local to_line=a.merge-P.merge_line-p.s
        if not p.merge_go and to_line<P.merge_zone then
            if M.merge_conflict(session,id,kart,p) and (p.merge_hold or 0)<P.merge_hold_max then
                p.merge_wait=true;p.merge_hold=(p.merge_hold or 0)+dt
            elseif to_line<P.merge_commit then p.merge_go=true end                            -- the gap is looked for again until the racer is too near the line to stop for it
        end
        if s>=a.merge-2 and not p.merge_wait then transit(session,p,"PIT_MERGE") end
    elseif p.state=="PIT_MERGE" and s>a.merge then
        leave(session,p,id)
        local p_fitted=p.fitted
        if p.log then p.log.merge_held=p.merge_hold or 0 end
        if p.log then
            if p.fitted then
                -- the measured lane loss of this race (everybody's estimate follows it) and the stop's record for the highlights
                rejoin.learn(session,session.clock.time-p.t_in,a.merge-a.entry)
                p.log.merged_at=session.clock.time;p.log.merged_progress=session.race.drivers[id].progress
                p.log.place_merge=session.race.drivers[id].position
                if session.bus then events.emit(session.bus,"pit_stop_done",{driver_id=id,entry=p.log}) end
            else
                p.log.aborted=true            -- the queue gave up (no bay in time): a visit, not a stop - nothing is learned, nothing is highlighted
            end
            p.log=nil
        end
        p.state="RACING";p.bay,p.wait,p.approach,p.stall,p.nearest=0,0,0,0,nil;p.duration,p.service,p.fitted=nil,nil,nil;p.merge_wait,p.merge_hold,p.merge_go=nil,nil,nil
        if ai and session.participants[id].type=="ai" then
            if p_fitted then
                ai.pit_lap=session.race.drivers[id] and session.race.drivers[id].laps or 0
                ai.pit_done=(ai.pit_done or 0)+1
            else ai.retry_at=session.clock.time+P.retry_wait end        -- an unserved visit is not a stop; ask again a little later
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
    kart.pit_halt=p.state=="PIT_STOPPED" or p.state=="PIT_SERVICING" or (p.merge_wait and (kart.speed or 0)<2) or nil      -- at the merge line nobody drives it either (the AI would push, then reverse)
    tyres.step(kart.tyres,kart,gameplay,dt)
    if p.state=="PIT_EXIT" and p.merge_wait then return math.min(M.cap(session.track,p.s),math.max(0,(a.merge-P.merge_line-p.s)*2)) end
    if p.state=="PIT_ENTRY" or p.state=="PIT_SPEED_LIMITED" or p.state=="PIT_EXIT" or p.state=="PIT_MERGE" then
        return M.cap(session.track,p.s)
    end
    if p.state=="PIT_APPROACH" then
        local bay=a.bays[p.bay]
        local distance=math.sqrt((kart.x-bay.x)^2+(kart.z-bay.z)^2)
        return M.dock_pace(M.cap(session.track,p.s),distance)
    end
    if p.state=="PIT_WAITING" then return math.min(M.cap(session.track,p.s),math.max(0,(p.stop-p.s)*2)) end
    if p.state=="PIT_RELEASE" then return M.cap(session.track,p.s)*math.min(1,(session.clock.time-(p.due-1.5))/1.5)+3 end
    return 0
end
local LANE_PICK={PIT_ENTRY=true,PIT_SPEED_LIMITED=true,PIT_APPROACH=true,PIT_WAITING=true}
-- The compound a stop fits when nobody picks. The racer's own call is made on the road and the believed weather (pick_compound); a human who is being told "RAIN TYRES RECOMMENDED"
-- (the advisor's message about the road) gets exactly that compound as the default, so the message and the lane do not contradict each other (S5-17: the believed weather moved
-- the call away from the message in 16 % of the measured seconds). The person's own press beats both.
M.pick_compound=pick_compound
function M.default_pick(session,id,kart)
    return road_call.compound(session,id,kart) or pick_compound(session,id,kart)
end
-- The compound the stop will fit for a human: its pick, else the default, made ONCE per visit (S5-17): the believed weather moves every few seconds, and a default that was
-- recomputed every second flipped SPEED/RAIN while the lane showed it, so the set that went on was not the one that had been shown. Reset by the next request.
function M.next_set(session,id,kart,p)
    if p.pick then return p.pick end
    if not p.pick_cache then p.pick_cache={time=session.clock.time,value=M.default_pick(session,id,kart)} end
    return p.pick_cache.value
end
-- One press = the next compound the track offers (rain track: SPEED, RAIN; snow track: SPEED, FROST).
function M.cycle_pick(session,id,kart,p)
    local list=session.weather and session.weather.profile and require("game.core.pit.choice").options(session) or tyres.COMPOUNDS
    local current=M.next_set(session,id,kart,p)
    local index=1
    for i,compound in ipairs(list) do if compound==current then index=i end end
    p.pick=list[index%#list+1]
    print(string.format("RIFF_PIT next_set=%s driver=%d",p.pick,id))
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
    -- A press once the lane has the racer (before the stop) picks the NEXT SET: no new binding, the committed stop has no other use for the button.
    if LANE_PICK[p.state] and session.participants and session.participants[id].type=="human" then M.cycle_pick(session,id,kart,p);return end
    if p.state~="RACING" then return end
    p.pick,p.pick_cache=nil,nil
    p.state="PIT_REQUESTED";p.stop,p.bay,p.off,p.wait,p.approach,p.stall,p.nearest=0,0,0,0,0,0,nil;p.near=nil;p.merge_wait,p.merge_hold,p.merge_go=nil,nil,nil
    print(string.format("RIFF_PIT state=PIT_REQUESTED driver=%d",id))
end
-- What the HUD reads for one racer (nil while it races).
local ALIGN_ZONE=6        -- metres from the bay point inside which a kart turned past the stop window is told to straighten
function M.readout(session,kart,id)
    local p=kart.pit
    if not p or p.state=="RACING" then return end
    -- bay_distance: how far the kart still is from its booked box (read only: the HUD says "BRAKE TO STOP" in the last stretch, S5-34 O-139; nothing in the machine reads it)
    local bay=p.state=="PIT_APPROACH" and p.bay and p.bay>0 and session.track.pitlane and M.anchors(session.track).bays[p.bay]
    local distance=bay and bay.x and math.sqrt((kart.x-bay.x)^2+(kart.z-bay.z)^2) or nil
    -- P03: close to the box with the kart turned past the stop window the HUD says so (read only; the machine decides by the pose alone)
    local straighten=distance and distance<=ALIGN_ZONE and math.abs(M.pose(bay,kart).heading)>math.rad(P.stop_heading_deg) or nil
    return {state=p.state,service=p.service or 0,bay=p.bay,slot_id=M.slot_id(session,p),service_done=p.fitted and true or false,held=p.held and true or false,
        bay_distance=distance,straighten=straighten,merge_wait=p.merge_wait or nil,
        pick=id and LANE_PICK[p.state] and session.participants and session.participants[id] and session.participants[id].type=="human" and M.next_set(session,id,kart,p) or nil}
end
return M
