-- Explicit startup-only fixtures. No remote write command, no personality/physics changes.
local build=require "game.core.build_info"
local controller=require "game.core.kart.controller"
local query=require "game.core.track.query"
local observe=require "game.main.qa_observe"
local M={}
local function at_node(s,id,node,speed)
    local point=s.track.points[node]
    controller.reset(s.karts[id],query.spawn(s.track,node,0))
    local k=s.karts[id]
    k.vx,k.vz,k.speed=math.sin(point.yaw)*speed,math.cos(point.yaw)*speed,speed
    local gate=1
    for i,g in ipairs(s.track.checkpoints) do if g.node<=node then gate=i end end
    local d=s.race.drivers[id]
    d.last_gate,d.next_gate,d.passed=gate,gate%#s.track.checkpoints+1,gate-1
end
local function in_lane(s,id,station)
    for _,seg in ipairs(s.track.pitlane.segments) do
        if station>=seg.s and station<=seg.s+seg.length then
            local x,z=seg.x+seg.dx*(station-seg.s),seg.z+seg.dz*(station-seg.s)
            at_node(s,id,query.nearest(s.track,x,z),0)
            local k=s.karts[id];k.x,k.y,k.z,k.yaw=x,.28,z,seg.yaw
            return k
        end
    end
    error("QA station outside the authored pit lane")
end
function M.new(s)
    if not build.is_development() then return nil end
    local name=build.dev_config("racing.qa_scenario","")
    if name=="" then return nil end
    assert(s.track.id=="iron_chorus","QA startup fixtures currently support Iron Chorus")
    assert(#s.karts==12 and s.difficulty.id=="headliner","QA fixture needs the production twelve-driver Headliner field")
    assert(name=="pitstop" or name=="overtake" or name=="ai_pitstop" or name=="pit_queue","Unknown QA scenario")
    local actor=name=="pitstop" and 1 or 2
    local options
    if name=="overtake" then
        for i,entry in ipairs(s.entries) do if entry.driver=="jax_monroe" then actor=i end end
        assert(actor,"QA passing fixture requires Jax Monroe in the real roster")
    end
    if name=="pitstop" then
        at_node(s,actor,s.track.pitlane.entry_node,12)
        -- Set the initial pose at the authored entry, not a service bay. All later motion is runtime-owned.
        local p=s.track.pitlane.points[1];local k=s.karts[actor]
        k.x,k.z,k.yaw=p.x,p.z,s.track.pitlane.segments[1].yaw
        k.y=.28;k.vx,k.vz=math.sin(k.yaw)*12,math.cos(k.yaw)*12
        k.tyres=require("game.core.pit.tyres").new("dry");k.tyres.condition=.2
    elseif name=="ai_pitstop" then
        at_node(s,actor,(s.track.pitlane.ai_route.node-3)%#s.track.points+1,12)
        -- Declared partial-race fixture: the unchanged seed-731 strategy is due a stop on completed lap five.
        local d=s.race.drivers[actor];d.laps=5;d.passed=d.passed+5*#s.track.checkpoints
        if build.dev_config("racing.cap_convoy","0")=="1" then
            for id=3,4 do
                at_node(s,id,(s.track.pitlane.ai_route.node-3-(id-2)*3)%#s.track.points+1,12)
                local other=s.race.drivers[id];other.laps=5;other.passed=other.passed+5*#s.track.checkpoints
            end
        end
    elseif name=="pit_queue" then
        local pit=require "game.core.pit.manager"
        local last=#s.pit.anchors.bays;local station=s.pit.anchors.bays[last].s
        local lead=in_lane(s,3,station);lead.pit=pit.new()
        local duration=require("game.content.foundation.pitstop").pitstop.service_time_max
        lead.pit.state,lead.pit.bay,lead.pit.s="PIT_SERVICING",last,station
        lead.pit.duration,lead.pit.due,lead.pit.service=duration,s.clock.time+duration,0
        s.pit.busy[last]=3
        local k=in_lane(s,actor,station-8)
        k.tyres=require("game.core.pit.tyres").new("dry");k.tyres.condition=.2
        pit.request(s,actor,k) -- initial requested queue condition; all later booking/service is runtime-owned
        options={leader=3,target_bay=last}
    else
        -- A coasting human ahead of an ordinary AI, on the authored start straight.
        local node=s.track.checkpoints[1].node+8
        at_node(s,actor,node,22);at_node(s,1,node+2,10)
    end
    s.race.phase="racing"
    local q=observe.new(s,name,actor,options)
    s.qa_observation=q
    if name=="pitstop" then
        -- Reuse the existing native pit probe's analog-input pilot. Request comes from the real T binding.
        local line={};for i,p in ipairs(s.track.pitlane.points) do line[i]=p end
        for i=1,8 do line[#line+1]=s.track.points[(s.track.pitlane.exit_node+i-1)%#s.track.points+1] end
        q.pilot={line=line,o={},mode="lane",speed=19,pace=1,time=0}
    end
    return q
end
function M.controls(q,s,base,dt)
    if not q.pilot then return base end
    q.pilot.time=q.time or 0
    local p=s.karts[1].pit
    if p and p.bay>0 then q.pilot.line=require("game.core.pit.bay_path").route(s.track,p.bay).points end
    local result=require("game.main.pit_probe").controls(q.pilot,s,dt)
    if p and p.state=="PIT_APPROACH" and p.stop-p.s<7 then
        local k=s.karts[1];local bay=s.pit.anchors.bays[p.bay]
        local ax,az=require("game.core.pit.bay_path").dock_aim(bay,k,s.track.pitlane)      -- Sprint 6 P03: along the bay's axis, as the AI docks (the stop needs the kart parallel to the lane)
        result.steer=math.max(-1,math.min(1,require("game.core.math").angle(math.atan2(ax-k.x,az-k.z)-k.yaw)*2))
    end
    result.pit=base.pit
    -- Opt-in media fixture: a single ordinary pit action. All booking, braking,
    -- service and merge still run through the production machine and pilot.
    if build.dev_config("racing.cap_request","0")=="1" and not q.capture_requested then
        q.capture_requested=true;result.pit=true
    end
    return result
end
return M
