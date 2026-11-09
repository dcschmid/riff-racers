-- Opt-in native soundtrack evidence. AI drives actual checkpoints; no finish injection.
local music=require "game.core.audio.music"
local state=require "game.app.state"
local audio=require "game.core.audio.service"
local M={}
function M.update(self,dt)
    if not sys.get_engine_info().is_debug then return end
    if not self.music_probe_clock then self.music_probe_clock=true;print("MUSIC_PROBE_CLOCK wall") end
    self.music_probe_time=(self.music_probe_time or 0)+dt
    local d=music.debug()
    if d.cue~=self.music_probe_cue then
        self.music_probe_cue=d.cue
        print(string.format("MUSIC_PROBE_CUE %s at=%.2f banks=%d",d.cue,self.music_probe_time,d.resident_banks))
    end
    local response=string.format("mode=%s amplify=%s groove=%s",tostring(music.mode),tostring(music.amplify),tostring(next(music.groove or {})~=nil))
    if response~=self.music_probe_response then
        self.music_probe_response=response
        print(string.format("MUSIC_RESPONSE %s at=%.2f",response,self.music_probe_time))
    end
    local voice=music.state and music.state.current
    if voice and voice.loop and self.music_probe_serial==voice.handle.serial and d.time<(self.music_probe_local or 0) then
        print(string.format("MUSIC_LOOP_PASS cue=%s at=%.2f",d.cue,self.music_probe_time))
    end
    self.music_probe_serial=voice and voice.handle.serial;self.music_probe_local=d.time
    if music.mode=="final" then self.music_probe_final=true end
    self.music_probe_ms=math.max(self.music_probe_ms or 0,self.music_update_ms)
    self.music_probe_sum=(self.music_probe_sum or 0)+self.music_update_ms
    self.music_probe_updates=(self.music_probe_updates or 0)+1
    self.music_probe_banks=math.max(self.music_probe_banks or 0,d.resident_banks)
    if require("game.core.build_info").dev_config("racing.pit_audio_probe","0")=="1" then
        require("game.app.pit_audio_probe").update(self,dt);return
    end
    if require("game.core.build_info").dev_config("racing.music_menu_probe","0")=="1" then
        require("game.app.music_menu_probe").update(self);return
    end
    if state.current=="RESULTS" and state.results_final and self.state_time>=8 then
        local world=require("game.content.audio.music").worlds[state.result.world_id]
        assert((music.mode=="results" and d.cue==world.results_music) or
            (music.mode=="menu" and d.cue==world.podium_music),"missing results/podium soundtrack")
        assert(self.music_probe_final,"no final-lap response")
        assert(audio.voices.count("music")<=3 and d.resident_banks<=2,"music residency/voice budget")
        print(string.format("MUSIC_PROBE_PASS banks=%d voices=%d update_mean_ms=%.4f update_max_ms=%.4f",
            self.music_probe_banks,audio.voices.count("music"),self.music_probe_sum/self.music_probe_updates,self.music_probe_ms))
        sys.exit(0)
    end
end
return M
