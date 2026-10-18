-- Development cost of the AI (analytic harness on the engine's Lua): microseconds per AI step, per 60 Hz tick for a full field, and Lua heap growth.
--   python3 tools/validation/run_luajit.py tests/ai_perf.lua [TRACK] [DIFFICULTY] [SECONDS]
-- The engine's own profiler (tools/validation, foundation probe) is the authority for a real race; this isolates the Lua share of the controller.
local harness=require "tests.lap_harness"
local runtime=require "game.main.runtime"
local manager=require "game.core.race.manager"
local catalog=require "game.content.catalog"
local ai_driver=require "game.core.ai.driver"
local args=ARGS or {}
local id,level,seconds=args[1] or "iron_chorus",args[2] or "legendary_set",tonumber(args[3]) or 60
local item=catalog.track(id)
local world=catalog.world(item.world_id).config
local track=require(item.runtime_module)
local clock=os.clock
-- time spent inside ai_driver.step
local original=ai_driver.step
local spent,calls=0,0
ai_driver.step=function(...)
    local t=clock()
    local result=original(...)
    spent=spent+(clock()-t);calls=calls+1
    return result
end
local session=runtime.new(world,track,harness.environment(track),{difficulty=level,seed=731,telemetry=false})
manager.start(session.race)
local ticks=seconds*60
local worst,total=0,0
collectgarbage();collectgarbage()
local heap0=collectgarbage("count")
local steps=0
for _=1,ticks do
    local t=clock()
    runtime.step(session,nil,1/60,true)
    for i,k in ipairs(session.karts) do harness.clamp_walls(session.track,k,session,i);harness.clamp_corridor(session,k,i) end
    local dt=clock()-t
    steps=steps+1
    if session.race.phase=="racing" then total=total+dt;worst=math.max(worst,dt) end
end
local racing=0;for _ in pairs(session.karts) do racing=racing+1 end
collectgarbage();collectgarbage()
print(string.format("AIPERF track=%s difficulty=%s racers=%d simulated=%.0fs ai_step_us=%.1f ai_us_per_tick_field=%.0f whole_tick_us=%.0f worst_tick_us=%.0f heap_growth_kb=%.0f budget_us=16667",
    id,level,racing,seconds,spent/math.max(calls,1)*1e6,spent/math.max(steps,1)*1e6,total/math.max(steps,1)*1e6,worst*1e6,collectgarbage("count")-heap0))
