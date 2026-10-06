local motion=require "game.core.environment.motion"
local function close(a,b) assert(math.abs(a-b)<1e-6) end
local a,o,i,s=motion.sample({type="rotate",speed=.25},4,0,0); close(a,1)
a,o=motion.sample({type="oscillate",speed=1,amplitude=.2},.25,0,0); close(o,.2)
a,o,i=motion.sample({type="pulse",bpm_sync=true,min=.4,max=1},999,.25,0); close(i,1)
a,o,i=motion.sample({type="blink",speed=1,min=.1,max=.9},.7,0,0); close(i,.1)
a,o,i,s=motion.sample({type="scroll",speed=.5,distance=4},1,0,0); close(o,2); close(i,1)
a=motion.sample({type="sweep",speed=1,amplitude=.4},.25,0,0); close(a,.4)
a,o,i=motion.sample({type="scroll",minimum_energy=.7},.5,0,.3); close(i,0)
assert(not pcall(motion.sample,{type="unknown"},0,0,0))
local config=require "game.worlds.metal.life"
assert(#config>0) -- Allocation safety is checked against game.project by the content validator.
local ids={}
for _,entry in ipairs(config) do
    assert(not ids[entry.id]); ids[entry.id]=true
    assert(entry.factory and #entry.position==3)
    if entry.environment_animation then assert(motion.types[entry.environment_animation.type]) end
end
a,o,i=motion.sample({type="timed",hazard="x"},3,0,0); close(i,1)
print("WORLD LIFE PASS: seven motion modes, music gating and valid content")
