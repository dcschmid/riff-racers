-- The arena answers the race (Sprint 3, AP-12; docs/engineering/vfx-sprint-3/04-metal-world-effects.md, Iron Chorus): a swell of the music energy that the crowd, the flame towers, the emissive accents and the
-- stage light pools already read (game/core/audio/presentation.lua), started by events of the race and by nothing else: the race starts (GO), a human kart starts its last lap, a human kart takes the flag and,
-- on a track whose profile asks for it (AP-13), a human kart lands a jump while it is on a shortcut route, and (Sprint 3, AP-18) a human kart passes another one (game/core/environment/passes.lua: the same
-- definition as the tribunes use; a small swell, at most one per `pass_cooldown` seconds).
-- AP-18 also lets the track's BANNERS answer the swell (`flutter`, read by game/core/environment/life.lua): the cloth gets a second, quicker sway on top of its own while the arena cheers.
-- NOT a beat: the audible music of the track has its own tempo and phase, nothing here claims a rhythm (the profile in vfx.json `tracks.<id>.atmosphere` says why). A track without that profile has no cheer:
-- `session.cheer` stays nil and everything reads what it read before.
-- State, not events: the edges are found by reading the race (`race.go_serial`, `drivers[i].laps`, `drivers[i].finished`) once per frame; no listener, nothing is written to the race. Visual only.
local data=require "game.content.foundation.vfx"
local passes=require "game.core.environment.passes"
local comfort=require "game.core.environment.comfort"
local M={}
function M.new() return {value=0,target=0,go=nil,final={},finished={},air={},age=0,last_pass=-1e9,passes=passes.new()} end
-- A restart or a cut: the arena forgets what it was cheering.
function M.reset(state)
    state.value,state.target,state.go=0,0,nil
    state.final,state.finished,state.air={}, {}, {}
    state.age,state.last_pass=0,-1e9
    passes.reset(state.passes)
end
-- Development only (racing.cap_stage_off=1|pass|banner, game/core/build_info.lua: inert in a release): leaves the two AP-18 additions out of the SAME build, for A/B films of a track that had a swell before.
local stage_off
local function off(part)
    if stage_off==nil then stage_off=require("game.core.build_info").dev_config("racing.cap_stage_off","0") end
    return stage_off=="1" or stage_off==part
end
local function profile(session)
    local track=session.track and data.tracks[session.track.id or ""]
    return track and track.atmosphere and track.atmosphere.cheer or nil
end
local calm=comfort.calm                  -- (AP-20: the settings are read in one place, game/core/environment/comfort.lua)
-- Reduced motion takes the banners' extra sweep away altogether (the cloth keeps its own gentle sway); reduced flashing only calms the swell (`calm` below), which the banners follow.
local still=comfort.motion
local function kick(state,gain) if gain and gain>state.target then state.target=gain end end
-- Once per frame. Sets `session.cheer` (0..cap) and returns it; nil without a profile.
function M.step(state,session,dt)
    local p=profile(session)
    if not p then session.cheer=nil;return nil end
    local race=session.race
    if race.paused then return session.cheer or 0 end
    state.age=state.age+dt
    -- the three events, found as edges of the race state
    if race.phase=="racing" and race.go_serial and state.go~=race.go_serial then state.go=race.go_serial;kick(state,p.go) end
    local humans=session.humans
    -- A Riff Rewind playback has no events: its scene is a recorded copy of the karts with `race.drivers[i]={finished=false}` (game/core/rewind/playback.lua), no laps, no places. The swell only dies away there
    -- (found by the AP-23 soak run, which played a playback in the engine: `d.laps` was nil; crowd.lua has returned early for a playback since AP-17).
    if humans and not session.rewind_playback then
        for _,h in pairs(humans) do
            local id=h.entrant_id or 1
            local d=race.drivers[id]
            if d then
                if d.finished then
                    if not state.finished[id] then state.finished[id]=true;kick(state,p.finish) end
                else
                    if d.laps>=(session.track.laps or 0)-1 and (session.track.laps or 0)>1 and not state.final[id] then
                        state.final[id]=true;kick(state,p.final_lap)
                    end
                    -- (AP-18) a pass: read from the ranks like the tribunes do, one small swell per `pass_cooldown` seconds, never in a playback
                    if p.pass and not off("pass") and race.phase=="racing" and not session.rewind_playback
                        and passes.step(state.passes,p.pass_after,p.pass_hold,p.pass_distance,session,id,dt)
                        and state.age-state.last_pass>=(p.pass_cooldown or 6) then
                        state.last_pass=state.age;kick(state,p.pass)
                    end
                end
            end
            -- (AP-13) a human kart that lands a jump while it is on a shortcut route: the flight is timed from the kart's own `grounded`, the route is the race's own `routes[id].active` (it is cleared the same tick a
            -- jump falls short of the deck, so a fall into the pit is not cheered). A track whose profile has no `route_landing` never looks.
            if p.route_landing and not session.rewind_playback then
                local k=session.karts and session.karts[id]
                if k then
                    if k.grounded==false then state.air[id]=(state.air[id] or 0)+dt
                    else
                        local air=state.air[id] or 0
                        state.air[id]=0
                        local routes=session.routes and session.routes[id]
                        if air>=(p.route_air or .35) and routes and routes.active then kick(state,p.route_landing) end
                    end
                end
            end
        end
    end
    -- the swell follows its target, the target dies away
    state.target=state.target*math.exp(-dt/p.decay)
    if state.target<.004 then state.target=0 end
    state.value=state.value+(state.target-state.value)*(1-math.exp(-p.attack*dt))
    if state.value<.004 and state.target==0 then state.value=0 end
    local v=state.value
    if v>0 and calm() then v=v*p.calm end
    session.cheer=v
    return v
end
-- The energy the arena shows: the music's own energy plus the swell, never more than the profile's cap (`cap` is also the most the shader and the light pools take: lighting.lua clamps at 1.4).
function M.energy(session,energy)
    local c=session.cheer
    if not c or c<=0 then return energy end
    local p=profile(session)
    local cap=p and p.cap or 1.6
    local total=energy+c*(p and p.energy or 1)             -- `energy` of the profile: the share of the swell that the music energy takes (the light pools and the emissive accents read it); flames and crowd take the whole swell
    return total>cap and (energy>cap and energy or cap) or total
end
-- How much extra the banners sway while the arena cheers (AP-18): the swell times the profile's `banner` share, 0 without a swell, without the share, and under reduced motion. life.lua hands it to
-- life.lua as a second, quicker sway on the banner's stationary pivot (its native sweep is not touched, nothing restarts); never more than FLUTTER_MAX of the banner's own amplitude.
M.FLUTTER_MAX=.6        -- the most a banner's extra sway may be, as a share of its own amplitude: the widest sum is 1.6 times the banner's sweep
function M.flutter(session)
    local c=session.cheer
    if not c or c<=0 then return 0 end
    local p=profile(session)
    local share=p and p.banner
    if not share or off("banner") or still() then return 0 end
    return math.min(M.FLUTTER_MAX,share*c)
end
-- How much bigger a prop of this class is while the arena cheers: the flame towers flare (`flame` of the profile): 1 without a swell, on every other track, for any other class. (Sprint 3, AP-17: the crowd is not
-- lifted by the swell any more: it answers the same events by groups, game/core/environment/crowd.lua, with delay, spread and priorities.)
function M.boost(session,class)
    local c=session.cheer
    if not c or c<=0 or class~="fire" then return 1 end
    local p=profile(session)
    return 1+((p and p.flame) or 0)*c
end
return M
