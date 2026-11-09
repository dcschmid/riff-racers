-- Pure presentation sampled by the authoritative race manager. No kart or physics writes.
local util=require "game.core.math"
local M={}
local KEYS={"x","y","z","tx","ty","tz","fov"}
local function lerp(a,b,t) return a+(b-a)*t end
local function ease(t) t=util.clamp(t,0,1);return t*t*t*(t*(6*t-15)+10) end
local function pose(eye,target,fov) return {x=eye[1],y=eye[2],z=eye[3],tx=target[1],ty=target[2],tz=target[3],fov=fov or 58} end
local function blend(out,a,b,t)
    for _,key in ipairs(KEYS) do out[key]=lerp(a[key],b[key],t) end
end
local function rival_of(session)
    local rows=(session.rivalry or {}).rows or {}
    local best,value
    for id,row in pairs(rows) do
        local rec=id~=1 and row[1]
        if rec and rec.v>=require("game.content.foundation.rivalry").levels[1] and (not value or rec.v>value) then best,value=id,rec.v end
    end
    return best
end
function M.new(session)
    local config=(session.world or {}).intro
    if not config or not config.paths or #session.karts==0 then return nil end
    local seed=math.abs(math.floor(session.seed or 0))
    local path=config.paths[seed%#config.paths+1]
    local k=session.karts[1]
    local fx,fz,sx,sz=math.sin(k.yaw),math.cos(k.yaw),math.cos(k.yaw),-math.sin(k.yaw)
    local front,back=-math.huge,math.huge
    local cx,cz,y=0,0,0
    for _,kart in ipairs(session.karts) do cx=cx+kart.x;cz=cz+kart.z;y=y+kart.y end
    cx,cz,y=cx/#session.karts,cz/#session.karts,y/#session.karts
    for _,kart in ipairs(session.karts) do
        local depth=(kart.x-cx)*fx+(kart.z-cz)*fz
        front,back=math.max(front,depth),math.min(back,depth)
    end
    local dir=math.floor(seed/#config.paths)%2==0 and 1 or -1
    local side=(config.grid_side or 6)*dir
    local function grid(depth,height)
        local target={cx+fx*depth,y+.9,cz+fz*depth}
        return pose({target[1]+sx*side,y+height,target[3]+sz*side},target,64)
    end
    local camera=session.world.camera
    local origin={k.x,k.y+1.1,k.z}
    local chase=pose({k.x-fx*camera.distance,origin[2]+camera.height,k.z-fz*camera.distance},
        {k.x+fx*camera.look_ahead,origin[2],k.z+fz*camera.look_ahead},camera.base_fov)
    local hero=pose({k.x+sx*side,k.y+3.4,k.z+sz*side},{k.x,k.y+.9,k.z},60)
    local p={t=0,phase="fly",rev=0,focus=nil,rival=rival_of(session),finished=false,released=false,
        path_index=seed%#config.paths+1,karts=session.karts,entries=session.entries,
        fly_time=3.5,grid_time=2.8,rev_time=1.5,duration=7.8,
        fly_a=pose(path[1].position,path[1].target,path[1].fov),fly_b=pose(path[2].position,path[2].target,path[2].fov),
        grid_a=grid(back,4.8),grid_b=grid(front,4.8),hero=hero,chase=chase,out={}}
    -- Authored near-visibility alternative, never an unvalidated generated flight through scenery.
    local atmosphere=(session.weather or {}).atmosphere
    if atmosphere and atmosphere.visibility_factor and atmosphere.visibility_factor<.7 and config.fog_path then
        p.fly_a=pose(config.fog_path[1].position,config.fog_path[1].target,config.fog_path[1].fov)
        p.fly_b=pose(config.fog_path[2].position,config.fog_path[2].target,config.fog_path[2].fov)
    end
    M.step(p,0)
    return p
end
local function focus_at(p)
    local out=p.out
    local best,chosen=math.huge,1
    for id,k in ipairs(p.karts) do
        local distance=(k.x-out.tx)^2+(k.z-out.tz)^2
        if distance<best then best,chosen=distance,id end
    end
    return chosen
end
function M.step(p,dt)
    if p.finished then return true end
    p.t=p.t+math.max(0,dt or 0)
    local t=p.t
    if t>=p.duration then M.finish(p,false);return true end
    if t<p.fly_time then
        p.phase,p.focus,p.rev="fly",nil,0
        -- The last .8 seconds blends the flight into the real rear grid position.
        if t<2.7 then blend(p.out,p.fly_a,p.fly_b,ease(t/2.7))
        else blend(p.out,p.fly_b,p.grid_a,ease((t-2.7)/.8)) end
    elseif t<p.fly_time+p.grid_time then
        local g=t-p.fly_time
        p.phase,p.rev="grid",0
        if g<1.8 then blend(p.out,p.grid_a,p.grid_b,ease(g/1.8))
        else blend(p.out,p.grid_b,p.hero,ease((g-1.8)/1)) end
        p.focus=g<1.8 and focus_at(p) or 1
    else
        local r=(t-p.fly_time-p.grid_time)/p.rev_time
        p.phase,p.focus,p.rev="rev",1,math.sin(r*math.pi*.5)
        blend(p.out,p.hero,p.chase,ease(r))
    end
    return false
end
function M.finish(p,skipped)
    if p.finished then return false end
    p.finished,p.skipped,p.seen,p.phase,p.rev=true,skipped==true,skipped~=true,"done",0
    blend(p.out,p.chase,p.chase,1)
    return true
end
return M
