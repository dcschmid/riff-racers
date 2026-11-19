-- Sparks for hard contacts (Sprint 3, AP-09; docs/engineering/vfx-sprint-3/03-driving-effects.md, section Sparks). The consumer of the cue gate (game/core/feedback/gate.lua): it listens on the
-- race's own bus like effects.lua does, asks the gate for a cue, and turns an accepted cue into a spark request {x, y, z, dx, dz, up, speed, intensity, count, color, kind} that effects.burst draws.
--   kart against kart   significant_collision kind=kart   at the midpoint of the two karts, along the tangential part of their relative velocity (the surfaces slide past each other)
--   kart against wall   significant_collision kind=barrier at the face of the roadside barrier nearest the kart (track/material.lua wall_hit), along the road in the direction of travel
--   scraping a wall     wall_contact kind=barrier             the same place, from a tangential speed on (a graze that never presses into the wall)
--   hard landing        land                                  at the rear wheels, sideways, only from a hard impact (or a lower one on a metal route)
-- Only what the events carry decides: an event below the smallest value that throws sparks (vfx.json `sparks.kinds.<kind>.min`) never reaches the gate, a stone barrier (the Cathedral's
-- `barrier_zones`) throws none, a contact far from the followed kart spawns nothing. A kart that overtakes touches nothing and throws nothing. Visual only: it reads the events, the karts and the
-- tyre state and writes nothing back to the race (no event, no kart field, no race state); the collision response, the damage and every rule are untouched.
local events=require "game.core.audio.events"
local gate=require "game.core.feedback.gate"
local material=require "game.core.track.material"
local data=require "game.content.foundation.vfx"
local M={}
M.log=nil           -- development only (game/main/devcap.lua): function(kind, cue, request or reason) called for every cue the gate accepts, and for every refusal after it
local function dist2(a,b) local dx,dz=a.x-b.x,a.z-b.z return dx*dx+dz*dz end
-- The karts the player looks at: the human karts (session.humans: entrant ids), else kart 1.
local function near(session,k,reach)
    local limit=reach*reach
    local humans=session.humans
    if humans and next(humans) then
        for _,h in pairs(humans) do
            local f=session.karts[h.entrant_id or 1]
            if f and dist2(k,f)<=limit then return true end
        end
        return false
    end
    local f=session.karts[1]
    return f==nil or dist2(k,f)<=limit
end
local function request(cfg,cue,x,y,z,dx,dz,kx,kz,up,color,kind,metal)
    local spec=cfg.kinds[cue.kind]
    local count=math.floor(spec.max_count*cue.intensity+.5)
    if count<1 then count=1 end
    local len=math.sqrt(dx*dx+dz*dz)
    if len<1e-6 then dx,dz,len=0,1,1 end
    return {x=x,y=y,z=z,dx=dx/len,dz=dz/len,vx=kx,vz=kz,up=up,speed=cfg.speed_base+cfg.speed_gain*cue.intensity,intensity=cue.intensity,count=count,color=color,kind=kind,metal=metal}
