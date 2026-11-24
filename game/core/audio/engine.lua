local audio=require "game.core.audio.service"
local profiles=require "game.content.audio.engines"
local definitions=require "game.core.racers.definitions"
local listener=require "game.core.audio.listener"
local field_model=require "game.core.audio.field"
local M={}
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
local function finite(v) return type(v)=="number" and v==v and v~=math.huge and v~=-math.huge end

-- The player's engine is a stack of looping layers, one asset each (S4-11). Today two exist, which is the minimum the assets allow:
--   low   engine_low.ogg   the idle and low-speed bed; its gain follows `state.low`  (idle: the whole sound; fades out as the speed rises)
--   high  engine_high.ogg  the high-speed layer;      its gain follows `state.high` (fades in over the middle of the speed range and carries the top)
-- "Medium" is not an asset but the overlap of the two (square-root cross-fade, constant power). A further layer (S4-12: lift-off, load change) is one more entry here plus one gain in
-- M.parameters. Each layer's loop is STARTED ONCE and then only its gain and pitch move; a layer whose voice has vanished (evicted, bank released) is restarted once, not every frame.
M.LAYERS={
    {id="low",sound="engine_low",handle="low_handle",pitch=1},
    {id="high",sound="engine_high",handle="high_handle",pitch=.96},
}
M.HEADROOM=1.2            -- the speed (as a multiple of the kart's top speed) the engine follows; the adapter's own limit is 1.25
M.PAN_SMOOTH=.05          -- seconds: how fast a rival's pan follows its direction (a camera cut or a drift must not make it jump across the stereo field)
M.DOPPLER_SMOOTH=.12
M.NEAR=field_model.NEAR_IN  -- metres: a rival this close is an immediate opponent (field.lua ranks it first; the field counters measure it)
M.RETRY=.25                -- seconds between attempts to start a loop that could not be started (voice limits); never a start per frame

-- what the field of rivals measures (read-only, shown in AUDIO_FIELD and by the stress test)
local function new_field()
    return {frames=0,in_range=0,in_range_peak=0,voices_peak=0,starts=0,swaps=0,leaves=0,near_frames=0,near_covered=0,crowded_frames=0,level_voiced=0,level_total=0}
end

function M.new(session,id)
    local _,kart=definitions.resolve(session.entries[id or 1])
    return {id=id or 1,profile=assert(profiles[kart.audio_profile]),speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},rivals={},frame=0,
        starts=0,lost=0,failed=0,wait=0,listener=listener.new(),rival_pan={},rival_doppler={},
        field=new_field()}
end

-- Inputs come from the driving-state adapter's snapshot (audio/drive_state.lua) when the caller has one: it is clamped and never missing. Without a snapshot (the replay scene, tests) the
-- kart is read defensively with the adapter's fallbacks: a missing number is 0, a missing boost is none, a missing `grounded` counts as on the ground. With complete, valid data both paths
-- compute the same formulas as always; what changed in S4-11 is only HOW FAST three sudden things happen (the air factor, the boost pitch and the intro rev release): they move on short time
-- constants instead of in one frame. Their steady values are the old ones.
function M.parameters(state,kart,maximum,dt,snap)
    local p=state.profile
    local speed,throttle,boosting,grounded
    if snap and snap.valid then
        speed,throttle,boosting,grounded=snap.speed,snap.throttle,snap.boost,snap.grounded
    else
        kart=type(kart)=="table" and kart or {}
        speed=finite(kart.speed) and kart.speed or 0
        throttle=finite(kart.throttle) and kart.throttle or 0
        boosting=finite(kart.boost_time) and kart.boost_time>0
        grounded=kart.grounded~=false
    end
    if not (finite(maximum) and maximum>0) then maximum=25 end
    if not finite(dt) or dt<0 then dt=0 end
    state.speed=smooth(state.speed,math.min(M.HEADROOM,speed/maximum),dt,.12)
    -- The gas is taken quickly (throttle_response) and let go slowly (throttle_release): on the recorded real lap the AI lifts 65 times a minute (median 0.2 s) and a symmetric 80 ms
    -- response pumped the level 8.5 times a minute by more than 3 dB; with the slower release the same lap does it 3.2 times a minute. A lift of a second or more still drops fully.
    local tau=throttle>=state.throttle and p.throttle_response or (p.throttle_release or p.throttle_response)
    state.throttle=smooth(state.throttle,throttle,dt,tau)
    -- sudden things, softened: the first call snaps to the target (no ramp from an invented start), later calls move on a time constant
    local air_target=grounded and 1 or .8
    state.air=state.air==nil and air_target or smooth(state.air,air_target,dt,.06)
    local boost_target=boosting and .12*p.boost_pitch or 0
    state.boost=state.boost==nil and boost_target or smooth(state.boost,boost_target,dt,.05)
    local blend=math.max(0,math.min(1,(state.speed-.28)/.65))
    -- Above the kart's top speed (boost, its decay) the pitch keeps rising over the headroom the speed already had (state.speed is capped at M.HEADROOM): until S4-12 everything past
    -- 1.0 sounded the same, which on the recorded lap was 41 % of the time. The boost kick is smaller by the same amount, so the highest pitch is about where it was.
    local over=math.max(0,math.min(1,(state.speed-1)/(M.HEADROOM-1)))
    state.pitch=p.base_pitch+(p.high_speed_pitch-p.base_pitch)*math.min(1,state.speed)+.06*state.throttle+state.boost+over*(p.overspeed_pitch or 0)
    state.low=(.24+.7*state.throttle+p.exhaust_gain)*math.sqrt(1-blend)*p.low_balance*state.air
    state.high=(.30+.20*math.min(1,state.speed)+.44*state.throttle)*math.sqrt(blend)*state.air
    return state
