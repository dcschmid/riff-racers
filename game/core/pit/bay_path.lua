-- A private service detour over the existing drivable apron; no geometry/teleports.
local util=require "game.core.math"
local M={}
-- Metres between a kart's centre and the centre line of a pit wall that keep the kart off the wall. A kart driven into the Thunderforge pit wall came to
-- rest 2.05 m from that line (kart body plus half the wall's thickness, measured in the engine); 0.45 m are left for steering error.
M.WALL_CLEAR=2.5
local function wall_distance(walls,x,z)
    local best=math.huge
    for _,wall in ipairs(walls or {}) do
        for i=1,#wall.points-1 do
            local a,b=wall.points[i],wall.points[i+1]
            local ax,az,bx,bz=a[1] or a.x,a[2] or a.z,b[1] or b.x,b[2] or b.z
            local dx,dz=bx-ax,bz-az
            local len2=dx*dx+dz*dz
            local u=len2>0 and math.max(0,math.min(1,((x-ax)*dx+(z-az)*dz)/len2)) or 0
            best=math.min(best,math.sqrt((x-(ax+dx*u))^2+(z-(az+dz*u))^2))
        end
    end
    return best
end
local function ease(a,b,t)
    local u=math.max(0,math.min(1,(t-a)/(b-a)))
    return u*u*(3-2*u)
end
-- The point a docking kart steers at (Sprint 6 P03): on the bay's own axis `dock_look` metres ahead of the kart (never farther than DOCK_END past the bay point), not at the bay centre, so the
-- kart closes on the axis and arrives parallel to the lane instead of pointing at the pocket (bay 01 stood 42 degrees off the lane). A short look-ahead makes the last half metre a sharp turn.
local DOCK_END=12.0
-- (Sprint 6 P09) A wall piece is a box: the lane's `wall` thick, the polyline's length plus 0.25 m at each end (tools/asset_import/track_geometry.py pit_walls). Distance from (x,z) to that box,
-- and the direction away from it. The garage row begins with the end of a wall; a kart that turns in to the first bays of a row aimed straight at its axis and cut that corner
-- (0.5-0.7 m from the wall surface against the kart's 0.85 m sphere, on all five lanes with twelve racers; Iron Chorus and Machine Reign with one).
local WALL_END=.25
local function wall_box_gap(pit,x,z)
    local best,nx,nz=math.huge,0,0
    local half=(pit.wall or .9)/2
    for _,wall in ipairs(pit.walls or {}) do
        for i=1,#wall.points-1 do
            local a,b=wall.points[i],wall.points[i+1]
            local ax,az,bx,bz=a[1] or a.x,a[2] or a.z,b[1] or b.x,b[2] or b.z
            local dx,dz=bx-ax,bz-az
            local len=math.sqrt(dx*dx+dz*dz)
            if len>1e-6 then
                local ux,uz=dx/len,dz/len
                local u=(x-ax)*ux+(z-az)*uz
                local v=(x-ax)*uz-(z-az)*ux                           -- across, right-positive
                local cu=math.max(-WALL_END,math.min(len+WALL_END,u))
                local cv=math.max(-half,math.min(half,v))
                local ex,ez=u-cu,v-cv
                local gap=math.sqrt(ex*ex+ez*ez)
                if gap<best then
                    best=gap
                    -- the way out of the box: (ex, ez) in the wall's frame (u along, v across with v=(uz,-ux) in the world)
                    nx,nz=ex*ux+ez*uz,ex*uz-ez*ux
                    local l=math.sqrt(nx*nx+nz*nz)
                    if l>1e-9 then nx,nz=nx/l,nz/l else nx,nz=0,0 end
                end
            end
        end
    end
    return best,nx,nz
end
M.NEIGHBOUR_CLEAR=2.6    -- the kart on its way to a bay passes the bay in front at least this far from its axis (two radii 1.7 m and a margin)
M.DOCK_CLEAR=1.0       -- the aim line keeps this far from every wall box (the kart is a 0.85 m sphere, 0.15 m for steering)
function M.dock_aim(bay,kart,pit)
    local yaw=bay.yaw or 0
    local along=(kart.x-bay.x)*math.sin(yaw)+(kart.z-bay.z)*math.cos(yaw)
    local a=math.min(along+require("game.content.foundation.pitstop").pitstop.dock_look,DOCK_END)
    local ax,az=bay.x+math.sin(yaw)*a,bay.z+math.cos(yaw)*a
    if not (pit and pit.walls) then return ax,az end
    -- The line from the kart to the aim point keeps M.DOCK_CLEAR from every wall: where a sample of it comes nearer, the aim point is moved away from that wall by the shortfall
    -- (divided by how far along the line the sample is, so a sample near the kart asks for a bigger move). The kart turns later, behind the wall's end, instead of across it.
    for _=1,4 do
        local dx,dz=ax-kart.x,az-kart.z
        local len=math.sqrt(dx*dx+dz*dz)
        if len<.2 then break end
        local worst,wnx,wnz,wt=M.DOCK_CLEAR,0,0,1
        for k=1,8 do
            local t=k/8
            local gap,nx,nz=wall_box_gap(pit,kart.x+dx*t,kart.z+dz*t)
            if gap<worst then worst,wnx,wnz,wt=gap,nx,nz,t end
        end
        if worst>=M.DOCK_CLEAR then break end
        local move=math.min(2.0,(M.DOCK_CLEAR-worst)/math.max(wt,.25))
        ax,az=ax+wnx*move,az+wnz*move
    end
    return ax,az
end
function M.route(track,index)
    local pit=track.pitlane
    pit.service_routes=pit.service_routes or {}
    if pit.service_routes[index] then return pit.service_routes[index] end
    local bay,source=pit.bays[index],pit.ai_route
    if not bay.x then return source end -- old/synthetic infrastructure has no apron target
    local yaw=bay.yaw or 0
    local lateral=(bay.x-bay.lane.x)*math.cos(yaw)-(bay.z-bay.lane.z)*math.sin(yaw)
    local start=bay.s-30
    for _,seg in ipairs(pit.segments) do
        local extent=lateral<0 and seg.left or seg.right
        if extent>=math.abs(lateral)+1 then start=math.max(start,seg.s);break end
    end
    local stations,keys={},{}
    local lengths={0}
    for i=2,#source.points do
        local a,b=source.points[i-1],source.points[i]
        lengths[i]=lengths[i-1]+util.distance(a.x,a.z,b.x,b.z)
    end
    local function add(v)
        local key=math.floor(v*1000+.5)
        if v>=0 and v<=lengths[#lengths] and not keys[key] then keys[key]=true;stations[#stations+1]=v end
    end
    for _,s in ipairs(lengths) do add(s) end
    for s=bay.s-32,bay.s+32,1.5 do add(s+source.lane_offset) end
    add(bay.s+source.lane_offset)
    table.sort(stations)
    local r={}
    for k,v in pairs(source) do r[k]=v end
    r.points,r.ai_path={},{};r.service_bay=index
    local leg=1
    for _,station in ipairs(stations) do
        while leg<#source.points-1 and lengths[leg+1]<station do leg=leg+1 end
        local a,b=source.points[leg],source.points[leg+1]
        local u=(station-lengths[leg])/math.max(.001,lengths[leg+1]-lengths[leg])
        local s=station-source.lane_offset
        local part=math.min(math.abs(lateral),2.5)
        local shift=(part*ease(bay.s-30,bay.s-14,s)
            +(math.abs(lateral)-part)*ease(start,math.max(start+5,bay.s-5),s))
            *(1-ease(bay.s+1,bay.s+10,s))*(lateral<0 and -1 or 1)
        local bx,bz=a.x+(b.x-a.x)*u,a.z+(b.z-a.z)*u
        -- (Sprint 6 P09) The bay in front of this one may hold a kart (its stop point is `prev.s`, on the same axis): until the kart has passed that one it keeps NEIGHBOUR_CLEAR of the axis. Measured on Iron
        -- Chorus (12 stops together and re-entering): the racer for bay 2 was 4.3 m out, 10 m before its stop, and brushed the kart being served in bay 1 (1.7 m apart, 12 ticks).
        local prev=pit.bays[index-1]
        if prev and prev.lane and math.abs(prev.s-bay.s)<=15 and shift~=0 then
            local cap=math.max(0,math.abs(lateral)-M.NEIGHBOUR_CLEAR)
            local full=math.abs(lateral)
            local open=cap+(full-cap)*math.max(0,math.min(1,(s-(prev.s+2.0))/2.5))       -- 2 m past its stop point the neighbour is behind the kart; 2.5 m later the cap is gone
            if math.abs(shift)>open then shift=open*(shift<0 and -1 or 1) end
        end
        -- The shift is what the bay needs; where the lane is still walled in (before the garage opening, behind the last bay) it may not take the kart
        -- into a wall. At 2.5 m the first bays of a 4 m wide lane (Thunderforge, Frostfire Run) put the kart against the wall: it stopped, was reset 20 s
        -- later and drove into the wall again, for ever. The shift is taken back until the kart is clear; the rest is made where the wall opens.
        while shift~=0 and wall_distance(pit.walls,bx+math.cos(yaw)*shift,bz-math.sin(yaw)*shift)<M.WALL_CLEAR do
            shift=math.abs(shift)>.1 and shift-(shift>0 and .1 or -.1) or 0
        end
        r.points[#r.points+1]={x=bx+math.cos(yaw)*shift,
            z=bz-math.sin(yaw)*shift,
            speed=math.abs(s-bay.s)<25 and 6 or (a.speed or 15)}
    end
    local total=0
    for i=1,#r.points-1 do
        local a,b,c=r.points[i],r.points[i+1],r.points[i+2]
        local len=util.distance(a.x,a.z,b.x,b.z);local curve=0
        if c then curve=math.abs(util.angle(util.atan2(c.x-b.x,c.z-b.z)-util.atan2(b.x-a.x,b.z-a.z)))/math.max(1,len) end
        r.ai_path[i]={length=len,curvature=curve};total=total+len
    end
    r.ai_info={length=total,gain=0,risk=.25,min_speed=0,jump_speed=0,skill=0}
    pit.service_routes[index]=r
    return r
end
return M
