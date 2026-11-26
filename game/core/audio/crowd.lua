-- S4-27: the crowd answers the race with a voice (docs/engineering/audio-sprint-4/08-metal-world-soundscapes.md section 18, sprint3-audio-handoff.md).
-- Sprint 3 makes the arena react in two places, and neither is an event that audio could subscribe to (verified, handoff section 2): `session.cheer` is a number (game/core/environment/cheer.lua: a swell that a
-- race event kicks and that dies away), and the crowd blocks' group reactions (game/core/environment/crowd.lua) are a development hook (`M.log`), not a bus message. What both of them read are three STATES of the
-- race: `race.go_serial` (set once when the countdown ends), `race.drivers[i].laps` and `race.drivers[i].finished`. This module reads the same three states, once per audio step, with the same conditions as
-- cheer.lua, and turns each edge into ONE crowd one-shot of the track's own profile (`world.audio.crowd_events`: a gain per event, nothing else). It writes nothing back, owns no emitter and listens to nothing.
--   go          the race starts                      -> crowd_start_swell      (priority 2)
--   final_lap   a human kart starts its last lap     -> crowd_last_lap_swell   (priority 1)
--   finish      a human kart takes the flag          -> crowd_finish_swell     (priority 4)
-- A pass is NOT mapped: Sprint 3 has no event for it either (AP-06 lists overtake as BLOCKED, passes.lua derives it for the tribunes alone), and a second pass detector in audio is excluded (matrix GM-AMB-07).
-- What a pass does to the sound is what it already did since S4-22: it kicks `session.cheer`, and a profile with `crowd_reaction` lifts its crowd loop with it (game/core/audio/ambience.lua) - never a new voice.
-- The rules that keep it one voice and no duplicate (the numbers are Sprint 3's own where it has them):
--   * an edge fires once: `go` once per `go_serial`, `final_lap` and `finish` once per human kart (state, like cheer.lua), a restart builds a new audio session and nothing is remembered;
--   * a kind is heard once per COOLDOWN seconds (Sprint 3's cooldown per area and kind, 20 s): the second human of a co-op race who takes the flag a few seconds later is the same cheer, not a second one;
--   * DISTANCE: an event of a human kart farther than RANGE metres from the listener (kart 1, whose camera the sound follows) is not heard; inside RANGE the level falls from 1 at NEAR to FLOOR at RANGE;
--   * PRIORITY: while a swell plays, an event of the same or a lower priority is dropped; a higher one is allowed on top, never more than CAP swells at once (the global crowd-voice ceiling is CAP swells + the
--     crowd loops that R8 keeps at one per zone, two for the length of a zone fade);
--   * a track whose profile has no `crowd_events`, or no entry for an event, plays nothing for it (the swell is a design choice per track, not a default);
--   * a Riff Rewind playback and a paused race have no events (cheer.lua reads nothing there either).
local audio=require "game.core.audio.service"
local registry=require "game.content.audio.sounds"
local M={}
M.RANGE,M.NEAR,M.FLOOR=280,60,.25          -- m, m, level at RANGE (Sprint 3's crowd `range` is 280 m, vfx.json tracks.<id>.atmosphere.crowd)
M.COOLDOWN=20                              -- s per kind (Sprint 3's cooldown of go / final_lap / finish, vfx.json)
M.CAP=2                                    -- swells at once
M.KINDS={go={sound="crowd_start_swell",priority=2},final_lap={sound="crowd_last_lap_swell",priority=1},finish={sound="crowd_finish_swell",priority=4}}
-- Development only (racing.audio_crowd=0|loop|oneshot, inert in a release): leaves a part out of the SAME build for before/after recordings. `loop` = only the lift of the crowd loop (ambience.lua), `oneshot` = only the swells.
local switch
function M.part(name)
    if switch==nil then switch=require("game.core.build_info").dev_config("racing.audio_crowd","1") end
    return switch=="1" or switch==name
end
function M.set_switch(value) switch=value end         -- tests
local function dist(a,b) if not a or not b or not a.x or not b.x then return 0 end;return math.sqrt((a.x-b.x)^2+((a.z or 0)-(b.z or 0))^2) end
-- How much of the level an event keeps at distance `d` from the listener.
function M.falloff(d)
    if d<=M.NEAR then return 1 end
    if d>=M.RANGE then return M.FLOOR end
    return 1-(d-M.NEAR)/(M.RANGE-M.NEAR)*(1-M.FLOOR)
end
local function counts() return {go=0,final_lap=0,finish=0,played=0,held=0,merged=0,far=0,refused=0,silent=0,peak=0} end
-- The state of the race as it is now counts as seen: an event that happened before this module existed is not its to answer.
function M.new(session)
    local config=session.world and session.world.audio and session.world.audio.crowd_events
    if type(config)~="table" then return nil end
    local state={config=config,age=0,last={},playing={},counts=counts(),final={},finished={}}
    local race=session.race
    if race then
        state.go=race.go_serial
        for _,h in pairs(session.humans or {}) do
            local id=h.entrant_id or 1
            local d=race.drivers and race.drivers[id]
            if d then state.finished[id]=d.finished and true or nil end
        end
    end
    return state
end
local function prune(state)
    local list=state.playing
    for i=#list,1,-1 do if audio.voices.active[list[i].handle.serial]~=list[i].handle then table.remove(list,i) end end
end
-- One event: the rules above. Returns the outcome word (`played`, `silent`, `far`, `merged`, `held`, `refused`); `state.on_event` (the dev recorder) hears every outcome.
local function fire(state,session,kind,id)
    local c=state.counts
    c[kind]=c[kind]+1
    local outcome,gain,d="silent",0,0
    local spec=state.config[kind]
    local def=M.KINDS[kind]
    if spec and type(spec.gain)=="number" and spec.gain>0 and registry[def.sound] then
        d=id and id~=1 and dist(session.karts and session.karts[1],session.karts and session.karts[id]) or 0
        prune(state)
        if d>=M.RANGE then outcome="far"
        elseif state.last[kind] and state.age-state.last[kind]<M.COOLDOWN then outcome="merged"
        else
            local blocked=#state.playing>=M.CAP
            for _,p in ipairs(state.playing) do if p.priority>=def.priority then blocked=true end end
            if blocked then outcome="held"
            else
                gain=spec.gain*M.falloff(d)
                local h=audio.play_sfx(def.sound,{gain=gain})
                if h then
                    state.playing[#state.playing+1]={handle=h,priority=def.priority}          -- the event's own priority (Sprint 3's scale); the voice keeps the sound's (20, sfx) for the voice service
                    state.last[kind]=state.age
                    outcome="played"
                    if #state.playing>c.peak then c.peak=#state.playing end
                else outcome="refused" end
            end
        end
    end
    c[outcome]=c[outcome]+1
    if state.on_event then state.on_event(kind,id,def.sound,gain,d,outcome) end
    return outcome
end
M.fire=fire
-- Once per audio step; the conditions are cheer.lua's own.
function M.step(state,session,dt)
    if not state then return end
    local race=session.race
    state.age=state.age+dt
    if not race or race.paused or session.rewind_playback or not M.part("oneshot") then return end
    if race.phase=="racing" and race.go_serial and state.go~=race.go_serial then
        state.go=race.go_serial
        fire(state,session,"go",1)
    end
    local laps=session.track and session.track.laps or 0
    for _,h in pairs(session.humans or {}) do
        local id=h.entrant_id or 1
        local d=race.drivers and race.drivers[id]
        if d then
            if d.finished then
                if not state.finished[id] then state.finished[id]=true;fire(state,session,"finish",id) end
            elseif type(d.laps)=="number" and laps>1 and d.laps>=laps-1 and not state.final[id] then
                state.final[id]=true;fire(state,session,"final_lap",id)
            end
        end
    end
end
-- Crowd voices right now (the loops of the world's crowd and the swells), for the development recorder and the tests: a sound whose id (without the bank prefix) starts with `crowd`.
function M.voice_count()
    local n=0
    for _,h in pairs(audio.voices.active) do
        local id=tostring(h.id)
        if (id:sub(1,3)=="mw_" and id:sub(4,8)=="crowd") or id:sub(1,5)=="crowd" then n=n+1 end
    end
    return n
end
return M
