local audio=require "game.core.audio.service"
local gimmicks=require "game.core.track.gimmicks"
local listener=require "game.core.audio.listener"
local registry=require "game.content.audio.sounds"
local M={}
local function smooth(a,b,dt,tau) return a+(b-a)*(1-math.exp(-dt/tau)) end
M.RETRY=.25
-- The loop of an emitter or a layer: its running voice, else a new one. A start the sound refuses (two emitters of a sound that has one voice, e.g. crowd_stage: the second was asked for in every
-- frame, 300 refusals in 5 s on the recorded lap) is tried again in M.RETRY seconds, not every frame.
function M.start_loop(owner,sound_id,dt)
    local h=owner.handle
    if h and audio.voices.active[h.serial]==h then return h end
    if (owner.wait or 0)>0 then owner.wait=owner.wait-dt;return nil end
    h=audio.start_loop(sound_id,owner)
    if not h then owner.wait=M.RETRY end
    return h
end
-- Gain (from the distance to the kart) and pan (from the camera's heading) of a world sound; see audio/listener.lua. Until S4-13 the pan used the kart's local +x axis, which is the screen's LEFT.
function M.spatial(player,position,radius) return listener.ambient(player,position,radius) end
-- One-shot cues of the timed hazards, read from the same race clock as their visuals: a falling block creaks as it starts to shake and thuds when it lands, a gargoyle
-- hisses as its jet strikes, a bell tolls every time its pendulum swings through the lowest point. Only hazards within HAZARD_RANGE metres of the kart are heard.
-- (`state.on_cue(hazard id, stage, sound id, gain)` is the development recorder's hook, racing.audio_state=1: session.lua prints one AUDIO_CUE line for every cue; nil in normal play.)
local HAZARD_RANGE=120
-- The cues are named without a prefix; every world plays the entry of ITS OWN bank (cue_sound): `mw_<name>` in the metal_world_1 worlds, `<name>` in Iron Chorus. (Until the fix of S4-14 the
-- names carried the prefix, which only the metal_world_1 bank has: the presses and jets of Iron Chorus were requested from a bank that is not attached there and stayed silent, about 150 refused
-- requests a race.)
local CUES={press={telegraph={"structure_creak",.9},extended={"press_thud",1.2}},piston={strike={"steam_vent",1.1}},
    steam={telegraph={"steam_vent",.45},strike={"steam_vent",1.2}},flame={telegraph={"spark_zap",.4},strike={"steam_vent",1.05}},arc={telegraph={"spark_zap",.5},strike={"spark_zap",1.3}}}      -- a burst hazard: a short hiss (a crackle of sparks for the arc and the flame's warning)
-- The registered id of a cue name for a bank, or nil when the bank has none (such a cue is then skipped without a request).
function M.cue_sound(bank,name)
    for _,id in ipairs({name,"mw_"..name}) do
        local def=registry[id]
        if def and def.bank==bank then return id end
    end
end
local function cue_set(h)
    if h.kind=="burst" then return CUES[h.cue or "steam"] end
    return CUES[h.kind=="press" and "press" or "piston"]
end
local function hazard_cues(state,session)
    local track=session.track
    if not track.timed_hazards or #track.timed_hazards==0 or not session.clock then return end
    local t,p=session.clock.time,session.karts[1]
    for _,h in ipairs(track.timed_hazards) do
        local node=track.points[h.node]
        local memory=state.hazards[h.id] or {};state.hazards[h.id]=memory
        local gain,pan=M.spatial(p,node,HAZARD_RANGE)
        if h.kind=="swing" then
            local angle=gimmicks.swing_angle(h,t)
            local bell=M.cue_sound(state.bank,"bell_toll")
            if bell and memory.angle and memory.angle<0 and angle>=0 and gain>.02 then audio.play_world(bell,{gain=gain,pan=pan});if state.on_cue then state.on_cue(h.id,"swing",bell,gain) end end
            memory.angle=angle
        else
            local stage=gimmicks.stage(h,t)
            local cue=cue_set(h)[stage]
            if memory.stage~=stage and memory.stage~=nil and cue and gain>.02 then
                local sound_id=M.cue_sound(state.bank,cue[1])
                if sound_id then audio.play_world(sound_id,{gain=math.min(1.5,cue[2]*gain),pan=pan});if state.on_cue then state.on_cue(h.id,stage,sound_id,math.min(1.5,cue[2]*gain)) end end
                if stage=="telegraph" and gain>.25 then audio.music_hook("duck",{seconds=.6}) end
            end
            memory.stage=stage
        end
    end
end
function M.new(session)
    local config=session.world.audio or {}
    local state={config=config,bank=config.bank,layers={},emitters={},time=0,next_accent=8,seed=71,zone="pit",target={},nearest={},hazards={}}
    for _,rule in ipairs(config.emitters or {}) do
        for _,landmark in ipairs(session.track.landmarks or {}) do
            if landmark.id:sub(1,#rule.prefix)==rule.prefix then
                state.emitters[#state.emitters+1]={rule=rule,position=landmark.position,gain=0}
            end
        end
    end
    return state
end
function M.step(state,session,dt)
    local config=state.config;state.time=state.time+dt
    local zone=session.zone[1];state.zone=zone and session.track.art_zones[zone].id or "pit"
    local target=state.target;for id in pairs(target) do target[id]=nil end
    for id,g in pairs(config.global_layers or {}) do target[id]=g end
    local count=session.mode=="coop" and 2 or 1
    for player=1,count do
        local z=session.zone[player];local name=z and session.track.art_zones[z].id or "pit"
        for id,g in pairs((config.zones or {})[name] or {}) do target[id]=(target[id] or 0)+g/count end
    end
    -- the wind rises with the weather: a snowfall or a storm makes the wind layers of this track louder (and brings in the high wind where the track's bank has it)
    local wind=require("game.core.audio.weather").wind(session)
    if wind>0 then
        for id,g in pairs(target) do if id:find("wind",1,true) then target[id]=g*(1+wind) end end
        if config.bank=="metal_world_1" then target.mw_wind_high=math.max(target.mw_wind_high or 0,.2*wind) end
    end
    for id in pairs(target) do state.layers[id]=state.layers[id] or {gain=0} end
    for id,layer in pairs(state.layers) do
        layer.gain=smooth(layer.gain,target[id] or 0,dt,config.fade_seconds or .75)
        if layer.gain>.008 then
            layer.handle=M.start_loop(layer,id,dt)
            audio.set_loop_gain(layer.handle,layer.gain)
        else audio.stop_loop(layer.handle);layer.handle=nil end
    end
    local p=session.karts[1];local nearest=state.nearest
    for _,e in ipairs(state.emitters) do
        local gain,pan=M.spatial(p,e.position,e.rule.radius)
        if count==2 then local g,b=M.spatial(session.karts[2],e.position,e.rule.radius);pan=(pan*gain+b*g)/math.max(.001,gain+g);gain=(gain+g)/2 end
        e.target,e.pan=gain*e.rule.gain,pan
        nearest[_]=e
    end
    table.sort(nearest,function(a,b) return a.target>b.target end)
    for n,e in ipairs(nearest) do
        e.gain=smooth(e.gain,n<=2 and e.target or 0,dt,.3)
        if e.gain>.01 then
            e.handle=M.start_loop(e,e.rule.sound,dt)
            audio.set_loop_gain(e.handle,e.gain);audio.set_loop_pan(e.handle,e.pan)
        else audio.stop_loop(e.handle);e.handle=nil end
    end
    hazard_cues(state,session)
    if state.time>=state.next_accent then
        state.seed=(state.seed*48271)%2147483647
        local cues=(config.accents or {})[state.zone]
        if cues then audio.play_world(cues[state.seed%#cues+1],{gain=.65,pan=(state.seed%100/100-.5)*.8}) end
        state.next_accent=state.time+6+state.seed%600/100
    end
end
return M
