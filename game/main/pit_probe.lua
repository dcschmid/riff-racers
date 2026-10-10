-- Opt-in engine trial of the pit lane (racing.pit_probe="mode=lane,speed=22"), run on the real Bullet ground and walls. Never enabled in normal play.
-- A scripted pilot (pure pursuit along a polyline, like the cut probe) drives one scenario and the run reports what the gates, laps, walls and recovery did:
--   lane     the racing line to the pit entry, the whole lane, the racing line after the exit          main    the same stretch on the racing line only
--   late     the racing line at full speed past the entry (a driver who brakes too late for the lane)   reverse the lane driven backwards from its tail
--   pocket   across the road-side pit wall into the pocket   garage  into the counter wall of the bay row   corner  straight on out of the last corner
--   recover  a crash in the south run followed by the recover key
--   pad      1 = no scripted controls: a Python pilot drives through a virtual gamepad and reads PIT_PAD lines (pit_gamepad_probe.py)
--   noise    amplitude (0..1) of a steering weave that imitates an imprecise analog stick (lane runs only)
--   speed    cruise speed cap (m/s, default 22)    pace  fraction of the authored node speeds (default 1)    start  nodes before the entry (default 8)
local events=require "game.core.audio.events"
local util=require "game.core.math"
local query=require "game.core.track.query"
local pitlane=require "game.core.track.pitlane"
local M={}
local function parse(spec)
    local out={}
    for key,value in string.gmatch(spec,"([%w_]+)=([^,]+)") do out[key]=tonumber(value) or value end
    return out
