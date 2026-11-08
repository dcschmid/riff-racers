-- Cinematic race opening: a flyover over the track, a pass across the starting grid, a close-up of the
-- player's kart, then a hold behind it while the engines rev, ending in the countdown. Pure numbers
-- (plain tables, no gui/vmath/physics): game.main.cameras advances it on the frame clock while the reveal
-- holds the chase rig, keeps the eye above the road and out of the walls, then hands off. Karts, the race
-- clock and the manager stay untouched; everyone sits on the grid until the single authoritative countdown.
-- Anchors are grid-frame metres around the actual spawn field, so a reshuffled grid needs no new data and
-- a track only tunes numbers in its overlay (`intro` in game.worlds.metal.<track>.overlay.lua).
-- Skip is idempotent and a skipped opening is never "seen": First Time per Track shows it again until one
-- ends on its own. The presenter ends either way; the countdown runs exactly once from the caller.
local util=require "game.core.math"
local M={}
-- Authored defaults, metres in the grid frame (forward/side/height around the spawn field):
-- the crane, the lateral pass, the close-up, the rev hold. Track overlays tune these numbers only.
local BASE={
    fly_time=1.9,fly_back=70,fly_side=40,fly_height=34,
    sweep_time=1.6,sweep_height=8.5,sweep_radius=24,sweep_depth=20,
    hero_time=1.4,hero_side=5.5,hero_ahead=8,hero_height=3.6,
    hold_time=2.6,rev_time=1.4,
    fly_fov=52,sweep_fov=58,look=4.4,
}
local function lerp(a,b,t) return a+(b-a)*t end
local function smooth(t) t=util.clamp(t,0,1);return t*t*(3-2*t) end
local function glide(t) t=util.clamp(t,0,1);return t*t*(t*(t*2-3)+1) end
-- The rival to highlight during the pass: whoever holds the strongest grudge against the player
-- (docs/rivalry.md); nil without rivalry data, never invented. Card focus passes them anyway.
local function rival_of(session)
    local rv,levels=session.rivalry,require("game.content.foundation.rivalry").levels
    local rows=type(rv)=="table" and rv.rows
    if type(rows)~="table" or type(rows[1])~="table" then return nil end
    local best,best_v
    for target,rec in pairs(rows[1]) do
        if type(rec)=="table" and type(rec.v)=="number" and rec.v>=levels[1] and (not best_v or rec.v>best_v) then
            best,best_v=target,rec.v
        end
    end
    return best
end
function M.new(session)
    if type(session.karts)~="table" or #session.karts==0 then return nil end
    local over=(session.world or {}).intro
    local c={}
    for key,value in pairs(BASE) do c[key]=(type(over)=="table" and type(over[key])=="number") and over[key] or value end
    local n=#session.karts
    local cx,cz=0,0
    for index=1,n do cx=cx+session.karts[index].x/n;cz=cz+session.karts[index].z/n end
    local yaw=session.karts[1].yaw
    local fx,fz,sx,sz=math.sin(yaw),math.cos(yaw),math.cos(yaw),-math.sin(yaw)  -- track forward / grid right
    local lat,depth={},{}
    for index=1,n do
        local dx,dz=session.karts[index].x-cx,session.karts[index].z-cz
        lat[index],depth[index]=dx*sx+dz*sz,dx*fx+dz*fz
    end
    local seed=math.abs(math.floor(session.seed or 0))
    local dir=seed%2==0 and 1 or -1                                        -- pass direction alternates per race
    local atmosphere=(session.weather or {}).atmosphere
    local low=util.clamp(1-((atmosphere and atmosphere.visibility_factor or 1)-.5)/.5,0,1)  -- fog drops the crane
    local camera=(session.world or {}).camera or {}
    local k1=session.karts[1]
    local p={
        phase="fly",t=0,rev=0,focus=1,rival=rival_of(session),
        finished=false,skipped=false,seen=false,ducked=false,rev_started=false,released=false,
        c=c,cx=cx,cz=cz,fx=fx,fz=fz,sx=sx,sz=sz,lat=lat,depth=depth,dir=dir,ground=k1.y-.3,k1=k1,
        fly_time=c.fly_time*(1-.12*((seed%5)/4)),                          -- bounded per-race variation
        sweep_len=c.sweep_time*(1-.1*((math.floor(seed/5)%5)/4)),
        fly_height=c.fly_height*lerp(1,.7,low),fly_side=c.fly_side*lerp(1,.75,low),fly_back=c.fly_back*lerp(1,.8,low),
        release={dist=camera.distance or 7.1,height=camera.height or 3.8,fov=camera.base_fov or 58},
        out={x=k1.x,y=k1.y,z=k1.z,tx=k1.x,ty=k1.y,tz=k1.z,fov=c.fly_fov},
    }
    p.sweep_end=p.fly_time+p.sweep_len
    p.hero_end=p.sweep_end+c.hero_time
    p.hold_end=p.hero_end+c.hold_time
    p.duration=p.hold_end+c.rev_time
    p.entry={x=cx-sx*c.sweep_radius*dir+fx*c.sweep_depth,y=p.ground+c.sweep_height,z=cz-sz*c.sweep_radius*dir+fz*c.sweep_depth}
    p.exit={x=cx+sx*c.sweep_radius*dir+fx*c.sweep_depth,y=p.ground+c.sweep_height,z=cz+sz*c.sweep_radius*dir+fz*c.sweep_depth}
    p.hero={x=k1.x+sx*c.hero_side*dir+fx*c.hero_ahead,y=k1.y+c.hero_height,z=k1.z+sz*c.hero_side*dir+fz*c.hero_ahead}
    M.step(p,0)
    return p
