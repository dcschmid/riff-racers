-- Sparks where a press ram lands (Sprint 3, AP-13; docs/engineering/vfx-sprint-3/04-metal-world-effects.md, Razorline Riot): the Core Pit's six hanging presses fall on a fixed footprint of the road on a
-- fixed cycle (game/core/track/gimmicks.lua, driven by the race clock only). The ram, its warning lamp and its collision all read that one pure cycle; so does this module: it finds the moment the strike stage
-- ends (the ram has reached the road) as an EDGE of the cycle count and asks for a short fan of sparks along the ram's inner face. State, not events: no listener, nothing is written to the race, the karts or
-- the hazard. Only a track whose profile has `atmosphere.strikes` (vfx.json) asks for anything; every other track keeps what it had.
-- The sparks fly along the road axis (both ways) and up from the ram's inner face, which lies on the struck half of the road: they never start over the open lane. They go through the cue gate (profile
-- `press_strike`: its budget, quality share and reduced-flashing calm) and the 18-object spark pool at the rank of their distance to the human kart (hits.relevance): a strike never takes a spark of the
-- player's own kart, and a press farther than `near` metres from every human kart asks for nothing.
local data=require "game.content.foundation.vfx"
local gate=require "game.core.feedback.gate"
local hits=require "game.core.feedback.hits"
local gimmicks=require "game.core.track.gimmicks"
local M={}
M.log=nil           -- development only (game/main/devcap.lua): function(kind, hazard, {count, rank, x, z} or the refusal's reason) once per accepted strike and for every refusal by the gate
function M.new(session)
    return {gate=gate.new{track=session.track and session.track.id},last={},broke={},clock=nil,strikes=0,breaks=0,spawned=0,refused={},lost={0,0,0}}
end
-- A restart or a cut: forget the cycle counts and the cooldowns, so the first frame of the new moment only looks.
function M.reset(state)
    gate.reset(state.gate)
    state.last,state.clock={}, nil
end
local function profile(session)
    local track=session.track and data.tracks[session.track.id or ""]
    return track and track.atmosphere and track.atmosphere.strikes or nil
end
M.profile=profile
-- The seconds into its cycle at which the ram has reached the road (the end of the strike stage), the same bookkeeping as gimmicks.piston / gimmicks.stage.
function M.landed(h) return h.period-h.telegraph-h.strike-h.extended-h.retract+h.telegraph+h.strike end
-- Which strike of this hazard the race clock `t` is past (-1 before the first one): an integer that only ever grows with the clock.
function M.cycle(h,t) return math.floor((t-(h.offset or 0)-M.landed(h))/h.period) end
-- The ram's inner face on the road: world x, z of the point `forward` metres along the road from the hazard's node and on the face (the struck side), plus the unit vector along the road.
function M.face(track,h)
    local p=track.points[h.node]
    local sin,cos=math.sin(p.yaw),math.cos(p.yaw)
    local wall=(p.width or track.width)/2+(p.shoulder or track.shoulder)-.25      -- the same wall line as gimmicks.collide
    local lateral=h.side*(wall-h.reach)
    return p.x+lateral*cos,p.z-lateral*sin,p.y or 0,sin,cos
end
local function skip(state,why) state.refused[why]=(state.refused[why] or 0)+1 end
-- One fan of sparks or chips along the road ahead of a point and one behind it. `contact`: the key of its cooldown in the gate.
local function fan(state,cfg,emit,h,t,contact,rank,x,y,z,sin,cos)
    -- no relevance for the gate: its reserved last slot belongs to a human kart's own cue, and a press is nobody's; the rank still decides what the strike may take from the spark pool
    local cue,why=gate.accept(state.gate,"press_strike",{contact_id=contact},t)
    if not cue then
        skip(state,why)
        if why=="kind_full" or why=="budget" or why=="reserved" then state.lost[rank]=state.lost[rank]+1 end
        if M.log then M.log("press_strike",h,why) end
        return false
    end
    local count=math.max(2,math.floor(cfg.count*cue.intensity+.5))
    local half=math.floor(count/2)
    local speed=cfg.speed*(.6+.4*cue.intensity)
    local color=cfg.color or data.sparks.colors.warm
    local cool=data.sparks.look.cooling.warm
    -- (AP-16) `debris`: not sparks but chips of the thing that landed (a shelf of ice: the flat tumbling pieces of the roadside ice wall, `accent` in a share of them)
    local chips=cfg.debris==true
    for _,dir in ipairs({1,-1}) do
        local req={x=x,y=y+(cfg.height or .12),z=z,dx=sin*dir,dz=cos*dir,vx=0,vz=0,up=cfg.up,speed=speed,intensity=cue.intensity,
            count=dir==1 and count-half or half,color=color,kind="press_strike",metal=not chips,debris=chips,cool=(not chips) and cool or nil,rank=rank,scale=cfg.scale,life=cfg.life,
            accent=chips and cfg.accent or nil,accent_share=chips and cfg.accent_share or nil}
        state.spawned=state.spawned+req.count
        emit(req)
    end
    if M.log then M.log("press_strike",h,{count=count,rank=rank,x=x,z=z}) end
    return true
end
-- Once per frame, not paused, not a playback. `emit(request)` receives what effects.burst takes. Returns the number of strikes found this frame.
function M.step(state,session,emit)
    local cfg=profile(session)
    if not cfg then return 0 end
    local track=session.track
    local t=session.clock and session.clock.time
    if type(t)~="number" or not track.timed_hazards then return 0 end
    -- a clock that went back or jumped (a restart, a cut, a long hitch) is a new look, not a strike
    local jumped=state.clock~=nil and (t<state.clock or t-state.clock>.5)
    state.clock=t
    if jumped then state.last={} end
    local kinds=cfg.kinds
    local found=0
    for _,h in ipairs(track.timed_hazards) do
        local wanted=false
        for i=1,#kinds do if kinds[i]==h.kind then wanted=true;break end end
        -- (AP-16: Frostfire Run's two falling shelves of ice use this module too, with `debris`: chips instead of sparks.)
        -- `ids` (AP-15, optional): only these hazards of that kind. A track with a steel hammer and a falling rock among its presses (Thunderforge) asks for sparks where the hammer lands, not the rock.
        if wanted and cfg.ids then
            wanted=false
            for i=1,#cfg.ids do if cfg.ids[i]==h.id then wanted=true;break end end
        end
        if wanted then
            local n=M.cycle(h,t)
            local before=state.last[h.id]
            state.last[h.id]=n
            if before~=nil and n>before then
                found=found+1
                local x,z,y,sin,cos=M.face(track,h)
                local rank=hits.relevance(session,{x=x,z=z},cfg.near)
                if not rank then skip(state,"far")
                else
                    if fan(state,cfg,emit,h,t,h.id,rank,x,y,z,sin,cos) then state.strikes=state.strikes+1 end
                end
            end
            -- (Sprint 6 F05-T11) a kart smashed the fallen ice (gimmicks.shatter): the pieces fly from the kart, along its way
            local broke=h.brittle and session.hazard_breaks and session.hazard_breaks[h.id]
            broke=broke and broke[gimmicks.cycle(h,t)]
            if broke and state.broke[h.id]~=broke then
                state.broke[h.id]=broke
                local rank=hits.relevance(session,broke,cfg.near)
                if not rank then skip(state,"far")
                elseif fan(state,cfg,emit,h,t,h.id.."_break",rank,broke.x,(track.points[h.node].y or 0)+.5,broke.z,math.sin(broke.yaw),math.cos(broke.yaw)) then state.breaks=state.breaks+1 end
            end
        end
    end
    return found
end
return M