end
local function main_nodes(track,first,last)
    local line,n,i={},#track.points,first
    while true do
        local p=track.points[i]
        line[#line+1]={x=p.x,z=p.z,speed=p.speed}
        if i==last then break end
        i=i%n+1
    end
    return line
end
local function lane_points(track)
    local line={}
    for _,p in ipairs(track.pitlane.points) do line[#line+1]={x=p.x,z=p.z,speed=p.speed} end
    return line
end
local function reversed(line) local out={};for i=#line,1,-1 do out[#out+1]=line[i] end;return out end
local function lane_frame(track,s)
    local pit=track.pitlane
    for _,sg in ipairs(pit.segments) do
        if s<=sg.s+sg.length then
            local f=(s-sg.s)/sg.length
            return sg.x+sg.dx*sg.length*f,sg.z+sg.dz*sg.length*f,sg.yaw
        end
    end
    local sg=pit.segments[#pit.segments]
    return sg.x+sg.dx*sg.length,sg.z+sg.dz*sg.length,sg.yaw
end
local function gates_before(track,node)
    local last=1
    for i,g in ipairs(track.checkpoints) do if g.node<=node then last=i end end
    return last
end
function M.new(session,spec)
    local o=parse(spec)
    local track,pit=session.track,session.track.pitlane
    local k,d=session.karts[1],session.race.drivers[1]
    local mode=o.mode or "lane"
    local n=#track.points
    local start_node=(pit.entry_node-(o.start or 8)-1)%n+1
    local last_node=(pit.exit_node+22-1)%n+1
    local line,x,z,yaw,gate=nil,nil,nil,nil,nil
    if mode=="lane" then
        line=main_nodes(track,start_node,pit.entry_node)
        for _,p in ipairs(lane_points(track)) do line[#line+1]=p end
        for _,p in ipairs(main_nodes(track,pit.exit_node%n+1,last_node)) do line[#line+1]=p end
        gate=gates_before(track,start_node)
    elseif mode=="main" or mode=="late" then
        line=main_nodes(track,start_node,last_node); gate=gates_before(track,start_node)
    elseif mode=="reverse" then
        line=reversed(lane_points(track)); gate=2
    end
    if line then
        x,z=line[1].x,line[1].z
        yaw=util.atan2(line[2].x-x,line[2].z-z)
    elseif mode=="pocket" then
        local lx,lz,h=lane_frame(track,130); x,z,yaw=lx,lz,h+math.pi/2; gate=23
    elseif mode=="garage" then
        local lx,lz,h=lane_frame(track,pit.bays[3].s); x,z,yaw=lx+math.cos(h)*-1.5,lz-math.sin(h)*-1.5,h-math.pi/2; gate=24
    elseif mode=="corner" then
        local p=track.points[354]; x,z,yaw=p.x,p.z,p.yaw; gate=23
    elseif mode=="recover" then
        local lx,lz,h=lane_frame(track,150); x,z,yaw=lx,lz,h; gate=23
    else error("pit_probe: unknown mode "..tostring(mode)) end
    k.x,k.z,k.y,k.yaw=x,z,.28,yaw
    local speed=o.speed or 22
    if mode=="pocket" or mode=="garage" or mode=="corner" then speed=o.speed or 20 end
    k.vx,k.vz,k.speed=math.sin(yaw)*speed,math.cos(yaw)*speed,speed
    d.last_gate=gate; d.next_gate=gate%#track.checkpoints+1; d.passed=gate-2
    for i=2,#session.karts do
        session.race.drivers[i].finished=true
        session.karts[i].x,session.karts[i].z=3000+i*20,3000
    end
    track.laps=3
    session.race.phase="racing"
    local p={spec=spec,o=o,mode=mode,line=line,speed=o.speed or 22,pace=o.pace or 1,time=0,credited={},gate_time={},walls=0,maxwall=0,recovery=0,
        laps0=d.laps,passed0=d.passed,next0=d.next_gate,min_speed=99}
    events.on(session.bus,"wall_contact",function(data)
        if data.driver_id==1 and (data.impact_speed or 0)>1.5 then p.walls=p.walls+1; p.maxwall=math.max(p.maxwall,data.impact_speed or 0) end
    end)
    events.on(session.bus,"recovery",function(data) if data.driver_id==1 then p.recovery=p.recovery+1 end end)
    print("PIT_PROBE_START "..spec)
    return p
end
function M.controls(p,session,dt)
    local k=session.karts[1]
    if p.o.pad then return nil end        -- the controller probe (tools/validation/pit_gamepad_probe.py) drives the kart through the real input path
    if p.mode=="recover" and p.time>1.5 and not p.pressed then p.pressed=true; return {throttle=0,brake=1,steer=0,drift=false,jump=false,recover=true} end
    if not p.line then
        local hold=p.o.speed or 20
        return {throttle=k.speed<hold and 1 or 0,brake=0,steer=0,drift=false,jump=false}
    end
    local line=p.line
    local best,seg,u0=math.huge,1,0
    for i=1,#line-1 do
        local q,r=line[i],line[i+1]
        local dx,dz=r.x-q.x,r.z-q.z
        local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
        local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
        if dd<best then best,seg,u0=dd,i,u end
    end
    local i,u,remaining=seg,u0,5+k.speed*.14
    local tx,tz,target
    while true do
        local q,r=line[i],line[i+1]
        local len=math.sqrt((r.x-q.x)^2+(r.z-q.z)^2)
        if len*(1-u)>=remaining or i>=#line-1 then
            local t=math.min(1,u+remaining/len); tx,tz=q.x+(r.x-q.x)*t,q.z+(r.z-q.z)*t
            target=(q.speed or 20)+((r.speed or q.speed or 20)-(q.speed or 20))*t; break
        end
        remaining=remaining-len*(1-u); i=i+1; u=0
    end
    target=p.mode=="late" and p.speed or math.min(p.speed,target*p.pace)
    local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
    -- A human with an analog stick is never exact: a slow weave and a late reaction, deterministic (noise=amplitude of the weave).
    if p.o.noise then steer=util.clamp(steer*.7+p.o.noise*math.sin(p.time*2*math.pi/1.7),-1,1) end
    return {throttle=k.speed<target and 1 or 0,brake=k.speed>target+2 and .35 or 0,steer=steer,drift=false,jump=false}
end
function M.check(p,session,dt)
    if p.done then return end
    local k,d,track=session.karts[1],session.race.drivers[1],session.track
    p.time=p.time+dt; p.min_speed=math.min(p.min_speed,k.speed)
    if p.o.pad then
        p.tick=(p.tick or 0)+1
        if p.tick%4==0 then print(string.format("PIT_PAD x=%.3f z=%.3f yaw=%.4f speed=%.2f t=%.2f",k.x,k.z,k.yaw,k.speed,p.time)) end
    end
    if d.passed~=p.passed_last then
        if p.passed_last then p.credited[#p.credited+1]=d.last_gate; p.gate_time[d.last_gate]=session.race.elapsed end
        p.passed_last=d.passed
    end
    local finish
    if p.line then
        local last=p.line[#p.line]
        finish=(k.x-last.x)^2+(k.z-last.z)^2<36 or p.time>(p.o.timeout or 70)
    else
        finish=p.time>(p.mode=="recover" and 4.0 or 5.0)
    end
    if not finish then return end
    p.done=true
    local node,_,dist=query.nearest(track,k.x,k.z,k.y)
    local on_road=dist<=(track.points[node].width or track.width)/2
    local lane=pitlane.contains(track,k.x,k.z,.5) and not on_road
    local lane_time=(p.gate_time[2] and p.gate_time[22]) and p.gate_time[2]-p.gate_time[22] or -1
    print(string.format("PIT_PROBE_RESULT mode=%s credited=%s laps=%d passed=%d next=%d recov=%d walls=%d maxwall=%.1f lane_time=%.2f end_lane=%d end_road=%d end_x=%.1f end_z=%.1f min_speed=%.1f time=%.1f spec=%s",
        p.mode,#p.credited>0 and table.concat(p.credited,"-") or "none",d.laps-p.laps0,d.passed-p.passed0,d.next_gate,p.recovery,p.walls,p.maxwall,lane_time,lane and 1 or 0,on_road and 1 or 0,k.x,k.z,p.min_speed,p.time,p.spec))
    sys.exit(0)
end
return M
