-- Test observations only. This module never moves a kart or changes an AI decision.
local events=require "game.core.audio.events"
local pit_data=require "game.content.foundation.pitstop"
local M={}
local function record(q,s,label)
    if #q.history>=48 then q.status="FAILED";q.reason="Scenario trace exceeded its bounded history";return end
    local k,a,d=s.karts[q.actor],s.ai[q.actor],s.race.drivers[q.actor]
    local p=k.pit
    local row={time=s.race.elapsed,event=label,pit=p and p.state,ai=a.state,target=a.target,
        x=k.x,y=k.y,z=k.z,speed=k.speed,laps=d.laps,passed=d.passed,
        bay=p and p.bay,station=p and p.s,condition=k.tyres and k.tyres.condition,
        attempts=a.stats.overtakes_attempted or 0,completed=a.stats.overtakes_completed or 0,aborted=a.stats.passes_aborted or 0}
    row.route=a.route and a.route.id
    if q.leader then
        row.owner=s.pit.busy[q.target_bay]
        row.leader_state=s.karts[q.leader].pit.state
    end
    q.history[#q.history+1]=row
    print("QA_SCENARIO "..json.encode(row))
end
local function fail(q,reason) q.status="FAILED";q.reason=reason end
function M.new(s,name,id,options)
    local q={name=name,actor=id,status="RUNNING",history={},seen={},services=0,recoveries=0,
        started=s.race.elapsed,passed_before=s.race.drivers[id].passed,last_passed=s.race.drivers[id].passed}
    q.initial_laps=s.race.drivers[id].laps
    q.leader,q.target_bay=options and options.leader,options and options.target_bay
    events.on(s.bus,"recovery",function(data) if data.driver_id==id or data.driver_id==q.leader then q.recoveries=q.recoveries+1 end end)
    record(q,s,"fixture_initial_pose")
    return q
end
function M.check(q,s)
    if q.status~="RUNNING" then return end
    local k,a,d=s.karts[q.actor],s.ai[q.actor],s.race.drivers[q.actor]
    q.time=s.race.elapsed-q.started
    if #s.karts~=12 or d.finished or k.x~=k.x or k.z~=k.z or q.recoveries>0 then fail(q,"Invalid field, finish, pose or recovery");return end
    if d.passed-q.last_passed>1 then fail(q,"More than one checkpoint credited in one fixed step");return end
    q.last_passed=d.passed
    if q.name~="overtake" then
        local p=k.pit
        if a.route and a.route.kind=="pit" and a.route.id==s.track.pitlane.id then q.route_seen=true end
        if q.leader then
            local lp=s.karts[q.leader].pit
            if lp.state~=q.previous_leader then q.previous_leader=lp.state;record(q,s,"leader:"..lp.state) end
            if p and p.state=="PIT_WAITING" then
                q.waited=true
                if p.bay~=0 then fail(q,"Waiting kart owns a bay prematurely") end
            end
            if p and p.bay>0 and (p.state=="PIT_APPROACH" or p.state=="PIT_STOPPED" or p.state=="PIT_SERVICING") then
                if s.pit.busy[p.bay]~=q.actor then fail(q,"Active bay ownership was lost during handoff") end
                if p.bay==q.target_bay then q.acquired=true end
            end
        end
        if p and p.state~=q.previous then
            q.previous=p.state;q.seen[p.state]=true;record(q,s,p.state)
        end
        if p and p.state=="PIT_WAITING" and p.s>s.pit.anchors.bays[#s.pit.anchors.bays].s+1 then
            fail(q,"Requested service only after all authored service bays had been passed")
        end
        if p and p.fitted and not q.fitted then
            q.fitted=true;q.services=q.services+1;record(q,s,"tyres_fitted")
            if k.tyres.condition<.99 then fail(q,"Service did not fit fresh tyres") end
        end
        if p and (p.state=="PIT_STOPPED" or p.state=="PIT_SERVICING") then
            if k.speed>pit_data.pitstop.stop_speed+.05 then fail(q,"Kart is moving during stationary service") end
        end
        if p and p.state=="RACING" and q.seen.PIT_MERGE then
            local required={"PIT_APPROACH","PIT_STOPPED","PIT_SERVICING","PIT_RELEASE","PIT_EXIT","PIT_MERGE"}
            if q.name~="pit_queue" then required[#required+1]="PIT_REQUESTED";required[#required+1]="PIT_ENTRY";required[#required+1]="PIT_SPEED_LIMITED" end
            for _,name in ipairs(required) do
                if not q.seen[name] then fail(q,"Missing pit state "..name) end
            end
            for _,owner in pairs(s.pit.busy) do if owner==q.actor then fail(q,"Bay reservation leaked after merge") end end
            if q.services~=1 then fail(q,"Service/stop did not complete exactly once") end
            if q.name~="pitstop" and not q.route_seen then fail(q,"AI never followed the authored pit route") end
            if q.leader and (not q.waited or not q.acquired) then fail(q,"Queue did not wait for and acquire its viable bay") end
            if q.status=="RUNNING" then q.status="PASSED";record(q,s,"pitstop_complete") end
        end
    else
        local label=a.state..":"..tostring(a.target)
        local completed=a.stats.overtakes_completed or 0
        local finished_target=q.active_target
        if label~=q.previous then q.previous=label;record(q,s,label) end
        if a.state=="OVERTAKE" then q.active_target=a.target end
        if completed>(q.last_completed or 0) and finished_target==1 and a.state~="OVERTAKE" and q.status=="RUNNING" then
            local gap=(k.track_distance-s.karts[1].track_distance+s.track.length/2)%s.track.length-s.track.length/2
            q.clearance=gap
            if gap>4 then q.status="PASSED";record(q,s,"pass_complete") end
        end
        if a.state~="OVERTAKE" then q.active_target=nil end
        q.last_completed=completed
    end
    if q.time>60 then fail(q,"Scenario deadline exceeded without a complete observed result") end
end
function M.snapshot(s)
    local q=s.qa_observation
    if not q then return nil end
    local history={};for i,row in ipairs(q.history) do local copy={};for k,v in pairs(row) do copy[k]=v end;history[i]=copy end
    return {name=q.name,actor=q.actor,status=q.status,reason=q.reason,time=q.time,services=q.services,
        recoveries=q.recoveries,passed_before=q.passed_before,clearance=q.clearance,history=history,
        leader=q.leader,target_bay=q.target_bay,waited=q.waited,acquired=q.acquired,route_seen=q.route_seen,initial_laps=q.initial_laps}
end
return M
