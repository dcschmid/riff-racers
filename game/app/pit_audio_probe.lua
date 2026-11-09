-- Opt-in native check of the real pit service producer; no race-state mutation.
local bridge=require "game.core.session"
local music=require "game.core.audio.music"
local M={}
function M.update(self,dt)
    self.pit_audio_time=(self.pit_audio_time or 0)+dt
    assert(self.pit_audio_time<100,"native pit audio deadline exceeded")
    local session=bridge.current;local q=session and session.qa_observation
    if not q then return end
    assert(q.status~="FAILED",q.reason)
    local voice=music.state and music.state.current
    if not voice then return end
    self.pit_audio_serial=self.pit_audio_serial or voice.handle.serial
    assert(voice.handle.serial==self.pit_audio_serial,"pit service restarted song")
    if music.ducks and music.ducks.pit_service and music.state.duck<.72 then
        self.pit_audio_observed=true;self.pit_audio_gain=voice.handle.gain
    end
    if q.status=="PASSED" then
        self.pit_audio_done=(self.pit_audio_done or 0)+dt
        if self.pit_audio_done>1 then
            assert(self.pit_audio_observed,"real human service never ducked music")
            assert(not music.ducks.pit_service and music.state.duck>.99,"pit merge retained music duck")
            assert(q.services==1 and q.recoveries==0,"pit fixture did not complete one ordinary service")
            print(string.format("AUDIO_PIT_NATIVE_PASS services=%d duck_gain=%.4f restored_gain=%.4f cue_time=%.2f",
                q.services,self.pit_audio_gain,voice.handle.gain,voice.time))
            sys.exit(0)
        end
    end
end
return M
