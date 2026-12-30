-- Settings of the Lua machine itself (one state for the whole game, script.shared_state), made once at the start of the application. They change the speed of the Lua code, never its result.
-- Reasons and measurements: docs/performance.md.
--   compiler   LuaJIT keeps at most 1000 compiled pieces of code ("traces") by default. A race with twelve AI drivers needs 6000 to 7600: the store ran full about three times a second, was emptied and
--              everything was compiled again, which took 30 % of the CPU time of a race. The limits are upper bounds, memory is taken only when it is needed.
--              A platform without the compiler (HTML5, iOS) is left alone.
--   collector  the last step of a garbage collection cannot be split and walks over every vector that was thrown away since the last one. With the default (a new collection when the memory has doubled)
--              that was one frame with 10 to 20 ms extra every few seconds; an earlier start (at 130 %) and quicker steps keep it to a third. The collector takes 2 to 3 % of the CPU time either way.
--   tidy       every race adds 1000 to 3000 more traces to the store, because a new race makes new tables and functions (16000 traces = 37 MiB of the 51 MiB Lua heap after eight visits of one track; without
--              them it was 14 MiB). So that the store never runs full in the middle of a race, it is emptied behind the loading screen of a race as soon as it holds more than `keep` traces.
local M={maxtrace=30000,maxmcode=65536,pause=130,stepmul=300,keep=15000}        -- traces; KiB of machine code; percent; percent; traces
function M.apply()
    collectgarbage("setpause",M.pause)
    collectgarbage("setstepmul",M.stepmul)
    local jit=rawget(_G,"jit")
    local opt=package.loaded["jit.opt"]
    if not jit or not opt or not opt.start then return false end
    return (pcall(opt.start,"maxtrace="..M.maxtrace,"maxmcode="..M.maxmcode))
end
-- While a race loads. Traces are numbered from 1 without gaps, so number `keep` exists only when there are at least that many.
function M.tidy()
    local jit=rawget(_G,"jit")
    if not jit or not jit.flush then return false end
    local util=package.loaded["jit.util"] or package.preload["jit.util"] and package.preload["jit.util"]("jit.util")
    if not util or not util.traceinfo or not util.traceinfo(M.keep) then return false end
    jit.flush();return true
end
return M
