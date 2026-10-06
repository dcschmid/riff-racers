local devices=require "game.core.input.devices"
local bridge=require "game.core.session"
local state=require "game.app.state"
local M={}
function M.step(self,dt)
    self.device_debug_time=(self.device_debug_time or 0)+dt
    if self.device_debug_time<1 then return end
    self.device_debug_time=0
    local pads={}
    for index,p in pairs(devices.pads) do if p.connected then pads[#pads+1]=index..":"..tostring(p.unknown) end end
    table.sort(pads)
    print("RIFF_INPUT mode="..(state.mode or "solo").." P1="..devices.description(1).." P2="..devices.description(2).." pads="..table.concat(pads,","))
    local s=bridge.current;if not s then return end
    local input=require "game.core.kart.input"
    local function peek(slot) local p=devices.slots[slot];local d=p and devices.devices[p.device];return d and input.read(d.input) or {throttle=0,steer=0} end
    local a,b=peek(1),peek(2)
    print(string.format("COOP_TRACE track=%s mode=%s time=%.3f paused=%s p1=%s p2=%s throttle1=%.3f throttle2=%.3f steer1=%.3f steer2=%.3f speed1=%.3f speed2=%.3f",
        s.track.id,s.mode,s.race.elapsed,tostring(s.race.paused),tostring(devices.slots[1] and devices.slots[1].device),tostring(devices.slots[2] and devices.slots[2].device),
        a.throttle,b.throttle,a.steer,b.steer,s.karts[1].speed,s.karts[2].speed))
end
return M