end
-- One set of listeners per bus (the idiom of effects.lua): `emit(request)` is called for every spark request. Returns the state (gate, counters) for the tests and tools.
function M.bind(session,emit)
    local cfg=data.sparks
    local state={gate=gate.new{track=session.track and session.track.id},refused={},requests=0,spawned=0}
    local function skip(why) state.refused[why]=(state.refused[why] or 0)+1 end
    local function done(kind,cue,req)
        state.requests=state.requests+1
        if M.log then M.log(kind,cue,req) end
        emit(req)
    end
    local function wall(kind,d,metric)
        local k=session.karts[d.driver_id]
        if not k then return skip("no_kart") end
        if (d[metric] or 0)<cfg.kinds[kind].min then return skip("small") end
        local track=session.track
        local style=material.wall_style(track,k.track_node)
        if style=="stone" then return skip("stone") end
        if not near(session,k,cfg.near) then return skip("far") end
        local cue,why=gate.accept(state.gate,kind,d,session.race.elapsed,k.surface)
        if not cue then return skip(why) end
        local x,z,tx,tz,side=material.wall_hit(track,k)
        local dx,dz,color=tx,tz,cue.intensity>=1 and cfg.colors.hot or cfg.colors.warm
        local kx,kz=(k.vx or 0)*.4,(k.vz or 0)*.4
        if not x then
            -- no roadside wall under the kart (a route wall, a pit wall): the sparks leave the kart's own position along its travel, the generic fallback
            x,z=k.x,k.z
            dx,dz=k.vx or 0,k.vz or 0
        else
            -- A spark never goes into the wall it comes from (it would fly through it, hidden behind the barrier): the burst starts a hand's breadth on the road side of the wall face and inherits only the
            -- kart's speed ALONG the wall; it is thrown along the wall and a little away from it.
            local yaw=track.points[k.track_node].yaw
            local ix,iz=-math.cos(yaw)*side,math.sin(yaw)*side            -- the unit vector from the wall toward the road
            x,z=x+ix*.2,z+iz*.2
            local along=((k.vx or 0)*tx+(k.vz or 0)*tz)*.5
            kx,kz=tx*along,tz*along
            dx,dz=tx*.85+ix*.35,tz*.85+iz*.35
        end
        local req=request(cfg,cue,x,(k.y or 0)-(k.ride or .28)+.35,z,dx,dz,kx,kz,2.2+1.5*cue.intensity,color,kind,false)
        state.spawned=state.spawned+req.count
        done(kind,cue,req)
    end
    events.on(session.bus,"significant_collision",function(d)
        if not session.karts then return end
        if d.kind=="kart" then
            if (d.impact_speed or 0)<cfg.kinds.collision_kart.min then return skip("small") end
            local a,b=session.karts[d.driver_id],session.karts[d.other_id]
            if not (a and b) then return skip("no_kart") end
            if not near(session,a,cfg.near) then return skip("far") end
            local cue,why=gate.accept(state.gate,"collision_kart",d,session.race.elapsed,a.surface)
            if not cue then return skip(why) end
            local dx,dz=a.x-b.x,a.z-b.z
            local dist=math.sqrt(dx*dx+dz*dz)
            local nx,nz=1,0
            if dist>.001 then nx,nz=dx/dist,dz/dist end
            -- the relative velocity without its part along the line between the karts: the way the two surfaces slide past each other
            local rx,rz=(a.vx or 0)-(b.vx or 0),(a.vz or 0)-(b.vz or 0)
            local along=rx*nx+rz*nz
            local tx,tz=rx-along*nx,rz-along*nz
            if tx*tx+tz*tz<1 then tx,tz=-nz,nx end
            local y=((a.y or 0)+(b.y or 0))/2-(a.ride or .28)+.6               -- above the two bodies, so the burst is not hidden between them
            local req=request(cfg,cue,(a.x+b.x)/2,y,(a.z+b.z)/2,tx,tz,((a.vx or 0)+(b.vx or 0))*.25,((a.vz or 0)+(b.vz or 0))*.25,3.5+2*cue.intensity,cue.intensity>=1 and cfg.colors.hot or cfg.colors.warm,"collision_kart",false)
            state.spawned=state.spawned+req.count
            done("collision_kart",cue,req)
        elseif d.kind=="barrier" then
            wall("collision_wall",d,"impact_speed")
        end
    end)
    events.on(session.bus,"wall_contact",function(d)
        if session.karts and d.kind=="barrier" then wall("wall_scrape",d,"tangent_speed") end
    end)
    events.on(session.bus,"land",function(d)
        local k=session.karts and session.karts[d.driver_id]
        if not k then return skip("no_kart") end
        local tyre=session.tyres and session.tyres[d.driver_id]
        local metal=tyre and tyre.material=="metal" or false
        local spec=cfg.kinds.landing
        if (d.impact_speed or 0)<(metal and spec.metal_min or spec.min) then return skip("small") end
        if not near(session,k,cfg.near) then return skip("far") end
        local cue,why=gate.accept(state.gate,"landing",d,session.race.elapsed,k.surface)
        if not cue then return skip(why) end
        local sin,cos=math.sin(k.yaw or 0),math.cos(k.yaw or 0)
        local color=metal and cfg.colors.metal or (cue.intensity>=1 and cfg.colors.hot or cfg.colors.warm)
        -- the rear wheels throw them sideways, one burst on each side
        for _,side in ipairs({-1,1}) do
            local req=request(cfg,cue,k.x-sin*.8+cos*side*.65,(k.y or 0)-(k.ride or .28)+.15,k.z-cos*.8-sin*side*.65,cos*side*.8+sin*.4,-sin*side*.8+cos*.4,(k.vx or 0)*.5,(k.vz or 0)*.5,1.6+1.2*cue.intensity,color,"landing",metal)
            req.count=math.max(1,math.floor(req.count/2))
            state.spawned=state.spawned+req.count
            done("landing",cue,req)
        end
    end)
    return state
end
-- A restart or a cut: nothing of the old race may delay a cue of the new one.
function M.reset(state) gate.reset(state.gate);state.refused,state.requests,state.spawned={}, 0,0 end
return M