end
-- The kart the pass is looking at: nearest spawn to the aim line under the camera (any grid layout).
local function focus_at(p,aim)
    local best,index
    for index=1,#p.lat do
        local d=(p.lat[index]-aim)^2+p.depth[index]^2
        if not best or d<best then best,index=d,index end
    end
    return index or 1
end
-- Advance by frame dt (wall clock: the reveal freezes the world, the presenter keeps its own time).
-- Sets phase/rev/focus and the plain pose p.out (eye x/y/z, look-at tx/ty/tz, fov degrees).
-- Returns true when the intro is over (natural end marks it seen; skip never does).
function M.step(p,dt)
    if p.finished then return true end
    p.t=p.t+math.max(0,dt or 0)
    if p.t>=p.duration then
        p.finished,p.seen,p.phase,p.rev,p.focus=true,true,"done",0,1
        return true
    end
    local c=p.c
    if p.t<=p.fly_time then                                            -- crane: high above, gliding to the pass
        local k=glide(p.fly_time>0 and p.t/p.fly_time or 1)
        local lat=lerp(p.fly_side*p.dir,-p.c.sweep_radius*p.dir,k)
        local depth=lerp(p.fly_back,c.sweep_depth,k)
        local out=p.out
        out.x,out.y,out.z=p.cx+p.sx*lat+p.fx*depth,p.ground+lerp(p.fly_height,c.sweep_height,k),p.cz+p.sz*lat+p.fz*depth
        out.tx,out.ty,out.tz=p.cx,p.ground+lerp(c.look,1.2,k),p.cz
        out.fov=lerp(c.fly_fov,c.sweep_fov,k)
        p.phase,p.rev,p.focus="fly",0,nil
    elseif p.t<=p.sweep_end then                                       -- lateral pass: drivers read in card focus
        local k=smooth(p.sweep_len>0 and (p.t-p.fly_time)/p.sweep_len or 1)
        local lat=lerp(-c.sweep_radius*p.dir,c.sweep_radius*p.dir,k)
        local out=p.out
        out.x,out.y,out.z=p.cx+p.sx*lat+p.fx*c.sweep_depth,p.entry.y,p.cz+p.sz*lat+p.fz*c.sweep_depth
        out.tx,out.ty,out.tz=p.cx+p.sx*lat,p.ground+1.2,p.cz+p.sz*lat
        out.fov=c.sweep_fov
        p.phase,p.rev,p.focus="sweep",0,focus_at(p,lat)
    elseif p.t<=p.hero_end then                                        -- close-up of the player's kart
        local k=smooth(c.hero_time>0 and (p.t-p.sweep_end)/c.hero_time or 1)
        local out=p.out
        out.x,out.y,out.z=lerp(p.exit.x,p.hero.x,k),lerp(p.entry.y,p.hero.y,k),lerp(p.exit.z,p.hero.z,k)
        out.tx,out.ty,out.tz=p.k1.x,p.k1.y+.9,p.k1.z
        out.fov=lerp(c.sweep_fov,p.release.fov,k)
        p.phase,p.rev,p.focus="hero",0,1
    else                                                               -- hold behind the player, engines up
        local rt=p.t-p.hero_end
        local k=smooth(p.hold_end>p.hero_end and rt/(p.hold_end-p.hero_end) or 1)
        local sway=math.sin(p.t*.7)*.35*(1-k)                           -- a living frame, not a frozen one
        local out=p.out
        out.x,out.y,out.z=p.k1.x-p.fx*p.release.dist+p.sx*sway,p.k1.y+p.release.height,p.k1.z-p.fz*p.release.dist+p.sz*sway
        out.tx,out.ty,out.tz=p.k1.x+p.fx*4,p.k1.y+1.1,p.k1.z+p.fz*4
        out.fov=p.release.fov
        p.phase,p.focus="hold",1
        p.rev=math.min(1,rt/math.max(.001,c.rev_time))                  -- rev level drives audio and the kart shake
    end
    return false
end
-- End now (skip = the player pressed through; natural end never routes here). Idempotent: a repeat press
-- changes nothing. The caller starts the countdown and releases the camera exactly once, either way.
function M.finish(p,skipped)
    if p.finished then return false end
    p.finished=true
    p.skipped=skipped and true or false
    p.seen=not p.skipped
    p.phase,p.rev,p.focus="done",0,1
    return true
end
return M
