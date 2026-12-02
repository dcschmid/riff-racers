-- Tyre marks of every kart: the ribbons. Each wheel that is leaving a mark (a drift, a wet road, snow; locked wheels on a dry road) adds quads behind it to one ring
-- buffer of SEGMENTS ribbons; the oldest are overwritten. The buffer is a mesh component's vertex buffer (replaced at run time); it is drawn into a
-- map of the road around the camera by marks_pass.lua and read by the world shader, so marks lie on the road, follow the wheel path, fade by age
-- (computed in wx_marks.vp) and never cost more than the fixed ring, however long the race.
--   kind 0  rubber: a dark mark where a kart drifts or slides hard, and a black skid under every locked wheel (dry road; all four wheels of a hard brake,
--           the rear pair of a hand brake: the lock comes from game/core/racers/tyres.lua through session.tyres)
--   kind 1  wet:    the tyre pushes the water aside, a drier strip behind the wheel (wider and stronger in a drift)
--   kind 2  snow:   the tyre packs the snow and the asphalt shows through, a ridge beside it (much wider and longer lasting in a drift)
-- Needs the engine (buffer, resource, go), so it runs in the race script, never in the plain-Lua tests of the weather model.
local M={SEGMENTS=6144,WINDOW=60}
local VERTS=6
local SPACING,SPACING_TIGHT=.9,.5
local WHEEL_SIDE,WHEEL_BACK=.66,.86                  -- default rear wheel of a kart without tyre state (x, metres behind the centre)
local LOCK_WIDTH={front=.28,rear=.34}               -- a skid is the width of the tyre
local function clamp(v,low,high) return v<low and low or v>high and high or v end
M.shared=nil
function M.new(url)
    if not M.shared then
        local count=M.SEGMENTS*VERTS
        local source=buffer.create(count,{{name=hash("position"),type=buffer.VALUE_TYPE_FLOAT32,count=3},
            {name=hash("texcoord0"),type=buffer.VALUE_TYPE_FLOAT32,count=2},{name=hash("color"),type=buffer.VALUE_TYPE_FLOAT32,count=4}})
        local path=resource.create_buffer("/weather_marks.bufferc",{buffer=source})
        local buf=resource.get_buffer(path)
        M.shared={path=path,buf=buf,pos=buffer.get_stream(buf,hash("position")),uv=buffer.get_stream(buf,hash("texcoord0")),col=buffer.get_stream(buf,hash("color")),
            head=0,dirty=false,frame=0,trails={},written=0}
    end
    local state=M.shared
    go.set(url or "#wx_marks","vertices",state.path)
    M.reset(state)
    return state
end
function M.reset(state)
    local col=state.col
    for i=1,M.SEGMENTS*VERTS do col[(i-1)*4+2]=0 end          -- intensity 0: nothing is drawn
    state.head,state.dirty,state.trails,state.written=0,true,{},0
end
-- What a wheel of this kart leaves behind right now: kind, intensity 0..1, ribbon width (m), drift 0..1 and the spacing of its samples; nil = nothing.
-- `lock` (0..1) is how locked this wheel is, `front` whether it is a front wheel: the front wheels only ever leave a skid, on a dry road.
local function decide(k,w,lock,front)
    if not k.grounded or k.surface=="offroad" or k.speed<2.2 then return nil end
    local slide=0
    if k.speed>3.5 then
        local sx,sz=math.sin(k.yaw),math.cos(k.yaw)
        slide=clamp(math.abs((k.vx*sz-k.vz*sx)/k.speed)*5,0,1)
    end
    local drift=k.drifting and 1 or clamp(slide*1.15,0,1)
    local tight=drift>.3 and SPACING_TIGHT or SPACING
    local snow=w.snow_amount
    if front then
        if lock>.5 and snow<=.10 and w.road_wetness<=.25 then return 0,clamp(lock*(.6+.4*k.speed/20),0,1),LOCK_WIDTH.front,drift,SPACING end
        return nil
    end
    if snow>.10 then return 2,clamp(snow*1.3,0,1)*clamp((k.speed-1.5)/6,.4,1),.46+.24*drift,drift,tight end
    local wet=w.road_wetness
    if wet>.25 then return 1,clamp(wet^.8,0,1)*clamp((k.speed-2)/9,.25,1)*(.65+.35*drift),.38+.20*drift,drift,tight end
    if lock>.5 then return 0,clamp(lock*(.6+.4*k.speed/20),0,1),LOCK_WIDTH.rear+.04*drift,drift,SPACING end
    if drift>.35 then return 0,clamp(drift,0,1)*(1-wet*1.2),.30+.12*drift,drift,tight end
    return nil
