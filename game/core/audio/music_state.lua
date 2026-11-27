-- S4-28: the music state plan of a race (docs/engineering/audio-sprint-4/09-adaptive-music.md section 10, music-state-contract.md).
-- READ ONLY. The soundtrack coordinator (music.lua) keeps playing the music exactly as it did; this module names what the race is doing, deterministically, so that the packages after it (the final lap's
-- intensity, the duel mix, the finish and the podium) hang their changes on ONE state instead of each reading the race again. It never plays, stops, fades or ducks anything and writes nothing to the race.
--   PRE_RACE   the race scene exists and the start has not happened (phase `ready`, `countdown`): the race music is already playing (music.lua `race_start` at session creation), ducked by the intro and the count
--   RACE       the race is on (phase `racing`)
--   CHASE      RACE and a duel is on: a human kart has a grudge at the level `rival` or more (the HUD's own threshold: ai/rivalry.lua level 3) against a kart that is within `near_gap` metres of it along the track
--              (the rivalry module's own measure of "racing close"). A MIX state, no music of its own: the cue does not change; the soundtrack coordinator lowers the music in it (S4-30, chase_mix.lua)
--   FINAL_LAP  a human kart has started its last lap and no human has finished: latched until the first flag (or a restart)
--   FINISH     a human kart has taken the flag: from the first flag until the results music has had its fade (FINISH_HOLD) after the last human's flag
--   RESULTS    every human has finished, the results music plays (the hook `results`)
--   VICTORY    RESULTS and the first human won (position 1): the stinger `victory` belongs here (shell, results_flow.lua)
--   OUT        no race (menu, preview, a Riff Rewind playback);  CHAMPIONSHIP: the menu is in a championship scene (music_scene.lua): `M.context`
-- Priority (a higher state wins when several hold at once): VICTORY 7 > RESULTS 6 > FINISH 5 > FINAL_LAP 4 > CHASE 3 > RACE 2 > PRE_RACE 1. All of them except CHASE follow from LATCHED race facts (the start, the last lap, the flag), so
-- they cannot flutter; CHASE is the one state that can: it needs the duel to hold for CHASE_IN seconds to start, to be gone for CHASE_OUT seconds to end, lasts at least CHASE_DWELL seconds, and may not start again within CHASE_REARM seconds of its end. In FINAL_LAP the duel is
-- still known (`state.chase`, the overlay) while the state stays FINAL_LAP. A paused race stands still: no race timer runs, nothing changes, and what happened is not lost (the race itself does not move).
-- ONE thing runs through a pause: the hold of FINISH after the last human's flag (the results music fades in over real time, and the shell pauses the race the moment the results are final).
-- The plan is stepped by the soundtrack coordinator (music.lua), on ITS clock (wall seconds, the music is real-time), with the inputs the race session publishes (audio/session.lua, the hook `plan`): a race the shell has
-- stopped still lets the plan reach the results. Time is only the sum of the `dt` the caller gives: the same inputs give the same states and the same log, to the last transition.
local M={}
M.PRIORITY={PRE_RACE=1,RACE=2,CHASE=3,FINAL_LAP=4,FINISH=5,RESULTS=6,VICTORY=7}
M.CHASE_IN,M.CHASE_OUT,M.CHASE_DWELL=2.0,4.0,6.0       -- s: a duel must hold 2 s to count, be gone 4 s to end, and a CHASE lasts 6 s at least (the louder the change, the slower: the music is lowered in it, S4-30)
M.CHASE_REARM=6.0                                      -- s: after a CHASE the next may not start for 6 s (the engine run of Razorline Riot had a CHASE end and the next begin 2.9 s later: the duel left and came back)
M.FINISH_HOLD=1.5                                      -- s: the results music fades in over 1.5 s (music.lua play_results_music); FINISH lasts that long after the last human's flag
M.DUEL_LEVEL=3                                         -- ai/rivalry.lua M.level(v) >= 3 = `rival` (v >= 36): the level at which the HUD calls a grudge out
M.LOG=64                                               -- transitions kept
local WHY={PRE_RACE="race",RACE="start",FINAL_LAP="last lap",FINISH="flag",RESULTS="results",VICTORY="winner"}      -- the reason a state is entered, by the state
local rivalry,near_gap
function M.new(name)
    return {name=name or "PRE_RACE",since=0,time=0,dwell=0,chase=false,chase_in=0,chase_out=0,chase_dwell=0,final_seen=false,finish_seen=false,all_done=nil,winner=false,
        results_wait=0,rearm=0,log={},transitions=0,paused=false,frozen=0,on_change=nil}
end
local function enter(s,name,why)
    if name==s.name then return end
    local from=s.name
    s.name=name;s.since=s.time;s.dwell=0;s.transitions=s.transitions+1
    local log=s.log;log[#log+1]={t=s.time,from=from,to=name,why=why}
    if #log>M.LOG then table.remove(log,1) end
    if s.on_change then s.on_change(from,name,why,s) end
end
-- One step. `input` (all fields optional): race (a race session exists), playback (a Riff Rewind playback), paused, phase, final (a human is in its last lap), finished (humans that have the flag), humans (their number),
-- winner (the first human is first), duel (the raw duel condition).
function M.step(s,input,dt,paused)
    s.paused=(input.paused or paused) and true or false
    local wall=dt
    if s.paused then s.frozen=s.frozen+dt;dt=0 end            -- the race timers stand still; the hold of the results does not (`wall`)
    if not input.race or input.playback then
        if s.name~="OUT" then s.chase=false;s.chase_in,s.chase_out,s.chase_dwell=0,0,0;enter(s,"OUT",input.playback and "playback" or "no race") end
        return s.name
    end
    s.time=s.time+dt;s.dwell=s.dwell+dt
    if s.name=="OUT" then enter(s,"PRE_RACE","race") end
    local phase,humans,done=input.phase,input.humans or 1,input.finished or 0
    if input.final and not s.final_seen then s.final_seen=true end
    if done>0 and not s.finish_seen then s.finish_seen=true end
    local all=done>=humans and humans>0
    if all and not s.all_done then s.all_done=s.time;s.winner=input.winner==true;s.results_wait=0 elseif s.all_done then s.results_wait=s.results_wait+wall end
    -- the base state: only latched facts
    local base
    if s.all_done then base=s.results_wait>=M.FINISH_HOLD and (s.winner and "VICTORY" or "RESULTS") or (M.PRIORITY[s.name]>=M.PRIORITY.FINISH and s.name or "FINISH")
    elseif s.finish_seen then base="FINISH"
    elseif phase=="racing" then base=s.final_seen and "FINAL_LAP" or "RACE"
    elseif phase=="finished" then base="FINISH"
    else base="PRE_RACE" end
    -- the duel (the only state that can flutter): hysteresis, a dwell, and only while the race is on and no flag has fallen
    local racing=base=="RACE" or base=="FINAL_LAP"
    if not racing then
        s.chase=false;s.chase_in,s.chase_out,s.chase_dwell=0,0,0
    elseif not s.chase then
        if s.rearm>0 then s.rearm=s.rearm-dt;s.chase_in=0
        elseif input.duel then s.chase_in=s.chase_in+dt else s.chase_in=0 end
        if s.chase_in>=M.CHASE_IN then s.chase=true;s.chase_in,s.chase_out,s.chase_dwell=0,0,0 end
    else
        s.chase_dwell=s.chase_dwell+dt
        if input.duel then s.chase_out=0 else s.chase_out=s.chase_out+dt end
        if s.chase_out>=M.CHASE_OUT and s.chase_dwell>=M.CHASE_DWELL then s.chase=false;s.chase_in,s.chase_out,s.chase_dwell=0,0,0;s.rearm=M.CHASE_REARM end
    end
    local name=(base=="RACE" and s.chase) and "CHASE" or base
    if name~=s.name then enter(s,name,name=="CHASE" and "duel held" or (s.name=="CHASE" and name=="RACE") and "duel gone" or WHY[name]) end
    return s.name
end
-- The raw duel and the other inputs, read from a race session (game/core/ai/rivalry.lua rows, `race.drivers`, `session.humans`): nothing is written. `out` is reused.
function M.read(session,out)
    out=out or {}
    local race=session and session.race
    out.race=race~=nil;out.playback=session and session.rewind_playback and true or false
    out.paused=race and race.paused and true or false
    out.phase=race and race.phase
    out.elapsed=race and race.elapsed or 0
    out.final,out.duel,out.winner=false,false,false
    out.finished,out.humans=0,0
    if not race or not race.drivers then return out end
    local laps=session.track and session.track.laps or 0
    local rv=session.rivalry
    local length,gates=session.track and session.track.length or 0,session.track and session.track.checkpoints and #session.track.checkpoints or 0
    rivalry=rivalry or require "game.core.ai.rivalry"
    near_gap=near_gap or require("game.content.foundation.rivalry").near_gap
    local first
    for _,h in pairs(session.humans or {}) do
        local id=h.entrant_id or 1
        local d=race.drivers[id]
        if d then
            out.humans=out.humans+1
            first=first or id
            if d.finished then out.finished=out.finished+1
            elseif type(d.laps)=="number" and laps>1 and d.laps>=laps-1 then out.final=true end
            if rv and rv.rows and gates>0 and race.phase=="racing" and not d.finished then
                for t,other in pairs(race.drivers) do
                    if t~=id and not other.finished and type(d.progress)=="number" and type(other.progress)=="number" then
                        local rec=(rv.rows[id] and rv.rows[id][t]) or (rv.rows[t] and rv.rows[t][id])
                        if rec and rivalry.level(rec.v or 0)>=M.DUEL_LEVEL and math.abs(d.progress-other.progress)/gates*length<near_gap then out.duel=true end
                    end
                end
            end
        end
    end
    local lead=first and race.drivers[first]
    out.winner=lead and lead.position==1 or false
    return out
end
-- The situation outside a race: the menu is in a championship scene (the cues are music_scene.lua's) or not.
local CHAMPIONSHIP={CHAMPIONSHIP_SETUP=true,CHAMPIONSHIP_STANDINGS=true,podium=true,champion=true}
function M.context(mode,scene)
    if mode=="menu" and CHAMPIONSHIP[scene] then return "CHAMPIONSHIP" end
    return "OUT"
end
-- The cue a state plays and where it comes from: the new asset first, the old working path after it, and the word `keep` where nothing changes. `ctx` = {track=, world=, cues=, scene=, step=}.
--   source: "new" (the state's own asset), "old" (the path that worked before it), "keep" (the music goes on as it is: no asset, or none that is registered), "none" (no cue at all)
-- A cue is only taken if it is registered in `cues` (music.json); an entry that names a missing cue is the same as no entry.
function M.route(name,ctx)
    local cues,track,world=ctx.cues or {},ctx.track,ctx.world
    local function has(id) return type(id)=="string" and cues[id]~=nil end
    if name=="PRE_RACE" or name=="RACE" then
        if track and has(track.continuous) then return {cue=track.continuous,source="old"} end        -- the ONE soundtrack of a race has always been `continuous` (music.json); `main` the loop-local fallback
        if track and has(track.main) then return {cue=track.main,source="old",missing="continuous"} end
        return {source="none",missing="continuous"}
    elseif name=="FINAL_LAP" then
        if track and track.final_lap and track.final_lap~=track.main and has(track.final_lap) then return {cue=track.final_lap,source="new"} end
        return {source="keep",missing="final_lap"}
    elseif name=="RESULTS" or name=="VICTORY" then
        local r={cue=world and has(world.results_music) and world.results_music or nil}
        r.source=r.cue and "old" or "none"
        if name=="VICTORY" then
            if world and has(world.victory_sting) then r.overlay=world.victory_sting else r.missing="victory_sting" end
        end
        return r
    elseif name=="CHAMPIONSHIP" then
        local scene=require "game.core.audio.music_scene"
        local id=world and scene.cue(world,ctx.scene,ctx.step) or world and world.menu_music
        if world and not has(id) then id=world.menu_music end
        return {cue=has(id) and id or nil,source=has(id) and "old" or "none"}
    end
    return {source="keep"}                                                                            -- CHASE, FINISH, OUT: no cue of their own
end
return M
