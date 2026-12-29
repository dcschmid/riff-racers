-- Opt-in engine trial of one shortcut route with a jump (racing.cut_probe="speed=22,lateral=0,yaw=0,blind=0"), run on the real Bullet ground:
-- the kart starts `back` metres before the route mouth with the given speed, lateral offset (m, right+) and heading error (rad), is steered
-- along the route polyline like the AI does, and the trial reports how the jump ended. Never enabled in normal play (tools/validation/cut_probe.py).
--   speed    approach speed held by the pilot (m/s)       lateral  start offset from the route line (m, right+)
--   yaw      heading error at the start (rad)             blind    stop steering from this chord distance on (m); the heading error then stays
--   sighted  take the wheel back from this chord distance on (m): a blind run over the whole route is a straight line, and the Overdrive Deck's tail follows the road (R02-T06)
--   boost    1 = a boost (drift tier or pad) of 9 m/s for 1.2 s is applied at the start
--   round    1 = the pilot drives round the heat fields of the route, on the half of the lane that is never hot (F05-T06, the Lava Vent Bypass); without it he holds the middle and meets them; `clock` says which of them glow
--   route    route id (default: the first route of the track)            back  metres between the start and the route mouth (default 36)
--   mouth    road node of the route mouth when the route itself starts further up the road (Thunderforge's bridge, T04-T15): start, `blind`, `sighted` and every reported distance count from there, and the
--            pilot steers at the line from there on (following the piece before it, he would straighten out the heading error of the trial)
--   runup    start on the straight line of the jump's run-up, extended back this far (m) before its first point: a route with a lead (Frostfire, F05-T15) bends before the run-up, and a blind
--            trial from its first point would aim beside the ramp because of the bend, not because of its own heading error
--   after    1 = time the next mandatory gate: a fall into the pit is recovered at once (the best case of a deliberate fall) and, after the verdict,
--            the race AI drives the safe loop; the result carries `gate_t`, the seconds from the start until that gate is credited
--   mode     safe = no route at all: the race AI drives the safe loop from the same start (the reference time for `after`)
--   pad      1 = no scripted controls: a Python pilot drives through a virtual gamepad and reads CUT_PAD lines (tools/validation/cut_gamepad_probe.py)
--   trace    1 = one CUT_TRACE line per tick while the kart is on or over the elevated part of the route (T04-T07: the flight, the landing, any step in height)
--   start_node, end_node   racing-line run for the pad pilot (no route): the kart starts on that node at `speed`, the run ends at `end_node` (CUT_LINE_RESULT)
local events=require "game.core.audio.events"
local util=require "game.core.math"
local controller=require "game.core.kart.controller"
local ai_driver=require "game.core.ai.driver"
local M={}
local function parse(spec)
    local out={}
    for key,value in string.gmatch(spec,"([%w_]+)=([^,]+)") do out[key]=tonumber(value) or value end
    return out
end
local function find(track,id)
    for _,r in ipairs(track.shortcuts or {}) do if id==nil or r.id==id then return r end end
    error("cut_probe: no such route "..tostring(id))
end
-- Racing-line run: where the pad pilot starts and which gates it must credit on the way (Knife Alley, the finale ...).
local function line_run(session,o,spec)
    local track,k,d=session.track,session.karts[1],session.race.drivers[1]
    local a=track.points[o.start_node]
    k.x,k.z,k.y,k.yaw=a.x,a.z,(a.y or 0)+.28,a.yaw
    local speed=o.speed or 20
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    local gate=1
    for i,g in ipairs(track.checkpoints) do if g.node<=o.start_node then gate=i end end
    d.last_gate=gate; d.next_gate=gate%#track.checkpoints+1; d.passed=gate-2
    for i=2,#session.karts do
        session.race.drivers[i].finished=true
        session.karts[i].x,session.karts[i].z=3000+i*20,3000
    end
    track.laps=3
    session.race.phase="racing"
    if o.clock then session.clock.time=o.clock end
    local p={spec=spec,o=o,line=true,time=0,tick=0,credited={},walls=0,recovery=0,last=d.passed,goal=track.points[o.end_node]}
    events.on(session.bus,"wall_contact",function(data)
        if data.driver_id==1 and (data.impact_speed or 0)>1.5 then
            p.walls=p.walls+1
            -- R02-T08: where and how hard (a count alone cannot tell a cheek graze from a barrier hit); the first three only
            if p.walls<=3 then print(string.format("CUT_LINE_WALL t=%.2f impact=%.1f tangent=%.1f contact=%s at=%.1f,%.1f,%.1f kart=%.1f,%.1f,%.1f",p.time,data.impact_speed,data.tangent_speed or 0,tostring(data.contact_id),data.px or 0,data.py or 0,data.pz or 0,session.karts[1].x,session.karts[1].y,session.karts[1].z)) end
        end
    end)
    events.on(session.bus,"recovery",function(data) if data.driver_id==1 then p.recovery=p.recovery+1; p.rec=string.format("%s@%.1f,%.1f,%s,t%.1f",tostring(data.reason),data.x or 0,data.z or 0,tostring(data.surface),p.time) end end)
    -- What the jumps of a racing-line run did (Sprint 5 S5-21, tools/validation/ramp_probe.py): takeoffs, the first landing's zone and quality, the first flight's air time and touch-down impact.
    p.jumps,p.landings=0,{}
    events.on(session.bus,"jump",function(data) if data.driver_id==1 then p.jumps=p.jumps+1; p.ramp=p.ramp or data.ramp_id; p.tx=p.tx or session.karts[1].x; p.tz=p.tz or session.karts[1].z end end)
    p.hazards={}
    events.on(session.bus,"hazard_hit",function(data) if data.driver_id==1 then p.hazards[#p.hazards+1]=string.format("%s@%.1f",tostring(data.hazard_id),p.time) end end)
    events.on(session.bus,"jump_landing",function(data) if data.driver_id==1 then p.landings[#p.landings+1]=tostring(data.zone_id)..":"..tostring(data.quality) end end)
    events.on(session.bus,"land",function(data) if data.driver_id==1 and p.jumps>0 and not p.air then p.air,p.impact=data.airtime,data.impact_speed; p.lx,p.lz=session.karts[1].x,session.karts[1].z end end)
    print("CUT_PROBE_START "..spec)
    return p
end
-- The path of a trial with `runup`: from a point on the extended straight line of the run-up through the points of the run-up, the jump and the landing.
local function from_runup(route,distance)
    local pts,last=route.points,nil
    for i,q in ipairs(pts) do if q.air then last=i-1; break end end
    assert(last and last>1,"cut_probe: runup needs a jump with a run-up")
    local function yaw(i) return util.atan2(pts[i+1].x-pts[i].x,pts[i+1].z-pts[i].z) end
    local first=last
    while first>1 and math.abs(util.angle(yaw(first-1)-yaw(last)))<.02 do first=first-1 end
    local q,h=pts[first],yaw(last)
    local path={{x=q.x-math.sin(h)*distance,z=q.z-math.cos(h)*distance,y=q.y}}
    for i=first,#pts do path[#path+1]=pts[i] end
    return path
end
-- The line of the pilot who drives round the heat fields: a point every 2.5 m, moved 2.3 m to the free half from 9 m before each field to its end.
local function round_heat(track,route,path)
    local fields,out={}, {}
    local function nearest(x,z)
        local best,at,s=math.huge,0,0
        for i=1,#path-1 do
            local q,r=path[i],path[i+1]
            local dx,dz=r.x-q.x,r.z-q.z
            local len=math.sqrt(dx*dx+dz*dz)
            local u=util.clamp(((x-q.x)*dx+(z-q.z)*dz)/(len*len),0,1)
            local d=(x-q.x-dx*u)^2+(z-q.z-dz*u)^2
            if d<best then best,at=d,s+len*u end
            s=s+len
        end
        return at
    end
    for _,h in ipairs(track.timed_hazards or {}) do
        if h.kind=="grate" and h.route==route.id and not h.carry then local s=nearest(h.x,h.z); fields[#fields+1]={s-h.length/2-9,s+h.length/2+1,-h.side*2.3} end
    end
    local s=0
    for i=1,#path-1 do
        local q,r=path[i],path[i+1]
        local yaw,len=util.atan2(r.x-q.x,r.z-q.z),math.sqrt((r.x-q.x)^2+(r.z-q.z)^2)
        for step=0,math.max(1,math.floor(len/2.5))-1 do
            local u=step/math.max(1,math.floor(len/2.5))
            local side=0
            for _,f in ipairs(fields) do if s+len*u>=f[1] and s+len*u<=f[2] then side=f[3] end end
            out[#out+1]={x=q.x+(r.x-q.x)*u+math.cos(yaw)*side,z=q.z+(r.z-q.z)*u-math.sin(yaw)*side}
        end
        s=s+len
    end
    out[#out+1]=path[#path]
    return out
end
function M.new(session,spec)
    local o=parse(spec)
    local track=session.track
    if o.start_node then return line_run(session,o,spec) end
    local route=find(track,o.route)
    local a,b=route.points[1],route.points[2]
    a=o.mouth and track.points[o.mouth] or a
    local path={a}
    for i=2,#route.points do path[i]=route.points[i] end
    if o.runup then path=from_runup(route,o.runup); a,b=path[1],path[2] end
    if o.round then path=round_heat(track,route,path) end
    local yaw0=util.atan2(b.x-a.x,b.z-a.z)
    local k,d=session.karts[1],session.race.drivers[1]
    local back,lateral=o.back or 36,o.lateral or 0
    k.x=a.x-math.sin(yaw0)*back+math.cos(yaw0)*lateral
    k.z=a.z-math.cos(yaw0)*back-math.sin(yaw0)*lateral
    k.y=(a.y or 0)+.28
    k.yaw=yaw0+(o.yaw or 0)
    local speed=o.speed or 22
    k.vx,k.vz,k.speed=math.sin(k.yaw)*speed,math.cos(k.yaw)*speed,speed
    if o.boost==1 then controller.boost(k,9,1.2) end
    for i=2,#session.karts do
        session.race.drivers[i].finished=true
        session.karts[i].x,session.karts[i].z=3000+i*20,3000
    end
    d.last_gate=route.entry_gate-1; d.next_gate=route.entry_gate; d.passed=route.entry_gate-2
    session.race.phase="racing"
    if o.clock then session.clock.time=o.clock end          -- T04-T06: the run starts at this moment of the timed hazards
    local p={spec=spec,o=o,route=route,path=path,yaw0=yaw0,ux=math.sin(yaw0),uz=math.cos(yaw0),a=a,time=0,tick=0,
        after=o.after==1 or o.mode=="safe",safe=o.mode=="safe",gate=route.entry_gate,
        result={jumps=0,lands=0,complete=0,failed=0,recovery=0,walls=0,min_y=99,max_y=-99}}
    for i=1,#route.points-1 do                      -- where the landing platform starts (chord distance from the mouth)
        local q,r=route.points[i],route.points[i+1]
        if q.air and not r.air then p.platform_s=(r.x-a.x)*p.ux+(r.z-a.z)*p.uz end
    end
    if p.safe then                                  -- the reference run: the same start, no route for the AI
        local persona=session.ai_config and session.ai_config.personalities and session.ai_config.personalities[1]
        if type(persona)=="table" then persona.routes={} end
    end
    local function on(name,f) events.on(session.bus,name,function(data) if data.driver_id==1 then f(data) end end) end
    on("jump",function() p.result.jumps=p.result.jumps+1; p.takeoff={s=p.s,v=session.karts[1].speed,t=p.time,y=session.karts[1].y} end)
    on("land",function(data) p.result.lands=p.result.lands+1; if p.takeoff and not p.landing then p.landing={s=p.s,v=session.karts[1].speed,t=p.time,airtime=data.airtime,impact=data.impact_speed} end end)
    on("special_route_complete",function() p.result.complete=p.result.complete+1; p.ended=p.ended or p.time end)
    on("special_route_failed",function(data) print(string.format("CUT_PROBE_FAIL s=%.1f reason=%s impact=%.1f",p.s or -1,tostring(data.reason),data.impact or 0)); p.result.failed=p.result.failed+1; p.result.reason=data.reason; p.ended=p.ended or p.time end)
    on("recovery",function() p.result.recovery=p.result.recovery+1; p.ended=p.ended or p.time end)
    p.hazards={}        -- S5-24: which timed hazards touched the kart on the run (ids with the fixture time), as in the racing-line mode
    on("hazard_hit",function(data) p.hazards[#p.hazards+1]=string.format("%s@%.1f",tostring(data.hazard_id),p.time) end)
    on("grate_enter",function(data) print(string.format("CUT_PROBE_FIELD %s t=%.2f s=%.1f",tostring(data.hazard_id),p.time,p.s or -1)) end)          -- T04-T06: the kart met a live field (the wind on a route deck)
    on("wall_contact",function(data)
        -- Only contacts before the verdict count: after a completed route the scripted pilot drives on into the far barrier of the main road.
        if not p.ended and (data.impact_speed or 0)>2 then
            p.result.walls=p.result.walls+1
            if p.result.walls<=3 then print(string.format("CUT_PROBE_WALL s=%.1f impact=%.1f contact=%s",p.s or -1,data.impact_speed,tostring(data.contact_id))) end
        end
    end)
    print("CUT_PROBE_START "..spec)
    return p
end
local function race_ai(session,dt)
    local d=session.race.drivers[1]
    return ai_driver.step(session.ai[1],session.karts[1],session.track,session.karts,session.ai_config,d.laps,session.clock.time,d,dt,session.profiles[1])
end
function M.controls(p,session,dt)
    local k=session.karts[1]
    if p.line then return nil end                   -- a racing-line run has no route: the gamepad pilot drives it
    p.s=(k.x-p.a.x)*p.ux+(k.z-p.a.z)*p.uz
    if p.o.pad then return nil end                  -- the gamepad pilot drives through the real input path
    if p.after then
        if p.safe or p.ended then return race_ai(session,dt) end
        -- A kart whose first landing lies short of the landing platform fell into the pit. The driver recovers it at once: the quickest possible way
        -- out, shorter than any human reaction.
        if p.landing and p.platform_s and p.landing.s<p.platform_s-1 and p.result.complete==0 then
            return {throttle=0,brake=0,steer=0,drift=false,jump=false,recover=true}
        end
    end
    local best,seg,u0=math.huge,1,0
    for i=1,#p.path-1 do
        local q,r=p.path[i],p.path[i+1]
        local dx,dz=r.x-q.x,r.z-q.z
        local u=util.clamp(((k.x-q.x)*dx+(k.z-q.z)*dz)/(dx*dx+dz*dz),0,1)
        local dd=(k.x-q.x-dx*u)^2+(k.z-q.z-dz*u)^2
        if dd<best then best,seg,u0=dd,i,u end
    end
    local i,u,remaining=seg,u0,5+k.speed*.12
    local tx,tz
    while true do
        local q,r=p.path[i],p.path[i+1]
        local len=math.sqrt((r.x-q.x)^2+(r.z-q.z)^2)
        if len*(1-u)>=remaining or i>=#p.path-1 then
            local t=math.min(1,u+remaining/len); tx,tz=q.x+(r.x-q.x)*t,q.z+(r.z-q.z)*t; break
        end
        remaining=remaining-len*(1-u); i=i+1; u=0
    end
    local steer=util.clamp(util.angle(util.atan2(tx-k.x,tz-k.z)-k.yaw)*2,-1,1)
    if p.o.blind and p.s>=p.o.blind and not (p.o.sighted and p.s>=p.o.sighted) then steer=0 end
    local target=p.o.target or p.o.speed or 22
    return {throttle=k.speed<target and 1 or 0,brake=k.speed>target+2 and .35 or 0,steer=steer,drift=false,jump=false}
end
function M.check(p,session,dt)
    if p.done then return end
    local k=session.karts[1]
    p.time=p.time+dt; p.tick=p.tick+1
    if p.o.pad and p.tick%4==0 then
        local cam=go.get_position("/camera")            -- S5-24 (O-101): where the chase camera really stands (appended last, the readers match the leading fields)
        print(string.format("CUT_PAD x=%.3f z=%.3f yaw=%.4f speed=%.2f t=%.2f rec=%d cam=%.2f,%.2f,%.2f ky=%.2f",k.x,k.z,k.yaw,k.speed,p.time,p.result and p.result.recovery or p.recovery or 0,cam.x,cam.y,cam.z,k.y))
    end
    if p.o.trace and p.s and p.s>30 and p.s<125 then
        print(string.format("CUT_TRACE t=%.3f s=%.2f l=%.2f y=%.3f vy=%.2f v=%.2f g=%d rec=%d",p.time,p.s,(k.x-p.a.x)*p.uz-(k.z-p.a.z)*p.ux,k.y,k.vy or 0,k.speed,k.grounded and 1 or 0,p.result.recovery))
    end
    if p.line then
        -- F05-T08: how far the ground model lifted the kart at the touch-down of its first jump (the same measure as for a route, below)
        if p.air and not p.lift and p.before then p.lift=math.max(0,k.y-(p.before.y+p.before.vy*dt)) end
        p.before=not k.grounded and {y=k.y,vy=k.vy or 0} or p.air and p.before or nil
        if k.y<(p.low or math.huge) then p.low=k.y end
        local d=session.race.drivers[1]
        if d.passed~=p.last then p.credited[#p.credited+1]=d.last_gate; p.last=d.passed end
        if (k.x-p.goal.x)^2+(k.z-p.goal.z)^2>=36 and p.time<(p.o.timeout or 60) then return end
        p.done=true
        print(string.format("CUT_LINE_RESULT credited=%s recov=%d walls=%d reached=%d time=%.1f spec=%s jumps=%d ramp=%s landing=%s air=%s impact=%s take=%s,%s land=%s,%s rec=%s hazards=%s lift=%s low=%.1f",#p.credited>0 and table.concat(p.credited,"-") or "none",
            p.recovery,p.walls,(k.x-p.goal.x)^2+(k.z-p.goal.z)^2<36 and 1 or 0,p.time,p.spec,p.jumps,tostring(p.ramp),#p.landings>0 and p.landings[1] or "none",
            p.air and string.format("%.2f",p.air) or "-",p.impact and string.format("%.1f",p.impact) or "-",
            p.tx and string.format("%.2f",p.tx) or "-",p.tz and string.format("%.2f",p.tz) or "-",p.lx and string.format("%.2f",p.lx) or "-",p.lz and string.format("%.2f",p.lz) or "-",p.rec or "-",#p.hazards>0 and table.concat(p.hazards,",") or "none",p.lift and string.format("%.2f",p.lift) or "-",p.low or 0))
        sys.exit(0)
        return                                  -- sys.exit is asynchronous: nothing of the route trial below applies to a racing-line run
    end
    p.result.min_y=math.min(p.result.min_y,k.y); p.result.max_y=math.max(p.result.max_y,k.y)
    -- T04-T07: how far the ground model lifted the kart at the touch-down of the jump, beyond its free fall in this tick (a kart that arrives below the edge of the landing is put on top of it)
    if p.landing and not p.lift and p.before then p.lift=math.max(0,k.y-(p.before.y+p.before.vy*dt)) end
    p.before=not k.grounded and {y=k.y,vy=k.vy or 0} or p.landing and p.before or nil
    -- On the active route (deck, ramp, landing platform) the kart must never be told it is off the road: that would start the 3 s watchdog.
    if k.grounded and session.routes[1].active and k.surface=="offroad" then p.result.deck_offroad=(p.result.deck_offroad or 0)+1 end
    local settle=p.result.complete>0 and 1.2 or 2.8          -- watch a failure fall for a moment before the verdict
    local d=session.race.drivers[1]
    if p.after and not p.gate_t and d.next_gate~=p.gate then p.gate_t=p.time end
    local finished
    if p.after then finished=p.gate_t or p.time>45          -- the timed gate, or give up
    else finished=(p.ended and p.time-p.ended>=settle) or p.time>16 end
    if finished then
        p.done=true
        local r=p.result
        local outcome=r.complete>0 and "complete" or (r.failed>0 and ("failed:"..tostring(r.reason)) or (r.recovery>0 and "recovery" or "open"))
        print(string.format("CUT_PROBE_RESULT outcome=%s gate_t=%s deck_offroad=%d jumps=%d lands=%d recovery=%d walls=%d takeoff_s=%s takeoff_v=%s landing_s=%s landing_v=%s air=%s impact=%s min_y=%.1f max_y=%.1f end_s=%.1f end_y=%.1f end_surface=%s time=%.1f spec=%s hazards=%s lift=%s",
            outcome,p.gate_t and string.format("%.2f",p.gate_t) or "-",r.deck_offroad or 0,r.jumps,r.lands,r.recovery,r.walls,
            p.takeoff and string.format("%.1f",p.takeoff.s) or "-",p.takeoff and string.format("%.1f",p.takeoff.v) or "-",
            p.landing and string.format("%.1f",p.landing.s) or "-",p.landing and string.format("%.1f",p.landing.v) or "-",
            p.landing and string.format("%.2f",p.landing.airtime or 0) or "-",p.landing and string.format("%.1f",p.landing.impact or 0) or "-",
            r.min_y,r.max_y,p.s or 0,k.y,tostring(k.surface),p.time,p.spec,#p.hazards>0 and table.concat(p.hazards,",") or "none",p.lift and string.format("%.2f",p.lift) or "-"))
        sys.exit(0)
    end
end
return M
