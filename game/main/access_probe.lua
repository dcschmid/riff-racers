-- Development-only protocol of the PLAYER'S AUDIO OPTIONS in the REAL engine (Sprint 4, S4-35). It runs inside the audible fixture race (racing.audio_probe=fixture, racing.access_probe=1) with
-- `racing.audio_solo=none` (every voice of the game runs at a gain of 0) and starts its OWN voices through the REAL audio service with `solo_exempt`, so the recording holds only what this file plays:
--   a loop of the player's engine (`engine_low`, at a gain of 0.15 so that the accents stand well above it) placed to the left (pan -0.8), so that the two channels tell its width apart; and in every phase of 7 s:
--   +0.0 s  the options are set (the blend is over at 1.25 s); the loop is measured over one period of its file (1.72 s) from 1.3 s;
--   +3.3 s  the loudest accent that reduced dynamics turns down (`wall_ice_hit`, static peak -9.4 dBFS) three times 0.75 s apart (a voice of 0.5 s is over before the next: one voice per sound), +5.55 s a mid accent (`collision_heavy`) three times; the log says which VARIANT of the file each
--           play was and the factor the options gave it (the service picks the variants at random and they differ by up to 7 dB: a play is measured against ITS variant);
--   +8.7 s  a MARKER, the race cue `go`, which no option ever touches: it is the same level in every phase and what the analysis anchors the NEXT phase on (the first phase has one before it).
-- The options are moved with the access module's own API (`access.set`, `service.set_bus_trim`: the same state the preferences feed). ACCESS_MARK and ACCESS_API lines are written;
-- tools/audio_pipeline/access_protocol.py reads them with the recording of OpenAL Soft's `wave` backend and turns them into the facts of docs/engineering/audio-sprint-4/11-accessibility.md section 5.
local audio=require "game.core.audio.service"
local access=require "game.core.audio.access"
local sounds=require "game.content.audio.sounds"
local M={}
local DURATION=9.5
local function log(fmt,...) print("ACCESS_API "..string.format(fmt,...)) end
local function mark(self,name) print(string.format("ACCESS_MARK name=%s t=%.3f",name,self.time)) end
local PHASES={
    {name="base"},
    {name="width_centre",set={width="CENTRE"}},
    {name="width_narrow",set={width="NARROW"}},
    {name="width_full",set={width="FULL"}},
    {name="dyn_strong",set={dynamics="STRONG"}},
    {name="dyn_moderate",set={dynamics="MODERATE"}},
    {name="dyn_off",set={dynamics="OFF"}},
    {name="engine_60",set={engine="60%"}},
    {name="engine_20",set={engine="20%"}},
    {name="engine_100",set={engine="100%"}},
    {name="trim_api",trim=.5},
    {name="trim_api_off",trim=false},
    {name="all_on",set={width="CENTRE",dynamics="STRONG",engine="60%"}},
    {name="all_off"},
}
local START=1.0
function M.new() return {time=0,step=0,failures=0} end
function M.step(self,session,dt,state)
    self.time=self.time+dt
    if not self.begun then
        self.begun=true
        log("ENGINE version=%s",tostring(sys.get_engine_info and sys.get_engine_info().version))
        log("SOUND wall_ice_hit peak=%.2f bus=%s | collision_heavy peak=%.2f | go peak=%.2f bus=%s | engine_low bus=%s",sounds.wall_ice_hit.peak,sounds.wall_ice_hit.bus,sounds.collision_heavy.peak,sounds.go.peak,sounds.go.bus,sounds.engine_low.bus)
        access.clear();access.settle()
        self.accents={{START-.8,"go"}}
        -- the player's engine, hard left, for the whole protocol
        self.loop=audio.start_loop("engine_low","access_probe",{gain=1,solo_exempt=true})
        if self.loop then audio.set_loop_gain(self.loop,.15);audio.set_loop_pan(self.loop,-.8) else log("ERROR the engine loop did not start");self.failures=self.failures+1 end
    end
    local p=PHASES[self.step+1]
    local at=START+self.step*DURATION
    if not p then
        if self.time>=START+#PHASES*DURATION+.5 then
            log("FINISH phases=%d failures=%d",#PHASES,self.failures)
            if self.loop then audio.stop_loop(self.loop) end
            print("AUDIO_FIXTURE_PASS access_probe=1 phases="..#PHASES)
            sys.exit(self.failures==0 and 0 or 1)
        end
        return
    end
    if self.time<at then return end
    self.step=self.step+1
    mark(self,p.name)
    if p.set then access.set(p.set) elseif p.name=="all_off" then access.clear() end
    if p.trim==false then audio.set_bus_trim("engines",nil) elseif p.trim then audio.set_bus_trim("engines",p.trim) end
    log("PHASE name=%s target dynamics=%.2f width=%.2f engine=%.2f | state at the mark dynamics=%.3f width=%.3f engine=%.3f",p.name,access.read().dynamics,access.target.width,access.target.trim.engines or 1,access.state.dynamics,access.state.width,access.state.trim.engines or 1)
    -- the accents wait until the blend is over and the loop has been measured; the marker closes the phase
    self.accents={{self.time+3.3,"wall_ice_hit"},{self.time+4.05,"wall_ice_hit"},{self.time+4.8,"wall_ice_hit"},{self.time+5.55,"collision_heavy"},{self.time+6.3,"collision_heavy"},{self.time+7.05,"collision_heavy"},{self.time+8.7,"go"}}
end
local base_step=M.step
function M.step(self,session,dt,state)
    base_step(self,session,dt,state)
    local list=self.accents
    if list then
        for i=#list,1,-1 do
            local a=list[i]
            if self.time>=a[1] then
                table.remove(list,i)
                local h=audio.play_sfx(a[2],{gain=1,solo_exempt=true})
                local variant=h and tonumber(tostring(h.url):match("_(%d+)_%d+$")) or -1
                log("ACCENT name=%s t=%.3f started=%s access=%.4f variant=%d",a[2],self.time,tostring(h~=nil),h and h.access or -1,variant)
            end
        end
    end
end
return M
