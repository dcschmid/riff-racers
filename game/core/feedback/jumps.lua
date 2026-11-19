-- Take-off and touch-down puffs of the ramp jumps (Sprint 3, AP-10; docs/engineering/vfx-sprint-3/03-driving-effects.md, section Jump).
-- A consumer of the cue gate (game/core/feedback/gate.lua) like hits.lua: it listens on the race's own bus, asks the gate for a cue and turns an accepted cue into a puff of the kart's wheels
-- (game/core/racers/tyres.lua `puff`, drawn by the GPU smoke field of game/render/tyre_smoke.lua). Nothing is drawn here.
--   jump   `{driver_id, ramp_id}` (game/main/runtime.lua: a kart that reaches the end of a ramp faster than 5 m/s)   -> a short kick from the wheels at the lip, strength from the kart's speed
--   land   `{driver_id, airtime, impact_speed, ramp_id}` (game/core/kart/controller.lua, every touch-down)           -> a puff from all four wheels, strength from the VERTICAL impact speed
-- What the puff IS depends on the material under the kart (tyres.lua `puff`, vfx.json jumps.contact): tyre smoke on a hard surface, the track's dust on the ground, none on a metal route (its contact is
-- the spark of AP-09) and none on a wet or snowy road (the spray of AP-08 is). The flight itself gets NOTHING: a kart in the air emits nothing and its envelopes run out (tests/vfx_jumps.lua).
-- A Riff Rewind playback has no events: hits.lua `derive` recognises a take-off and a touch-down from the recorded kart states and calls the handlers registered here (`attach`).
-- Visual only: it reads the events and the karts and writes into the cosmetic tyre state (session.tyres) and nothing else; no race state, no event, no kart field.
local gate=require "game.core.feedback.gate"
local hits=require "game.core.feedback.hits"
local tyres=require "game.core.racers.tyres"
local data=require "game.content.foundation.vfx"
local M={}
M.log=nil           -- development only (game/main/devcap.lua): function(kind, cue, amount, material) for every puff the game asks for
local function clamp(v,low,high) return v<low and low or v>high and high or v end
-- One set of listeners per bus (the idiom of effects.lua / hits.lua). Returns the state (gate, counters, handlers) for the tests and tools.
function M.bind(session)
    local cfg=data.jumps
    local state={gate=gate.new{track=session.track and session.track.id},refused={},requests=0,session=session,lost={0,0,0}}
    local function skip(why) state.refused[why]=(state.refused[why] or 0)+1 end
    local function lose(why,rank) if why=="kind_full" or why=="budget" or why=="reserved" then state.lost[rank]=state.lost[rank]+1 end end
    local function puff(kind,cue,amount,airborne,d)
        local t=session.tyres and session.tyres[d.driver_id]
        if not t then return skip("no_tyres") end
        state.requests=state.requests+1
        tyres.puff(t,amount,airborne)
        if M.log then M.log(kind,cue,amount,t.material) end
    end
    function state.on_takeoff(d)
        local k=session.karts and session.karts[d.driver_id]
        if not k then return skip("no_kart") end
        local spec=cfg.takeoff
        local speed=k.speed or 0
        if speed<spec.speed_from then return skip("slow") end
        local rank=hits.relevance(session,k,cfg.near)
        if not rank then return skip("far") end
        local cue,why=gate.accept(state.gate,"jump_takeoff",d,session.race.elapsed,k.surface,rank)
        if not cue then lose(why,rank);return skip(why) end
        local strength=clamp((speed-spec.speed_from)/(spec.speed_full-spec.speed_from),0,1)
        puff("takeoff",cue,cfg.takeoff.peak*cue.intensity*(spec.floor+(1-spec.floor)*strength),true,d)
    end
    function state.on_landing(d)
        local k=session.karts and session.karts[d.driver_id]
        if not k then return skip("no_kart") end
        local spec=cfg.landing
        local impact=d.impact_speed or 0
        if impact<spec.impact_from then return skip("small") end
        local rank=hits.relevance(session,k,cfg.near)
        if not rank then return skip("far") end
        local cue,why=gate.accept(state.gate,"landing",d,session.race.elapsed,k.surface,rank)
        if not cue then lose(why,rank);return skip(why) end
        local strength=clamp((impact-spec.impact_from)/(spec.impact_full-spec.impact_from),0,1)
        puff("landing",cue,spec.peak*cue.intensity*(spec.floor+(1-spec.floor)*strength),false,d)
    end
    local events=require "game.core.audio.events"
    events.on(session.bus,"jump",function(d) state.on_takeoff(d) end)
    events.on(session.bus,"land",function(d) state.on_landing(d) end)
    return state
end
-- A restart or a cut: nothing of the old race may delay a cue of the new one.
function M.reset(state) gate.reset(state.gate);state.refused,state.requests,state.lost={}, 0,{0,0,0} end
-- A Riff Rewind playback: the derivation of hits.lua calls these two handlers for what the recorded states show.
function M.attach(state,hit_state)
    hits.on_derived(hit_state,"takeoff",state.on_takeoff)
    hits.on_derived(hit_state,"landing",state.on_landing)
end
return M
