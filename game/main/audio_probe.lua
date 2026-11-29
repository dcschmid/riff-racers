-- Opt-in audible fixture. Explicit injected events are not gameplay acceptance evidence.
local events=require "game.core.audio.events"
local audio=require "game.core.audio.service"
local M={}
local cues={
    {2,'drift_start'}, {3,'drift_charge',{tier=1}}, {4,'drift_charge',{tier=2}},
    {5,'drift_charge',{tier=3}}, {6,'drift_boost',{tier=3}},
    {8,'land',{airtime=.04,impact_speed=1}}, {9,'land',{airtime=.3,impact_speed=3}},
    {10,'land',{airtime=.6,impact_speed=5}}, {11,'land',{airtime=1,impact_speed=9}},
    {13,'significant_collision',{kind='kart',contact_id='fixture1',impact_speed=3}},
    {14,'significant_collision',{kind='kart',contact_id='fixture2',impact_speed=6}},
    {15,'significant_collision',{kind='kart',contact_id='fixture3',impact_speed=11}},
    {18,'remix_activated'}, {20,'remix_ended'}, {22,'special_route_enter',{route_id='backstage_cut'}},
    {24,'special_route_complete',{route_id='backstage_cut'}}}
function M.new()
    -- racing.voice_probe=1|restart|restart_coop (development): the native voice API protocol or the restart-from-pause scenario of S4-14 runs instead of the fixture show (game/main/voice_probe.lua)
    local mode=require("game.core.build_info").dev_config("racing.voice_probe","0")
    local voice=mode~="0" and mode~="" and require("game.main.voice_probe").new(mode) or nil
    -- racing.field_probe=stress (development, S4-15): a full field of twelve drivers scripted around the player, the budgets measured in the real engine (game/main/field_probe.lua)
    local field=require("game.core.build_info").dev_config("racing.field_probe","0")=="stress" and require("game.main.field_probe").new() or nil
    -- racing.contact_probe=karts|coop|hazard (development, S4-19): rams, a co-op ram and a hazard hit scripted in the real engine (game/main/contact_probe.lua)
    local contact_mode=require("game.core.build_info").dev_config("racing.contact_probe","0")
    local contacts=contact_mode~="0" and contact_mode~="" and require("game.main.contact_probe").new(contact_mode) or nil
    -- racing.group_probe=1 (development, S4-33): the mixer groups' protocol in the real engine (game/main/group_probe.lua, tools/audio_pipeline/group_protocol.py)
    local groups=require("game.core.build_info").dev_config("racing.group_probe","0")=="1" and require("game.main.group_probe").new() or nil
    -- racing.access_probe=1 (development, S4-35): the player's audio options in the real engine (game/main/access_probe.lua, tools/audio_pipeline/access_protocol.py)
    local access=require("game.core.build_info").dev_config("racing.access_probe","0")=="1" and require("game.main.access_probe").new() or nil
    return {time=0,next=1,voice=voice,field=field,contacts=contacts,groups=groups,access=access}
end
function M.step(self,session,dt,state)
    if self.voice then return require("game.main.voice_probe").step(self.voice,session,dt,state) end
    if self.field then return require("game.main.field_probe").step(self.field,session,dt,state) end
    if self.contacts then return require("game.main.contact_probe").step(self.contacts,session,dt,state) end
    if self.groups then return require("game.main.group_probe").step(self.groups,session,dt,state) end
    if self.access then return require("game.main.access_probe").step(self.access,session,dt,state) end
    self.time=self.time+dt
    local k=session.karts[1];local t=self.time
    if not self.grid then
        self.grid=#session.karts;print('AUDIO_FIXTURE_GRID racers='..self.grid)
        if require("game.core.build_info").dev_config('racing.difficulty','headliner')=='legendary_set' then assert(self.grid==12,'twelve-racer fixture required') end
    end
    local profiles=require('game.content.audio.engines');local ids={}
    for id in pairs(profiles) do ids[#ids+1]=id end;table.sort(ids)
    local id=ids[math.min(#ids,math.floor(t/6)+1)]
    if id~=self.profile then self.profile=id;state.engine.profile=profiles[id];print('AUDIO_FIXTURE_PROFILE '..id) end
    k.drifting=t>=2 and t<6;k.drift_tier=math.min(3,math.max(0,math.floor(t-2)))
    if t>=6 and t<7.5 then require('game.core.kart.controller').boost(k,10,.2) end
    if t>=16 and t<17 then events.emit(session.bus,'wall_contact',{driver_id=1,kind='barrier',contact_id='fixture-wall',impact_speed=3,tangent_speed=8}) end
    if t>=25 and t<26 then k.groove=100 end
    while cues[self.next] and t>=cues[self.next][1] do
        local cue=cues[self.next];local data=cue[3] or {};data.driver_id=1
        events.emit(session.bus,cue[2],data);print('AUDIO_FIXTURE_EVENT '..cue[2]);self.next=self.next+1
    end
    if t>=27 and not self.ui then
        self.ui=true
        for i,id in ipairs({'navigate','confirm','back','disabled','challenge_complete','reward_unlock','personal_best'}) do audio.schedule(id,(i-1)*.6) end
    end
    if t>=32 and not self.paused then
        self.paused=true;session.race.paused=true;require('game.core.audio.music').pause(true);audio.pause_bank('race',true);audio.pause_bank((session.world.audio or {}).bank or 'iron_chorus',true)
        for _,h in pairs(audio.voices.active) do if h.bank~='ui' then assert(h.paused) end end
        print('AUDIO_FIXTURE_PAUSE_PASS')
    end
    if t>=33 and not self.resumed then self.resumed=true;session.race.paused=false;require('game.core.audio.music').pause(false);audio.pause_bank('race',false);audio.pause_bank((session.world.audio or {}).bank or 'iron_chorus',false) end
    if t>=36 then
        local summary=audio.debug()
        assert(summary.peak<=33,'managed voice budget exceeded')
        assert(audio.voices.count('sfx')<=20 and audio.voices.count('ambience')<=8,'category voice budget exceeded')
        local opponents=0;for _ in pairs(state.engine.opponents) do opponents=opponents+1 end
        assert(opponents<=4,'opponent loop budget exceeded')
        require('game.core.audio.session').stop()
        assert(audio.voices.count('sfx')==0 and audio.voices.count('ambience')==0,'race voices survived unload')
        print('AUDIO_FIXTURE_PASS peak='..summary.peak..' update_ms='..state.update_peak)
        sys.exit(0)
    end
end
return M
