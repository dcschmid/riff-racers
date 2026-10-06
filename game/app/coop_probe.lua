-- Explicit fixture only: classify authored checkpoint crossings to inspect results/save flows.
local bridge=require "game.core.session"
local manager=require "game.core.race.manager"
local state=require "game.app.state"
local M={}
local function finish(s,id)
    local d=s.race.drivers[id]
    while not d.finished do
        local g=s.track.checkpoints[d.next_gate]
        s.race.elapsed=s.race.elapsed+.01
        manager.progress(s.race,id,g.x-g.nx,g.z-g.nz,g.x+g.nx,g.z+g.nz)
    end
end
function M.input(id,action)
    if not action.pressed or state.current~="RACE" then return false end
    local s=bridge.current;if not s then return false end
    if id==hash("probe_resize") then
        M.resized=not M.resized;window.set_size(M.resized and 980 or 1280,M.resized and 650 or 720)
    elseif id==hash("probe_first_finish") then
        finish(s,1);print("COOP_FIXTURE_FIRST_FINISHED")
    elseif id==hash("probe_finish") then
        for i=1,#s.karts do finish(s,i) end
        manager.rank(s.race,s.karts);print("COOP_FIXTURE_ALL_FINISHED")
    else return false end
    return true
end
return M
