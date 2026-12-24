-- The spectators (Sprint 3, AP-17; every person on their own since 2026-12-23, docs/crowd-lod.md). Two things live here:
-- `move`: what the movement of the people follows, once per frame for all of them: a clock in bounces (half the music's tempo when that is too fast to jump to), the energy of the music and how much movement the
--   accessibility settings leave. It is written to `session.stands`; the render script hands it to game/render/crowd.vp, where every person moves in their own way. A stand itself never moves.
-- The REACTIONS (docs/engineering/vfx-sprint-3/05-crowd-and-event-reactions.md): the crowd blocks of a track (the `crowd-*` entries of its life data, each one a model of a whole terrace) answer a few events of the
-- race by GROUP: the blocks that stand together form an AREA (a tribune), an event reaches the areas near the place where it happened, the wave runs away from that place at a speed, every block has its own fixed delay
-- and strength (a hash of its id: the same every time, never random), an event of a higher priority takes an area over, and only a few areas react at once. The only thing it says is how much more excited the people of a
-- block are (`crowd.boost`, sent by life.lua as `crowd_react`): more of them jump, and they jump higher.
-- The events are STATE edges read from the race, once per frame, like game/core/environment/cheer.lua: no listener, nothing is written to the race, a Riff Rewind playback has none:
--   go         the race starts (race.go_serial) -> the areas near each human kart (the grid)
--   final_lap  a human kart starts its last lap
--   finish     a human kart takes the flag
--   pass       a human kart gains a place and the kart it passed is really racing, in reach and not in the pit lane (the rank must hold for `pass_hold` seconds; the first `pass_after` seconds are the start, not a pass)
--   landing    a human kart touches down after at least `landing_air` seconds in the air
-- Championship events have no tribune in the race world: NOT IMPLEMENTED (the championship screens are the UI's).
-- The numbers are a track's profile in game/content/foundation/vfx.json `tracks.<id>.atmosphere.crowd` (a design choice, not a measurement); a track without it has no group reaction, and `racing.cap_fx_arena_off=1|crowd`
-- (development only) leaves it out. Visual only.
local depth=require "game.core.environment.depth"
local passes=require "game.core.environment.passes"
local comfort=require "game.core.environment.comfort"
local M={}
M.log=nil           -- development only (game/main/devcap.lua): function(kind, x, z, blocks, areas) for every event that reaches at least one block
local JUMP=30       -- metres the followed kart may move in one frame: more is a cut (a respawn, a Riff Rewind clip, a camera that changed hands): the reactions of the place left behind are dropped
local function hash(id,k)
    local h=2166136261+k*16777619
    for i=1,#id do h=(h*31+id:byte(i))%4294967296 end
    h=(h*1103515245+12345+k*7919)%2147483648
    return h/2147483648
end
local function dist(ax,az,bx,bz) local dx,dz=ax-bx,az-bz;return math.sqrt(dx*dx+dz*dz) end
local calm=comfort.motion          -- (AP-20: the settings are read in one place, game/core/environment/comfort.lua)
-- `items` are the life state's objects: the ones of class `crowd` are the blocks.
function M.new(items)
    local state={blocks={},by_item={},areas={},gap=nil,calm=1,passes=passes.new()}
    for _,item in ipairs(items or {}) do
        if item.class=="crowd" then
            local p=item.config.position
            local id=tostring(item.config.id or (#state.blocks+1))
            local b={item=item,id=id,x=p[1],z=p[3],j1=hash(id,1),j2=hash(id,2),j3=hash(id,3)}
            state.blocks[#state.blocks+1]=b
            state.by_item[item]=b
        end
    end
    M.reset(state)
    return state
end
-- The blocks that stand within `gap` metres of each other (directly or through a neighbour) are one area, a tribune.
local function build_areas(state,gap)
    local parent={}
    local function find(i) while parent[i]~=i do parent[i]=parent[parent[i]];i=parent[i] end return i end
    for i=1,#state.blocks do parent[i]=i end
    for i=1,#state.blocks do
        for j=i+1,#state.blocks do
            if dist(state.blocks[i].x,state.blocks[i].z,state.blocks[j].x,state.blocks[j].z)<=gap then parent[find(i)]=find(j) end
        end
    end
    local by_root,areas={}, {}
    for i,b in ipairs(state.blocks) do
        local r=find(i)
        local a=by_root[r]
        if not a then a={blocks={},last={},active_until=-1e9,prio=0};by_root[r]=a;areas[#areas+1]=a end
        a.blocks[#a.blocks+1]=b
        b.area=a
    end
    state.areas,state.gap=areas,gap
end
local function clear_levels(state)
    for _,b in ipairs(state.blocks) do b.r=nil end
    for _,a in ipairs(state.areas) do a.active_until,a.prio=-1e9,0 end
end
-- A restart, a Riff Rewind playback or a cut: nothing of the old moment is cheered or remembered.
function M.reset(state)
    clear_levels(state)
    for _,a in ipairs(state.areas) do a.last={} end
    state.final,state.finished,state.air={}, {}, {}
    passes.reset(state.passes)
    state.go=nil
    state.fx,state.fz,state.playback=nil,nil,nil
end
local function profile(session) return depth.part(session.track,"crowd") end
-- The reaction of a block right now (0 before its start, rising over `attack`, held, then dying away with `tau`).
local function level(r,now)
    local t=now-r.t0
    if t<0 then return 0 end
    if t<r.attack then return r.peak*(t/r.attack) end
    t=t-r.attack
    if t<r.hold then return r.peak end
    return r.peak*math.exp(-(t-r.hold)/r.tau)
end
-- How excited a block is right now: 1 without a reaction, 1 + the level of the reaction while it lasts. `now` is the life clock (it stands still while the race is paused).
function M.boost(state,item,now)
    local b=state and state.by_item[item]
    local r=b and b.r
    if not r then return 1 end
    if now>r.t0+r.attack+r.hold+5*r.tau then b.r=nil;return 1 end
    return 1+math.max(0,level(r,now)*state.calm)
end
local FAST,CALM,COMING=130,.35,.25      -- beats per minute above which people bounce on every second beat; the share of the movement that REDUCED MOTION leaves; how much of the crowd comes or goes per second when AUTO
                                        -- changes the quality tier (one person here, one there, never a whole stand at once)
function M.move(session,dt,bpm,energy,share)
    local s=session.stands
    if not s then s={bounce=0};session.stands=s end
    s.bounce=s.bounce+dt*bpm/(bpm>FAST and 120 or 60)
    s.energy,s.motion=energy,calm() and CALM or 1
    local now=s.share or share
    s.share=now<share and math.min(share,now+COMING*dt) or math.max(share,now-COMING*dt)
end
-- An event at (x, z): which areas react, from the nearest to the followed kart on, as many as `max_areas` allow; returns the number of blocks that got a reaction.
local function trigger(state,p,kind,x,z,now,focus)
    local spec=p.events and p.events[kind]
    if not spec then return 0 end
    local candidates={}
    for _,a in ipairs(state.areas) do
        local nearest
        for _,b in ipairs(a.blocks) do
            if not b.item.hidden and dist(b.x,b.z,x,z)<=spec.radius and (not focus or dist(b.x,b.z,focus.x,focus.z)<=p.range) then
                local d=focus and dist(b.x,b.z,focus.x,focus.z) or 0
                if not nearest or d<nearest then nearest=d end
            end
        end
        if nearest and (a.last[kind] or -1e9)+spec.cooldown<=now then candidates[#candidates+1]={area=a,d=nearest} end
    end
    table.sort(candidates,function(u,v) return u.d<v.d end)
    local active=0
    for _,a in ipairs(state.areas) do if a.active_until>now then active=active+1 end end
    local room=p.max_areas-active
    local blocks,areas=0,0
    for _,c in ipairs(candidates) do
        local a=c.area
        local allowed
        if a.active_until>now then allowed=spec.priority>a.prio          -- a reaction of a lower or equal priority is not interrupted
        elseif room>0 then room=room-1;allowed=true end
        if allowed then
            local used=false
            for _,b in ipairs(a.blocks) do
                local d=dist(b.x,b.z,x,z)
                if d<=spec.radius and not b.item.hidden then
                    local start=now+math.min(d/p.speed,p.max_delay)+b.j1*p.jitter     -- the wave runs away from the place, but a tribune far down the straight joins within `max_delay`
                    local peak=spec.gain*(1+p.amp_jitter*(2*b.j2-1))*(1-.35*d/spec.radius)
                    -- a block takes the new reaction OVER (it is replaced, never added to): an area is only entered by an event of a higher priority while it reacts, so there is nothing to keep
                    b.r={t0=start,peak=peak,attack=p.attack,hold=spec.hold*(.8+.4*b.j3),tau=spec.decay,prio=spec.priority}
                    a.active_until=math.max(a.active_until,start+p.attack+b.r.hold+3*spec.decay)
                    blocks=blocks+1;used=true
                end
            end
            if used then a.prio=spec.priority;a.last[kind]=now;areas=areas+1 end
        end
    end
    if blocks>0 and M.log then M.log(kind,x,z,blocks,areas) end
    return blocks
end
M.trigger=trigger
-- Once per frame, not paused. `now` is the life clock.
function M.step(state,session,dt,now)
    -- the profile of the track (and the development switch) is looked up once per track, not every frame
    if state.track~=session.track then state.track=session.track;state.profile=profile(session) or false end
    local p=state.profile
    if not p then return end
    if state.gap~=p.area_gap then build_areas(state,p.area_gap) end
    state.calm=calm() and p.calm or 1
    local playback=session.rewind_playback and true or false
    if state.playback~=nil and playback~=state.playback then M.reset(state) end
    state.playback=playback
    local focus=session.karts[session.devcap_target or 1]
    -- a cut of the focus (a respawn, another camera owner): the reactions of the place left behind are dropped
    if focus then
        if state.fx and dist(focus.x,focus.z,state.fx,state.fz)>JUMP then clear_levels(state) end
        state.fx,state.fz=focus.x,focus.z
    end
    if playback then return end            -- a playback has no events: the crowd only has its own motion
    local race=session.race
    local humans=session.humans
    if not humans then return end
    local go=race.phase=="racing" and race.go_serial and state.go~=race.go_serial
    if go then state.go=race.go_serial end
    for _,h in pairs(humans) do
        local id=h.entrant_id or 1
        local d=race.drivers[id]
        local k=session.karts and session.karts[id]
        if d and k then
            if go then trigger(state,p,"go",k.x,k.z,now,focus) end
            if d.finished then
                if not state.finished[id] then state.finished[id]=true;trigger(state,p,"finish",k.x,k.z,now,focus) end
            else
                local laps=session.track.laps or 0
                if laps>1 and d.laps>=laps-1 and not state.final[id] then state.final[id]=true;trigger(state,p,"final_lap",k.x,k.z,now,focus) end
                if race.phase=="racing" and passes.step(state.passes,p.pass_after,p.pass_hold,p.pass_distance,session,id,dt) then trigger(state,p,"pass",k.x,k.z,now,focus) end
            end
            if k.grounded==false then state.air[id]=(state.air[id] or 0)+dt
            else
                local air=state.air[id] or 0
                state.air[id]=0
                if air>=p.landing_air then trigger(state,p,"landing",k.x,k.z,now,focus) end
            end
        end
    end
end
return M
