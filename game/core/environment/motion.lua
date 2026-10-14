-- Pure, bounded animation samples. Speed is radians/sec for rotation, cycles/sec otherwise.
local M={}
-- timed: driven by the race clock in environment/life.lua (pistons, pulse-lane lamps); neutral here.
M.types={rotate=true,oscillate=true,pulse=true,blink=true,scroll=true,sweep=true,timed=true,flicker=true}
-- A crowd or a flame that reacts to a kart: `cheer` is the radius in metres, `cheer_gain` the energy it adds at distance 0, falling off linearly to nothing at the radius.
-- The result is added to the music energy of the entry, so the same `music_gain` that makes a crowd jump to a loud passage makes it jump higher for a kart.
function M.cheer(config,distance)
    local radius=config.cheer
    if not radius or distance>=radius then return 0 end
    return (config.cheer_gain or 1.5)*(1-distance/radius)
end
function M.sample(config,time,beat,energy)
    local phase=(config.bpm_sync and beat or time)*(config.speed or 1)+(config.phase or 0)
    local wave=.5+.5*math.sin(phase*math.pi*2)
    local strength=1+(config.music_gain or 0)*energy
    local angle,offset,intensity,scale,squash=0,0,1,1,1
    local kind=config.type
    if kind=="rotate" then angle=phase*strength
    elseif kind=="oscillate" then offset=math.sin(phase*math.pi*2)*(config.amplitude or .1)*strength
    elseif kind=="sweep" then angle=math.sin(phase*math.pi*2)*(config.amplitude or .4)*strength
    elseif kind=="pulse" then
        intensity=(config.min or .5)+((config.max or 1)-(config.min or .5))*wave
        intensity=intensity*(1+(config.music_gain or 0)*energy)
        scale=1+(config.scale_amplitude or 0)*wave*strength
    elseif kind=="blink" then intensity=(phase%1<(config.duty or .5)) and (config.max or 1) or (config.min or .15)
    elseif kind=="scroll" then
        local progress=phase%1
        offset=progress*(config.distance or 3)
        intensity=(config.min or 0)+(1-(config.min or 0))*math.min(1,progress*6,(1-progress)*6)
        scale=.7+progress*.6
    elseif kind=="timed" then -- neutral sample; life.lua applies the race-clock state
    elseif kind=="flicker" then
        -- Flame sway: three incommensurate waves stretch the visual (scale) and thin it by the same amount (squash).
        local f=.5*math.sin(phase*math.pi*2)+.3*math.sin((phase*2.37+.31)*math.pi*2)+.2*math.sin((phase*5.13+.77)*math.pi*2)
        local a=(config.amplitude or .16)*strength
        scale=1+a*f; squash=1-(config.squash or .5)*a*f
    else error("Unknown environment motion: "..tostring(kind)) end
    if config.minimum_energy and energy<config.minimum_energy then intensity=0 end
    return angle,offset,intensity,scale,squash
end
return M
