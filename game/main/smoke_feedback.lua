-- Existing runtime smoke assertions, kept outside the production bootstrap.
local query=require "game.core.track.query"
local M={}
-- Sprint 6 I01-T07: the ramp check of the smoke. The smoke field drives the legacy calibration driver (no difficulty), which keeps the lane of its grid slot
-- (driver.lua: -1.3 .. +1.3 m) and takes a stone ramp only when that lane lies on its plank. The Iron Chorus Speaker Jump used to reach those lanes (the normal
-- ramp spanned -9.75 .. -0.25 m); since I01-T07 its plank ends 1.5 m beside the centre line (the G01 finding: the centre line clipped it), so no smoke driver
-- met a ramp any more. Driver 1 (autoplay) therefore lines up on the normal ramp of each jump site, as a player taking the safe jump does: a real run over the
-- real Bullet ramp, counted by the same jump/land events below. Only the legacy driver reads `ai.lane` as its line, and only inside the ramp windows.
local function line_up(self,session)
    local ai,kart,track=session.ai and session.ai[1],session.karts[1],session.track
    if not ai or (session.ai_config and session.ai_config.quality) then return end
    self.smoke_lane=self.smoke_lane or ai.lane
    local here=track.points[query.nearest(track,kart.x,kart.z,kart.y)].distance
    local lane=self.smoke_lane
    for _,r in ipairs(track.ramps or {}) do
        if r.node and r.variant=="normal" and not r.route then
            local d=(track.points[r.node].distance-here)%track.length
            if d<150 or d>track.length-40 then lane=r.offset or 0 end         -- from 150 m before the ramp to 40 m after it
        end
    end
    ai.lane=lane
end
function M.step(self,session,dt)
    if self.smoke then
        self.test_time=self.test_time+dt
        line_up(self,session)
        local gate=session.race.drivers[1].last_gate
        if gate~=self.smoke_gate then
            self.smoke_gate=gate
            print("RUNTIME_SMOKE_GATE_"..gate)
        end
        if session.race.drivers[1].finished and not self.finish_shot then
            self.finish_shot=true
            print("RUNTIME_SMOKE_PLAYER_FINISH")
        end
        local mark=math.floor(self.test_time/10)
        if mark~=(self.smoke_mark or 0) then
            self.smoke_mark=mark
            local d=session.race.drivers[1]
            print("RUNTIME_SMOKE_PROGRESS",self.test_time,session.race.phase,d.laps,d.next_gate)
        end
        if session.race.phase=="finished" then
            assert(self.smoke_counts.boosts>0,"No boost pads crossed")
            assert(self.smoke_counts.jumps>0 and self.smoke_counts.lands>0,"No ramp jump/landing observed")
            print("RUNTIME_SMOKE_PASS five drivers completed three validated laps; time="..session.race.elapsed.." boosts="..self.smoke_counts.boosts.." jumps="..self.smoke_counts.jumps.." lands="..self.smoke_counts.lands)
            sys.exit(0)
        elseif self.test_time>tonumber(require("game.core.build_info").dev_config("racing.smoke_limit","360")) then
            for i,d in ipairs(session.race.drivers) do print("DRIVER",i,d.laps,d.next_gate,session.karts[i].x,session.karts[i].z) end
            print("RUNTIME_SMOKE_FAIL timeout"); sys.exit(1)
        end
    end
end
return M
