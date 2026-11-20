-- The arena answers the race (Sprint 3, AP-12; docs/engineering/vfx-sprint-3/04-metal-world-effects.md, Iron Chorus): a swell of the music energy that the crowd, the flame towers, the emissive accents and the
-- stage light pools already read (game/core/audio/presentation.lua), started by events of the race and by nothing else: the race starts (GO), a human kart starts its last lap, a human kart takes the flag and,
-- on a track whose profile asks for it (AP-13), a human kart lands a jump while it is on a shortcut route.
-- NOT a beat: the audible music of the track has its own tempo and phase, nothing here claims a rhythm (the profile in vfx.json `tracks.<id>.atmosphere` says why). A track without that profile has no cheer:
-- `session.cheer` stays nil and everything reads what it read before.
-- State, not events: the edges are found by reading the race (`race.go_serial`, `drivers[i].laps`, `drivers[i].finished`) once per frame; no listener, nothing is written to the race. Visual only.
local data=require "game.content.foundation.vfx"
local M={}
function M.new() return {value=0,target=0,go=nil,final={},finished={},air={}} end
-- A restart or a cut: the arena forgets what it was cheering.
function M.reset(state)
    state.value,state.target,state.go=0,0,nil
    state.final,state.finished,state.air={}, {}, {}
end
local function profile(session)
    local track=session.track and data.tracks[session.track.id or ""]
    return track and track.atmosphere and track.atmosphere.cheer or nil
end
local function calm()
    local ok,prefs=pcall(require,"game.core.preferences.runtime")
    if not ok then return false end
    return prefs.get("accessibility.reduced_flashing")==true or prefs.get("accessibility.reduced_motion")==true
end
local function kick(state,gain) if gain and gain>state.target then state.target=gain end end
-- Once per frame. Sets `session.cheer` (0..cap) and returns it; nil without a profile.
function M.step(state,session,dt)
    local p=profile(session)
    if not p then session.cheer=nil;return nil end
    local race=session.race
    if race.paused then return session.cheer or 0 end
    -- the three events, found as edges of the race state
    if race.phase=="racing" and race.go_serial and state.go~=race.go_serial then state.go=race.go_serial;kick(state,p.go) end
    local humans=session.humans
    if humans then
        for _,h in pairs(humans) do
            local id=h.entrant_id or 1
            local d=race.drivers[id]
            if d then
                if d.finished then
                    if not state.finished[id] then state.finished[id]=true;kick(state,p.finish) end
                elseif d.laps>=(session.track.laps or 0)-1 and (session.track.laps or 0)>1 and not state.final[id] then
                    state.final[id]=true;kick(state,p.final_lap)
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
-- How much bigger a prop of this class is while the arena cheers: the flame towers flare (`flame` of the profile): 1 without a swell, on every other track, for any other class. (Sprint 3, AP-17: the crowd is not
-- lifted by the swell any more: it answers the same events by groups, game/core/environment/crowd.lua, with delay, spread and priorities.)
function M.boost(session,class)
    local c=session.cheer
    if not c or c<=0 or class~="fire" then return 1 end
    local p=profile(session)
    return 1+((p and p.flame) or 0)*c
end
return M
