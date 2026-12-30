local audio=require "game.core.audio.service"
local gimmicks=require "game.core.track.gimmicks"
local listener=require "game.core.audio.listener"
local registry=require "game.content.audio.sounds"
local crowd=require "game.core.audio.crowd"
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
-- (S4-39) The gain and pan of one emitter for one kart. An emitter at or beyond its radius has a gain of exactly 0 (listener.ambient: (1-min(1,d/radius))^2) and a pan that nothing reads, so for it the pan,
-- a few trigonometric calls, is not worked out; every other emitter, and every input that is not a plain finite number, goes through M.spatial as before.
function M.emitter_spatial(player,e)
    local position,radius=e.position,e.rule.radius
    if type(player)=="table" and type(position)=="table" and type(radius)=="number" and radius>0 then
        local px,pz,x,z=player.x,player.z,position.x,position.z
        if type(px)=="number" and type(pz)=="number" and type(x)=="number" and type(z)=="number" then
            local dx,dz=x-px,z-pz
            if dx*dx+dz*dz>=radius*radius then return 0,0 end
        end
    end
    return M.spatial(player,position,radius)
end
-- One-shot cues of the timed hazards, read from the same race clock as their visuals: a falling block creaks as it starts to shake and thuds when it lands, a gargoyle
-- hisses as its jet strikes, a bell tolls every time its pendulum swings through the lowest point. Only hazards within HAZARD_RANGE metres of the kart are heard (a cue set may name a wider `range`; the music gives way to a warning within the same 60 m for all of them).
-- (`state.on_cue(hazard id, stage, sound id, gain, started)` is the development recorder's hook, racing.audio_state=1: session.lua prints one AUDIO_CUE line for every cue; nil in normal play.)
local HAZARD_RANGE=120
-- The cues are named without a prefix; every world plays the entry of ITS OWN bank (cue_sound): `mw_<name>` in the metal_world_1 worlds, `<name>` in Iron Chorus. (Until the fix of S4-14 the
-- names carried the prefix, which only the metal_world_1 bank has: the presses and jets of Iron Chorus were requested from a bank that is not attached there and stayed silent, about 150 refused
-- requests a race.)
local CUES={press={telegraph={"structure_creak",.9},extended={"press_thud",1.2}},piston={strike={"steam_vent",1.1}},
    steam={telegraph={"steam_vent",.45},strike={"steam_vent",1.2}},flame={telegraph={"spark_zap",.4},strike={"steam_vent",1.05}},arc={telegraph={"spark_zap",.5},strike={"spark_zap",1.3}},
    hammer={telegraph={"metal_clank",1},strike={"metal_clank",.7}},grate={telegraph={"grate_warm",.8},strike={"grate_hiss",1.1}},
    -- (F05-T10) a gust rises while it warns and falls over the road as it strikes; it is heard from further off (`range`), a kart that will be in it is 50 to 70 m away when the warning starts
    gust={range=200,telegraph={"gust_rise",1},strike={"gust_blow",1}}}      -- a burst hazard: a short hiss (a crackle of sparks for the arc and the flame's warning)
-- The registered id of a cue name for a bank, or nil when the bank has none (such a cue is then skipped without a request).
function M.cue_sound(bank,name)
    for _,id in ipairs({name,"mw_"..name}) do
        local def=registry[id]
        if def and def.bank==bank then return id end
    end
end
-- The name of the cue set of a hazard (CUES key): a burst hazard names it itself (`cue`), a press is a press, a held hammer (a swing with a telegraph, I01-T09) creaks while it winds up and
-- thuds as it passes the low point like a press, a hot grate (I01-T10) has its own sizzle (a crackle while it warms up, a hiss as it goes live; not the steam vent, which Iron Chorus'
-- stage jets play cue-free on a 10-beat cycle: rule R11), a scaffold sweep (I01-T11) is a press, everything else that is not a swing is a piston.
local function set_name(h)
    if h.kind=="grate" and h.cue=="thermal" then return "flame" end          -- the Thermal Vent Sequence of Frostfire Run (Sprint 6 F05-T09): a surface since then, its first row still crackles and hisses like the lava vents it replaced
    if h.kind=="grate" and h.cue=="icewind" then return "gust" end          -- the Ice Bridge Winds of Frostfire Run (Sprint 6 F05-T10): the wind rises while it warns and falls over the deck as it strikes
    if h.kind=="grate" and h.cue=="cinder" then return "gust" end          -- the Cinder Drifts of Frostfire Run (Sprint 6 F05-T12): the wind that carries the ash, 120 nodes from the Ice Bridge Winds (range 200 m, never both at once); the first field speaks for both
    if h.kind=="grate" and h.cue=="icefall" then return "press" end          -- the Icefall Signals of Frostfire Run (Sprint 6 F05-T11): they creak while the crack runs through the shelf and thud as the ice lands, as the falling ice did before
    if h.kind=="grate" and h.cue=="steam" then return "steam" end          -- the steam vents of Thunderforge (Sprint 6 T04-T10) are a surface since then, they still hiss like the burst they were
    if h.kind=="grate" then return (h.cue=="forge" or h.cue=="gravel" or h.cue=="rivets") and "press" or "grate" end          -- a Forge Grate (I01-T12) creaks while it starts to tremble and thuds as it shakes, like a press; a Gravel field (R02-T10) creaks while it warns and thuds as the load lands, the same set
    if h.kind=="burst" then return h.cue or "steam" end
    if h.kind=="sweep" and h.cue=="hammer" then return "hammer" end          -- the Hammer Sweepers of Thunderforge (Sprint 6 T04-T11): a clank as the latch lets go and one as the hammer sets off; not the creak and thud of the two presses 50 m on (rule R11)
    return (h.kind=="press" or h.kind=="swing" or h.kind=="sweep") and "press" or "piston"          -- a scaffold sweep (I01-T11) creaks while it warns and clanks as it stands out, like a press
end
local function cue_set(h) return CUES[set_name(h)] end
local function hazard_cues(state,session)
    local track=session.track
    if not track.timed_hazards or #track.timed_hazards==0 or not session.clock then return end
    local t,p=session.clock.time,session.karts[1]
    -- A world profile may name its own sound for a stage of a cue set (`cue_overrides`: set -> stage -> {cue name, level}), e.g. the strike of the riot pyro of Razorline Riot. The sound is taken when the
    -- bank has it; until the bank has it (nothing is registered before the owner has heard it) the stage plays the cue the set always had.
    local overrides=state.config and state.config.cue_overrides
    -- `cue_free` (S4-25, a list of cue names): the cues of this world that play without the sound's own cooldown. A sound's cooldown (6 s for the creak, the hiss and the zap) was made for the random accents; a hazard that
    -- cycles every 4 to 6 s asked for its warning and its strike with the same sound at 1 to 1.5 s, and the cooldown swallowed the strike every time and every other warning. Only a world whose hazards are few and
    -- alternate (Thunderforge) names them: in a field of five presses the cooldown is what keeps the creak from being a drone.
    local free=state.cue_free
    for _,h in ipairs(track.timed_hazards) do
        local node=h.route and h.x and h or track.points[h.node]          -- a hazard on a route sounds from its own place: the road node beside it can be 30 m away
        local memory=state.hazards[h.id] or {};state.hazards[h.id]=memory
        local gain,pan=M.spatial(p,node,CUES[set_name(h)].range or HAZARD_RANGE)
        if h.kind=="swing" and not h.telegraph then
            local angle=gimmicks.swing_angle(h,t)
            local over=overrides and overrides.swing and overrides.swing.swing          -- the profile's own sound and level for the toll (S4-24: the Cathedral's bell rings 4.6 s on a period of 3.2 s and rose the engine's bands by 3.6 dB)
            local bell=M.cue_sound(state.bank,over and over[1] or "bell_toll") or M.cue_sound(state.bank,"bell_toll")
            local level=over and over[2] or 1
            if bell and memory.angle and memory.angle<0 and angle>=0 and gain>.02 then local played=audio.play_world(bell,{gain=gain*level,pan=pan});if state.on_cue then state.on_cue(h.id,"swing",bell,gain*level,played~=nil) end end
            memory.angle=angle
        elseif h.silent then
            -- (Sprint 6 F05-T09) a hazard that belongs to a group with one voice: the later rows of the Thermal Vent Sequence follow the first within 1.8 s; its warning announces the whole wave, theirs is their light
        elseif h.kind=="gate" and h.cue=="organ" then
            -- the Organ Shutters (C03-T11) are silent too: the pair closes on one beat, two cue-free sounds of one kind from one place are refused (rule R11), and the Cathedral's bank has nothing for sliding pipes; the warning is the lamp and the creeping pipes
        elseif h.kind=="grate" and h.cue=="wind" then
            -- the wind of the Stormwalk Connector (Sprint 6 T04-T06) is silent: the storm is the bed of the bridge zone already (wind_high, wind_gust), the creak is one of its accents (rule R3); the warning is the lamps and the windsocks
        elseif h.kind=="grate" and h.cue=="heat" then
            -- the heat fields of the Lava Vent Bypass (Sprint 6 F05-T06) warn with light only, for the same reason: the crackle and the hiss of this bank belong to the lava vents 60 m before them and to the steam vents behind them (one voice,
            -- 6 s of cooldown each); a second user would swallow their warnings. The driver who drives onto a hot field hears it: the sizzle of the tyres (feedback.lua, `grate_enter`)
        elseif h.kind=="grate" and (h.cue=="fog" or h.cue=="drips") then
            -- Stage Fog (C03-T10) is silent: the Cathedral's bank has no free cue for it (steam vent: rule R11 against the gargoyles; structure creak: R3, an accent of the ruined gallery; the grate sizzle is not in the bank), the warning is the lamp and the patch.
            -- Stone Drips (C03-T12) is silent for the same reasons and one more: the bank holds no water drop and a new sound is a listening test and a world-mix rule of its own; the warning is the lamp, the rings and the wet flagstones
        else
            local stage=gimmicks.stage(h,t)
            local cue=cue_set(h)[stage]
            local over=overrides and overrides[set_name(h)]
            over=over and over[stage]
            if memory.stage~=stage and memory.stage~=nil and (cue or over) and gain>.02 then
                local sound_id,level,name=over and M.cue_sound(state.bank,over[1]),over and over[2],over and over[1]
                if not sound_id and cue then sound_id,level,name=M.cue_sound(state.bank,cue[1]),cue[2],cue[1] end
                if sound_id then
                    local played=audio.play_world(sound_id,{gain=math.min(1.5,level*gain),pan=pan,no_cooldown=free and free[name] or nil})
                    if state.on_cue then state.on_cue(h.id,stage,sound_id,math.min(1.5,level*gain),played~=nil) end
                end
                if stage=="telegraph" and (CUES[set_name(h)].range and M.spatial(p,node,HAZARD_RANGE) or gain)>.25 then audio.music_hook("duck",{seconds=.6,cause="telegraph"}) end
            end
            memory.stage=stage
        end
    end
end
-- Dev recorder (racing.audio_state=1, S4-23): one line with the zone, every layer (the target the zone rules ask for, the gain the fade has reached, whether its voice is running) and the emitters that
-- sound (sound, gain, voice): what the world profile really does in the engine, to be set against the static model of tools/audio_pipeline/world_mix.py. Reads only.
function M.bed_line(state,session)
    local rows={}
    for id,layer in pairs(state.layers) do
        if layer.gain>.008 or (state.target[id] or 0)>0 then rows[#rows+1]=string.format("%s:%.3f:%.3f:%d",id,M.output_gain(state,id,state.target[id] or 0),M.output_gain(state,id,layer.gain),layer.handle and 1 or 0) end    -- a gust layer: target and gain both under the gust, so that they stay comparable
    end
    table.sort(rows)
    local emitters={}
    for sound,list in pairs(state.emitter_slots or {}) do
        for _,slot in ipairs(list) do if slot.gain>.01 then emitters[#emitters+1]=string.format("%s:%.3f:%d",sound,slot.gain,slot.handle and 1 or 0) end end
    end
    table.sort(emitters)
    return string.format("AUDIO_BED %.3f,%.3f,%s,%s,%s",socket.gettime(),session.race.elapsed or 0,state.zone,#rows>0 and table.concat(rows,";") or "-",#emitters>0 and table.concat(emitters,";") or "-")
end
-- S4-26: GUSTS. A wind recording that runs at one level in a zone is a carpet: it hides the contact sounds and says nothing. A profile that names `gusts` = {sounds={...}, floor, every={min,max}, rise, hold, fall}
-- lets ONE clock lift the named layers from `floor` (a fraction of their gain, between gusts) to 1 and back: a gust starts `every` seconds after the start of the last one, rises over `rise` s, holds `hold` s and falls
-- over `fall` s (raised cosine). The gains of the profile are the gust's PEAK; the weather's lift of the wind (`wind_lift`) multiplies them before the envelope does. The envelope is applied to the OUTPUT of a layer
-- (M.output_gain), after the zone's own fade: a layer's gain smooths with `fade_seconds` (1.4 s on Frostfire Run), which would have rounded a gust off to 87 % of its peak and doubled its rise.
function M.gust_level(g,t)
    local floor=g.floor
    if t<g.rise then return floor+(1-floor)*(.5-.5*math.cos(math.pi*t/g.rise)) end
    if t<g.rise+g.hold then return 1 end
    local u=t-g.rise-g.hold
    if u<g.fall then return 1-(1-floor)*(.5-.5*math.cos(math.pi*u/g.fall)) end
    return floor
end
local function gust_new(spec,seed)
    local g={floor=spec.floor,rise=spec.rise,hold=spec.hold,fall=spec.fall,every=spec.every,sounds=spec.sounds,seed=seed,t=0}
    g.length=g.rise+g.hold+g.fall
    g.set={};for _,id in ipairs(g.sounds) do g.set[id]=true end
    g.t=g.length+1                                                  -- between gusts at the start: the first one comes after a random wait
    g.interval=g.every[1]+(g.every[2]-g.every[1])*(g.seed%1000/1000)
    g.wait=g.interval*.5
    g.level=g.floor
    return g
end
function M.gust_step(g,dt)
    g.t=g.t+dt
    if g.wait then g.wait=g.wait-dt;if g.wait<=0 then g.wait=nil;g.t=0 end end
    if not g.wait and g.t>=g.interval then
        g.seed=(g.seed*48271)%2147483647
        g.t=0;g.interval=g.every[1]+(g.every[2]-g.every[1])*(g.seed%1000/1000)
    end
    g.level=g.wait and g.floor or M.gust_level(g,g.t)
    return g.level
end
-- the gain a layer's voice is set to: the faded gain of the zone, times the gust if the layer is one of the gust's
function M.output_gain(state,id,gain)
    local g=state.gust
    if g and g.set[id] then return gain*g.level end
    return gain
end
function M.new(session)
    local config=session.world.audio or {}
    local state={config=config,bank=config.bank,layers={},emitters={},time=0,next_accent=8,seed=71,zone="pit",target={},nearest={},hazards={}}
    if config.cue_free then state.cue_free={};for _,name in ipairs(config.cue_free) do state.cue_free[name]=true end end
    if config.gusts then state.gust=gust_new(config.gusts,state.seed*31+7) end
    for _,rule in ipairs(config.emitters or {}) do
        for _,landmark in ipairs(session.track.landmarks or {}) do
            if landmark.id:sub(1,#rule.prefix)==rule.prefix then
                state.emitters[#state.emitters+1]={rule=rule,position=landmark.position,gain=0}
            end
        end
    end
    return state
end
local function by_target(a,b) return a.target>b.target end          -- (S4-39) one function for every frame, not a new one each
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
    -- `wind_lift` (S4-26, default 1) scales how much of the weather's wind the layers take: Frostfire Run's heavy snow lifted them 2.2 times, 4.4 dB under the engine loop, over the tyres and the contact sounds
    local wind=require("game.core.audio.weather").wind(session)*(config.wind_lift or 1)
    if wind>0 then
        for id,g in pairs(target) do if id:find("wind",1,true) then target[id]=g*(1+wind) end end
        if config.bank=="metal_world_1" then target.mw_wind_high=math.max(target.mw_wind_high or 0,.2*wind) end
    end
    if state.gust then M.gust_step(state.gust,dt) end
    -- S4-22: the crowd answers the arena's swell (the Sprint-3 state `session.cheer`, 0 to the track's cap: it rises with the start, a pass, the last lap and the flag and dies away in about ten seconds, game/core/environment/cheer.lua).
    -- Only a layer the zone already asks for is lifted (never a new voice), by `gain` x swell, so an arena without the swell sounds exactly as before and a zone without that crowd has none to lift. Read only; a world whose
    -- profile has no `crowd_reaction` (or a session without a swell: a Riff Rewind playback, a track without the profile) is not touched.
    -- (S4-27: the lift is one of the two parts of the crowd's answer, crowd.part("loop"); the other is the swell one-shots, game/core/audio/crowd.lua. A development switch leaves either out, inert in a release.)
    local reaction=config.crowd_reaction
    local cheer=session.cheer
    if reaction and type(cheer)=="number" and cheer>0 and target[reaction.sound] and crowd.part("loop") then
        target[reaction.sound]=math.min(reaction.max or 2,target[reaction.sound]*(1+reaction.gain*cheer))
    end
    for id in pairs(target) do state.layers[id]=state.layers[id] or {gain=0} end
    for id,layer in pairs(state.layers) do
        layer.gain=smooth(layer.gain,target[id] or 0,dt,config.fade_seconds or .75)
        if layer.gain>.008 then
            layer.handle=M.start_loop(layer,id,dt)
            audio.set_loop_gain(layer.handle,M.output_gain(state,id,layer.gain))
        else audio.stop_loop(layer.handle);layer.handle=nil end
    end
    local p=session.karts[1];local nearest=state.nearest
    for _,e in ipairs(state.emitters) do
        local gain,pan=M.emitter_spatial(p,e)
        if count==2 then local g,b=M.emitter_spatial(session.karts[2],e);pan=(pan*gain+b*g)/math.max(.001,gain+g);gain=(gain+g)/2 end
        e.target,e.pan=gain*e.rule.gain,pan
        nearest[_]=e
    end
    table.sort(nearest,by_target)
    -- The two emitter voices go to the two best emitters that CAN sound, and a voice belongs to a SLOT of its sound, not to a landmark (S4-23). Until then every emitter owned a voice: the two best by level got
    -- the two voices, and the second of two emitters of a sound with ONE voice (two flame pylons; a press frame beside a layer of the same sound) was asked for four times a second and refused every time
    -- (67 refusals of mw_machinery_hard in 130 s of a dense field on Razorline Riot), an emitter of another sound in earshot got no voice, and a kart passing a row of pylons asked for the voice of the next
    -- while the last still faded out (639 refusals in a minute along ten pylons). A sound has `max_voices` voices, a running layer of it holds one; each voice follows the emitter that is best for it now:
    -- the gain glides from where it was to the level of the new emitter, the pan is the new emitter's.
    local free,used=2,state.emitter_used or {}
    state.emitter_used=used;for id in pairs(used) do used[id]=nil end
    local slots=state.emitter_slots or {}
    state.emitter_slots=slots
    for _,list in pairs(slots) do for _,slot in ipairs(list) do slot.target=0 end end
    for _,e in ipairs(nearest) do
        local sound=e.rule.sound
        local def=registry[sound]
        local layer=state.layers[sound]
        -- a layer that is running OR that the zone asks for now holds a voice of its sound: an emitter that took the voice first would keep a layer waiting for it (S4-24: the crowd of the Cathedral's nave,
        -- 54 refused starts in a lap)
        local room=(def and def.max_voices or 1)-(((layer and layer.handle) or (state.target[sound] or 0)>.008) and 1 or 0)
        if free>0 and e.target>.01 and (used[sound] or 0)<room then
            free=free-1;used[sound]=(used[sound] or 0)+1
            local list=slots[sound] or {};slots[sound]=list
            local slot=list[used[sound]]
            if not slot then slot={gain=0,target=0,pan=0};list[used[sound]]=slot end
            slot.target,slot.pan=e.target,e.pan
        end
    end
    for sound,list in pairs(slots) do
        for _,slot in ipairs(list) do
            slot.gain=smooth(slot.gain,slot.target,dt,.3)
            if slot.gain>.01 then
                slot.handle=M.start_loop(slot,sound,dt)
                audio.set_loop_gain(slot.handle,slot.gain);audio.set_loop_pan(slot.handle,slot.pan)
            else audio.stop_loop(slot.handle);slot.handle=nil end
        end
    end
    hazard_cues(state,session)
    if state.time>=state.next_accent then
        state.seed=(state.seed*48271)%2147483647
        local cues=(config.accents or {})[state.zone]
        if cues then
            local id,pan=cues[state.seed%#cues+1],(state.seed%100/100-.5)*.8
            -- the level of an accent is .65 unless the profile names its own for the sound (`accent_levels`, S4-24: a random bell toll in the Cathedral rose the engine's bands by 2.6 to 4.6 dB)
            local level=config.accent_levels and config.accent_levels[id] or .65
            audio.play_world(id,{gain=level,pan=pan})
            if state.on_accent then state.on_accent(state.zone,id,level,pan) end          -- dev recorder (racing.audio_state=1): one AUDIO_ACCENT line per accent
        end
        state.next_accent=state.time+6+state.seed%600/100
    end
end
return M
