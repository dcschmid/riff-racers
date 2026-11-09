local audio=require "game.core.audio.service"
local profiles=require "game.content.audio.engines"
local definitions=require "game.core.racers.definitions"
local M={}
local function nearer(a,b) return a.d<b.d end
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
function M.new(session,id)
    local _,kart=definitions.resolve(session.entries[id or 1])
    return {id=id or 1,profile=assert(profiles[kart.audio_profile]),speed=0,throttle=0,low=0,high=0,pitch=1,opponents={},candidates={},candidate_cache={},selected={},frame=0}
end
function M.parameters(state,kart,maximum,dt)
    local p=state.profile
    state.speed=smooth(state.speed,math.min(1.2,kart.speed/maximum),dt,.12)
    state.throttle=smooth(state.throttle,kart.throttle or 0,dt,p.throttle_response)
    local blend=math.max(0,math.min(1,(state.speed-.28)/.65))
    local boost=kart.boost_time>0 and .12*p.boost_pitch or 0
    state.pitch=p.base_pitch+(p.high_speed_pitch-p.base_pitch)*math.min(1,state.speed)+.06*state.throttle+boost
    state.low=(.24+.7*state.throttle+p.exhaust_gain)*math.sqrt(1-blend)*p.low_balance
    state.high=(.30+.20*math.min(1,state.speed)+.44*state.throttle)*math.sqrt(blend)
    if not kart.grounded then state.low=state.low*.8;state.high=state.high*.8 end
    return state
end
function M.step(state,session,dt)
    local k=session.karts[state.id];local tuning=session.profiles[state.id]
    M.parameters(state,k,tuning.tuning.maximum_speed*tuning.handling.speed_multiplier,dt)
    local intro=session.intro
    local rev=intro and not intro.finished and intro.rev or 0
    if rev>0 then
        state.pitch=state.profile.base_pitch+rev*.42
        state.low=state.low+rev*.28;state.high=rev*.25
    end
    state.low_handle=audio.start_loop("engine_low",state) or state.low_handle
    state.high_handle=audio.start_loop("engine_high",state) or state.high_handle
    local mix=session.mode=="coop" and require("game.content.foundation.coop").vehicle_mix_gain or 1
    audio.set_loop_gain(state.low_handle,state.low*mix);audio.set_loop_gain(state.high_handle,state.high*mix)
    audio.set_loop_pitch(state.low_handle,state.pitch);audio.set_loop_pitch(state.high_handle,state.pitch*.96)
    if state.id~=1 then return end
    local candidates=state.candidates
    for i=#candidates,1,-1 do candidates[i]=nil end
    for i=(session.mode=="coop" and 3 or 2),#session.karts do
        local other=session.karts[i];local d=math.sqrt((other.x-k.x)^2+(other.z-k.z)^2)
        if session.mode=="coop" then
            local p=session.karts[2];d=math.min(d,math.sqrt((other.x-p.x)^2+(other.z-p.z)^2))
        end
        if d<(state.opponents[i] and 42 or 34) then
            local c=state.candidate_cache[i] or {id=i};state.candidate_cache[i]=c;c.d=d;candidates[#candidates+1]=c
        end
    end
    table.sort(candidates,nearer)
    state.frame=state.frame+1;local selected=state.selected
    for n=1,math.min(4,#candidates) do
        local c=candidates[n];local other=session.karts[c.id];selected[c.id]=state.frame
        local h=state.opponents[c.id]
        if not h or audio.voices.active[h.serial]~=h then h=audio.start_loop("engine_opponent",c.id);state.opponents[c.id]=h end
        local _,kart=definitions.resolve(session.entries[c.id]);local p=profiles[kart.audio_profile]
        local dx,dz=other.x-k.x,other.z-k.z
        audio.set_loop_gain(h,(1-math.min(1,c.d/42))^2)
        audio.set_loop_pitch(h,p.base_pitch+other.speed/45*.5+rev*(.3+.025*(c.id%4)))
        audio.set_loop_pan(h,(dx*math.cos(k.yaw)-dz*math.sin(k.yaw))/math.max(8,c.d))
    end
    for id,h in pairs(state.opponents) do if selected[id]~=state.frame then audio.stop_loop(h);state.opponents[id]=nil end end
end
return M
