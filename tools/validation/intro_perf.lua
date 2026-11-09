-- Allocation/CPU cost of the pure sampler; not a renderer/GPU benchmark.
hash=function(v) return v end
math.atan2=math.atan2 or function(y,x) return math.atan(y,x) end
local runtime=require "game.main.runtime"
local catalog=require "game.content.catalog"
local intro=require "game.core.race.intro"
local e=catalog.tracks[1]
local s=runtime.new(require("game.core.overlay").apply(catalog.world(e.world_id).config,e.overlay),e.runtime,
    {surface=function() return "road" end,ground=function() return 0,0 end},{difficulty="headliner",seed=71,intro="show"})
local p=s.intro
for i=1,468 do p.t=(i%468)/60;intro.step(p,0) end
collectgarbage("collect");collectgarbage("stop")
local before=collectgarbage("count");local started=os.clock()
for i=1,100000 do p.t=(i%468)/60;intro.step(p,0) end
local elapsed=os.clock()-started;local delta=collectgarbage("count")-before
collectgarbage("restart")
assert(delta<2,"Intro sampler allocates per frame")
print(string.format("INTRO SAMPLER PERF frames=100000 us_per_frame=%.3f heap_delta_kb=%.3f",elapsed*10,delta))
