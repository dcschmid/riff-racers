local scene=require "game.core.environment.scene"
local cheer=require "game.core.environment.cheer"
local M={}
-- Configuration drives the shader's cheap emissive concert palette. No real lights.
-- `plain` (Sprint 3, AP-17): the energy WITHOUT the arena's swell of an event of the race (the crowd answers events by groups now, game/core/environment/crowd.lua, not with the swell that lifts everything at once)
function M.values(session,plain)
    local env=session.world.environment
    local energy=(env.section_energy or {})[session.section] or .3
    local solo=(env.solo_energy or {})[session.section] or energy
    for id=1,(session.mode=="coop" and 2 or 1) do
        if session.karts[id].remix_time>0 then energy=env.remix_energy or 1;solo=energy;break end
    end
    -- the arena's answer to a race event (AP-12): a swell added to the energy, only on a track whose profile asks for it (session.cheer is nil elsewhere)
    if not plain then energy,solo=cheer.energy(session,energy),cheer.energy(session,solo) end
    local beat=session.clock.time*session.world.music.bpm/60
    local pulse=require("game.core.preferences.runtime").get("accessibility.reduced_flashing") and 0 or math.exp(-(beat%1)*7)
    return energy,solo,pulse,beat
end
local last=setmetatable({},{__mode="v"})
function M.step(session)
    local env=session.world.environment
    local energy,solo,pulse=M.values(session)
    pulse=math.floor(pulse*16+.5)/16
    -- only sent when it changed (the same rule as game/core/environment/life.lua); a new session has new models
    if last.session==session and last.energy==energy and last.solo==solo and last.pulse==pulse then return end
    last.session,last.energy,last.solo,last.pulse=session,energy,solo,pulse
    local value=vmath.vector4(energy,pulse,0,solo)
    for _,url in ipairs(scene.urls(session.world,session.track)) do go.set(url,"concert",value) end
end
return M