end
local function put(pos,uv,col,v,x,y,z,u,s,kind,inten,time,drift)
    pos[v*3+1],pos[v*3+2],pos[v*3+3]=x,y+.02,z
    uv[v*2+1],uv[v*2+2]=u,s
    col[v*4+1],col[v*4+2],col[v*4+3],col[v*4+4]=kind,inten,time,drift
end
-- Writes one quad (two triangles: L0 R0 R1 / L0 R1 L1) from the previous edge to the new one; allocates nothing.
local function write(state,time,tr,x,y,z,hx,hz,kind,inten,drift,s0,s1)
    local slot=state.head
    state.head=(slot+1)%M.SEGMENTS
    local base=slot*VERTS
    local pos,uv,col=state.pos,state.uv,state.col
    local lx0,lz0,rx0,rz0,y0=tr.lx,tr.lz,tr.rx,tr.rz,tr.y
    local lx1,lz1,rx1,rz1=x-hx,z-hz,x+hx,z+hz
    put(pos,uv,col,base,lx0,y0,lz0,0,s0,kind,inten,time,drift)
    put(pos,uv,col,base+1,rx0,y0,rz0,1,s0,kind,inten,time,drift)
    put(pos,uv,col,base+2,rx1,y,rz1,1,s1,kind,inten,time,drift)
    put(pos,uv,col,base+3,lx0,y0,lz0,0,s0,kind,inten,time,drift)
    put(pos,uv,col,base+4,rx1,y,rz1,1,s1,kind,inten,time,drift)
    put(pos,uv,col,base+5,lx1,y,lz1,0,s1,kind,inten,time,drift)
    tr.lx,tr.lz,tr.rx,tr.rz,tr.y=lx1,lz1,rx1,rz1,y
    state.dirty=true
    state.written=state.written+1
end
-- Once per frame: extend the ribbons of every kart near a human kart, break them where a kart stops marking, upload at most every other frame.
function M.step(state,session,time)
    local w=session and session.weather
    if not (w and w.enabled) then return end
    state.frame=state.frame+1
    local karts=session.karts
    local focus=karts[1]
    local humans=session.humans
    for i,k in ipairs(karts) do
        local drv=session.race.drivers[i]
        local near=false
        if not (drv and drv.finished) then
            if humans and next(humans) then
                for _,h in pairs(humans) do
                    local f=karts[h.entrant_id or 1]
                    if f then local dx,dz=k.x-f.x,k.z-f.z;if dx*dx+dz*dz<M.WINDOW*M.WINDOW then near=true end end
                end
            elseif focus then
                local dx,dz=k.x-focus.x,k.z-focus.z
                near=dx*dx+dz*dz<M.WINDOW*M.WINDOW
            end
        end
        local t=session.tyres and session.tyres[i]
        local sy,cy=math.sin(k.yaw),math.cos(k.yaw)
        for wheel=1,4 do
            local front=wheel<=2
            local side=wheel%2==1 and -1 or 1
            local key=i*4+wheel
            local tr=state.trails[key]
            if not tr then tr={on=false,lx=0,lz=0,rx=0,rz=0,x=0,z=0,y=0,s=0};state.trails[key]=tr end
            local kind,inten,width,drift,spacing
            if near then
                local lock=t and (front and t.lock_front or t.lock_rear) or 0
                kind,inten,width,drift,spacing=decide(k,k.road_local or w,lock,front)
            end
            if not kind then
                tr.on=false
            else
                local across=t and (front and t.front_x or t.rear_x) or WHEEL_SIDE
                local along=t and (front and t.front_z or t.rear_z) or -WHEEL_BACK
                local x=k.x+cy*side*across+sy*along
                local z=k.z-sy*side*across+cy*along
                local y=k.y-.28
                if not tr.on or tr.kind~=kind then
                    tr.on,tr.kind,tr.x,tr.z,tr.y,tr.s=true,kind,x,z,y,0
                    tr.has_edge=false
                else
                    local dx,dz=x-tr.x,z-tr.z
                    local d=math.sqrt(dx*dx+dz*dz)
                    if d>7 then
                        tr.x,tr.z,tr.y,tr.s,tr.has_edge=x,z,y,0,false         -- a respawn or a jump: a new ribbon
                    elseif d>=spacing then
                        local nx,nz=dz/d,-dx/d                                 -- the right of the travel direction
                        local hw=width*.5
                        if not tr.has_edge then
                            tr.lx,tr.lz,tr.rx,tr.rz=tr.x-nx*hw,tr.z-nz*hw,tr.x+nx*hw,tr.z+nz*hw
                            tr.has_edge=true
                        end
                        write(state,time,tr,x,y,z,nx*hw,nz*hw,kind,inten,drift,tr.s,tr.s+d)
                        tr.x,tr.z,tr.s=x,z,tr.s+d
                    end
                end
            end
        end
    end
    if state.dirty and state.frame%2==0 then
        resource.set_buffer(state.path,state.buf)
        state.dirty=false
    end
end
return M
