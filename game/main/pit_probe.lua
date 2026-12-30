-- Opt-in engine trial of the pit lane (racing.pit_probe="mode=lane,speed=22"), run on the real Bullet ground and walls. Never enabled in normal play.
-- The numbers that belong to one track's lane (the gates it crosses, the lane positions of the wall scenarios) are spec parameters: tools/validation/pit_probe.py
-- works them out from the track data. The defaults are the Razorline Riot values.
-- A scripted pilot (pure pursuit along a polyline, like the cut probe) drives one scenario and the run reports what the gates, laps, walls and recovery did:
--   lane     the racing line to the pit entry, the whole lane, the racing line after the exit          main    the same stretch on the racing line only
--   late     the racing line at full speed past the entry (a driver who brakes too late for the lane)   reverse the lane driven backwards from its tail
--   pocket   across the road-side pit wall into the pocket   garage  into the counter wall of the bay row   corner  straight on out of the last corner
--   recover  a crash in the south run followed by the recover key
--   pad      1 = no scripted controls: a Python pilot drives through a virtual gamepad and reads PIT_PAD lines (pit_gamepad_probe.py)
--   convoy   n karts (karts=4) as a 2 x 2 group before the entry, every one driven by the shared AI along the AI pit line through the lane (traffic in the lane; needs --config=racing.autoplay=1)
--   noise    amplitude (0..1) of a steering weave that imitates an imprecise analog stick (lane runs only)
--   speed    cruise speed cap (m/s, default 22)    pace  fraction of the authored node speeds (default 1)    start  nodes before the entry (default 8)
--   first / last  the first and the last gate the lane crosses (lane time = last - first)   pocket_s, pocket_gate, garage_bay, garage_gate, corner_node, corner_gate, recover_s, recover_gate
local events=require "game.core.audio.events"
local util=require "game.core.math"
local query=require "game.core.track.query"
local pitlane=require "game.core.track.pitlane"
local bay_path=require "game.core.pit.bay_path"
local pit_manager=require "game.core.pit.manager"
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
        line[#line+1]={x=p.x,z=p.z,y=p.y,speed=p.speed}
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
    local line,x,z,yaw,gate,corner_y=nil,nil,nil,nil,nil,nil
    local convoy
    if mode=="convoy" then
        convoy={n=math.min(o.karts or 4,#session.karts),arrived={},lane_time={},recov=0,contacts=0}
        -- the legacy (route-following) AI like the lap probe: the competitive race AI never drives the pit lane
        local cfg={};for key,value in pairs(session.world.ai) do cfg[key]=value end
        cfg.personalities={}
        for i=1,#session.karts do cfg.personalities[i]={speed=1.0,drift=false,routes={}} end
        session.ai_config=cfg
        -- The AI pit line begins before the entry: the group is handed over there, 8 nodes ahead of the route start. A track whose ramps have solid bodies (palette.masonry) and whose route start lies
        -- within 16 nodes behind a ramp (the Speaker Jump of Iron Chorus: its landing deck is the approach of the pit lane) starts the group after the ramp, not inside its body.
        local lead=8
        if track.palette and track.palette.masonry then
            for _,r in ipairs(track.ramps or {}) do
                local behind=r.node and (pit.ai_route.node-r.node)%n or nil
                if behind and behind>=0 and behind<=16 then lead=2 end
            end
        end
        local base=(pit.ai_route.node-lead-1)%n+1
        convoy.warmup=lead<8 and 2.0 or 0                        -- a group that had to start close behind the route start jostles for a moment: its contacts count from 2 s on
        for i=1,convoy.n do
            local node=(base-2*math.floor((i-1)/2)-1)%n+1
            gate=gates_before(track,node)
            local q=track.points[node]
            local lat=(i%2==1) and -2.2 or 2.2
            local kx,kz=q.x+math.cos(q.yaw)*lat,q.z-math.sin(q.yaw)*lat
            local kart,drv=session.karts[i],session.race.drivers[i]
            kart.x,kart.z,kart.y,kart.yaw=kx,kz,(q.y or 0)+.28,q.yaw
            local v=o.speed or 16
            kart.vx,kart.vz,kart.speed=math.sin(q.yaw)*v,math.cos(q.yaw)*v,v
            drv.finished=false; drv.last_gate=gate; drv.next_gate=gate%#track.checkpoints+1; drv.passed=gate-2
            drv.laps=0
        end
        for i=convoy.n+1,#session.karts do session.race.drivers[i].finished=true; session.karts[i].x,session.karts[i].z=3000+i*20,3000 end
        x,z,yaw=session.karts[1].x,session.karts[1].z,session.karts[1].yaw
    elseif mode=="lane" then
        line=main_nodes(track,start_node,pit.entry_node)
        for _,p in ipairs(lane_points(track)) do line[#line+1]=p end
        for _,p in ipairs(main_nodes(track,pit.exit_node%n+1,last_node)) do line[#line+1]=p end
        gate=gates_before(track,start_node)
    elseif mode=="main" or mode=="late" then
        line=main_nodes(track,start_node,last_node); gate=gates_before(track,start_node)
    elseif mode=="reverse" then
        line=reversed(lane_points(track)); gate=2
    end
    if convoy then
        -- positions are set above
    elseif line then
        x,z=line[1].x,line[1].z
        yaw=util.atan2(line[2].x-x,line[2].z-z)
    elseif mode=="pocket" then
        local lx,lz,h=lane_frame(track,o.pocket_s or 130); x,z,yaw=lx,lz,h+math.pi/2; gate=o.pocket_gate or 23
    elseif mode=="garage" then
        local lx,lz,h=lane_frame(track,pit.bays[o.garage_bay or 3].s); x,z,yaw=lx+math.cos(h)*-1.5,lz-math.sin(h)*-1.5,h-math.pi/2; gate=o.garage_gate or 24
    elseif mode=="corner" then
        local p=track.points[o.corner_node or 354]; x,z,yaw=p.x,p.z,p.yaw; gate=o.corner_gate or 23; corner_y=p.y
    elseif mode=="recover" then
        local lx,lz,h=lane_frame(track,o.recover_s or 150); x,z,yaw=lx,lz,h; gate=o.recover_gate or 23
    else error("pit_probe: unknown mode "..tostring(mode)) end
    if not convoy then
        k.x,k.z,k.y,k.yaw=x,z,(line and line[1].y or corner_y or 0)+.28,yaw       -- on the road surface of the start node (raised on a track whose approach is on a deck)
        local speed=o.speed or 22
        if mode=="pocket" or mode=="garage" or mode=="corner" then speed=o.speed or 20 end
        k.vx,k.vz,k.speed=math.sin(yaw)*speed,math.cos(yaw)*speed,speed
        d.last_gate=gate; d.next_gate=gate%#track.checkpoints+1; d.passed=gate-2
        for i=2,#session.karts do
            session.race.drivers[i].finished=true
            session.karts[i].x,session.karts[i].z=3000+i*20,3000
        end
    end
    if o.groove then k.groove=math.min(o.groove,session.world.groove.maximum) end      -- S5-34: groove to spend, so that the pad's AMPLIFY button can be pressed in the engine
    track.laps=o.laps or 3          -- S5-34: laps=1 lets the first crossing of the line (inside the lane on most tracks) END the race
    session.race.phase="racing"
    local p={convoy=convoy,spec=spec,o=o,mode=mode,line=line,speed=o.speed or 22,pace=o.pace or 1,time=0,credited={},gate_time={},walls=0,maxwall=0,recovery=0,
        laps0=d.laps,passed0=d.passed,next0=d.next_gate,min_speed=99}
    events.on(session.bus,"significant_collision",function(data) if convoy and data.kind=="kart" and data.driver_id==1 and p.time>=convoy.warmup then convoy.contacts=convoy.contacts+1 end end)
    events.on(session.bus,"wall_contact",function(data)
        if (data.driver_id==1 or convoy) and (data.impact_speed or 0)>1.5 then p.walls=p.walls+1; p.maxwall=math.max(p.maxwall,data.impact_speed or 0) end
    end)
    events.on(session.bus,"recovery",function(data)
        if convoy and data.driver_id then convoy.recov=convoy.recov+1 end
        if data.driver_id==1 then
            p.recovery=p.recovery+1
            local q=p.prev or {}                                        -- the state of the previous check, before the respawn moved the kart
            print(string.format("PIT_PROBE_RECOVERY t=%.1f x=%s z=%s speed=%s s=%s",p.time,tostring(q.x and string.format("%.1f",q.x)),tostring(q.z and string.format("%.1f",q.z)),tostring(q.speed and string.format("%.1f",q.speed)),tostring(q.s and string.format("%.1f",q.s))))
        end
    end)
    print("PIT_PROBE_START "..spec)
    if convoy then print(string.format("PIT_PROBE_CONVOY route_node=%s exit_node=%s entry=%d start=%d nodes=%d",tostring(pit.ai_route and pit.ai_route.node),tostring(pit.ai_route and pit.ai_route.exit_node),pit.entry_node,start_node,n)) end
    return p
end
function M.controls(p,session,dt)
    local k=session.karts[1]
    if p.convoy then
        local pit,c=session.track.pitlane,p.convoy
        for i=1,c.n do
            local ai,d=session.ai[i],session.race.drivers[i]
            if not ai.route and pit.ai_route and (pit.ai_route.node-(d.node or 1))%#session.track.points<=1 then
                ai.route,ai.route_entered,ai.route_validated,ai.route_since=pit.ai_route,true,true,session.clock.time
                print(string.format("PIT_PROBE_HANDOFF kart=%d node=%s route_node=%s t=%.1f",i,tostring(d.node),tostring(pit.ai_route.node),p.time))
            end
        end
        return nil                        -- racing.autoplay=1: runtime.step drives every kart with the shared AI, this only hands the lane line over
    end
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
    -- Sprint 6 P03: a driver docking in its bay steers at the bay's own axis and takes the lane's hand-off pace, like the AI does (the stop needs the kart parallel to the lane)
    local pt=k.pit
    if session.track and pt and pt.state=="PIT_APPROACH" and pt.bay>0 and pt.stop-pt.s<7 then
        local bay=pit_manager.anchors(session.track).bays[pt.bay]
        tx,tz=bay_path.dock_aim(bay,k,session.track.pitlane)
        target=math.min(target,pit_manager.dock_pace(99,math.sqrt((k.x-bay.x)^2+(k.z-bay.z)^2)))
    end
    local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
    -- A human with an analog stick is never exact: a slow weave and a late reaction, deterministic (noise=amplitude of the weave).
    if p.o.noise then steer=util.clamp(steer*.7+p.o.noise*math.sin(p.time*2*math.pi/1.7),-1,1) end
    return {throttle=k.speed<target and 1 or 0,brake=k.speed>target+2 and .35 or 0,steer=steer,drift=false,jump=false}
end
function M.check(p,session,dt)
    if p.done then return end
    local k,d,track=session.karts[1],session.race.drivers[1],session.track
    p.time=p.time+dt; p.min_speed=math.min(p.min_speed,k.speed)
    p.prev={x=k.x,z=k.z,speed=k.speed,s=pitlane.progress(track,k.x,k.z)}
    if k.speed<.8 and p.time>3 and not p.stuck_printed then         -- where does a pilot come to a stop? (position and arclength along the lane)
        p.stuck_printed=true
        local s=pitlane.progress(track,k.x,k.z)
        print(string.format("PIT_PROBE_STUCK t=%.1f x=%.2f z=%.2f yaw=%.2f s=%s",p.time,k.x,k.z,k.yaw,s and string.format("%.1f",s) or "off"))
    end
    if p.o.pad and k.tyres and not p.tyre_set then      -- S5-34: opt-in start state of the rubber (wear=<condition>, cmp=dry|wet|snow), for the pictures of the advisor's messages
        p.tyre_set=true
        if p.o.wear then k.tyres.condition=p.o.wear end
        if p.o.cmp then k.tyres.compound=p.o.cmp end
    end
    if p.o.pad and d.finished and not p.fin_logged then      -- S5-34: the race ended under the pilot (laps=1); the game pauses itself right after, so this is the last line the fixture prints
        p.fin_logged=true
        print(string.format("PIT_PAD_FINISH st=%s bay=%d set=%d speed=%.2f t=%.2f",k.pit and k.pit.state or "RACING",k.pit and k.pit.bay or 0,k.tyres and k.tyres.set or 0,k.speed,p.time))
    end
    if p.o.pad then
        p.tick=(p.tick or 0)+1
        -- S5-34: the stop's own state rides along (the Python pilot of pit_gamepad_probe.py presses the PIT button and follows the bay route from it); old readers match the first five fields only.
        local pt=k.pit
        if pt and pt.bay>0 and p.route_bay~=pt.bay then
            p.route_bay=pt.bay
            local points={}
            for _,q in ipairs(bay_path.route(track,pt.bay).points) do points[#points+1]=string.format("%.2f:%.2f:%.1f",q.x,q.z,q.speed or 15) end
            local anchor=pit_manager.anchors(track).bays[pt.bay]
            print(string.format("PIT_ROUTE bay=%d bx=%.2f bz=%.2f %s",pt.bay,anchor.x,anchor.z,table.concat(points,";")))
        end
        if p.tick%4==0 then
            local ty,ed=k.tyres,pit_manager.entry_distance(session,k)
            print(string.format("PIT_PAD x=%.3f z=%.3f yaw=%.4f speed=%.2f t=%.2f st=%s bay=%d cond=%.3f cmp=%s fit=%d set=%d dr=%d fin=%d rt=%.2f gr=%.2f dist=%s",k.x,k.z,k.yaw,k.speed,p.time,pt and pt.state or "RACING",pt and pt.bay or 0,
                ty and ty.condition or 1,ty and ty.compound or "none",pt and pt.fitted and 1 or 0,ty and ty.set or 0,k.drifting and 1 or 0,d.finished and 1 or 0,k.remix_time or 0,k.groove or 0,ed and string.format("%.1f",ed) or "nil"))
        end
    end
    if d.passed~=p.passed_last then
        if p.passed_last then p.credited[#p.credited+1]=d.last_gate; p.gate_time[d.last_gate]=session.race.elapsed end
        p.passed_last=d.passed
    end
    local finish
    if p.convoy then
        local pit,c=track.pitlane,p.convoy
        local last=pit.points[#pit.points]
        local all=true
        for i=1,c.n do
            local ki=session.karts[i]
            local nd,_,dd=query.nearest(track,ki.x,ki.z,ki.y)
            if pitlane.contains(track,ki.x,ki.z,.5) and dd>(track.points[nd].width or track.width)/2 then c.lane_time[i]=(c.lane_time[i] or 0)+dt end
            if not c.arrived[i] and (ki.x-last.x)^2+(ki.z-last.z)^2<64 then c.arrived[i]=p.time end
            if not c.arrived[i] then all=false end
        end
        finish=all or p.time>(p.o.timeout or 80)
    elseif p.line then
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
    -- Held: still inside the racing barrier line (road plus shoulder, a metre of kart body) and not in the lane. A kart that scrapes along a barrier at a shallow angle (a gentle last corner)
    -- stays on the shoulder instead of bouncing back onto the asphalt; it was held all the same.
    local held=dist<=(track.points[node].width or track.width)/2+(track.points[node].shoulder or track.shoulder)+1 and not lane
    local convoy_text=""
    if p.convoy then
        local c,arrived,least=p.convoy,0,math.huge
        for i=1,c.n do
            if c.arrived[i] then arrived=arrived+1 end
            least=math.min(least,c.lane_time[i] or 0)
        end
        convoy_text=string.format(" karts=%d arrived=%d contacts=%d recov_all=%d in_lane=%.1f",c.n,arrived,c.contacts,c.recov,least)
    end
    local first,last=p.o.first or 22,p.o.last or 2
    local lane_time=(p.gate_time[last] and p.gate_time[first]) and p.gate_time[last]-p.gate_time[first] or -1
    print(string.format("PIT_PROBE_RESULT mode=%s credited=%s laps=%d passed=%d next=%d recov=%d walls=%d maxwall=%.1f lane_time=%.2f end_lane=%d end_road=%d end_held=%d end_x=%.1f end_z=%.1f min_speed=%.1f time=%.1f spec=%s",
        p.mode,#p.credited>0 and table.concat(p.credited,"-") or "none",d.laps-p.laps0,d.passed-p.passed0,d.next_gate,p.recovery,p.walls,p.maxwall,lane_time,lane and 1 or 0,on_road and 1 or 0,held and 1 or 0,k.x,k.z,p.min_speed,p.time,p.spec)..convoy_text)
    sys.exit(0)
end
return M
