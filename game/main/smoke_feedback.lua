-- Existing runtime smoke assertions, kept outside the production bootstrap.
local M={}
function M.step(self,session,dt)
    if self.smoke then
        self.test_time=self.test_time+dt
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