end

-- The loop of one layer: the live voice if there is one, else a new one (counted), else nil. Retrying a failed start waits M.RETRY seconds.
local function ensure(state,layer,dt)
    local h=state[layer.handle]
    if h and audio.voices.active[h.serial]==h then return h end
    if h then state.lost=(state.lost or 0)+1;state[layer.handle]=nil end      -- the voice ended without us (evicted by a higher priority, bank released)
    if (state.wait or 0)>0 then state.wait=state.wait-dt;return nil end
    h=audio.start_loop(layer.sound,state)
    if h then state.starts=(state.starts or 0)+1;state[layer.handle]=h
    else state.failed=(state.failed or 0)+1;state.wait=M.RETRY end
    return h
end

function M.step(state,session,dt,snap)
    local k=session.karts and session.karts[state.id];local tuning=session.profiles and session.profiles[state.id]
    -- Without a kart or its tuning there is nothing to follow this frame: the loops keep their last values instead of raising an error every frame.
    if type(k)~="table" or type(tuning)~="table" or type(tuning.tuning)~="table" or type(tuning.handling)~="table" then return end
    local top,multiplier=tuning.tuning.maximum_speed,tuning.handling.speed_multiplier
    M.parameters(state,k,finite(top) and finite(multiplier) and top*multiplier or nil,dt,snap)
    local intro=session.intro
    local rev=intro and not intro.finished and intro.rev or 0
    -- The intro rev rises with the intro's own curve and is released over ~0.5 s when the intro ends or is skipped (it used to drop in one frame: pitch 1.34 -> 0.92). The karts idle during the
    -- intro, so the additive form equals the old override there (pitch base + rev x .42, low + rev x .28, high = rev x .25).
    local step=finite(dt) and dt>0 and dt or 0
    local held=state.rev or 0
    state.rev=rev>=held and rev or smooth(held,rev,step,.2)
    if state.rev<.003 and rev==0 then state.rev=0 end
    local r=state.rev
    if r>0 then
        state.pitch=state.pitch+r*.42
        state.low=state.low+r*.28;state.high=state.high+r*.25
    end
    local mix=session.mode=="coop" and require("game.content.foundation.coop").vehicle_mix_gain or 1
    for _,layer in ipairs(M.LAYERS) do
        local h=ensure(state,layer,step)
        if h then audio.set_loop_gain(h,state[layer.id]*mix);audio.set_loop_pitch(h,state.pitch*layer.pitch) end
    end
    if state.id~=1 then return end
    if not (finite(k.x) and finite(k.z) and finite(k.yaw)) then return end              -- no position: no opponents this frame (their loops keep their last values)
    -- The rivals are placed for the listener (audio/listener.lua): the camera's heading at the kart's position. The audio session keeps the shared listener of the human kart up to date; a
    -- scene that steps this engine on its own (the Riff Rewind replay) gets one of its own, read from the camera object in the same way.
    local l=listener.main
    if not (l.valid and l.kart==k) then
        state.listener=state.listener or listener.new()
        l=state.listener
        if not listener.sync(l,k,false) then return end
    end
    state.rival_pan,state.rival_doppler=state.rival_pan or {},state.rival_doppler or {}
    state.rivals=state.rivals or {};state.field=state.field or new_field()          -- (a state built by hand, as some tools do, gets them here)
    -- The field (S4-15, audio/field.lua): every rival in earshot is a candidate and is ranked by the level it would play (distance curve times the behind-the-listener factor), the loudest
    -- four get a voice. A rival that has a voice counts field.HOLD more than its level, so two of about the same loudness do not trade voices back and forth; a voice fades in when it starts and
    -- fades out when it loses its place (it keeps one of the two spare voices meanwhile), so a change of hands is no click.
    local rivals=state.rivals;local field=state.field
    local candidates=state.candidates
    for i=#candidates,1,-1 do candidates[i]=nil end
    state.frame=state.frame+1
    for i=(session.mode=="coop" and 3 or 2),#session.karts do
        local other=session.karts[i]
        if type(other)=="table" and finite(other.x) and finite(other.z) then
            local d,lateral=listener.locate(l,other.x,other.z)
            if session.mode=="coop" then
                local p=session.karts[2]
                if type(p)=="table" and finite(p.x) and finite(p.z) then d=math.min(d,math.sqrt((other.x-p.x)^2+(other.z-p.z)^2)) end
            end
            local rec=rivals[i]
            if d<(rec and rec.h and field_model.RANGE or field_model.ENTER) then
                local c=state.candidate_cache[i] or {id=i};state.candidate_cache[i]=c
                c.d=d;c.lateral=lateral;c.seen=state.frame
                c.level=field_model.level(d,listener.behind_factor(l,other.x,other.z,listener.BEHIND))
                c.score=field_model.score(c.level,rec~=nil and rec.h~=nil and not rec.leaving,d)
                candidates[#candidates+1]=c
            end
        end
    end
    table.sort(candidates,field_model.better)
    local selected=state.selected
    local heard=math.min(field_model.VOICES,#candidates)
    for n=1,heard do selected[candidates[n].id]=state.frame end
    field.frames=field.frames+1;field.in_range=#candidates;if #candidates>field.in_range_peak then field.in_range_peak=#candidates end
    local voiced_level,total_level=0,0
    for n=1,#candidates do total_level=total_level+candidates[n].level;if n<=heard then voiced_level=voiced_level+candidates[n].level end end
    field.level_total=field.level_total+total_level;field.level_voiced=field.level_voiced+voiced_level
    -- a rival that is not among the four loudest goes out: displaced by a louder one (swap) or out of earshot (leave); its voice is faded out, not cut
    for id,rec in pairs(rivals) do
        if selected[id]==state.frame then rec.leaving=false
        elseif not rec.h then rivals[id]=nil                       -- never had a voice (the start was refused or is waiting): nothing to fade out
        elseif not rec.leaving then
            rec.leaving=true;state.opponents[id]=nil
            local c=state.candidate_cache[id]
            if c and c.seen==state.frame then field.swaps=field.swaps+1 else field.leaves=field.leaves+1 end
        end
    end
    -- the voices: those that are alive follow their rival; a newcomer starts silent
    local live=0
    for _,rec in pairs(rivals) do if rec.h then live=live+1 end end
    for n=1,heard do
        local c=candidates[n];local id=c.id
        local rec=rivals[id]
        if not rec then rec={fade=0};rivals[id]=rec end
        local h=rec.h
        if not h or audio.voices.active[h.serial]~=h then
            if h then rec.h=nil;live=live-1 end
            -- a rival's loop is started once per rival; a start that was refused is tried again in M.RETRY seconds, not in every frame
            state.rival_wait=state.rival_wait or {}
            local wait=state.rival_wait[id] or 0
            if wait>0 then state.rival_wait[id]=wait-step
            else
                if live>=field_model.MAX_VOICES then                  -- all voices are taken: the one that is nearly out gives way, a voice is never refused for it
                    local victim,low
                    for other_id,other in pairs(rivals) do if other.leaving and other.h and (not low or other.fade<low) then victim,low=other_id,other.fade end end
                    if victim then audio.stop_loop(rivals[victim].h);rivals[victim]=nil;state.rival_pan[victim],state.rival_doppler[victim]=nil,nil;live=live-1 end
                end
                h=audio.start_loop("engine_opponent",id)
                if h then rec.h=h;rec.fade=0;rec.fresh=true;live=live+1;field.starts=field.starts+1
                else state.rival_wait[id]=M.RETRY;state.failed=(state.failed or 0)+1 end
            end
        end
        if rec.h then state.opponents[id]=rec.h end
    end
    -- every voice of the field is steered here: gain (level x fade), pitch and pan, the same for a rival that is leaving
    local voices_now=0
    for id,rec in pairs(rivals) do
        local h=rec.h
        local other=session.karts[id]
        if h and audio.voices.active[h.serial]~=h then          -- the voice was taken away from us (evicted by a sound of a higher priority): forget it, a wanted rival asks again
            rec.h=nil;state.opponents[id]=nil
            if rec.leaving then rivals[id]=nil end
        elseif h and not (type(other)=="table" and finite(other.x) and finite(other.z)) then       -- a kart without a position has nothing to follow
            audio.stop_loop(h);rivals[id]=nil;state.opponents[id]=nil;state.rival_pan[id],state.rival_doppler[id]=nil,nil
        elseif h then
            rec.fade=field_model.fade(rec.fade,not rec.leaving,step)
            -- what this rival is now: a candidate has its distance, direction and level from this frame's ranking (also in co-op, where the distance is the nearer human's); one that is no
            -- candidate is out of earshot, its level is 0
            local c=state.candidate_cache[id]
            local d,lateral,level=0,0,0
            if c and c.seen==state.frame then d,lateral,level=c.d,c.lateral,c.level end
            if rec.leaving and (rec.fade<=0 or level<field_model.SILENT) then
                audio.stop_loop(h);rivals[id]=nil;state.opponents[id]=nil;state.rival_pan[id],state.rival_doppler[id]=nil,nil
            else
                voices_now=voices_now+1
                local _,kart=definitions.resolve(session.entries[id]);local p=profiles[kart.audio_profile]
                local pan=math.max(-1,math.min(1,lateral/math.max(listener.PAN_RADIUS,d)))
                local doppler=listener.doppler(l,other.x,other.z,other.vx,other.vz)
                -- a new voice starts where it belongs; a running one follows with a short smoothing (a camera cut or a drift must not make the rival jump across the stereo field)
                local rival_pan,rival_doppler=state.rival_pan[id],state.rival_doppler[id]
                if rec.fresh or rival_pan==nil then rival_pan,rival_doppler=pan,doppler;rec.fresh=false
                else rival_pan,rival_doppler=smooth(rival_pan,pan,step,M.PAN_SMOOTH),smooth(rival_doppler,doppler,step,M.DOPPLER_SMOOTH) end
                state.rival_pan[id],state.rival_doppler[id]=rival_pan,rival_doppler
                audio.set_loop_gain(h,level*rec.fade)
                audio.set_loop_pitch(h,(p.base_pitch+(finite(other.speed) and other.speed or 0)/45*.5+r*(.3+.025*(id%4)))*rival_doppler)
                audio.set_loop_pan(h,rival_pan)
            end
        end
    end
    if voices_now>field.voices_peak then field.voices_peak=voices_now end
    -- the immediate opponents (rivals within M.NEAR metres), measured and never acted on: when they fit into the voices (at most four) every one of them should have a voice; when there are
    -- more of them than voices (a start grid, a pack) the voices go to the loudest and the frame is counted as crowded
    local near_count,near_voiced=0,0
    for n=1,#candidates do
        local c=candidates[n]
        if c.d<M.NEAR then
            near_count=near_count+1
            local rec=rivals[c.id]
            if rec and rec.h and not rec.leaving then near_voiced=near_voiced+1 end
        end
    end
    if near_count>field_model.VOICES then field.crowded_frames=field.crowded_frames+1
    elseif near_count>0 then
        field.near_frames=field.near_frames+1
        if near_voiced==near_count then field.near_covered=field.near_covered+1 end
    end
end
return M
