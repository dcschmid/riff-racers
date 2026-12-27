-- Pure-Lua timed-lap harness. Deterministic stand-in for the engine: analytic ground
-- (road, ramp surfaces, route decks) and a barrier clamp that mimics kart/body.script.
-- Bullet-level confirmation lives in the engine lap probe; this is the fast tuning loop.
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local query=require 'game.core.track.query'
local util=require 'game.core.math'
local tuning=require 'game.core.kart.tuning'
local controller=require 'game.core.kart.controller'
local runtime=require 'game.main.runtime'
local manager=require 'game.core.race.manager'
local ai_driver=require 'game.core.ai.driver'
local events=require 'game.core.audio.events'
local M={}

-- Walls skipped on the +1 side near routes (mirrors generate.py geometry()).
local function wall_gap(track,node,sign)
    -- The pit lane's mouth and tail are openings of the left barrier (mirrors track_geometry.wall_gap).
    for _,g in ipairs(track.pitlane and track.pitlane.openings or {}) do
        if (g.side or 1)==sign and node>=g.from and node<=g.to then return true end
    end
    for _,r in ipairs(track.shortcuts or {}) do
        local gaps=r.openings
        if gaps then
            for _,g in ipairs(gaps) do
                if (g.side or 1)==sign and node>=g.from and node<=g.to then return true end
            end
        elseif sign==1 and node>=r.node-1 and node<=r.exit_node+2 then return true end
    end
    return false
end

-- The deck gap segment `node` lies in (Sprint 6 I01-T07, mirrors track_geometry.deck_gap): the deck on `side` beyond `inner` is a pit down to the ground.
local function gap_of(track,node)
    for _,g in ipairs(track.deck_gaps or {}) do
        if node>=g.from_node and node<g.to_node then return g end
    end
end

