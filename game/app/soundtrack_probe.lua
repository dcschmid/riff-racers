-- Opt-in native director QA. No gameplay simulation or profile writes.
local music=require "game.core.audio.music"
local audio=require "game.core.audio.service"
local registry=require "game.content.audio.music"
local M={}
local cases={
    {scene="MAIN_MENU",cue="menu_main"},
    {scene="CHAMPIONSHIP_SETUP",step="driver",cue="global_garage"},
    {scene="CHAMPIONSHIP_SETUP",step="setup",cue="global_championship"},
    {scene="CHAMPIONSHIP_STANDINGS",cue="global_championship"},
    {scene="podium",cue="global_podium"},
    {scene="champion",cue="global_champion"},
}
local tracks={"iron_chorus","razorline_riot","cathedral_of_ash","machine_reign","frostfire_run"}
local laps={3,5,7,9,11}
for _,track in ipairs(tracks) do
    for _,count in ipairs(laps) do cases[#cases+1]={track=track,laps=count,cue=track.."_continuous"} end
end
function M.update(self,dt)
    self.soundtrack_time=(self.soundtrack_time or 0)+dt
    local t=self.soundtrack_time
    local index=math.floor(t/5)+1
    local c=cases[index]
    if not c then
        music.play_menu_music("metal");music.update(0)
        print("MUSIC_MENU_PASS soundtrack native UI routes + 25 director lifecycles; no full-race matrix claim")
        sys.exit(0);return
    end
    if self.soundtrack_case~=index then
        self.soundtrack_case=index;self.soundtrack_checked=false;self.soundtrack_pause=false;self.soundtrack_final=false
        local profile=require("game.app.state").settings
        require("game.core.preferences.schema").set(profile,"audio.menu_music",c.scene~="podium" and c.scene~="champion")
        if c.track then
            music.start_race_music(c.track,true)
            -- Duplicate intro/GO request must keep one current song.
            music.start_race_music(c.track)
        else
            audio.music_hook("menu",{world_id="metal",scene=c.scene,step=c.step})
            audio.music_hook("menu",{world_id="metal",scene=c.scene,step=c.step})
        end
    end
    local local_time=t%5
    if local_time>2 and not self.soundtrack_checked then
        self.soundtrack_checked=true
        assert(music.debug().cue==c.cue,"wrong native route "..tostring(c.scene or c.track).." -> "..music.debug().cue)
        assert(audio.voices.count("music")==1,"old music voices survived fade")
        assert(music.debug().resident_banks<=2,"old music banks survived scene")
        if c.scene=="podium" or c.scene=="champion" then
            assert(music.state.mix==1 and music.state.current.handle.gain>0,"menu preference silenced ceremony")
        end
        self.soundtrack_serial=music.state.current.handle.serial
        if c.track then
            music.enter_final_lap();music.enter_final_lap()
            music.duck(nil,"pit_service",true);music.duck(.3)
            assert(registry.cues[c.cue].loop,"race source must loop natively")
        else
            audio.music_hook("menu",{world_id="metal",scene="SETTINGS"})
        end
        print("SOUNDTRACK_ROUTE_PASS cue="..c.cue.." laps="..tostring(c.laps or 0))
    end
    if local_time>3 and local_time<3.5 and c.track and not self.soundtrack_pause then
        self.soundtrack_pause=true;self.soundtrack_clock=music.state.current.time;music.pause(true)
    elseif local_time>3.6 and c.track and music.state.paused then
        assert(music.state.current.time==self.soundtrack_clock,"pause advanced native cue clock")
        music.pause(false);music.duck(nil,"pit_service",false)
    end
    if local_time>4 and self.soundtrack_checked then
        -- the last lap of a track has a piece of its own since Sprint 4 (S4-28): that one change, once, is the expected one
        local current=assert(music.state.current,"no song")
        if c.track and current.id==c.track.."_final_lap" and not self.soundtrack_final then self.soundtrack_final=true;self.soundtrack_serial=current.handle.serial end
        assert(current.handle.serial==self.soundtrack_serial,"idempotent event restarted song")
        -- a pit service lets the music go with a time constant of 1 s (S4-34, mix_plan.lua), so 1.2 s after the release it is on its way up, not yet at 1 (the pit probe measures the way to 1)
        assert(not c.track or local_time<4.8 or music.state.duck>.7,"pit release left music ducked")
    end
end
return M
