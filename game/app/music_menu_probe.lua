-- Development-only selection/preview fixture through the actual shell screen.
local state=require "game.app.state"
local music=require "game.core.audio.music"
local audio=require "game.core.audio.service"
local preferences=require "game.app.preferences"
local M={}
function M.update(self)
    if require("game.core.build_info").dev_config("racing.soundtrack_probe","0")=="1" then return require("game.app.soundtrack_probe").update(self,require("game.core.audio.music").elapsed_dt or 0) end
    local t=self.music_probe_time
    if t>=2 and not self.menu_original and music.state.current then self.menu_original=music.state.current.handle.serial end
    local stage,index="world",1
    if t>=3 and t<26 then
        stage="track";index=math.min(5,math.floor((t-3)/4)+1)
        if t>=24 then index=math.floor(t*10)%5+1 end
    end
    if state.track_stage~=stage or state.track_index~=index then
        state.track_stage=stage;state.track_index=index;state.revision=state.revision+1
    end
    if t>=29 and not self.restored then
        self.restored=true
        assert(music.mode=="menu" and music.state.current.handle.serial==self.menu_original,"menu restarted after selection previews")
        assert(music.debug().resident_banks==1,"preview banks remained resident")
    end
    if t>=30 and not self.muted then
        self.muted=true;state.settings.music=0;preferences.apply(state.settings)
        assert(sound.get_group_gain(hash("music"))==0,"saved Music setting bypassed")
    end
    if t>=32 and not self.unmuted then
        self.unmuted=true;state.settings.music=.5;state.settings.master=.5;preferences.apply(state.settings)
        assert(sound.get_group_gain(hash("music"))==.5 and sound.get_group_gain(hash("master"))==.5,"independent native volume groups")
    end
    if t>=34 and not self.volume_restored then
        self.volume_restored=true;state.settings.music=1;state.settings.master=1;preferences.apply(state.settings)
    end
    if t>=35 and not self.race_transition then
        assert(self.restored and self.unmuted)
        assert(self.music_probe_banks<=3 and audio.voices.count("music")==1,"selection music budget")
        self.race_transition=true;music.start_race_music("iron_chorus",true)
    end
    if self.race_transition and music.state.outgoing and music.state.current.id=="iron_chorus_continuous" then
        assert(music.state.outgoing.handle.serial==self.menu_original,"race lost outgoing menu voice")
        self.race_fade=true
    end
    if t>=39 and not self.race_restarted then
        assert(self.race_fade and music.mode=="race" and music.state.current.id=="iron_chorus_continuous","menu/race crossfade missing")
        assert(not music.state.outgoing and not music.state.menu and music.debug().resident_banks==1,"menu resources survived race fade")
        self.race_restarted=music.state.current.handle.serial;music.restart_music()
    end
    if t>=40 and not self.race_paused then
        assert(music.state.current.handle.serial~=self.race_restarted and music.state.current.time<1.2,"native restart reused old music voice")
        self.race_paused=music.state.current.time;music.pause(true)
    end
    if t>=42 and not self.race_resumed then
        assert(music.state.current.time==self.race_paused,"paused native music clock advanced")
        self.race_resumed=true;music.pause(false)
    end
    if t>=43 then
        assert(self.race_resumed and music.state.current.time>self.race_paused,"native music failed to resume")
        print(string.format("MUSIC_MENU_PASS banks=%d voices=%d update_mean_ms=%.4f update_max_ms=%.4f",
            self.music_probe_banks,audio.voices.count("music"),self.music_probe_sum/self.music_probe_updates,self.music_probe_ms))
        sys.exit(0)
    end
end
return M
