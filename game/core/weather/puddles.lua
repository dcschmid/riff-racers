-- Puddles: standing water at planned places of the road (data: foundation/weather.json "puddles", tools/asset_import/puddle_plan.py).
-- A puddle fills as the road gets wetter (each has its own threshold) and empties as it dries. The same table feeds three things:
--   the world shader (the nearest eight, as shader constants: a mirror-like patch inside the wet road),
--   the kart (a puddle costs a little grip, a lot of spray: identical for the player and every driver),
--   the effects (a splash where a kart drives in).
-- Nothing is allocated per frame after `build`; the weather itself stays the single source of truth for the wetness.
local data=require "game.content.foundation.weather"
local events=require "game.core.audio.events"
local P=data.puddle
-- Development switch: racing.aquaplaning=0 turns the aquaplaning off (an A/B of the same race); the physics of a puddle below the threshold speed stay.
local ok,build=pcall(require,"game.core.build_info")
local NO_HYDRO=ok and build.dev_config("racing.aquaplaning","1")=="0"
local M={}
local function smooth(low,high,x)
    local t=(x-low)/(high-low)
    t=t<0 and 0 or t>1 and 1 or t
    return t*t*(3-2*t)
end
-- The puddles of a track in world places (needs track.points[i].yaw, set by track/query.prepare). `lateral` and `distance` are the road coordinates a driver reads
-- (weather/response.lua puddle_lane): the offset from the centre line and the length of road before the puddle's middle.
function M.build(track)
    local list={}
    for _,def in ipairs(data.puddles and data.puddles[track.id] or {}) do
        local p=track.points[def.node]
        if p and p.yaw then
            local s,c=math.sin(p.yaw),math.cos(p.yaw)
            list[#list+1]={x=p.x+c*def.lateral,z=p.z-s*def.lateral,y=p.y or 0,radius=def.radius,aspect=def.aspect,thr=def.thr,sin=s,cos=c,
                fill=0,node=def.node,id=#list+1,d2=0,lateral=def.lateral,distance=p.distance}
        end
    end
    return list
end
-- Fills / empties the puddles from the road's wetness (once per step).
-- `surface`/`track` (optional): the local road state (weather/lines.lua) - a puddle then fills and empties with the wetness of its own
-- part of the road (its section, its lateral place), the same number the grip under a kart reads.
function M.update(list,w,surface,track)
    local wet=w and w.enabled and w.road_wetness or 0
    local snow=w and w.enabled and w.snow_amount or 0
    local lines=surface and require "game.core.weather.lines"
    for _,p in ipairs(list) do
        local local_wet=lines and lines.wetness_at(surface,track,p.node,p.lateral) or wet
        p.fill=smooth(p.thr,math.min(1,p.thr+P.fill_span),local_wet)*(1-smooth(.1,.5,snow))       -- a soaked road (1) fills every puddle
    end
end
-- How deep the water is under (x, z): 0 outside every puddle, up to the puddle's fill in its middle (a soft edge).
function M.depth(list,x,z,y)
    local best,which=0,nil
    for _,p in ipairs(list) do
        if p.fill>.02 and math.abs((y or p.y)-p.y)<1.2 then
            local dx,dz=x-p.x,z-p.z
            local along=dx*p.sin+dz*p.cos
            local side=dx*p.cos-dz*p.sin
            local e=math.sqrt((along/p.aspect)^2+side^2)/p.radius
            if e<1 then
                local d=p.fill*(1-smooth(.55,1,e))
                if d>best then best,which=d,p end
            end
        end
    end
    return best,which
end
-- A kart in a puddle loses a little grip, slides a little more and brakes a little worse (data: "puddle"). Called after weather_gameplay.apply,
-- for every kart, with the same numbers: the road is the same for everybody. Returns the depth the kart drives through.
function M.apply(k,list,state)
    k.yaw_kick=nil
    if #list==0 or not k.grounded then
        if state then state.depth,state.hydro=0,0 end
        return 0
    end
    local depth=M.depth(list,k.x,k.z,k.y)
    if state then state.depth=depth end
    local hydro=0
    if depth>.02 then
        k.grip_scale=(k.grip_scale or 1)*(1-P.grip_loss*depth)
        k.slide_scale=(k.slide_scale or 1)*(1-P.slide_loss*depth)
        k.brake_scale=(k.brake_scale or 1)*(1-P.brake_loss*depth)
        -- Aquaplaning: fast through deep water the tyres ride up on it. Grip, steering and braking fall away with speed x depth, the corner limit with them; with one
        -- side of the kart in the water and the other out of it the water pulls the kart toward its wetter side (a yaw kick, no dice: the same number for every kart
        -- that enters the same water at the same speed and angle). Below the threshold speed nothing of this happens.
        local H=P.hydro
        hydro=NO_HYDRO and 0 or depth*smooth(H.speed_from,H.speed_to,k.speed)
        if hydro>.002 then
            k.grip_scale=k.grip_scale*(1-H.grip*hydro)
            k.slide_scale=k.slide_scale*(1-H.grip*hydro)
            k.brake_scale=k.brake_scale*(1-H.brake*hydro)
            k.yaw_scale=(k.yaw_scale or 1)*(1-H.steer*hydro)
            if k.lat_limit then k.lat_limit=k.lat_limit*(1-H.lateral*hydro) end
            local yaw=k.yaw or 0
            local rx,rz=math.cos(yaw),-math.sin(yaw)                              -- the kart's right
            local left=M.depth(list,k.x-rx*H.side,k.z-rz*H.side,k.y)
            local right=M.depth(list,k.x+rx*H.side,k.z+rz*H.side,k.y)
            -- Toward the wetter side, at full strength for a kart that is entering the water edge-on (one side in, the other out): the kick is the difference between the
            -- sides scaled by speed, not by how deep the water is under the kart's middle, so a kart that grazes a puddle at speed is pulled just as hard as one that hits it fully.
            local pull=right-left
            k.yaw_kick=pull*H.kick*smooth(H.speed_from,H.speed_to,k.speed)*(H.edge+(1-H.edge)*(pull<0 and -pull or pull))
        end
    end
    if state then state.hydro=hydro end
    return depth
end
-- One kart, one step (called from the race step after weather_gameplay.apply): the physics above, and a "puddle_splash" event while it drives
-- through water fast enough to throw it (on entering, then every fifth of a second): the effects and the sound listen to it.
function M.kart(session,i,k,dt)
    local list=session.puddles
    if not list or #list==0 then return end
    local state=session.puddle_state[i]
    if not state then state={depth=0,hydro=0,planing=false,inside=false,cool=0};session.puddle_state[i]=state end
    local depth=M.apply(k,list,state)
    state.cool=math.max(0,state.cool-dt)
    if state.hydro>P.hydro.event then
        if not state.planing then events.emit(session.bus,"hydroplane",{driver_id=i,x=k.x,y=k.y,z=k.z,vx=k.vx,vz=k.vz,speed=k.speed,depth=depth,hydro=state.hydro}) end
        state.planing=true
    elseif state.hydro<P.hydro.event*.5 then state.planing=false end
    if depth>P.splash_depth and k.speed>P.splash_speed then
        if not state.inside or state.cool<=0 then
            events.emit(session.bus,"puddle_splash",{driver_id=i,x=k.x,y=k.y,z=k.z,vx=k.vx,vz=k.vz,speed=k.speed,depth=depth})
            state.cool=.22
        end
        state.inside=true
    else
        state.inside=false
    end
end
local picked={}
local function nearer(m,n) return m.d2<n.d2 end
-- The eight puddles nearest to (x, z) as shader constants. `a` / `b` are arrays of eight reused vector4 (no allocation); unused rows are dry (fill 0).
function M.shader(list,x,z,a,b)
    local count=0
    for _,p in ipairs(list) do
        if p.fill>.02 then
            local dx,dz=p.x-x,p.z-z
            p.d2=dx*dx+dz*dz
            if p.d2<20000 then
                count=count+1
                picked[count]=p
            end
        end
    end
    for i=count+1,#picked do picked[i]=nil end
    table.sort(picked,nearer)
    for i=1,8 do
        local p=picked[i]
        local va,vb=a[i],b[i]
        if p then
            va.x,va.y,va.z,va.w=p.x,p.z,p.y,p.radius
            vb.x,vb.y,vb.z,vb.w=p.fill,p.aspect,p.sin,p.cos
        else
            vb.x=0
        end
    end
end
return M