-- (lateral towards the gap's side, metres along from its first node, its length): measured in the frame of the segment the point lies on, so a gap may run into a bend (Sprint 6 F05-T08).
function M.gap_frame(track,g,x,z)
    local run=0
    for n=g.from_node,g.to_node-1 do
        local p=track.points[n]
        local length=track.points[n+1].distance-p.distance
        local dx,dz=x-p.x,z-p.z
        local along=dx*math.sin(p.yaw)+dz*math.cos(p.yaw)
        if along<=length or n==g.to_node-1 then
            return g.side*(dx*math.cos(p.yaw)-dz*math.sin(p.yaw)),run+along,track.points[g.to_node].distance-track.points[g.from_node].distance
        end
        run=run+length
    end
end

function M.environment(track)
    query.prepare(track)       -- ramp frames and the elevated flag (idempotent)
    local function ground(x,y,z)
        local height,pitch=0,0
        if track.elevated then
            -- Elevated road: the collider spans road + shoulders (generator deck), like the engine scene.
            local node,along,distance=query.nearest(track,x,z,y)
            local p=track.points[node]
            local gap=gap_of(track,node)
            local lateral=(x-p.x)*math.cos(p.yaw)-(z-p.z)*math.sin(p.yaw)
            if distance<=(p.width or track.width)/2+(p.shoulder or track.shoulder)+.25 then
                local top=query.height(track,node,along)
                if gap and gap.side*lateral>gap.inner then top=gap.floor or 0 end          -- the pit: down to its own floor (Frostfire's crevasse) or to the terrain
                if top<=y+1.8 and top>height then height=top end
            end
        end
        for _,r in ipairs(track.ramps) do
            local p=r.frame
            local forward=(x-p.x)*math.sin(p.yaw)+(z-p.z)*math.cos(p.yaw)
            local side=(x-p.x)*math.cos(p.yaw)-(z-p.z)*math.sin(p.yaw)
            if math.abs(side-(r.offset or 0))<=r.width/2 and math.abs(forward)<=r.length/2 then
                local top=p.y+r.height*(forward+r.length/2)/r.length+.03
                if top<=y+1.8 and top>height then height,pitch=top,-math.atan(r.height/r.length) end
            end
        end
        for _,route in ipairs(track.shortcuts or {}) do
            for i=1,#route.points-1 do
                local a,b=route.points[i],route.points[i+1]
                local dx,dz=b.x-a.x,b.z-a.z
                local raw=((x-a.x)*dx+(z-a.z)*dz)/(dx*dx+dz*dz)
                local u=util.clamp(raw,0,1)
                -- Engine decks are one box per segment: no round caps at interior joints (a cap would hold the ground up past a downward knee).
                local inside=(raw>=0 or i==1) and (raw<=1 or i==#route.points-1)
                if inside and not a.air and (x-a.x-dx*u)^2+(z-a.z-dz*u)^2<=(route.width/2)^2 then
                    local deck=a.y+(b.y-a.y)*u
                    if deck<=y+1.8 and deck>height then height,pitch=deck,0 end
                end
            end
        end
        for _,m in ipairs(track.ground_boxes or {}) do
            -- Reserved for authored raised sections; flat boxes only.
            if math.abs(x-m.x)<=m.w/2 and math.abs(z-m.z)<=m.d/2 and m.y<=y+1.8 and m.y>height then height=m.y end
        end
        return height,pitch
    end
    return {surface=function(x,z,y) return query.surface(track,x,z,y) end,ground=ground}
end

-- A wall hit as body.script reports it: contact response plus the wall_contact event (impact speed, speed along the wall).
local function wall_hit(session,kart,nx,nz,depth,id)
    local impact,tangent=math.max(0,-(kart.vx*nx+kart.vz*nz)),math.abs(kart.vx*nz-kart.vz*nx)
    controller.contact(kart,nx,nz,depth,tuning)
    if session then events.emit(session.bus,"wall_contact",{driver_id=id or 1,kind="barrier",contact_id="wall",impact_speed=impact,tangent_speed=tangent}) end
end

-- The walls of a deck gap (track_geometry.deck_gap_parts): the rail of the safe bridge at `inner`, the end walls under both ends of the deck, and the funnel that
-- brings the barrier of the gap's side in to the road edge before the ramp. A kart on the deck meets the bridge face of the rail; a kart in the pit (below the deck)
-- stays between the rail, the wall under the barrier (the barrier clamp below) and the end walls.
local function clamp_gaps(track,kart,session,id)
    for _,g in ipairs(track.deck_gaps or {}) do
        local a=track.points[g.from_node]
        local lat,along,length=M.gap_frame(track,g,kart.x,kart.z)
        local seg=track.points[along>track.points[g.from_node+1].distance-a.distance and g.to_node-1 or g.from_node]
        local c,s=math.cos(seg.yaw),math.sin(seg.yaw)
        local deck=a.y or 0
        local rx,rz=g.side*c,-g.side*s                  -- toward the gap's side
        local r=tuning.radius
        local e=track.points[g.to_node]
        local outer=(e.width or track.width)/2+(e.shoulder or track.shoulder)+1      -- the pit (at its wider end) ends at the wall under the barrier: nothing beyond it (the strip would cross the track elsewhere)
        if along>-2 and along<length+2 and lat>g.inner-1 and lat<outer then
            if kart.y<deck-.5 then
                if lat<g.inner+.5+r then wall_hit(session,kart,rx,rz,g.inner+.5+r-lat,id) end
                if along<.5+r then wall_hit(session,kart,s,c,.5+r-along,id) end
                if along>length-.5-r then wall_hit(session,kart,-s,-c,along-length+.5+r,id) end
            elseif along>0 and along<length and lat>g.inner-r and lat<g.inner+1 then
                wall_hit(session,kart,-rx,-rz,lat-g.inner+r,id)
            end
        end
        local f=g.funnel
        if f and kart.y>=deck-.5 then
            local node,u=query.nearest(track,kart.x,kart.z,kart.y)
            if node>=f.start and node<g.from_node then
                local function inset(n)
                    local p=track.points[n]
                    local k=n<=f.start and 1 or n>=f.full and 0 or (f.full-n)/(f.full-f.start)
                    return (p.width or track.width)/2+(p.shoulder or track.shoulder)*k
                end
                local p=track.points[node]
                local face=inset(node)+(inset(node+1)-inset(node))*u
                local side=g.side*((kart.x-p.x)*math.cos(p.yaw)-(kart.z-p.z)*math.sin(p.yaw))
                if side>face-r and side<face+1.5 then
                    wall_hit(session,kart,-g.side*math.cos(p.yaw),g.side*math.sin(p.yaw),side-face+r,id)
                end
            end
        end
    end
end

-- Barrier clamp: kart centre may not pass the inner face of the shoulder wall.
function M.clamp_walls(track,kart,session,id)
    local base=0
    if track.elevated then local n,a=query.nearest(track,kart.x,kart.z,kart.y); base=query.height(track,n,a) end
    if kart.y>base+.9 then return end
    clamp_gaps(track,kart,session,id)
    local node,_,distance=query.nearest(track,kart.x,kart.z,kart.y)
    local p=track.points[node]
    if distance>(p.width or track.width)/2+track.shoulder+4 then return end
    local lat=(kart.x-p.x)*math.cos(p.yaw)-(kart.z-p.z)*math.sin(p.yaw)
    local limit=(p.width or track.width)/2+track.shoulder-.25-tuning.radius
    for _,sign in ipairs({-1,1}) do
        if sign*lat>limit and not wall_gap(track,node,sign) and not wall_gap(track,node%#track.points+1,sign) then
            local depth=sign*lat-limit
            wall_hit(session,kart,-sign*math.cos(p.yaw),sign*math.sin(p.yaw),depth,id)
        end
    end
end

-- The pit under the open deck of a bridge with `deck_pit` (Sprint 6 I01-T06, generator route_walls): a kart below the deck near its open legs stays between the
-- ground walls (deck_pit.offset beyond the deck edge) and between the cross pieces at both ends of the span, whatever its route state (it fell, the route failed).
local function clamp_pit(track,kart,session,id)
    for _,r in ipairs(track.shortcuts or {}) do
        local pit=r.deck_pit
        if pit then
            local best,seg,raw=math.huge,nil,0
            for i=1,#r.points-1 do
                local a,b=r.points[i],r.points[i+1]
                if a.open then
                    local dx,dz=b.x-a.x,b.z-a.z
                    local q=((kart.x-a.x)*dx+(kart.z-a.z)*dz)/(dx*dx+dz*dz)
                    local u=util.clamp(q,0,1)
                    local d=(kart.x-a.x-dx*u)^2+(kart.z-a.z-dz*u)^2
                    if d<best then best,seg,raw=d,i,q end
                end
            end
            if seg then
                local a,b=r.points[seg],r.points[seg+1]
                local u=util.clamp(raw,0,1)
                local outer=r.width/2+pit.offset
                local first=not r.points[seg-1] or not r.points[seg-1].open
                local last=not r.points[seg+1].open
                -- before the first open point or past the last one the kart is on a solid ramp (or beyond the cross pieces), not in the pit
                local inside=not (first and raw<0) and not (last and raw>1)
                if inside and kart.y<a.y+(b.y-a.y)*u-.5 and best<(outer+1.5)^2 then
                    local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
                    local fx,fz=(b.x-a.x)/len,(b.z-a.z)/len
                    local rx,rz=fz,-fx
                    local lat=(kart.x-a.x)*rx+(kart.z-a.z)*rz
                    local limit=outer-.25-tuning.radius
                    if math.abs(lat)>limit and math.abs(lat)<outer+1.5 then
                        local sign=lat>0 and 1 or -1
                        wall_hit(session,kart,-sign*rx,-sign*rz,math.abs(lat)-limit,id)
                    end
                    local along=raw*len
                    if first and along<tuning.radius then wall_hit(session,kart,fx,fz,tuning.radius-along,id) end
                    if last and along>len-tuning.radius then wall_hit(session,kart,-fx,-fz,along-len+tuning.radius,id) end
                end
            end
        end
    end
end

-- Corridor side walls (generator route_walls): kart centre stays inside the corridor while it is on the route. A bridge with `deck_pit` is walled the same
-- way on its legs that are not open; below its open deck the pit holds a kart that fell.
function M.clamp_corridor(session,kart,id)
    clamp_pit(session.track,kart,session,id)
    local r=session.routes[id or 1].active
    if not r or not (r.kind=="corridor" or r.deck_pit) then return end
    local best,seg=math.huge,1
    for i=1,#r.points-1 do
        local a,b=r.points[i],r.points[i+1]
        local dx,dz=b.x-a.x,b.z-a.z
        local u=util.clamp(((kart.x-a.x)*dx+(kart.z-a.z)*dz)/(dx*dx+dz*dz),0,1)
        local d=(kart.x-a.x-dx*u)^2+(kart.z-a.z-dz*u)^2
        if d<best then best,seg=d,i end
    end
    if r.deck_pit and r.points[seg].open then return end
    if r.exit_width and seg>=#r.points-2 then return end          -- the last two legs lie on the open road (core/track/routes.lua)
    local a,b=r.points[seg],r.points[seg+1]
    local len=math.sqrt((b.x-a.x)^2+(b.z-a.z)^2)
    local rx,rz=(b.z-a.z)/len,-(b.x-a.x)/len           -- right of travel
    local lat=(kart.x-a.x)*rx+(kart.z-a.z)*rz
    local limit=r.width/2+.1-tuning.radius
    if math.abs(lat)>limit then
        local sign=lat>0 and 1 or -1
        wall_hit(session,kart,-sign*rx,-sign*rz,math.abs(lat)-limit,id)
    end
end

local function copy(t)
    local c={}; for k,v in pairs(t) do c[k]=v end; return c
end

-- options: world, track, ai (driver config for the bot), laps, max_time, solo (default true)
function M.run(o)
    local track=o.track; local world=copy(o.world); world.ai=o.ai or world.ai
    local env=M.environment(track)
    local session=runtime.new(world,track,env)
    local race=session.race
    local solo=o.solo~=false
    if solo then
        -- Park the rest of the field off the map so a clean lap is never blocked.
        for i=2,#race.drivers do
            race.drivers[i].finished=true
            session.karts[i].x,session.karts[i].z=2000+i*20,2000
        end
    end
    manager.start(race)
    local laps=o.laps or 3; track.laps=laps
    local result={lap_times={},zone_entry={},events={},top_speed=0,respawns=0,route_events={}}
    for _,name in ipairs({"boost_pad","jump","land","drift_boost","groove_gain","special_route_enter",
        "special_route_complete","special_route_failed","recovery","jump_landing","hazard_hit","boost_lane","section_enter","zone_enter","belt_enter","wall_contact"}) do
        result.events[name]=0
        events.on(session.bus,name,function(data)
            if data.driver_id==1 then
                result.events[name]=result.events[name]+1
                if name=="recovery" or name=="hazard_hit" or name=="special_route_failed" then
                    local k=session.karts[1]
                    result.notes=result.notes or {}
                    result.notes[#result.notes+1]=string.format('%s%s t=%.1f node=%d x=%.0f z=%.0f y=%.1f',name,data.reason and (' '..data.reason) or '',session.race.elapsed,session.race.drivers[1].node or 0,k.x,k.z,k.y or 0)
                end
            end
            if name:find("special_route") and data.driver_id==1 then
                local list=result.route_events[data.route_id] or {}
                list[name]=(list[name] or 0)+1; result.route_events[data.route_id]=list
            end
        end)
    end
    local dt=1/60
    local last_laps,last_time,zone_last=0,0,nil
    local d=race.drivers[1]; local k=session.karts[1]
    local zones=track.art_zones or {}
    local function zone_of(node)
        for i,z in ipairs(zones) do if node>=z.nodes[1] and node<=z.nodes[2] then return i end end
    end
    for tick=1,(o.max_time or 400)*60 do
        local controls=ai_driver.step(session.ai[1],k,track,session.karts,world.ai,d.laps,session.clock.time)
        runtime.step(session,controls,dt,false)
        if o.on_tick then o.on_tick(session,k,tick) end
        if race.phase=="racing" then
            M.clamp_walls(track,k,session)
            M.clamp_corridor(session,k)
            result.top_speed=math.max(result.top_speed,k.speed)
            local node=query.nearest(track,k.x,k.z,k.y)
            local zone=zone_of(node)
            local base=0
            if track.elevated then base=query.height(track,node,0) end
            if zone and zone~=zone_last and k.y-base<8 then
                zone_last=zone
                local lap=d.laps+1
                result.zone_entry[lap]=result.zone_entry[lap] or {}
                if not result.zone_entry[lap][zone] then result.zone_entry[lap][zone]=race.elapsed end
            end
        end
        if d.laps~=last_laps then
            result.lap_times[#result.lap_times+1]=race.elapsed-last_time
            last_time,last_laps=race.elapsed,d.laps
        end
        if d.finished then break end
    end
    result.finished=d.finished; result.elapsed=race.elapsed; result.groove=k.groove
    result.length=track.length; result.session=session
    return result
end

function M.flying(result)
    local total,n=0,0
    for i=2,#result.lap_times do total=total+result.lap_times[i]; n=n+1 end
    return n>0 and total/n or result.lap_times[1]
end

return M
