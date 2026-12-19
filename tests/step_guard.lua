-- Sprint 6 G07: nobody is moved unannounced (docs/nav-contract.md). Required by the simulations that already drive the five tracks (tests/tracks.lua: twelve karts and
-- every shortcut; tests/*_pit.lua: the lanes): from then on every game step in that test fails if it moves a kart more than STEP metres without announcing its recovery.
local runtime=require 'game.main.runtime'
local events=require 'game.core.audio.events'
-- Metres in one 60 Hz step: the fastest boost is 38 m/s (0.63 m); with contact and belt pushes 0.71 m at most (measured 2026-12-07, twelve drivers, three laps, five tracks).
local M={STEP=1.0,steps=0,worst=0,recoveries=0}
local real=runtime.step
local sessions=setmetatable({},{__mode='k'})
runtime.step=function(session,...)
    local watch=sessions[session]
    if not watch then
        watch={recovered={}};sessions[session]=watch
        events.on(session.bus,'recovery',function(d) watch.recovered[d.driver_id]=true;M.recoveries=M.recoveries+1 end)
    end
    local before={}
    for i,k in ipairs(session.karts) do before[i]={k.x,k.z} end
    watch.recovered={}
    real(session,...)
    M.steps=M.steps+1
    for i,k in ipairs(session.karts) do
        local moved=math.sqrt((k.x-before[i][1])^2+(k.z-before[i][2])^2)
        if not watch.recovered[i] then
            M.worst=math.max(M.worst,moved)
            if moved>M.STEP then error(string.format('%s: driver %d was moved %.2f m in one game step without a recovery (node %s)',tostring(session.track.id),i,moved,tostring(session.race.drivers[i].node))) end
        end
    end
end
return M
