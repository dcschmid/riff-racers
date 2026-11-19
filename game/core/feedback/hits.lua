-- Sparks for hard contacts (Sprint 3, AP-09; docs/engineering/vfx-sprint-3/03-driving-effects.md, section Sparks). The consumer of the cue gate (game/core/feedback/gate.lua): it listens on the
-- race's own bus like effects.lua does, asks the gate for a cue, and turns an accepted cue into a spark request {x, y, z, dx, dz, up, speed, intensity, count, color, kind} that effects.burst draws.
--   kart against kart   significant_collision kind=kart   at the midpoint of the two karts, along the tangential part of their relative velocity (the surfaces slide past each other)
--   kart against wall   significant_collision kind=barrier at the face of the roadside barrier nearest the kart (track/material.lua wall_hit), along the road in the direction of travel
--   scraping a wall     wall_contact kind=barrier             the same place, from a tangential speed on (a graze that never presses into the wall)
--   hard landing        land                                  at the rear wheels, sideways, only from a hard impact (or a lower one on a metal route)
-- The wall events carry the contact point and the normal (px, py, pz, nx, nz, added to the Bullet script's events for exactly this); without them (an older event, a test) the point is derived from the
-- road geometry. What the barrier is made of decides the effect: metal (and rail, heavy) throws sparks, a stone or an ice barrier throws chips of its own colour (vfx.json sparks.walls). A kart on a metal route
-- throws white-blue sparks where it hits a wall, like on a landing.
-- A Riff Rewind playback has no events (its bus is empty): M.derive recognises the same three kinds of contact from the recorded kart states of the playback scene and feeds the same handlers.
-- Only what the events carry decides: an event below the smallest value that throws sparks (vfx.json `sparks.kinds.<kind>.min`) never reaches the gate, a stone barrier (the Cathedral's
-- `barrier_zones`) throws none, a contact far from the followed kart spawns nothing. A kart that overtakes touches nothing and throws nothing. Visual only: it reads the events, the karts and the
-- tyre state and writes nothing back to the race (no event, no kart field, no race state); the collision response, the damage and every rule are untouched.
local events=require "game.core.audio.events"
local gate=require "game.core.feedback.gate"
local material=require "game.core.track.material"
local data=require "game.content.foundation.vfx"
local query=require "game.core.track.query"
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
M.near=near           -- jumps.lua asks the same question
-- How much the effect of kart `k` matters to the player (Sprint 3, AP-11): 3 = it IS one of the human karts, 2 = it is within `relevance.near_radius` of one (a contact the player sees up close), 1 = any other
-- kart within `reach` (a contact farther away), nil = beyond `reach` (asks for nothing). Visual priority only: nothing of the race reads it.
function M.relevance(session,k,reach)
    local limit=reach*reach
    local near_limit=((data.global.relevance and data.global.relevance.near_radius) or 25)^2
    local humans=session.humans
    if humans and next(humans) then
        local best
        for _,h in pairs(humans) do
            local f=session.karts[h.entrant_id or 1]
            if f then
                if f==k then return 3 end
                local d=dist2(k,f)
                if d<=near_limit then best=2 elseif d<=limit and not best then best=1 end
            end
        end
        return best
    end
    local f=session.karts[1]
    if f==nil then return 1 end
    if f==k then return 3 end
    local d=dist2(k,f)
    return d<=near_limit and 2 or d<=limit and 1 or nil
end
-- Other consumers of the playback derivation (jumps.lua): `fn(d)` is called with what the live event would have carried, for kind = "takeoff" or "landing".
function M.on_derived(state,kind,fn)
    state.hooks=state.hooks or {}
    local list=state.hooks[kind]
    if not list then list={};state.hooks[kind]=list end
    list[#list+1]=fn
end
local function fire(state,kind,d)
    local list=state.hooks and state.hooks[kind]
    if list then for i=1,#list do list[i](d) end end
end
local function request(cfg,cue,x,y,z,dx,dz,kx,kz,up,color,kind,metal,debris)
    local spec=cfg.kinds[cue.kind]
    local count=math.floor(spec.max_count*cue.intensity*(debris and cfg.debris.share or 1)+.5)
    if count<1 then count=1 end
    local len=math.sqrt(dx*dx+dz*dz)
    if len<1e-6 then dx,dz,len=0,1,1 end
    local base,gain=cfg.speed_base,cfg.speed_gain
    if debris then base,gain=cfg.debris.speed_base,cfg.debris.speed_gain end
    -- `cool`: what a spark's colour is multiplied by as it cools to an ember (vfx.json sparks.look.cooling); chips do not cool
    return {x=x,y=y,z=z,dx=dx/len,dz=dz/len,vx=kx,vz=kz,up=up,speed=base+gain*cue.intensity,intensity=cue.intensity,count=count,color=color,kind=kind,metal=metal,debris=debris or false,
        cool=(not debris) and (metal and cfg.look.cooling.metal or cfg.look.cooling.warm) or nil}
end
-- One set of listeners per bus (the idiom of effects.lua): `emit(request)` is called for every spark request. Returns the state (gate, counters, handlers) for the tests and tools.
function M.bind(session,emit)
    local cfg=data.sparks
    local state={gate=gate.new{track=session.track and session.track.id},refused={},requests=0,spawned=0,session=session,lost={0,0,0}}
    local function skip(why) state.refused[why]=(state.refused[why] or 0)+1 end
    -- a cue that the gate refused for lack of room (its kind is full, or the global budget): counted by how much the kart matters (state.lost[rank]), for the development census
    local function lose(why,rank) if why=="kind_full" or why=="budget" or why=="reserved" then state.lost[rank]=state.lost[rank]+1 end end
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
        local look=cfg.walls.styles[style] or cfg.walls.styles.metal
        local rank=M.relevance(session,k,cfg.near)
        if not rank then return skip("far") end
        local cue,why=gate.accept(state.gate,kind,d,session.race.elapsed,k.surface,rank)
        if not cue then lose(why,rank);return skip(why) end
        local debris=look.effect=="chips"
        local tyre=session.tyres and session.tyres[d.driver_id]
        local metal=(not debris) and tyre and tyre.material=="metal" or false
        local color=debris and look.color or metal and cfg.colors.metal or (cue.intensity>=1 and cfg.colors.hot or cfg.colors.warm)
        local x,z,dx,dz,kx,kz
        local kvx,kvz=k.vx or 0,k.vz or 0
        if d.nx and d.px then
            -- The real contact: the point and the normal (from the wall toward the kart) of Bullet's contact response. A spark never goes into the wall it comes from (it would fly through it, hidden behind
            -- the barrier): the burst starts a hand's breadth out from the contact, inherits only the kart's speed ALONG the wall, and is thrown along the wall and a little away from it.
            local nl=math.sqrt(d.nx*d.nx+d.nz*d.nz)
            local nx,nz=d.nx/nl,d.nz/nl
            local tx,tz=-nz,nx
            if kvx*tx+kvz*tz<0 then tx,tz=-tx,-tz end
            -- Bullet's contact point lies in the wall's own thickness (measured: about the centre line of the 0.5 m barrier, 0.25 m behind its face), so the start is clamped to the kart's own side toward
            -- the wall: never farther than one kart radius from the kart's centre along the normal, and a hand's breadth out of it
            local rx,rz=d.px-k.x,d.pz-k.z
            local depth=-(rx*nx+rz*nz)                                   -- how far the point lies from the kart's centre toward the wall (n points from the wall to the kart)
            local tpx,tpz=rx+depth*nx,rz+depth*nz                        -- the part of the offset along the wall
            if depth>M.RADIUS then depth=M.RADIUS elseif depth<0 then depth=0 end
            x,z=k.x+tpx-nx*depth+nx*.1,k.z+tpz-nz*depth+nz*.1
            local along=(kvx*tx+kvz*tz)*.5
            kx,kz=tx*along,tz*along
            dx,dz=tx*.85+nx*.35,tz*.85+nz*.35
        else
            local wx,wz,tx,tz,side=material.wall_hit(track,k)
            if not wx then
                -- no roadside wall under the kart (a route wall, a pit wall) and no contact data: the burst leaves the kart's own position along its travel, the generic fallback
                x,z,dx,dz,kx,kz=k.x,k.z,kvx,kvz,kvx*.4,kvz*.4
            else
                local yaw=track.points[k.track_node].yaw
                local ix,iz=-math.cos(yaw)*side,math.sin(yaw)*side            -- the unit vector from the wall toward the road
                x,z=wx+ix*.2,wz+iz*.2
                local along=(kvx*tx+kvz*tz)*.5
                kx,kz=tx*along,tz*along
                dx,dz=tx*.85+ix*.35,tz*.85+iz*.35
            end
        end
        local req=request(cfg,cue,x,(k.y or 0)-(k.ride or .28)+.35,z,dx,dz,kx,kz,2.2+1.5*cue.intensity,color,kind,metal,debris)
        if debris then req.accent,req.accent_share=look.accent,look.accent_share end
        req.rank=rank
        state.spawned=state.spawned+req.count
        done(kind,cue,req)
    end
    local function kart_kart(d)
        if (d.impact_speed or 0)<cfg.kinds.collision_kart.min then return skip("small") end
        local a,b=session.karts[d.driver_id],session.karts[d.other_id]
        if not (a and b) then return skip("no_kart") end
        local rank=math.max(M.relevance(session,a,cfg.near) or 0,M.relevance(session,b,cfg.near) or 0)      -- the contact matters as much as the kart in it that matters most
        if rank==0 then return skip("far") end
        local cue,why=gate.accept(state.gate,"collision_kart",d,session.race.elapsed,a.surface,rank)
        if not cue then lose(why,rank);return skip(why) end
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
        req.rank=rank
        state.spawned=state.spawned+req.count
        done("collision_kart",cue,req)
    end
    local function landing(d)
        local k=session.karts and session.karts[d.driver_id]
        if not k then return skip("no_kart") end
        local tyre=session.tyres and session.tyres[d.driver_id]
        local metal=tyre and tyre.material=="metal" or false
        local spec=cfg.kinds.landing
        if (d.impact_speed or 0)<(metal and spec.metal_min or spec.min) then return skip("small") end
        local rank=M.relevance(session,k,cfg.near)
        if not rank then return skip("far") end
        local cue,why=gate.accept(state.gate,"landing",d,session.race.elapsed,k.surface,rank)
        if not cue then lose(why,rank);return skip(why) end
        local sin,cos=math.sin(k.yaw or 0),math.cos(k.yaw or 0)
        local color=metal and cfg.colors.metal or (cue.intensity>=1 and cfg.colors.hot or cfg.colors.warm)
        -- the rear wheels throw them sideways, one burst on each side
        for _,side in ipairs({-1,1}) do
            local req=request(cfg,cue,k.x-sin*.8+cos*side*.65,(k.y or 0)-(k.ride or .28)+.15,k.z-cos*.8-sin*side*.65,cos*side*.8+sin*.4,-sin*side*.8+cos*.4,(k.vx or 0)*.5,(k.vz or 0)*.5,1.6+1.2*cue.intensity,color,"landing",metal)
            req.count=math.max(1,math.floor(req.count/2))
            req.rank=rank
            state.spawned=state.spawned+req.count
            done("landing",cue,req)
        end
    end
    state.on_kart,state.on_wall,state.on_landing=kart_kart,wall,landing
    events.on(session.bus,"significant_collision",function(d)
        if not session.karts then return end
        if d.kind=="kart" then kart_kart(d)
        elseif d.kind=="barrier" then wall("collision_wall",d,"impact_speed") end
    end)
    events.on(session.bus,"wall_contact",function(d)
        if session.karts and d.kind=="barrier" then wall("wall_scrape",d,"tangent_speed") end
    end)
    events.on(session.bus,"land",function(d) landing(d) end)
    return state
end
-- A restart or a cut: nothing of the old race may delay a cue of the new one.
function M.reset(state) gate.reset(state.gate);state.refused,state.requests,state.spawned={}, 0,0;state.prev=nil;state.lost={0,0,0} end

-- ---- Riff Rewind playback: the contacts a recording no longer sends ------------------------------------------------------------------------------------------------------------------------------
-- The playback scene (game/core/rewind/playback.lua) holds the recorded karts (position, speed, velocity, grounded, airtime) but its bus is empty. Called once per frame from effects.step with the
-- frame's playback time `dt` (0 while the clip fades in): it compares each kart with its state of the previous frame and sends the SAME handlers what the live events would have carried:
--   a kart that lands (grounded again after the air) with the vertical speed it had                         -> landing
--   two karts whose circles overlap and that close on each other                                              -> kart against kart (the closing speed along the line between them)
--   a kart within a kart radius of the roadside wall that loses speed toward it / slides along it             -> wall hit / scrape (impact = the speed toward the wall it lost)
-- Only karts near the followed kart are looked at (the effect is not drawn farther away). A jump of more than 7 m between two frames (a cut, a recovery) is no contact.
M.RADIUS=.85                  -- game/core/kart/tuning.lua radius
function M.derive(state,session,dt)
    if not (state and dt and dt>0 and session.karts and session.track) then return end
    local cfg=data.sparks
    local prev=state.prev
    if not prev then prev={};state.prev=prev end
    local karts=session.karts
    local reach=cfg.near
    for i,k in ipairs(karts) do
        local p=prev[i]
        if not p then p={};prev[i]=p end
        local seen=p.x~=nil
        local jumped=seen and ((k.x-p.x)^2+(k.z-p.z)^2>49)
        if seen and not jumped and near(session,k,reach) then
            -- landing: the vertical speed of the frame before the ground was found again
            if k.grounded and not p.grounded and (p.vy or 0)<-1 then
                local d={driver_id=i,airtime=p.air or 0,impact_speed=-p.vy}
                state.on_landing(d)
                fire(state,"landing",d)
            end
            -- take-off: the ground is left upward (a kart that merely stops touching a crest does not rise)
            if p.grounded and not k.grounded and (k.y-p.y)/dt>1.5 then fire(state,"takeoff",{driver_id=i}) end
            -- the roadside wall
            local track=session.track
            local node,along=query.nearest_local(track,k.x,k.z,k.y,k.track_node)
            local pt=track.points[node]
            local lateral=(k.x-pt.x-pt.dx*along)*math.cos(pt.yaw)-(k.z-pt.z-pt.dz*along)*math.sin(pt.yaw)
            k.track_node,k.track_lateral=node,lateral             -- the playback scene is a facade of the viewer's own: the road coordinates hands material and wall_hit what they need
            if k.grounded then
                local face=(pt.width or track.width)/2+(pt.shoulder or track.shoulder)-.25
                local side=lateral>=0 and 1 or -1
                -- The kart's side touches the wall: its centre is one radius from the face (the response keeps it there), give or take a hand's breadth. NOT beyond it: a kart 30 m to the side is on a shortcut
                -- route (found in the engine: a catwalk 31 m from the road threw "wall scrapes" all along), and a kart that merely crosses the band (a route entrance) is not scraping a wall either.
                if math.abs(math.abs(lateral)-face)<=M.RADIUS+.12 then
                    local ux,uz=math.cos(pt.yaw)*side,-math.sin(pt.yaw)*side        -- toward the wall
                    local before=(p.vx or 0)*ux+(p.vz or 0)*uz
                    local now=(k.vx or 0)*ux+(k.vz or 0)*uz
                    local lost=before-now
                    local tangent=math.abs((k.vx or 0)*uz-(k.vz or 0)*ux)
                    local d={driver_id=i,kind="barrier",impact_speed=lost>0 and lost or 0,tangent_speed=tangent}
                    if lost>0 then state.on_wall("collision_wall",d,"impact_speed") end
                    if tangent>=cfg.kinds.wall_scrape.min and before>-1 and now<3 then state.on_wall("wall_scrape",d,"tangent_speed") end     -- a scrape does not press into the wall: the speed toward it is gone
                end
            end
        end
        p.vy=seen and (k.y-p.y)/dt or 0
        p.ovx,p.ovz=p.vx,p.vz                    -- the velocity of the frame before: a recorded state is AFTER the contact response, the frame before it is what the karts hit with
        p.x,p.y,p.z,p.vx,p.vz,p.grounded,p.air=k.x,k.y,k.z,k.vx,k.vz,k.grounded,k.airtime
    end
    -- kart against kart: the circles touch (the recorded state is after the response that pushed them apart) and the karts close on each other
    for i=1,#karts-1 do
        local a=karts[i]
        if near(session,a,reach) then
            for j=i+1,#karts do
                local b=karts[j]
                local dx,dz=a.x-b.x,a.z-b.z
                local d2=dx*dx+dz*dz
                if d2<(M.RADIUS*2+.2)^2 and math.abs((a.y or 0)-(b.y or 0))<1.2 then     -- touching: the response of the step has already pushed the circles apart (+0.2 m)
                    local dist=math.sqrt(d2)
                    local nx,nz=1,0
                    if dist>.001 then nx,nz=dx/dist,dz/dist end
                    local closing=-((a.vx or 0)-(b.vx or 0))*nx-((a.vz or 0)-(b.vz or 0))*nz
                    local pa,pb=prev[i],prev[j]
                    if pa and pb and pa.ovx and pb.ovx then       -- the speed they closed with before the response took it away
                        local before=-(pa.ovx-pb.ovx)*nx-(pa.ovz-pb.ovz)*nz
                        if before>closing then closing=before end
                    end
                    if closing>0 then state.on_kart({driver_id=i,other_id=j,kind="kart",impact_speed=closing}) end
                end
            end
        end
    end
end
return M
