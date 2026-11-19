local scene=require "game.core.environment.scene"
local cheer=require "game.core.environment.cheer"
local M={}
-- Configuration drives the shader's cheap emissive concert palette. No real lights.
function M.values(session)
    local env=session.world.environment
    local energy=(env.section_energy or {})[session.section] or .3
    local solo=(env.solo_energy or {})[session.section] or energy
    for id=1,(session.mode=="coop" and 2 or 1) do
        if session.karts[id].remix_time>0 then energy=env.remix_energy or 1;solo=energy;break end
    end
    -- the arena's answer to a race event (AP-12): a swell added to the energy, only on a track whose profile asks for it (session.cheer is nil elsewhere)
    energy,solo=cheer.energy(session,energy),cheer.energy(session,solo)
    local beat=session.clock.time*session.world.music.bpm/60
    local pulse=require("game.core.preferences.runtime").get("accessibility.reduced_flashing") and 0 or math.exp(-(beat%1)*7)
    return energy,solo,pulse,beat
end
function M.step(session)
    local env=session.world.environment
    local energy,solo,pulse=M.values(session)
    local value=vmath.vector4(energy,pulse,0,solo)
    for _,url in ipairs(scene.urls(session.world,session.track)) do go.set(url,"concert",value) end
end
return M
